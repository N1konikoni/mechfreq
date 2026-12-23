"""Command line. Parses arguments, calls the library, prints. No logic of its own.

    python -m mechfreq lines SPEC [--rpm R | --hz F] [--harmonics 3] [--sidebands 2] [--csv PATH]
    python -m mechfreq annotate SPEC SIGNAL [--fs FS] [--column NAME] [--rpm R | --hz F]
                     [--harmonics 3] [--sidebands 2] [--envelope] [--band LO HI] [--df DF]
                     [--rel-tol 0.01] [--min-snr-db 18] [--fmax F] [--out PREFIX]

Defaults for --harmonics, --sidebands, --rel-tol and --min-snr-db are read from lines() and match(),
so the command line and the library always agree.

Exit status: 0 on success, 2 on InputError or bad arguments (message on stderr, no traceback),
1 when an output file cannot be written.
"""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Sequence
from pathlib import Path

from .dsp import envelope_spectrum, match, spectrum
from .fileio import load, read_signal, write_csv
from .frequencies import lines
from .model import InputError, Machine
from .plotting import plot

LINES_DEFAULTS = lines.__kwdefaults__
MATCH_DEFAULTS = match.__kwdefaults__


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for `python -m mechfreq` and the `mechfreq` console script."""
    args = _parser().parse_args(argv)
    try:
        return args.func(args)
    except InputError as e:
        print(f"mechfreq: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"mechfreq: {e}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    """Two subcommands. --rpm and --hz are a mutually exclusive group that overrides the spec's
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

    parser = argparse.ArgumentParser(prog="mechfreq", description="Characteristic vibration frequencies "
                                     "of a drive train, checked against a measured spectrum.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_lines = sub.add_parser("lines", parents=[common], help="list the expected lines of a machine")
    p_lines.add_argument("--csv", metavar="PATH", help="also write every line with all fields to PATH")
    p_lines.set_defaults(func=_cmd_lines)

    p_ann = sub.add_parser("annotate", parents=[common],
                           help="match a recorded signal against the expected lines, write PNG and CSV")
    p_ann.add_argument("signal", help="CSV signal: one data column, optional time column")
    p_ann.add_argument("--fs", type=float, help="sample rate in Hz, needed when there is no time column")
    p_ann.add_argument("--column", metavar="NAME", help="data column by header name")
    p_ann.add_argument("--envelope", action="store_true", help="use the envelope spectrum (bearing faults)")
    p_ann.add_argument("--band", type=float, nargs=2, metavar=("LO", "HI"),
                       help="band-pass in Hz before the envelope; needs --envelope")
    p_ann.add_argument("--df", type=float, help="Welch averaging with bins of about DF Hz (default: one periodogram)")
    p_ann.add_argument("--rel-tol", type=float, default=MATCH_DEFAULTS["rel_tol"],
                       help="search window, fraction of the line Hz (default %(default)g)")
    p_ann.add_argument("--min-snr-db", type=float, default=MATCH_DEFAULTS["min_snr_db"],
                       help="presence threshold in dB (default %(default)g)")
    p_ann.add_argument("--fmax", type=float,
                       help="upper x limit of the plot in Hz (default: 10 %% above the highest expected line)")
    p_ann.add_argument("--out", metavar="PREFIX",
                       help="write PREFIX.png and PREFIX.csv (default: SIGNAL without suffix + _matches)")
    p_ann.set_defaults(func=_cmd_annotate)
    return parser


def _cmd_lines(args: argparse.Namespace) -> int:
    """Print `label  hz  order` as an aligned table in lines() order; with --csv also write full rows."""
    ls = lines(_machine(args), harmonics=args.harmonics, sidebands=args.sidebands)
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
    Prints the present lines sorted by SNR and a one-line summary:
    "wrote out/conveyor.png, out/conveyor.csv: 133 lines, 129 observable, 4 present".
    """
    if args.band is not None and not args.envelope:
        raise InputError("--band sets the envelope band-pass; add --envelope")
    m = _machine(args)
    prefix = args.out if args.out is not None else str(Path(args.signal).with_suffix("")) + "_matches"
    png, csv_path = prefix + ".png", prefix + ".csv"
    signal = Path(args.signal).resolve()
    if signal in (Path(png).resolve(), Path(csv_path).resolve()):
        raise InputError(f"--out {prefix} would overwrite the input signal {args.signal}")

    sig = read_signal(args.signal, fs=args.fs, column=args.column)
    if args.envelope:
        spec = envelope_spectrum(sig, band=tuple(args.band) if args.band else None, df=args.df)
    else:
        spec = spectrum(sig, df=args.df)
    ms = match(spec, lines(m, harmonics=args.harmonics, sidebands=args.sidebands),
               rel_tol=args.rel_tol, min_snr_db=args.min_snr_db)

    kind = "envelope spectrum" if args.envelope else "spectrum"
    title = f"{Path(args.signal).name}: {kind}, {m.reference} at {m.rpm:.6g} rpm"
    Path(png).parent.mkdir(parents=True, exist_ok=True)
    fmax = args.fmax if args.fmax is not None else min(spec.fmax, 1.1 * max(x.line.hz for x in ms))
    plot(spec, ms, fmax=fmax, title=title).figure.savefig(png, dpi=150)
    write_csv(csv_path, ms)

    present = sorted((x for x in ms if x.present), key=lambda x: x.snr_db, reverse=True)
    if present:
        w = max(len("label"), *(len(x.line.label) for x in present))
        print(f"{'label':<{w}} {'line_hz':>11} {'found_hz':>11} {'amplitude':>11} {'snr_db':>7}")
        for x in present:
            print(f"{x.line.label:<{w}} {x.line.hz:11.4f} {x.found_hz:11.4f} {x.amplitude:11.4g} {x.snr_db:7.1f}")
    observable = sum(not math.isnan(x.found_hz) for x in ms)
    print(f"wrote {png}, {csv_path}: {len(ms)} lines, {observable} observable, {len(present)} present")
    return 0


def _machine(args: argparse.Namespace) -> Machine:
    """load(args.spec), then .at(rpm=...) or .at(hz=...) when given on the command line."""
    m = load(args.spec)
    if args.rpm is not None or args.hz is not None:
        m = m.at(rpm=args.rpm, hz=args.hz)
    return m
