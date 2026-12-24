"""What the demo page calls. Runs in the browser under Pyodide, and under CPython in build.py and the tests.

The page hands over the arguments of `mechfreq annotate`, and this runs the command's own parser and
analysis, so the page shows the numbers the command prints.
"""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np

from mechfreq import InputError, cli

SPEC = "machine.toml"
MAX_POINTS = 6000
"""Points of the drawn spectrum. A longer one is reduced to the highest value of each group of bins."""


def run(spec_toml: str, signal: str | os.PathLike[str], options: list[str]) -> dict:
    """The analysis of one recording as plain JSON values, or {"error": message}."""
    signal = Path(signal).resolve()
    stderr = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(signal.parent), contextlib.redirect_stderr(stderr):
        spec_file = Path(tmp) / SPEC
        spec_file.write_text(spec_toml, encoding="utf-8")
        try:
            args = cli.parser().parse_args(["annotate", str(spec_file), signal.name, *options])
            return _result(args)
        except InputError as e:
            return {"error": str(e).replace(str(spec_file), SPEC)}
        except SystemExit:  # argparse has printed its usage and the reason
            return {"error": stderr.getvalue().strip().splitlines()[-1]}


def _result(args: argparse.Namespace) -> dict:
    sig, spec, ms = cli.analyse(args, cli.machine_of(args))
    fmax = min(spec.fmax, args.fmax if args.fmax is not None else 1.1 * max(m.line.hz for m in ms))
    amp = spec.amplitude[: int(fmax / spec.df) + 1]
    group = math.ceil(amp.size / MAX_POINTS)
    table = io.StringIO(newline="")
    cli.write_matches(table, ms)
    drawn = np.maximum.reduceat(amp, np.arange(0, amp.size, group))
    return {
        "samples": sig.x.size,
        "fs": sig.fs,
        "fmax": fmax,
        "step_hz": spec.df * group,
        "amplitude": [float(f"{a:.4g}") for a in drawn],
        "peaks": [{"hz": g[0].found_hz, "amplitude": g[0].amplitude, "snr_db": _finite(g[0].snr_db),
                   "line_hz": g[0].line.hz, "labels": [m.line.label for m in g]} for g in cli.strongest_first(ms)],
        "lines": [{"label": m.line.label, "hz": m.line.hz, "found_hz": _finite(m.found_hz),
                   "snr_db": _finite(m.snr_db), "present": m.present} for m in ms],
        "csv": table.getvalue(),
    }


def run_json(spec_toml: str, signal: str, options_json: str) -> str:
    return json.dumps(run(spec_toml, signal, json.loads(options_json)), allow_nan=False)


def _finite(v: float) -> float | None:
    return v if math.isfinite(v) else None
