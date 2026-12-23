"""Machine model: the validated, immutable description of a drive train.

This module is the boundary for machine descriptions. `machine()` is the one
door: a TOML document (via `fileio.load`) or a plain dict goes in, a `Machine`
or an `InputError` comes out. Everything downstream trusts `Machine` and never
re-checks it. Pure standard library, no numpy, no I/O.

Kinematics are stored speed-free. `Machine.orders[shaft]` is that shaft's speed
divided by the reference shaft's speed, computed once when the tree is
validated. The reference speed is a single float, `ref_hz`.
"""

from __future__ import annotations

import math
import numbers
import re
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, replace
from difflib import get_close_matches
from types import MappingProxyType
from typing import Any, assert_never

NAME_RE = re.compile(r"^[\w.-]+$")
"""Component names: letters (any script), digits, `_`, `.`, `-`. No spaces, so labels stay one token per name."""


class InputError(ValueError):
    """User input is invalid.

    The message starts with the dotted path of the offending field, for example
    "bearing.input_de.geometry: d (40.0) must be smaller than D (39.04)".
    The CLI prints it and exits with status 2, without a traceback.
    """


@dataclass(frozen=True, slots=True)
class Mesh:
    """A gear pair joining two shafts. Speed ratio driven/driver = driver_teeth / driven_teeth."""

    name: str
    driver: str
    driver_teeth: int
    driven: str
    driven_teeth: int


@dataclass(frozen=True, slots=True)
class Belt:
    """A belt drive joining two shafts.

    Diameters are pulley pitch diameters and share one length unit with `length`.
    The belt moves at the driver pulley's surface speed; slip happens on the driven
    pulley, so driven speed = driver speed * driver_diameter / driven_diameter * (1 - slip).
    """

    name: str
    driver: str
    driver_diameter: float
    driven: str
    driven_diameter: float
    length: float
    slip: float


Connection = Mesh | Belt


def speed_ratio(c: Connection) -> float:
    """Driven shaft speed divided by driver shaft speed."""
    match c:
        case Mesh():
            return c.driver_teeth / c.driven_teeth
        case Belt():
            return c.driver_diameter / c.driven_diameter * (1.0 - c.slip)
        case _:
            assert_never(c)


@dataclass(frozen=True, slots=True)
class BearingMultiples:
    """Bearing defect frequencies as multiples of the speed of the shaft carrying the inner race.

    Assumes inner race rotating with the shaft, outer race stationary.

    bsf is the ball SPIN frequency, (D / 2d) * (1 - (d/D cos b)^2), the MathWorks
    `bearingFaultBands` "Fb". bdf = 2 * bsf is the ball DEFECT frequency (a defect
    strikes both races once per spin revolution) and equals the CWRU "rolling
    element" multiple. Only bsf is stored; bdf is derived so the two cannot drift.

    Invariant (checked at the boundary): all positive, ftf < 0.5, bpfo < bpfi.
    """

    ftf: float
    bpfo: float
    bpfi: float
    bsf: float

    @property
    def bdf(self) -> float:
        return 2.0 * self.bsf


def bearing_multiples(n: int, d: float, D: float, contact_deg: float = 0.0) -> BearingMultiples:
    """Rolling-bearing kinematics from geometry. Public, so it validates its own arguments.

    n rolling elements, element diameter d, pitch diameter D (same unit), contact
    angle in degrees. With c = d/D * cos(contact):
        ftf  = (1 - c) / 2
        bpfo = n/2 * (1 - c)
        bpfi = n/2 * (1 + c)
        bsf  = D/(2d) * (1 - c^2)

    >>> m = bearing_multiples(9, 0.3126, 1.537)     # CWRU 6205-2RS, inches
    >>> round(m.bpfi, 4), round(m.bdf, 4)
    (5.4152, 4.7134)

    Raises InputError (without a path; `machine()` adds one) when n < 1,
    d <= 0, D <= 0, d >= D, or contact_deg outside [0, 90).
    """
    if not (_is_integer(n) and n >= 1):
        raise InputError(f"n must be an integer >= 1, got {n!r}")
    for key, value in (("d", d), ("D", D)):
        if not (_is_number(value) and math.isfinite(value) and value > 0):
            raise InputError(f"{key} must be a finite number > 0, got {value!r}")
    if not d < D:
        raise InputError(f"d ({d}) must be smaller than D ({D})")
    if not (_is_number(contact_deg) and 0 <= contact_deg < 90):
        raise InputError(f"contact_deg must be a number in [0, 90), got {contact_deg!r}")
    c = d / D * math.cos(math.radians(contact_deg))
    return BearingMultiples(
        ftf=(1 - c) / 2,
        bpfo=n / 2 * (1 - c),
        bpfi=n / 2 * (1 + c),
        bsf=D / (2 * d) * (1 - c * c),
    )


