"""A1, A2: bearing defect frequencies against MathWorks and CWRU published numbers."""

from __future__ import annotations

import math

import pytest
from conftest import one_bearing

import mechfreq as mf
from mechfreq import Kind


def by_label(lines) -> dict:
    table = {line.label: line for line in lines}
    assert len(table) == len(lines), "labels are unique"
    return table


MATHWORKS = {"brg 1xFTF": 10.4877, "brg 1xBSF": 73.0562, "brg 1xBPFO": 83.9012, "brg 1xBPFI": 116.0988}


def test_a1_mathworks_frequencies():
    m = one_bearing(25, n=8, d=2, D=12, contact_deg=15)
    lines = by_label(mf.lines(m, harmonics=1, sidebands=0))
    for label, hz in MATHWORKS.items():
        assert lines[label].hz == pytest.approx(hz, abs=1e-3), label
    assert lines["brg 1xBDF"].hz == pytest.approx(2 * 73.0562, abs=2e-3)


def test_a1_mathworks_fault_bands():
    m = one_bearing(25, n=8, d=2, D=12, contact_deg=15)
    lines = by_label(mf.lines(m, harmonics=1, sidebands=0))
    expected = {
        "brg 1xBPFO": (82.6512, 85.1512),
        "brg 1xBPFI": (114.8488, 117.3488),
        "brg 1xBSF": (71.8062, 74.3062),
        "brg 1xFTF": (9.2377, 11.7377),
    }
    for label, (lo, hi) in expected.items():
        got = mf.band_edges(lines[label].hz, 0.1 * 25)
        assert got == pytest.approx((lo, hi), abs=1e-4), label


def test_band_edges_clip_at_zero():
    assert mf.band_edges(1.0, 4.0) == (0.0, 3.0)


CWRU = {
    "6205": ((9, 0.3126, 1.537), {"bpfi": 5.4152, "bpfo": 3.5848, "ftf": 0.39828, "bdf": 4.7135}),
    "6203": ((8, 0.2656, 1.122), {"bpfi": 4.9469, "bpfo": 3.0530, "ftf": 0.3817, "bdf": 3.9874}),
}


@pytest.mark.parametrize("geometry, published", CWRU.values(), ids=CWRU.keys())
def test_a2_cwru_multiples(geometry, published):
    bm = mf.bearing_multiples(*geometry)
    for name, value in published.items():
        assert getattr(bm, name) == pytest.approx(value, rel=5e-4), name


def test_a2_cwru_rolling_element_is_bdf_line():
    lines = mf.lines(one_bearing(1.0, n=9, d=0.3126, D=1.537))
    table = by_label(lines)
    bdf, bsf = table["brg 1xBDF"], table["brg 1xBSF"]
    assert bdf.kind is Kind.BDF
    assert bdf.order == pytest.approx(4.7135, rel=5e-4), "CWRU rolling element column is the ball defect line"
    assert bsf.kind is Kind.BSF
    assert bsf.order == pytest.approx(bdf.order / 2, rel=1e-12)
    for line in lines:
        if line.kind is Kind.BDF:
            assert "BSF" not in line.label, line.label
        if line.kind is Kind.BSF:
            assert "BDF" not in line.label, line.label


def test_bsf_only_at_harmonic_1(conveyor_raw):
    lines = mf.lines(mf.machine(conveyor_raw), harmonics=3)
    labels = {line.label for line in lines}
    for bearing in ("motor_de", "input_de", "output_nde"):
        bsf = [line for line in lines if line.component == bearing and line.kind is Kind.BSF]
        assert [line.label for line in bsf] == [f"{bearing} 1xBSF"]
        for h in (1, 2, 3):
            assert f"{bearing} {h}xBDF" in labels
        assert f"{bearing} 2xBSF" not in labels
        assert f"{bearing} 3xBSF" not in labels


def test_bearing_lines_follow_their_shaft(conveyor_raw):
    f_motor = 1480 / 60
    f_input = f_motor * 125 / 250 * (1 - 0.015)
    f_output = f_input * 23 / 71 * 20 / 58
    c_in = 7.94 / 39.04
    bpfo_in, bpfi_in = 4.5 * (1 - c_in), 4.5 * (1 + c_in)
    c_out = 12.7 / 65.0 * math.cos(math.radians(40))
    table = by_label(mf.lines(mf.machine(conveyor_raw), harmonics=3, sidebands=2))
    expected = {
        "motor_de 1xBSF": 2.35675 * f_motor,
        "motor_de 1xBDF": 4.7135 * f_motor,
        "motor_de 3xBPFO": 3 * 3.5848 * f_motor,
        "input_de 1xBPFO": bpfo_in * f_input,
        "input_de 1xBPFI +1xinput": (bpfi_in + 1) * f_input,
        "input_de 2xBPFI -2xinput": (2 * bpfi_in - 2) * f_input,
        "output_nde 1xFTF": (1 - c_out) / 2 * f_output,
        "output_nde 1xBPFI -1xoutput": (7 * (1 + c_out) - 1) * f_output,
    }
    for label, hz in expected.items():
        assert table[label].hz == pytest.approx(hz, rel=1e-12), label
    sb = table["input_de 2xBPFI -2xinput"]
    assert (sb.kind, sb.harmonic, sb.sideband, sb.modulator) == (Kind.BPFI, 2, -2, "input")


def test_bearing_machine_shortcut():
    shortcut = mf.bearing_machine(9, 0.3126, 1.537, rpm=1797)
    by_dict = mf.machine({
        "shafts": ["shaft"],
        "reference": {"shaft": "shaft", "rpm": 1797},
        "bearing": {"bearing": {"shaft": "shaft",
                                "geometry": {"n": 9, "d": 0.3126, "D": 1.537, "contact_deg": 0}}},
    })
    assert mf.lines(shortcut) == mf.lines(by_dict)
    bpfo = by_label(mf.lines(shortcut))["bearing 1xBPFO"]
    assert bpfo.hz == pytest.approx(3.5848 * 1797 / 60, rel=5e-4)
    with pytest.raises(mf.InputError, match="exactly one of rpm or hz"):
        mf.bearing_machine(9, 0.3126, 1.537, rpm=1, hz=1)


def test_a2_multiples_input_accepts_bdf_or_bsf():
    common = {"ftf": 0.39828, "bpfo": 3.5848, "bpfi": 5.4152}
    with_bdf = one_bearing(29.95, **common, bdf=4.7135)
    with_bsf = one_bearing(29.95, **common, bsf=2.35675)
    assert mf.lines(with_bdf) == mf.lines(with_bsf)
