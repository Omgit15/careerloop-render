"""python -m farm.job <index>: one matrix job. Masks every URL, downloads the inputs, renders, uploads the outputs,
then the private log and status.json last (the requester polls status.json). The public log gets one line: the job
index, a result code and the seconds taken. Nothing from the inputs is ever printed."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

from farm import ffmpeg, html, net, remotion, spec

KIND = {"html": html, "remotion": remotion, "ffmpeg": ffmpeg}
OWN = ("log.txt", "status.json")


def render(j: dict[str, Any], work: Path, log) -> tuple[str, list[str]]:
    """The result code and the outputs uploaded; raises with the code of the phase that failed."""
    inp, out = work / "in", work / "out"
    out.mkdir(parents=True, exist_ok=True)
    phase = "download"
    try:
        for name, url in j["inputs"].items():
            net.get(url, inp / name)
        phase = "render"
        KIND[j["kind"]].run(j["params"], inp, out, work, log)
        phase = "missing-output"
        names = [n for n in j["outputs"] if n not in OWN]
        if [n for n in names if not (out / n).is_file()]:
            raise FileNotFoundError("an expected output was not written")
        phase = "upload"
        for n in names:
            net.put(j["outputs"][n], out / n)
        return "ok", names
    except Exception as exc:  # noqa: BLE001 - every failure becomes a status code
        log.write(f"\n{phase} failed: {type(exc).__name__}\n{traceback.format_exc()}\n")
        return phase, []


def finish(j: dict[str, Any], work: Path, code: str, names: list[str], seconds: float) -> None:
    status = work / "status.json"
    status.write_text(json.dumps({"ok": code == "ok", "code": code, "seconds": round(seconds, 1), "outputs": names}),
                      encoding="utf-8")
    try:
        net.put(j["outputs"]["log.txt"], work / "out" / "log.txt")
    finally:
        net.put(j["outputs"]["status.json"], status)


def main(argv: list[str]) -> int:
    req = spec.load()
    spec.mask(req)
    index = int(argv[0])
    j = req["jobs"][index]
    work = Path(tempfile.mkdtemp(prefix="farm-", dir=os.environ.get("RUNNER_TEMP")))
    (work / "out").mkdir(parents=True)
    started = time.monotonic()
    with open(work / "out" / "log.txt", "w", encoding="utf-8") as log:
        code, names = render(j, work, log)
    finish(j, work, code, names, time.monotonic() - started)
    print(f"job {index} ({j['kind']}): {code} in {time.monotonic() - started:.0f}s")
    return 0 if code == "ok" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
