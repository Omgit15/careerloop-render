"""The request check: only signed URLs, ids, numbers and short tokens pass; the matrix is indexes only; the plan
never prints a URL. No network, no browser."""
from __future__ import annotations

import json

import pytest

from farm import ffmpeg, net, plan, spec

SIG = "a" * 64


def url(name: str, n: int = 0) -> str:
    return f"https://ops.example.test/f/b-1/j0/out/{name}?e=1790000000&n={n}&s={SIG}"


def job(**over) -> dict:
    j = {"id": "j0", "kind": "html", "params": {"w": 1080, "h": 1350, "zone": [1, 2, 3, 4], "channel": "chromium"},
         "inputs": {"pages.json": url("pages.json")},
         "outputs": {"01.png": url("01.png", 9), "log.txt": url("log.txt", 9), "status.json": url("status.json", 9)}}
    return {**j, **over}


def req(**over) -> dict:
    return {"v": 1, "batch": "b-1-0", "max_parallel": 4, "jobs": [job()], **over}


def test_a_well_formed_request_passes():
    assert spec.request(req())["jobs"][0]["id"] == "j0"


@pytest.mark.parametrize("bad", [
    req(v=2), req(batch="has space"), req(jobs=[]), req(max_parallel=99), req(jobs=[job(), job()]),
    req(jobs=[job(kind="shell")]), req(jobs=[job(id="J0")]), req(jobs=[job(params={"title": "a caption here"})]),
    req(jobs=[job(inputs={"pages.json": "https://evil.test/x"})]), req(jobs=[job(inputs={"page.html": url("x")})]),
    req(jobs=[job(outputs={"01.png": url("01.png", 9)})]), req(jobs=[job(inputs={"a.json": "file:///etc/passwd"})]),
    req(jobs=[{**job(), "extra": 1}]),
])
def test_anything_else_is_refused(bad):
    with pytest.raises(spec.SpecError):
        spec.request(bad)


def test_the_plan_writes_indexes_and_masks_every_url(tmp_path, monkeypatch, capsys):
    event, out = tmp_path / "event.json", tmp_path / "out"
    event.write_text(json.dumps({"client_payload": req(jobs=[job(), job(id="j1")])}), encoding="utf-8")
    monkeypatch.setenv("FARM_EVENT", str(event))
    monkeypatch.setenv("GITHUB_OUTPUT", str(out))
    assert plan.main() == 0
    assert out.read_text(encoding="utf-8") == "index=[0, 1]\nmax=4\n"
    printed = capsys.readouterr().out.splitlines()
    assert all(line.startswith("::add-mask::") for line in printed if SIG in line or "ops.example" in line)
    assert "::add-mask::ops.example.test" in printed


def test_local_urls_only_in_the_smoke_test(tmp_path, monkeypatch):
    monkeypatch.delenv("FARM_LOCAL", raising=False)
    with pytest.raises(net.NetError):
        net.get(f"file://{tmp_path.as_posix()}/x.json", tmp_path / "y.json")


def test_recipes_are_fixed_argument_lists(tmp_path):
    a = ffmpeg.args("faststart", tmp_path / "in", tmp_path / "out")
    assert a[-1].endswith("out.mp4") and "+faststart" in a
    assert set(ffmpeg.RECIPES) == {"faststart", "reel-h264", "poster"}
