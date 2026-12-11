"""The render request: read from the event file, never from the command line or the environment, and checked
before anything runs. A request holds only signed URLs, ids, numbers and short tokens; anything else is refused."""
from __future__ import annotations

import json
import os
import re
from typing import Any

KINDS = ("html", "remotion", "ffmpeg")
TOKEN = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")
NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}\.(json|tgz|png|jpg|mp4|pdf|txt)$")
URL = re.compile(r"^https://[a-z0-9.-]+/f/[a-z0-9/._-]+\?e=\d+&n=\d+&s=[0-9a-f]{64}$")
LOCAL = re.compile(r"^file://[A-Za-z0-9/._:-]+$")           # the smoke test only (FARM_LOCAL=1)
MAX_JOBS, MAX_PARALLEL = 200, 20


class SpecError(ValueError):
    """A request this farm will not run."""


def url_ok(u: Any) -> bool:
    return isinstance(u, str) and bool(URL.match(u) or (os.environ.get("FARM_LOCAL") == "1" and LOCAL.match(u)))


def tokens(v: Any) -> None:
    if isinstance(v, dict):
        if not all(isinstance(k, str) and TOKEN.match(k) for k in v):
            raise SpecError("param key")
        for x in v.values():
            tokens(x)
    elif isinstance(v, list):
        for x in v:
            tokens(x)
    elif isinstance(v, str) and not TOKEN.match(v):
        raise SpecError("param value")
    elif not (v is None or isinstance(v, (str, bool, int, float))):
        raise SpecError("param type")


def job(j: Any) -> dict[str, Any]:
    if not isinstance(j, dict) or set(j) != {"id", "kind", "params", "inputs", "outputs"}:
        raise SpecError("job shape")
    if not ID.match(str(j["id"])) or j["kind"] not in KINDS or not isinstance(j["params"], dict):
        raise SpecError("job id or kind")
    tokens(j["params"])
    for part in ("inputs", "outputs"):
        files = j[part]
        if not isinstance(files, dict) or not all(NAME.match(n) and url_ok(u) for n, u in files.items()):
            raise SpecError(f"job {part}")
    if not {"status.json", "log.txt"} <= set(j["outputs"]):
        raise SpecError("job status")
    return j


def request(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict) or payload.get("v") != 1 or not TOKEN.match(str(payload.get("batch", ""))):
        raise SpecError("request shape")
    jobs = payload.get("jobs")
    if not isinstance(jobs, list) or not 0 < len(jobs) <= MAX_JOBS:
        raise SpecError("job count")
    out = [job(j) for j in jobs]
    if len({j["id"] for j in out}) != len(out):
        raise SpecError("duplicate job id")
    par = payload.get("max_parallel", 4)
    if not isinstance(par, int) or not 0 < par <= MAX_PARALLEL:
        raise SpecError("max_parallel")
    return {"batch": payload["batch"], "max_parallel": par, "jobs": out}


def load() -> dict[str, Any]:
    """The repository_dispatch client_payload from $GITHUB_EVENT_PATH (or $FARM_EVENT for the smoke test)."""
    path = os.environ.get("FARM_EVENT") or os.environ["GITHUB_EVENT_PATH"]
    with open(path, encoding="utf-8") as f:
        event = json.load(f)
    return request(event.get("client_payload", event))


def mask(req: dict[str, Any]) -> None:
    """Every URL and host is masked before any step could print it (signatures must never reach a log)."""
    hosts = set()
    for j in req["jobs"]:
        for u in [*j["inputs"].values(), *j["outputs"].values()]:
            print(f"::add-mask::{u}")
            hosts.add(u.split("/")[2] if u.startswith("https://") else "")
    for h in hosts - {""}:
        print(f"::add-mask::{h}")
