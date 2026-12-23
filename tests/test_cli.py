"""A7 and the CLI side of A8: the command line end to end on the shipped example spec and signal."""

from __future__ import annotations

import csv
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import mechfreq as mf
from mechfreq.cli import main

REPO = Path(__file__).resolve().parent.parent
SPEC = str(REPO / "examples" / "conveyor.toml")
SIGNAL = str(REPO / "examples" / "conveyor_signal.csv")
LINE_COLUMNS = ["label", "component", "kind", "harmonic", "sideband", "modulator", "hz", "order"]
MATCH_COLUMNS = LINE_COLUMNS + ["found_hz", "amplitude", "snr_db", "present"]
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    return list(reader.fieldnames or []), rows


def by_label(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {r["label"]: r for r in rows}


def test_a7_lines_command(tmp_path, capsys):
    assert main(["lines", SPEC]) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0].split() == ["label", "hz", "order"]
    labels = [x.label for x in mf.lines(mf.load(SPEC))]
    assert [" ".join(row.split()[:-2]) for row in out[1:]] == labels
    assert "stage1 1xGMF" in labels and "motor_de 1xBDF" in labels

    assert main(["lines", SPEC, "--csv", str(tmp_path / "l.csv")]) == 0
    columns, rows = read_rows(tmp_path / "l.csv")
    assert columns == LINE_COLUMNS
    assert [r["label"] for r in rows] == labels


