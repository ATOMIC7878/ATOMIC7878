"""Checks run before anything is published. A failure leaves the live profile as it is."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from PIL import Image

from generate_readme import NAV_TARGETS, live_base
from linkedin_snippet import valid_post
from pixelkit import ROOT, load

MAX_ASSET = 3 * 1024 * 1024
SECRET = re.compile(r"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|"
                    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|AC[0-9a-f]{32})")


def emoji_or_dash(text: str) -> list[str]:
    return sorted({c for c in text if c in "—–" or 0x1F000 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF})


def anchor(heading: str) -> str:
    """GitHub's heading anchor algorithm for plain headings."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def check(root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    live = root / "build" / "live"
    profile, projects = load("profile"), load("projects")
    seen = set()
    for p in projects["projects"]:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", p.get("repository", "")):
            problems.append(f"projects.yml: bad repository value {p.get('repository')!r}")
        if p.get("repository", "").lower() in seen:
            problems.append(f"projects.yml: duplicate {p['repository']}")
        seen.add(p.get("repository", "").lower())
        if p.get("linkedin_post") and not valid_post(p["linkedin_post"]):
            problems.append(f"projects.yml: linkedin_post for {p['repository']} is not a LinkedIn https address")
    for path in sorted((root / "config").glob("*.yml")):
        if emoji_or_dash(path.read_text(encoding="utf-8")):
            problems.append(f"{path.name}: contains an em dash or emoji")

    readme = (root / "README.md").read_text(encoding="utf-8")
    if emoji_or_dash(readme):
        problems.append(f"README.md contains {emoji_or_dash(readme)}")
    if re.search(r"\.svg\b", readme, re.I):
        problems.append("README.md references an SVG file")
    for tag in re.findall(r"<img\b[^>]*>", readme):
        if "alt=" not in tag:
            problems.append(f"image without alt text: {tag[:80]}")
    anchors = {anchor(h) for h in re.findall(r"^##+ (.+)$", readme, re.M)}
    for _, label, target in NAV_TARGETS:
        if target not in anchors:
            problems.append(f"navigation {label}: no heading for #{target}")
    base = live_base(profile["username"]) + "/"
    for ref in re.findall(r'(?:src|srcset)="([^"]+)"', readme):
        if ref.startswith(base):
            if not (live / ref[len(base):]).exists():
                problems.append(f"missing live asset {ref[len(base):]}")
        elif not ref.startswith("http") and not (root / ref).exists():
            problems.append(f"missing file {ref}")

    for path in list((root / "assets").rglob("*.gif")) + list(live.rglob("*.gif")):
        with Image.open(path) as im:
            if getattr(im, "n_frames", 1) < 2:
                problems.append(f"{path.name}: only one frame")
            if im.info.get("loop") != 0:
                problems.append(f"{path.name}: does not loop forever")
        if path.stat().st_size > MAX_ASSET:
            problems.append(f"{path.name}: {path.stat().st_size // 1024} KB is too large")

    try:
        tracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard"],
                                          text=True).splitlines()
    except Exception:
        tracked = []
    for name in tracked:
        path = root / name
        if path.suffix in (".py", ".yml", ".yaml", ".md", ".json", ".txt", ".html") and path.is_file() \
                and not name.startswith("legacy/"):
            if SECRET.search(path.read_text(encoding="utf-8", errors="ignore")):
                problems.append(f"possible credential in {name}")
    return problems


def main() -> int:
    problems = check()
    for p in problems:
        print("FAIL", p)
    print("validation passed" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
