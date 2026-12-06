"""Fill the marked regions of README.md. Everything outside the markers is left untouched."""
from __future__ import annotations

import html
import re
from pathlib import Path

from generate_static import journey_files, skill_files
from pixelkit import ROOT, clean, load, slug
from projects_model import push_date
from stats import percent_label

NAV_TARGETS = [("about", "ABOUT", "about-me"), ("skills", "SKILLS", "tech-stack--skills"),
               ("projects", "PROJECTS", "projects"), ("activity", "ACTIVITY", "github-activity"),
               ("journey", "JOURNEY", "journey"), ("connect", "CONNECT", "connect")]
LIVE_BRANCH = "profile-assets"


def live_base(username: str) -> str:
    return f"https://raw.githubusercontent.com/{username}/{username}/{LIVE_BRANCH}"


def esc(text: str) -> str:
    return html.escape(clean(text), quote=True)


def picture(stem: str, alt: str, width: str = "100%", mobile: bool = True) -> str:
    """Animated by default, a still frame for reduced motion, a separate layout on narrow screens."""
    sources = []
    if mobile:
        sources += [f'<source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="{stem}-mobile.png">']
    sources += [f'<source media="(prefers-reduced-motion: reduce)" srcset="{stem}.png">']
    if mobile:
        sources += [f'<source media="(max-width: 600px)" srcset="{stem}-mobile.gif">']
    return f'<picture>{"".join(sources)}<img src="{stem}.gif" width="{width}" alt="{esc(alt)}"></picture>'


def block(markup: str, link: str | None = None, center: bool = True) -> str:
    if link:
        markup = f'<a href="{html.escape(link)}">{markup}</a>'
    return f'<p align="center">{markup}</p>' if center else f"<p>{markup}</p>"


def hero(profile) -> str:
    titles = " and ".join(t.title() for t in profile["titles"])
    return block(picture("assets/hero/hero",
                         f"{profile['name'].upper()} in neon lights over a rainy pixel-art Mumbai night, seen from a "
                         f"rooftop desk. Titles: {titles}.", mobile=False))


def navigation() -> str:
    buttons = "\n".join(
        f'<a href="#{anchor}">{picture(f"assets/navigation/{key}", label, width="124", mobile=False)}</a>'
        for key, label, anchor in NAV_TARGETS)
    return f'<p align="center">\n{buttons}\n</p>'


def about(profile) -> str:
    alt = (f"Identity card. {profile['name']}, {profile['username']}, {profile['location']}, "
           f"{profile['education']}. Focus: {', '.join(t.title() for t in profile['titles'])}.")
    parts = [block(picture("assets/about/identity", alt)), ""]
    if profile.get("show_avatar", True):
        parts.append(f'<img align="right" src="https://github.com/{profile["username"]}.png?size=220" width="110" '
                     f'alt="GitHub avatar of {esc(profile["username"])}">')
        parts.append("")
    parts += ["\n\n".join(clean(p) for p in profile["about"])]
    return "\n".join(parts)


def skills(cfg) -> str:
    parts = ["Self-reported skills. What GitHub detects in my repositories is shown separately below.", ""]
    for key, cat in skill_files(cfg):
        names = ", ".join(i["n"] for i in cat["items"])
        stem = f"assets/skills/{key}"
        parts.append(f'<p align="center"><picture><source media="(max-width: 600px)" srcset="{stem}-mobile.png">'
                     f'<img src="{stem}.png" width="100%" alt="{esc(cat["name"])}: {esc(names)}"></picture></p>')
    parts += ["", "<details>", "<summary>Skills as text</summary>", ""]
    parts += [f"- **{clean(c['name'])}:** {', '.join(i['n'] for i in c['items'])}" for c in cfg["categories"]]
    parts += ["", "</details>"]
    return "\n".join(parts)


def languages(profile) -> str:
    base = live_base(profile["username"])
    return "\n".join([
        "### Detected on GitHub", "",
        block(picture(f"{base}/activity/languages",
                      "Language districts: share of source-code bytes by language across public repositories. "
                      "The figures are listed in the text version linked below.")),
        "",
        f"Percentages measure code volume, not expertise. [Read the figures as text]"
        f"(https://github.com/{profile['username']}/{profile['username']}/blob/{LIVE_BRANCH}/SUMMARY.md).",
    ])


def projects(profile, resolved) -> str:
    base = live_base(profile["username"])
    parts = ["Newest push first. Select a card to open its repository.", ""]
    for p in resolved:
        alt = f"{p['title']}: {p['description']}"
        if p["achievement"]:
            alt += f" {p['achievement']}."
        parts.append(block(picture(f"{base}/projects/{slug(p['name'])}", alt), link=p["url"]))
    parts += ["", "### Pixel District Transit Map", "",
              block(picture(f"{base}/map/transit",
                            "Transit map of the projects. Coloured lines join projects that share a technology.")),
              "", "<details>", "<summary>Projects as text</summary>", ""]
    for p in resolved:
        extra = f" {p['achievement']}." if p["achievement"] else ""
        tech = f" _{', '.join(p['technologies'])}._" if p["technologies"] else ""
        parts.append(f"- [{p['title']}]({p['url']}): {p['description']}{extra}{tech}")
    parts += ["", "</details>"]
    return "\n".join(parts)


