"""Signal processing: Signal -> Spectrum -> Match / BandPower. numpy and scipy only.

Knows nothing about machines; it consumes FreqLine records. One normalization is
stored (one-sided PSD); amplitude and band power are derived from it, so the
window corrections live in exactly two short formulas:

    amplitude_k = sqrt(2 * psd_k * enbw_hz)     # sine of amplitude A peaks at A (bin-centred)
    band power  = sum(psd_k for k in band) * df  # sine of amplitude A gives A^2 / 2

where enbw_hz = fs * sum(w^2) / sum(w)^2 is the window's equivalent noise bandwidth.
The first identity holds because a one-sided density is psd_k = 2|X_k|^2 / (fs sum(w^2))
and the coherent-gain-corrected amplitude is 2|X_k| / sum(w). DC and Nyquist bins are
not corrected (inputs are mean-removed; matching never searches bin 0).
"""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import scipy.signal
from numpy.typing import NDArray

from .frequencies import FreqLine, band_edges
from .model import InputError

MIN_SAMPLES = 64
MIN_BAND_ENBW = 8 / 3
"""Minimum band width in units of the window's equivalent noise bandwidth: 4 bins for Hann."""

_BIN_EPS = 1e-9
"""Relative slack for float edges, so a window edge or band width that lands exactly on a bin is kept."""


@dataclass(frozen=True, slots=True)
class Signal:
    """A uniformly sampled 1-channel record. The boundary for user arrays.

    __post_init__ converts x to a read-only float64 copy and checks: 1-D, at least
    MIN_SAMPLES samples, all finite, fs finite and > 0. InputError otherwise.
    Data scientists build it directly: `Signal(x, fs=12_000)`.
    """

    x: NDArray[np.float64]
    fs: float

    def __post_init__(self) -> None:
        try:
            a = np.array(self.x, dtype=float, copy=True)
            fs = float(self.fs)
        except (TypeError, ValueError) as e:
            raise InputError(f"signal: {e}") from None
        if a.ndim != 1:
            raise InputError(f"signal: expected a 1-D array, got shape {a.shape}")
        if a.size < MIN_SAMPLES:
            raise InputError(f"signal: need at least {MIN_SAMPLES} samples, got {a.size}")
        if not np.all(np.isfinite(a)):
            raise InputError("signal: contains NaN or infinite samples")
        if not (np.isfinite(fs) and fs > 0):
            raise InputError(f"signal: fs must be a finite number > 0, got {self.fs}")
        object.__setattr__(self, "x", _readonly(a))
        object.__setattr__(self, "fs", fs)


@dataclass(frozen=True, slots=True)
class Spectrum:
    """A one-sided spectrum. Produced only by `spectrum()` and `envelope_spectrum()`.

    hz       bin centres 0, df, 2 df, ..., read-only
    psd      one-sided power spectral density, signal units^2 / Hz, read-only, same length
    enbw_hz  equivalent noise bandwidth of the analysis window in Hz
    """

    hz: NDArray[np.float64]
    psd: NDArray[np.float64]
    enbw_hz: float

    @property
    def df(self) -> float:
        return float(self.hz[1] - self.hz[0])

    @property
    def fmax(self) -> float:
        return float(self.hz[-1])

    @property
    def amplitude(self) -> NDArray[np.float64]:
        """Peak amplitude per bin: sqrt(2 * psd * enbw_hz)."""
        return _readonly(np.sqrt(2.0 * self.psd * self.enbw_hz))


