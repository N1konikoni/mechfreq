"""tools/validate_public.py: its rules on made-up rows and files, and the published tables against the published CSV."""

from __future__ import annotations

import re
import sys
from collections import Counter

import numpy as np
import pytest
import scipy.io
from conftest import DATA, REPO

import mechfreq as mf

sys.path.insert(0, str(REPO / "tools"))
import validate_public as v

RESULTS = REPO / "docs" / "validation_results.csv"
CWRU_6205, CWRU_6203 = v.GEOMETRY["cwru-6205"], v.GEOMETRY["cwru-6203"]


def recording(file: str, channel: str = "", test: str | None = None) -> v.Recording:
    (rec,) = (r for r in v.recordings() if r.file == file and r.channel == channel and (test is None or r.test == test))
    return rec


def test_recordings_are_the_ones_described():
    recs = v.recordings()
    assert Counter(r.test for r in recs) == {"CWRU": 113, "HUST": 57, "HUST, paper dimensions": 57, "UORED": 35}
    assert len({(r.test, r.file, r.channel) for r in recs}) == len(recs)
    bearings = Counter((test, truth) for test, truth, _ in {(r.test, r.truth, r.bearing) for r in recs})
    assert [bearings["CWRU", t] for t in ("healthy", *v.PARTS)] == [2, 6, 7, 7]
    assert [bearings["HUST", t] for t in ("healthy", *v.PARTS)] == [5, 5, 5, 4]
    assert [bearings["UORED", t] for t in ("healthy", *v.PARTS)] == [20, 5, 5, 5]
    assert set(v.uored_rpm()) == {r.file for r in recs if r.rig == "uored"}


def test_fault_orders_match_the_cwru_table():
    table = {CWRU_6205: (3.5848, 5.4152, 4.7135), CWRU_6203: (3.0530, 4.9469, 3.9874)}
    for geometry, multiples in table.items():
        assert v.fault_orders(geometry).reshape(3, 3)[:, 0] == pytest.approx(multiples, rel=5e-4)


def test_wrong_geometries_miss_every_true_window():
    for kind, draws in v.controls().items():
        assert len(draws) == v.DRAWS
        for true in v.fault_orders(v.GEOMETRY[kind]):
            for wrong in map(v.fault_orders, draws):
                assert np.all((wrong * 1.01 < true * 0.99) | (wrong * 0.99 > true * 1.01))
    assert v.controls() == v.controls()


def test_judge_names_the_outer_race_of_the_simulated_recording():
    spec = mf.envelope_spectrum(mf.read_signal(DATA / "a5_outer_race.csv"), band=v.BAND)
    right, wrong = v.judge(spec, 1797 / 60, [CWRU_6205, (7, 0.3, 1.0)])
    assert right.named == "outer" and right.present["outer"] >= 2
    assert right.db["outer"] == max(right.db.values()) > wrong.db["outer"]


def test_score_uses_carriers_and_counts_sidebands_apart():
    lines = mf.lines(mf.bearing_machine(*CWRU_6205, hz=30.0))
    level = {mf.Kind.BPFO: 10.0, mf.Kind.BPFI: 12.0, mf.Kind.BDF: 20.0}
    matches = [mf.Match(ln, ln.hz, 1.0, 60.0 if ln.sideband else level.get(ln.kind, 90.0), ln.sideband != 0)
               for ln in lines]
    got = v.score(matches)
    assert got.db == {"outer": 10.0, "inner": 12.0, "ball": 20.0} and got.named == "ball"
    assert got.present == {"outer": 0, "inner": 0, "ball": 0} and got.sidebands == 12


def test_bearing_counts_need_most_recordings_for_good_and_one_for_bad():
    rows = [{"bearing": b, "named": n, "truth": "outer"} for b, n in
            (("a", "outer"), ("a", "outer"), ("a", "ball"), ("b", "outer"), ("b", "inner"), ("c", "ball"))]
    assert v.tally(rows, v.named_right, v.most) == (3, 6, 1, 3)
    assert v.tally(rows, v.named_right, any) == (3, 6, 2, 3)


def test_line_order_finds_a_line_the_match_window_misses():
    fs, shaft_hz = 1000.0, 20.0
    t = np.arange(20_000) / fs
    x = np.sin(2 * np.pi * 1.02 * 3.05 * shaft_hz * t) + np.random.default_rng(0).normal(0, 0.1, t.size)
    spec = mf.spectrum(mf.Signal(x, fs))
    assert v.line_order(spec, shaft_hz, 3.05) == pytest.approx(3.111, abs=2e-3)
    assert v.line_order(spec, shaft_hz, 5.0) == ""


