"""Fetch public GitHub data (and Mumbai weather) into data/github.json.

Every section is fetched independently. If one request fails, the value from the
previous successful run is kept, so a bad API day never blanks the profile.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from pixelkit import load
from stats import tz

API = "https://api.github.com"
# Extension -> language name as GitHub spells it. Data, docs and config files are not code.
EXTENSIONS = {
    ".py": "Python", ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin", ".js": "JavaScript",
    ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".ts": "TypeScript",
    ".tsx": "TypeScript", ".html": "HTML", ".htm": "HTML", ".css": "CSS", ".scss": "SCSS",
    ".c": "C", ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".hpp": "C++", ".ino": "C++",
    ".cs": "C#", ".php": "PHP", ".r": "R", ".sql": "SQL", ".sol": "Solidity", ".sh": "Shell",
    ".bat": "Batchfile", ".go": "Go", ".rs": "Rust", ".swift": "Swift", ".dart": "Dart",
    ".ipynb": "Jupyter Notebook",
}
VENDOR = ("node_modules/", "venv/", ".venv/", "site-packages/", "__pycache__/", "dist/", "build/",
          "vendor/", "__macosx/", "library/", "packages/")
MAX_ARCHIVE = 40 * 1024 * 1024


def request(url: str, token: str | None = None, body: dict | None = None, raw: bool = False):
    headers = {"User-Agent": "pixel-district-profile", "Accept": "application/vnd.github+json"}
    if token and urllib.parse.urlparse(url).hostname == "api.github.com":
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=40) as r:
        payload = r.read(MAX_ARCHIVE + 1)
    return payload if raw else json.loads(payload)


def paginate(url: str, token):
    items, page = [], 1
    while True:
        batch = request(f"{url}{'&' if '?' in url else '?'}per_page=100&page={page}", token)
        items += batch
        if len(batch) < 100:
            return items
        page += 1


def count_archive(payload: bytes) -> dict[str, int]:
    """Bytes of source code per language inside a zip. Reads the index only; nothing is extracted."""
    totals: dict[str, int] = {}
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        for info in z.infolist():
            name = info.filename.lower()
            if info.is_dir() or any(f"/{v}" in f"/{name}" for v in VENDOR) or name.endswith(".min.js"):
                continue
            language = EXTENSIONS.get(Path(name).suffix)
            if language:
                totals[language] = totals.get(language, 0) + info.file_size
    return totals


def archive_languages(full_name: str, branch: str, token, previous: dict):
    tree = request(f"{API}/repos/{full_name}/git/trees/{urllib.parse.quote(branch)}?recursive=1", token)
    zips = [e for e in tree.get("tree", []) if e["type"] == "blob" and e["path"].lower().endswith(".zip")
            and e.get("size", 0) <= MAX_ARCHIVE]
    if not zips:
        return {}, None
    key = ",".join(sorted(e["sha"] for e in zips))
    if previous.get("archive_sha") == key and previous.get("languages"):
        return previous["languages"], key
    totals: dict[str, int] = {}
    for entry in zips:
        url = f"https://raw.githubusercontent.com/{full_name}/{urllib.parse.quote(branch)}/{urllib.parse.quote(entry['path'])}"
        for language, size in count_archive(request(url, raw=True)).items():
            totals[language] = totals.get(language, 0) + size
    return totals, key


def fetch_repositories(user: str, token, previous: dict, profile_cfg: dict, errors: list):
    listing = paginate(f"{API}/users/{user}/repos?type=owner&sort=pushed", token)
    repos = {}
    for r in listing:
        if r.get("private"):
            continue
        full = r["full_name"]
        old = previous.get(full, {})
        entry = {
            "name": r["name"], "description": r.get("description") or "", "language": r.get("language"),
            "stars": r.get("stargazers_count", 0), "forks": r.get("forks_count", 0),
            "pushed_at": r.get("pushed_at"), "fork": r.get("fork", False),
            "archived": r.get("archived", False), "topics": r.get("topics", []),
            "default_branch": r.get("default_branch", "main"),
        }
        if old.get("pushed_at") == entry["pushed_at"] and "languages" in old:
            for key in ("languages", "languages_source", "archive_sha"):
                if key in old:
                    entry[key] = old[key]
        else:
            try:
                languages = request(f"{API}/repos/{full}/languages", token)
                source = "github"
                is_profile = r["name"].lower() == user.lower()
                if (not languages and not is_profile and not entry["fork"] and not entry["archived"]
                        and profile_cfg["languages"].get("count_inside_archives")):
                    languages, sha = archive_languages(full, entry["default_branch"], token, old)
                    source = "archive"
                    if sha:
                        entry["archive_sha"] = sha
                entry["languages"], entry["languages_source"] = languages, source
            except Exception as exc:  # keep what we had for this repository
                errors.append(f"languages {full}: {exc}")
                for key in ("languages", "languages_source", "archive_sha"):
                    if key in old:
                        entry[key] = old[key]
        repos[full] = entry
    return repos


def fetch_contributions(user: str, token, now: datetime):
    if not token:
        raise RuntimeError("GITHUB_TOKEN is required for the GraphQL contribution calendar")
    query = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    reply = request(f"{API}/graphql", token, {"query": query, "variables": {"login": user}})
    if reply.get("errors"):
        raise RuntimeError(reply["errors"][0].get("message", "GraphQL error"))
    calendar = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [[d["date"], d["contributionCount"]] for w in calendar["weeks"] for d in w["contributionDays"]]
    if not days:
        raise RuntimeError("empty contribution calendar")
    return {"fetched_at": now.isoformat(timespec="seconds"), "days": days}


def fetch_weather(cfg: dict, now: datetime):
    q = urllib.parse.urlencode({
        "latitude": cfg["latitude"], "longitude": cfg["longitude"],
        "current": "temperature_2m,weather_code,is_day,cloud_cover,precipitation", "timezone": "Asia/Kolkata",
    })
    current = request(f"https://api.open-meteo.com/v1/forecast?{q}")["current"]
    return {
        "fetched_at": now.isoformat(timespec="seconds"),
        "temperature_c": float(current["temperature_2m"]), "code": int(current["weather_code"]),
        "cloud_cover": int(current.get("cloud_cover", 0)),
        "precipitation": float(current.get("precipitation", 0)),
    }


def fetch(previous: dict, token: str | None) -> tuple[dict, list]:
    profile = load("profile")
    user = profile["username"]
    now = datetime.now(tz(profile["utc_offset_minutes"]))
    data = {**previous, "generated_at": now.isoformat(timespec="seconds")}
    errors: list[str] = []

    def attempt(key, fn):
        try:
            data[key] = fn()
        except Exception as exc:
            errors.append(f"{key}: {exc}")

    def account():
        u = request(f"{API}/users/{user}", token)
        return {"followers": u["followers"], "public_repos": u["public_repos"]}

    attempt("user", account)
    attempt("repos", lambda: fetch_repositories(user, token, previous.get("repos", {}), profile, errors))
    attempt("contributions", lambda: fetch_contributions(user, token, now))
    attempt("weather", lambda: fetch_weather(profile["weather"], now))
    return data, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="build/live/data/github.json")
    args = parser.parse_args()
    out = Path(args.out)
    previous = json.loads(out.read_text()) if out.exists() else {}
    data, errors = fetch(previous, os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN"))
    for line in errors:
        print(f"::warning::{line}", file=sys.stderr)
    if not data.get("repos"):
        print("::error::No repository data and no earlier snapshot; leaving assets untouched.", file=sys.stderr)
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n")
    print(f"saved {out}: {len(data['repos'])} repositories, {len(errors)} warnings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
