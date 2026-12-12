"""Signed URL transfers with retries. Errors name the HTTP status only, never the URL. file:// works only in the
smoke test (FARM_LOCAL=1), so the same code path is exercised without any network or signing key."""
from __future__ import annotations

import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path

TYPES = {"json": "application/json", "tgz": "application/gzip", "png": "image/png", "jpg": "image/jpeg",
         "mp4": "video/mp4", "pdf": "application/pdf", "txt": "text/plain"}
AGENT = {"User-Agent": "render-farm/1"}


class NetError(RuntimeError):
    """A transfer failed after its retries."""


def _local(url: str) -> Path | None:
    if url.startswith("file://"):
        if os.environ.get("FARM_LOCAL") != "1":
            raise NetError("local URLs are for the smoke test only")
        return Path(url[7:])
    return None


def _retry(fn, what: str, tries: int = 4):
    for n in range(tries):
        try:
            return fn()
        except urllib.error.HTTPError as exc:
            if exc.code in (403, 404, 409, 413, 415) or n == tries - 1:
                raise NetError(f"{what}: HTTP {exc.code}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if n == tries - 1:
                raise NetError(f"{what}: {type(exc).__name__}") from None
        time.sleep(2 ** n)


def get(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (src := _local(url)) is not None:
        shutil.copyfile(src, dest)
        return

    def once() -> None:
        with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300) as r, open(dest, "wb") as f:
            shutil.copyfileobj(r, f)
    _retry(once, f"download {dest.name}")


def put(url: str, path: Path) -> None:
    if (dst := _local(url)) is not None:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dst)
        return
    data = path.read_bytes()
    headers = {**AGENT, "Content-Type": TYPES[path.suffix.lstrip(".")], "Content-Length": str(len(data))}

    def once() -> None:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method="PUT", headers=headers), timeout=300):
            pass
    try:
        _retry(once, f"upload {path.name}")
    except NetError as exc:
        if "HTTP 409" not in str(exc):                 # 409: already stored by an earlier attempt of this job
            raise
