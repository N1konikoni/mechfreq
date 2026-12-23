"""fileio: CSV signals in, flat tables out, TOML errors prefixed with the path.

Records are built by hand, so these tests do not depend on machine(), lines() or match().
"""

from __future__ import annotations

import csv
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import mechfreq as mf
from mechfreq import fileio
from mechfreq.dsp import BandPower, Match
from mechfreq.frequencies import FreqLine, Kind

REPO = Path(__file__).resolve().parent.parent
LINE_COLUMNS = ["label", "component", "kind", "harmonic", "sideband", "modulator", "hz", "order"]

BPFO = FreqLine("brg", Kind.BPFO, 1, 0, None, 88.4251, 3.5848)
SIDEBAND = FreqLine("stage1", Kind.GMF, 2, -1, "input", 546.67, 22.16)
HTF = FreqLine("stage1", Kind.HTF, 1, 0, None, 0.1711, 0.0069)


def write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def time_csv(path: Path, fs: float, n: int, header: str = "time,accel", fmt: str = "%.9f") -> np.ndarray:
    t = np.arange(n) / fs
    x = np.sin(2 * np.pi * 50 * t)
    np.savetxt(path, np.column_stack([t, x]), fmt=(fmt, "%.9g"), delimiter=",", header=header, comments="")
    return x


def test_to_rows_flattens_line_first():
    rows = mf.to_rows([Match(BPFO, 88.5, 0.0123, 21.5, True)])
    assert list(rows[0]) == LINE_COLUMNS + ["found_hz", "amplitude", "snr_db", "present"]
    assert rows[0]["kind"] == "bpfo" and type(rows[0]["kind"]) is str
    assert rows[0]["label"] == "brg 1xBPFO"
    assert rows[0]["modulator"] is None
    assert rows[0]["present"] is True


def test_to_rows_column_order_per_record_type():
    assert [list(r) for r in mf.to_rows([BPFO, SIDEBAND])] == [LINE_COLUMNS, LINE_COLUMNS]
    band, = mf.to_rows([BandPower(SIDEBAND, 545.67, 547.67, 0.02)])
    assert list(band) == LINE_COLUMNS + ["lo_hz", "hi_hz", "power"]
    assert band["modulator"] == "input" and band["sideband"] == -1 and band["kind"] == "gmf"


def test_to_rows_does_not_import_pandas():
    code = (
        "import sys, mechfreq as mf\n"
        "from mechfreq.dsp import Match\n"
        "from mechfreq.frequencies import FreqLine, Kind\n"
        "line = FreqLine('brg', Kind.BPFO, 1, 0, None, 88.4, 3.58)\n"
        "mf.to_rows([Match(line, 88.5, 0.01, 20.0, True)])\n"
        "print(sorted(m for m in sys.modules if m.split('.')[0] == 'pandas'))\n"
    )
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "[]"


