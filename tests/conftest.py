"""Shared test helpers: the example spec, a one-bearing machine and a sine generator."""

from __future__ import annotations

import copy
import os
import tomllib
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")

import numpy as np
import pytest

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "examples"
DATA = Path(__file__).resolve().parent / "data"
SPEC_FILES = ("conveyor.toml", "hust_6205.toml")

with open(EXAMPLES / "conveyor.toml", "rb") as _fh:
    _CONVEYOR = tomllib.load(_fh)


@pytest.fixture
def conveyor_raw() -> dict:
    """The example spec as a plain dict, deep-copied so a test may mutate it."""
    return copy.deepcopy(_CONVEYOR)


def one_bearing(fr_hz: float, **bearing):
    """Single-shaft machine with one bearing named 'brg', built through mechfreq.machine.

    Pass geometry keys (n, d, D, contact_deg) or multiples keys (ftf, bpfo, bpfi, bsf | bdf).
    """
    import mechfreq as mf

    key = "geometry" if "n" in bearing else "multiples"
    return mf.machine({
        "shafts": ["shaft"],
        "reference": {"shaft": "shaft", "hz": fr_hz},
        "bearing": {"brg": {"shaft": "shaft", key: dict(bearing)}},
    })


def tone(fs: float, n: int, f: float, a: float, phase: float = 0.0) -> np.ndarray:
    """a * sin(2 pi f t + phase) sampled at fs for n samples."""
    t = np.arange(n) / fs
    return a * np.sin(2 * np.pi * f * t + phase)