def spectrum(sig: Signal, *, df: float | None = None, window: str = "hann") -> Spectrum:
    """Single-sided spectrum of `sig`.

    df=None   one periodogram over the whole record: finest resolution, df = fs / N.
              Same bins as MATLAB `fft` / `envspectrum` on the same record (A5 relies on it).
    df=0.5    Welch averaging with segments of ceil(fs / df) samples, 50 % overlap.
              Coarser bins, much steadier noise floor. Actual df = fs / nperseg <= requested,
              or fs / N when the record is shorter than one segment.
    window    any scipy.signal.get_window name; "hann" by default, "flattop" for
              amplitude accuracy off-bin.
    """
    if df is not None and not 0 < df <= sig.fs / MIN_SAMPLES:
        raise InputError(f"df must be in (0, fs/{MIN_SAMPLES} = {sig.fs / MIN_SAMPLES:g}] Hz, got {df}")
    n = sig.x.size
    nperseg = n if df is None else min(n, math.ceil(sig.fs / df))
    try:
        w = scipy.signal.get_window(window, nperseg)
    except ValueError as e:
        raise InputError(f"window {window!r}: {e}") from None
    hz, psd = scipy.signal.welch(sig.x, sig.fs, window=w, nperseg=nperseg, noverlap=nperseg // 2,
                                 detrend="constant", scaling="density")
    enbw_hz = sig.fs * np.sum(w**2) / np.sum(w) ** 2
    return Spectrum(_readonly(hz), _readonly(psd), float(enbw_hz))


def envelope_spectrum(sig: Signal, *, band: tuple[float, float] | None = None,
                      df: float | None = None, window: str = "hann") -> Spectrum:
    """Spectrum of the Hilbert envelope, for bearing faults hidden under a resonance.

    band  optional (lo, hi) Hz band-pass applied first, 0 < lo < hi < fs / 2.
          4th-order Butterworth run forward and backward (zero phase).
    The envelope's mean is removed before the spectrum, so the DC bin does not swamp
    the low-frequency lines (FTF, 1xBPFO).
    """
    y = sig.x
    if band is not None:
        lo, hi = band
        if not 0 < lo < hi < sig.fs / 2:
            raise InputError(f"band {tuple(band)} must satisfy 0 < lo < hi < fs/2 = {sig.fs / 2:g} Hz")
        sos = scipy.signal.butter(4, [lo, hi], btype="bandpass", fs=sig.fs, output="sos")
        y = scipy.signal.sosfiltfilt(sos, y)
    env = np.abs(scipy.signal.hilbert(y))
    return spectrum(Signal(env - env.mean(), sig.fs), df=df, window=window)


@dataclass(frozen=True, slots=True)
class Match:
    """What the spectrum shows near one expected line. `to_rows` flattens `line` into the row."""

    line: FreqLine
    found_hz: float     # centre of the chosen bin; nan when the line is not observable
    amplitude: float    # spectrum amplitude at found_hz; nan when not observable
    snr_db: float       # 20 log10(amplitude / local floor); -inf if amplitude is 0, else inf if floor is 0;
                        # nan when not observable
    present: bool       # a local maximum in the window with snr_db >= min_snr_db; False when not observable