@dataclass(frozen=True, slots=True)
class Bearing:
    """A rolling bearing on `shaft`. Geometry, if given, was already reduced to multiples at parse time."""

    name: str
    shaft: str
    multiples: BearingMultiples


@dataclass(frozen=True, slots=True)
class Machine:
    """A validated drive train. Build it with `machine(dict)` or `fileio.load(path)`.

    The dataclass constructor performs no checks and is not public API. Every
    instance that came through `machine()` satisfies:
      - names are unique across shafts, connections and bearings and match NAME_RE;
      - every shaft named by a connection or bearing is in `shafts`;
      - connections form a tree spanning all shafts (no loop, nothing disconnected);
      - `orders` has one entry per shaft, `orders[reference] == 1.0`, all > 0;
      - `ref_hz > 0`.
    """

    reference: str
    ref_hz: float
    shafts: tuple[str, ...]
    connections: tuple[Connection, ...]
    bearings: tuple[Bearing, ...]
    orders: Mapping[str, float]  # MappingProxyType; shaft -> speed / reference speed

    @property
    def rpm(self) -> float:
        return self.ref_hz * 60.0

    def shaft_hz(self, shaft: str) -> float:
        """Rotation frequency of `shaft` in Hz. KeyError for an unknown shaft."""
        return self.orders[shaft] * self.ref_hz

    def at(self, *, rpm: float | None = None, hz: float | None = None) -> Machine:
        """Same machine with the reference shaft running at a new speed. Exactly one of rpm / hz.

        Only `ref_hz` changes; the tree and `orders` are reused, so this is cheap
        enough to call once per recording. Raises InputError for a non-positive,
        non-finite or doubly given speed.
        """
        return replace(self, ref_hz=_one_speed(rpm, hz, "at()"))


def machine(raw: Mapping[str, Any]) -> Machine:
    """Parse and validate a machine description. The only producer of `Machine`.

    Schema (the same as the TOML file; see examples/conveyor.toml):

        shafts    = ["motor", "input", ...]                        # required, non-empty
        reference = {shaft = "motor", rpm = 1480}                  # or hz = 24.67
        belt.<name>    = {driver, driver_diameter, driven, driven_diameter, length, slip = 0}
        mesh.<name>    = {driver, driver_teeth, driven, driven_teeth}
        bearing.<name> = {shaft, geometry = {n, d, D, contact_deg = 0}}
                       | {shaft, multiples = {ftf, bpfo, bpfi, bsf | bdf}}

    Unknown keys are errors (a typo like `slipp` must not be silently ignored), and
    the message suggests the closest allowed key.
    Errors raise InputError whose message starts with the dotted path.
    """
    top = _Fields(raw, "", ("shafts", "reference", "belt", "mesh", "bearing"))
    shafts = top.names("shafts")
    ref = top.table("reference", ("shaft", "rpm", "hz"), required=True)
    reference, rpm, hz = ref.name("shaft"), ref.opt_number("rpm"), ref.opt_number("hz")
    ref.close()
    ref_hz = _one_speed(rpm, hz, ref.path)
    belts = [_belt(name, f) for name, f in
             top.keyed("belt", ("driver", "driver_diameter", "driven", "driven_diameter", "length", "slip"))]
    meshes = [_mesh(name, f) for name, f in top.keyed("mesh", ("driver", "driver_teeth", "driven", "driven_teeth"))]
    bearings = [_bearing(name, f) for name, f in top.keyed("bearing", ("shaft", "geometry", "multiples"))]
    top.close()
    connections: tuple[Connection, ...] = (*belts, *meshes)

    owner: dict[str, str] = {}
    for name, where in [*((s, "shaft") for s in shafts),
                        *((c.name, _path(c)) for c in connections),
                        *((b.name, f"bearing.{b.name}") for b in bearings)]:
        if name in owner:
            raise InputError(f"duplicate name '{name}': used by {owner[name]} and {where}")
        owner[name] = where

    for where, shaft in [("reference.shaft", reference),
                         *((f"{_path(c)}.driver", c.driver) for c in connections),
                         *((f"{_path(c)}.driven", c.driven) for c in connections),
                         *((f"bearing.{b.name}.shaft", b.shaft) for b in bearings)]:
        if shaft not in shafts:
            raise InputError(f"{where}: unknown shaft '{shaft}' (shafts: {', '.join(shafts)})")

    orders = _propagate(reference, tuple(shafts), connections)
    return Machine(reference, ref_hz, tuple(shafts), connections, tuple(bearings), MappingProxyType(orders))


