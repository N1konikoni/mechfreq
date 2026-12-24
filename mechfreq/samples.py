"""The recordings that come with the package: what `mechfreq demo` runs and the browser demo offers."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Sample:
    """One recording with its machine file. `options` are arguments of `mechfreq annotate`."""

    name: str
    title: str
    spec: str
    signal: str
    options: tuple[str, ...]
    reading: str


_HUST = ("--envelope", "--band", "1000", "5000", "--harmonics", "5", "--sidebands", "0")

SAMPLES = (
    Sample("outer-race", "Real recording: a 6205 bearing with a crack in the outer race (HUST test rig)",
           "hust_6205.toml", "hust_outer_race.mat", ("--fs", "51200", *_HUST),
           "Five evenly spaced peaks at BPFO and its multiples: the outer race. The third one also fits "
           "2xBPFI, so look at the whole series, not at one peak."),
    Sample("healthy", "Real recording: a healthy 6205 bearing on the same rig",
           "hust_6205.toml", "hust_healthy.mat", ("--fs", "51200", "--rpm", "1495.8", *_HUST),
           "A line is not a fault. This healthy bearing shows BPFI lines too, at about a twentieth of the "
           "amplitude of the cracked one."),
    Sample("conveyor", "Synthetic recording: a conveyor with a belt, two gear stages and three bearings",
           "conveyor.toml", "conveyor_signal.csv", ("--envelope", "--band", "2000", "4000"),
           "1x, 2x and 3x BPFO of the motor bearing stand out: its outer race."),
)

_HERE = Path(__file__).resolve().parent
FOLDER = next((p for p in (_HERE / "examples", _HERE.parent / "examples") if p.is_dir()), _HERE / "examples")
"""mechfreq/examples in an installed package, examples/ next to the package in a clone."""


def copy_to(folder: str | os.PathLike[str]) -> list[Path]:
    """Copy the sample files and their credits into `folder`. A file that is already there stays as it is."""
    out = Path(folder)
    out.mkdir(parents=True, exist_ok=True)
    names = dict.fromkeys(name for s in SAMPLES for name in (s.spec, s.signal))
    copied = []
    for name in (*names, "README.md"):
        target = out / name
        if not target.exists():
            shutil.copyfile(FOLDER / name, target)
            copied.append(target)
    return copied
