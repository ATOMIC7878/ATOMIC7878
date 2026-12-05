"""Project cards (one linked image per repository) and the Pixel District transit map."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

import illustrations
from pixelkit import (ANIM, C, animate, canvas, fit, font, icon, load, mix, panel, rgb, rounded, slug,
                      text_w, upscale, wrap)
from projects_model import push_date

LANGUAGE_COLORS = {
    "Python": "#4B8BBE", "JavaScript": "#F1E05A", "TypeScript": "#3178C6", "HTML": "#E34C26",
    "CSS": "#8A63D2", "C#": "#2DA44E", "C++": "#F34B7D", "C": "#9AA5B1", "Java": "#D08B3E",
    "Kotlin": "#A97BFF", "PHP": "#7F8FD0", "Solidity": "#B8B8C8", "ShaderLab": "#4AC1D8",
    "HLSL": "#AACE60", "Shell": "#89E051", "Batchfile": "#C1F12E", "Dockerfile": "#5A8DA8",
    "R": "#58A6E8", "SQL": "#E38C00", "ASP.NET": "#9400FF", "Jupyter Notebook": "#DA5B0B",
    "Other": "#8B96AD",
}


def language_color(name):
    return LANGUAGE_COLORS.get(name, "#8B96AD")


def _chips(d, x, y, max_x, items, accent, f, height, max_rows) -> None:
    cx, cy, row = x, y, 0
    for i, item in enumerate(items):
        label = item.upper()
        w = text_w(label, f) + 26
        if cx + w > max_x:
            cx, cy, row = x, cy + height + 10, row + 1
            if row >= max_rows:
                break
        d.rectangle([cx, cy, cx + w, cy + height], fill=rgb(C["midnight"]))
        d.rectangle([cx, cy + height - 2, cx + w, cy + height], fill=mix(accent, C["midnight"], .35))
        d.text((cx + 13, cy + height / 2 - 1), label, font=f, fill=rgb(C["text"]), anchor="lm")
        cx += w + 10


def card_layers(p: dict, mobile: bool, offset: int):
    """Static card body plus the position and size of the animated scene."""
    accent = p["accent"]
    pad = 32
    if mobile:
        W, art_w, art_s = 720, 164, 4
        tx, room = pad, W - pad * 2
        art_h = illustrations.H * art_s
        top = art_h + 52
    else:
        W, art_w, art_s = 1660, 144, 4
        tx = 36 + art_w * art_s + 40
        room = W - tx - 40
        top = 36

    title_f = fit(p["title"].upper(), "pixelb", 46 if mobile else 52, room - (0 if mobile else 60), floor=26)
    desc_f = font("body", 28 if mobile else 32)
    leading = 40 if mobile else 43
    desc = wrap(p["description"], desc_f, room)
    achievement = wrap(p["achievement"], font("semi", 25 if mobile else 28), room - 36) if p["achievement"] else []
    chip_f = font("monob", 23 if mobile else 24)
    chip_h = 38
    # measure chip rows
    cx, rows = 0, 1
    for t in p["technologies"]:
        w = text_w(t.upper(), chip_f) + 36
        if cx + w > room + 10:
            rows, cx = rows + 1, 0
        cx += w
    rows = min(rows, 3) if p["technologies"] else 0

    H = (top + 40 + 62 + len(desc) * leading + (len(achievement) * 36 + 14 if achievement else 0)
         + rows * (chip_h + 10) + 98)
    if not mobile:
        H = max(H, illustrations.H * art_s + 72)
    base = panel(W, H, accent, step=4)
    d = ImageDraw.Draw(base)

    y = top
    category = p["category"].upper()
    d.text((tx, y), category, font=fit(category, "mono", 23 if mobile else 24, room - 60, floor=16),
           fill=rgb(accent))
    icon(d, W - pad - 33, y - 4 if mobile else y, "open", accent, 3)
    y += 40
    d.text((tx, y), p["title"].upper(), font=title_f, fill=rgb(C["text"]))
    y += 70
    for line in desc:
        d.text((tx, y), line, font=desc_f, fill=rgb(C["muted"]))
        y += leading
    if achievement:
        y += 6
        icon(d, tx, y + 3, "trophy", C["amber"], 2)
        for line in achievement:
            d.text((tx + 36, y), line, font=font("semi", 25 if mobile else 28), fill=rgb(C["amber"]))
            y += 36
        y += 8
    y += 12
    _chips(d, tx, y, tx + room, p["technologies"], accent, chip_f, chip_h, 3)

    # footer: language, stars and forks on the left, latest push on the right
    fy = H - 46
    d.rectangle([tx, fy - 30, W - pad - 8, fy - 29], fill=rgb("#26355F"))
    foot = font("mono", 22 if mobile else 26)
    x = tx
    if p["language"]:
        d.rectangle([x, fy - 8, x + 15, fy + 7], fill=rgb(language_color(p["language"])))
        d.text((x + 26, fy), p["language"], font=foot, fill=rgb(C["text"]), anchor="lm")
        x += 26 + text_w(p["language"], foot) + 30
    for key, ic in (("stars", "star"), ("forks", "fork")):
        if p[key]:
            icon(d, int(x), fy - 11, ic, C["amber"] if key == "stars" else C["muted"], 2)
            d.text((x + 32, fy), str(p[key]), font=foot, fill=rgb(C["text"]), anchor="lm")
            x += 32 + text_w(str(p[key]), foot) + 30
    when = push_date(p, offset)
    d.text((W - pad - 8, fy), f"Last push {when}" if p["pushed_at"] else when, font=foot,
           fill=rgb(C["muted"]), anchor="rm")
    art_xy = ((W - art_w * art_s) // 2, 24) if mobile else (36, (H - illustrations.H * art_s) // 2)
    return base, art_xy, art_w, art_s


def project_card(p: dict, out: Path, mobile: bool, offset: int):
    base, art_xy, art_w, art_s = card_layers(p, mobile, offset)

    def render(t):
        img = base.copy()
        img.paste(upscale(illustrations.render(p["illustration"], t, p["accent"], art_w), art_s), art_xy)
        return img

    name = slug(p["name"]) + ("-mobile" if mobile else "")
    frames = round(ANIM["panel_seconds"] * 1000 / ANIM["panel_frame_ms"])
    animate(frames, render, out / "projects" / f"{name}.gif", ANIM["panel_frame_ms"], step=4, colors=128,
            still=out / "projects" / f"{name}.png")


# ------------------------------------------------------------------ transit map
GROUP_LINES = ("Python", "JavaScript", "Machine Learning", "Node.js", "React", "FastAPI", "MongoDB",
               "TypeScript", "JWT", "C++", "C#")


def connections(projects: list[dict], limit: int = 6) -> list[dict]:
    """Technologies, languages and topics shared by two or more projects.

    Entries linking exactly the same set of projects are merged into one line.
    """
    members: dict[str, list[int]] = {}
    labels: dict[str, str] = {}
    for i, p in enumerate(projects):
        tags = list(p["technologies"]) + ([p["language"]] if p["language"] in p["technologies"] else [])
        tags += [t.replace("-", " ") for t in p.get("topics", [])]
        for tag in {t.lower(): t for t in tags}.values():
            key = tag.lower()
            labels.setdefault(key, tag)
            members.setdefault(key, []).append(i)
    grouped: dict[tuple, list[str]] = {}
    preferred = [g.lower() for g in GROUP_LINES]
    for key in sorted(members, key=lambda k: (preferred.index(k) if k in preferred else 99, k)):
        if len(members[key]) > 1:
            grouped.setdefault(tuple(members[key]), []).append(labels[key])
    ordered = sorted(grouped.items(), key=lambda kv: (-len(kv[0]), -len(kv[1]), kv[1][0].lower()))
    return [{"label": " + ".join(v[:3]), "stations": list(k)} for k, v in ordered[:limit]]


LINE_COLORS = ("#45E6FF", "#FFC76A", "#65F5B4", "#F472B6", "#A78BFA", "#8FB8FF")


def transit_map(projects: list[dict], out: Path, mobile: bool):
    lines = connections(projects)
    n = len(projects)
    if mobile:
        _map_mobile(projects, lines, out)
    else:
        _map_desktop(projects, lines, out, max(1, (n + 1) // 2))


def _station(d, x, y, w, h, p, index, mobile):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgb(C["navy"]), outline=rgb(p["accent"]), width=3)
    d.text((x + w / 2, y + 26), p["map_label"].upper(),
           font=fit(p["map_label"].upper(), "mono", 22 if mobile else 23, w - 20, floor=16),
           fill=rgb(p["accent"]), anchor="mm")
    words = wrap(p["title"], font("semi", 28 if mobile else 30), w - 24)[:2]
    size = 28 if mobile else 30
    while any(text_w(s, font("semi", size)) > w - 24 for s in words) and size > 18:
        size -= 1
    ty = y + h / 2 + 16 - (len(words) - 1) * 18
    for line in words:
        d.text((x + w / 2, ty), line, font=font("semi", size), fill=rgb(C["text"]), anchor="mm")
        ty += 36


def _particles(d, t, segments, color, count=2):
    """Move lights along an orthogonal polyline at constant speed."""
    lengths = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in segments]
    total = sum(lengths) or 1
    for k in range(count):
        pos = ((t + k / count) % 1.0) * total
        for (a, b), length in zip(segments, lengths):
            if pos <= length and length:
                x = a[0] + (b[0] - a[0]) * pos / length
                y = a[1] + (b[1] - a[1]) * pos / length
                d.rectangle([x - 7, y - 7, x + 7, y + 7], fill=rgb(color))
                d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=rgb(C["text"]))
                break
            pos -= length


def label_position(start: int, width: int, ly: int, verticals, low: int, high: int) -> int:
    """Nearest x to the line's start where no vertical track crosses the label."""
    def clear(x):
        return all(not (x - 12 <= vx <= x + width + 12 and top < ly - 8 and bottom > ly - 36)
                   for vx, top, bottom in verticals)

    best = start + 18
    for step in range(0, high - low, 6):
        for x in (best + step, best - step):
            if low <= x <= high - width and clear(x):
                return x
    return max(low, min(best, high - width))


