"""Files in and tables out. The thin shell around model and dsp.

    load(path)          TOML  -> Machine   (tomllib + model.machine)
    read_signal(path)   CSV / TXT table or MATLAB .mat  -> Signal
    to_rows(items)      FreqLine | Match | BandPower -> list[dict]   (pandas: DataFrame(rows))
    write_csv(path, items)
"""

from __future__ import annotations

import codecs
import csv
import dataclasses
import itertools
import os
import re
import string
import tomllib
from collections.abc import Iterable
from pathlib import Path
from typing import BinaryIO

import numpy as np
import scipy.io

from .dsp import MIN_SAMPLES, BandPower, Match, Signal
from .frequencies import FreqLine, Kind
from .model import InputError, Machine, machine

Row = dict[str, str | int | float | bool | None]
Record = FreqLine | Match | BandPower

TIME_HEADER = re.compile(
    r"(?:time|t|zeit|x_value)\s*(?:\((?P<paren>[^)]*)\)|\[(?P<bracket>[^\]]*)\]|_(?P<suffix>\w+))?", re.IGNORECASE)
TIME_UNITS = {"": 1.0, "s": 1.0, "sec": 1.0, "secs": 1.0, "second": 1.0, "seconds": 1.0,
              "ms": 1e-3, "us": 1e-6, "µs": 1e-6, "μs": 1e-6}
"""Seconds per unit of a time column. A header with any other unit ("t_motor", "time (min)") is not time."""
DATA_LINE = re.compile(r'\s*"?[-+]?\.?\d[-+.,;\deE\s"]*')
DIALECT_LINES = 100
"""Data lines read to choose the delimiter and the decimal mark."""
LVM_END = "***End_of_Header***"
"""Closes the file header and the segment header of a LabVIEW Measurement File (.lvm)."""
UNIFORM_TOL = 0.01
"""Largest allowed distance of a time stamp from the uniform grid, as a fraction of the sample interval,
on top of the rounding to the precision the stamps were printed with."""
FS_AGREE_TOL = 0.01
"""Largest relative difference between the time column's span and (N - 1) / fs when fs is given."""


