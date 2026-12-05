"""Activity dashboard (26 weeks) and the language districts."""
from __future__ import annotations

from pathlib import Path

from PIL import ImageDraw

from generate_projects import language_color
from pixelkit import C, animate, code_icon, fit, font, icon, mix, panel, rgb, tau, text_w, wrap
from stats import percent_label

CODES = {"Python": "PY", "JavaScript": "JS", "TypeScript": "TS", "HTML": "<>", "CSS": "#", "C#": "C#",
         "C++": "C+", "C": "C", "Java": "JV", "Kotlin": "KT", "PHP": "PHP", "Solidity": "SOL",
         "ShaderLab": "SL", "HLSL": "HL", "Shell": "SH", "Batchfile": "BAT", "Dockerfile": "DK",
         "ASP.NET": "ASP", "Jupyter Notebook": "NB", "Other": "..."}


def stat_items(summary, user, repos) -> list[tuple[str, str, str, str]]:
    """(label, value, note, accent). Missing data reads n/a, never zero."""
    na = "n/a"
    stars = sum(r.get("stars", 0) for r in repos.values() if not r.get("fork")) if repos else None
    s = summary or {}

    def value(v):
        return na if v is None else f"{v:,}"

    if not summary:
        change_note = "data unavailable"
    elif s["change"] is None:
        change_note = "no earlier activity to compare"
    else:
        change_note = f"{s['change']:+.0f}% vs the 30 days before"
    days = lambda v: na if v is None else f"{v} day{'' if v == 1 else 's'}"
    this_week = s["weeks"][-1]["count"] if summary else None
    return [
        ("PUBLIC REPOS", value((user or {}).get("public_repos")), "on this account", C["cyan"]),
        ("FOLLOWERS", value((user or {}).get("followers")), "right now", C["pink"]),
        ("STARS RECEIVED", value(stars), "across own repositories", C["amber"]),
        ("THIS WEEK", value(this_week), "contributions since Sunday", C["purple"]),
        ("LAST 30 DAYS", value(s.get("last30")), change_note, C["mint"]),
        ("PAST YEAR", value(s.get("year")), "contributions in calendar", C["cyan"]),
        ("CURRENT STREAK", days(s.get("current_streak")), "consecutive active days", C["amber"]),
        ("LONGEST STREAK", days(s.get("longest_streak")), "within the past year", C["pink"]),
    ]


def moving_average(values, span=4):
    return [sum(values[max(0, i - span + 1): i + 1]) / min(span, i + 1) for i in range(len(values))]


