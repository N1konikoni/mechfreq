"""Run mechfreq on 205 public bearing recordings from three laboratory rigs and count what it gets right.

    python tools/validate_public.py CWRU_DIR HUST_DIR UORED_DIR [--out out/validation_results.csv]

docs/VALIDATION.md says where the recordings come from, what is wrong in them and what came out.
The script writes one CSV row per recording (two for HUST, see below), then builds the printed tables
from that CSV alone. mechfreq itself does not name a part; the naming rule here is this script's.

Rules, fixed before mechfreq was run on any of the recordings:

- Signals go to mechfreq as stored. Nothing is filtered, cut, resampled or left out.
- envelope_spectrum with band 1000 to 5000 Hz on every rig. The band fits below half the lowest
  sample rate (12 kHz) and is not adapted to a rig.
- df is left at its default, one periodogram over the whole record. `annotate` uses the same
  default, and the 18 dB threshold of `match` was established on such spectra.
- lines and match with their default arguments.
- Families: BPFO names the outer race, BPFI the inner race, BDF the balls. A family's score is the
  mean snr_db of its carrier lines at harmonics 1 to 3. The part named is the family with the
  highest score. A part is always named, also when nothing is present.
- A fault line is present when `match` says so. The nine carrier lines count. BPFI sidebands are
  counted separately, because `annotate` prints them too.
- Bearings: a good result (right part named, line of the right part present) counts for a bearing
  when it holds in more than half of its recordings. A bad one (line of another part, fault line
  on a healthy bearing) counts as soon as one recording shows it.
- Control: the same with wrong bearing geometry, 100 random draws per bearing type with a fixed
  seed. A draw is accepted when none of its nine search windows overlaps a window of the true
  geometry.

Added after the first run, whose results were known by then. No rule above changed:

- HUST is judged twice. The first run used common catalogue dimensions. The dataset paper gives bore,
  outside diameter, ball diameter and ball count, which was noticed only afterwards. "HUST, paper
  dimensions" uses those, with the mean of bore and outside diameter as the pitch diameter.
- line_order, the diagnostic behind the last table: where the strongest line within 3 % of the true
  part's 1x line sits, as a multiple of shaft speed.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import time
from collections import defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
from scipy.io import loadmat

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))  # check the mechfreq next to this file, not an installed copy

import mechfreq as mf

BAND = (1000.0, 5000.0)
DRAWS = 100
SEED = 20261224
PART = {mf.Kind.BPFO: "outer", mf.Kind.BPFI: "inner", mf.Kind.BDF: "ball"}
PARTS = tuple(PART.values())
RIGS = ("cwru", "hust", "uored")
TESTS = ("CWRU", "HUST", "HUST, paper dimensions", "UORED")

Geometry = tuple[int, float, float]  # number of balls, ball diameter, pitch diameter
GEOMETRY: dict[str, Geometry] = {
    "cwru-6205": (9, 0.3126, 1.537),  # inches, from the CWRU site
    "cwru-6203": (8, 0.2656, 1.122),
    "uored-6203": (8, 6.77, 28.50),   # mm, from the data paper
    "hust-6204": (8, 7.938, 33.5),    # mm, common catalogue values
    "hust-6205": (9, 7.938, 39.04),
    "hust-6206": (9, 9.525, 46.0),
    "hust-6207": (9, 11.112, 53.5),
    "hust-6208": (9, 11.906, 60.0),
    "hust-paper-6204": (8, 7.6, (20 + 47) / 2),  # mm, from the data paper
    "hust-paper-6205": (9, 7.8, (25 + 52) / 2),
    "hust-paper-6206": (9, 9.0, (30 + 62) / 2),
    "hust-paper-6207": (9, 11.0, (35 + 72) / 2),
    "hust-paper-6208": (9, 12.0, (40 + 80) / 2),
}

CWRU_NORMAL_FS = 48_000.0  # the site gives no rate for 97 to 100; at 48 kHz their shaft lines fit
CWRU_RPM_FIX = {"158.mat": 1797.0, "279.mat": 1772.0}  # the files say 1773 and 1732; the signals do not
UORED_SPEED = Path(__file__).with_name("uored_speed.csv")

CWRU_RPM = (1797.0, 1772.0, 1750.0, 1730.0)  # nominal speed at motor load 0, 1, 2, 3 hp
# Fault size in mils, "@" and the clock position of an outer-race fault; one file per load, 0 where there is none.
CWRU_FILES = {
    "DE": {
        "healthy": {"": (97, 98, 99, 100)},
        "inner": {"007": (105, 106, 107, 108), "014": (169, 170, 171, 172), "021": (209, 210, 211, 212),
                  "028": (3001, 3002, 3003, 3004)},
        "outer": {"007@6": (130, 131, 132, 133), "007@3": (144, 145, 146, 147), "007@12": (156, 158, 159, 160),
                  "014@6": (197, 198, 199, 200), "021@6": (234, 235, 236, 237), "021@3": (246, 247, 248, 249),
                  "021@12": (258, 259, 260, 261)},
        "ball": {"007": (118, 119, 120, 121), "014": (185, 186, 187, 188), "021": (222, 223, 224, 225),
                 "028": (3005, 3006, 3007, 3008)},
    },
    "FE": {
        "healthy": {"": (97, 98, 99, 100)},
        "inner": {"007": (278, 279, 280, 281), "014": (274, 275, 276, 277), "021": (270, 271, 272, 273)},
        "outer": {"007@6": (294, 295, 296, 297), "007@3": (298, 299, 300, 301), "007@12": (302, 305, 306, 307),
                  "014@6": (313, 0, 0, 0), "014@3": (310, 309, 311, 312), "021@6": (315, 0, 0, 0),
                  "021@3": (0, 316, 317, 318)},
        "ball": {"007": (282, 283, 284, 285), "014": (286, 287, 288, 289), "021": (290, 291, 292, 293)},
    },
}


@dataclass(frozen=True, slots=True)
class Recording:
    test: str     # one of TESTS
    rig: str
    file: str
    channel: str  # DE or FE on the CWRU rig, empty elsewhere
    bearing: str  # one physical bearing in one condition
    kind: str     # key of GEOMETRY
    truth: str    # healthy, outer, inner or ball
    rpm: float    # nominal; read() prefers the measured speed


def recordings() -> list[Recording]:
    out = []
    for end, kind in (("DE", "cwru-6205"), ("FE", "cwru-6203")):
        for truth, sizes in CWRU_FILES[end].items():
            for size, numbers in sizes.items():
                # Nothing says whether the outer-race positions of one size are separate bearings: count one.
                bearing = "-".join(filter(None, ("cwru", end, truth, size.split("@")[0])))
                out += [Recording("CWRU", "cwru", f"{n}.mat", end, bearing, kind, truth, rpm)
                        for n, rpm in zip(numbers, CWRU_RPM) if n]
    for test, kind in (("HUST", "hust-620"), ("HUST, paper dimensions", "hust-paper-620")):
        for letter, truth in (("N", "healthy"), ("I", "inner"), ("O", "outer"), ("B", "ball")):
            for size in (4, 5, 6, 7, 8):
                if letter + str(size) != "B4":  # not in the dataset
                    out += [Recording(test, "hust", f"{letter}{size}0{load}.mat", "", f"hust-{letter}{size}",
                                      f"{kind}{size}", truth, 1440.0) for load in (0, 2, 4)]
    for letter, truth, state, numbers in (("H", "healthy", 0, range(1, 21)), ("I", "inner", 2, range(1, 6)),
                                          ("O", "outer", 2, range(6, 11)), ("B", "ball", 2, range(11, 16))):
        out += [Recording("UORED", "uored", f"{letter}_{i}_{state}.mat", "", f"uored-{letter}{i}", "uored-6203",
                          truth, 1750.0) for i in numbers]
    return out


def uored_rpm() -> dict[str, float]:
    with UORED_SPEED.open(encoding="utf-8", newline="") as fh:
        return {row["file"]: float(row["rpm_used"]) for row in csv.DictReader(fh)}


def read(rec: Recording, path: Path) -> tuple[mf.Signal, float]:
    """The signal and the shaft speed in Hz, with the corrections listed in docs/VALIDATION.md."""
    mat = loadmat(path)
    stem = path.stem
    if rec.rig == "hust":
        return mf.Signal(mat["data"].ravel(), 51_200.0), float(mat["fs"].item())  # "fs" is the shaft speed
    if rec.rig == "uored":
        return mf.Signal(mat[stem][:, 0], 42_000.0), uored_rpm()[rec.file] / 60
    name = f"X{int(stem):03d}_{rec.channel}_time"  # 99.mat also holds recording 98
    if name not in mat:  # 3001 to 3008 carry other numbers inside
        (name,) = (k for k in mat if re.fullmatch(rf"X\d+_{rec.channel}_time", k))
    stated = mat.get(f"X{int(stem):03d}RPM")
    rpm = CWRU_RPM_FIX.get(rec.file, rec.rpm if stated is None else float(stated.item()))
    return mf.Signal(mat[name].ravel(), CWRU_NORMAL_FS if rec.truth == "healthy" else 12_000.0), rpm / 60


def fault_orders(geometry: Geometry) -> np.ndarray:
    """The nine carrier lines as multiples of shaft speed."""
    m = mf.bearing_multiples(*geometry)
    return np.outer((m.bpfo, m.bpfi, m.bdf), (1, 2, 3)).ravel()


def true_order(kind: str, part: str) -> float:
    """The 1x fault line of one part as a multiple of shaft speed."""
    return float(fault_orders(GEOMETRY[kind])[3 * PARTS.index(part)])


def wrong_geometries(true: Geometry, rng: np.random.Generator, count: int) -> list[Geometry]:
    """Random geometries (6 to 12 balls, d/D 0.15 to 0.35) whose +-1 % windows miss every true one."""
    right = fault_orders(true)[:, None]
    out: list[Geometry] = []
    while len(out) < count:
        candidate = (int(rng.integers(6, 13)), float(rng.uniform(0.15, 0.35)), 1.0)
        wrong = fault_orders(candidate)
        if np.all(np.abs(right - wrong) > 0.01 * (right + wrong)):
            out.append(candidate)
    return out


def controls() -> dict[str, list[Geometry]]:
    return {kind: wrong_geometries(true, np.random.default_rng([SEED, i]), DRAWS)
            for i, (kind, true) in enumerate(GEOMETRY.items())}


@dataclass(frozen=True, slots=True)
class Score:
    db: dict[str, float]     # mean snr_db of the three carriers, per part
    present: dict[str, int]  # carriers present, 0 to 3, per part
    sidebands: int           # BPFI sidebands present

    @property
    def named(self) -> str:
        return max(self.db, key=self.db.__getitem__)


def score(matches: Iterable[mf.Match]) -> Score:
    faults = [m for m in matches if m.line.kind in PART]
    carriers = {part: [m for m in faults if PART[m.line.kind] == part and m.line.sideband == 0] for part in PARTS}
    return Score({part: float(np.mean([m.snr_db for m in ms])) for part, ms in carriers.items()},
                 {part: sum(m.present for m in ms) for part, ms in carriers.items()},
                 sum(m.present for m in faults if m.line.sideband != 0))


def judge(spec: mf.Spectrum, shaft_hz: float, geometries: list[Geometry]) -> list[Score]:
    """One Score per geometry."""
    lines = [mf.lines(mf.bearing_machine(*g, hz=shaft_hz)) for g in geometries]
    matches = iter(mf.match(spec, [line for one in lines for line in one]))
    return [score([next(matches) for _ in one]) for one in lines]


def line_order(spec: mf.Spectrum, shaft_hz: float, order: float) -> float | str:
    """Where the strongest line within 3 % of `order` sits, as a multiple of shaft speed; "" without one."""
    line = mf.FreqLine("bearing", mf.Kind.BPFO, 1, 0, None, order * shaft_hz, order)
    (m,) = mf.match(spec, [line], rel_tol=0.03)
    return round(m.found_hz / shaft_hz, 3) if m.present else ""


def evaluate(wrong: dict[str, list[Geometry]], job: tuple[Recording, Path]) -> dict[str, object]:
    rec, path = job
    sig, shaft_hz = read(rec, path)
    spec = mf.envelope_spectrum(sig, band=BAND)
    right, *others = judge(spec, shaft_hz, [GEOMETRY[rec.kind], *wrong[rec.kind]])
    return {
        "test": rec.test, "rig": rec.rig, "file": rec.file, "channel": rec.channel, "bearing": rec.bearing,
        "bearing_type": rec.kind, "truth": rec.truth, "rpm": round(shaft_hz * 60, 1), "fs_hz": round(sig.fs),
        "seconds": round(sig.x.size / sig.fs, 2),
        **{f"{part}_db": round(right.db[part], 2) for part in PARTS}, "named": right.named,
        **{f"{part}_present": right.present[part] for part in PARTS}, "inner_sidebands_present": right.sidebands,
        "line_order": "" if rec.truth == "healthy" else line_order(spec, shaft_hz, true_order(rec.kind, rec.truth)),
        # One character per draw: first letter of the part named, and 1 when any carrier is present.
        "wrong_named": "".join(s.named[0] for s in others),
        "wrong_present": "".join(str(int(any(s.present.values()))) for s in others),
    }


Row = dict[str, str]
Test = Callable[[Row], bool]


def named_right(r: Row) -> bool:
    return r["named"] == r["truth"]


def right_present(r: Row) -> bool:
    return int(r[f"{r['truth']}_present"]) > 0


def other_present(r: Row) -> bool:
    return any(int(r[f"{part}_present"]) for part in PARTS if part != r["truth"])


def other_or_sideband_present(r: Row) -> bool:
    return other_present(r) or int(r["inner_sidebands_present"]) > 0


def most(flags: list[bool]) -> bool:
    return 2 * sum(flags) > len(flags)


def tally(rows: list[Row], test: Test, per_bearing: Callable[[list[bool]], bool]) -> tuple[int, int, int, int]:
    """Recordings that pass, recordings, bearings that pass, bearings."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["bearing"]].append(test(r))
    flags = [f for g in groups.values() for f in g]
    return sum(flags), len(flags), sum(per_bearing(g) for g in groups.values()), len(groups)


