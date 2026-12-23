"""A4: tolerance-window matching on a synthetic gear spectrum, plus match/band_power edge rules."""

from __future__ import annotations

import math

import numpy as np
import pytest
from conftest import tone

from mechfreq.dsp import Signal, band_power, match, spectrum
from mechfreq.frequencies import FreqLine, Kind
from mechfreq.model import InputError

Z_DRIVER, Z_DRIVEN = 20, 58
FS, SECONDS, NOISE_SD = 5000.0, 8.0, 0.5
REL_TOL = match.__kwdefaults__["rel_tol"]


def mesh_lines(f_in: float, harmonics: int = 3, sidebands: int = 2) -> list[FreqLine]:
    """The lines of one 20/58 mesh driven at f_in, from the formulas, in the order `lines()` documents."""
    f = {"input": f_in, "output": f_in * Z_DRIVER / Z_DRIVEN}
    out: list[FreqLine] = []

    def add(component, kind, h, hz, k=0, modulator=None):
        if hz > 0:
            out.append(FreqLine(component, kind, h, k, modulator, hz, hz / f_in))

    for shaft, hz in f.items():
        for h in range(1, harmonics + 1):
            add(shaft, Kind.SHAFT, h, h * hz)
    gmf = Z_DRIVER * f_in
    for h in range(1, harmonics + 1):
        add("mesh", Kind.GMF, h, h * gmf)
        for shaft, hz in f.items():
            for k in range(1, sidebands + 1):
                for sign in (-1, 1):
                    add("mesh", Kind.GMF, h, h * gmf + sign * k * hz, sign * k, shaft)
    g = math.gcd(Z_DRIVER, Z_DRIVEN)
    add("mesh", Kind.HTF, 1, gmf * g / (Z_DRIVER * Z_DRIVEN))
    if g > 1:
        add("mesh", Kind.APF, 1, gmf / g)
    return out


def gear_signal(seed: int) -> tuple[Signal, float, list[float]]:
    rng = np.random.default_rng(seed)
    f_in = 25.0 + rng.uniform(-0.5, 0.5)
    gmf = Z_DRIVER * f_in
    tones = [(f_in, 1.0), (gmf, 1.0), (gmf - f_in, 0.3), (gmf + f_in, 0.3), (gmf - 2 * f_in, 0.2),
             (gmf + 2 * f_in, 0.2)]
    n = round(FS * SECONDS)
    x = sum(tone(FS, n, f, a, rng.uniform(0, 2 * np.pi)) for f, a in tones)
    x = x + rng.normal(0.0, NOISE_SD, n)
    return Signal(x, FS), f_in, [f for f, _ in tones]


@pytest.mark.parametrize("seed", range(20))
def test_a4_gear_spectrum(seed):
    sig, f_in, tones = gear_signal(seed)
    spec = spectrum(sig)
    lines = mesh_lines(f_in)
    injected = {ln.label for ln in lines if any(abs(ln.hz - f) <= spec.df for f in tones)}
    assert len(injected) == len(tones)
    for ln in lines:
        if ln.label not in injected:
            hw = max(REL_TOL * ln.hz, spec.df)
            assert not any(abs(ln.hz - f) <= hw for f in tones), f"test design: {ln.label} window holds a tone"

    matches = match(spec, lines)

    assert [m.line for m in matches] == lines
    assert {m.line.label for m in matches if m.present} == injected
    for m in matches:
        if m.present:
            assert min(abs(m.found_hz - f) for f in tones) <= spec.df, m.line.label


def test_window_never_narrower_than_one_bin():
    fs, n = 1000.0, 1000
    x = tone(fs, n, 4.0, 1.0) + np.random.default_rng(1).normal(0.0, 0.01, n)
    (m,) = match(spectrum(Signal(x, fs)), [FreqLine("s", Kind.SHAFT, 1, 0, None, 3.0, 1.0)], rel_tol=1e-4)
    assert m.present
    assert m.found_hz == 4.0


def test_skirt_of_neighbour_is_not_a_peak():
    fs, n = 1000.0, 1000
    x = tone(fs, n, 50.5, 1.0) + np.random.default_rng(1).normal(0.0, 1e-4, n)
    spec = spectrum(Signal(x, fs))
    on_skirt = FreqLine("a", Kind.SHAFT, 1, 0, None, 48.0, 1.0)
    on_tone = FreqLine("b", Kind.SHAFT, 1, 0, None, 50.5, 1.0)
    skirt = spec.amplitude[47:51]
    assert np.all(np.diff(skirt) > 0), "test design: bins 47-50 must rise monotonically toward the tone"

    m_skirt, m_tone = match(spec, [on_skirt, on_tone], rel_tol=1e-4)

    assert m_skirt.found_hz == 48.0
    assert m_skirt.snr_db > 40.0
    assert m_skirt.present is False
    assert m_tone.present is True
    assert abs(m_tone.found_hz - 50.5) <= spec.df


def test_unobservable_lines_are_nan():
    fs, n = 1000.0, 1000
    spec = spectrum(Signal(tone(fs, n, 50.0, 1.0) + np.random.default_rng(2).normal(0, 0.1, n), fs))
    below_df = FreqLine("a", Kind.SHAFT, 1, 0, None, 0.5, 1.0)
    seen = FreqLine("b", Kind.SHAFT, 1, 0, None, 50.0, 1.0)
    window_past_fmax = FreqLine("c", Kind.SHAFT, 1, 0, None, spec.fmax - 0.5 * spec.df, 1.0)
    above_fmax = FreqLine("d", Kind.SHAFT, 1, 0, None, 2 * spec.fmax, 1.0)
    lines = [below_df, seen, window_past_fmax, above_fmax]

    matches = match(spec, iter(lines))

    assert [m.line for m in matches] == lines
    for m in (matches[0], matches[2], matches[3]):
        assert math.isnan(m.found_hz) and math.isnan(m.amplitude) and math.isnan(m.snr_db)
        assert m.present is False
    assert matches[1].present and matches[1].found_hz == 50.0

    powers = band_power(spec, lines, width_hz=4.0)
    assert [p.line for p in powers] == lines
    assert math.isnan(powers[3].power)
    assert powers[3].lo_hz == pytest.approx(2 * spec.fmax - 2.0)
    assert powers[1].power == pytest.approx(0.5, rel=0.05)


def test_silent_signal_reports_nothing_present():
    fs, n = 1000.0, 1000
    spec = spectrum(Signal(np.zeros(n), fs))
    matches = match(spec, [FreqLine("s", Kind.SHAFT, h, 0, None, 10.0 * h, h) for h in range(1, 4)])
    assert not any(m.present for m in matches)
    assert all(m.snr_db == -math.inf for m in matches)


@pytest.mark.parametrize("kwargs, fragment", [
    ({"rel_tol": -0.01}, "rel_tol"),
    ({"floor_bins": 0}, "floor_bins"),
    ({"floor_bins": 2.5}, "floor_bins"),
])
def test_bad_match_arguments_raise(kwargs, fragment):
    fs, n = 1000.0, 1000
    spec = spectrum(Signal(tone(fs, n, 50.0, 1.0), fs))
    with pytest.raises(InputError, match=fragment):
        match(spec, [FreqLine("s", Kind.SHAFT, 1, 0, None, 50.0, 1.0)], **kwargs)
