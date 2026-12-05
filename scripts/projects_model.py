"""Merge curated project configuration with fetched repository data."""
from __future__ import annotations

from datetime import datetime

from pixelkit import C, clean
from stats import tz

ACCENTS = ("cyan", "mint", "purple", "pink", "amber")


def resolve(config: dict, repos: dict) -> list[dict]:
    """Visible projects, newest push first. Curated text always wins over GitHub text."""
    settings = config.get("settings", {})
    excluded = {e.lower() for e in settings.get("exclude", [])}
    listed = {p["repository"].lower() for p in config.get("projects", [])}
    lookup = {k.lower(): (k, v) for k, v in (repos or {}).items()}
    result = []
    for entry in config.get("projects", []):
        key = entry["repository"].lower()
        if not entry.get("visible", True) or key in excluded:
            continue
        if repos and key not in lookup:
            continue                      # renamed, deleted or made private: never link to a 404
        result.append(_merge(entry, lookup.get(key, (None, {}))[1]))
    if settings.get("auto_include_new", True):
        for key, (full, repo) in sorted(lookup.items()):
            owner, name = key.split("/")
            if key in listed or key in excluded or owner == name or repo.get("fork") or repo.get("archived"):
                continue
            language = repo.get("language")
            result.append(_merge({
                "repository": full,
                "title": repo.get("name", name).replace("-", " ").replace("_", " "),
                "category": "New repository",
                "description": repo.get("description") or "A public repository. A curated description is coming.",
                "technologies": [language] if language else [],
                "illustration": "blueprint",
                "accent": C[ACCENTS[sum(map(ord, name)) % len(ACCENTS)]],
            }, repo))
    result.sort(key=lambda p: p["title"].lower())
    result.sort(key=lambda p: p["pushed_at"] or "", reverse=True)
    return result


def _merge(entry: dict, repo: dict) -> dict:
    return {
        "repository": entry["repository"],
        "name": entry["repository"].split("/")[-1],
        "url": f"https://github.com/{entry['repository']}",
        "title": clean(entry.get("title") or entry["repository"].split("/")[-1]),
        "category": clean(entry.get("category", "Project")),
        "description": clean(entry.get("description", "")),
        "achievement": clean(entry.get("achievement", "")),
        "technologies": [clean(t) for t in entry.get("technologies", [])],
        "illustration": entry.get("illustration", "blueprint"),
        "accent": entry.get("accent", C["cyan"]),
        "map_label": clean(entry.get("map_label", "New district")),
        "linkedin_post": entry.get("linkedin_post"),
        "language": repo.get("language"),
        "topics": repo.get("topics", []),
        "stars": repo.get("stars", 0),
        "forks": repo.get("forks", 0),
        "pushed_at": repo.get("pushed_at"),
    }


def push_date(project: dict, offset_minutes: int) -> str:
    if not project.get("pushed_at"):
        return "date unavailable"
    moment = datetime.fromisoformat(project["pushed_at"].replace("Z", "+00:00")).astimezone(tz(offset_minutes))
    return moment.strftime("%d %b %Y")