def cells(rows: list[Row], test: Test, per_bearing: Callable[[list[bool]], bool]) -> str:
    a, n, b, m = tally(rows, test, per_bearing)
    return f"{a}/{n} | {b}/{m}"


def control_cells(rows: list[Row], test: Callable[[int, Row], bool],
                  per_bearing: Callable[[list[bool]], bool]) -> tuple[str, np.ndarray]:
    """Mean and range over the draws, in percent of recordings and of bearings; and passes per draw."""
    draws = np.array([tally(rows, partial(test, i), per_bearing) for i in range(len(rows[0]["wrong_named"]))])
    text = []
    for hit, total in ((0, 1), (2, 3)):
        hits, n = draws[:, hit], draws[0, total]
        mean, low, high = 100 * hits.sum() / (n * hits.size), 100 * hits.min() / n, 100 * hits.max() / n
        text.append(f"{mean:.0f} % ({low:.0f} to {high:.0f})")
    return " | ".join(text), draws[:, 0]


def offsets(rows: list[Row]) -> str:
    """Table cells: lines found within 3 %, those on a shaft multiple, and the offsets in percent of the rest."""
    found = [(float(r["line_order"]), true_order(r["bearing_type"], r["truth"])) for r in rows if r["line_order"]]
    off = np.array([100 * (at / expected - 1) for at, expected in found if abs(at - round(at)) > 0.005 * at])
    spread = f"{np.median(off):+.1f} % ({off.min():+.1f} to {off.max():+.1f})" if off.size else ""
    return (f"{len(found)}/{len(rows)} | {len(found) - off.size} | {spread} | "
            f"{np.count_nonzero(np.abs(off) > 1)}/{off.size}")


