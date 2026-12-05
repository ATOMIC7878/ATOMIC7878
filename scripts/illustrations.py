"""One original animated pixel scene per project, drawn on a 144x100 logical canvas.

Each function receives the draw context and t in [0, 1). All motion is periodic.
Add a scene by writing a function and registering it in SCENES.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from pixelkit import C, canvas, icon, mix, rng, rgb, tau

W, H = 144, 100


def _px(d, x, y, w, h, color):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgb(color))


def waveform(d, t, accent):
    """Message fragments, a recording under scan and connected evidence points."""
    for i, (x, y, w) in enumerate(((8, 8, 44), (60, 14, 34), (12, 28, 30))):
        lift = round(tau(t, 1, i / 3) * 1.5)
        _px(d, x, y + lift, w, 13, "#1E2B52")
        _px(d, x + 3, y + lift + 3, w - 10, 2, "#6B7FC0")
        _px(d, x + 3, y + lift + 8, w - 18, 2, "#45578F")
    for i in range(30):
        h = int(2 + 12 * abs(tau(t, 2, i / 11)) * abs(math.sin(i * .7)))
        d.line([8 + i * 4, 66 - h, 8 + i * 4, 66 + h], fill=rgb(accent), width=2)
    nodes = [(112, 14), (132, 34), (106, 42), (126, 88), (74, 90), (30, 86)]
    links = [(0, 1), (0, 2), (1, 2), (1, 3), (3, 4), (4, 5)]
    for a, b in links:
        d.line([nodes[a], nodes[b]], fill=rgb("#3A4B86"))
    for k, (a, b) in enumerate(links):
        p = (t * 2 + k / len(links)) % 1.0
        _px(d, int(nodes[a][0] + (nodes[b][0] - nodes[a][0]) * p) - 1,
            int(nodes[a][1] + (nodes[b][1] - nodes[a][1]) * p) - 1, 2, 2, C["amber"])
    for x, y in nodes:
        _px(d, x - 2, y - 2, 5, 5, C["cyan"])
    sx = 6 + int((1 - abs(2 * t - 1)) * 120)
    d.line([sx, 48, sx, 82], fill=rgb(C["text"]))
    _px(d, sx - 3, 47, 7, 2, C["text"])


def mri(d, t, accent):
    """A reading workstation: one large slice, a series strip and a scan line."""
    _px(d, 6, 6, 92, 88, "#03070D")
    d.rectangle([5, 5, 98, 94], outline=rgb("#2A3B66"))

    def knee(x, y, s, shade):
        d.rounded_rectangle([x + 16 * s, y, x + 38 * s, y + 30 * s], radius=int(7 * s), fill=rgb(shade[0]))
        d.ellipse([x + 11 * s, y + 24 * s, x + 43 * s, y + 42 * s], fill=rgb(shade[0]))
        d.ellipse([x + 14 * s, y + 48 * s, x + 40 * s, y + 58 * s], fill=rgb(shade[1]))
        d.rounded_rectangle([x + 18 * s, y + 52 * s, x + 36 * s, y + 80 * s], radius=int(5 * s), fill=rgb(shade[1]))
        d.ellipse([x + 4 * s, y + 28 * s, x + 12 * s, y + 46 * s], fill=rgb(shade[2]))
        d.line([x + 20 * s, y + 41 * s, x + 32 * s, y + 49 * s], fill=rgb(shade[2]), width=max(1, int(2 * s)))

    knee(25, 10, 1.0, ("#9AA8BF", "#7F8CA6", "#4A566F"))
    sy = 8 + int((1 - abs(2 * t - 1)) * 82)
    d.line([8, sy, 96, sy], fill=rgb(accent))
    d.line([8, sy + 1, 96, sy + 1], fill=mix(accent, "#03070D", .6))
    active = int(t * 4) % 4
    for i in range(4):
        y = 6 + i * 23
        _px(d, 106, y, 32, 20, "#03070D")
        knee(111 + i % 2, y + 2, .22, ("#8795AE", "#6B7891", "#3D475E"))
        d.rectangle([105, y - 1, 138, y + 20], outline=rgb(accent if i == active else "#24345C"))
    _px(d, 10, 10, 10, 2, C["mint"])
    _px(d, 10, 14, 6, 2, "#4A566F")
    _px(d, 82, 88, 12, 2, "#4A566F")


def orbit(d, t, accent):
    """Pixel Earth with satellites on intersecting orbits."""
    r = rng("orbit-stars")
    for i in range(40):
        _px(d, r.randrange(W), r.randrange(H), 1, 1, mix("#394570", "#DCE4FF", .5 + .5 * tau(t, 1, i / 9)))
    cx, cy = 72, 50

    def path(rx, ry, tilt, phase):
        a = 2 * math.pi * phase
        x, y = rx * math.cos(a), ry * math.sin(a)
        return (cx + x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt),
                math.sin(a))

    orbits = [(56, 17, -.45, 1, .05, accent), (60, 22, .5, -1, .4, C["cyan"]), (44, 40, 1.35, 1, .7, C["amber"])]
    for rx, ry, tilt, *_ in orbits:
        for k in range(90):
            x, y, z = path(rx, ry, tilt, k / 90)
            if z < 0:
                _px(d, int(x), int(y), 1, 1, "#2D3868")

    def satellites(front):
        for rx, ry, tilt, direction, off, col in orbits:
            x, y, z = path(rx, ry, tilt, direction * t + off)
            if (z >= 0) == front:
                _px(d, int(x) - 1, int(y) - 1, 3, 3, C["text"])
                _px(d, int(x) - 5, int(y), 3, 1, col)
                _px(d, int(x) + 3, int(y), 3, 1, col)

    satellites(False)
    d.ellipse([cx - 24, cy - 24, cx + 24, cy + 24], fill=rgb("#1B5E9E"))
    land = Image.new("L", (49, 49), 0)
    ld = ImageDraw.Draw(land)
    for base, y, w, h in ((0, 10, 14, 9), (20, 24, 11, 14), (40, 14, 17, 8), (62, 32, 12, 7)):
        for rep in (-80, 0, 80):
            x = (base + int(t * 80)) % 80 + rep - 10
            ld.ellipse([x, y, x + w, y + h], fill=255)
    globe = Image.new("L", (49, 49), 0)
    ImageDraw.Draw(globe).ellipse([0, 0, 48, 48], fill=255)
    for y in range(49):
        for x in range(49):
            if globe.getpixel((x, y)) and land.getpixel((x, y)):
                d.point((cx - 24 + x, cy - 24 + y), fill=rgb("#3FB886"))
    d.chord([cx - 24, cy - 24, cx + 24, cy + 24], 20, 130, fill=None, outline=rgb("#0E3560"))
    d.arc([cx - 25, cy - 25, cx + 25, cy + 25], 160, 300, fill=rgb(C["cyan"]))
    for rx, ry, tilt, *_ in orbits:
        for k in range(90):
            x, y, z = path(rx, ry, tilt, k / 90)
            if z >= 0 and k % 2 == 0:
                _px(d, int(x), int(y), 1, 1, "#6E7DBE")
    satellites(True)


def forest(d, t, accent):
    """Moving canopy, a sensor post and readings sent to a relay."""
    for x in range(-4, 150, 13):
        h = 24 + (x * 7) % 17
        d.polygon([(x, 78), (x + 8, 78 - h), (x + 16, 78)], fill=rgb("#10323A"))
    for i, (x, h) in enumerate(((12, 54), (34, 40), (108, 46), (130, 58))):
        sway = round(tau(t, 2, i / 4) * 1.4)
        _px(d, x - 1, 86 - h // 3, 3, h // 3, "#5A4033")
        for k in range(3):
            y = 86 - h // 3 - k * (h // 5)
            half = 13 - k * 3
            d.polygon([(x - half, y), (x + sway * k // 2, y - h // 3), (x + half, y)],
                      fill=rgb(["#1F6B55", "#2A8668", "#37A27C"][k]))
    _px(d, 0, 86, W, 14, "#14332F")
    for x in range(2, W, 7):
        _px(d, x + round(tau(t, 2, x / 40)), 83, 1, 3, "#37A27C")
    _px(d, 70, 52, 3, 36, "#7586B5")                      # sensor post
    _px(d, 63, 56, 17, 13, "#23315E")
    _px(d, 66, 59, 4, 3, accent if int(t * 8) % 2 else "#1F6B55")
    _px(d, 73, 59, 4, 3, C["amber"])
    _px(d, 66, 65, 11, 1, "#6B7FC0")
    for k in range(3):
        p = (t * 2 + k / 3) % 1.0
        radius = 5 + int(p * 18)
        d.arc([71 - radius, 51 - radius, 71 + radius, 51 + radius], 210, 330, fill=mix(C["cyan"], "#0B1B2E", p))
    _px(d, 116, 10, 18, 9, "#23315E")                      # cloud relay
    _px(d, 120, 6, 10, 5, "#23315E")
    for k in range(5):
        p = (t + k / 5) % 1.0
        _px(d, int(74 + 44 * p), int(48 - 34 * p - 8 * 4 * p * (1 - p)), 2, 2, C["mint"] if k % 2 else C["amber"])
    for i in range(8):
        x = (i * 23 + int(t * W)) % W
        _px(d, x, 20 + (i * 11) % 40 + round(tau(t, 3, i / 8) * 3), 2, 1, "#65C79B")


def traffic(d, t, accent):
    """Top-down intersection with signals, vehicles and two candidate routes."""
    for x, y in ((4, 4), (30, 6), (100, 4), (122, 8), (6, 74), (34, 72), (102, 70), (124, 76)):
        _px(d, x, y, 18, 20, "#1A2548")
        for k in range(3):
            _px(d, x + 3 + k * 5, y + 4, 2, 2, C["amber"] if (x + k) % 3 else "#8FB8FF")
    _px(d, 0, 36, W, 28, "#202A45")
    _px(d, 58, 0, 28, H, "#202A45")
    for x in range(2, W, 12):
        if not 54 < x < 86:
            _px(d, x, 49, 6, 1, "#8C9CC8")
    for y in range(2, H, 12):
        if not 30 < y < 64:
            _px(d, 71, y, 1, 6, "#8C9CC8")
    route_a = [(0, 56), (79, 56), (79, 0)]
    route_b = [(0, 56), (26, 56), (26, 31), (100, 31), (100, 0)]
    for route, col in ((route_a, accent), (route_b, C["cyan"])):
        total = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(route, route[1:]))
        s = int(t * 24) % 6
        for pos in range(s, total, 6):
            left = pos
            for a, b in zip(route, route[1:]):
                seg = abs(b[0] - a[0]) + abs(b[1] - a[1])
                if left <= seg:
                    k = left / seg
                    _px(d, int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k), 2, 2, col)
                    break
                left -= seg
    green = t < .5
    # East-west moves during the first half, north-south during the second; cars wait off-screen.
    first, second = min(1.0, t * 2), max(0.0, t * 2 - 1)
    for off, col in ((0, C["pink"]), (26, C["mint"])):
        x = int(first * (W + 60)) - 14 - off
        if green:
            _px(d, x, 39, 12, 7, col)
            _px(d, x + 8, 40, 2, 5, "#0B1122")
        y = int(second * (H + 60)) - 14 - off
        if not green:
            _px(d, 62, y, 7, 12, "#8FB8FF" if col == C["pink"] else C["amber"])
            _px(d, 63, y + 8, 5, 2, "#0B1122")
    for x, y, east_west in ((52, 28, True), (88, 66, True), (88, 28, False), (52, 66, False)):
        on = green if east_west else not green
        _px(d, x, y, 5, 7, "#05080F")
        _px(d, x + 1, y + 1, 3, 2, "#5A1F2E" if on else "#FF5C7A")
        _px(d, x + 1, y + 4, 3, 2, C["mint"] if on else "#17423A")


def library(d, t, accent):
    """Shelves, folders and note pages drifting upward."""
    cols = [C["pink"], C["cyan"], C["amber"], C["purple"], C["mint"], "#8FB8FF"]
    r = rng("shelves")
    for shelf in (30, 60, 90):
        _px(d, 4, shelf, 136, 3, "#6B4A55")
        x = 7
        while x < 132:
            if 50 < x < 90 and shelf == 90:
                x += 4
                continue
            w, h = r.randint(4, 7), r.randint(16, 24)
            col = mix(r.choice(cols), "#14213D", .3)
            _px(d, x, shelf - h, w, h, col)
            _px(d, x + 1, shelf - h + 3, w - 2, 2, mix(col, "#FFFFFF", .35))
            x += w + 1
    _px(d, 54, 72, 36, 18, "#14213D")                      # open folder
    _px(d, 56, 68, 14, 5, accent)
    _px(d, 54, 74, 36, 16, accent)
    _px(d, 57, 78, 30, 2, "#FFFFFF")
    for i in range(4):
        p = (t + i / 4) % 1.0
        x = int(66 + (i - 1.5) * 26 * p + round(tau(t, 2, i / 4) * 3))
        y = int(70 - p * 78)
        _px(d, x, y, 12, 15, "#EAF0FA")
        _px(d, x + 9, y, 3, 3, "#9FB0CF")
        for k in range(4):
            _px(d, x + 2, y + 4 + k * 3, 8 - k % 2 * 3, 1, "#5A6B9E")


def server(d, t, accent):
    """Requests travel from a client through API nodes into the database."""
    _px(d, 6, 36, 30, 22, "#23315E")
    _px(d, 9, 39, 24, 15, "#071A22")
    for k, ln in enumerate((16, 20, 11)):
        _px(d, 12, 42 + k * 4, ln, 2, C["cyan"])
    _px(d, 2, 60, 38, 3, "#42559A")
    for i in range(5):
        y = 10 + i * 16
        _px(d, 60, y, 34, 13, "#1E2B52")
        _px(d, 60, y, 34, 1, "#42559A")
        for k in range(3):
            lit = (int(t * 24) + i * 3 + k * 5) % 7 < 3
            _px(d, 64 + k * 5, y + 5, 3, 3, C["mint"] if lit else "#245246")
        for k in range(3):
            _px(d, 81, y + 3 + k * 3, 10, 1, "#42559A")
    for k in range(4):
        _px(d, 112, 32 + k * 11, 28, 9, mix(accent, "#14213D", .35 + k * .08))
        d.ellipse([112, 28 + k * 11, 139, 36 + k * 11], fill=rgb(mix(accent, "#14213D", .15)))
    routes = [((38, 47), (59, 16)), ((38, 47), (59, 48)), ((38, 47), (59, 80)),
              ((95, 16), (111, 38)), ((95, 48), (111, 49)), ((95, 80), (111, 60))]
    for a, b in routes:
        d.line([a, b], fill=rgb("#31406B"))
    for i, (a, b) in enumerate(routes):
        p = (t * 3 + i / len(routes)) % 1.0
        _px(d, int(a[0] + (b[0] - a[0]) * p) - 1, int(a[1] + (b[1] - a[1]) * p) - 1, 3, 3,
            C["amber"] if i < 3 else C["mint"])


def highway(d, t, accent):
    """A car on a mountain road at dusk; scenery scrolls in whole cycles."""
    for i, col in enumerate(("#14213D", "#26285A", "#43306B", "#6E3B72", "#B65A6E")):
        _px(d, 0, i * 11, W, 11, col)
    d.ellipse([96, 24, 118, 46], fill=rgb(C["amber"]))
    for layer, (period, base, h, col, speed) in enumerate(((72, 62, 30, "#2B2652", 1), (48, 68, 22, "#1A1B3C", 2))):
        shift = int(t * period * speed) % period
        for k in range(-1, W // period + 2):
            x = k * period - shift
            d.polygon([(x, base), (x + period // 2, base - h), (x + period, base)], fill=rgb(col))
    _px(d, 0, 62, W, 12, "#0F1730")
    shift = int(t * 36 * 3) % 36
    for x in range(-shift, W + 36, 36):
        d.polygon([(x, 72), (x + 5, 56), (x + 10, 72)], fill=rgb("#123A3A"))
    _px(d, 0, 72, W, 28, "#1E2236")
    _px(d, 0, 74, W, 1, "#8C9CC8")
    shift = int(t * 24 * 8) % 24
    for x in range(-shift, W + 24, 24):
        _px(d, x, 90, 12, 2, C["amber"])
    bob = 1 if int(t * 36) % 2 else 0
    y = 72 + bob
    _px(d, 38, y, 52, 11, accent)
    _px(d, 50, y - 9, 28, 9, accent)
    _px(d, 53, y - 7, 10, 6, "#14213D")
    _px(d, 66, y - 7, 9, 6, "#14213D")
    _px(d, 88, y + 3, 3, 3, "#FFF4CF")
    _px(d, 37, y + 3, 3, 3, "#FF5C7A")
    d.polygon([(92, y + 3), (122, y), (122, y + 10)], fill=rgb("#4A4636"))
    for wx in (45, 73):
        d.ellipse([wx, 80, wx + 11, 91], fill=rgb("#05080F"))
        a = 2 * math.pi * t * 12
        d.line([wx + 5 - 3 * math.cos(a), 85 - 3 * math.sin(a), wx + 6 + 3 * math.cos(a), 86 + 3 * math.sin(a)],
               fill=rgb("#8C9CC8"))
    for k in range(3):
        p = (t * 6 + k / 3) % 1.0
        _px(d, int(34 - p * 24), 82 - int(p * 3), 3 - int(p * 2), 2, "#4A5580")


def blueprint(d, t, accent):
    """Default scene for a newly discovered repository."""
    for x in range(0, W, 12):
        d.line([x, 0, x, H], fill=rgb("#17264A"))
    for y in range(0, H, 12):
        d.line([0, y, W, y], fill=rgb("#17264A"))
    _px(d, 46, 34, 52, 50, "#1E2B52")
    d.rectangle([46, 34, 97, 83], outline=rgb(accent))
    for i in range(4):
        for k in range(4):
            lit = (int(t * 16) + i * 3 + k) % 9 < 4
            _px(d, 52 + k * 11, 41 + i * 10, 6, 5, C["amber"] if lit else "#34426E")
    _px(d, 18, 14, 3, 70, "#7586B5")
    _px(d, 18, 14, 70, 3, "#7586B5")
    hook = 40 + int((1 - abs(2 * t - 1)) * 40)
    d.line([hook, 17, hook, 28], fill=rgb("#C9D4F5"))
    _px(d, hook - 4, 28, 9, 4, accent)
    _px(d, 0, 84, W, 16, "#0F1733")
    icon(d, 116, 62, "branch", accent, 2)


SCENES = {"waveform": waveform, "mri": mri, "orbit": orbit, "forest": forest, "traffic": traffic,
          "library": library, "server": server, "highway": highway, "blueprint": blueprint}
BACKGROUNDS = {"waveform": "#0B1430", "mri": "#0A1020", "orbit": "#070B1C", "forest": "#0B1B2E",
               "traffic": "#111A35", "library": "#1A1630", "server": "#0A1228", "highway": "#14213D",
               "blueprint": "#0D1A38"}


def render(name: str, t: float, accent: str, width: int = W) -> Image.Image:
    """A scene centred on a canvas of the requested logical width."""
    name = name if name in SCENES else "blueprint"
    art = canvas(W, H, BACKGROUNDS[name])
    SCENES[name](ImageDraw.Draw(art), t, accent)
    if width == W:
        return art
    wide = canvas(width, H, BACKGROUNDS[name])
    side = (width - W) // 2
    # extend the edge columns so full-bleed scenes stay seamless on wider cards
    wide.paste(art.crop((0, 0, 1, H)).resize((side, H), Image.NEAREST), (0, 0))
    wide.paste(art.crop((W - 1, 0, W, H)).resize((width - W - side, H), Image.NEAREST), (side + W, 0))
    wide.paste(art, (side, 0))
    return wide
