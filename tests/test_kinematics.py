"""A3: shaft speeds, gear mesh, belt pass and line invariants against hand calculation (examples/conveyor.toml)."""

from __future__ import annotations

import math
from collections import Counter
from itertools import product

import pytest

import mechfreq as mf
from mechfreq import Kind

F_MOTOR = 1480 / 60
F_INPUT = F_MOTOR * 125 / 250 * (1 - 0.015)
F_INTER = F_INPUT * 23 / 71
F_OUTPUT = F_INTER * 20 / 58

RATIO_TO_MOTOR = {
    "motor": 1.0,
    "input": 125 / 250 * (1 - 0.015),
    "inter": 125 / 250 * (1 - 0.015) * 23 / 71,
    "output": 125 / 250 * (1 - 0.015) * 23 / 71 * 20 / 58,
}


def by_label(lines) -> dict:
    table = {line.label: line for line in lines}
    assert len(table) == len(lines), "labels are unique"
    return table


def test_a3_speeds_belt_and_two_stage_gearbox(conveyor_raw):
    m = mf.machine(conveyor_raw)
    assert m.ref_hz == pytest.approx(F_MOTOR, rel=1e-12)
    assert m.orders["motor"] == 1.0
    assert set(m.orders) == {"motor", "input", "inter", "output"}
    expected = {"motor": F_MOTOR, "input": F_INPUT, "inter": F_INTER, "output": F_OUTPUT}
    for shaft, hz in expected.items():
        assert m.shaft_hz(shaft) == pytest.approx(hz, rel=1e-9), shaft


def test_a3_reference_on_output_shaft(conveyor_raw):
    conveyor_raw["reference"] = {"shaft": "output", "rpm": 1480}
    m = mf.machine(conveyor_raw)
    assert m.orders["output"] == 1.0
    assert m.shaft_hz("output") == pytest.approx(F_MOTOR, rel=1e-12)
    for a, b in product(RATIO_TO_MOTOR, repeat=2):
        assert m.shaft_hz(a) / m.shaft_hz(b) == pytest.approx(RATIO_TO_MOTOR[a] / RATIO_TO_MOTOR[b], rel=1e-12), (a, b)
    for shaft, ratio in RATIO_TO_MOTOR.items():
        assert m.orders[shaft] == pytest.approx(ratio / RATIO_TO_MOTOR["output"], rel=1e-12), shaft


def test_a3_mesh_gcd_1(conveyor_raw):
    table = by_label(mf.lines(mf.machine(conveyor_raw), harmonics=3, sidebands=2))
    gmf = 23 * F_INPUT
    expected = {
        "stage1 1xGMF": gmf,
        "stage1 2xGMF -1xinput": 2 * gmf - F_INPUT,
        "stage1 1xGMF +2xinter": gmf + 2 * F_INTER,
        "stage1 1xHTF": gmf / (23 * 71),
    }
    for label, hz in expected.items():
        assert table[label].hz == pytest.approx(hz, rel=1e-12), label
    sb = table["stage1 2xGMF -1xinput"]
    assert (sb.component, sb.kind, sb.harmonic, sb.sideband, sb.modulator) == ("stage1", Kind.GMF, 2, -1, "input")
    assert table["stage1 1xHTF"].kind is Kind.HTF
    assert "stage1 1xAPF" not in table, "with gcd 1 APF would repeat 1xGMF"


def test_a3_mesh_gcd_2(conveyor_raw):
    table = by_label(mf.lines(mf.machine(conveyor_raw), harmonics=3, sidebands=2))
    gmf = 20 * F_INTER
    expected = {
        "stage2 1xGMF": gmf,
        "stage2 2xGMF -1xinter": 2 * gmf - F_INTER,
        "stage2 1xGMF +2xoutput": gmf + 2 * F_OUTPUT,
        "stage2 1xHTF": gmf * 2 / (20 * 58),
        "stage2 1xAPF": gmf / 2,
    }
    for label, hz in expected.items():
        assert table[label].hz == pytest.approx(hz, rel=1e-12), label
    assert table["stage2 1xAPF"].kind is Kind.APF


def test_a3_belt_pass(conveyor_raw):
    table = by_label(mf.lines(mf.machine(conveyor_raw), harmonics=3, sidebands=2))
    for h in (1, 2, 3):
        line = table[f"vbelt {h}xBELT"]
        assert line.kind is Kind.BELT
        assert line.hz == pytest.approx(h * math.pi * 125 * F_MOTOR / 1600, rel=1e-12), h