def _map_desktop(projects, lines, out, per_row):
    W = 1660
    pad = 36
    gap = 26
    sw = (W - pad * 2 - gap * (per_row - 1)) // per_row
    sh = 150
    lane = 64
    top_y = 104
    corridor_top = top_y + sh + 34
    bottom_y = corridor_top + max(1, len(lines)) * lane + 20
    rows = 2 if len(projects) > per_row else 1
    H = (bottom_y + sh + 36) if rows == 2 else bottom_y + 10
    pos = []
    for i in range(len(projects)):
        row, col = divmod(i, per_row)
        offset = (sw + gap) // 4 if row else 0        # stagger rows so spurs never share a column
        offset = min(offset, pad - 8)
        pos.append((pad + col * (sw + gap) + (offset if row else 0), top_y if row == 0 else bottom_y, row))

    base = panel(W, H, C["cyan"], step=4)
    d = ImageDraw.Draw(base)
    d.text((pad, 52), "PIXEL DISTRICT TRANSIT MAP", font=font("pixelb", 36), fill=rgb(C["text"]), anchor="lm")
    routes = []
    n = max(1, len(lines))
    plan, verticals = [], []
    for li, line in enumerate(lines):
        ly = corridor_top + li * lane + 34
        taps = []
        for s in line["stations"]:
            x, y, row = pos[s]
            slot = x + 22 + (li + .5) * (sw - 44) / n + (6 if row else -6)
            end = y + sh if row == 0 else y
            taps.append((int(slot), end))
        taps.sort()
        plan.append((ly, taps))
        verticals += [(tx, min(end, ly), max(end, ly)) for tx, end in taps]
    lf = font("monob", 23)
    for li, (line, (ly, taps)) in enumerate(zip(lines, plan)):
        color = LINE_COLORS[li % len(LINE_COLORS)]
        left, right = taps[0][0], taps[-1][0]
        for tx, end in taps:
            d.line([(tx, end), (tx, ly)], fill=rgb(color), width=6)
            d.rectangle([tx - 9, end - 9, tx + 9, end + 9], fill=rgb(C["background"]), outline=rgb(color), width=4)
        d.line([(left, ly), (right, ly)], fill=rgb(color), width=8)
        for tx, _ in taps:
            d.rectangle([tx - 7, ly - 7, tx + 7, ly + 7], fill=rgb(color))
        path = [((taps[0][0], taps[0][1]), (left, ly)), ((left, ly), (right, ly)),
                ((right, ly), (taps[-1][0], taps[-1][1]))]
        routes.append((path, color, (li * .17) % 1))
    label_boxes = []
    for li, (line, (ly, taps)) in enumerate(zip(lines, plan)):
        label = line["label"].upper()
        lx = label_position(taps[0][0], text_w(label, lf), ly, verticals, pad, W - pad)
        label_boxes.append((lx, ly, text_w(label, lf)))
        d.text((lx, ly - 12), label, font=lf, fill=rgb(LINE_COLORS[li % len(LINE_COLORS)]), anchor="ls",
               stroke_width=5, stroke_fill=rgb(C["navy"]))
    for i, p in enumerate(projects):
        x, y, _ = pos[i]
        _station(d, x, y, sw, sh, p, i, False)
    if not lines:
        d.text((W / 2, corridor_top + 32), "No shared technologies between these projects yet",
               font=font("body", 28), fill=rgb(C["muted"]), anchor="mm")

    def render(t):
        img = base.copy()
        d = ImageDraw.Draw(img)
        for path, color, phase in routes:
            _particles(d, (t + phase) % 1.0, path, color)
        return img

    animate(100, render, out / "map" / "transit.gif", 80, step=4, colors=64, still=out / "map" / "transit.png")


