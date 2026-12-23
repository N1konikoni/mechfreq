"""A8: invalid machine descriptions and call arguments fail with an InputError that names the field."""

from __future__ import annotations

import math

import pytest

import mechfreq as mf


def _put(raw: dict, path: str, value) -> dict:
    *parents, last = path.split(".")
    node = raw
    for key in parents:
        node = node.setdefault(key, {})
    node[last] = value
    return raw


def _drop(raw: dict, path: str) -> dict:
    *parents, last = path.split(".")
    node = raw
    for key in parents:
        node = node[key]
    del node[last]
    return raw


B2_PULLEYS = {"driver_diameter": 125.0, "driven_diameter": 250.0, "length": 1600.0}
GEOMETRY_6205_MM = {"n": 9, "d": 7.94, "D": 39.04}

SPEC_CASES = [
    ("d_gt_D", lambda r: _put(r, "bearing.input_de.geometry.d", 40.0),
     r"^bearing\.input_de\.geometry: d \(40\.0\) must be smaller than D \(39\.04\)"),
    ("d_eq_D", lambda r: _put(r, "bearing.input_de.geometry.d", 39.04),
     r"^bearing\.input_de\.geometry: d \(39\.04\) must be smaller than D"),
    ("n_zero", lambda r: _put(r, "bearing.input_de.geometry.n", 0),
     r"^bearing\.input_de\.geometry\.n: .*>= 1"),
    ("D_zero", lambda r: _put(r, "bearing.input_de.geometry.D", 0),
     r"^bearing\.input_de\.geometry\.D: .*> 0"),
    ("contact_90", lambda r: _put(r, "bearing.output_nde.geometry.contact_deg", 90),
     r"^bearing\.output_nde\.geometry.*contact_deg"),
    ("rpm_zero", lambda r: _put(r, "reference.rpm", 0),
     r"^reference\.rpm: .*> 0"),
    ("rpm_negative", lambda r: _put(r, "reference.rpm", -1480),
     r"^reference\.rpm: .*> 0"),
    ("hz_nan", lambda r: _put(_drop(r, "reference.rpm"), "reference.hz", math.nan),
     r"^reference\.hz: .*nan"),
    ("rpm_and_hz", lambda r: _put(r, "reference.hz", 24.6667),
     r"^reference: give exactly one of rpm or hz"),
    ("no_speed", lambda r: _drop(r, "reference.rpm"),
     r"^reference: give exactly one of rpm or hz"),
    ("no_reference", lambda r: _drop(r, "reference"),
     r"^reference: missing required key"),
    ("driver_diameter_negative", lambda r: _put(r, "belt.vbelt.driver_diameter", -125),
     r"^belt\.vbelt\.driver_diameter: .*> 0"),
    ("belt_too_short", lambda r: _put(r, "belt.vbelt.length", 1.6),
     r"^belt\.vbelt\.length: .*pi"),
    ("slip_one", lambda r: _put(r, "belt.vbelt.slip", 1.0),
     r"^belt\.vbelt\.slip: .*\[0"),
    ("slip_typo", lambda r: _put(_drop(r, "belt.vbelt.slip"), "belt.vbelt.slipp", 0.015),
     r"^belt\.vbelt: unknown key 'slipp'"),
    ("unknown_category", lambda r: _put(r, "gear.stage3", {"driver": "inter", "driven": "output"}),
     r"unknown key 'gear'"),
    ("driver_teeth_float", lambda r: _put(r, "mesh.stage1.driver_teeth", 23.0),
     r"^mesh\.stage1\.driver_teeth: .*integer"),
    ("driven_teeth_bool", lambda r: _put(r, "mesh.stage1.driven_teeth", True),
     r"^mesh\.stage1\.driven_teeth: .*integer"),
    ("driver_teeth_zero", lambda r: _put(r, "mesh.stage1.driver_teeth", 0),
     r"^mesh\.stage1\.driver_teeth: .*>= 1"),
    ("driven_teeth_missing", lambda r: _drop(r, "mesh.stage1.driven_teeth"),
     r"^mesh\.stage1\.driven_teeth: missing required key"),
    ("unknown_mesh_shaft", lambda r: _put(r, "mesh.stage1.driver", "inptu"),
     r"^mesh\.stage1\.driver: unknown shaft 'inptu'"),
    ("unknown_bearing_shaft", lambda r: _put(r, "bearing.motor_de.shaft", "rotor"),
     r"^bearing\.motor_de\.shaft: unknown shaft 'rotor'"),
    ("unknown_reference_shaft", lambda r: _put(r, "reference.shaft", "x"),
     r"^reference\.shaft: unknown shaft 'x'"),
    ("loop_parallel_belt", lambda r: _put(r, "belt.b2", {"driver": "motor", "driven": "input", **B2_PULLEYS}),
     r"^belt\.b2: closes a loop"),
    # Loops are found in declaration order, belts before meshes, so stage2 is the edge that closes this one.
    ("loop_closed_by_mesh", lambda r: _put(r, "belt.b2", {"driver": "input", "driven": "output", **B2_PULLEYS}),
     r"^mesh\.stage2: closes a loop"),
    ("mesh_on_one_shaft", lambda r: _put(r, "mesh.stage1.driven", "input"),
     r"^mesh\.stage1: driver and driven are both 'input'"),
    ("disconnected_shaft", lambda r: _put(r, "shafts", [*r["shafts"], "spare"]),
     r"^shafts: 'spare' is not connected"),
    ("empty_shafts", lambda r: _put(r, "shafts", []),
     r"^shafts: "),
    ("duplicate_name", lambda r: _put(r, "bearing.input", r["bearing"].pop("input_de")),
     r"^duplicate name 'input'"),
    ("shaft_listed_twice", lambda r: _put(r, "shafts", [*r["shafts"], "motor"]),
     r"^shafts: 'motor' listed twice"),
    ("geometry_and_multiples", lambda r: _put(r, "bearing.motor_de.geometry", dict(GEOMETRY_6205_MM)),
     r"^bearing\.motor_de: give exactly one of 'geometry' or 'multiples'"),
    ("neither_geometry_nor_multiples", lambda r: _drop(r, "bearing.motor_de.multiples"),
     r"^bearing\.motor_de: give exactly one of 'geometry' or 'multiples'"),
    ("bsf_and_bdf", lambda r: _put(r, "bearing.motor_de.multiples.bsf", 2.35675),
     r"^bearing\.motor_de\.multiples: give exactly one of bsf or bdf"),
    ("neither_bsf_nor_bdf", lambda r: _drop(r, "bearing.motor_de.multiples.bdf"),
     r"^bearing\.motor_de\.multiples: give exactly one of bsf or bdf"),
    ("bpfo_bpfi_swapped",
     lambda r: _put(_put(r, "bearing.motor_de.multiples.bpfo", 5.4152), "bearing.motor_de.multiples.bpfi", 3.5848),
     r"^bearing\.motor_de\.multiples: .*look swapped"),
]