def test_line_invariants(conveyor_raw):
    m = mf.machine(conveyor_raw)
    H, K = 3, 2
    lines = mf.lines(m, harmonics=H, sidebands=K)
    labels = [line.label for line in lines]
    assert len(set(labels)) == len(labels)
    for line in lines:
        assert line.hz > 0, line.label
        assert (line.sideband == 0) == (line.modulator is None), line.label
        assert line.hz == pytest.approx(line.order * m.ref_hz, rel=1e-12), line.label
    shafts, belts, meshes, bearings = 4, 1, 2, 3
    meshes_with_gcd_above_1 = 1
    expected = {
        Kind.SHAFT: shafts * H,
        Kind.BELT: belts * H,
        Kind.GMF: meshes * (H + H * 2 * 2 * K),
        Kind.HTF: meshes,
        Kind.APF: meshes_with_gcd_above_1,
        Kind.BSF: bearings,
        Kind.FTF: bearings * H,
        Kind.BPFO: bearings * H,
        Kind.BPFI: bearings * (H + H * 2 * K),
        Kind.BDF: bearings * H,
    }
    assert Counter(line.kind for line in lines) == expected
    assert len(lines) == 147


def test_at_changes_only_speed(conveyor_raw):
    m = mf.machine(conveyor_raw)
    fast = m.at(rpm=1500)
    assert fast.orders is m.orders
    assert (fast.reference, fast.shafts, fast.connections, fast.bearings) == (
        m.reference, m.shafts, m.connections, m.bearings)
    assert fast.ref_hz == pytest.approx(1500 / 60, rel=1e-12)
    assert m.ref_hz == pytest.approx(F_MOTOR, rel=1e-12), "at() leaves the original machine alone"
    assert m.at(hz=25.0).ref_hz == 25.0
    before, after = by_label(mf.lines(m)), by_label(mf.lines(fast))
    assert after.keys() == before.keys()
    for label, old in before.items():
        assert after[label].hz == pytest.approx(old.hz * 1500 / 1480, rel=1e-12), label
        assert after[label].order == pytest.approx(old.order, rel=1e-12), label


APF_CASES = {"coprime": (23, 71, None), "gcd_2": (20, 58, 2), "gcd_12": (24, 36, 12)}


@pytest.mark.parametrize("z1, z2, gcd", APF_CASES.values(), ids=APF_CASES.keys())
def test_apf_only_when_tooth_counts_share_a_factor(z1, z2, gcd):
    m = mf.machine({
        "shafts": ["a", "b"],
        "reference": {"shaft": "a", "hz": 10.0},
        "mesh": {"m": {"driver": "a", "driver_teeth": z1, "driven": "b", "driven_teeth": z2}},
    })
    lines = mf.lines(m, harmonics=3, sidebands=2)
    apf = [line.hz for line in lines if line.kind is Kind.APF]
    assert apf == ([] if gcd is None else [pytest.approx(z1 * 10.0 / gcd, rel=1e-12)])
    mesh_hz = [line.hz for line in lines if line.component == "m"]
    assert len(set(mesh_hz)) == len(mesh_hz), "no two lines of one mesh share a frequency"


SIDEBAND_CASES = {
    "zero_order_dropped": (2, {"-1xa": 10.0, "+1xa": 30.0, "+2xa": 40.0}, {"-2xa"}),
    "negative_order_dropped": (1, {"+1xa": 20.0, "+2xa": 30.0}, {"-1xa", "-2xa"}),
}


@pytest.mark.parametrize("driver_teeth, present, absent", SIDEBAND_CASES.values(), ids=SIDEBAND_CASES.keys())
def test_sideband_at_or_below_zero_hz_is_not_emitted(driver_teeth, present, absent):
    m = mf.machine({
        "shafts": ["a", "b"],
        "reference": {"shaft": "a", "hz": 10.0},
        "mesh": {"m": {"driver": "a", "driver_teeth": driver_teeth, "driven": "b", "driven_teeth": 3}},
    })
    lines = mf.lines(m, harmonics=1, sidebands=2)
    table = by_label(lines)
    gmf = driver_teeth * 10.0
    f_b = 10.0 * driver_teeth / 3
    for suffix, hz in present.items():
        assert table[f"m 1xGMF {suffix}"].hz == pytest.approx(hz, rel=1e-12), suffix
    for suffix in absent:
        assert f"m 1xGMF {suffix}" not in table, suffix
    for k, sign in product((1, 2), (-1, 1)):
        assert table[f"m 1xGMF {sign * k:+d}xb"].hz == pytest.approx(gmf + sign * k * f_b, rel=1e-12)
    assert all(line.hz > 0 for line in lines)
    gmf_lines = [line for line in lines if line.kind is Kind.GMF]
    assert len(gmf_lines) == 1 + 2 * 2 * 2 - len(absent)