def bearing_machine(n: int, d: float, D: float, *, contact_deg: float = 0.0,
                    rpm: float | None = None, hz: float | None = None,
                    name: str = "bearing") -> Machine:
    """One shaft carrying one bearing given by geometry: the shortest path for bearing work.

        m = bearing_machine(9, 0.3126, 1.537, rpm=1797)     # CWRU 6205-2RS drive end
        lines(m)                                            # bearing 1xBPFO, ..., shaft 1xSHAFT

    The shaft is called "shaft". Exactly one of rpm / hz. Builds the same dict a TOML
    file would hold and passes it through `machine()`, so validation and error
    messages are identical to the file path.
    """
    speed = {key: value for key, value in (("rpm", rpm), ("hz", hz)) if value is not None}
    return machine({
        "shafts": ["shaft"],
        "reference": {"shaft": "shaft", **speed},
        "bearing": {name: {"shaft": "shaft",
                           "geometry": {"n": n, "d": d, "D": D, "contact_deg": contact_deg}}},
    })


def _propagate(reference: str, shafts: tuple[str, ...], connections: tuple[Connection, ...]) -> dict[str, float]:
    """Validate that `connections` form a tree over `shafts` and return each shaft's speed order.

    Assumes names are already known to exist (checked before this call).
    """
    parent = {s: s for s in shafts}

    def root(s: str) -> str:
        while parent[s] != s:
            parent[s] = parent[parent[s]]
            s = parent[s]
        return s

    adjacent: dict[str, list[tuple[str, float]]] = {s: [] for s in shafts}
    for c in connections:
        if c.driver == c.driven:
            raise InputError(f"{_path(c)}: driver and driven are both '{c.driver}'")
        a, b = root(c.driver), root(c.driven)
        if a == b:
            raise InputError(f"{_path(c)}: closes a loop, '{c.driver}' and '{c.driven}' are already "
                             "connected. The drive train must be a tree.")
        parent[a] = b
        ratio = speed_ratio(c)
        adjacent[c.driver].append((c.driven, ratio))
        adjacent[c.driven].append((c.driver, 1.0 / ratio))

    orders = {reference: 1.0}
    queue = deque([reference])
    while queue:
        s = queue.popleft()
        for t, ratio in adjacent[s]:
            if t not in orders:
                orders[t] = orders[s] * ratio
                queue.append(t)
    for s in shafts:
        if s not in orders:
            raise InputError(f"shafts: '{s}' is not connected to reference shaft '{reference}'")
    return {s: orders[s] for s in shafts}


def _path(c: Connection) -> str:
    """Dotted path of a connection for error messages: 'mesh.stage1' or 'belt.vbelt'."""
    match c:
        case Mesh():
            return f"mesh.{c.name}"
        case Belt():
            return f"belt.{c.name}"
        case _:
            assert_never(c)


def _one_speed(rpm: float | None, hz: float | None, path: str) -> float:
    """Exactly one of rpm / hz, finite and > 0. Returns Hz."""
    if (rpm is None) == (hz is None):
        raise InputError(f"{path}: give exactly one of rpm or hz")
    key, value = ("rpm", rpm) if rpm is not None else ("hz", hz)
    if not (_is_number(value) and math.isfinite(value) and value > 0):
        raise InputError(f"{path}.{key}: must be a finite number > 0, got {value!r}")
    return value / 60.0 if key == "rpm" else float(value)


def _belt(name: str, f: _Fields) -> Belt:
    """belt.<name>: diameters and length > 0, 0 <= slip < 1, length > pi*(d1+d2)/2.

    The last check is geometric (a belt must at least wrap half of each pulley) and
    catches the common unit mix-up of diameters in mm with length in m.
    """
    driver, driver_diameter = f.name("driver"), f.positive("driver_diameter")
    driven, driven_diameter = f.name("driven"), f.positive("driven_diameter")
    length = f.positive("length")
    slip = f.number_in("slip", default=0.0, lo=0.0, hi=1.0)
    f.close()
    shortest = math.pi * (driver_diameter + driven_diameter) / 2
    if not length > shortest:
        raise InputError(f"{f.path}.length: must be longer than pi * (driver_diameter + driven_diameter) / 2 "
                         f"= {shortest:.6g}, got {length}. Diameters and length must use one unit.")
    return Belt(name, driver, driver_diameter, driven, driven_diameter, length, slip)


