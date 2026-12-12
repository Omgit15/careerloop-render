"""Kind remotion: renders and stills of one Remotion composition. The project comes from the request (project.tgz,
unpacked with the safe "data" filter) or is a template in this repo (templates/<name>). Each render reads its props
from an input file; the Remotion CLI writes only to the job's output folder. CLI output goes to the job log (private
R2), never to this run's public log."""
from __future__ import annotations

import os
import shutil
import subprocess
import tarfile
from pathlib import Path
from typing import Any, TextIO

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"


def project(params: dict[str, Any], inp: Path, work: Path) -> Path:
    dest = work / "project"
    shutil.rmtree(dest, ignore_errors=True)
    if (inp / "project.tgz").is_file():
        with tarfile.open(inp / "project.tgz") as tar:
            tar.extractall(work, filter="data")
    elif (TEMPLATES / str(params.get("template", "")) / "package.json").is_file():
        shutil.copytree(TEMPLATES / params["template"], dest, ignore=shutil.ignore_patterns("node_modules"))
    else:
        raise ValueError("no project and no known template")
    if not (dest / "package-lock.json").is_file():
        raise ValueError("the project has no package-lock.json")
    return dest


def _cli(args: list[str], cwd: Path, log: TextIO, timeout: int) -> None:
    npx = shutil.which("npx") or "npx"
    log.flush()
    subprocess.run([npx, *args], cwd=cwd, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=timeout,
                   env={**os.environ, "REMOTION_DISABLE_TELEMETRY": "1"})


def run(params: dict[str, Any], inp: Path, out: Path, work: Path, log: TextIO) -> None:
    proj = project(params, inp, work)
    log.flush()
    subprocess.run([shutil.which("npm") or "npm", "ci", "--no-fund", "--no-audit"], cwd=proj, stdout=log, stderr=subprocess.STDOUT,
                   check=True, timeout=900)
    conc = int(params.get("concurrency", 2))
    for r in params["renders"]:
        if r["mode"] not in ("render", "still"):
            raise ValueError("unknown render mode")
        args = ["remotion", r["mode"], "src/index.ts", str(r["comp"]), str((out / r["out"]).resolve()),
                f"--props={(inp / r['props']).resolve()}"]
        args += [f"--concurrency={conc}"] if r["mode"] == "render" else [f"--frame={int(r.get('frame', 0))}"]
        _cli(args, proj, log, 3000 if r["mode"] == "render" else 600)
