"""fileio: CSV, TXT and .mat signals in, flat tables out, TOML errors prefixed with the path.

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
import scipy.io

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


def sine(fs: float, n: int = 256) -> tuple[np.ndarray, np.ndarray]:
    t = np.arange(n) / fs
    return t, np.sin(2 * np.pi * 50 * t)


def cwru_mat(path: Path, n: int = 1024, record: str = "097") -> tuple[np.ndarray, np.ndarray]:
    de, fe = np.random.default_rng(int(record)).standard_normal((2, n, 1))
    scipy.io.savemat(path, {f"X{record}_DE_time": de, f"X{record}_FE_time": fe,
                            f"X{record}RPM": np.array([[1796.0]])})
    return de.ravel(), fe.ravel()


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
    with pytest.raises(mf.InputError, match=r"no time column; pass --fs \(fs= in Python\)"):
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
    with pytest.raises(mf.InputError, match=r"candidates: a, b\); pass --column \(column= in Python\)"):
        mf.read_signal(path)
    assert mf.read_signal(path, column="b").x[3] == -3
    with pytest.raises(mf.InputError, match=r"no column 'c' \(columns: time, a, b\)"):
        mf.read_signal(path, column="c")


def test_read_signal_fs_must_agree_with_time_column(tmp_path):
    time_csv(tmp_path / "s.csv", fs=1000, n=200)
    assert mf.read_signal(tmp_path / "s.csv", fs=1000).fs == pytest.approx(1000)
    with pytest.raises(mf.InputError, match=r"--fs 1024 \(fs= in Python\) disagrees with the time column"):
        mf.read_signal(tmp_path / "s.csv", fs=1024)


@pytest.mark.parametrize(("text", "fragment"), [
    ("time,accel\n" + "".join(f"{i / 100 + (0.003 if i == 50 else 0)},{i}\n" for i in range(100)),
     "not uniformly sampled"),
    ("time,accel\n" + "".join(f"{i / 100},{i}\n" for i in range(50) if i != 20), "not uniformly sampled"),
    ("time,accel\n" + "".join(f"{i / 100},{i}\n" for i in range(101) if i != 50), "not uniformly sampled"),
    ("time,accel\n" + "".join(f"{1 - i / 100},{i}\n" for i in range(100)), "time column must increase"),
    ("time,accel\n0,1\n0.01,2,3\n", "line 3: expected 2 fields, got 3"),
    ("time,accel\n0,1\n0.01,oops\n", "line 3: not a number: 'oops'"),
    ("time,counts\n0,\n" + "".join(f"{i / 1000},{i}\n" for i in range(1, 100)), "line 2: expected 2 fields, got 1"),
    ("time;a;b;\n" + "".join(f"{i / 1000:g};;{i};\n".replace(".", ",") for i in range(100)),
     "line 2: not a number: ''"),
    ("time;a;b;\n" + "".join(f"{i / 1000:g};{i};;\n".replace(".", ",") for i in range(100)),
     "line 2: not a number: ''"),
    ("time\tcounts\n" + "".join(f"{i / 1000:.4f}\t{1000 + i:,}\n" for i in range(100)),
     "line 2: not a number: '1,000'"),
    ("time,accel\n" + "".join(f"{i / 100},{i}\n" for i in range(10)), "need at least 64 samples"),
    ("", "no data"),
    ("time,accel\n\n", "no data"),
    ("time,accel\ns,g\n", "no data"),
])
def test_read_signal_rejects_bad_files(tmp_path, text, fragment):
    path = write(tmp_path / "bad.csv", text)
    with pytest.raises(mf.InputError, match=fragment) as err:
        mf.read_signal(path)
    assert str(err.value).startswith(f"{path}: ")


def test_read_signal_headerless_columns_need_a_header(tmp_path):
    path = write(tmp_path / "s.csv", "".join(f"{i},{-i}\n" for i in range(100)))
    with pytest.raises(mf.InputError, match=r'candidates: column 1, column 2\); .*e\.g\. --column "column 2"'):
        mf.read_signal(path, fs=100)
    with pytest.raises(mf.InputError, match='no header row, so the columns are named "column 1" to "column 2"'):
        mf.read_signal(path, fs=100, column="a")
    assert mf.read_signal(path, fs=100, column="column 2").x[3] == -3


@pytest.mark.parametrize("fs", [10_000, 25_600])
def test_read_signal_headerless_time_and_value(tmp_path, fs):
    t, x = sine(fs, n=fs // 10)
    path = write(tmp_path / "logger.txt", "".join(f"{a:.6f} {b:.6f}\n" for a, b in zip(t, x)))
    sig = mf.read_signal(path)
    assert sig.fs == pytest.approx(fs, rel=1e-6)
    np.testing.assert_allclose(sig.x, x, atol=1e-6)
    assert mf.read_signal(path, fs=fs).fs == fs
    assert mf.read_signal(path, column="column 2").fs == pytest.approx(fs, rel=1e-6)


def test_read_signal_headerless_first_column_that_is_not_time(tmp_path):
    a, b = np.random.default_rng(2).standard_normal((2, 200))
    two = write(tmp_path / "two.txt", "".join(f"{p:.6f} {q:.6f}\n" for p, q in zip(a, b)))
    with pytest.raises(mf.InputError, match=r'candidates: column 1, column 2\); pass --column \(column= in Python\), '
                                            r'e\.g\. --column "column 2"'):
        mf.read_signal(two, fs=1000)

    t, x = sine(10_000, 200)
    three = write(tmp_path / "three.txt", "".join(f"{p:.6f} {q:.6f} {-q:.6f}\n" for p, q in zip(t, x)))
    with pytest.raises(mf.InputError, match=r'candidates: column 1, column 2, column 3\); .*--column "column 3"'):
        mf.read_signal(three, fs=10_000)

    counter = write(tmp_path / "counter.txt", "".join(f"{i} {q:.6f}\n" for i, q in enumerate(x)))
    with pytest.raises(mf.InputError, match=r"candidates: column 1, column 2\)"):
        mf.read_signal(counter)
    np.testing.assert_allclose(mf.read_signal(counter, fs=10_000, column="column 2").x, x, atol=1e-6)

    ms = write(tmp_path / "ms.txt", "".join(f"{p * 1000:.3f} {q:.6f}\n" for p, q in zip(t, x)))
    with pytest.raises(mf.InputError, match=r"candidates: column 1, column 2\)"):
        mf.read_signal(ms, fs=10_000)
    assert mf.read_signal(ms, fs=10_000, column="column 2").fs == 10_000


def test_read_signal_missing_file(tmp_path):
    with pytest.raises(mf.InputError, match=r"nope\.csv: No such file"):
        mf.read_signal(tmp_path / "nope.csv")
    with pytest.raises(mf.InputError, match=r"nope\.mat: No such file"):
        mf.read_signal(tmp_path / "nope.mat", fs=12_000)


@pytest.mark.parametrize(("filename", "header", "row", "decimal"), [
    ("eu.csv", "time;accel", "{:.6f};{:.6f}", ","),
    ("labview.txt", "time\taccel", "{:.6f}\t{:.6f}", "."),
    ("spaces.txt", "time accel", "  {:.6f}   {: .6f}", "."),
    ("points.csv", "time;accel", "{:.6f};{:.6f}", "."),
], ids=["semicolon_decimal_comma", "tab", "spaces", "semicolon_decimal_point"])
def test_read_signal_delimiters(tmp_path, filename, header, row, decimal):
    t, x = sine(10_000)
    text = header + "\n" + "".join(row.format(a, b).replace(".", decimal) + "\n" for a, b in zip(t, x))
    sig = mf.read_signal(write(tmp_path / filename, text))
    assert sig.fs == pytest.approx(10_000, rel=1e-6)
    np.testing.assert_allclose(sig.x, x, atol=1e-6)


HALVES = "".join(f"{i / 1000},{i / 2}\n" for i in range(100))


@pytest.mark.parametrize(("text", "kwargs"), [
    ("Accel (g)\n" + "".join(f"{i / 2}\n" for i in range(100)), {"fs": 1000}),
    ('time,"Accel, X (g)"\n' + HALVES, {"column": "Accel, X (g)"}),
    ('"time","accel"\n' + "".join(f'"{i / 1000}","{i / 2}"\n' for i in range(100)), {}),
    ("time,accel\n" + HALVES + ",\n,\n", {}),
    ("E1,E2\n" + "".join(f"{i},{i / 2}\n" for i in range(100)), {"fs": 1000, "column": "E2"}),
    ("time;value\n" + "".join(f"{i / 1000:g};{i / 2:g}\n".replace(".", ",") for i in range(100)), {}),
    ("time accel\n" + "".join(f"  {i / 1000:.4f}   {i / 2:.1f}\n".replace(".", ",") for i in range(100)), {}),
    ("time;accel;\n" + "".join(f"{i / 1000:.6f};{i / 2:.6f};\n".replace(".", ",") for i in range(100)), {}),
    ("time\taccel\t\n" + "".join(f"{i / 1000}\t{i / 2}\t\r\n" for i in range(100)), {}),
    ("time,accel\n" + "".join(f"{i / 1000},{i / 2},\n" for i in range(100)), {}),
    ("".join(f"{i / 2};\n".replace(".", ",") for i in range(100)), {"fs": 1000}),
], ids=["one_column_spaced_header", "quoted_header_with_comma", "quoted_fields", "delimiter_only_rows",
        "header_like_a_number", "decimal_comma_after_integer_row", "spaces_decimal_comma",
        "trailing_semicolon", "trailing_tab_crlf", "trailing_comma_on_rows_only", "trailing_semicolon_one_column"])
def test_read_signal_layouts(tmp_path, text, kwargs):
    sig = mf.read_signal(write(tmp_path / "s.csv", text), **kwargs)
    assert sig.fs == pytest.approx(1000)
    np.testing.assert_array_equal(sig.x, np.arange(100) / 2)


def test_read_signal_skips_unit_rows_under_the_header(tmp_path):
    t, x = sine(10_000)
    rows = "".join(f"{a:.6f},{b:.9g}\n" for a, b in zip(t, x))
    sig = mf.read_signal(write(tmp_path / "units.csv", "time,accel\ns,g\n" + rows))
    assert sig.fs == pytest.approx(10_000, rel=1e-6)
    np.testing.assert_allclose(sig.x, x, rtol=1e-8, atol=1e-12)
    with pytest.raises(mf.InputError, match=r"line 2: not a number: 'oops'"):
        mf.read_signal(write(tmp_path / "bad.csv", "time,accel\n0,oops\n" + rows))


def test_read_signal_windows_encodings(tmp_path):
    t, x = sine(10_000)
    ansi = tmp_path / "ansi.csv"
    ansi.write_text("Time [s];Beschleunigung [m/s²]\ns;m/s²\n"
                    + "".join(f"{a:.6f};{b:.6f}\n".replace(".", ",") for a, b in zip(t, x)), encoding="cp1252")
    np.testing.assert_allclose(mf.read_signal(ansi, column="Beschleunigung [m/s²]").x, x, atol=1e-6)

    excel = tmp_path / "unicode.txt"
    excel.write_text("time\taccel\n" + "".join(f"{a:.6f}\t{b:.6f}\n" for a, b in zip(t, x)), encoding="utf-16")
    assert mf.read_signal(excel).fs == pytest.approx(10_000, rel=1e-6)

    binary = tmp_path / "data.csv"
    binary.write_bytes(b"PK\x03\x04\x00\x00" + bytes(range(256)))
    with pytest.raises(mf.InputError, match="not a text file"):
        mf.read_signal(binary)


def test_read_signal_cwru_mat(tmp_path):
    path = tmp_path / "97.mat"
    de, fe = cwru_mat(path)
    with pytest.raises(mf.InputError, match=r"candidates: X097_DE_time, X097_FE_time\); "
                                            r"pass --column \(column= in Python\)"):
        mf.read_signal(path, fs=12_000)
    with pytest.raises(mf.InputError, match=r"no time column; pass --fs \(fs= in Python\), e\.g\. 12000 or 48000"):
        mf.read_signal(path, column="X097_DE_time")
    sig = mf.read_signal(path, fs=12_000, column="X097_FE_time")
    assert sig.fs == 12_000
    np.testing.assert_array_equal(sig.x, fe)
    with pytest.raises(mf.InputError, match=r"no variable 'BA_time' \(variables: X097_DE_time, X097_FE_time, X097RPM\)"):
        mf.read_signal(path, fs=12_000, column="BA_time")
    with pytest.raises(mf.InputError, match="need at least 64 samples, got 1"):
        mf.read_signal(path, fs=12_000, column="X097RPM")


def test_read_signal_mat_column_by_name_ending(tmp_path):
    for record in ("097", "105"):
        de, fe = cwru_mat(tmp_path / f"{record}.mat", record=record)
        np.testing.assert_array_equal(mf.read_signal(tmp_path / f"{record}.mat", fs=12_000, column="DE_time").x, de)
        np.testing.assert_array_equal(mf.read_signal(tmp_path / f"{record}.mat", fs=12_000, column="fe_TIME").x, fe)

    exact, longer = np.ones(100), np.zeros(100)
    scipy.io.savemat(tmp_path / "exact.mat", {"X097_DE_time": longer, "DE_time": exact})
    np.testing.assert_array_equal(mf.read_signal(tmp_path / "exact.mat", fs=12_000, column="DE_time").x, exact)

    scipy.io.savemat(tmp_path / "99.mat", {"X098_DE_time": exact, "X099_DE_time": longer})
    with pytest.raises(mf.InputError, match=r"'DE_time' ends several variable names \(X098_DE_time, X099_DE_time\); "
                                            r"pass the full name to --column \(column= in Python\)"):
        mf.read_signal(tmp_path / "99.mat", fs=12_000, column="DE_time")

    csv_path = write(tmp_path / "s.csv", "time,X097_DE_time\n" + HALVES)
    with pytest.raises(mf.InputError, match=r"no column 'DE_time' \(columns: time, X097_DE_time\)"):
        mf.read_signal(csv_path, column="DE_time")


def test_read_signal_mat_picks_the_only_vector(tmp_path):
    x = np.sin(np.arange(500) / 10)
    path = tmp_path / "row.mat"
    scipy.io.savemat(path, {"label": "outer race", "fs": np.array([[48_000.0]]), "x": x[None, :],
                            "m": np.zeros((100, 2))})
    np.testing.assert_array_equal(mf.read_signal(path, fs=48_000).x, x)
    with pytest.raises(mf.InputError, match=r"variable 'm' is not a numeric vector \(shape \(100, 2\)\)"):
        mf.read_signal(path, fs=48_000, column="m")


def test_read_signal_mat_unreadable(tmp_path):
    path = tmp_path / "v73.mat"
    head = b"MATLAB 7.3 MAT-file, Platform: MACA64, Created on: Tue Dec 22 10:00:00 2026 HDF5 schema 1.00 ."
    path.write_bytes(head.ljust(116) + bytes(8) + b"\x00\x02IM" + b"\x89HDF\r\n\x1a\n" + bytes(512))
    with pytest.raises(mf.InputError, match=r"MATLAB v7\.3 \(HDF5\) files are not supported.*'-v7'"):
        mf.read_signal(path, fs=12_000)

    damaged = tmp_path / "damaged.mat"
    scipy.io.savemat(damaged, {"x": np.sin(np.arange(5000.0))}, do_compression=True)
    data = bytearray(damaged.read_bytes())
    data[300:340] = b"\xff" * 40
    damaged.write_bytes(bytes(data))
    with pytest.raises(mf.InputError, match="not a readable MATLAB file"):
        mf.read_signal(damaged, fs=12_000)


@pytest.mark.parametrize("fs", [25_600, 51_200])
def test_read_signal_microsecond_stamps(tmp_path, fs):
    path = tmp_path / "us.csv"
    time_csv(path, fs=fs, n=fs, fmt="%.6f")
    assert mf.read_signal(path).fs == pytest.approx(fs, rel=1e-6)
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    del lines[fs // 2]
    with pytest.raises(mf.InputError, match="not uniformly sampled"):
        mf.read_signal(write(tmp_path / "gap.csv", "".join(lines)))


def test_read_signal_fs_overrides_time_column(tmp_path):
    jitter = "".join(f"{i / 100 + (0.003 if i == 50 else 0)},{i}\n" for i in range(100))
    path = write(tmp_path / "jitter.csv", "time,accel\n" + jitter)
    with pytest.raises(mf.InputError, match="not uniformly sampled"):
        mf.read_signal(path)
    assert mf.read_signal(path, fs=100).fs == 100
    assert mf.read_signal(path, fs=100.5).fs == 100.5
    with pytest.raises(mf.InputError, match=r"--fs \(fs= in Python\) must be a number > 0, got 0"):
        mf.read_signal(path, fs=0)
    with pytest.raises(mf.InputError, match=r"--fs 102 \(fs= in Python\) disagrees with the time column: 100 "
                                            r"samples at 102 Hz span 0\.970588 s, but the time column spans "
                                            r"0\.99 s \(100 Hz\)"):
        mf.read_signal(path, fs=102)


@pytest.mark.parametrize(("header", "per_second"), [
    ("Time (s)", 1), ("time [s]", 1), ("Time_s", 1), ("t (s)", 1), ("Time (ms)", 1e3), ("time_us", 1e6),
])
def test_read_signal_time_header_with_unit(tmp_path, header, per_second):
    t, x = sine(12_000)
    text = f"{header},accel (g)\n" + "".join(f"{a * per_second:.9g},{b:.9g}\n" for a, b in zip(t, x))
    assert mf.read_signal(write(tmp_path / "s.csv", text)).fs == pytest.approx(12_000, rel=1e-6)


def test_read_signal_time_header_unit_must_be_a_time_unit(tmp_path):
    _, x = sine(12_000)
    temperature = 40 + np.random.default_rng(3).standard_normal(x.size)
    text = "t_motor,accel\n" + "".join(f"{a:.9g},{b:.9g}\n" for a, b in zip(temperature, x))
    with pytest.raises(mf.InputError, match=r"candidates: t_motor, accel\)"):
        mf.read_signal(write(tmp_path / "s.csv", text), fs=12_000)


def test_read_signal_two_named_columns_time_first(tmp_path):
    t, x = sine(10_000)
    rows = "".join(f"{a:.6f};{b:.6f};\n".replace(".", ",") for a, b in zip(t, x))
    for header in ("Zeit;Beschleunigung;", "Zeitstempel;Beschleunigung;"):
        path = write(tmp_path / "de.csv", header + "\n" + rows)
        assert mf.read_signal(path).fs == pytest.approx(10_000, rel=1e-6)
        np.testing.assert_allclose(mf.read_signal(path, column="Beschleunigung").x, x, atol=1e-6)

    counter = write(tmp_path / "index.csv", "Index;Wert\n" + "".join(f"{i};{b:.6f}\n" for i, b in enumerate(x)))
    with pytest.raises(mf.InputError, match=r"candidates: Index, Wert\)"):
        mf.read_signal(counter)


@pytest.mark.parametrize(("header", "column", "signals"), [
    ("time,accel", "time", "accel"),
    ("time,a,b", "time", "a, b"),
    ("stamp,accel", "stamp", "accel"),
])
def test_read_signal_refuses_the_time_column_as_signal(tmp_path, header, column, signals):
    t, x = sine(10_000)
    signal_count = header.count(",")
    rows = "".join(",".join([f"{a:.6f}"] + [f"{b:.6f}"] * signal_count) + "\n" for a, b in zip(t, x))
    path = write(tmp_path / "s.csv", header + "\n" + rows)
    with pytest.raises(mf.InputError, match=rf"'{column}' is the time column; pass a signal column to --column "
                                            rf"\(column= in Python\): {signals}$"):
        mf.read_signal(path, column=column)


LVM_FILE_HEADER = (
    "LabVIEW Measurement\t\n"
    "Writer_Version\t2\n"
    "Reader_Version\t2\n"
    "Separator\tTab\n"
    "Decimal_Separator\t.\n"
    "Multi_Headings\tNo\n"
    "X_Columns\tOne\n"
    "Time_Pref\tRelative\n"
    "Operator\tlab\n"
    "Date\t2026/12/22\n"
    "Time\t14:03:11.4385270811975080401\n"
    "***End_of_Header***\t\n"
    "\t\n"
)


def lvm_segment(channels: list[str], n: int, dt: float) -> str:
    def each(value: str) -> str:
        return "\t".join([value] * len(channels))

    columns = "\t".join(["X_Value", *channels, "Comment"])
    return (
        f"Channels\t{len(channels)}\t\n"
        f"Samples\t{each(str(n))}\t\n"
        f"Date\t{each('2026/12/22')}\t\n"
        f"Time\t{each('14:03:11.4385270811975080401')}\t\n"
        f"Y_Unit_Label\t{each('Volts')}\t\n"
        f"X_Dimension\t{each('Time')}\t\n"
        f"X0\t{each('0.0000000000000000E+0')}\t\n"
        f"Delta_X\t{each(f'{dt:.6E}')}\t\n"
        "***End_of_Header***\t\n"
        f"{columns}\n"
    )


@pytest.mark.parametrize("row_end", ["\n", "\t\n", "\r\n"])
def test_read_signal_labview_measurement_file(tmp_path, row_end):
    t, x = sine(10_000, n=500)
    rows = "".join(f"{a:.6f}\t{b:.6f}{row_end}" for a, b in zip(t, x))
    path = write(tmp_path / "run.lvm", LVM_FILE_HEADER + lvm_segment(["Untitled"], 500, 1e-4) + rows)
    sig = mf.read_signal(path)
    assert sig.fs == pytest.approx(10_000, rel=1e-6)
    np.testing.assert_allclose(sig.x, x, atol=1e-6)
    assert mf.read_signal(path, column="Untitled", fs=10_000).fs == 10_000


def test_read_signal_labview_measurement_file_channels_and_segments(tmp_path):
    t, x = sine(10_000, n=500)
    rows = "".join(f"{a:.6f}\t{b:.6f}\t{-b:.6f}\n" for a, b in zip(t, x))
    path = write(tmp_path / "two.txt", LVM_FILE_HEADER + lvm_segment(["Untitled", "Untitled 1"], 500, 1e-4) + rows)
    with pytest.raises(mf.InputError, match=r"candidates: Untitled, Untitled 1\)"):
        mf.read_signal(path)
    np.testing.assert_allclose(mf.read_signal(path, column="Untitled 1").x, -x, atol=1e-6)
    with pytest.raises(mf.InputError, match=r"'X_Value' is the time column"):
        mf.read_signal(path, column="X_Value")

    segment = lvm_segment(["Untitled"], 500, 1e-4) + "".join(f"{a:.6f}\t{b:.6f}\n" for a, b in zip(t, x))
    path = write(tmp_path / "segments.lvm", LVM_FILE_HEADER + segment + segment)
    with pytest.raises(mf.InputError, match=r"several segments \(3 header blocks\)"):
        mf.read_signal(path)


@pytest.mark.parametrize(("text", "kwargs", "hint"), [
    ("accel\n" + "".join(f"{i}\n" for i in range(100)), {}, "; pass --fs (fs= in Python)"),
    ("".join(f"{i},{-i}\n" for i in range(100)), {"fs": 100}, "; pass --column (column= in Python)"),
    ("".join(f"{i},{-i}\n" for i in range(100)), {"fs": 100, "column": "a"},
     '--column "column 2" (column="column 2" in Python)'),
    ("time,accel\n" + "".join(f"{i / 100 + (0.003 if i == 50 else 0)},{i}\n" for i in range(100)), {},
     "pass --fs (fs= in Python) to use it instead"),
], ids=["no_time_column", "several_columns", "no_header", "not_uniform"])
def test_read_signal_errors_name_the_option_and_the_keyword(tmp_path, text, kwargs, hint):
    with pytest.raises(mf.InputError) as err:
        mf.read_signal(write(tmp_path / "s.csv", text), **kwargs)
    assert hint in str(err.value)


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
