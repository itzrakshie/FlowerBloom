import pathlib, yaml
ROOT = pathlib.Path(__file__).resolve().parents[1]

def load_config(path=None, quality=None):
    cfg = yaml.safe_load((pathlib.Path(path) if path else ROOT / "config.yaml").read_text())
    cfg["q"] = cfg["presets"][quality or cfg["quality"]]
    return cfg