def test_a7_lines_hand_values_through_python_m():
    out = subprocess.run([sys.executable, "-m", "mechfreq", "lines", "examples/conveyor.toml",
                          "--harmonics", "1", "--sidebands", "0"],
                         cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    table = {" ".join(r.split()[:-2]): r.split()[-2:] for r in out.stdout.splitlines()[1:]}
    f_motor = 1480 / 60
    f_input = f_motor * 125 / 250 * (1 - 0.015)
    assert table["motor 1xSHAFT"] == [f"{f_motor:.4f}", "1.0000"]
    assert table["stage1 1xGMF"][0] == f"{23 * f_input:.4f}" == "279.4117"
    assert table["motor_de 1xBPFO"][0] == f"{3.5848 * f_motor:.4f}"
    assert table["motor_de 1xBDF"][0] == f"{4.7135 * f_motor:.4f}"


@pytest.mark.parametrize(("flag", "value", "motor_hz"), [("--rpm", "1500", "25.0000"), ("--hz", "20", "20.0000")])
def test_lines_speed_override(capsys, flag, value, motor_hz):
    assert main(["lines", SPEC, flag, value, "--harmonics", "1"]) == 0
    row = next(r for r in capsys.readouterr().out.splitlines() if r.startswith("motor 1xSHAFT"))
    assert row.split()[-2:] == [motor_hz, "1.0000"]


def test_a7_annotate_writes_png_and_csv(tmp_path, capsys):
    argv = ["annotate", SPEC, SIGNAL, "--envelope", "--band", "2000", "4000", "--out", str(tmp_path / "c")]
    assert main(argv) == 0
    assert (tmp_path / "c.png").read_bytes()[:8] == PNG_MAGIC

    columns, rows = read_rows(tmp_path / "c.csv")
    assert columns == MATCH_COLUMNS
    assert [r["label"] for r in rows] == [x.label for x in mf.lines(mf.load(SPEC))]
    found = by_label(rows)
    for label in ("motor_de 1xBPFO", "motor_de 2xBPFO"):
        assert found[label]["present"] == "True", label
        assert abs(float(found[label]["found_hz"]) - float(found[label]["hz"])) <= 0.25
    for label in ("stage1 1xHTF", "stage2 1xHTF"):
        assert math.isnan(float(found[label]["found_hz"])) and found[label]["present"] == "False", label
    for r in rows:
        assert math.isnan(float(r["found_hz"])) == math.isnan(float(r["amplitude"])) == math.isnan(float(r["snr_db"]))
        assert r["present"] in ("True", "False")

    out = capsys.readouterr().out.splitlines()
    observable = sum(not math.isnan(float(r["found_hz"])) for r in rows)
    present = [r["label"] for r in rows if r["present"] == "True"]
    assert out[-1] == (f"wrote {tmp_path / 'c'}.png, {tmp_path / 'c'}.csv: "
                       f"{len(rows)} lines, {observable} observable, {len(present)} present")
    assert sorted(" ".join(r.split()[:-4]) for r in out[1:-1]) == sorted(present)


def test_annotate_plain_spectrum_finds_gear_lines(tmp_path):
    assert main(["annotate", SPEC, SIGNAL, "--out", str(tmp_path / "s")]) == 0
    found = by_label(read_rows(tmp_path / "s.csv")[1])
    for label in ("motor 1xSHAFT", "stage1 1xGMF", "stage1 1xGMF -1xinput", "stage1 1xGMF +1xinter",
                  "stage2 1xGMF", "stage2 1xGMF +1xinter"):
        assert found[label]["present"] == "True", label


def test_a7_default_out_never_overwrites_input(tmp_path, capsys):
    sig = tmp_path / "sig.csv"
    shutil.copy(SIGNAL, sig)
    before = sig.read_bytes()
    assert main(["annotate", SPEC, str(sig), "--envelope", "--band", "2000", "4000"]) == 0
    assert (tmp_path / "sig_matches.png").read_bytes()[:8] == PNG_MAGIC
    assert read_rows(tmp_path / "sig_matches.csv")[0] == MATCH_COLUMNS
    assert sig.read_bytes() == before
    assert capsys.readouterr().out.splitlines()[-1].startswith(f"wrote {tmp_path / 'sig_matches'}.png, ")


def test_annotate_refuses_out_that_would_overwrite_input(tmp_path, capsys):
    sig = tmp_path / "sig.csv"
    shutil.copy(SIGNAL, sig)
    before = sig.read_bytes()
    assert main(["annotate", SPEC, str(sig), "--out", str(tmp_path / "sig")]) == 2
    assert "would overwrite the input signal" in capsys.readouterr().err
    assert sig.read_bytes() == before
    assert not (tmp_path / "sig.png").exists()


def bad_spec(tmp_path: Path, old: str, new: str) -> str:
    text = Path(SPEC).read_text(encoding="utf-8")
    assert text.count(old) == 1
    path = tmp_path / "bad.toml"
    path.write_text(text.replace(old, new), encoding="utf-8")
    return str(path)


@pytest.mark.parametrize(("argv", "fragment"), [
    (lambda tmp: ["lines", bad_spec(tmp, "[mesh.stage2]", "[mesh.stage1]")], "Cannot declare ('mesh', 'stage1') twice"),
    (lambda tmp: ["lines", bad_spec(tmp, 'driver = "input"', 'driver = "inptu"')],
     "mesh.stage1.driver: unknown shaft 'inptu'"),
    (lambda tmp: ["lines", SPEC, "--rpm", "-5"], "> 0"),
    (lambda tmp: ["lines", SPEC, "--harmonics", "0"], "harmonics"),
    (lambda tmp: ["annotate", SPEC, str(tmp / "missing.csv")], "missing.csv: No such file"),
    (lambda tmp: ["annotate", SPEC, SIGNAL, "--band", "2000", "4000"], "--band sets the envelope band-pass; add --envelope"),
    (lambda tmp: ["annotate", SPEC, SIGNAL, "--envelope", "--band", "2000", "6000"], "< fs/2 = 5000 Hz"),
], ids=["toml-syntax", "unknown-shaft", "negative-rpm", "zero-harmonics", "missing-signal",
        "band-without-envelope", "band-above-nyquist"])
def test_a8_cli_reports_without_traceback(tmp_path, capsys, argv, fragment):
    assert main(argv(tmp_path)) == 2
    err = capsys.readouterr().err
    assert err.startswith("mechfreq: ") and fragment in err and "Traceback" not in err
    assert err.count("\n") == 1


def test_a8_cli_process_exit_status(tmp_path):
    bad = bad_spec(tmp_path, 'driver = "input"', 'driver = "inptu"')
    out = subprocess.run([sys.executable, "-m", "mechfreq", "lines", bad], cwd=REPO, capture_output=True, text=True)
    assert out.returncode == 2
    assert out.stderr.startswith(f"mechfreq: {bad}: mesh.stage1.driver: unknown shaft 'inptu'")
    assert "Traceback" not in out.stderr and out.stdout == ""


@pytest.mark.parametrize("argv", [
    ["lines", SPEC, "--rpm", "1500", "--hz", "25"],
    ["lines"],
    [],
    ["annotate", SPEC, SIGNAL, "--band", "2000"],
])
def test_bad_arguments_exit_2(capsys, argv):
    with pytest.raises(SystemExit) as e:
        main(argv)
    assert e.value.code == 2
    assert "usage: mechfreq" in capsys.readouterr().err
