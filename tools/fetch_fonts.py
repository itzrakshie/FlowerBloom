"""Downloads Noto/Cormorant (OFL) fonts and subsets them to just the glyphs used. Already run: assets/fonts is complete."""
import json, pathlib, subprocess, urllib.request, sys
from fontTools.ttLib import TTFont
ROOT = pathlib.Path(__file__).resolve().parents[1]; F = ROOT / "assets/fonts"; TMP = pathlib.Path("/tmp/bloomfonts"); TMP.mkdir(exist_ok=True)
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
def get(folder, name):
    p = TMP / name
    if not p.exists():
        urllib.request.urlretrieve(BASE + folder + "/" + name.replace("[", "%5B").replace("]", "%5D").replace(",", "%2C"), p)
    return p
rows = json.loads((ROOT / "data/translations.json").read_text(encoding="utf-8"))
chars = set("".join(r["text"] for r in rows))
SCRIPTS = "Devanagari Bengali Gurmukhi Gujarati Oriya Tamil Telugu Kannada Malayalam Sinhala Thai Lao NotoSerifTibetan Myanmar Khmer Ethiopic Armenian Georgian Hebrew Arabic Cherokee".split()
fonts = [("notosans", "NotoSans[wdth,wght].ttf")]
for s in SCRIPTS:
    if s.startswith("Noto"): fonts.append(("notoseriftibetan", "NotoSerifTibetan[wght].ttf")); continue
    fonts.append(("notosans" + s.lower(), f"NotoSans{s}[{'wght' if s=='Cherokee' else 'wdth,wght'}].ttf"))
fonts += [("notosanssc", "NotoSansSC[wght].ttf"), ("notosanskr", "NotoSansKR[wght].ttf"), ("cormorantgaramond", "CormorantGaramond[wght].ttf")]
for folder, name in fonts:
    src = get(folder, name); dst = F / (name.split("[")[0] + ".ttf")
    text = "".join(chr(c) for c in range(32, 0x250)) + "".join(chars) + "’‘“”ʻ "
    if "Cormorant" in name: text += "Love has no language. Yet every language has one way to express it."
    subprocess.run([sys.executable, "-m", "fontTools.subset", str(src), f"--text={text}", "--layout-features=*", f"--output-file={dst}"], check=True)
    print(dst.name, dst.stat().st_size // 1024, "KB")
