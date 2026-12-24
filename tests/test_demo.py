"""`mechfreq demo` and the Python side of the browser demo. tools/check_demo.py tests the page itself."""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import tomllib
import zipfile

import pytest

import mechfreq as mf
from conftest import DATA, EXAMPLES, REPO, SPEC_FILES
from mechfreq import samples
from mechfreq.cli import main

sys.path.insert(0, str(REPO / "demo"))

import app
import build


def test_demo_command_runs_every_sample(tmp_path, capsys):
    folder = tmp_path / "my demo"
    assert main(["demo", str(folder)]) == 0
    out = capsys.readouterr().out
    for s in samples.SAMPLES:
        assert s.title in out and s.reading in out
        assert (folder / s.signal).with_suffix("").with_name(f"{(folder / s.signal).stem}_matches.png").stat().st_size > 10_000
    assert out.count("$ mechfreq annotate ") == len(samples.SAMPLES)


def test_demo_keeps_files_that_are_already_there(tmp_path):
    assert {p.name for p in samples.copy_to(tmp_path)} == {
        "hust_6205.toml", "hust_outer_race.mat", "hust_healthy.mat", "conveyor.toml", "conveyor_signal.csv", "README.md"}
    (tmp_path / "conveyor.toml").write_text("mine")
    (tmp_path / "hust_healthy.mat").unlink()
    assert [p.name for p in samples.copy_to(tmp_path)] == ["hust_healthy.mat"]
    assert (tmp_path / "conveyor.toml").read_text() == "mine"


@pytest.mark.parametrize("name, first, lines", [
    ("outer-race", "brg 1xBPFO", {f"brg {h}xBPFO" for h in range(1, 6)}),
    ("healthy", "brg 3xBPFI", {f"brg {h}xBPFI" for h in range(1, 6)}),
    ("conveyor", "motor_de 1xBPFO", {f"motor_de {h}xBPFO" for h in range(1, 4)}),
])
def test_samples_show_what_their_text_says(name, first, lines):
    s = next(s for s in samples.SAMPLES if s.name == name)
    result = app.run((EXAMPLES / s.spec).read_text(encoding="utf-8"), EXAMPLES / s.signal, list(s.options))
    assert result["peaks"][0]["labels"][0] == first
    assert lines <= {label for p in result["peaks"] for label in p["labels"]}


def test_healthy_lines_are_a_twentieth_of_the_cracked_ones():
    top = {}
    for s in samples.SAMPLES[:2]:
        result = app.run((EXAMPLES / s.spec).read_text(encoding="utf-8"), EXAMPLES / s.signal, list(s.options))
        top[s.name] = max(p["amplitude"] for p in result["peaks"])
    assert top["outer-race"] / top["healthy"] == pytest.approx(20, rel=0.05)


def test_app_gives_what_annotate_writes(tmp_path):
    spec, signal = EXAMPLES / "conveyor.toml", EXAMPLES / "conveyor_signal.csv"
    options = ["--envelope", "--band", "2000", "4000", "--rpm", "1470"]
    result = app.run(spec.read_text(encoding="utf-8"), signal, options)
    assert main(["annotate", str(spec), str(signal), *options, "--out", str(tmp_path / "x")]) == 0
    with open(tmp_path / "x.csv", newline="", encoding="utf-8") as fh:
        assert fh.read() == result["csv"]

    rows = list(csv.DictReader(io.StringIO(result["csv"])))
    assert [r["label"] for r in rows] == [x["label"] for x in result["lines"]]
    env = mf.envelope_spectrum(mf.read_signal(signal), band=(2000, 4000))
    assert result["step_hz"] == env.df and result["samples"] == 40_000
    for p in result["peaks"]:
        assert result["amplitude"][round(p["hz"] / result["step_hz"])] == pytest.approx(p["amplitude"], rel=1e-3)
    json.dumps(result, allow_nan=False)


def test_app_keeps_the_peaks_of_a_long_spectrum():
    result = app.run((EXAMPLES / "conveyor.toml").read_text(encoding="utf-8"), EXAMPLES / "conveyor_signal.csv", ["--fmax", "5000"])
    assert len(result["amplitude"]) <= app.MAX_POINTS
    whole = mf.spectrum(mf.read_signal(EXAMPLES / "conveyor_signal.csv"))
    assert max(result["amplitude"]) == pytest.approx(whole.amplitude.max(), rel=1e-3)
    assert result["step_hz"] * len(result["amplitude"]) == pytest.approx(5000, rel=0.01)


@pytest.mark.parametrize("spec, signal, options, message", [
    ("shafts = [", DATA / "a5_outer_race.csv", [], r"^machine\.toml: "),
    ((EXAMPLES / "hust_6205.toml").read_text(encoding="utf-8"), EXAMPLES / "hust_healthy.mat", [], r"^hust_healthy\.mat: .*--fs"),
    ((EXAMPLES / "hust_6205.toml").read_text(encoding="utf-8"), DATA / "a5_outer_race.csv", ["--rpm", "x"], r"--rpm: invalid float"),
    ((EXAMPLES / "hust_6205.toml").read_text(encoding="utf-8"), DATA / "a5_outer_race.csv", ["--band", "1", "2"], r"add --envelope"),
])
def test_app_reports_errors_as_text(spec, signal, options, message):
    result = app.run(spec, signal, options)
    assert set(result) == {"error"} and re.search(message, result["error"]) and "\n" not in result["error"]


def test_built_site_is_complete(tmp_path):
    build.build(tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert all((tmp_path / name).exists() for name in re.findall(r'(?:src|href)="([\w.]+)"', page))
    with zipfile.ZipFile(tmp_path / "mechfreq.zip") as z:
        names = set(z.namelist())
    assert names >= {"app.py", "mechfreq/cli.py", *(f"mechfreq/examples/{f}" for f in SPEC_FILES)}
    data = json.loads((tmp_path / "samples.json").read_text(encoding="utf-8"))
    assert data["version"] == mf.__version__ and all("error" not in s["result"] for s in data["samples"])


def test_page_texts_exist_in_both_languages():
    script = (REPO / "demo/page.js").read_text(encoding="utf-8")
    en, zh = script[script.index("  en: {"):script.index("  zh: {")], script[script.index("  zh: {"):script.index("const $ =")]
    keys = [set(re.findall(r"(?:^\s+|, )(\w+): [\"(]", part, flags=re.M)) for part in (en, zh)]
    used = set(re.findall(r'data-(?:t|hint|label)="(\w+)"', (REPO / "demo/index.html").read_text(encoding="utf-8")))
    assert keys[0] == keys[1] - {"healthy", "conveyor"} and used <= keys[0]


def test_same_version_everywhere():
    with open(REPO / "pyproject.toml", "rb") as fh:
        assert tomllib.load(fh)["project"]["version"] == mf.__version__
    assert f'version: "{mf.__version__}"' in (REPO / "CITATION.cff").read_text(encoding="utf-8")
    assert re.search(rf"^## {re.escape(mf.__version__)} ", (REPO / "CHANGELOG.md").read_text(encoding="utf-8"), flags=re.M)
