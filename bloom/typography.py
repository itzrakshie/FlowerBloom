"""Shapes every phrase with HarfBuzz (via Pillow/raqm) and packs them into one texture atlas."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, features
from fontTools.ttLib import TTFont
from .config import ROOT

FONTS = ROOT / "assets/fonts"
ROW, SIZE, ATLAS_W = 72, 44, 4096

def _fonts():
    files = sorted(FONTS.glob("*.ttf"), key=lambda p: (p.stem != "NotoSans", p.stem))
    return [(p, set(TTFont(p).getBestCmap())) for p in files if "Cormorant" not in p.name]

def font_for(text, fonts):
    need = {ord(c) for c in text if not c.isspace() and c not in "\u200c\u200d"}
    for path, cmap in fonts:
        if need <= cmap:
            return path
    raise ValueError(f"No bundled font covers: {text}")

def load_phrases():
    return json.loads((ROOT / "data/translations.json").read_text(encoding="utf-8"))

def build_atlas():
    if not features.check("raqm"):
        raise RuntimeError("Pillow needs libraqm for Indic/Arabic shaping (see README).")
    fonts, tiles = _fonts(), []
    for row in load_phrases():
        font = ImageFont.truetype(str(font_for(row["text"], fonts)), SIZE, layout_engine=ImageFont.Layout.RAQM)
        l, t, r, b = font.getbbox(row["text"])
        w = int(r - l) + 12
        tile = Image.new("L", (w, ROW), 0)
        # centre on the ink box; shrink tall scripts so nothing is clipped
        if b - t > ROW - 4:
            big = Image.new("L", (w, int(b - t) + 4), 0)
            ImageDraw.Draw(big).text((6 - l, 2 - t), row["text"], font=font, fill=255)
            tile = big.resize((int(w * (ROW - 4) / big.height), ROW - 4), Image.LANCZOS)
        else:
            ImageDraw.Draw(tile).text((6 - l, (ROW - (b - t)) / 2 - t), row["text"], font=font, fill=255)
        tiles.append(tile)
    x = y = 0
    places = []
    for tile in tiles:
        if x + tile.width > ATLAS_W:
            x, y = 0, y + ROW + 8
        places.append((x, y))
        x += tile.width + 8
    atlas = Image.new("L", (ATLAS_W, y + ROW + 8), 0)
    rects = []
    for tile, (x, y) in zip(tiles, places):
        atlas.paste(tile, (x, y))
        rects.append((x / ATLAS_W, y, (x + tile.width) / ATLAS_W, y + tile.height, tile.width / ROW))
    H = atlas.height
    rects = np.array([(a, b / H, c, d / H, asp) for a, b, c, d, asp in rects], "f4")
    return atlas, rects