def load(path: str | os.PathLike[str]) -> Machine:
    """Read a TOML machine spec. Every error is an InputError whose message starts with the path as given:

        conveyor.toml: mesh.stage1.driver: unknown shaft 'inptu' (shafts: motor, input, inter, output)
        conveyor.toml: Cannot declare ('mesh', 'stage1') twice (at line 14, column 13)   (tomllib's own message)
    """
    name = os.fspath(path)
    try:
        with open(path, "rb") as fh:
            raw = tomllib.load(fh)
    except OSError as e:
        raise InputError(f"{name}: {e.strerror or e}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise InputError(f"{name}: {e}") from None
    try:
        return machine(raw)
    except InputError as e:
        raise InputError(f"{name}: {e}") from None


def read_signal(path: str | os.PathLike[str], *, fs: float | None = None,
                column: str | None = None) -> Signal:
    """Read one channel from a text table (CSV, TXT) or a MATLAB .mat file.

    Text: UTF-8 (with or without BOM), UTF-16 with BOM, or Windows-1252.
        Delimiter: read off the first lines made only of numbers: tab, else semicolon, else runs of
        spaces between numbers, else comma. With a tab, semicolon or spaces, commas are decimal
        marks ("0,5;1,25") when those lines hold commas and no points.
        Header row: optional. It is a header when any field is not a number. Rows right after it
        with no number at all (units such as "s,g") are skipped. Blank lines and lines holding
        only delimiters are skipped. Double quotes around fields are dropped. One delimiter at the
        end of a line is ignored ("0,1;0,2;"), so a value missing from the middle or end of a row
        still fails the field count.
    LabVIEW Measurement File (.lvm, one segment): everything through the last "***End_of_Header***"
        is skipped, the next line is the header, and a trailing "Comment" column is dropped.
    Sample rate: `fs` when given; the time column must then span (N - 1) / fs within 1 %.
        Otherwise from a column whose header is `time`, `t`, `zeit` or `X_Value` (case-insensitive),
        with an optional unit "(s)", "[ms]" or "_us": a least-squares line through the stamps gives
        fs, and every stamp must lie within 1 % of a sample interval of that line, plus half the
        precision the stamps were printed with (at most a quarter interval, so a missing sample
        still shows). With exactly two columns and no time header, the first is read as time in
        seconds when it is not a sample counter (all whole numbers) and passes these checks.
        Neither -> InputError("... no time column; pass --fs (fs= in Python)").
    Data column: `column` by header name; otherwise the only column that is not time. The time
        column itself is refused. Several candidates -> InputError listing them. Without a header
        the columns are named "column 1", "column 2", ...
    .mat (MATLAB v4 to v7): `column` names the variable, or ends the name of exactly one variable
        (case-insensitive), so "DE_time" picks X097_DE_time; otherwise the only numeric vector with
        at least MIN_SAMPLES values. There is no time, so `fs` is required. v7.3 (HDF5) -> InputError.
    Every error is an InputError whose message starts with the path as given.
    """
    name = os.fspath(path)
    if fs is not None and not fs > 0:
        raise InputError(f"{name}: --fs (fs= in Python) must be a number > 0, got {fs}")
    try:
        with open(path, "rb") as fh:
            if Path(name).suffix.lower() == ".mat":
                x, fs = _read_mat(name, fh, fs, column)
            else:
                x, fs = _read_text(name, fh.read(), fs, column)
    except OSError as e:
        raise InputError(f"{name}: {e.strerror or e}") from None
    try:
        return Signal(x, fs)
    except InputError as e:
        raise InputError(f"{name}: {e}") from None


def to_rows(items: Iterable[Record]) -> list[Row]:
    """Flat dicts, one per record, ready for csv.DictWriter or pandas.DataFrame.

    A nested FreqLine (Match.line, BandPower.line) is spliced in place, so every row starts
    label, component, kind, harmonic, sideband, modulator, hz, order, then the
    record's own fields (found_hz, amplitude, snr_db, present / lo_hz, hi_hz, power).
    Kind is written as its value ("bpfo"). Column order is stable per record type.
    """
    return [_row(it) for it in items]


def write_csv(path: str | os.PathLike[str], items: Iterable[Record]) -> None:
    """to_rows + csv.DictWriter. Creates parent directories. Overwrites, so re-running gives the same file.

    nan is written as `nan`, a missing modulator as an empty field. No records give an empty file.
    """
    rows = to_rows(items)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        if rows:
            writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def _row(record: Record) -> Row:
    row: Row = {}
    for f in dataclasses.fields(record):
        v = getattr(record, f.name)
        if isinstance(v, FreqLine):
            row.update(_row(v))
        else:
            row[f.name] = v.value if isinstance(v, Kind) else v
    return row


def _read_text(name: str, raw: bytes, fs: float | None, column: str | None) -> tuple[np.ndarray, float]:
    text = _decode(name, raw)
    lines = text.splitlines()
    skip = _lvm_data_start(name, text, lines)
    delim, comma = _dialect(lines[skip:])
    if delim is not None:
        lines = ("\n".join(lines) + "\n").replace(delim + "\n", "\n").splitlines()
    junk = string.whitespace + (delim or "")
    filled = (i for i in range(skip, len(lines)) if lines[i].strip(junk))
    top = next(filled, None)
    if top is None:
        raise InputError(f"{name}: no data")
    first = _fields(lines[top], delim)
    if skip and first[-1] == "Comment":
        first.pop()
    header = first if not all(_is_number(f, comma) for f in first) else None
    start = top if header is None else next(
        (i for i in filled if any(_is_number(f, comma) for f in _fields(lines[i], delim))), len(lines))
    body = "\n".join(lines[start:]).replace('"', "")
    if comma:
        body = body.replace(",", ".")
    rows = [line.split(delim) for line in body.splitlines() if line.strip(junk)]
    if not rows:
        raise InputError(f"{name}: no data")
    width = len(first)
    try:
        values = np.array(rows, dtype=float)
    except ValueError:
        values = np.empty((0, 0))
    if values.shape != (len(rows), width):
        raise _bad_line(name, lines[start:], start, delim, comma, width)

    names = header if header is not None else [f"column {i + 1}" for i in range(width)]
    scales = [_time_scale(h) for h in names]
    time = next((i for i, s in enumerate(scales) if s is not None), None)
    if time is None and width == 2 and _reads_as_time(values[:, 0], fs):
        time, scales[0] = 0, 1.0
    if column is not None:
        if column not in names and header is None:
            raise InputError(f'{name}: no header row, so the columns are named "column 1" to "column {width}"; '
                             f'pass e.g. --column "column {width}" (column="column {width}" in Python)')
        if column not in names:
            raise InputError(f"{name}: no column {column!r} (columns: {', '.join(names)})")
        data = names.index(column)
        if data == time:
            signals = ", ".join(n for i, n in enumerate(names) if i != time) or "none"
            raise InputError(f"{name}: {column!r} is the time column; pass a signal column to --column "
                             f"(column= in Python): {signals}")
    else:
        candidates = [i for i in range(width) if i != time]
        if len(candidates) != 1:
            listed = ", ".join(names[i] for i in candidates) or "none"
            example = f', e.g. --column "{names[candidates[-1]]}"' if header is None else ""
            raise InputError(f"{name}: cannot tell which column is the signal (candidates: {listed}); "
                             f"pass --column (column= in Python){example}")
        data = candidates[0]

    if time is not None:
        fs = _rate(name, values[:, time] * scales[time], fs)
    elif fs is None:
        raise InputError(f"{name}: no time column; pass --fs (fs= in Python)")
    return values[:, data], fs


def _decode(name: str, raw: bytes) -> str:
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        text = raw.decode("utf-16", errors="replace")
    else:
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp1252", errors="replace")
    if "\x00" in text:
        raise InputError(f"{name}: not a text file; read_signal reads CSV or TXT tables and MATLAB .mat files")
    return text


def _lvm_data_start(name: str, text: str, lines: list[str]) -> int:
    """Index of the line after the last LVM_END; 0 when there is none."""
    ends = text.count(LVM_END)
    if ends > 2:
        raise InputError(f"{name}: LabVIEW Measurement File with several segments ({ends} header blocks); "
                         "read_signal reads one segment, so save one segment per file")
    start = 0
    for _ in range(ends):
        start = next(i for i in range(start, len(lines)) if LVM_END in lines[i]) + 1
    return start


def _dialect(lines: list[str]) -> tuple[str | None, bool]:
    """(delimiter, decimal comma) from the first lines made only of numbers. None splits on runs of spaces."""
    sample = list(itertools.islice((s for s in lines if DATA_LINE.fullmatch(s)), DIALECT_LINES))
    joined = "\n".join(sample)
    comma = "," in joined and "." not in joined
    for delim in ("\t", ";"):
        if delim in joined:
            return delim, comma
    tokens = sample[0].split() if sample else []
    if len(tokens) > 1 and all(_is_number(f, comma) and "," not in (f[0], f[-1]) for f in tokens):
        return None, comma
    return ",", False


def _fields(line: str, delim: str | None) -> list[str]:
    if delim is None:
        return [f.strip('"') for f in line.split()]
    return [f.strip() for f in next(csv.reader([line], delimiter=delim, skipinitialspace=True))]


def _bad_line(name: str, lines: list[str], start: int, delim: str | None, comma: bool,
              width: int) -> InputError:
    junk = string.whitespace + (delim or "")
    for lineno, line in enumerate(lines, start + 1):
        if not line.strip(junk):
            continue
        fields = line.split(delim)
        if len(fields) != width:
            return InputError(f"{name}: line {lineno}: expected {width} fields, got {len(fields)}")
        bad = next((f for f in fields if not _is_number(f, comma)), None)
        if bad is not None:
            return InputError(f"{name}: line {lineno}: not a number: {bad!r}")
    return InputError(f"{name}: cannot read the numbers")


def _time_scale(header: str) -> float | None:
    m = TIME_HEADER.fullmatch(header.strip())
    if m is None:
        return None
    return TIME_UNITS.get((m["paren"] or m["bracket"] or m["suffix"] or "").strip().lower())


def _reads_as_time(t: np.ndarray, fs: float | None) -> bool:
    """Whether an unnamed column reads as time in seconds: not a sample counter, and _rate accepts it."""
    if np.all(t == np.rint(t)):
        return False
    try:
        _rate("", t, fs)
    except InputError:
        return False
    return True


def _rate(name: str, t: np.ndarray, fs: float | None) -> float:
    span = t[-1] - t[0] if t.size > 1 else 0.0
    if not span > 0:
        raise InputError(f"{name}: time column must increase")
    if fs is not None:
        expected = (t.size - 1) / fs
        if not abs(span - expected) <= FS_AGREE_TOL * expected:
            raise InputError(f"{name}: --fs {fs:g} (fs= in Python) disagrees with the time column: "
                             f"{t.size} samples at {fs:g} Hz span {expected:.6g} s, but the time column "
                             f"spans {span:.6g} s ({(t.size - 1) / span:.6g} Hz)")
        return fs
    i = np.arange(t.size) - (t.size - 1) / 2
    mean = t.mean()
    dt = float(i @ (t - mean) / (i @ i))
    worst = float(np.max(np.abs(t - (mean + i * dt))))
    # A missing or repeated sample leaves stamps about half an interval off the line,
    # so the allowance for rounding stays below a quarter interval.
    if not worst <= UNIFORM_TOL * dt + min(_quantum(t), dt / 2) / 2:
        raise InputError(f"{name}: time column is not uniformly sampled (a stamp is {worst / dt:.3g} sample "
                         "intervals off the uniform grid); if you know the sample rate, pass --fs "
                         "(fs= in Python) to use it instead")
    return 1.0 / dt


def _quantum(t: np.ndarray) -> float:
    """The coarsest power of ten every stamp is a multiple of: the precision the stamps were printed with."""
    for digits in range(10):
        scaled = t * 10.0**digits
        if np.all(np.abs(scaled - np.rint(scaled)) < 1e-3):
            return 10.0**-digits
    return 0.0


def _read_mat(name: str, fh: BinaryIO, fs: float | None, column: str | None) -> tuple[np.ndarray, float]:
    try:
        variables = scipy.io.loadmat(fh)
    except NotImplementedError:
        raise InputError(f"{name}: MATLAB v7.3 (HDF5) files are not supported; in MATLAB, save it again "
                         "with save(file, ..., '-v7') or export a CSV") from None
    except Exception as e:  # a damaged file raises MatReadError, ValueError, zlib.error, IndexError, ...
        raise InputError(f"{name}: not a readable MATLAB file ({e})") from None
    arrays = {k: v for k, v in variables.items() if not k.startswith("__")}
    if column is not None:
        matches = [column] if column in arrays else [k for k in arrays if k.lower().endswith(column.lower())]
        if not matches:
            raise InputError(f"{name}: no variable {column!r} (variables: {', '.join(arrays) or 'none'})")
        if len(matches) > 1:
            raise InputError(f"{name}: {column!r} ends several variable names ({', '.join(matches)}); "
                             "pass the full name to --column (column= in Python)")
        x = arrays[matches[0]]
        if not _is_vector(x):
            raise InputError(f"{name}: variable {matches[0]!r} is not a numeric vector (shape {x.shape})")
    else:
        candidates = [k for k, v in arrays.items() if _is_vector(v) and v.size >= MIN_SAMPLES]
        if not candidates:
            raise InputError(f"{name}: no numeric vector with at least {MIN_SAMPLES} values "
                             f"(variables: {', '.join(arrays) or 'none'})")
        if len(candidates) > 1:
            raise InputError(f"{name}: cannot tell which variable is the signal (candidates: "
                             f"{', '.join(candidates)}); pass --column (column= in Python)")
        x = arrays[candidates[0]]
    if fs is None:
        raise InputError(f"{name}: a .mat file has no time column; pass --fs (fs= in Python), "
                         "e.g. 12000 or 48000 for the CWRU bearing data")
    return x.ravel(), fs


def _is_vector(v: object) -> bool:
    return isinstance(v, np.ndarray) and v.dtype.kind in "iuf" and v.size == max(v.shape, default=1)


def _is_number(field: str, comma: bool = False) -> bool:
    field = field.replace('"', "")
    try:
        float(field.replace(",", ".") if comma else field)
    except ValueError:
        return False
    return True