TYPO_CASES = [
    ("driven_teeth_typo", lambda r: _put(_drop(r, "mesh.stage1.driven_teeth"), "mesh.stage1.driven_teth", 71),
     r"^mesh\.stage1\.driven_teeth: missing required key "
     r"\(found unknown key 'driven_teth'; did you mean 'driven_teeth'\?\)$"),
    ("bpfo_upper_case",
     lambda r: _put(_drop(r, "bearing.motor_de.multiples.bpfo"), "bearing.motor_de.multiples.BPFO", 3.5848),
     r"^bearing\.motor_de\.multiples\.bpfo: missing required key \(found unknown key 'BPFO'; did you mean 'bpfo'\?\)$"),
    ("two_teeth_typos",
     lambda r: _put(_put(_drop(_drop(r, "mesh.stage1.driver_teeth"), "mesh.stage1.driven_teeth"),
                         "mesh.stage1.driver_teth", 23), "mesh.stage1.driven_teth", 71),
     r"^mesh\.stage1\.driver_teeth: missing required key \(found unknown keys 'driver_teth', 'driven_teth'; "
     r"did you mean 'driver_teeth', 'driven_teeth'\?\)$"),
    ("missing_key_beside_unrelated_unknown",
     lambda r: _put(_drop(r, "belt.vbelt.length"), "belt.vbelt.colour", "black"),
     r"^belt\.vbelt\.length: missing required key \(found unknown key 'colour'\)$"),
    ("d_or_D", lambda r: _put(_drop(r, "bearing.input_de.geometry.D"), "bearing.input_de.geometry.DD", 39.04),
     r"^bearing\.input_de\.geometry\.D: missing required key \(found unknown key 'DD'; did you mean 'd', 'D'\?\)$"),
    ("slip_typo_suggestion", lambda r: _put(_drop(r, "belt.vbelt.slip"), "belt.vbelt.slipp", 0.015),
     r"^belt\.vbelt: unknown key 'slipp' \(allowed: driver, driver_diameter, driven, driven_diameter, length, slip\); "
     r"did you mean 'slip'\?$"),
    ("unknown_key_without_suggestion", lambda r: _put(r, "belt.vbelt.colour", "black"),
     r"^belt\.vbelt: unknown key 'colour' \(allowed: [\w, ]+\)$"),
    ("category_typo", lambda r: _put(r, "meshes", r.pop("mesh")),
     r"^unknown key 'meshes' \(allowed: shafts, reference, belt, mesh, bearing\); did you mean 'mesh'\?$"),
    ("rpm_upper_case", lambda r: _put(_drop(r, "reference.rpm"), "reference.RPM", 1480),
     r"^reference: unknown key 'RPM' \(allowed: shaft, rpm, hz\); did you mean 'rpm'\?$"),
    ("bdf_upper_case",
     lambda r: _put(_drop(r, "bearing.motor_de.multiples.bdf"), "bearing.motor_de.multiples.BDF", 4.7135),
     r"^bearing\.motor_de\.multiples: unknown key 'BDF' \(allowed: ftf, bpfo, bpfi, bsf, bdf\); did you mean 'bdf'\?$"),
]


