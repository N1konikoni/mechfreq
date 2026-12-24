"""Command line. Parses arguments, calls the library, prints. Its one piece of logic is how annotate
reports lines that share a peak (see write_matches). The browser demo (demo/app.py) runs on the same
parser(), analyse(), strongest_first() and write_matches(), so both give the same numbers.

    python -m mechfreq --version

    python -m mechfreq demo [FOLDER]
    python -m mechfreq lines SPEC [--rpm R | --hz F] [--harmonics 3] [--sidebands 2] [--csv PATH]
    python -m mechfreq annotate SPEC SIGNAL [--fs FS] [--column NAME] [--rpm R | --hz F]
                     [--harmonics 3] [--sidebands 2] [--envelope] [--band LO HI] [--df DF]
                     [--window hann] [--rel-tol 0.01] [--min-snr-db 18] [--fmax F] [--log] [--out PREFIX]

Defaults for --harmonics, --sidebands, --window, --rel-tol and --min-snr-db are read from lines(),
spectrum() and match(), so the command line and the library always agree.

Exit status: 0 on success, 2 on InputError or bad arguments (message on stderr, no traceback),
1 when an output file cannot be written.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import shlex
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import TextIO

from . import __version__, samples
from .dsp import Match, Signal, Spectrum, envelope_spectrum, match, spectrum
from .fileio import load, read_signal, to_rows, write_csv
from .frequencies import lines
from .model import InputError, Machine
from .plotting import peaks, plot

LINES_DEFAULTS = lines.__kwdefaults__
MATCH_DEFAULTS = match.__kwdefaults__
SPECTRUM_DEFAULTS = spectrum.__kwdefaults__
SIGNAL_FILES = """\
input files:
  SIGNAL is CSV, TSV or space-separated text, with or without a header row.
  The sample rate comes from a time column named time or t, units allowed
  ("Time (s)", "time_s"), or from --fs.
  With several data columns, pick the channel with --column NAME.
  MATLAB .mat files need --fs and usually --column (the variable name)."""


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for `python -m mechfreq` and the `mechfreq` console script."""
    args = parser().parse_args(argv)
    try:
        return args.func(args)
    except InputError as e:
        print(f"mechfreq: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"mechfreq: {e}", file=sys.stderr)
        return 1


def parser() -> argparse.ArgumentParser:
    """Three subcommands. --rpm and --hz are a mutually exclusive group that overrides the spec's
    reference speed via Machine.at(). --band without --envelope is an InputError."""
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("spec", help="machine description, TOML (see examples/conveyor.toml)")
    speed = common.add_mutually_exclusive_group()
    speed.add_argument("--rpm", type=float, help="reference shaft speed in rpm, overrides the spec")
    speed.add_argument("--hz", type=float, help="reference shaft speed in Hz, overrides the spec")
    common.add_argument("--harmonics", type=int, default=LINES_DEFAULTS["harmonics"], metavar="H",
                        help="harmonics 1..H (default %(default)s)")
    common.add_argument("--sidebands", type=int, default=LINES_DEFAULTS["sidebands"], metavar="K",
                        help="sidebands +-1..K (default %(default)s)")

    top = argparse.ArgumentParser(prog="mechfreq", description="Characteristic vibration frequencies "
                                  "of a drive train, checked against a measured spectrum.")
    top.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = top.add_subparsers(dest="command", required=True)

    p_demo = sub.add_parser("demo", help="run on the recordings that come with mechfreq")
    p_demo.add_argument("folder", nargs="?", default="mechfreq-demo", metavar="FOLDER",
                        help="where to put the recordings, plots and tables (default %(default)s)")
    p_demo.set_defaults(func=_cmd_demo)

    p_lines = sub.add_parser("lines", parents=[common], help="list the expected lines of a machine")
    p_lines.add_argument("--csv", metavar="PATH", help="also write every line with all fields to PATH")
    p_lines.set_defaults(func=_cmd_lines)

    p_ann = sub.add_parser("annotate", parents=[common], epilog=SIGNAL_FILES,
                           formatter_class=argparse.RawDescriptionHelpFormatter,
                           help="match a recorded signal against the expected lines, write PNG and CSV")
    p_ann.add_argument("signal", help="recorded signal file (see input files below)")
    p_ann.add_argument("--fs", type=float, help="sample rate in Hz; needed when there is no time column and for "
                       ".mat files, and used instead of the time column when given")
    p_ann.add_argument("--column", metavar="NAME",
                       help="channel to read: column header, or variable name in a .mat file")
    p_ann.add_argument("--envelope", action="store_true", help="use the envelope spectrum (bearing faults)")
    p_ann.add_argument("--band", type=float, nargs=2, metavar=("LO", "HI"),
                       help="band-pass in Hz before the envelope; needs --envelope")
    p_ann.add_argument("--df", type=float, help="Welch averaging with bins of about DF Hz (default: one periodogram)")
    p_ann.add_argument("--window", metavar="NAME", default=SPECTRUM_DEFAULTS["window"],
                       help="analysis window (default %(default)s); flattop gives accurate peak amplitudes "
                       "between bins, hann gives finer resolution")
    p_ann.add_argument("--rel-tol", type=float, default=MATCH_DEFAULTS["rel_tol"],
                       help="search window, fraction of the line Hz (default %(default)g)")
    p_ann.add_argument("--min-snr-db", type=float, default=MATCH_DEFAULTS["min_snr_db"],
                       help="presence threshold in dB (default %(default)g)")
    p_ann.add_argument("--fmax", type=float,
                       help="upper x limit of the plot in Hz (default: 10 %% above the highest expected line)")
    p_ann.add_argument("--log", action="store_true", help="logarithmic amplitude axis, so weak lines stay visible")
    p_ann.add_argument("--out", metavar="PREFIX",
                       help="write PREFIX.png and PREFIX.csv (default: SIGNAL without suffix + _matches)")
    p_ann.set_defaults(func=_cmd_annotate)
    return top


def _cmd_demo(args: argparse.Namespace) -> int:
    """Copy the sample recordings to FOLDER and run `annotate` on each, printing the command it runs,
    so the next step for the reader is to repeat that command with a file of their own."""
    folder = Path(args.folder)
    samples.copy_to(folder)
    quote = subprocess.list2cmdline if os.name == "nt" else shlex.join
    for s in samples.SAMPLES:
        argv = ["annotate", (folder / s.spec).as_posix(), (folder / s.signal).as_posix(), *s.options]
        print(f"{s.title}\n$ mechfreq {quote(argv)}")
        status = main(argv)
        if status:
            return status
        print(f"-> {s.reading}\n")
    print(f"Open the PNG files in {folder}. To use your own recording, copy one of the commands above and "
          "change the two files and --fs.")
    return 0


def _cmd_lines(args: argparse.Namespace) -> int:
    """Print `label  hz  order` as an aligned table in lines() order; with --csv also write full rows."""
    ls = lines(machine_of(args), harmonics=args.harmonics, sidebands=args.sidebands)
    w = max(len("label"), *(len(x.label) for x in ls))
    print(f"{'label':<{w}} {'hz':>12} {'order':>10}")
    for x in ls:
        print(f"{x.label:<{w}} {x.hz:12.4f} {x.order:10.4f}")
    if args.csv:
        write_csv(args.csv, ls)
    return 0


def _cmd_annotate(args: argparse.Namespace) -> int:
    """Spectrum (or envelope spectrum) of SIGNAL, matched against the spec's lines.

    Writes PREFIX.png and PREFIX.csv, where PREFIX defaults to SIGNAL's path minus its suffix
    plus "_matches" (never the input file itself). The CSV has one row per expected line;
    lines the spectrum cannot observe have nan in found_hz, amplitude and snr_db.

    Lines that find the same bin share one peak (plotting.peaks). The console prints one row per
    peak, sorted by SNR, labelled with the line nearest the peak; the others go in the `also`
    column, so a far line never reads as a finding of its own. The CSV adds peak_rank (1 for the
    nearest present line on its bin, 2, 3, ... for farther ones, empty when not present) and
    same_peak_as (the rank-1 label when peak_rank > 1). A one-line summary closes:
    "wrote out/conveyor.png, out/conveyor.csv: 133 lines, 129 observable, 6 present, 4 distinct peaks".
    """
    m = machine_of(args)
    prefix = args.out if args.out is not None else str(Path(args.signal).with_suffix("")) + "_matches"
    png, csv_path = prefix + ".png", prefix + ".csv"
    signal = Path(args.signal).resolve()
    if signal in (Path(png).resolve(), Path(csv_path).resolve()):
        raise InputError(f"--out {prefix} would overwrite the input signal {args.signal}")

    sig, spec, ms = analyse(args, m)
    source = "--fs" if args.fs is not None else "the time column"
    print(f"read {sig.x.size} samples at {sig.fs:.6g} Hz (from {source}), {sig.x.size / sig.fs:.6g} s")
    kind = "spectrum"
    if args.envelope:
        kind = "envelope spectrum" + (f" {args.band[0]:g}-{args.band[1]:g} Hz" if args.band else "")
    title = f"{Path(args.signal).name}: {kind}, {args.window} window, {m.reference} at {m.rpm:.6g} rpm"
    Path(png).parent.mkdir(parents=True, exist_ok=True)
    fmax = args.fmax if args.fmax is not None else min(spec.fmax, 1.1 * max(x.line.hz for x in ms))
    plot(spec, ms, fmax=fmax, title=title, logy=args.log).figure.savefig(png, dpi=150)

    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        write_matches(fh, ms)

    groups = strongest_first(ms)
    if groups:
        w = max(len("label"), *(len(group[0].line.label) for group in groups))
        print(f"{'label':<{w}} {'line_hz':>11} {'found_hz':>11} {'amplitude':>11} {'snr_db':>7}  also")
        for x, *also in groups:
            print(f"{x.line.label:<{w}} {x.line.hz:11.4f} {x.found_hz:11.4f} {x.amplitude:11.4g} {x.snr_db:7.1f}  "
                  f"{', '.join(o.line.label for o in also)}".rstrip())
    observable = sum(not math.isnan(x.found_hz) for x in ms)
    present = sum(x.present for x in ms)
    print(f"wrote {png}, {csv_path}: {len(ms)} lines, {observable} observable, {present} present, "
          f"{len(groups)} distinct peaks")
    return 0


def analyse(args: argparse.Namespace, m: Machine) -> tuple[Signal, Spectrum, tuple[Match, ...]]:
    """Read the signal, compute the spectrum the arguments ask for and match the lines of `m`."""
    if args.band is not None and not args.envelope:
        raise InputError("--band sets the envelope band-pass; add --envelope")
    sig = read_signal(args.signal, fs=args.fs, column=args.column)
    if args.envelope:
        spec = envelope_spectrum(sig, band=tuple(args.band) if args.band else None, df=args.df,
                                 window=args.window)
    else:
        spec = spectrum(sig, df=args.df, window=args.window)
    return sig, spec, match(spec, lines(m, harmonics=args.harmonics, sidebands=args.sidebands),
                            rel_tol=args.rel_tol, min_snr_db=args.min_snr_db)


def write_matches(fh: TextIO, ms: Sequence[Match]) -> None:
    """The rows of to_rows as CSV, plus peak_rank (1 for the nearest present line on its peak, 2, 3, ...
    for farther ones, empty when not present) and same_peak_as (the rank-1 label when peak_rank > 1)."""
    rank = {x: (i, group[0].line.label if i > 1 else None) for group in peaks(ms) for i, x in enumerate(group, 1)}
    rows = to_rows(ms)
    for row, x in zip(rows, ms):
        row["peak_rank"], row["same_peak_as"] = rank.get(x, (None, None))
    writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)


def strongest_first(ms: Sequence[Match]) -> list[list[Match]]:
    """The peaks() of the matches, highest SNR first."""
    return sorted(peaks(ms), key=lambda group: group[0].snr_db, reverse=True)


def machine_of(args: argparse.Namespace) -> Machine:
    """load(args.spec), then .at(rpm=...) or .at(hz=...) when given on the command line."""
    m = load(args.spec)
    if args.rpm is not None or args.hz is not None:
        m = m.at(rpm=args.rpm, hz=args.hz)
    return m
