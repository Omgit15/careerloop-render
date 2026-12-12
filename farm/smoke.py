"""python -m farm.smoke [kinds...]: the farm end to end on synthetic inputs, with file:// URLs instead of signed ones
(FARM_LOCAL=1): plan, then every job through the same farm.job code path, then the outputs' magic bytes and each
status.json. Kinds default to html, remotion and ffmpeg (ffmpeg uses the remotion job's reel)."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

from farm import job, plan

ROOT = Path(__file__).resolve().parent.parent
MAGIC = {".png": b"\x89PNG", ".mp4": b"ftyp", ".jpg": b"\xff\xd8", ".json": b"{"}


def entry(jid: str, kind: str, params: dict, ins: dict[str, Path], outs: list[str], box: Path) -> dict:
    o = box / jid
    return {"id": jid, "kind": kind, "params": params, "inputs": {n: f"file://{p.as_posix()}" for n, p in ins.items()},
            "outputs": {n: f"file://{(o / n).as_posix()}" for n in [*outs, "log.txt", "status.json"]}}


def request(box: Path, kinds: list[str]) -> dict:
    jobs, smoke = [], ROOT / "smoke"
    if "html" in kinds:
        jobs.append(entry("pages", "html", {"w": 1080, "h": 1350, "min_px": 28, "zone": [60, 60, 60, 60],
                                            "channel": "chromium", "n": 2},
                          {"pages.json": smoke / "pages.json"}, ["01.png", "02.png", "report.json"], box))
    if "remotion" in kinds:
        jobs.append(entry("reel", "remotion", {"template": "smoke", "concurrency": 2, "renders": [
            {"mode": "render", "comp": "Smoke", "props": "props-0.json", "frame": 0, "out": "r0.mp4"},
            {"mode": "still", "comp": "Smoke", "props": "props-0.json", "frame": 30, "out": "r1.png"}]},
            {"props-0.json": smoke / "props.json"}, ["r0.mp4", "r1.png"], box))
    if "ffmpeg" in kinds:
        jobs.append(entry("cut", "ffmpeg", {"recipe": "faststart"}, {"in.mp4": box / "reel" / "r0.mp4"},
                          ["out.mp4"], box))
    return {"v": 1, "batch": "smoke", "max_parallel": 2, "jobs": jobs}


def check(box: Path, req: dict) -> list[str]:
    bad = []
    for j in req["jobs"]:
        status = json.loads((box / j["id"] / "status.json").read_text(encoding="utf-8"))
        if not status["ok"]:
            bad.append(f"{j['id']}: {status['code']}")
        for n in j["outputs"]:
            p = box / j["id"] / n
            if p.suffix in MAGIC and n != "status.json" and (not p.is_file() or MAGIC[p.suffix] not in p.read_bytes()[:16]):
                bad.append(f"{j['id']}/{n}: missing or wrong format")
    return bad


def main(argv: list[str]) -> int:
    kinds = argv or ["html", "remotion", "ffmpeg"]
    box = Path(tempfile.mkdtemp(prefix="farm-smoke-"))
    req = request(box, kinds)
    event = box / "event.json"
    event.write_text(json.dumps({"client_payload": req}), encoding="utf-8")
    os.environ.update({"FARM_LOCAL": "1", "FARM_EVENT": str(event)})
    if plan.main():
        return 1
    for i in range(len(req["jobs"])):
        job.main([str(i)])
    bad = check(box, req)
    print("smoke: ok" if not bad else "smoke FAILED: " + "; ".join(bad))
    for j in req["jobs"] if bad else []:                     # synthetic inputs only: the logs are safe to show
        sys.stdout.flush()
        sys.stdout.buffer.write((box / j["id"] / "log.txt").read_bytes()[-3000:] + b"\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
