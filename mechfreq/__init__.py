"""mechfreq: characteristic vibration frequencies of a drive train, checked against a measured spectrum.

Data flow. Each arrow is one public call; the module that owns it is in parentheses.

    TOML / dict  --load / machine (fileio, model)-->         Machine
    Machine      --lines (frequencies)-->                    tuple[FreqLine]
    CSV / array  --read_signal / Signal (fileio, dsp)-->     Signal
    Signal       --spectrum / envelope_spectrum (dsp)-->     Spectrum
    Spectrum + FreqLines --match / band_power (dsp)-->       tuple[Match] / tuple[BandPower]
    records      --to_rows / write_csv (fileio)-->           list[dict] / CSV
    Spectrum + Matches   --plot (plotting)-->                matplotlib Axes

model and frequencies are pure standard library. dsp needs numpy and scipy. Only plot()
imports matplotlib, and only when called.
"""

from .dsp import BandPower, Match, Signal, Spectrum, band_power, envelope_spectrum, match, spectrum
from .fileio import load, read_signal, to_rows, write_csv
from .frequencies import FreqLine, Kind, band_edges, lines
from .model import BearingMultiples, InputError, Machine, bearing_machine, bearing_multiples, machine
from .plotting import plot

__all__ = [
    "BandPower", "BearingMultiples", "FreqLine", "InputError", "Kind", "Machine", "Match",
    "Signal", "Spectrum", "band_edges", "band_power", "bearing_machine", "bearing_multiples", "envelope_spectrum",
    "lines", "load", "machine", "match", "plot", "read_signal", "spectrum", "to_rows", "write_csv",
]

__version__ = "1.0.0"