def test_write_csv_round_trips_nan_rows(tmp_path):
    matches = [Match(BPFO, 88.5, 0.0123, 21.5, True), Match(HTF, math.nan, math.nan, math.nan, False),
               Match(SIDEBAND, 546.5, 0.0, -math.inf, False), Match(BPFO, 88.5, 0.0123, math.inf, True)]
    out = tmp_path / "deep" / "dir" / "m.csv"
    mf.write_csv(out, matches)
    with open(out, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
    assert reader.fieldnames == LINE_COLUMNS + ["found_hz", "amplitude", "snr_db", "present"]
    assert [r["label"] for r in rows] == ["brg 1xBPFO", "stage1 1xHTF", "stage1 2xGMF -1xinput", "brg 1xBPFO"]
    assert float(rows[0]["found_hz"]) == 88.5 and rows[0]["present"] == "True" and rows[0]["modulator"] == ""
    assert all(math.isnan(float(rows[1][k])) for k in ("found_hz", "amplitude", "snr_db"))
    assert rows[1]["present"] == "False"
    assert float(rows[1]["hz"]) == HTF.hz
    assert float(rows[2]["snr_db"]) == -math.inf and float(rows[3]["snr_db"]) == math.inf


def test_write_csv_overwrites_with_identical_bytes(tmp_path):
    out = tmp_path / "lines.csv"
    write(out, "stale contents that are longer than nothing\n" * 50)
    mf.write_csv(out, [BPFO, SIDEBAND])
    first = out.read_bytes()
    mf.write_csv(out, [BPFO, SIDEBAND])
    assert out.read_bytes() == first
    assert first.decode().splitlines()[0] == ",".join(LINE_COLUMNS)


def test_read_signal_fs_from_time_column(tmp_path):
    x = time_csv(tmp_path / "s.csv", fs=12_000, n=500)
    sig = mf.read_signal(tmp_path / "s.csv")
    assert sig.fs == pytest.approx(12_000, rel=1e-7)
    np.testing.assert_allclose(sig.x, x, rtol=1e-8, atol=1e-12)

    one = write(tmp_path / "one.csv", "\n".join(str(v) for v in x) + "\n")
    with pytest.raises(mf.InputError, match="no time column; pass fs="):
        mf.read_signal(one)
    assert mf.read_signal(one, fs=12_000).fs == 12_000


def test_read_signal_rounded_stamps_keep_exact_fs(tmp_path):
    time_csv(tmp_path / "s.csv", fs=12_000, n=24_000, fmt="%.6f")
    assert mf.read_signal(tmp_path / "s.csv").fs == pytest.approx(12_000, rel=1e-6)


def test_read_signal_header_names_and_bom(tmp_path):
    path = write(tmp_path / "s.csv", "\ufeff T , accel \n" + "".join(f"{i / 100},{i % 7}\n" for i in range(100)))
    sig = mf.read_signal(path)
    assert sig.fs == pytest.approx(100.0)
    assert sig.x[:8].tolist() == [0, 1, 2, 3, 4, 5, 6, 0]


def test_read_signal_column_choice(tmp_path):
    rows = "".join(f"{i / 1000},{i},{-i}\n" for i in range(100))
    path = write(tmp_path / "s.csv", "time,a,b\n" + rows)
    with pytest.raises(mf.InputError, match=r"candidates: a, b\); pass column="):
        mf.read_signal(path)
    assert mf.read_signal(path, column="b").x[3] == -3
    with pytest.raises(mf.InputError, match=r"no column 'c' \(columns: time, a, b\)"):
        mf.read_signal(path, column="c")


def test_read_signal_fs_must_agree_with_time_column(tmp_path):
    time_csv(tmp_path / "s.csv", fs=1000, n=200)
    assert mf.read_signal(tmp_path / "s.csv", fs=1000).fs == pytest.approx(1000)
    with pytest.raises(mf.InputError, match=r"fs=1024 disagrees with the time column"):
        mf.read_signal(tmp_path / "s.csv", fs=1024)


@pytest.mark.parametrize(("text", "fragment"), [
    ("time,accel\n" + "".join(f"{i / 100 + (0.003 if i == 50 else 0)},{i}\n" for i in range(100)),
     "not uniformly sampled"),
    ("time,accel\n" + "".join(f"{i / 100},{i}\n" for i in range(50) if i != 20), "not uniformly sampled"),
    ("time,accel\n" + "".join(f"{1 - i / 100},{i}\n" for i in range(100)), "time column must increase"),
    ("time,accel\n0,1\n0.01,2,3\n", "line 3: expected 2 fields, got 3"),
    ("time,accel\n0,1\n0.01,oops\n", "line 3: not a number: 'oops'"),
    ("time,accel\n" + "".join(f"{i / 100},{i}\n" for i in range(10)), "need at least 64 samples"),
    ("", "no data"),
    ("time,accel\n\n", "no data"),
])
def test_read_signal_rejects_bad_files(tmp_path, text, fragment):
    path = write(tmp_path / "bad.csv", text)
    with pytest.raises(mf.InputError, match=fragment) as err:
        mf.read_signal(path)
    assert str(err.value).startswith(f"{path}: ")


def test_read_signal_headerless_columns_need_a_header(tmp_path):
    path = write(tmp_path / "s.csv", "".join(f"{i},{-i}\n" for i in range(100)))
    with pytest.raises(mf.InputError, match=r"candidates: column 1, column 2"):
        mf.read_signal(path, fs=100)
    with pytest.raises(mf.InputError, match="no header row"):
        mf.read_signal(path, fs=100, column="a")


def test_read_signal_missing_file(tmp_path):
    with pytest.raises(mf.InputError, match=r"nope\.csv: No such file"):
        mf.read_signal(tmp_path / "nope.csv")


def test_a8_duplicate_toml_table(tmp_path):
    spec = (REPO / "examples" / "conveyor.toml").read_text(encoding="utf-8")
    path = write(tmp_path / "dup.toml", spec + "\n[mesh.stage1]\ndriver = \"input\"\n")
    with pytest.raises(mf.InputError, match=r"Cannot declare \('mesh', 'stage1'\) twice") as err:
        mf.load(path)
    assert str(err.value).startswith(f"{path}: ")
    assert err.value.__suppress_context__


def test_load_missing_file(tmp_path):
    with pytest.raises(mf.InputError, match=r"nope\.toml: No such file"):
        mf.load(tmp_path / "nope.toml")


def test_load_prefixes_model_errors_with_path(tmp_path, monkeypatch):
    def reject(raw):
        assert raw["shafts"] == ["a"]
        raise mf.InputError("mesh.stage1.driver: unknown shaft 'inptu'")

    monkeypatch.setattr(fileio, "machine", reject)
    path = write(tmp_path / "m.toml", 'shafts = ["a"]\n')
    with pytest.raises(mf.InputError) as err:
        mf.load(str(path))
    assert str(err.value) == f"{path}: mesh.stage1.driver: unknown shaft 'inptu'"