def test_reader_applies_the_corrections(tmp_path):
    def save(name: str, **variables) -> v.Path:
        scipy.io.savemat(tmp_path / name, variables)
        return tmp_path / name

    a, b = np.arange(100.0), -np.arange(100.0)

    sig, hz = v.read(recording("99.mat", "FE"), save("99.mat", X098_FE_time=a, X099_FE_time=b))
    assert sig.fs == 48_000 and np.array_equal(sig.x, b) and hz * 60 == pytest.approx(1750)

    sig, hz = v.read(recording("105.mat", "DE"), save("105.mat", X105_DE_time=a, X105_FE_time=b, X105RPM=1796))
    assert sig.fs == 12_000 and np.array_equal(sig.x, a) and hz * 60 == pytest.approx(1796)

    _, hz = v.read(recording("158.mat", "DE"), save("158.mat", X158_DE_time=a, X158RPM=1773))
    assert hz * 60 == pytest.approx(1797)

    sig, hz = v.read(recording("3001.mat", "DE"), save("3001.mat", X056_DE_time=a, X056_FE_time=b))
    assert np.array_equal(sig.x, a) and hz * 60 == pytest.approx(1797)

    sig, hz = v.read(recording("I400.mat", test="HUST"), save("I400.mat", data=a, fs=24.9))
    assert sig.fs == 51_200 and hz == pytest.approx(24.9)

    table = np.column_stack([a, b, np.r_[2190.0, np.zeros(99)]])
    sig, hz = v.read(recording("O_7_2.mat"), save("O_7_2.mat", O_7_2=table))
    assert sig.fs == 42_000 and np.array_equal(sig.x, a) and hz * 60 == pytest.approx(1783)


def test_missing_files_are_named(tmp_path):
    with pytest.raises(SystemExit, match=r"109 CWRU files missing: 100\.mat(.|\n)*57 HUST(.|\n)*35 UORED"):
        v.find(v.recordings(), {rig: tmp_path for rig in v.RIGS})


def test_published_tables_come_from_the_published_csv():
    rows = v.read_rows(RESULTS)
    assert [(r["test"], r["file"], r["channel"], r["bearing"], r["truth"]) for r in rows] == [
        (r.test, r.file, r.channel, r.bearing, r.truth) for r in v.recordings()]
    assert all(len(r["wrong_named"]) == len(r["wrong_present"]) == v.DRAWS for r in rows)
    text = (REPO / "docs" / "VALIDATION.md").read_text(encoding="utf-8")
    blocks = [b for b in v.tables(rows).split("\n\n") if b.startswith("|")]
    assert len(blocks) == 4
    for block in blocks:
        assert block in text


def test_documents_quote_the_published_counts():
    rows = v.read_rows(RESULTS)
    guide, english, chinese = ((REPO / f).read_text(encoding="utf-8") for f in ("docs/guide.md", "README.md", "README.zh-CN.md"))
    (guide_row,) = re.findall(r"^\| Real recordings \|.*$", guide, flags=re.M)

    def counts(test: str, healthy: bool, rule) -> tuple[int, int]:
        some = [r for r in rows if r["test"] == test and (r["truth"] == "healthy") == healthy]
        return v.tally(some, rule, any)[:2]

    named = {test: counts(test, False, v.named_right) for test in v.TESTS}
    for test, (a, n) in named.items():
        assert f"{a} of {n}" in guide_row, test
    assert "{} of {}".format(*named["HUST"]) in english and "{}/{}".format(*named["HUST"]) in chinese

    healthy = {test: counts(test, True, v.other_present) for test in ("CWRU", "HUST, paper dimensions", "UORED")}
    assert "{} of {}, {} of {} and {} of {} recordings of healthy".format(*sum(healthy.values(), ())) in guide_row
    for test, (a, n) in healthy.items():
        draws = [letter == r["truth"][0] for r in rows if r["test"] == test and r["truth"] != "healthy" for letter in r["wrong_named"]]
        for text, of in ((english, " of "), (chinese, "/")):
            right = "**{}{}{}**".format(named[test][0], of, named[test][1])
            wrong = f"{100 * sum(draws) / len(draws):.0f} %"
            (row,) = re.findall(rf"^\| {test.split(',')[0]} \|.*$", text, flags=re.M)
            assert row.endswith(f"| {right} | {wrong} | {a}{of}{n} |"), row