def match(spec: Spectrum, lines: Iterable[FreqLine], *, rel_tol: float = 0.01,
          min_snr_db: float = 18.0, floor_bins: int = 50) -> tuple[Match, ...]:
    """Look for each expected line in `spec`.

    Search window   line.hz +- max(rel_tol * line.hz, df): relative, never narrower than +-1 bin,
                    never including bin 0.
    Chosen bin      the largest local maximum of the amplitude inside the window; the bin
                    nearest line.hz if the window holds no local maximum (a monotonic skirt
                    from a neighbouring peak is not a peak). That bin's found_hz, amplitude
                    and snr_db are still reported, but present is False, however high the
                    skirt stands above the floor.
    Local floor     median amplitude of up to `floor_bins` bins on each side just outside
                    the window. Excluding the window keeps the peak and its own leakage out.
    present         the window holds a local maximum and snr_db >= min_snr_db.

    Defaults 18 dB over 50 floor bins a side. In a single periodogram noise amplitudes are
    Rayleigh, and the chance one noise bin exceeds the TRUE median by T dB is
    2 ** -(10 ** (T / 10)), about 3e-10 at 15 dB. The floor is a sample median, though, and
    sits low often enough to matter: on the A4 gear spectrum (29000 floors, 1000 seeds) it
    fell to 0.53 x the true median with 25 bins a side and to 0.67 x (-3.5 dB) with 50.
    Over 2000 A4 seeds, 15 dB with 25 bins gave a false "present" in 8 seeds; 18 dB with
    50 bins gave none, the largest non-injected line reaching 14.8 dB and the weakest
    injected one 28.4 dB. The A5 envelope lines kept >= 20 dB over 200 seeds.
    With Welch averaging (spectrum(df=...)) the floor is steadier and a lower threshold is safe.

    The result has one Match per input line, in input order, so it zips with `lines`.
    A line the spectrum cannot observe (line.hz < df, its window reaches above fmax, or no
    bin is left outside the window to form a floor) gets found_hz, amplitude and snr_db = nan
    and present=False. nan in found_hz means "could not look"; a number with present=False
    means "looked and did not find".
    """
    if not rel_tol >= 0:
        raise InputError(f"rel_tol must be >= 0, got {rel_tol}")
    if not (isinstance(floor_bins, (int, np.integer)) and floor_bins >= 1):
        raise InputError(f"floor_bins must be an integer >= 1, got {floor_bins!r}")
    amp = spec.amplitude
    df = spec.df
    last = amp.size - 1
    is_peak = np.zeros(amp.size, dtype=bool)
    is_peak[scipy.signal.find_peaks(amp)[0]] = True
    nan = math.nan
    out = []
    for line in lines:
        hw = max(rel_tol * line.hz, df)
        i0 = max(1, math.ceil((line.hz - hw) / df - _BIN_EPS))
        i1 = math.floor((line.hz + hw) / df + _BIN_EPS)
        neighbours = np.concatenate([amp[max(1, i0 - floor_bins):i0],
                                     amp[i1 + 1:min(last, i1 + floor_bins) + 1]])
        if line.hz < df or line.hz + hw > spec.fmax or neighbours.size == 0:
            out.append(Match(line, nan, nan, nan, False))
            continue
        win = np.arange(i0, i1 + 1)
        cand = win[is_peak[win]]
        has_peak = cand.size > 0
        i = int(cand[np.argmax(amp[cand])]) if has_peak else round(line.hz / df)
        a = float(amp[i])
        floor = float(np.median(neighbours))
        snr_db = 20 * math.log10(a / floor) if floor > 0 and a > 0 else (math.inf if a > 0 else -math.inf)
        out.append(Match(line, float(spec.hz[i]), a, snr_db, has_peak and snr_db >= min_snr_db))
    return tuple(out)


@dataclass(frozen=True, slots=True)
class BandPower:
    """Power in the fault band around one line. `to_rows` flattens `line` into the row."""

    line: FreqLine
    lo_hz: float
    hi_hz: float
    power: float        # signal units^2; a sine of amplitude A inside the band gives A^2 / 2


def band_power(spec: Spectrum, lines: Iterable[FreqLine], *, width_hz: float) -> tuple[BandPower, ...]:
    """Power in [lo, hi] = band_edges(line.hz, width_hz) for each line: sum of psd * df over
    the bins whose centres fall inside.

    width_hz must be at least MIN_BAND_ENBW * spec.enbw_hz (4 bins for a Hann window,
    about 10 for flattop); InputError otherwise, naming the minimum and df. Measured for
    Hann: a sine half a bin off-centre keeps 96 % of its power in a 2-bin band, 99.1 % in
    3 bins and 99.9 % in 4, so anything narrower silently loses power.
    One BandPower per input line, in input order. A line whose band reaches above fmax
    gets power = nan (lo_hz and hi_hz are still filled in).
    """
    min_width = MIN_BAND_ENBW * spec.enbw_hz
    if not width_hz >= min_width * (1 - _BIN_EPS):
        raise InputError(f"width_hz {width_hz} is below the minimum {min_width:.4g} Hz for this window "
                         f"(df = {spec.df:.4g} Hz)")
    out = []
    for line in lines:
        lo, hi = band_edges(line.hz, width_hz)
        if hi > spec.fmax:
            out.append(BandPower(line, lo, hi, math.nan))
            continue
        sel = (spec.hz >= lo) & (spec.hz <= hi)
        out.append(BandPower(line, lo, hi, float(spec.psd[sel].sum() * spec.df)))
    return tuple(out)


def _readonly(a: NDArray[np.float64]) -> NDArray[np.float64]:
    """Mark an array read-only and return it, so frozen dataclasses really are frozen."""
    a.flags.writeable = False
    return a