def tables(rows: list[Row]) -> str:
    """The four result tables as Markdown, from the CSV rows."""
    def wrong_right(i: int, r: Row) -> bool:
        return r["wrong_named"][i] == r["truth"][0]

    def wrong_any(i: int, r: Row) -> bool:
        return r["wrong_present"][i] == "1"

    part = ["Part named, faulty recordings", "",
            "| Rig | True part | Recordings right | Bearings right | Wrong geometry, recordings | "
            "Wrong geometry, bearings | Draws at least as good |", "|---|---|---|---|---|---|---|"]
    faulty = ["Lines reported present, faulty recordings", "",
              "| Rig | True part | Right part, recordings | Right part, bearings | Another part, recordings | "
              "Another part, bearings | Any line, wrong geometry, recordings |", "|---|---|---|---|---|---|---|"]
    healthy = ["Fault lines reported present, healthy recordings", "",
               "| Rig | Recordings | Bearings | With sidebands, recordings | With sidebands, bearings | "
               "Wrong geometry, recordings | Wrong geometry, bearings |", "|---|---|---|---|---|---|---|"]
    place = ["Where the 1x line of the faulty part sits, against the computed frequency", "",
             "| Rig | True part | Recordings with a line within 3 % | On a shaft multiple | "
             "Offset of the others, median and range | Beyond 1 % |", "|---|---|---|---|---|---|"]
    for name in TESTS:
        mine = [r for r in rows if r["test"] == name]
        for truth in (*PARTS, "all"):
            some = [r for r in mine if r["truth"] == truth or truth == "all" and r["truth"] != "healthy"]
            text, draws = control_cells(some, wrong_right, most)
            good = np.count_nonzero(draws >= tally(some, named_right, most)[0])
            part.append(f"| {name} | {truth} | {cells(some, named_right, most)} | {text} | "
                        f"{good} of {draws.size} |")
            text, _ = control_cells(some, wrong_any, any)
            faulty.append(f"| {name} | {truth} | {cells(some, right_present, most)} | "
                          f"{cells(some, other_present, any)} | {text.split(' | ')[0]} |")
            if truth != "all":
                place.append(f"| {name} | {truth} | {offsets(some)} |")
        some = [r for r in mine if r["truth"] == "healthy"]
        healthy.append(f"| {name} | {cells(some, other_present, any)} | "
                       f"{cells(some, other_or_sideband_present, any)} | {control_cells(some, wrong_any, any)[0]} |")
    return "\n".join([*part, "", *faulty, "", *healthy, "", *place])