def activity(profile) -> str:
    user, base = profile["username"], live_base(profile["username"])
    return "\n".join([
        block(picture(f"{base}/activity/dashboard",
                      "Activity dashboard: repositories, followers, stars, contribution totals, streaks and a "
                      "26-week chart of weekly contributions."), link=f"https://github.com/{user}?tab=overview"),
        "", "### Living Contribution City", "",
        block(picture(f"{base}/city/city",
                      "Animated pixel city with one building for each week of the past year. Building height is "
                      "proportional to that week's contributions; empty lots are weeks with none."),
              link=f"https://github.com/{user}?tab=overview"),
        "",
        f"Refreshed about every six hours by GitHub Actions, so it is a recent snapshot rather than a live feed. "
        f"Weather by [Open-Meteo](https://open-meteo.com/) for Mumbai. "
        f"[Read the figures as text](https://github.com/{user}/{user}/blob/{LIVE_BRANCH}/SUMMARY.md).",
    ])


def journey(cfg) -> str:
    pieces = []
    for key, m in journey_files(cfg):
        image = picture(f"assets/journey/{key}", f"{m['title']}: {m['text']}")
        if m.get("repository"):
            image = f'<a href="https://github.com/{m["repository"]}">{image}</a>'
        pieces.append(image)
    return '<p align="center">\n' + "\n".join(pieces) + "\n</p>"


def testing(cfg) -> str:
    """Empty unless switched on and at least one real item with a title and link exists."""
    items = [i for i in cfg.get("items") or [] if i.get("title") and i.get("url")]
    if not cfg.get("enabled") or not items:
        return ""
    lines = [f"## {clean(cfg.get('title', 'Software Testing Portfolio'))}", ""]
    if cfg.get("intro"):
        lines += [clean(cfg["intro"]), ""]
    for i in items:
        line = f"- [{clean(i['title'])}]({i['url']})"
        if i.get("type"):
            line += f" ({clean(i['type'])})"
        if i.get("description"):
            line += f": {clean(i['description'])}"
        if i.get("linkedin_post"):
            line += f" [LinkedIn demonstration]({i['linkedin_post']})"
        lines.append(line)
    return "\n".join(lines)


def connect(profile) -> str:
    c = profile["contact"]
    links = [("github", "GitHub profile", c["github"]), ("linkedin", "LinkedIn profile", c["linkedin"]),
             ("email", f"Email {c['email']}", f"https://mail.google.com/mail/?view=cm&fs=1&to={c['email']}")]
    buttons = "\n".join(
        f'<a href="{html.escape(url)}">{picture(f"assets/connect/{key}", label, width="200", mobile=False)}</a>'
        for key, label, url in links)
    return "\n".join([
        block(picture("assets/connect/station", "Rooftop communication station with a dish, mast and terminal.")),
        "", f'<p align="center">{clean(c["invitation"])}</p>', "",
        f'<p align="center">\n{buttons}\n</p>',
    ])


def divider(name: str) -> str:
    return (f'<p align="center"><picture><source media="(prefers-reduced-motion: reduce)" '
            f'srcset="assets/dividers/blank.png"><img src="assets/dividers/{name}.gif" width="100%" alt=""></picture></p>')


def sections(resolved) -> dict[str, str]:
    profile = load("profile")
    dividers = ["train", "pulse", "traffic", "meteor", "pulse"]
    out = {
        "hero": hero(profile), "navigation": navigation(), "about": about(profile),
        "skills": skills(load("skills")), "languages": languages(profile),
        "projects": projects(profile, resolved), "activity": activity(profile),
        "journey": journey(load("journey")), "testing": testing(load("testing")), "connect": connect(profile),
    }
    out.update({f"divider-{i + 1}": divider(n) for i, n in enumerate(dividers)})
    return out


def fill(document: str, blocks: dict[str, str]) -> str:
    for name, body in blocks.items():
        pattern = re.compile(rf"(<!-- PD:{re.escape(name)}:start -->)(.*?)(<!-- PD:{re.escape(name)}:end -->)", re.S)
        middle = f"\n{body}\n" if body else "\n"
        document = pattern.sub(lambda m: m.group(1) + middle + m.group(3), document, count=1)
    return document


def build(resolved, root: Path = ROOT) -> str:
    readme = root / "README.md"
    template = (ROOT / "templates" / "README.template.md").read_text(encoding="utf-8")
    current = readme.read_text(encoding="utf-8") if readme.exists() else ""
    document = current if "<!-- PD:hero:start -->" in current else template
    updated = fill(document, sections(resolved))
    if updated != current:
        readme.write_text(updated, encoding="utf-8")
    return updated


# ------------------------------------------------------------------ text version of the live figures
def summary_markdown(data, summary, shares, resolved, environment, offset: int) -> str:
    from generate_activity import language_footnote, stat_items

    lines = ["# Profile figures as text", "",
             f"Generated {data.get('generated_at', 'unknown')} (Asia/Kolkata). A snapshot, not a live feed.", "",
             "## GitHub activity", ""]
    if summary:
        lines += [f"Contribution data as of {summary['as_of']:%d %b %Y}.", ""]
    lines += ["| Measure | Value | Note |", "| --- | --- | --- |"]
    for label, value, note, _ in stat_items(summary, data.get("user"), data.get("repos", {})):
        lines.append(f"| {label.title()} | {value} | {note} |")
    if summary:
        lines += ["", "## Weekly contributions, last 26 weeks", "", "| Week starting | Contributions |", "| --- | --- |"]
        lines += [f"| {w['start']:%d %b %Y} | {w['count']} |" for w in summary["weeks"][-26:]]
    lines += ["", "## Languages", "", language_footnote(shares), "", "| Language | Share |", "| --- | --- |"]
    lines += [f"| {r['name']} | {percent_label(r['percent'])} |" for r in shares["rows"]]
    lines += ["", "## Projects by latest push", "", "| Project | Last push |", "| --- | --- |"]
    lines += [f"| [{p['title']}]({p['url']}) | {push_date(p, offset)} |" for p in resolved]
    lines += ["", "## Mumbai snapshot", "", f"{environment['stamp']:%d %b %Y, %H:%M} IST: {environment['text']}.", ""]
    return "\n".join(lines)
