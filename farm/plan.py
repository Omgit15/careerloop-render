"""python -m farm.plan: check the request and write the matrix for $GITHUB_OUTPUT. The matrix is job indexes only,
so job names in the public run show a number, never a URL or a file name."""
from __future__ import annotations

import json
import os
import sys

from farm import spec


def main() -> int:
    try:
        req = spec.load()
    except (spec.SpecError, KeyError, ValueError, OSError) as exc:
        print(f"request refused: {type(exc).__name__}: {exc}"[:200])
        return 1
    spec.mask(req)
    out = f"index={json.dumps(list(range(len(req['jobs']))))}\nmax={req['max_parallel']}\n"
    with open(os.environ.get("GITHUB_OUTPUT") or os.devnull, "a", encoding="utf-8") as f:
        f.write(out)
    print(f"{len(req['jobs'])} job(s), at most {req['max_parallel']} at once")
    return 0


if __name__ == "__main__":
    sys.exit(main())