def test_unmutated_spec_is_valid(conveyor_raw):
    mf.machine(conveyor_raw)


@pytest.mark.parametrize("mutate, fragment", [c[1:] for c in SPEC_CASES], ids=[c[0] for c in SPEC_CASES])
def test_a8_invalid_spec(conveyor_raw, mutate, fragment):
    raw = mutate(conveyor_raw)
    with pytest.raises(mf.InputError, match=fragment):
        mf.machine(raw)


@pytest.mark.parametrize("mutate, message", [c[1:] for c in TYPO_CASES], ids=[c[0] for c in TYPO_CASES])
def test_a8_misspelt_key_is_named_with_a_suggestion(conveyor_raw, mutate, message):
    with pytest.raises(mf.InputError, match=message):
        mf.machine(mutate(conveyor_raw))


def _cwru():
    return mf.bearing_machine(9, 0.3126, 1.537, rpm=1797)


CALL_CASES = [
    ("harmonics_zero", lambda: mf.lines(_cwru(), harmonics=0),
     r"^harmonics must be an integer >= 1, got 0"),
    ("harmonics_fraction", lambda: mf.lines(_cwru(), harmonics=1.5),
     r"^harmonics must be an integer"),
    ("sidebands_negative", lambda: mf.lines(_cwru(), sidebands=-1),
     r"^sidebands must be an integer >= 0, got -1"),
    ("band_width_zero", lambda: mf.band_edges(1.0, 0),
     r"^band width must be > 0 Hz, got 0"),
    ("band_width_nan", lambda: mf.band_edges(1.0, math.nan),
     r"^band width must be > 0 Hz, got nan"),
    ("multiples_n_zero", lambda: mf.bearing_multiples(0, 0.3126, 1.537),
     r"^n must be an integer >= 1, got 0"),
    ("multiples_d_gt_D", lambda: mf.bearing_multiples(9, 2.0, 1.0),
     r"^d \(2\.0\) must be smaller than D \(1\.0\)"),
    ("multiples_d_eq_D", lambda: mf.bearing_multiples(9, 1.0, 1.0),
     r"^d \(1\.0\) must be smaller than D \(1\.0\)"),
    ("multiples_contact_90", lambda: mf.bearing_multiples(9, 0.3126, 1.537, contact_deg=90),
     r"contact_deg"),
    ("at_rpm_and_hz", lambda: _cwru().at(rpm=1, hz=1),
     r"^at\(\): give exactly one of rpm or hz"),
    ("at_no_speed", lambda: _cwru().at(),
     r"^at\(\): give exactly one of rpm or hz"),
    ("at_rpm_zero", lambda: _cwru().at(rpm=0),
     r"^at\(\)\.rpm: .*> 0"),
    ("at_hz_nan", lambda: _cwru().at(hz=math.nan),
     r"^at\(\)\.hz: .*nan"),
    ("bearing_machine_rpm_and_hz", lambda: mf.bearing_machine(9, 0.3126, 1.537, rpm=1, hz=1),
     r"^reference: give exactly one of rpm or hz"),
]


@pytest.mark.parametrize("call, fragment", [c[1:] for c in CALL_CASES], ids=[c[0] for c in CALL_CASES])
def test_a8_bad_call_arguments(call, fragment):
    with pytest.raises(mf.InputError, match=fragment):
        call()
