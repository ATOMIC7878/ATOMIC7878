"""Local preview of the whole profile. Needs two extra packages that CI does not use:

    pip install markdown playwright && playwright install chromium
    python scripts/preview.py          # writes build/preview/{index.html,desktop.png,mobile.png}
"""
from __future__ import annotations

import re
from pathlib import Path

import markdown

from generate_readme import live_base
from pixelkit import ROOT, load

CSS = """body{margin:0;background:#0d1117;color:#e6edf3;font:16px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif}
article{max-width:880px;margin:0 auto;padding:24px 16px;box-sizing:border-box}img{max-width:100%;height:auto}
h2{border-bottom:1px solid #30363d;padding-bottom:.3em;margin:24px 0 16px}p{margin:0 0 16px}a{color:#4493f8}
summary{cursor:pointer}"""


def anchor(match):
    text = re.sub(r"<[^>]+>", "", match.group(2)).replace("&amp;", "&")
    slug = re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")
    return f'<h{match.group(1)} id="{slug}">{match.group(2)}</h{match.group(1)}>'


def main():
    out = ROOT / "build" / "preview"
    out.mkdir(parents=True, exist_ok=True)
    profile = load("profile")
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    text = text.replace(live_base(profile["username"]) + "/", "../live/")
    text = text.replace('"assets/', '"../../assets/')
    avatar = f'https://github.com/{profile["username"]}.png?size=220'
    text = text.replace(f'<img align="right" src="{avatar}"', '<img align="right" data-avatar src="avatar.png"')
    body = markdown.markdown(text, extensions=["tables", "md_in_html"])
    body = re.sub(r"<h([23])>(.*?)</h\1>", anchor, body)
    page = out / "index.html"
    page.write_text(f"<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
                    f"<title>Pixel District preview</title><style>{CSS}</style><article>{body}</article>",
                    encoding="utf-8")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("wrote", page)
        return
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, width in (("desktop", 1012), ("mobile", 390)):
            tab = browser.new_page(viewport={"width": width, "height": 900})
            tab.goto(page.as_uri())
            tab.evaluate("document.querySelectorAll('img[data-avatar]').forEach(i=>{if(!i.naturalWidth)i.remove()})")
            tab.wait_for_load_state("networkidle")
            broken = tab.evaluate("[...document.images].filter(i=>!i.complete||!i.naturalWidth).map(i=>i.src)")
            overflow = tab.evaluate("document.documentElement.scrollWidth - window.innerWidth")
            height = tab.evaluate("document.documentElement.scrollHeight")
            tab.screenshot(path=str(out / f"{name}.png"), full_page=True)
            print(name, "height", height, "horizontal overflow", overflow, "broken images", broken)
        browser.close()


if __name__ == "__main__":
    main()
