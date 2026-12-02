"""Transforme icons/logo.svg en icônes PNG (iPhone 180, Android 192/512)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
d = Path(__file__).resolve().parent.parent / "site" / "icons"
svg = (d / "logo.svg").read_text()
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1024, "height": 1024})
    pg.set_content(f'<html><body style="margin:0">{svg}</body></html>'); pg.screenshot(path=str(d / "icon-1024.png")); b.close()
im = Image.open(d / "icon-1024.png").convert("RGB")
for s in (512, 192, 180, 64):
    im.resize((s, s), Image.LANCZOS).save(d / f"icon-{s}.png")
(d / "icon-1024.png").unlink()
m = Image.new("L", (1024, 1024), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 1023, 1023), radius=230, fill=255)
pv = Image.new("RGB", (1200, 1024), "#f2f2f7"); pv.paste(im, (88, 0), m); pv.resize((600, 512)).save("/home/claude/logo_preview.png")
