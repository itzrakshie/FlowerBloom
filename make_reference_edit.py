#!/usr/bin/env python3
"""The Reel in the reference's layout: app window, live counter, flower, POV caption, code panel typing the real data file.
Music only, no voice. Resumable.   python make_reference_edit.py [--budget 240] [--still 3 12 23]"""
import argparse, functools, json, pathlib, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from bloom import load_config
from bloom.renderer import Renderer
from bloom.timeline import camera
from bloom.titles import serif
from bloom.typography import font_for, _fonts
from bloom.config import ROOT

OUT = ROOT / "output"; CH = OUT / "chunks_edit"; FPS = 30
T0, T1 = 2.5, 24.0                       # part of the film that is used
TOP, VH = 84, 1100
BG, PINK, GREY, WHITE, GREEN, BLUE = (8, 5, 10), (232, 110, 150), (112, 102, 116), (244, 238, 242), (168, 214, 150), (130, 170, 240)
ROWS = json.loads((ROOT / "data/translations.json").read_text(encoding="utf-8"))
FONTS = _fonts()

def font(name, size):
    for p in (f"/usr/share/fonts/truetype/dejavu/{name}.ttf", name + ".ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            pass
    return ImageFont.load_default(size)

MONO, SMALL, BIG, CAP = font("DejaVuSansMono", 22), font("DejaVuSansMono", 19), font("DejaVuSans-Bold", 50), font("DejaVuSans-Bold", 40)

@functools.lru_cache(maxsize=None)
def script_font(text):
    return ImageFont.truetype(str(font_for(text, FONTS)), 22, layout_engine=ImageFont.Layout.RAQM)

def json_line(d, y, number, row, chars):
    d.text((58, y), f"{number:>3}", font=SMALL, fill=GREY, anchor="ls")
    x = 112
    parts = [('{ "lang": ', GREY, MONO), (f'"{row["language"]}"', BLUE, MONO), (', "text": ', GREY, MONO), ('"', GREEN, MONO),
             (row["text"], GREEN, script_font(row["text"])), ('"', GREEN, MONO), (" },", GREY, MONO)]
    for text, colour, f in parts:
        if chars <= 0:
            break
        piece = text[:chars]; chars -= len(text)
        d.text((x, y), piece, font=f, fill=colour, anchor="ls"); x += d.textlength(piece, font=f)
    return x

def chrome(t, shown, total):
    """Everything around the flower. t = film seconds."""
    im = Image.new("RGB", (1080, 1920), BG); d = ImageDraw.Draw(im)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse((30 + i * 36, 32, 50 + i * 36, 52), fill=c)
    d.text((540, 43), "language_of_love  ·  Python · OpenGL", font=SMALL, fill=GREY, anchor="mm")
    d.text((1050, 43), "itzrakshie", font=SMALL, fill=PINK, anchor="rm")
    y = TOP + VH + 26
    x = 34
    for name, start in [("words", 2.5), ("bloom", 4.5), ("stem", 10.2), ("quote", 21.0)]:
        d.ellipse((x, y - 6, x + 12, y + 6), fill=PINK if t >= start else (60, 50, 62))
        d.text((x + 22, y), name, font=SMALL, fill=WHITE if t >= start else GREY, anchor="lm"); x += 130
    d.text((1046, y), f"00:{int(max(t - T0, 0)):02d}", font=SMALL, fill=GREY, anchor="rm")
    d.text((540, 1262), f"pov: i wrote “i love you” {total:,} times…", font=CAP, fill=WHITE, anchor="mm")
    d.text((540, 1318), f"in {len(ROWS)} languages", font=CAP, fill=WHITE, anchor="mm")

    d.rounded_rectangle((24, 1370, 1056, 1896), 16, fill=(16, 11, 20))
    d.text((52, 1400), "data/translations.json", font=SMALL, fill=WHITE, anchor="lm")
    d.line((52, 1422, 318, 1422), fill=PINK, width=3)
    d.text((370, 1400), "geometry.py     renderer.py", font=SMALL, fill=GREY, anchor="lm")
    prog = np.clip((t - T0) / (17.0 - T0), 0, 1) * len(ROWS)
    cur = min(int(prog), len(ROWS) - 1); done = prog >= len(ROWS)
    first = max(0, cur - (8 if done else 9))
    y = 1465
    for i in range(first, cur + 1):
        n = 999 if i < cur or done else int((prog - cur) * 90) + 8
        end = json_line(d, y, i + 2, ROWS[i], n)
        if i == cur and not done and int(t * 4) % 2 == 0:
            d.rectangle((end + 3, y - 20, end + 14, y + 4), fill=PINK)
        y += 40
    if done:
        d.text((112, y), f"// {len(ROWS)} languages, {total:,} sentences = one flower", font=MONO, fill=PINK, anchor="ls")
    d.text((52, 1874), "● live    UTF-8    JSON", font=SMALL, fill=GREY, anchor="lm")
    return im

def cam(t):
    eye, tgt = camera(t)
    eye, tgt = np.array(eye), np.array(tgt)
    wide = np.clip((t - 18.3) / 2.5, 0, 1); wide = wide * wide * (3 - 2 * wide)
    away = (eye - tgt) * (0.88 + 0.17 * wide)
    tgt = tgt + [0, -0.7 * wide, 0]
    return tgt + away, tgt

def viewport(r, t, total):
    view = Image.frombytes("RGB", (1080, VH), r.frame(t, cam=cam(t), title=False))
    d = ImageDraw.Draw(view)
    shown = int(np.searchsorted(r.arrive, t))
    d.text((34, 36), "sentences", font=SMALL, fill=PINK, anchor="lm")
    d.text((34, 86), f"{shown:,}", font=BIG, fill=WHITE, anchor="lm")
    d.text((34, 144), "languages", font=SMALL, fill=PINK, anchor="lm")
    d.text((34, 190), str(min(len(ROWS), int(len(ROWS) * np.clip((t - T0) / 6, 0, 1)) or 1)), font=BIG, fill=WHITE, anchor="lm")
    a = float(np.clip((t - 21.0) / 1.2, 0, 1))
    if a > 0:
        ov = Image.new("RGBA", view.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
        for text, y, size in [("Love has no language.", 895, 58), ("Yet every language has one way", 968, 44),
                              ("to express it.", 1018, 44), ("itzrakshie", 1074, 30)]:
            o.text((540, y), text, font=serif(size), fill=(244, 222, 230, int(255 * a)), anchor="mm")
        view = Image.alpha_composite(view.convert("RGBA"), ov).convert("RGB")
    return view, shown

def compose(r, t):
    view, shown = viewport(r, t, r.phrases)
    im = chrome(t, shown, r.phrases); im.paste(view, (0, TOP))
    return im

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--budget", type=float, default=1e9); ap.add_argument("--still", nargs="+", type=float)
    a = ap.parse_args()
    cfg = load_config(); cfg["q"] = dict(cfg["q"], width=1080, height=VH); r = Renderer(cfg)
    CH.mkdir(parents=True, exist_ok=True)
    if a.still:
        for i, t in enumerate(a.still):
            compose(r, t).resize((360, 640)).save(OUT / f"edit_still_{i:02d}.png")
        return
    total = int((T1 - T0) * FPS); start = time.time(); parts = []
    for s in range(0, total, 45):
        part = CH / f"{s:05d}.mp4"; parts.append(part)
        if part.exists():
            continue
        if time.time() - start > a.budget:
            print(f"paused at {s}/{total}"); return
        tmp = part.with_suffix(".tmp.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", "30",
                              "-i", "-", "-c:v", "libx264", "-b:v", "12M", "-maxrate", "16M", "-bufsize", "24M",
                              "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)
        for f in range(s, min(s + 45, total)):
            p.stdin.write(compose(r, T0 + f / FPS).tobytes())
        p.stdin.close(); assert p.wait() == 0
        tmp.rename(part); print(f"{min(s + 45, total)}/{total}", flush=True)
    (CH / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
    silent = OUT / "reel_reference_style_silent.mp4"
    run = lambda *x: subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, x)], check=True)
    run("-f", "concat", "-safe", 0, "-i", CH / "list.txt", "-c", "copy", "-movflags", "+faststart", silent)
    run("-i", silent, "-ss", T0, "-i", OUT / "score_film.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart", OUT / "reel_reference_style_music.mp4")
    print("done")

if __name__ == "__main__":
    main()
