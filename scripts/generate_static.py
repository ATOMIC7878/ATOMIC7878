"""Static-config artwork: navigation, dividers, identity panel, skills, journey, connect."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from pixelkit import (C, animate, canvas, code_icon, fit, font, icon, load, mix, panel, rgb, rng,
                      rounded, save_png, skyline, slug, tau, text_w, upscale, wrap)

NAV = [("ABOUT", "person", "cyan"), ("SKILLS", "grid", "mint"), ("PROJECTS", "folder", "purple"),
       ("ACTIVITY", "chart", "amber"), ("JOURNEY", "flag", "pink"), ("CONNECT", "antenna", "cyan")]
BRAND_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons" / "brand"
CONTACT = [("GITHUB", "github", "purple"), ("LINKEDIN", "linkedin", "cyan"), ("EMAIL", "mail", "mint")]


# ------------------------------------------------------------------ buttons
def button(label, ic, accent, w, h, size, path, frames=24):
    accent = C[accent]
    base = panel(w, h, accent, top=C["midnight"], bottom=C["navy"], step=4)
    d = ImageDraw.Draw(base)
    f = font("pixelb", size)
    scale = 4 if h < 120 else 5
    total = 11 * scale + 16 + text_w(label, f)
    x = (w - total) // 2
    brand = BRAND_DIR / f"{ic}.png"
    if brand.exists():  # official logo mark, drawn smoothly rather than as pixel art
        size = int(11 * scale * 1.2)
        mark = Image.open(brand).convert("RGBA").resize((size, size), Image.LANCZOS)
        base.paste(mark, (x - (size - 11 * scale) // 2, (h - size) // 2), mark)
    else:
        icon(d, x, (h - 11 * scale) // 2, ic, accent, scale)
    d.text((x + 11 * scale + 16, h / 2), label, font=f, fill=rgb(C["text"]), anchor="lm")

    def render(t):
        img = base.copy()
        d = ImageDraw.Draw(img)
        # a short reflection travels along the lower edge
        gx = int(t * (w + 80)) - 80
        if min(w - 12, gx + 64) > max(12, gx):
            d.rectangle([max(12, gx), h - 10, min(w - 12, gx + 64), h - 7], fill=mix(accent, C["text"], .25))
        return img

    animate(frames, render, path, 110, step=4, colors=32, still=path.with_suffix(".png"))


def navigation(out: Path):
    for label, ic, accent in NAV:
        button(label, ic, accent, 300, 108, 34, out / "navigation" / f"{label.lower()}.gif")


def contact_buttons(out: Path):
    for label, ic, accent in CONTACT:
        button(label, ic, accent, 440, 132, 44, out / "connect" / f"{label.lower()}.gif")
    # Shared button for individual project READMEs, used only once a real post exists.
    button("LINKEDIN DEMO", "linkedin", "cyan", 480, 120, 36, out / "connect" / "linkedin-demo.gif")


# ------------------------------------------------------------------ dividers
def dividers(out: Path):
    W, H, S = 420, 12, 4
    base_line = rgb("#31406B")

    def train(d, t):
        d.rectangle([0, 9, W, 9], fill=base_line)
        for x in range(0, W, 7):
            d.point((x, 10), fill=base_line)
        x = int(t * (W + 70)) - 70
        for c in range(3):
            cx = x + c * 23
            d.rectangle([cx, 3, cx + 21, 8], fill=rgb("#42559A"))
            d.rectangle([cx, 7, cx + 21, 7], fill=rgb(C["pink"]))
            for wx in range(cx + 2, cx + 20, 4):
                d.rectangle([wx, 4, wx + 1, 5], fill=rgb(C["amber"]))

    def pulse(d, t):
        d.rectangle([0, 6, W, 6], fill=base_line)
        for x in range(30, W, 60):
            d.rectangle([x - 1, 5, x + 1, 7], fill=rgb("#5568A8"))
        head = int(t * (W + 50)) - 10
        for k in range(24):
            if 0 <= head - k < W:
                d.point((head - k, 6), fill=mix(C["cyan"], "#31406B", k / 24))
        d.rectangle([head - 1, 5, head + 1, 7], fill=rgb(C["text"]))

    def meteor(d, t):
        r = rng("meteor-sky")
        for i in range(50):
            x, y = r.randrange(W), r.randrange(H)
            d.point((x, y), fill=mix("#4A5580", "#C9D4F5", .5 + .5 * tau(t, 1, i / 7)))
        hx = int(t * (W + 60)) - 10
        hy = 1 + int((hx % 140) / 16)
        for k in range(18):
            d.point((hx - k * 2, hy - k // 4), fill=mix(C["purple"], "#31406B", k / 18))
        d.rectangle([hx, hy, hx + 1, hy + 1], fill=rgb(C["text"]))

    def traffic(d, t):
        d.rectangle([0, 10, W, 10], fill=base_line)
        r = rng("lamps")
        for x in range(12, W, 36):
            d.rectangle([x, 3, x, 9], fill=rgb("#31406B"))
            d.point((x + 1, 3), fill=rgb(C["amber"]))
        for off, col, direction in ((0.0, C["mint"], 1), (0.55, C["pink"], 1)):
            x = int(((t + off) % 1) * (W + 30)) - 15
            d.rectangle([x, 7, x + 11, 8], fill=rgb(col))
            d.rectangle([x + 3, 5, x + 8, 6], fill=rgb(col))
            d.point((x + 2, 9), fill=rgb(C["text"]))
            d.point((x + 9, 9), fill=rgb(C["text"]))
            d.point((x + 12, 7), fill=rgb("#FFF4CF"))

    for name, draw in (("train", train), ("pulse", pulse), ("meteor", meteor), ("traffic", traffic)):
        def render(t, draw=draw):
            img = canvas(W, H, "#0D1526")
            draw(ImageDraw.Draw(img), t)
            return upscale(img, S)

        animate(80, render, out / "dividers" / f"{name}.gif", 90, step=4, colors=32)


# ------------------------------------------------------------------ identity panel
def _workstation(t) -> Image.Image:
    """Close view of a warm desk, deliberately unlike the cool rooftop hero."""
    img = canvas(130, 104, "#2A1D2E")
    d = ImageDraw.Draw(img)
    for x in range(0, 130, 10):
        d.rectangle([x, 0, x, 76], fill=rgb("#322336"))
    d.rectangle([8, 10, 46, 38], fill=rgb("#4A3556"))           # pinboard
    for i, col in enumerate((C["amber"], C["mint"], C["pink"], C["cyan"])):
        x, y = 12 + (i % 2) * 17, 13 + (i // 2) * 12
        d.rectangle([x, y, x + 12, y + 8], fill=mix(col, "#2A1D2E", .25))
        d.rectangle([x + 2, y + 3, x + 9, y + 3], fill=rgb("#2A1D2E"))
    d.rectangle([54, 16, 120, 66], fill=rgb("#6B5A78"))          # CRT
    d.rectangle([58, 20, 116, 58], fill=rgb("#0B2427"))
    d.rectangle([76, 67, 98, 72], fill=rgb("#4A3556"))
    d.rectangle([70, 73, 104, 76], fill=rgb("#6B5A78"))
    lines = [(0, 34), (4, 22), (4, 30), (8, 18), (4, 26), (0, 12)]
    shown = t * (len(lines) + 2)
    for i, (indent, length) in enumerate(lines):
        part = min(1.0, max(0.0, shown - i)) if t > .02 else 1.0
        if part > 0:
            d.rectangle([62 + indent, 24 + i * 5, 62 + indent + int(length * part), 25 + i * 5],
                        fill=rgb(C["mint"] if i % 3 else C["amber"]))
    if int(t * 12) % 2 == 0:
        d.rectangle([62, 54, 65, 55], fill=rgb(C["text"]))
    d.rectangle([0, 77, 130, 104], fill=rgb("#5C3B3F"))
    d.rectangle([0, 77, 130, 78], fill=rgb("#8C5A55"))
    d.rectangle([54, 84, 108, 92], fill=rgb("#2A1D2E"))          # keyboard
    for x in range(57, 106, 4):
        for y in (86, 89):
            lit = (x + y + int(t * 24) * 5) % 29 == 0
            d.rectangle([x, y, x + 1, y + 1], fill=rgb(C["amber"] if lit else "#8A7894"))
    d.rectangle([16, 68, 28, 82], fill=rgb(C["pink"]))           # mug
    d.rectangle([29, 71, 31, 76], outline=rgb(C["pink"]))
    for k in range(6):
        y = 64 - ((k * 3 + int(t * 36)) % 18)
        d.point((21 + round(tau(y / 14)), y), fill=rgb("#B9A7C4"))
    d.rectangle([116, 70, 124, 82], fill=rgb("#8C5A55"))         # plant
    for dx, dy in ((-4, -6), (0, -11), (4, -7)):
        d.rectangle([119 + dx + (round(tau(t, 2)) if dy < -8 else 0), 69 + dy,
                     122 + dx + (round(tau(t, 2)) if dy < -8 else 0), 71 + dy], fill=rgb(C["mint"]))
        d.line([120, 70, 120 + dx, 70 + dy], fill=rgb("#2F8F6B"))
    return img


def identity(out: Path):
    p = load("profile")
    fields = [("NAME", p["name"]), ("HANDLE", p["username"]), ("LOCATION", p["location"]),
              ("STUDYING", p["education"]), ("FOCUS", " + ".join(t.title() for t in p["titles"]))]

    for mobile in (False, True):
        W, H = (720, 996) if mobile else (1660, 520)
        scale = 5 if mobile else 4
        base = panel(W, H, C["amber"], top="#241A32", bottom=C["background"], step=4)
        d = ImageDraw.Draw(base)
        art_xy = ((W - 130 * scale) // 2, 24) if mobile else (40, 52)
        x = 40 if mobile else 640
        y = 578 if mobile else 56
        d.text((x, y), "IDENTITY.CARD", font=font("pixelb", 30), fill=rgb(C["amber"]))
        y += 58
        for key, value in fields:
            if mobile:
                d.text((x, y), key, font=font("mono", 22), fill=rgb(C["muted"]))
                f = fit(value, "semi", 30, W - 80, floor=20)
                d.text((x, y + 26), value, font=f, fill=rgb(C["text"]))
                y += 64
            else:
                d.text((x, y + 8), key, font=font("mono", 26), fill=rgb(C["muted"]))
                f = fit(value, "semi", 36, W - x - 250, floor=22)
                d.text((x + 210, y), value, font=f, fill=rgb(C["text"]))
                d.rectangle([x, y + 58, W - 50, y + 59], fill=rgb("#3A2B48"))
                y += 80

        def render(t):
            img = base.copy()
            img.paste(upscale(_workstation(t), scale), art_xy)
            return img

        name = "identity-mobile" if mobile else "identity"
        animate(75, render, out / "about" / f"{name}.gif", 80, step=4, colors=96,
                still=out / "about" / f"{name}.png")


# ------------------------------------------------------------------ skills inventory
def _skill_icon(d, x, y, item, accent):
    if "code" in item:
        code_icon(d, x, y, item["code"], accent, 55)
    else:
        icon(d, x, y, item.get("icon", "cube"), accent, 5)


def skill_files(cfg) -> list[tuple[str, dict]]:
    return [(slug(c["name"]), c) for c in cfg["categories"]]


def skills(out: Path):
    cfg = load("skills")
    for mobile in (False, True):
        W = 720 if mobile else 1660
        cols = 2 if mobile else 5
        gap, pad = 14, 28
        tw = (W - pad * 2 - gap * (cols - 1)) // cols
        th = 100 if mobile else 92
        for key, cat in skill_files(cfg):
            items, accent = cat["items"], cat["accent"]
            rows = (len(items) + cols - 1) // cols
            H = 82 + rows * (th + gap) + 12
            img = panel(W, H, accent, step=4)
            d = ImageDraw.Draw(img)
            title = cat["name"].upper()
            d.text((pad, 44), title, font=fit(title, "pixelb", 32, W - pad * 2, floor=20),
                   fill=rgb(accent), anchor="lm")
            for i, item in enumerate(items):
                x = pad + (i % cols) * (tw + gap)
                y = 82 + (i // cols) * (th + gap)
                d.rectangle([x, y, x + tw - 1, y + th - 1], fill=rgb(C["midnight"]))
                d.rectangle([x, y, x + 3, y + th - 1], fill=rgb(accent))
                d.rectangle([x + 4, y, x + tw - 1, y + 1], fill=mix(accent, C["midnight"], .7))
                _skill_icon(d, x + 18, y + (th - 55) // 2, item, accent)
                size = 26
                room = tw - 100
                f = font("monob", size)
                lines = wrap(item["n"], f, room)
                while (len(lines) > 2 or any(text_w(s, f) > room for s in lines)) and size > 18:
                    size -= 1
                    f = font("monob", size)
                    lines = wrap(item["n"], f, room)
                ly = y + th / 2 - (len(lines) - 1) * (size + 6) / 2
                for line in lines:
                    d.text((x + 88, ly), line, font=f, fill=rgb(C["text"]), anchor="lm")
                    ly += size + 6
            save_png(rounded(img), out / "skills" / f"{key}{'-mobile' if mobile else ''}.png")


# ------------------------------------------------------------------ journey
def _scene(kind: str, t: float) -> Image.Image:
    img = canvas(90, 56, "#0B1122")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 46, 90, 56], fill=rgb("#1A2342"))
    if kind == "wheel":            # headset and a car on a test track
        for x in range(-12, 100, 14):
            xx = x - int(t * 56) % 14
            d.rectangle([xx, 50, xx + 6, 50], fill=rgb("#5A6B9E"))
        bob = round(tau(t, 8) * .6)
        d.rectangle([28, 36 + bob, 62, 44 + bob], fill=rgb(C["amber"]))
        d.rectangle([36, 30 + bob, 54, 35 + bob], fill=rgb(C["amber"]))
        d.rectangle([39, 32 + bob, 51, 35 + bob], fill=rgb("#14213D"))
        for wx in (33, 54):
            d.rectangle([wx, 44, wx + 5, 48], fill=rgb("#05080F"))
        d.rectangle([34, 8, 56, 18], fill=rgb(C["purple"]))
        d.rectangle([37, 11, 43, 15], fill=rgb(C["cyan"]))
        d.rectangle([47, 11, 53, 15], fill=rgb(C["cyan"]))
        d.line([34, 10, 28, 6], fill=rgb(C["purple"]))
        d.line([56, 10, 62, 6], fill=rgb(C["purple"]))
    elif kind == "trophy":
        icon(d, 28, 12, "trophy", C["amber"], 3)
        r = rng("confetti")
        for i in range(26):
            x, y0 = r.randrange(4, 86), r.randrange(0, 44)
            y = (y0 + int(t * 44)) % 44
            if 24 < x < 66:
                continue
            col = [C["pink"], C["mint"], C["cyan"]][i % 3]
            d.rectangle([x, y, x + 1, y + 1], fill=rgb(col))
        d.rectangle([30, 45, 60, 46], fill=rgb(C["pink"]))
    elif kind == "search":         # recording under review
        for i in range(21):
            h = int(3 + 11 * abs(tau(t, 2, i / 9)) * (1 - abs(i - 10) / 16))
            d.rectangle([4 + i * 4, 26 - h, 5 + i * 4, 26 + h], fill=rgb(C["mint"]))
        x = 8 + int((1 - abs(2 * t - 1)) * 62)
        d.rectangle([x, 8, x + 1, 44], fill=rgb(C["text"]))
        d.rectangle([x - 6, 8, x + 7, 9], fill=rgb(C["cyan"]))
    elif kind == "phone":
        d.rectangle([32, 4, 58, 50], fill=rgb("#42559A"))
        d.rectangle([34, 8, 56, 45], fill=rgb("#070B14"))
        step = int(t * 8) % 8 if t > 0 else 7
        for i in range(5):
            if i <= step:
                col = [C["cyan"], C["mint"], C["purple"], C["pink"], C["amber"]][i]
                d.rectangle([37, 11 + i * 7, 53, 15 + i * 7], fill=rgb(col))
        icon(d, 8, 20, "markup", C["cyan"], 2)
        icon(d, 63, 20, "database", C["purple"], 2)
    else:                          # bug under inspection
        for i in range(4):
            y = 10 + i * 9
            d.rectangle([8, y, 14, y + 5], outline=rgb(C["mint"]))
            if int(t * 8) % 8 > i or t == 0:
                d.line([9, y + 2, 11, y + 4], fill=rgb(C["mint"]))
                d.line([11, y + 4, 15, y], fill=rgb(C["mint"]))
            d.rectangle([20, y + 2, 38, y + 3], fill=rgb("#5A6B9E"))
        bx = 56 + round(tau(t) * 4)
        icon(d, bx, 18, "bug", C["pink"], 2)
        d.ellipse([bx - 6, 12, bx + 27, 45], outline=rgb(C["cyan"]))
        d.line([bx + 23, 40, bx + 30, 47], fill=rgb(C["cyan"]), width=3)
    return img


def journey_files(cfg) -> list[tuple[str, dict]]:
    return [(f"{i + 1:02d}-{slug(m['title'])}", m) for i, m in enumerate(cfg["milestones"])]


def journey(out: Path):
    items = journey_files(load("journey"))
    for mobile in (False, True):
        W = 720 if mobile else 1660
        rail = 56 if mobile else 100
        for i, (key, m) in enumerate(items):
            accent = m["accent"]
            f_body = font("body", 28 if mobile else 32)
            room = (W - rail - 40) if mobile else (W - rail - 460 - 50)
            lines = wrap(m["text"], f_body, room)
            leading = 40 if mobile else 44
            H = (350 + len(lines) * leading + 70) if mobile else max(272, 120 + len(lines) * leading + 64)
            base = canvas(W, H, C["background"])
            d = ImageDraw.Draw(base)
            d.rectangle([rail, 8, W - 1, H - 9], fill=rgb(C["navy"]))
            d.rectangle([rail, 8, rail + 5, H - 9], fill=rgb(accent))
            if mobile:
                art_xy, art_s, tx, ty = (rail + (W - rail - 360) // 2, 36), 4, rail + 28, 280
            else:
                art_xy, art_s, tx, ty = (rail + 36, (H - 224) // 2), 4, rail + 440, 36
            label = f"STOP {i + 1:02d}" + (f"  {m['date']}" if m.get("date") else "")
            d.text((tx, ty), label, font=font("mono", 22 if mobile else 24), fill=rgb(accent))
            title = m["title"].upper()
            d.text((tx, ty + 34), title, font=fit(title, "pixelb", 36 if mobile else 42, room, floor=22),
                   fill=rgb(C["text"]))
            y = ty + 100
            for line in lines:
                d.text((tx, y), line, font=f_body, fill=rgb(C["muted"]))
                y += leading
            if m.get("repository"):
                d.text((tx, y + 8), "OPEN " + m["repository"].split("/")[-1], font=font("monob", 22), fill=rgb(accent))
                icon(d, int(tx + text_w("OPEN " + m["repository"].split("/")[-1], font("monob", 22)) + 14),
                     y + 11, "open", accent, 2)

            def render(t, i=i, H=H, base=base, accent=accent, art_xy=art_xy, art_s=art_s, m=m):
                img = base.copy()
                d = ImageDraw.Draw(img)
                cx = rail // 2
                top = H // 2 if i == 0 else 0
                bottom = H // 2 if i == len(items) - 1 else H
                d.rectangle([cx - 4, top, cx + 3, bottom], fill=rgb("#31406B"))
                py = int(t * H)
                if top <= py <= bottom - 12:
                    d.rectangle([cx - 4, py, cx + 3, py + 12], fill=rgb(accent))
                r = 20 + (2 if tau(t, 2) > .3 else 0)
                d.rectangle([cx - r, H // 2 - r, cx + r - 1, H // 2 + r - 1], fill=rgb(C["background"]),
                            outline=rgb(accent), width=4)
                d.rectangle([cx - 8, H // 2 - 8, cx + 7, H // 2 + 7], fill=rgb(accent))
                img.paste(upscale(_scene(m.get("icon", "bug"), t), art_s), art_xy)
                return img

            name = f"{key}{'-mobile' if mobile else ''}"
            animate(60, render, out / "journey" / f"{name}.gif", 90, step=None, colors=64,
                    still=out / "journey" / f"{name}.png")


# ------------------------------------------------------------------ connect station
def connect_station(out: Path):
    for mobile in (False, True):
        W, H, S = (180, 96, 4) if mobile else (415, 96, 4)
        base = canvas(W, H, "#0A0F1F")
        d = ImageDraw.Draw(base)
        for i, col in enumerate(("#0A0F1F", "#0F1530", "#171B3E", "#22204A", "#34285A")):
            d.rectangle([0, i * 16, W, (i + 1) * 16], fill=rgb(col))
        skyline(d, 0, W, 80, 8, 34, "#10163A", "connect-far", window="#6B74B8", density=.14)
        d.rectangle([0, 80, W, H], fill=rgb("#070B14"))
        d.rectangle([0, 80, W, 81], fill=rgb("#3A4468"))
        mx = W - 44
        for k in range(0, 56, 8):                       # lattice mast
            half = 4 + k // 7
            d.line([mx - half, 24 + k, mx + half, 32 + k], fill=rgb("#56679E"))
            d.line([mx + half, 24 + k, mx - half, 32 + k], fill=rgb("#56679E"))
        d.line([mx - 3, 22, mx - 12, 80], fill=rgb("#7586B5"))
        d.line([mx + 3, 22, mx + 12, 80], fill=rgb("#7586B5"))
        d.pieslice([14, 42, 52, 80], 100, 280, fill=rgb("#7586B5"))      # dish
        d.line([33, 61, 46, 54], fill=rgb("#C9D4F5"))
        d.rectangle([30, 72, 36, 80], fill=rgb("#42559A"))
        tx0 = 58 if mobile else 150
        d.rectangle([tx0, 58, tx0 + 56, 79], fill=rgb("#1B2442"))          # terminal
        d.rectangle([tx0 + 3, 61, tx0 + 53, 74], fill=rgb("#071A22"))

        def render(t, base=base, W=W, mx=mx, tx0=tx0, S=S, mobile=mobile):
            img = base.copy()
            d = ImageDraw.Draw(img)
            for k in range(3):
                p = (t * 2 + k / 3) % 1.0
                r = 5 + int(p * 26)
                col = mix(C["cyan"], "#171B3E", p)
                d.arc([mx - r, 20 - r, mx + r, 20 + r], 140, 220, fill=col)
                d.arc([mx - r, 20 - r, mx + r, 20 + r], 320, 40, fill=col)
            d.rectangle([mx - 1, 18, mx + 1, 21], fill=rgb(C["pink"] if int(t * 8) % 2 else "#8E2E68"))
            for row, ln in enumerate((30, 40, 22)):
                grown = int(ln * min(1, max(0, t * 4 - row))) if t > 0 else ln
                d.rectangle([tx0 + 6, 63 + row * 4, tx0 + 6 + grown, 64 + row * 4], fill=rgb(C["mint"]))
            for k in range(6):                          # packets travelling between dish and mast
                p = (t + k / 6) % 1.0
                x = int(48 + p * (mx - 56))
                y = int(52 - 30 * p - 8 * (4 * p * (1 - p)))
                d.rectangle([x, y, x + 1, y + 1], fill=rgb([C["mint"], C["amber"], C["cyan"]][k % 3]))
            big = upscale(img, S)
            d = ImageDraw.Draw(big)
            d.text((28, 24), "OPEN CHANNEL", font=font("pixelb", 40 if mobile else 52), fill=rgb(C["text"]))
            sep = " / " if mobile else "  /  "
            d.text((30, 80 if mobile else 94), sep.join(("TESTING", "APPS", "COLLABORATION")),
                   font=font("mono", 20 if mobile else 28), fill=rgb(C["mint"]))
            return big

        name = "station-mobile" if mobile else "station"
        animate(72, render, out / "connect" / f"{name}.gif", 90, step=4, colors=64,
                still=out / "connect" / f"{name}.png")


# ------------------------------------------------------------------ icon sheet
def icon_files(out: Path):
    """Export every original pixel icon as its own PNG for reuse elsewhere."""
    from pixelkit import _ICONS
    for name in _ICONS:
        img = Image.new("RGBA", (13 * 8, 13 * 8), (0, 0, 0, 0))
        icon(ImageDraw.Draw(img), 8, 8, name, C["cyan"], 8)
        save_png(img, out / "icons" / f"{name}.png")
