"""Markdown to paste into a project repository's README once its LinkedIn post exists.

    python scripts/linkedin_snippet.py LinguaShield https://www.linkedin.com/posts/...

Nothing here touches other repositories. A post URL stored as `linkedin_post` in
config/projects.yml also produces docs/linkedin/<repository>.md automatically.
"""
from __future__ import annotations

import sys
from urllib.parse import urlparse

from pixelkit import ROOT, load


def valid_post(url) -> bool:
    parsed = urlparse(str(url or ""))
    host = (parsed.hostname or "").lower()
    return parsed.scheme == "https" and (host == "linkedin.com" or host.endswith(".linkedin.com")) \
        and len(parsed.path) > 1


def snippet(title: str, url: str) -> str:
    user = load("profile")["username"]
    button = f"https://raw.githubusercontent.com/{user}/{user}/main/assets/connect/linkedin-demo.gif"
    return (f"## Project demonstration\n\n"
            f"<a href=\"{url}\"><img src=\"{button}\" width=\"240\" "
            f"alt=\"Watch the {title} demonstration on LinkedIn\"></a>\n")


def write_all(projects: list[dict]):
    folder = ROOT / "docs" / "linkedin"
    wanted = {f"{p['name']}.md": snippet(p["title"], p["linkedin_post"])
              for p in projects if valid_post(p.get("linkedin_post"))}
    if folder.exists():
        for old in folder.glob("*.md"):
            if old.name not in wanted:
                old.unlink()
    for name, text in wanted.items():
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 1
    entry = next((p for p in load("projects")["projects"]
                  if p["repository"].split("/")[-1].lower() == argv[0].lower()), None)
    url = argv[1] if len(argv) > 1 else (entry or {}).get("linkedin_post")
    if not valid_post(url):
        print("Give a full https://www.linkedin.com/... post address.")
        return 1
    print(snippet((entry or {}).get("title", argv[0]), url))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
