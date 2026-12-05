"""Generate everything. Artwork is rebuilt only when its inputs change.

    python scripts/fetch_github.py          # refresh data (needs GITHUB_TOKEN for contributions)
    python scripts/build.py                 # draw changed assets and update README.md
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import PIL

import generate_activity
import generate_banner
import generate_city
import generate_projects
import generate_readme
import generate_static
import linkedin_snippet
import projects_model
import stats
from pixelkit import ROOT, canvas, load, save_png, slug

ASSETS = ROOT / "assets"
LIVE = ROOT / "build" / "live"
SCRIPTS = ROOT / "scripts"


def digest(files: list[str], extra=None) -> str:
    h = hashlib.sha256(PIL.__version__.encode())
    for name in files:
        h.update((ROOT / name).read_bytes())
    for font_file in sorted((ASSETS / "fonts").glob("*.ttf")):
        h.update(font_file.read_bytes())
    if extra is not None:
        h.update(json.dumps(extra, sort_keys=True, default=str).encode())
    return h.hexdigest()[:20]


class Cache:
    def __init__(self, path: Path, base: Path, force: bool):
        self.path, self.base, self.force = path, base, force
        self.data = json.loads(path.read_text()) if path.exists() else {}
        self.seen: set[str] = set()

    def run(self, key: str, stamp: str, outputs: list[str], make) -> bool:
        self.seen.add(key)
        fresh = (not self.force and self.data.get(key) == stamp and all((self.base / o).exists() for o in outputs))
        if fresh:
            return False
        make()
        self.data[key] = stamp
        print("built", key)
        return True

    def save(self):
        self.data = {k: v for k, v in self.data.items() if k in self.seen}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(self.data, indent=1, sort_keys=True) + "\n"
        if not self.path.exists() or self.path.read_text() != text:
            self.path.write_text(text)


def prune(folder: Path, keep: set[str]):
    """Remove generated images that no longer correspond to any configured item."""
    if folder.exists():
        for item in folder.iterdir():
            if item.suffix in (".gif", ".png") and item.name not in keep:
                item.unlink()
                print("removed stale", item.name)


def pair(stem: str, mobile: bool = True) -> list[str]:
    names = [f"{stem}.gif", f"{stem}.png"]
    if mobile:
        names += [f"{stem}-mobile.gif", f"{stem}-mobile.png"]
    return names


def build_static(force: bool):
    cache = Cache(ASSETS / "manifest.json", ASSETS, force)
    base = ["scripts/pixelkit.py", "config/theme.yml"]
    static = base + ["scripts/generate_static.py"]
    cache.run("hero", digest(base + ["scripts/generate_banner.py"],
                             {k: load("profile")[k] for k in ("name", "titles")}),
              pair("hero/hero", False), lambda: generate_banner.build(ASSETS))
    nav = [n for label, *_ in generate_static.NAV for n in pair(f"navigation/{label.lower()}", False)]
    cache.run("navigation", digest(static), nav, lambda: generate_static.navigation(ASSETS))
    contact = [n for k in ("github", "linkedin", "email", "linkedin-demo") for n in pair(f"connect/{k}", False)]
    cache.run("contact", digest(static), contact, lambda: generate_static.contact_buttons(ASSETS))
    cache.run("station", digest(static), pair("connect/station"), lambda: generate_static.connect_station(ASSETS))

    def make_dividers():
        generate_static.dividers(ASSETS)
        save_png(canvas(1680, 8, "#0D1526"), ASSETS / "dividers" / "blank.png")

    cache.run("dividers", digest(static),
              [f"dividers/{n}.gif" for n in ("train", "pulse", "meteor", "traffic")] + ["dividers/blank.png"],
              make_dividers)
    cache.run("identity", digest(static, load("profile")), pair("about/identity"),
              lambda: generate_static.identity(ASSETS))
    skill_cfg = load("skills")
    skill_out = [f"skills/{k}{s}.png" for k, _ in generate_static.skill_files(skill_cfg) for s in ("", "-mobile")]
    cache.run("skills", digest(static, skill_cfg), skill_out, lambda: generate_static.skills(ASSETS))
    prune(ASSETS / "skills", {Path(o).name for o in skill_out})
    journey_cfg = load("journey")
    journey_out = [n for k, _ in generate_static.journey_files(journey_cfg) for n in pair(f"journey/{k}")]
    cache.run("journey", digest(static, journey_cfg), journey_out, lambda: generate_static.journey(ASSETS))
    prune(ASSETS / "journey", {Path(o).name for o in journey_out})
    cache.run("icons", digest(base), ["icons/bug.png"], lambda: generate_static.icon_files(ASSETS))
    cache.save()


def build_live(data: dict, resolved: list, force: bool):
    profile = load("profile")
    offset = profile["utc_offset_minutes"]
    cache = Cache(LIVE / "data" / "manifest.json", LIVE, force)
    base = ["scripts/pixelkit.py", "config/theme.yml"]
    cards = base + ["scripts/generate_projects.py", "scripts/illustrations.py", "scripts/projects_model.py"]
    keep = set()
    for p in resolved:
        stem = f"projects/{slug(p['name'])}"
        keep |= {Path(n).name for n in pair(stem)}
        visible = {k: v for k, v in p.items() if k not in ("pushed_at", "linkedin_post", "topics")}
        visible["date"] = projects_model.push_date(p, offset)
        cache.run(stem, digest(cards, visible), pair(stem),
                  lambda p=p: [generate_projects.project_card(p, LIVE, m, offset) for m in (False, True)])
    prune(LIVE / "projects", keep)

    map_input = [[p["title"], p["map_label"], p["accent"], p["technologies"], p["language"], p["topics"]]
                 for p in resolved]
    cache.run("map", digest(cards, map_input), pair("map/transit"),
              lambda: [generate_projects.transit_map(resolved, LIVE, m) for m in (False, True)])

    contributions = data.get("contributions")
    summary = stats.summary(contributions, stats.as_of_date(contributions, offset))
    lang = profile["languages"]
    shares = stats.language_shares(data.get("repos", {}), lang["exclude_repositories"],
                                   lang["exclude_by_repository"], lang["max_rows"])
    act = base + ["scripts/generate_activity.py", "scripts/stats.py"]
    figures = [summary, [v[:3] for v in generate_activity.stat_items(summary, data.get("user"), data.get("repos", {}))]]
    cache.run("dashboard", digest(act, figures), pair("activity/dashboard"),
              lambda: [generate_activity.activity(summary, data.get("user"), data.get("repos", {}), LIVE, m)
                       for m in (False, True)])
    cache.run("languages", digest(act, shares), pair("activity/languages"),
              lambda: [generate_activity.languages(shares, LIVE, m) for m in (False, True)])
    generated = data["generated_at"]
    environment = generate_city.environment(data.get("weather"), generated)
    cache.run("city", digest(base + ["scripts/generate_city.py"], [summary, data.get("weather"), generated]),
              pair("city/city"),
              lambda: [generate_city.city(summary, data.get("weather"), generated, LIVE, m) for m in (False, True)])
    (LIVE / "SUMMARY.md").write_text(
        generate_readme.summary_markdown(data, summary, shares, resolved, environment, offset), encoding="utf-8")
    cache.save()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="redraw everything")
    parser.add_argument("--static-only", action="store_true", help="skip data-driven artwork and README")
    args = parser.parse_args()
    build_static(args.force)
    if args.static_only:
        return 0
    snapshot = LIVE / "data" / "github.json"
    if not snapshot.exists():
        print("No data snapshot. Run scripts/fetch_github.py first.")
        return 1
    data = json.loads(snapshot.read_text())
    resolved = projects_model.resolve(load("projects"), data.get("repos", {}))
    build_live(data, resolved, args.force)
    generate_readme.build(resolved)
    linkedin_snippet.write_all(resolved)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
