#!/usr/bin/env python3
"""Render the film. Resumable: finished 2-second chunks are kept in output/chunks.

  python render.py                       full 1080x1920 film
  python render.py --quality low         quick draft
  python render.py --still 12 18 23      PNG stills at those seconds
"""
import argparse, pathlib, shutil, subprocess, time
from PIL import Image
from bloom import load_config
from bloom.renderer import Renderer
from bloom.timeline import DURATION

ROOT = pathlib.Path(__file__).parent

def ffmpeg(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config"); ap.add_argument("--quality", choices=["high", "medium", "low"])
    ap.add_argument("--still", nargs="+", type=float); ap.add_argument("--budget", type=float, default=1e9,
                    help="stop cleanly after this many seconds; run again to continue")
    ap.add_argument("--clean", action="store_true", help="delete cached chunks (do this after editing config)")
    a = ap.parse_args()
    cfg = load_config(a.config, a.quality); r = Renderer(cfg); W, H, fps = r.W, r.H, cfg["fps"]
    out = ROOT / "output"; chunks = out / "chunks"
    if a.clean:
        shutil.rmtree(chunks, ignore_errors=True)
    chunks.mkdir(parents=True, exist_ok=True)
    print(f"{r.phrases:,} phrases placed, {W}x{H}")
    if a.still:
        for t in a.still:
            Image.frombytes("RGB", (W, H), r.frame(t)).save(out / f"still_{t:05.1f}.png")
        return
    speed = cfg["animation_speed"]; total = int(round(DURATION / speed * fps)); step = fps * 2
    start_time, parts = time.time(), []
    for s in range(0, total, step):
        part = chunks / f"{W}_{s:05d}.mp4"; parts.append(part)
        if part.exists():
            continue
        if time.time() - start_time > a.budget:
            print(f"paused at frame {s}/{total}; run again to continue"); return
        tmp = part.with_suffix(".tmp.mp4")
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                              "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                              "-pix_fmt", "yuv420p", str(tmp)], stdin=subprocess.PIPE)
        for f in range(s, min(s + step, total)):
            p.stdin.write(r.frame(f / fps * speed))
        p.stdin.close()
        if p.wait():
            raise RuntimeError("ffmpeg failed")
        tmp.rename(part)
        print(f"{min(s + step, total)}/{total}  {time.time() - start_time:.0f}s", flush=True)
    (chunks / "list.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
    ffmpeg("-f", "concat", "-safe", 0, "-i", chunks / "list.txt", "-c", "copy", out / "film_silent.mp4")
    print("wrote", out / "film_silent.mp4")

if __name__ == "__main__":
    main()
