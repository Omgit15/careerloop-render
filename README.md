# careerloop-render

A render farm on free GitHub-hosted runners. It holds generic renderers and synthetic templates only:

| Kind | What it runs | Inputs (signed GET) | Outputs (signed PUT) |
| --- | --- | --- | --- |
| `html` | Playwright shoots each page at an exact size (Chromium, or the runner's Google Chrome); the request's own page scripts fit and measure the text first | `pages.json` | `NN.png`, `report.json` |
| `remotion` | Remotion renders and stills of one composition, from the request's project or a template here | `project.tgz` or `template`, `props-N.json` | `rN.mp4` / `rN.png` |
| `ffmpeg` | One fixed recipe from `farm/recipes.json` (no free-form arguments) | per recipe | per recipe |

## How a render runs

1. A private requester sends `repository_dispatch` (event `render-farm`). The request holds a batch id, `max_parallel`, and jobs; each job has an id, a kind, numeric or token params, and signed, short-lived URLs: GET for each input, PUT for each output, the job log and `status.json`.
2. `.github/workflows/render.yml` checks the request (`farm/spec.py`: anything but signed URLs, ids, numbers and short tokens is refused) and builds a matrix of job indexes, at most `max_parallel` at once.
3. Each matrix job masks every URL, downloads its inputs, renders, uploads its outputs, then its log and `status.json`. The requester polls `status.json`.

What never happens here: no secrets (the URLs are the only credential and expire within 2 hours, one object each), no artifacts, no commits of renders, no Pages publishing. The public log shows one line per job: index, result code and seconds. Renderer output goes to the job's log behind its signed URL.

## Tests

- `python -m pytest -q`: the request check, the plan's masking, the recipes.
- `python -m farm.smoke [html remotion ffmpeg]`: every kind end to end on synthetic inputs (`smoke/`, `templates/smoke`) through the same job code, with local file URLs (`FARM_LOCAL=1`). The `smoke` workflow runs both on every pull request.

Pins: actions by commit SHA, Python 3.12.12, Node 24.22.2, Playwright and pytest in `requirements.txt`, Remotion in `templates/smoke/package-lock.json` (a request's own project brings its own lock file), FFmpeg and fonts from the `ubuntu-24.04` image's archive.