def _map_mobile(projects, lines, out):
    """One station per row on the left; each line is a vertical track on the right."""
    W, pad = 720, 24
    n = max(1, len(lines))
    track = 40
    sw = W - pad * 2 - n * track - 24
    sh, gap = 118, 18
    top = 90
    legend_top = top + len(projects) * (sh + gap) + 12
    H = legend_top + len(lines) * 40 + 24
    base = panel(W, H, C["cyan"], step=4)
    d = ImageDraw.Draw(base)
    d.text((pad, 46), "TRANSIT MAP", font=font("pixelb", 36), fill=rgb(C["text"]), anchor="lm")
    routes = []
    for li, line in enumerate(lines):
        color = LINE_COLORS[li % len(LINE_COLORS)]
        lx = pad + sw + 36 + li * track
        ys = [top + s * (sh + gap) + 22 + li * (sh - 44) // max(1, n - 1) for s in line["stations"]]
        for y in ys:
            d.line([(pad + sw, y), (lx, y)], fill=rgb(color), width=5)
        d.line([(lx, min(ys)), (lx, max(ys))], fill=rgb(color), width=8)
        for y in ys:
            d.rectangle([lx - 8, y - 8, lx + 8, y + 8], fill=rgb(C["background"]), outline=rgb(color), width=4)
        routes.append(([((lx, min(ys)), (lx, max(ys)))], color, (li * .17) % 1))
        y = legend_top + li * 40
        d.rectangle([pad, y + 8, pad + 28, y + 20], fill=rgb(color))
        d.text((pad + 42, y + 14), line["label"].upper(),
               font=fit(line["label"].upper(), "monob", 24, W - pad * 2 - 42, floor=18), fill=rgb(C["text"]),
               anchor="lm")
    for i, p in enumerate(projects):
        _station(d, pad, top + i * (sh + gap), sw, sh, p, i, True)

    def render(t):
        img = base.copy()
        d = ImageDraw.Draw(img)
        for path, color, phase in routes:
            _particles(d, (t + phase) % 1.0, path, color)
        return img

    animate(100, render, out / "map" / "transit-mobile.gif", 80, step=4, colors=64,
            still=out / "map" / "transit-mobile.png")
