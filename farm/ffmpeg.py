"""Kind ffmpeg: one fixed recipe from recipes.json. A request names the recipe only; its arguments live here, so no
free-form command line ever travels in a request."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, TextIO

RECIPES = json.loads((Path(__file__).with_name("recipes.json")).read_text(encoding="utf-8"))


def args(recipe: str, inp: Path, out: Path) -> list[str]:
    r = RECIPES[recipe]
    files = {n: str(inp / n) for n in r["inputs"]} | {n: str(out / n) for n in r["outputs"]}
    return [a.format(**{k.replace(".", "_"): v for k, v in files.items()}) for a in r["args"]]


def run(params: dict[str, Any], inp: Path, out: Path, work: Path, log: TextIO) -> None:
    recipe = str(params["recipe"])
    if recipe not in RECIPES:
        raise ValueError("unknown recipe")
    missing = [n for n in RECIPES[recipe]["inputs"] if not (inp / n).is_file()]
    if missing:
        raise ValueError(f"recipe inputs missing: {missing}")
    exe = shutil.which("ffmpeg") or "ffmpeg"
    log.flush()
    subprocess.run([exe, "-hide_banner", "-nostdin", *args(recipe, inp, out)], stdout=log, stderr=subprocess.STDOUT,
                   check=True, timeout=1800)
