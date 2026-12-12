"""python -m farm.kind <index>: the job's kind and browser channel for $GITHUB_OUTPUT (both are fixed tokens), so
the workflow installs only the tools that kind needs."""
from __future__ import annotations

import os
import sys

from farm import spec


def main(argv: list[str]) -> int:
    req = spec.load()
    spec.mask(req)
    j = req["jobs"][int(argv[0])]
    channel = "chrome" if j["params"].get("channel") == "chrome" else "chromium"
    with open(os.environ.get("GITHUB_OUTPUT") or os.devnull, "a", encoding="utf-8") as f:
        f.write(f"kind={j['kind']}\nchannel={channel}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
