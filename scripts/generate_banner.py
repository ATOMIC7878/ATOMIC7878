"""Animated hero: a rainy Mumbai night seen from a rooftop workspace.

Everything that moves is a pure function of t in [0, 1) and completes a whole
number of cycles, so the loop has no visible reset.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw

from pixelkit import (ANIM, C, animate, font, load, loop_frames, mix, rng, rgb, skyline,
                      text_w, upscale)

W, H, S = 320, 156, 4          # logical art size and integer scale
WATER_TOP, TRACK_Y, ROAD_Y, SILL_Y = 100, 108, 118, 134
SIGN = (24, 14, 296, 69)       # logical sign rectangle


def _static_back() -> Image.Image:
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    stops = ["#070B14", "#0A1020", "#0D1526", "#111C34", "#14213D", "#1C2650", "#2A2C5C", "#3B2F66"]
    for i, col in enumerate(stops):
        d.rectangle([0, i * 13, W, (i + 1) * 13], fill=rgb(col))
        for x in range(i % 2, W, 2):        # ordered dither between bands
            d.point((x, (i + 1) * 13 - 1), fill=rgb(stops[min(i + 1, len(stops) - 1)]))
    # moon
    d.ellipse([302, 5, 312, 15], fill=rgb("#F4E9C1"))
    d.ellipse([305, 3, 315, 13], fill=rgb(stops[0]))
    return img


def _static_city() -> Image.Image:
    """Mid and near city layers on transparency, drawn once."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    skyline(d, 0, W, WATER_TOP, 14, 40, "#1B2350", "far", window="#4E5A96", density=.16)
    # slim residential towers
    for x, w, h in ((8, 11, 62), (30, 8, 48), (262, 9, 56), (286, 13, 66), (306, 9, 44)):
        d.rectangle([x, WATER_TOP - h, x + w, WATER_TOP], fill=rgb("#121A38"))
        d.rectangle([x + w // 2, WATER_TOP - h - 4, x + w // 2, WATER_TOP - h], fill=rgb("#121A38"))
        r = rng(f"tower{x}")
        for wy in range(WATER_TOP - h + 3, WATER_TOP - 2, 3):
            for wx in range(x + 2, x + w - 1, 3):
                if r.random() < .38:
                    d.point((wx, wy), fill=rgb(r.choice([C["amber"], "#8FB8FF", C["amber"]])))
    # sea link: two cable-stayed pylons over the bay
    for px in (104, 196):
        d.line([px, 72, px - 3, 97], fill=rgb("#8C9CC8"))
        d.line([px, 72, px + 3, 97], fill=rgb("#8C9CC8"))
        d.line([px, 66, px, 74], fill=rgb("#8C9CC8"))
        for k in range(1, 6):
            for sign in (-1, 1):
                d.line([px, 70 + k, px + sign * k * 8, 96], fill=rgb("#4B5C8E"))
        d.point((px, 65), fill=rgb(C["pink"]))
    d.rectangle([50, 96, 250, 97], fill=rgb("#7586B5"))
    for x in range(54, 250, 10):
        d.rectangle([x, 98, x, 102], fill=rgb("#33416E"))
    skyline(d, 40, 80, WATER_TOP + 1, 6, 18, "#0F1733", "midl", window=C["amber"], density=.2)
    skyline(d, 220, 262, WATER_TOP + 1, 6, 20, "#0F1733", "midr", window="#8FB8FF", density=.2)
    # bay
    d.rectangle([0, 101, W, ROAD_Y - 1], fill=rgb("#0B1430"))
    # elevated rail
    d.rectangle([0, TRACK_Y + 5, W, TRACK_Y + 6], fill=rgb("#283357"))
    for x in range(10, W, 28):
        d.rectangle([x, TRACK_Y + 7, x + 2, ROAD_Y], fill=rgb("#1A2342"))
    # wet road and near rooftops
    d.rectangle([0, ROAD_Y, W, SILL_Y], fill=rgb("#0A0F1F"))
    for x in range(0, W, 16):
        d.rectangle([x, ROAD_Y + 7, x + 6, ROAD_Y + 7], fill=rgb("#3A4468"))
    return img


def _windows(d, t):
    r = rng("living-windows")
    for _ in range(14):
        x0 = r.choice([10, 32, 264, 288, 308])
        x, y = x0 + r.choice([2, 5]), r.randrange(60, 92, 3)
        on = math.sin(2 * math.pi * (t + r.random()))
        d.point((x, y), fill=mix("#121A38", C["amber"], max(0.0, min(1.0, on * 2 + .5))))


def _train(d, t):
    length, cars = 92, 4
    x = int(t * (W + length)) - length
    for c in range(cars):
        cx = x + c * 23
        d.rectangle([cx, TRACK_Y - 2, cx + 21, TRACK_Y + 4], fill=rgb("#27345F"))
        d.rectangle([cx, TRACK_Y + 2, cx + 21, TRACK_Y + 2], fill=rgb(C["pink"]))
        for wx in range(cx + 2, cx + 20, 4):
            d.rectangle([wx, TRACK_Y - 1, wx + 1, TRACK_Y], fill=rgb(C["amber"]))


def _traffic(d, t):
    span = W + 40
    lanes = [(ROAD_Y + 2, 1, [0.05, 0.37, 0.71], "#3B4F8A"), (ROAD_Y + 10, -1, [0.18, 0.55, 0.86], "#5A3F7E")]
    for y, direction, offsets, body in lanes:
        for off in offsets:
            p = (off + t) % 1.0
            x = int(p * span) - 20 if direction > 0 else W + 20 - int(p * span)
            d.rectangle([x, y, x + 9, y + 2], fill=rgb(body))
            d.rectangle([x + 3, y - 1, x + 6, y - 1], fill=rgb(body))
            front = x + 10 if direction > 0 else x - 1
            back = x - 1 if direction > 0 else x + 10
            d.point((front, y + 1), fill=rgb("#FFF4CF"))
            d.point((back, y + 1), fill=rgb("#FF5C7A"))
            for k in range(1, 5):     # headlight reflection on the wet road
                d.point((front + direction * k, y + 3 + (k % 2)), fill=mix("#FFF4CF", "#0A0F1F", .35 + k * .12))


def _reflections(d, t):
    cols = [(14, C["amber"]), (36, "#8FB8FF"), (104, C["pink"]), (196, C["pink"]),
            (146, C["cyan"]), (170, C["cyan"]), (268, "#8FB8FF"), (292, C["amber"])]
    for x, col in cols:
        for i, y in enumerate(range(102, TRACK_Y + 1, 2)):
            shift = round(math.sin(2 * math.pi * (t * 3 + i / 4 + x / 50)))
            d.line([x - 2 + shift, y, x + 2 + shift, y], fill=mix(col, "#0B1430", .45 + i * .12))


def _clouds(d, t):
    for base_x, y, w in ((0, 6, 26), (110, 76, 34), (215, 80, 28)):
        for rep in range(-1, 3):
            x = base_x + rep * 160 + int(t * 160)
            col = rgb("#1E2A52" if y > 40 else "#131C33")
            d.rectangle([x, y + 2, x + w, y + 4], fill=col)
            d.rectangle([x + 5, y, x + w - 8, y + 1], fill=col)


def _stars(d, t):
    r = rng("stars")
    for i in range(46):
        x, y = r.randrange(W), r.randrange(0, 62)
        if SIGN[0] - 3 <= x <= SIGN[2] + 3 and SIGN[1] - 3 <= y <= SIGN[3] + 3:
            continue
        phase = r.random()
        bright = .5 + .5 * math.sin(2 * math.pi * (t * 2 + phase))
        d.point((x, y), fill=mix("#4A5580", "#E8EEFF", bright if i % 3 == 0 else .55))


def _aircraft(d, t):
    x = int((t * (W + 20))) - 10
    y = 7 - int(3 * t)
    d.point((x, y), fill=rgb("#C9D4F5"))
    d.point((x - 2, y), fill=rgb("#8C9CC8"))
    if int(t * 24) % 2 == 0:
        d.point((x - 1, y - 1), fill=rgb("#FF5C7A"))


def _rain(d, t, frames_per_cycle=3):
    r = rng("rain")
    for _ in range(70):
        x, y0 = r.randrange(0, W), r.randrange(0, SILL_Y)
        cycles = r.choice([10, 12, 14])
        y = int((y0 + t * cycles * SILL_Y) % SILL_Y)
        # keep the sign clear so the name always reads cleanly
        if SIGN[0] - 2 <= x <= SIGN[2] + 2 and SIGN[1] - 5 <= y <= SIGN[3] + 2:
            continue
        d.line([x, y, x - 1, y + 3], fill=rgb("#5A6B9E"))


def _neon_road(d, t):
    for x, col in ((52, C["pink"]), (118, C["cyan"]), (196, C["purple"]), (276, C["amber"])):
        for i, y in enumerate(range(ROAD_Y + 4, SILL_Y - 3, 3)):
            shift = round(math.sin(2 * math.pi * (t * 2 + i / 3 + x / 90)))
            d.line([x + shift - 3 + i // 2, y, x + shift + 3 - i // 2, y], fill=mix(col, "#0A0F1F", .6 + i * .07))


def _droplets(d, t):
    r = rng("glass")
    for _ in range(14):
        x = r.choice([r.randrange(5, 21), r.randrange(299, 315), r.randrange(60, 250)])
        top = r.randrange(74, 100)
        phase = (r.random() + t * r.choice([1, 2])) % 1.0
        length = 22
        y = top + int(phase * length)
        fade = math.sin(math.pi * phase)          # appears and disappears gently
        d.point((x, y), fill=mix("#14213D", "#A9C4FF", fade))
        d.point((x, y - 1), fill=mix("#14213D", "#6D86C4", fade))


def _sign(d):
    x0, y0, x1, y1 = SIGN
    for px in (x0 + 40, x1 - 40):      # steel supports down into the city
        d.rectangle([px, y1, px + 2, 100], fill=rgb("#222C50"))
        for y in range(y1 + 4, 98, 7):
            d.line([px - 3, y, px + 5, y + 4], fill=rgb("#222C50"))
    d.rectangle([x0 - 2, y0 - 2, x1 + 2, y1 + 2], outline=mix(C["cyan"], "#14213D", .7))
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], outline=mix(C["cyan"], "#14213D", .4))
    d.rectangle([x0, y0, x1, y1], fill=rgb("#070B14"), outline=rgb(C["cyan"]))
    d.rectangle([x0 + 3, y0 + 3, x1 - 3, y1 - 3], outline=rgb("#18264A"))
    for cx, cy in ((x0 + 2, y0 + 2), (x1 - 3, y0 + 2), (x0 + 2, y1 - 3), (x1 - 3, y1 - 3)):
        d.rectangle([cx, cy, cx + 1, cy + 1], fill=rgb(C["pink"]))
    d.line([x0 + 60, y0 + 34, x1 - 60, y0 + 34], fill=rgb("#26375F"))


def _room(d, t):
    wall, dark = rgb("#05080F"), rgb("#0B1122")
    # window frame
    d.rectangle([0, 0, 2, H], fill=wall)
    d.rectangle([W - 3, 0, W, H], fill=wall)
    d.rectangle([0, 0, W, 1], fill=wall)
    d.rectangle([0, SILL_Y - 2, W, SILL_Y], fill=rgb("#26315A"))
    d.rectangle([0, SILL_Y + 1, W, H], fill=dark)
    # desk
    d.rectangle([0, 148, W, 149], fill=rgb("#4A3556"))
    d.rectangle([0, 150, W, H], fill=rgb("#241A32"))
    # monitor with scrolling test output
    d.rectangle([205, 108, 263, 142], fill=rgb("#1B2442"))
    d.rectangle([207, 110, 261, 139], fill=rgb("#071A22"))
    d.rectangle([231, 143, 237, 146], fill=rgb("#1B2442"))
    d.rectangle([222, 146, 246, 147], fill=rgb("#1B2442"))
    lengths = [30, 18, 36, 24, 40, 14, 28, 34]
    offset = int(t * len(lengths) * 4)
    for row in range(7):
        y = 112 + row * 4 - offset % 4
        if y < 111 or y > 137:
            continue
        i = (row + offset // 4) % len(lengths)
        d.rectangle([210, y, 211, y + 1], fill=rgb(C["mint"] if i % 4 else C["amber"]))
        d.rectangle([214, y, 214 + lengths[i], y + 1], fill=rgb("#2E8F9E"))
    # glow on the desk
    d.rectangle([196, 148, 272, 148], fill=mix(C["cyan"], "#4A3556", .55))
    # developer seen from behind, hood down, headphones on, working at a laptop
    sil, rim, hair = rgb("#04060C"), rgb("#2B7F96"), rgb("#0A0E1A")
    bob = 1 if int(t * 24) % 2 else 0
    d.rectangle([160, 130, 190, 147], fill=rgb("#26315A"))       # laptop lid
    d.rectangle([161, 131, 189, 146], fill=rgb("#123A47"))
    for row, ln in enumerate((18, 12, 21, 9)):
        d.rectangle([164, 133 + row * 3, 164 + ln, 133 + row * 3],
                    fill=rgb(C["mint"] if row == 2 else "#4FBFCB"))
    d.rectangle([158, 147, 192, 148], fill=rgb("#3A4468"))
    d.ellipse([135, 114, 154, 133], fill=hair)                   # head
    d.arc([135, 114, 154, 133], 300, 60, fill=rim)
    d.arc([133, 112, 156, 134], 190, 350, fill=rgb("#46578C"))   # headphone band
    for ex in (132, 153):
        d.rectangle([ex, 121, ex + 3, 128], fill=rgb("#46578C"))
        d.point((ex + 1, 124), fill=rgb(C["pink"]))
    d.rectangle([141, 133, 148, 136], fill=sil)                  # neck
    d.polygon([(122, H), (124, 144), (130, 138), (139, 135), (150, 135),
               (159, 138), (164, 144), (166, H)], fill=sil)       # shoulders
    d.line([151, 135, 159, 138], fill=rim)
    d.line([159, 138, 164, 144], fill=rim)
    d.line([164, 144, 166, H - 1], fill=rim)
    d.line([135, 141, 144, 146], fill=rgb("#111A30"))            # hood fold
    d.line([153, 141, 144, 146], fill=rgb("#111A30"))
    d.rectangle([164, 146 + bob, 170, 148], fill=sil)            # typing hand
    # plant
    d.rectangle([22, 141, 34, 148], fill=rgb("#7A3F55"))
    sway = round(math.sin(2 * math.pi * t * 2))
    for dx, dy in ((-5, -8), (0, -13), (6, -9), (-2, -6), (3, -5)):
        d.line([28, 141, 28 + dx + (sway if dy < -8 else 0), 141 + dy], fill=rgb("#2F8F6B"))
        d.rectangle([27 + dx + (sway if dy < -8 else 0), 140 + dy, 30 + dx + (sway if dy < -8 else 0), 142 + dy],
                    fill=rgb("#3FB886"))
    # mug with steam
    d.rectangle([58, 142, 66, 148], fill=rgb("#C76B98"))
    d.rectangle([67, 143, 68, 146], outline=rgb("#C76B98"))
    for k in range(5):
        y = 140 - ((k * 2 + int(t * 40)) % 10)
        d.point((61 + round(math.sin(y / 2)), y), fill=rgb("#7E8BB5"))
    # books and desk lamp
    for i, col in enumerate(("#45668F", "#8A5FA8", "#4F8F7A")):
        d.rectangle([84, 145 - i * 3, 108 - i * 2, 147 - i * 3], fill=rgb(col))
    d.line([292, 148, 292, 128], fill=rgb("#33406A"), width=2)
    d.line([292, 128, 283, 124], fill=rgb("#33406A"), width=2)
    d.rectangle([277, 123, 285, 127], fill=rgb("#5C4A2E"))
    d.rectangle([278, 128, 284, 128], fill=rgb(C["amber"]))


def typed(t: float, seconds: float, titles: list[str]) -> str:
    """Text visible at time t. Frame 0 starts with the first title fully typed."""
    slot = seconds / len(titles)
    now = (t * seconds) % seconds
    index = int(now // slot) % len(titles)
    local = now - index * slot
    title = titles[index]
    erase_each, type_each, gap = .03, .065, .2
    erase_time = len(title) * erase_each
    nxt = titles[(index + 1) % len(titles)]
    type_time = len(nxt) * type_each
    hold = slot - erase_time - gap - type_time
    if local < hold:
        return title
    local -= hold
    if local < erase_time:
        return title[: len(title) - int(local / erase_each) - 1]
    local -= erase_time
    if local < gap:
        return ""
    return nxt[: int((local - gap) / type_each)]


def build(out: Path):
    profile = load("profile")
    name = profile["name"].upper()
    titles = profile["titles"]
    seconds = ANIM["hero_seconds"]
    back, city = _static_back(), _static_city()
    name_size = 88
    while text_w(name, font("pixelb", name_size)) > (SIGN[2] - SIGN[0] - 14) * S:
        name_size -= 2
    name_font, title_font = font("pixelb", name_size), font("pixel", 52)
    cx = (SIGN[0] + SIGN[2]) / 2 * S

    def render(t):
        img = back.copy()
        d = ImageDraw.Draw(img)
        _stars(d, t)
        _clouds(d, t)
        _aircraft(d, t)
        img.paste(city, (0, 0), city)
        _windows(d, t)
        _reflections(d, t)
        _train(d, t)
        _neon_road(d, t)
        _traffic(d, t)
        _sign(d)
        _rain(d, t)
        _droplets(d, t)
        _room(d, t)
        big = upscale(img, S)
        d = ImageDraw.Draw(big)
        ny = (SIGN[1] + 19) * S
        d.text((cx + 5, ny + 5), name, font=name_font, fill=rgb("#8E2E68"), anchor="mm")
        d.text((cx, ny), name, font=name_font, fill=rgb(C["text"]), anchor="mm")
        shown = typed(t, seconds, titles)
        ty = (SIGN[1] + 45) * S
        width = text_w(shown, title_font)
        left = cx - width / 2
        d.text((left, ty), shown, font=title_font, fill=rgb(C["mint"]), anchor="lm")
        if int(t * seconds * 2) % 2 == 0:
            d.rectangle([left + width + 8, ty - 18, left + width + 28, ty + 18], fill=rgb(C["mint"]))
        return big

    animate(loop_frames(seconds, ANIM["hero_frame_ms"]), render, out / "hero" / "hero.gif",
            ANIM["hero_frame_ms"], step=6, colors=128, still=out / "hero" / "hero.png")


if __name__ == "__main__":
    build(Path(__file__).resolve().parent.parent / "assets")