def read_rows(path: Path) -> list[Row]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def find(recs: list[Recording], folders: dict[str, Path]) -> list[tuple[Recording, Path]]:
    """Pair every recording with its file, anywhere below the rig's folder. Exits naming what is missing."""
    paths = {(rig, p.name): p for rig, folder in folders.items() for p in folder.rglob("*.mat")}
    complaints = []
    for rig, folder in folders.items():
        missing = sorted({r.file for r in recs if r.rig == rig and (rig, r.file) not in paths})
        if missing:
            complaints.append(f"{folder}: {len(missing)} {rig.upper()} files missing: {' '.join(missing)}")
    if complaints:
        sys.exit("\n".join(complaints))
    return [(r, paths[r.rig, r.file]) for r in recs]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Run mechfreq on the CWRU, HUST and UORED bearing recordings.")
    for rig in RIGS:
        ap.add_argument(rig, type=Path, metavar=f"{rig.upper()}_DIR", help=f"folder with the {rig.upper()} .mat files")
    ap.add_argument("--out", type=Path, default=Path("out/validation_results.csv"), help="CSV to write (%(default)s)")
    ap.add_argument("--jobs", type=int, help="worker processes (default: one per CPU)")
    args = ap.parse_args(argv)
    start = time.perf_counter()
    jobs = find(recordings(), {rig: getattr(args, rig) for rig in RIGS})
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(partial(evaluate, controls()), jobs, chunksize=4))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(results[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(tables(read_rows(args.out)))
    print(f"\nmechfreq {mf.__version__}, {len(results)} rows, {time.perf_counter() - start:.0f} s, "
          f"rows in {args.out}")


if __name__ == "__main__":
    main()
