"""Files in and tables out. The thin shell around model and dsp.

    load(path)          TOML  -> Machine   (tomllib + model.machine)
    read_signal(path)   CSV   -> Signal
    to_rows(items)      FreqLine | Match | BandPower -> list[dict]   (pandas: DataFrame(rows))
    write_csv(path, items)
"""

from __future__ import annotations

import csv
import dataclasses
import os
import tomllib
from collections.abc import Iterable
from pathlib import Path

import numpy as np

from .dsp import BandPower, Match, Signal
from .frequencies import FreqLine, Kind
from .model import InputError, Machine, machine

Row = dict[str, str | int | float | bool | None]
Record = FreqLine | Match | BandPower

TIME_COLUMNS = ("time", "t")
UNIFORM_TOL = 0.01
"""Largest allowed distance of a time stamp from the uniform grid, as a fraction of the sample interval."""
FS_AGREE_TOL = 1e-6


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
    """Read one channel from a CSV file.

    Header row: optional. It is a header when any field is not a number.
    Sample rate: from `fs`, or from a column named `time` or `t` (seconds, case-insensitive):
        fs = (N - 1) / (t[-1] - t[0]), and every t must lie within 1 % of a sample interval
        of the uniform grid t[0] + i / fs. Fitting the whole span keeps fs exact when the
        stamps are rounded; a gap or a jitter shows up as a large deviation.
        Both given and disagreeing by more than 1e-6 relative -> InputError.
        Neither -> InputError("... no time column; pass fs=").
    Data column: `column` by header name; otherwise the only column that is not time.
        Several candidates -> InputError listing them.
    Every error is an InputError whose message starts with the path as given.
    """
    name = os.fspath(path)
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.reader(fh)
            rows = [(reader.line_num, r) for r in reader if any(f.strip() for f in r)]
    except OSError as e:
        raise InputError(f"{name}: {e.strerror or e}") from None
    except (UnicodeDecodeError, csv.Error) as e:
        raise InputError(f"{name}: {e}") from None
    first = rows[0][1] if rows else []
    header = [f.strip() for f in first] if not all(_is_number(f) for f in first) else None
    body = rows[1:] if header is not None else rows
    if not body:
        raise InputError(f"{name}: no data")
    width = len(first)
    values = np.empty((len(body), width))
    for i, (lineno, r) in enumerate(body):
        if len(r) != width:
            raise InputError(f"{name}: line {lineno}: expected {width} fields, got {len(r)}")
        try:
            values[i] = [float(f) for f in r]
        except ValueError:
            bad = next(f for f in r if not _is_number(f))
            raise InputError(f"{name}: line {lineno}: not a number: {bad!r}") from None

    names = header if header is not None else [f"column {i + 1}" for i in range(width)]
    time = next((i for i, h in enumerate(names) if h.lower() in TIME_COLUMNS), None)
    if column is not None:
        if header is None:
            raise InputError(f"{name}: no header row, so column={column!r} cannot select a column")
        if column not in names:
            raise InputError(f"{name}: no column {column!r} (columns: {', '.join(names)})")
        data = names.index(column)
    else:
        candidates = [i for i in range(width) if i != time]
        if len(candidates) != 1:
            listed = ", ".join(names[i] for i in candidates) or "none"
            raise InputError(f"{name}: cannot tell which column is the signal (candidates: {listed}); pass column=")
        data = candidates[0]

    if time is not None:
        fs_t = _fs_from_time(name, values[:, time])
        if fs is not None and abs(fs - fs_t) > FS_AGREE_TOL * fs_t:
            raise InputError(f"{name}: fs={fs:g} disagrees with the time column ({fs_t:.9g} Hz)")
        fs = fs_t
    elif fs is None:
        raise InputError(f"{name}: no time column; pass fs=")

    try:
        return Signal(values[:, data], fs)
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


def _fs_from_time(name: str, t: np.ndarray) -> float:
    span = t[-1] - t[0] if t.size > 1 else 0.0
    if not span > 0:
        raise InputError(f"{name}: time column must increase")
    dt = span / (t.size - 1)
    worst = float(np.max(np.abs(t - (t[0] + np.arange(t.size) * dt))))
    if worst > UNIFORM_TOL * dt:
        raise InputError(f"{name}: time column is not uniformly sampled "
                         f"(a stamp is {worst / dt:.3g} sample intervals off the uniform grid)")
    return 1.0 / dt


def _is_number(field: str) -> bool:
    try:
        float(field)
    except ValueError:
        return False
    return True
