# Love Bloom 🌸

A 3D flower made entirely of "I love you" in 133 languages, generated with Python and OpenGL.

## Setup

You need Python 3.10+, [ffmpeg](https://ffmpeg.org/download.html) on your PATH and a GPU/driver with OpenGL 3.3.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Pillow must have libraqm for Indic and Arabic text. Check with
`python -c "from PIL import features; print(features.check('raqm'))"`.

## Get the flower

```bash
python render.py --still 20      # one image: output/still_020.0.png
python render.py                 # animation: output/film_silent.mp4
```

## Make the Reel (code-window layout with music)

```bash
python make_audio.py             # generates the soundtrack
python make_reference_edit.py    # output/reel_reference_style_music.mp4
```

On a slower laptop, add `--quality low` to `render.py`.

## Customise

- `config.yaml`: colours, petals, text density, speed, quality. Run `python render.py --clean` after changes.
- `tools/build_data.py`: the phrases. Run it, then `python tools/fetch_fonts.py` if you add new characters.
- For the Reel, delete `output/chunks_edit` before re-rendering.

## Notes

65 of the 133 translations were cross-checked against a published list; corrections are welcome.
Fonts are Noto and Cormorant Garamond under the SIL Open Font License (`assets/fonts/OFL.txt`).
Built with AI assistance.