def activity(summary, user, repos, out: Path, mobile: bool):
    W = 720 if mobile else 1660
    cols = 2 if mobile else 4
    pad, gap = 28, 16
    tw = (W - pad * 2 - gap * (cols - 1)) // cols
    th = 150
    rows = 8 // cols
    chart_top = 108 + rows * (th + gap) + 20
    chart_h = 300
    H = chart_top + chart_h + 190
    base = panel(W, H, C["amber"], step=4)
    d = ImageDraw.Draw(base)
    d.text((pad, 48), "ACTIVITY EXCHANGE", font=font("pixelb", 36), fill=rgb(C["text"]), anchor="lm")
    asof = f"Data as of {summary['as_of']:%d %b %Y}" if summary else "Contribution data unavailable"
    d.text((pad if mobile else W - pad, 86 if mobile else 48), asof, font=font("mono", 22 if mobile else 26),
           fill=rgb(C["muted"]), anchor="lm" if mobile else "rm")
    for i, (label, value, note, accent) in enumerate(stat_items(summary, user, repos)):
        x = pad + (i % cols) * (tw + gap)
        y = 108 + (i // cols) * (th + gap)
        d.rectangle([x, y, x + tw, y + th], fill=rgb(C["midnight"]))
        d.rectangle([x, y, x + 4, y + th], fill=rgb(accent))
        d.text((x + 22, y + 18), label, font=font("mono", 23), fill=rgb(C["muted"]))
        d.text((x + 22, y + 52), value, font=fit(value, "bold", 52, tw - 40, floor=30), fill=rgb(C["text"]))
        d.text((x + 22, y + th - 30), note, font=fit(note, "body", 22, tw - 34, floor=17), fill=rgb(accent),
               anchor="lm")

    weeks = summary["weeks"][-26:] if summary else []
    d.text((pad, chart_top), "WEEKLY CONTRIBUTIONS / LAST 26 WEEKS", font=font("monob", 24), fill=rgb(C["amber"]))
    left, right = pad + 60, W - pad
    floor = chart_top + 52 + chart_h
    top = chart_top + 66
    peak = max([w["count"] for w in weeks] + [0])
    scale_max = max(4, peak if peak % 4 == 0 else peak + 4 - peak % 4)
    for k in range(5):
        y = floor - (floor - top) * k // 4
        d.rectangle([left, y, right, y], fill=rgb("#25335C"))
        d.text((left - 14, y), str(scale_max * k // 4), font=font("mono", 22), fill=rgb(C["muted"]), anchor="rm")
    step = (right - left) / 26
    bars = []
    last_label_x = -999
    for i, week in enumerate(weeks):
        x0 = int(left + i * step + step * .16) + (26 - len(weeks)) * int(step)
        x1 = int(x0 + step * .68)
        h = round((floor - top) * week["count"] / scale_max)
        if week["count"]:
            h = max(4, h)
            partial = week["days"] < 7 and i == len(weeks) - 1
            d.rectangle([x0, floor - h, x1, floor], fill=mix(C["mint"], C["midnight"], .45 if partial else .25))
            d.rectangle([x0, floor - h, x1, floor - h + 3], fill=rgb(C["mint"]))
            bars.append((i, x0, x1, floor - h))
        else:
            d.rectangle([x0, floor - 3, x1, floor], fill=rgb("#42528A"))
        first = week["start"]
        previous = weeks[i - 1]["start"] if i else None
        if (previous is None or first.month != previous.month) and x0 - last_label_x > 62:
            d.text((x0, floor + 12), first.strftime("%b"), font=font("mono", 22), fill=rgb(C["muted"]))
            last_label_x = x0
    points = []
    if weeks:
        for i, v in enumerate(moving_average([w["count"] for w in weeks])):
            x = left + (26 - len(weeks)) * int(step) + i * step + step / 2
            points.append((x, floor - (floor - top) * v / scale_max))
        d.line(points, fill=rgb(C["amber"]), width=3)
    else:
        d.text(((left + right) / 2, (top + floor) / 2), "No contribution data yet", font=font("body", 30),
               fill=rgb(C["muted"]), anchor="mm")
    ly = floor + 62
    d.rectangle([pad, ly - 8, pad + 22, ly + 8], fill=mix(C["mint"], C["midnight"], .25))
    d.text((pad + 32, ly), "week total", font=font("mono", 22), fill=rgb(C["text"]), anchor="lm")
    d.rectangle([pad + 200, ly - 2, pad + 236, ly + 2], fill=rgb(C["amber"]))
    d.text((pad + 246, ly), "4-week average", font=font("mono", 22), fill=rgb(C["text"]), anchor="lm")
    d.text((pad, ly + 32), "The last bar is the current week and may still grow.", font=font("body", 22),
           fill=rgb(C["muted"]), anchor="lm")

    def render(t):
        img = base.copy()
        d = ImageDraw.Draw(img)
        for i, x0, x1, ytop in bars:
            for wy in range(ytop + 12, floor - 8, 18):
                for wx in range(x0 + 6, x1 - 6, 14):
                    if tau(t, 1, (wx * 7 + wy * 3) % 97 / 97) > .35:
                        d.rectangle([wx, wy, wx + 5, wy + 6], fill=rgb(C["amber"]))
        if points:                                  # a light travels along the average line
            seg = t * (len(points) - 1)
            i = min(int(seg), len(points) - 2) if len(points) > 1 else 0
            if len(points) > 1:
                (ax, ay), (bx, by) = points[i], points[i + 1]
                x, y = ax + (bx - ax) * (seg - i), ay + (by - ay) * (seg - i)
                d.rectangle([x - 5, y - 5, x + 5, y + 5], fill=rgb(C["text"]))
        return img

    name = "dashboard-mobile" if mobile else "dashboard"
    animate(60, render, out / "activity" / f"{name}.gif", 100, step=4, colors=96,
            still=out / "activity" / f"{name}.png")


def language_footnote(shares) -> str:
    if not shares["rows"]:
        return "No language data is available yet."
    note = (f"Share of source-code bytes in {len(shares['repositories'])} public repositories. "
            "It describes code volume, not skill level. Profile repository, forks and archived "
            "repositories are excluded.")
    if shares["from_archive"]:
        note += f" {len(shares['from_archive'])} projects are counted from source files inside their ZIP archives."
    return note


def languages(shares, out: Path, mobile: bool):
    W = 720 if mobile else 1660
    pad = 28
    rows = shares["rows"]
    row_h = 108 if mobile else 74
    foot = wrap(language_footnote(shares), font("body", 23 if mobile else 25), W - pad * 2)
    H = 100 + max(1, len(rows)) * row_h + 24 + len(foot) * 34 + 20
    base = panel(W, H, C["mint"], step=4)
    d = ImageDraw.Draw(base)
    d.text((pad, 48), "LANGUAGE DISTRICTS", font=font("pixelb", 36), fill=rgb(C["text"]), anchor="lm")
    meters = []
    for i, row in enumerate(rows):
        y = 94 + i * row_h
        color = language_color(row["name"])
        code_icon(d, pad, y + 4, CODES.get(row["name"], row["name"][:2].upper()), color, 52)
        name_f = font("semi", 30)
        value = percent_label(row["percent"])
        if mobile:
            d.text((pad + 72, y + 18), row["name"], font=name_f, fill=rgb(C["text"]), anchor="lm")
            d.text((W - pad, y + 18), value, font=font("monob", 28), fill=rgb(C["text"]), anchor="rm")
            x0, x1, my = pad + 72, W - pad, y + 42
        else:
            d.text((pad + 76, y + 30), row["name"], font=name_f, fill=rgb(C["text"]), anchor="lm")
            d.text((W - pad, y + 30), value, font=font("monob", 30), fill=rgb(C["text"]), anchor="rm")
            x0, x1, my = pad + 380, W - pad - 150, y + 16
        d.rectangle([x0, my, x1, my + 28], fill=rgb("#1B2752"))
        fill = max(3, round((x1 - x0) * row["percent"] / 100))
        d.rectangle([x0, my, x0 + fill, my + 28], fill=rgb(color))
        for gx in range(x0 + 16, x1, 18):          # window-like segments
            d.rectangle([gx, my, gx + 2, my + 28], fill=rgb(C["navy"]))
        meters.append((x0, my, fill, color))
    if not rows:
        d.text((pad, 128), "Waiting for language data from GitHub.", font=font("body", 30), fill=rgb(C["muted"]))
    y = 94 + max(1, len(rows)) * row_h + 18
    for line in foot:
        d.text((pad, y), line, font=font("body", 23 if mobile else 25), fill=rgb(C["muted"]))
        y += 34

    def render(t):
        img = base.copy()
        d = ImageDraw.Draw(img)
        for i, (x0, my, fill, color) in enumerate(meters):
            head = x0 + int(((t + i * .11) % 1.0) * (fill + 30)) - 15
            a, b = max(x0, head - 12), min(x0 + fill, head)
            if b > a:
                d.rectangle([a, my + 4, b, my + 24], fill=mix(color, "#FFFFFF", .55))
        return img

    name = "languages-mobile" if mobile else "languages"
    animate(48, render, out / "activity" / f"{name}.gif", 100, step=4, colors=64,
            still=out / "activity" / f"{name}.png")
