from PIL import Image, ImageDraw, ImageFont
from .config import ROOT

def serif(size, weight=500):
    f = ImageFont.truetype(str(ROOT / "assets/fonts/CormorantGaramond.ttf"), size)
    f.set_variation_by_axes([weight])
    return f

def end_title(W, H):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); s = W / 1080
    for text, y, size, col in [("Love has no language.", 0.725, 66, (248, 232, 236, 255)),
                               ("Yet every language has one way", 0.775, 49, (232, 196, 208, 255)),
                               ("to express it.", 0.805, 49, (232, 196, 208, 255)),
                               ("itzrakshie", 0.868, 36, (196, 134, 158, 235))]:
        d.text((W / 2, y * H), text, font=serif(int(size * s)), fill=col, anchor="mm")
    return im