def _mesh(name: str, f: _Fields) -> Mesh:
    """mesh.<name>: tooth counts are integers >= 1 (bool rejected)."""
    driver, driver_teeth = f.name("driver"), f.integer("driver_teeth", min=1)
    driven, driven_teeth = f.name("driven"), f.integer("driven_teeth", min=1)
    f.close()
    return Mesh(name, driver, driver_teeth, driven, driven_teeth)


def _bearing(name: str, f: _Fields) -> Bearing:
    """bearing.<name>: shaft plus exactly one of `geometry` or `multiples`.

    geometry  -> bearing_multiples(n, d, D, contact_deg); its InputError is re-raised
                 with the prefix f"bearing.{name}.geometry: ".
    multiples -> ftf, bpfo, bpfi > 0 and exactly one of bsf / bdf > 0 (bsf = bdf / 2).
                 Then ftf < 0.5 and bpfo < bpfi, else "values look swapped": both hold
                 for every bearing with a stationary outer race.
    """
    shaft = f.name("shaft")
    geometry = f.table("geometry", ("n", "d", "D", "contact_deg"))
    multiples = f.table("multiples", ("ftf", "bpfo", "bpfi", "bsf", "bdf"))
    f.close()
    if (geometry is None) == (multiples is None):
        raise InputError(f"{f.path}: give exactly one of 'geometry' or 'multiples'")
    if geometry is not None:
        n, d, D = geometry.integer("n", min=1), geometry.positive("d"), geometry.positive("D")
        contact_deg = geometry.number_in("contact_deg", default=0.0, lo=0.0, hi=90.0)
        geometry.close()
        try:
            bm = bearing_multiples(n, d, D, contact_deg)
        except InputError as e:
            raise InputError(f"{geometry.path}: {e}") from None
        return Bearing(name, shaft, bm)

    assert multiples is not None
    ftf, bpfo, bpfi = multiples.positive("ftf"), multiples.positive("bpfo"), multiples.positive("bpfi")
    bsf, bdf = multiples.opt_number("bsf"), multiples.opt_number("bdf")
    multiples.close()
    if (bsf is None) == (bdf is None):
        raise InputError(f"{multiples.path}: give exactly one of bsf or bdf")
    bsf = multiples.positive("bsf") if bdf is None else multiples.positive("bdf") / 2
    if not ftf < 0.5:
        raise InputError(f"{multiples.path}: ftf ({ftf}) must be smaller than 0.5 with a stationary outer race; "
                         "values look swapped, or are not multiples of shaft speed")
    if not bpfo < bpfi:
        raise InputError(f"{multiples.path}: bpfo ({bpfo}) must be smaller than bpfi ({bpfi}); values look swapped")
    return Bearing(name, shaft, BearingMultiples(ftf=ftf, bpfo=bpfo, bpfi=bpfi, bsf=bsf))


def _is_number(v: object) -> bool:
    return isinstance(v, numbers.Real) and not isinstance(v, bool)


def _is_integer(v: object) -> bool:
    return isinstance(v, numbers.Integral) and not isinstance(v, bool)


