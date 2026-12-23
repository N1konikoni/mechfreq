"""Characteristic frequencies: Machine -> tuple[FreqLine].

Pure standard library. Every number here is an order (multiple of the reference
shaft speed) first; Hz is order * machine.ref_hz, computed in one place (`_emit`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import assert_never

from .model import Belt, InputError, Machine, Mesh, _is_integer


class Kind(StrEnum):
    """What physical event a line belongs to. The value is the CSV spelling; the name is the label spelling."""

    SHAFT = "shaft"  # shaft rotation, 1X, 2X, ...
    BELT = "belt"    # belt pass: pi * D_driver * f_driver / L
    GMF = "gmf"      # gear mesh: teeth * shaft speed
    HTF = "htf"      # hunting tooth: GMF * gcd / (z1 * z2)
    APF = "apf"      # assembly phase passage: GMF / gcd, only when gcd > 1
    FTF = "ftf"      # cage (fundamental train)
    BPFO = "bpfo"    # ball pass, outer race
    BPFI = "bpfi"    # ball pass, inner race
    BSF = "bsf"      # ball SPIN (MathWorks Fb)
    BDF = "bdf"      # ball DEFECT = 2 * BSF (CWRU "rolling element")


@dataclass(frozen=True, slots=True)
class FreqLine:
    """One expected spectral line. Flat on purpose: one line, one table row.

    label      "{component} {harmonic}x{KIND}" plus " {+k|-k}x{modulator}" for sidebands.
               Derived in __post_init__, never passed in, so it cannot disagree with the
               fields. Contains no Hz, so it is stable across speeds and usable as a
               feature column name. Examples:
                   "input 2xSHAFT", "vbelt 1xBELT", "stage1 1xHTF",
                   "stage1 2xGMF -1xinput", "stage1 2xGMF +2xinter",
                   "motor_de 1xBSF" (spin), "motor_de 1xBDF" (= 2 x BSF), "motor_de 1xBPFI +1xmotor"
    component  name of the shaft, belt, mesh or bearing that produces the line
    kind       Kind
    harmonic   h >= 1. HTF and APF always have h = 1.
    sideband   signed k; 0 for a carrier, -k lower, +k upper
    modulator  shaft whose speed spaces the sideband; None exactly when sideband == 0.
               Without it, GMF - 1 x f(input) and GMF - 1 x f(inter) would be identical records.
    hz         > 0. Lines whose order would be <= 0 are never created.
    order      hz / reference shaft speed
    """

    label: str = field(init=False)
    component: str
    kind: Kind
    harmonic: int
    sideband: int
    modulator: str | None
    hz: float
    order: float

    def __post_init__(self) -> None:
        if self.harmonic < 1 or not self.hz > 0:
            raise ValueError(f"FreqLine needs harmonic >= 1 and hz > 0, got {self.harmonic}, {self.hz}")
        if (self.sideband == 0) != (self.modulator is None):
            raise ValueError("FreqLine: modulator must be given exactly when sideband != 0")
        sb = f" {self.sideband:+d}x{self.modulator}" if self.sideband else ""
        object.__setattr__(self, "label", f"{self.component} {self.harmonic}x{self.kind.name}{sb}")


def lines(machine: Machine, *, harmonics: int = 3, sidebands: int = 2) -> tuple[FreqLine, ...]:
    """Every characteristic line of `machine` at its reference speed.

    harmonics  H >= 1: harmonics 1..H of every family except HTF and APF.
    sidebands  K >= 0: GMF sidebands h*GMF +- k*f for k = 1..K, for BOTH shafts of the
               mesh; BPFI sidebands h*BPFI +- k*f_shaft for the bearing's shaft.

    Families, per component:
      shaft    1..H x f_shaft
      belt     1..H x pi * driver_diameter * f_driver / length
      mesh     GMF = driver_teeth * f_driver, harmonics, sidebands; HTF; APF when
               gcd(driver_teeth, driven_teeth) > 1. With gcd = 1, APF = GMF / 1 would
               repeat 1xGMF, so it is left out.
      bearing  FTF, BPFO, BPFI (+ sidebands), BDF, each 1..H, times f_shaft;
               BSF at harmonic 1 only. Ball spin is a kinematic reference, not a fault
               line, and "2xBSF" would sit on 1xBDF under a label easy to misread as
               the ball defect. So the only lines at multiples of the spin are BDF lines.

    Output order: shafts, then connections, then bearings, each in declaration order.
    Labels are unique within the result. Sort by `.hz` if you want spectral order.
    1xBSF is half of 1xBDF; both are emitted, with distinct labels.

    Raises InputError for harmonics < 1 or sidebands < 0 (caller arguments are a boundary).
    """
    for arg, value, least in (("harmonics", harmonics, 1), ("sidebands", sidebands, 0)):
        if not (_is_integer(value) and value >= least):
            raise InputError(f"{arg} must be an integer >= {least}, got {value!r}")
    hs, K, o = range(1, harmonics + 1), sidebands, machine.orders
    out: list[FreqLine] = []

    def emit(component: str, kind: Kind, h: int, order: float, k: int = 0, mod: str | None = None) -> None:
        _emit(out, machine.ref_hz, component, kind, h, order, k, mod)

    for s in machine.shafts:
        for h in hs:
            emit(s, Kind.SHAFT, h, h * o[s])

    for c in machine.connections:
        match c:
            case Belt():
                belt = math.pi * c.driver_diameter * o[c.driver] / c.length
                for h in hs:
                    emit(c.name, Kind.BELT, h, h * belt)
            case Mesh():
                gmf = c.driver_teeth * o[c.driver]
                for h in hs:
                    emit(c.name, Kind.GMF, h, h * gmf)
                    for so, k, mod in _sideband_orders(h * gmf, (c.driver, c.driven), o, K):
                        emit(c.name, Kind.GMF, h, so, k, mod)
                g = math.gcd(c.driver_teeth, c.driven_teeth)
                emit(c.name, Kind.HTF, 1, gmf * g / (c.driver_teeth * c.driven_teeth))
                if g > 1:
                    emit(c.name, Kind.APF, 1, gmf / g)
            case _:
                assert_never(c)

    for b in machine.bearings:
        fr, bm = o[b.shaft], b.multiples
        families = ((Kind.FTF, bm.ftf, hs), (Kind.BPFO, bm.bpfo, hs), (Kind.BPFI, bm.bpfi, hs),
                    (Kind.BSF, bm.bsf, (1,)), (Kind.BDF, bm.bdf, hs))
        for kind, mult, harmonic_numbers in families:
            for h in harmonic_numbers:
                emit(b.name, kind, h, h * mult * fr)
                if kind is Kind.BPFI:
                    for so, k, mod in _sideband_orders(h * mult * fr, (b.shaft,), o, K):
                        emit(b.name, kind, h, so, k, mod)
    return tuple(out)


def _sideband_orders(carrier: float, modulators: tuple[str, ...], orders: Mapping[str, float],
                     k_max: int) -> list[tuple[float, int, str]]:
    """(order, signed k, modulator) for carrier +- k * orders[m], each m in `modulators`, k = 1..k_max.

    Lower before upper, modulators in the order given. May return orders <= 0;
    `_emit` drops those, so the rule lives in one place.
    """
    return [(carrier + s * k * orders[m], s * k, m)
            for m in modulators for k in range(1, k_max + 1) for s in (-1, 1)]


def _emit(out: list[FreqLine], ref_hz: float, component: str, kind: Kind, h: int,
          order: float, sideband: int, modulator: str | None) -> None:
    """The one place that turns an order into Hz and drops non-positive lines."""
    if order > 0:
        out.append(FreqLine(component, kind, h, sideband, modulator, order * ref_hz, order))


def band_edges(hz: float, width_hz: float) -> tuple[float, float]:
    """The fault band around a line: full width `width_hz`, centred, lower edge clipped at 0.

    Same convention as MathWorks `bearingFaultBands` 'Width', so with FR = 25 Hz and
    width 2.5 Hz, BPFO 83.9012 gives (82.6512, 85.1512). Used by dsp.band_power.
    Raises InputError for width_hz <= 0.
    """
    if not width_hz > 0:
        raise InputError(f"band width must be > 0 Hz, got {width_hz}")
    return (max(0.0, hz - width_hz / 2), hz + width_hz / 2)

