"""Living Contribution City: one building per week, height proportional to its contributions."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PIL import ImageDraw

from pixelkit import ANIM, C, animate, canvas, font, loop_frames, mix, rng, rgb, tau, upscale

SKIES = {
    "night": ("#070B14", "#0A1122", "#0F1A34", "#17264C", "#253061"),
    "dawn": ("#1B1E46", "#34305F", "#5B3F70", "#8D5575", "#C07A74"),
    "day": ("#122044", "#182B55", "#1F3966", "#2A4A76", "#385D84"),
    "dusk": ("#161A40", "#2E285A", "#52326B", "#853F6D", "#B75F62"),
}
MAX_WEATHER_AGE_HOURS = 24


def daypart(hour: int) -> str:
    if 5 <= hour < 7:
        return "dawn"
    if 7 <= hour < 17:
        return "day"
    if 17 <= hour < 19:
        return "dusk"
    return "night"


def describe_weather(code: int) -> tuple[str, str]:
    """(label, kind) for a WMO weather code."""
    if code == 0:
        return "clear sky", "clear"
    if code in (1, 2):
        return "partly cloudy", "cloudy"
    if code == 3:
        return "overcast", "overcast"
    if code in (45, 48):
        return "fog", "fog"
    if 51 <= code <= 57:
        return "drizzle", "rain"
    if 61 <= code <= 67 or 80 <= code <= 82:
        return "rain", "rain"
    if 95 <= code <= 99:
        return "thunderstorm", "rain"
    return "mixed conditions", "cloudy"


def environment(weather, generated_at: str) -> dict:
    """What the sky shows. Stale or missing weather becomes a neutral sky, never an invented one."""
    now = datetime.fromisoformat(generated_at)
    env = {"part": daypart(now.hour), "kind": "neutral", "stamp": now, "text": "weather unavailable"}
    if weather and weather.get("fetched_at"):
        seen = datetime.fromisoformat(weather["fetched_at"])
        if 0 <= (now - seen).total_seconds() <= MAX_WEATHER_AGE_HOURS * 3600:
            label, kind = describe_weather(weather["code"])
            env.update(kind=kind, text=f"{round(weather['temperature_c'])}°C, {label}")
            if seen.strftime("%Y%m%d%H") != now.strftime("%Y%m%d%H"):
                env["text"] += f" (read {seen:%d %b %H:%M})"
    return env


def building_height(count: int, peak: int, max_h: int) -> int:
    """Linear scale shared by every building. Zero weeks have no building at all."""
    if count <= 0 or peak <= 0:
        return 0
    return max(2, round(count / peak * max_h))


def level(count: int, peak: int) -> int:
    if count <= 0 or peak <= 0:
        return 0
    return min(4, 1 + int((count / peak) * 3.999))


LEVEL_COLORS = ("#27365F", "#2F6F80", "#3E9C8C", "#65C9A4", "#8DF5C4")


def city(summary, weather, generated_at: str, out: Path, mobile: bool):
    env = environment(weather, generated_at)
    weeks = summary["weeks"][-53:] if summary else []
    peak = max([w["count"] for w in weeks] + [0])
    if mobile:
        W, H, S, pitch, bw, ground, max_h = 240, 196, 3, 4, 3, 142, 62
    else:
        W, H, S, pitch, bw, ground, max_h = 415, 178, 4, 7, 6, 128, 74
    x_start = (W - pitch * 53) // 2 + (53 - len(weeks)) * pitch
    road = ground + 3
    walk = ground + 16
    sky = SKIES[env["part"]]

    base = canvas(W, H, "#070B14")
    d = ImageDraw.Draw(base)
    band = ground // len(sky) + 1
    for i, col in enumerate(sky):
        if env["kind"] in ("overcast", "rain", "fog"):
            col = mix(col, "#2A3148", .45)
        d.rectangle([0, i * band, W, (i + 1) * band], fill=rgb(col))
    if env["kind"] in ("clear", "cloudy", "neutral"):
        mx, my = W - 30, 54 if mobile else 34
        if env["part"] in ("night", "neutral"):
            d.ellipse([mx, my, mx + 11, my + 11], fill=rgb("#F4E9C1"))
            d.ellipse([mx + 4, my - 2, mx + 15, my + 9], fill=rgb(sky[1]))
        else:
            d.ellipse([mx, my, mx + 12, my + 12], fill=rgb("#FFD98A"))
    r = rng("skyline-back")
    x = 0
    while x < W:                                   # faint decorative city, clearly unlike data buildings
        bwid, bh = r.randint(8, 18), r.randint(5, 16)
        d.rectangle([x, ground - bh, x + bwid, ground], fill=mix(sky[-1], "#0B1122", .55))
        x += bwid + 1
    d.rectangle([0, ground, W, H], fill=rgb("#0B1020"))
    d.rectangle([0, ground, W, ground + 1], fill=rgb("#3A4468"))
    d.rectangle([0, road, W, walk - 3], fill=rgb("#11172B"))
    for x in range(0, W, 12):
        d.rectangle([x, road + 6, x + 5, road + 6], fill=rgb("#3A4468"))
    d.rectangle([0, walk - 2, W, walk + 7], fill=rgb("#1A2240"))

    windows, labels = [], []
    last_month_x = -99
    peak_index = max(range(len(weeks)), key=lambda i: weeks[i]["count"]) if peak else None
    track_y = ground - 26

    def buildings(draw):
        nonlocal last_month_x
        for i, week in enumerate(weeks):
            x = x_start + i * pitch
            count = week["count"]
            h = building_height(count, peak, max_h)
            if h == 0:                              # vacant lot: a low fence, sometimes a small tree
                draw.rectangle([x, ground - 1, x + bw - 1, ground - 1], fill=rgb("#4A5A8C"))
                if i % 7 == 3:                      # pocket park
                    draw.rectangle([x + 1, ground - 3, x + 1, ground - 2], fill=rgb("#5A4033"))
                    draw.rectangle([x, ground - 5, x + 2, ground - 4], fill=rgb("#37A27C"))
                elif i % 11 == 6:                    # park lamp
                    draw.rectangle([x + 1, ground - 5, x + 1, ground - 2], fill=rgb("#7586B5"))
                    draw.point((x + 1, ground - 6), fill=rgb(C["amber"]))
                continue
            lv = level(count, peak)
            top = ground - h
            draw.rectangle([x, top, x + bw - 1, ground - 1], fill=mix(LEVEL_COLORS[lv], "#0B1122", .45))
            draw.line([x, top, x, ground - 1], fill=rgb(LEVEL_COLORS[lv]))
            draw.rectangle([x, top, x + bw - 1, top], fill=rgb(LEVEL_COLORS[lv]))
            if lv >= 3 and h > 10:                  # rooftop details on busy weeks
                draw.rectangle([x + bw // 2, top - 4, x + bw // 2, top - 1], fill=rgb("#9FB0DF"))
            elif h > 5 and i % 3 == 0:
                draw.rectangle([x + 1, top - 2, x + 2, top - 1], fill=mix(LEVEL_COLORS[lv], "#0B1122", .35))
            slots = [(wx, wy) for wy in range(top + 2, ground - 2, 3) for wx in range(x + 1, x + bw - 1, 2 if mobile else 3)]
            r2 = rng(f"week{week['start']}")
            r2.shuffle(slots)
            lit = max(1, round(len(slots) * (.2 + .18 * lv))) if slots else 0
            windows.extend((wx, wy, r2.random()) for wx, wy in slots[:lit])

    buildings(d)
    for i, week in enumerate(weeks):
        x = x_start + i * pitch
        previous = weeks[i - 1]["start"] if i else None
        gap = 11 if mobile else 8
        if previous and week["start"].month != previous.month and i - last_month_x >= (gap if mobile else 3):
            if not mobile or week["start"].month % 3 == 0:
                labels.append((x, week["start"].strftime("%b")))
                last_month_x = i

    for x in range(10, W, 34):                      # street lamps and their light on the pavement
        d.rectangle([x, walk - 11, x, walk - 2], fill=rgb("#56679E"))
        d.rectangle([x - 1, walk - 12, x + 1, walk - 11], fill=rgb(C["amber"]))
        d.rectangle([x - 3, walk, x + 3, walk], fill=rgb("#5A5148"))

    clouds = {"clear": 1, "neutral": 2, "cloudy": 4, "overcast": 7, "rain": 6, "fog": 4}[env["kind"]]
    runner_y = walk + 3

    def cloud_layer(draw, t):
        r3 = rng("city-clouds")
        for k in range(clouds):
            w = r3.randint(18, 34)
            y = r3.randint(50 if mobile else 22, 64 if mobile else 52)
            span = W + 60
            x = int((r3.random() + t) % 1.0 * span) - 45
            col = mix(sky[2], "#C9D4F5", .22 if env["part"] != "night" else .08)
            draw.rectangle([x, y + 3, x + w, y + 6], fill=col)
            draw.rectangle([x + 5, y, x + w - 8, y + 2], fill=col)

    def runner(draw, t):
        x = int((t + .3) % 1.0 * (W + 16)) - 8
        phase = int(t * loop_frames(ANIM["city_seconds"], ANIM["city_frame_ms"]) / 2) % 4
        skin, shirt, leg = rgb("#FFD2A8"), rgb(C["pink"]), rgb(C["text"])
        lift = 1 if phase in (1, 3) else 0
        y = runner_y - lift
        draw.rectangle([x, y - 10, x + 2, y - 8], fill=skin)
        draw.rectangle([x, y - 7, x + 2, y - 4], fill=shirt)
        stride = (3, 1, -3, -1)[phase]
        draw.line([x + 1, y - 3, x + 1 + stride, y], fill=leg)
        draw.line([x + 1, y - 3, x + 1 - stride, y - (1 if phase % 2 else 0)], fill=leg)
        draw.line([x + 1, y - 6, x + 1 - stride, y - 5], fill=skin)

    def render(t):
        img = base.copy()
        draw = ImageDraw.Draw(img)
        if env["part"] == "night" and env["kind"] in ("clear", "cloudy", "neutral"):
            r4 = rng("city-stars")
            for i in range(60):
                x, y = r4.randrange(W), r4.randrange(48 if mobile else 20, max(50, ground - max_h))
                draw.point((x, y), fill=mix("#4A5580", "#DCE4FF", .5 + .5 * tau(t, 1, i / 11)))
        cloud_layer(draw, t)
        # elevated train: crosses during the middle of the loop, behind the data buildings
        if .15 < t < .75:
            tx = int((t - .15) / .6 * (W + 70)) - 60
            for car in range(3):
                cx = tx + car * 19
                draw.rectangle([cx, track_y - 5, cx + 17, track_y - 1], fill=rgb("#42559A"))
                for wx in range(cx + 2, cx + 16, 4):
                    draw.rectangle([wx, track_y - 4, wx + 1, track_y - 3], fill=rgb(C["amber"]))
        draw.rectangle([0, track_y, W, track_y], fill=rgb("#34426E"))
        buildings(draw)
        for wx, wy, phase in windows:
            if tau(t, 1, phase) > -.75:
                draw.point((wx, wy), fill=rgb(C["amber"]))
        busy = min(3, 1 + (summary["last30"] // 15 if summary else 0))
        for k in range(busy + 1):                    # a quiet district still has some traffic
            direction = 1 if k % 2 == 0 else -1
            p = (k / (busy + 1) + .19 + t) % 1.0
            x = int(p * (W + 30)) - 15 if direction > 0 else W + 15 - int(p * (W + 30))
            y = road + (2 if direction > 0 else 8)
            body = [C["cyan"], C["purple"], C["amber"], C["mint"]][k % 4]
            draw.rectangle([x, y + 1, x + 8, y + 3], fill=rgb(body))
            draw.rectangle([x + 2, y, x + 5, y], fill=rgb(body))
            draw.point((x + (9 if direction > 0 else -1), y + 2), fill=rgb("#FFF4CF"))
        runner(draw, t)
        if env["kind"] == "rain":
            r5 = rng("city-rain")
            for _ in range(90):
                x, y0 = r5.randrange(W), r5.randrange(ground)
                y = int((y0 + t * 14 * ground) % ground)
                draw.line([x, y, x - 1, y + 3], fill=rgb("#8FA6D8"))
        if env["kind"] == "fog":
            for y in range(ground - 30, ground, 5):
                for x in range((int(t * 8) + y) % 4, W, 4):
                    draw.point((x, y), fill=rgb("#9AA6C4"))

        big = upscale(img, S)
        draw = ImageDraw.Draw(big)
        draw.rectangle([0, 0, W * S, 142 if mobile else 84], fill=rgb("#070B14"))
        draw.text((24, 28), "CONTRIBUTION CITY", font=font("pixelb", 34 if mobile else 36),
                  fill=rgb(C["text"]), anchor="lm")
        stamp = f"Mumbai at {env['stamp']:%d %b %Y, %H:%M} IST: {env['text']}"
        if mobile:
            draw.text((24, 66), stamp, font=font("mono", 19), fill=rgb(C["muted"]), anchor="lm")
        else:
            draw.text((W * S - 24, 28), stamp, font=font("mono", 24), fill=rgb(C["muted"]), anchor="rm")
        total = sum(w["count"] for w in weeks)
        headline = (f"{total:,} contributions in {len(weeks)} weeks. Tallest building: {peak:,} in one week."
                    if weeks else "Contribution data unavailable. The district is waiting.")
        draw.text((24, 66 if not mobile else 96), headline if not mobile else headline.split(". Tallest")[0] + ".",
                  font=font("body", 25 if not mobile else 23), fill=rgb(C["mint"]), anchor="lm",
                  stroke_width=3, stroke_fill=rgb("#070B14"))
        if mobile and weeks:
            draw.text((24, 124), f"Tallest building: {peak:,} in one week.", font=font("body", 23),
                      fill=rgb(C["mint"]), anchor="lm", stroke_width=3, stroke_fill=rgb("#070B14"))
        label_y = (walk + 14) * S
        for x, text in labels:
            draw.text((x * S, label_y), text, font=font("mono", 22 if not mobile else 20), fill=rgb(C["muted"]),
                      anchor="lm")
        # legend, below the month row
        ly = H * S - 24
        f = font("mono", 22 if not mobile else 19)
        x = 24
        names = ("0", "low", "", "", "peak")
        draw.text((x, ly), "Per week:", font=f, fill=rgb(C["text"]), anchor="lm")
        x += int(f.getlength("Per week:")) + 16
        draw.rectangle([x, ly + 4, x + 20, ly + 7], fill=rgb("#4A5A8C"))
        x += 30
        draw.text((x, ly), "none", font=f, fill=rgb(C["muted"]), anchor="lm")
        x += int(f.getlength("none")) + 22
        draw.text((x, ly), "fewer", font=f, fill=rgb(C["muted"]), anchor="lm")
        x += int(f.getlength("fewer")) + 10
        for lv in range(1, 5):
            draw.rectangle([x, ly - 10, x + 20, ly + 10], fill=rgb(LEVEL_COLORS[lv]))
            x += 26
        draw.text((x + 6, ly), "more", font=f, fill=rgb(C["muted"]), anchor="lm")
        return big

    name = "city-mobile" if mobile else "city"
    frames = loop_frames(ANIM["city_seconds"], ANIM["city_frame_ms"])
    animate(frames, render, out / "city" / f"{name}.gif", ANIM["city_frame_ms"], step=4, colors=96,
            still=out / "city" / f"{name}.png")