class _Fields:
    """Typed reader over one table of untrusted input, with the table's keys in `allowed`.

    Every accessor raises InputError prefixed with the table's dotted path.
    `close()` rejects keys outside `allowed`. A missing required key also names
    those unknown keys, because one of them is usually the misspelt key. This
    keeps all of machine()'s checks the same shape.
    """

    def __init__(self, raw: object, path: str, allowed: tuple[str, ...]) -> None:
        if not isinstance(raw, Mapping):
            raise InputError(f"{path or 'machine'}: must be a table, got {raw!r}")
        self.raw = raw
        self.path = path
        self.allowed = allowed

    def _key(self, key: str) -> str:
        assert key in self.allowed, f"{key!r} read but not in allowed {self.allowed}"
        return f"{self.path}.{key}" if self.path else key

    def _required(self, key: str) -> tuple[str, Any]:
        where = self._key(key)
        if key not in self.raw:
            names, guess = self._unknown()
            raise InputError(f"{where}: missing required key" + (f" (found {names}{guess})" if names else ""))
        return where, self.raw[key]

    def _unknown(self) -> tuple[str, str]:
        """("unknown key 'slipp'", "; did you mean 'slip'?") for keys outside `allowed`; ("", "") if none.

        Guesses come from difflib on lower-cased keys, so 'BPFO' suggests 'bpfo'. When
        the best guess fits several allowed keys up to case (d and D), all are listed.
        """
        unknown = [k for k in self.raw if k not in self.allowed]
        if not unknown:
            return "", ""
        lowered = [a.lower() for a in self.allowed]
        guesses = dict.fromkeys(a for k in unknown for m in get_close_matches(str(k).lower(), lowered, n=1)
                                for a in self.allowed if a.lower() == m)
        names = f"unknown key{'s' if len(unknown) > 1 else ''} {', '.join(map(repr, unknown))}"
        return names, (f"; did you mean {', '.join(map(repr, guesses))}?" if guesses else "")

    def name(self, key: str) -> str:
        """Required string matching NAME_RE."""
        where, v = self._required(key)
        return _check_name(where, v)

    def names(self, key: str) -> list[str]:
        """Required non-empty list of names without repeats ("shafts: 'input' listed twice")."""
        where, v = self._required(key)
        if not isinstance(v, list | tuple) or not v:
            raise InputError(f"{where}: must be a non-empty list of names, got {v!r}")
        out: list[str] = []
        for item in v:
            if _check_name(where, item) in out:
                raise InputError(f"{where}: '{item}' listed twice")
            out.append(item)
        return out

    def integer(self, key: str, *, min: int) -> int:
        """Required int >= min. TOML floats like 9.0 and bools are rejected."""
        where, v = self._required(key)
        if not (_is_integer(v) and v >= min):
            raise InputError(f"{where}: must be an integer >= {min}, got {v!r}")
        return int(v)

    def positive(self, key: str) -> float:
        """Required finite number > 0 (int or float)."""
        where, v = self._required(key)
        if not (_is_number(v) and math.isfinite(v) and v > 0):
            raise InputError(f"{where}: must be a finite number > 0, got {v!r}")
        return float(v)

    def opt_number(self, key: str) -> float | None:
        """Optional finite number; None when absent."""
        where = self._key(key)
        if key not in self.raw:
            return None
        v = self.raw[key]
        if not (_is_number(v) and math.isfinite(v)):
            raise InputError(f"{where}: must be a finite number, got {v!r}")
        return float(v)

    def number_in(self, key: str, *, default: float, lo: float, hi: float) -> float:
        """Optional finite number in [lo, hi); `default` when absent."""
        where = self._key(key)
        v = self.raw.get(key, default)
        if not (_is_number(v) and lo <= v < hi):
            raise InputError(f"{where}: must be a number in [{lo}, {hi}), got {v!r}")
        return float(v)

    def table(self, key: str, allowed: tuple[str, ...], *, required: bool = False) -> _Fields | None:
        """Sub-table at `key` as a reader with path f"{path}.{key}" and keys `allowed`."""
        if required:
            where, v = self._required(key)
        else:
            where, v = self._key(key), self.raw.get(key)
            if v is None:
                return None
        return _Fields(v, where, allowed)

    def keyed(self, key: str, allowed: tuple[str, ...]) -> list[tuple[str, _Fields]]:
        """Keyed tables like [mesh.<name>]: (name, reader) pairs in file order; names checked against NAME_RE.

        Each reader has keys `allowed`. The group itself is keyed by free names, so it has no schema.
        """
        group = self.table(key, ())
        if group is None:
            return []
        return [(_check_name(group.path, name), _Fields(sub, f"{group.path}.{name}", allowed))
                for name, sub in group.raw.items()]

    def close(self) -> None:
        """InputError(f"{path}: unknown key 'slipp' (allowed: driver, ..., slip); did you mean 'slip'?")."""
        names, guess = self._unknown()
        if names:
            prefix = f"{self.path}: " if self.path else ""
            raise InputError(f"{prefix}{names} (allowed: {', '.join(self.allowed)}){guess}")


def _check_name(where: str, v: object) -> str:
    if not (isinstance(v, str) and NAME_RE.fullmatch(v)):
        raise InputError(f"{where}: invalid name {v!r} (use letters, digits, '_', '.' or '-')")
    return v
