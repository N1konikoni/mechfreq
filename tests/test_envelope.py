"""A5: envelope spectrum of a synthetic outer-race fault, and agreement with MATLAB envspectrum."""

from __future__ import annotations

import csv

import numpy as np
import pytest
from conftest import DATA, tone

from mechfreq.dsp import Signal, envelope_spectrum, match
from mechfreq.frequencies import FreqLine, Kind
from mechfreq.model import InputError

SIGNAL_CSV = DATA / "a5_outer_race.csv"
MATLAB_CSV = DATA / "a5_matlab_peaks.csv"
RPM = 1797.0
N_BALLS, D_BALL, D_PITCH = 9, 0.3126, 1.537
BAND = (2000.0, 4000.0)
R = D_BALL / D_PITCH
BPFO = N_BALLS / 2 * (RPM / 60) * (1 - R)


def bearing_lines(fr: float, harmonics: int = 3, sidebands: int = 2) -> list[FreqLine]:
    """The lines of a 6205 on a shaft at fr, from the formulas (contact angle 0, r = d / D)."""
    out = [FreqLine("shaft", Kind.SHAFT, h, 0, None, h * fr, h) for h in range(1, harmonics + 1)]
    bsf = D_PITCH / (2 * D_BALL) * (1 - R**2)
    out.append(FreqLine("brg", Kind.BSF, 1, 0, None, bsf * fr, bsf))
    multiples = {Kind.FTF: (1 - R) / 2, Kind.BPFO: N_BALLS / 2 * (1 - R), Kind.BPFI: N_BALLS / 2 * (1 + R),
                 Kind.BDF: 2 * bsf}
    for kind, m in multiples.items():
        for h in range(1, harmonics + 1):
            out.append(FreqLine("brg", kind, h, 0, None, h * m * fr, h * m))
            if kind is Kind.BPFI:
                for k in range(1, sidebands + 1):
                    for sign in (-1, 1):
                        order = h * m + sign * k
                        out.append(FreqLine("brg", kind, h, sign * k, "shaft", order * fr, order))
    return out


def a5_signal() -> Signal:
    t, x = np.loadtxt(SIGNAL_CSV, delimiter=",", skiprows=1, unpack=True)
    return Signal(x, (t.size - 1) / (t[-1] - t[0]))


def test_a5_fixture_is_the_specified_record():
    sig = a5_signal()
    assert sig.fs == pytest.approx(12_000.0, rel=1e-9)
    assert sig.x.size == 24_000
    assert BPFO / (RPM / 60) == pytest.approx(3.5848, rel=5e-4)


def test_a5_outer_race_bpfo_and_2x_present():
    sig = a5_signal()
    spec = envelope_spectrum(sig, band=BAND)
    by_label = {m.line.label: m for m in match(spec, bearing_lines(RPM / 60))}

    for k in (1, 2):
        m = by_label[f"brg {k}xBPFO"]
        assert m.present, f"{k}xBPFO snr {m.snr_db:.1f} dB"
        assert abs(m.found_hz - k * BPFO) <= spec.df
    for label in ("shaft 1xSHAFT", "brg 1xFTF", "brg 1xBSF", "brg 1xBPFI", "brg 1xBDF"):
        assert not by_label[label].present, f"{label} snr {by_label[label].snr_db:.1f} dB"


def test_a5_agrees_with_matlab_envspectrum():
    if not MATLAB_CSV.exists():
        pytest.skip(f"{MATLAB_CSV.name} is absent; create it by running tools/a5_envspectrum.m in MATLAB "
                    "(Signal Processing Toolbox)")
    with open(MATLAB_CSV, newline="") as fh:
        rows = {row["name"]: row for row in csv.DictReader(fh)}
    assert set(rows) == {"1xBPFO", "2xBPFO"}
    sig = a5_signal()
    spec = envelope_spectrum(sig, band=BAND)
    one_bin = sig.fs / sig.x.size

    for name, row in rows.items():
        assert int(row["n"]) == sig.x.size
        assert float(row["fs"]) == pytest.approx(sig.fs, rel=1e-9)
        target = int(name.split("x")[0]) * BPFO
        inside = np.abs(spec.hz - target) <= 0.01 * target
        ours = spec.hz[inside][np.argmax(spec.amplitude[inside])]
        assert abs(ours - float(row["hz"])) <= one_bin * (1 + 1e-9), f"{name}: ours {ours} Hz, MATLAB {row['hz']} Hz"


def test_envelope_of_am_tone_is_calibrated():
    fs, n = 12_000.0, 12_000
    t = np.arange(n) / fs
    x = (1 + 0.5 * np.sin(2 * np.pi * 50 * t)) * tone(fs, n, 3000.0, 1.0)
    spec = envelope_spectrum(Signal(x, fs), band=(2500.0, 3500.0))
    assert spec.hz[np.argmax(spec.amplitude)] == 50.0
    assert spec.amplitude[50] == pytest.approx(0.5, rel=0.02)


@pytest.mark.parametrize("band", [(0.0, 100.0), (4000.0, 2000.0), (2000.0, 6000.0)])
def test_band_outside_nyquist_raises(band):
    with pytest.raises(InputError, match=r"0 < lo < hi < fs/2 = 6000 Hz"):
        envelope_spectrum(Signal(tone(12_000.0, 1024, 3000.0, 1.0), 12_000.0), band=band)
