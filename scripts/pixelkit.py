"""Shared drawing toolkit: theme, fonts, pixel icons, panels and GIF/PNG writers.

Pixel artwork is drawn on a small logical canvas and scaled by a whole number with
nearest-neighbour sampling. Text is rendered afterwards at full resolution.
"""
from __future__ import annotations

import hashlib
import math
import random
from functools import lru_cache
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFont, GifImagePlugin

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "assets" / "fonts"


def load(name: str) -> dict:
    return yaml.safe_load((ROOT / "config" / f"{name}.yml").read_text(encoding="utf-8"))


THEME = load("theme")
C = THEME["colors"]
ANIM = THEME["animation"]


def rgb(value, alpha: int | None = None):
    if isinstance(value, str):
        value = value.lstrip("#")
        value = tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(value[:3]) if alpha is None else (*value[:3], alpha)


def mix(a, b, t: float):
    a, b = rgb(a), rgb(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rng(seed: str) -> random.Random:
    return random.Random(int(hashlib.sha256(seed.encode()).hexdigest()[:12], 16))


# ---------------------------------------------------------------- fonts
@lru_cache(maxsize=None)
def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    files = {
        "pixel": "Silkscreen-Regular.ttf",
        "pixelb": "Silkscreen-Bold.ttf",
        "mono": "IBMPlexMono-Regular.ttf",
        "monob": "IBMPlexMono-SemiBold.ttf",
    }
    if kind in files:
        return ImageFont.truetype(str(FONTS / files[kind]), size)
    weight = {"body": 450, "semi": 600, "bold": 750}[kind]
    face = ImageFont.truetype(str(FONTS / "Inter-Variable.ttf"), size)
    values = []
    for axis in face.get_variation_axes():
        name = axis["name"].decode() if isinstance(axis["name"], bytes) else axis["name"]
        if "weight" in name.lower():
            values.append(weight)
        else:  # optical size
            values.append(max(axis["minimum"], min(axis["maximum"], size)))
    face.set_variation_by_axes(values)
    return face


def text_w(s: str, f) -> int:
    return int(f.getlength(s))


def fit(s: str, kind: str, size: int, max_w: int, floor: int = 16):
    while size > floor and text_w(s, font(kind, size)) > max_w:
        size -= 1
    return font(kind, size)


def wrap(s: str, f, max_w: int) -> list[str]:
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if text_w(trial, f) <= max_w or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def paragraph(d: ImageDraw.ImageDraw, xy, s, f, fill, max_w, leading) -> int:
    x, y = xy
    for line in wrap(s, f, max_w):
        d.text((x, y), line, font=f, fill=rgb(fill))
        y += leading
    return y


# ---------------------------------------------------------------- pixel icons (original, 11x11)
_ICONS = {
    "person": "....###....|...#####...|...#####...|...#####...|....###....|...........|..#######..|.#########.|###########|###########|###########",
    "grid": "####...####|####...####|####...####|####...####|...........|...........|...........|####...####|####...####|####...####|####...####",
    "folder": "...........|.####......|######.....|###########|#.........#|###########|###########|###########|###########|###########|...........",
    "chart": "...........|........###|........###|....###.###|....###.###|....###.###|###.###.###|###.###.###|###.###.###|...........|###########",
    "flag": ".#.........|.########..|.#########.|.########..|.#########.|.########..|.#.........|.#.........|.#.........|.#.........|###........",
    "antenna": "..#.....#..|.#..###..#.|.#.#...#.#.|.#..###..#.|..#..#..#..|.....#.....|....###....|....#.#....|...##.##...|...#...#...|..###.###..",
    "database": "..#######..|.#########.|..#######..|...........|.#.#####.#.|.#########.|..#######..|...........|.#.#####.#.|.#########.|..#######..",
    "markup": "...........|........#..|..#....#...|.#.....#.#.|#.....#...#|#.....#...#|.#...#...#.|..#..#..#..|....#......|...........|...........",
    "palette": "...#####...|..#######..|.##.##.###.|##########.|#.######...|#########..|##.########|##########.|.#.#######.|..#######..|...#####...",
    "atom": "....###....|..##...##..|.#.#...#.#.|#...#.#...#|#....#....#|#...###...#|#....#....#|#...#.#...#|.#.#...#.#.|..##...##..|....###....",
    "bolt": "......###..|.....###...|....###....|...###.....|..#######..|.....###...|....###....|...###.....|...##......|..##.......|..#........",
    "node": ".....#.....|...##.##...|.##.....##.|#.........#|#...###...#|#...###...#|#...###...#|#.........#|.##.....##.|...##.##...|.....#.....",
    "route": ".###.......|.#.#.......|.###.......|..#........|..#######..|........#..|........#..|..#######..|..#....###.|.......#.#.|.......###.",
    "plug": "...#...#...|...#...#...|...#...#...|.#########.|.#########.|.#########.|..#######..|...#####...|.....#.....|.....#.....|.....##....",
    "document": ".######....|.#....##...|.#....#.#..|.#....####.|.#.......#.|.#.#####.#.|.#.......#.|.#.#####.#.|.#.......#.|.#.......#.|.#########.",
    "table": "###########|###########|#....#....#|#....#....#|###########|#....#....#|#....#....#|###########|#....#....#|#....#....#|###########",
    "cursor": ".#.........|.##........|.###.......|.####......|.#####.....|.######....|.#######...|.####......|.#..##.....|.....##....|.....##....",
    "check": "...........|.........##|........###|.......###.|......###..|##...###...|###.###....|.#####.....|..###......|...#.......|...........",
    "clipboard": "....###....|.###...###.|.#.#####.#.|.#.......#.|.#.##.##.#.|.#.......#.|.#.##.##.#.|.#.......#.|.#.##.##.#.|.#.......#.|.#########.",
    "bug": "..#.....#..|...#...#...|....###....|...#####...|##.......##|..###.###..|####.#.####|..###.###..|##.##.##.##|...##.##...|.#..###..#.",
    "loop": "...#####...|..##...##.#|.##.....###|.#.....####|.#.........|...........|.........#.|####.....#.|###.....##.|#.##...##..|...#####...",
    "browser": "###########|#.#.#.....#|###########|###########|#.........#|#..#......#|#...#.....#|#..#..###.#|#.........#|#.........#|###########",
    "flask": "...#####...|....#.#....|....#.#....|....#.#....|...#...#...|...#...#...|..#.....#..|..#######..|.#########.|###########|.#########.",
    "send": "...........|##.........|.####......|..######...|..########.|...########|..########.|..######...|.####......|##.........|...........",
    "gauge": "...........|...#####...|..#.....#..|.#......##.|#......##.#|#.....##..#|#....##...#|#...###...#|#...###...#|...........|###########",
    "phone": "..#######..|..#.....#..|..#.###.#..|..#.....#..|..#.....#..|..#.....#..|..#.....#..|..#.....#..|..#######..|..###.###..|..#######..",
    "list": "...........|##.########|##.########|...........|##.########|##.########|...........|##.########|##.########|...........|...........",
    "nodes": ".....##....|.....##....|....#..#...|...#....#..|..#......#.|.##......##|.##......##|..##....##.|....####...|...........|...........",
    "wave": "...........|.....#.....|.....#.....|...#.#.....|...#.#.#...|.#.#.#.#.#.|##########.|.#.#.#.#.#.|...#.#.#...|...#.#.....|.....#.....",
    "scan": "###.....###|#.........#|#.........#|...#####...|...........|###########|...........|...#####...|#.........#|#.........#|###.....###",
    "image": "###########|#.........#|#......##.#|#......##.#|#.........#|#...#.....#|#..###..#.#|#.#####.###|###########|###########|...........",
    "mic": "....###....|...#####...|...#####...|...#####...|.#.#####.#.|.#.#####.#.|.#..###..#.|..#.....#..|...#####...|.....#.....|...#####...",
    "globe": "...#####...|..#..#..#..|.#..#.#..#.|###########|#...#.#...#|#...#.#...#|#...#.#...#|###########|.#..#.#..#.|..#..#..#..|...#####...",
    "chip": "..#.#.#.#..|..#.#.#.#..|###########|..#.....#..|###.###.###|..#.###.#..|###.###.###|..#.....#..|###########|..#.#.#.#..|..#.#.#.#..",
    "board": "###########|#.#.#.#.#.#|#.........#|#.###..##.#|#.###..##.#|#.###.....#|#.....###.#|#.##..###.#|#.........#|#.#.#.#.#.#|###########",
    "cube": ".....#.....|...##.##...|.##.....##.|##.......##|#.##...##.#|#...###...#|#....#....#|#....#....#|.##..#..##.|...#.#.#...|.....#.....",
    "terminal": "###########|#.........#|#.#.......#|#..#......#|#...#.....#|#..#......#|#.#..####.#|#.........#|#.........#|###########|...........",
    "branch": "..##.......|..##....##.|...#....##.|...#.....#.|...#....#..|...#...#...|...#..#....|...###.....|...#.......|..##.......|..##.......",
    "mail": "...........|###########|##.......##|#.#.....#.#|#..#...#..#|#...#.#...#|#....#....#|#.........#|#.........#|###########|...........",
    "card": "...........|###########|#.........#|#.##..###.#|#.##......#|#.....###.#|#####.....#|#####.###.#|#.........#|###########|...........",
    "open": "...........|....#######|........###|.####..#.##|.#....#..##|.#...#....#|.#..#...#..|.#......#..|.#......#..|.########..|...........",
    "star": ".....#.....|.....#.....|....###....|....###....|###########|.#########.|...#####...|...#####...|..###.###..|..#.....#..|...........",
    "fork": "##.......##|##.......##|.#.......#.|.#.......#.|..#.....#..|...#####...|.....#.....|.....#.....|.....#.....|....##.....|....##.....",
    "wheel": "...#####...|.##.....##.|.#.......#.|#.........#|###########|#...###...#|#...###...#|#....#....#|.#...#...#.|.##..#..##.|...#####...",
    "trophy": "..#######..|###########|#.#######.#|#.#######.#|.#########.|...#####...|....###....|.....#.....|.....#.....|...#####...|..#######..",
    "search": "...####....|.##....##..|.#......#..|#........#.|#........#.|#........#.|.#......#..|.##....##..|...####.##.|.........##|..........#",
}


def icon(d: ImageDraw.ImageDraw, x: int, y: int, name: str, color, scale: int = 1):
    for row, line in enumerate(_ICONS.get(name, _ICONS["cube"]).split("|")):
        for col, ch in enumerate(line):
            if ch == "#":
                d.rectangle([x + col * scale, y + row * scale,
                             x + (col + 1) * scale - 1, y + (row + 1) * scale - 1], fill=rgb(color))


def code_icon(d, x, y, code: str, color, size: int):
    """A square monogram tile for technologies, deliberately not a vendor logo."""
    d.rectangle([x, y, x + size - 1, y + size - 1], outline=rgb(color), width=2)
    f = fit(code, "pixelb", int(size * .6), size - 6, floor=8)
    d.text((x + size / 2, y + size / 2), code, font=f, fill=rgb(color), anchor="mm")


# ---------------------------------------------------------------- surfaces
def pixel_mask(size, step: int) -> Image.Image:
    """Opaque rectangle with stepped pixel corners."""
    w, h = size
    m = Image.new("L", size, 255)
    d = ImageDraw.Draw(m)
    for i, cut in enumerate((3, 2, 1)):
        for x0, x1 in ((0, cut * step - 1), (w - cut * step, w - 1)):
            d.rectangle([x0, i * step, x1, (i + 1) * step - 1], fill=0)
            d.rectangle([x0, h - (i + 1) * step, x1, h - i * step - 1], fill=0)
    return m


def panel(w: int, h: int, accent, top=None, bottom=None, step: int = 4) -> Image.Image:
    top, bottom = top or C["navy"], bottom or C["background"]
    img = Image.new("RGB", (w, h), rgb(bottom))
    d = ImageDraw.Draw(img)
    bands = 12
    for i in range(bands):
        d.rectangle([0, h * i // bands, w, h * (i + 1) // bands], fill=mix(top, bottom, i / (bands - 1)))
    d.rectangle([step * 3, 0, w - step * 3 - 1, step - 1], fill=rgb(accent))
    side = mix(accent, bottom, .65)
    d.rectangle([0, step * 3, step // 2, h - step * 3], fill=side)
    d.rectangle([w - step // 2 - 1, step * 3, w, h - step * 3], fill=side)
    d.rectangle([step * 3, h - step // 2 - 1, w - step * 3, h], fill=side)
    return img


def rounded(img: Image.Image, step: int = 4) -> Image.Image:
    out = img.convert("RGBA")
    out.putalpha(pixel_mask(out.size, step))
    return out


def upscale(img: Image.Image, scale: int) -> Image.Image:
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST)


def skyline(d, x0, x1, base, min_h, max_h, color, seed, window=None, density=.25, min_w=6, max_w=14):
    r = rng(seed)
    x = x0
    while x < x1:
        w, h = r.randint(min_w, max_w), r.randint(min_h, max_h)
        d.rectangle([x, base - h, min(x + w - 1, x1), base], fill=rgb(color))
        if r.random() < .3:
            d.rectangle([x + 1, base - h - 2, x + 3, base - h - 1], fill=rgb(color))
        if window:
            for wy in range(base - h + 2, base - 1, 3):
                for wx in range(x + 1, min(x + w - 1, x1), 3):
                    if r.random() < density:
                        d.point((wx, wy), fill=rgb(window))
        x += w + r.randint(0, 2)


# ---------------------------------------------------------------- writers
def save_png(img: Image.Image, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def save_gif(frames: list[Image.Image], path: Path, frame_ms: int, colors: int = 192):
    """Write a looping GIF with one global palette and no dithering.

    Pixels that do not change between frames are stored as transparent, which keeps
    files small and guarantees that static colours never shimmer.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    frames = [f.convert("RGBA") for f in frames]
    w, h = frames[0].size
    picks = frames[:: max(1, len(frames) // 8)][:9]
    sheet = Image.new("RGB", (w, h * len(picks)))
    for i, f in enumerate(picks):
        sheet.paste(f.convert("RGB"), (0, h * i))
    base = sheet.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = base.getpalette()[: colors * 3]
    pal += [0] * (colors * 3 - len(pal)) + [0] * (768 - colors * 3)
    ref = Image.new("P", (1, 1))
    # Fill unused slots with the first colour so quantising never selects them.
    ref.putpalette(pal[: colors * 3] + pal[:3] * (256 - colors))
    t_index = 255

    indexed = []
    for f in frames:
        q = f.convert("RGB").quantize(palette=ref, dither=Image.Dither.NONE)
        data = q.point(lambda v: 0 if v >= colors else v)
        indexed.append((data, f.getchannel("A")))

    full_palette = pal[:768]

    def with_palette(im):
        im.putpalette(full_palette)
        return im

    first, alpha = indexed[0]
    first = with_palette(first.copy())
    first.paste(t_index, mask=alpha.point(lambda a: 255 if a < 128 else 0))

    chunks = []  # [image, offset, duration]
    chunks.append([first, (0, 0), frame_ms])
    previous = indexed[0][0]
    for current, _ in indexed[1:]:
        diff = ImageChops.difference(Image.frombytes("L", current.size, current.tobytes()),
                                     Image.frombytes("L", previous.size, previous.tobytes()))
        box = diff.getbbox()
        if box is None:
            chunks[-1][2] += frame_ms
            continue
        part = with_palette(current.crop(box))
        part.paste(t_index, mask=diff.crop(box).point(lambda v: 255 if v == 0 else 0))
        chunks.append([part, box[:2], frame_ms])
        previous = current

    with open(path, "wb") as fh:
        head = first.copy()
        head.info["transparency"] = t_index
        for block in GifImagePlugin.getheader(head, palette=bytes(full_palette),
                                              info={"optimize": False, "transparency": t_index})[0]:
            fh.write(block)
        fh.write(b"!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00")
        for im, offset, duration in chunks:
            for block in GifImagePlugin.getdata(im, offset, duration=duration, disposal=1,
                                                transparency=t_index):
                fh.write(block)
        fh.write(b";")


def animate(count: int, render, path: Path, frame_ms: int, step: int | None = 4,
            colors: int = 192, still: Path | None = None):
    frames = []
    for i in range(count):
        f = render(i / count)
        frames.append(rounded(f, step) if step else f)
    save_gif(frames, path, frame_ms, colors)
    if still:
        save_png(frames[0], still)


def clean(value) -> str:
    """Strip em dashes and emoji from text that comes from GitHub or config."""
    out = str(value or "").replace("\u2014", ", ").replace("\u2013", "-")
    out = "".join(ch for ch in out if ord(ch) < 0x2190 or 0x3000 <= ord(ch) < 0xD800)
    return " ".join(out.split()).replace(" ,", ",")


def slug(value: str) -> str:
    return "".join(ch if ch.isalnum() else "-" for ch in value.lower()).strip("-")


def tau(t: float, cycles: float = 1, phase: float = 0) -> float:
    return math.sin(2 * math.pi * (t * cycles + phase))


def canvas(w: int, h: int, color=None) -> Image.Image:
    return Image.new("RGB", (w, h), rgb(color or C["background"]))


def loop_frames(seconds: float, frame_ms: int) -> int:
    return round(seconds * 1000 / frame_ms)
