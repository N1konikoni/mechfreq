"""A6: amplitude and band-power calibration of mechfreq.dsp.spectrum."""

from __future__ import annotations

import numpy as np
import pytest
from conftest import tone

from mechfreq.dsp import MIN_BAND_ENBW, Signal, band_power, spectrum
from mechfreq.frequencies import FreqLine, Kind
from mechfreq.model import InputError

FS, N, A = 1000.0, 4000, 2.5


def line_at(hz: float) -> FreqLine:
    return FreqLine("s", Kind.SHAFT, 1, 0, None, hz, 1.0)


@pytest.mark.parametrize("df", [None, 1.0], ids=["periodogram", "welch"])
@pytest.mark.parametrize("window", ["hann", "flattop"])
def test_a6_amplitude_bin_centred(window, df):
    spec = spectrum(Signal(tone(FS, N, 50.0, A), FS), df=df, window=window)
    assert spec.amplitude.max() == pytest.approx(A, rel=0.01)
    assert spec.hz[np.argmax(spec.amplitude)] == 50.0


def test_flattop_amplitude_off_bin():
    spec = spectrum(Signal(tone(FS, N, 50.37, A), FS), window="flattop")
    assert spec.amplitude.max() == pytest.approx(A, rel=0.01)


@pytest.mark.parametrize("f", [50.0, 50.37], ids=["bin-centred", "off-bin"])
def test_a6_band_power(f):
    spec = spectrum(Signal(tone(FS, N, f, A), FS))
    (bp,) = band_power(spec, [line_at(f)], width_hz=2.0)
    assert bp.power == pytest.approx(A**2 / 2, rel=0.01)
    assert (bp.lo_hz, bp.hi_hz) == pytest.approx((f - 1.0, f + 1.0))


def test_band_narrower_than_minimum_raises():
    half_bin_off = 50.125
    spec = spectrum(Signal(tone(FS, N, half_bin_off, A), FS))
    minimum = MIN_BAND_ENBW * spec.enbw_hz
    assert minimum == pytest.approx(4 * spec.df)
    with pytest.raises(InputError, match=r"minimum .* \(df = 0\.25 Hz\)"):
        band_power(spec, [line_at(half_bin_off)], width_hz=0.99 * minimum)
    (bp,) = band_power(spec, [line_at(half_bin_off)], width_hz=minimum)
    assert bp.power >= 0.99 * A**2 / 2


@pytest.mark.parametrize("df", [None, 2.0], ids=["periodogram", "welch"])
def test_white_noise_band_power_matches_variance(df):
    x = np.random.default_rng(7).normal(0.0, 1.3, 20_000)
    spec = spectrum(Signal(x, FS), df=df)
    assert spec.psd.sum() * spec.df == pytest.approx(np.var(x), rel=0.02)


def test_welch_df_is_at_most_requested():
    spec = spectrum(Signal(tone(FS, N, 50.0, A), FS), df=0.3)
    assert spec.df <= 0.3
    assert spec.df == pytest.approx(FS / np.ceil(FS / 0.3))


def test_spectrum_arrays_are_read_only():
    spec = spectrum(Signal(tone(FS, N, 50.0, A), FS))
    for arr in (spec.hz, spec.psd, spec.amplitude):
        with pytest.raises(ValueError):
            arr[0] = 1.0


@pytest.mark.parametrize("kwargs, fragment", [
    ({"df": 0.0}, "df must be"),
    ({"df": -1.0}, "df must be"),
    ({"df": FS}, "df must be"),
    ({"window": "no-such-window"}, "window 'no-such-window'"),
])
def test_bad_spectrum_arguments_raise(kwargs, fragment):
    with pytest.raises(InputError, match=fragment):
        spectrum(Signal(tone(FS, N, 50.0, A), FS), **kwargs)
