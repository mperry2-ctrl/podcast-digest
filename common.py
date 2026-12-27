"""Paths, settings and small helpers shared by every step."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
CONFIG = json.loads((ROOT / "config.json").read_text())


def read(kind, name):
    return json.loads((DATA / kind / f"{name}.json").read_text())


def write(kind, name, value):
    path = DATA / kind / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=1, ensure_ascii=False))
    tmp.replace(path)


def clock(seconds):
    return f"{int(seconds)//60}:{int(seconds)%60:02d}"
