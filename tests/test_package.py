"""A9: the package imports and plots with only numpy, scipy and matplotlib, and keeps them where they belong."""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import numpy as np

import mechfreq as mf
from mechfreq.dsp import Match, Spectrum
from mechfreq.frequencies import FreqLine, Kind

REPO = Path(__file__).resolve().parent.parent
PACKAGE = REPO / "mechfreq"
ALLOWED = {"numpy", "scipy", "matplotlib"}
STDLIB_ONLY = {"model.py", "frequencies.py"}


def third_party_imports(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found - set(sys.stdlib_module_names) - {"mechfreq"}


def run_python(code: str, env: dict[str, str] | None = None) -> str:
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, env=env)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def test_import_does_not_load_matplotlib():
    loaded = run_python("import sys, mechfreq\nprint(sorted(m for m in sys.modules if m.split('.')[0] == 'matplotlib'))")
    assert loaded == "[]"


def test_third_party_imports_are_declared():
    modules = sorted(PACKAGE.glob("*.py"))
    assert {p.name for p in modules} >= {"model.py", "frequencies.py", "dsp.py", "fileio.py", "plotting.py", "cli.py"}
    imports = {p.name: third_party_imports(p) for p in modules}
    for name, found in imports.items():
        assert found <= ALLOWED, f"{name} imports {sorted(found - ALLOWED)}"
        if name != "plotting.py":
            assert "matplotlib" not in found, f"{name} imports matplotlib"
        if name in STDLIB_ONLY:
            assert not found, f"{name} must be standard library only, imports {sorted(found)}"

    with open(REPO / "pyproject.toml", "rb") as fh:
        deps = tomllib.load(fh)["project"]["dependencies"]
    assert {re.split(r"[\s<>=!~;\[]", d, maxsplit=1)[0] for d in deps} == ALLOWED


def hand_built() -> tuple[Spectrum, list[Match]]:
    fs, n = 1000.0, 4000
    hz = np.arange(n // 2 + 1) * fs / n
    psd = np.full(hz.size, 1e-6)
    psd[np.searchsorted(hz, 50.0)] = 0.5
    line = lambda comp, kind, f: FreqLine(comp, kind, 1, 0, None, f, f / 25.0)
    matches = [
        Match(line("brg", Kind.BPFO, 50.0), 50.0, 0.5, 30.0, True),
        Match(line("brg", Kind.BPFI, 120.0), 120.25, 0.01, 2.0, False),
        Match(line("shaft", Kind.SHAFT, 25.0), 25.0, 0.01, 1.0, False),
        Match(line("stage1", Kind.HTF, 0.1), float("nan"), float("nan"), float("nan"), False),
        Match(line("shaft", Kind.SHAFT, 450.0), 450.0, 0.01, 1.0, False),
    ]
    return Spectrum(hz, psd, 1.5 * fs / n), matches


def test_plot_marks_lines_and_labels_present_ones():
    spec, matches = hand_built()
    ax = mf.plot(spec, matches, fmax=200, title="hand-built")
    assert ax.get_xlim() == (0.0, 200.0)
    assert ax.get_title() == "hand-built"
    vlines = sorted(round(l.get_xdata()[0], 6) for l in ax.lines if l.get_linestyle() == ":")
    assert vlines == [0.1, 25.0, 50.0, 120.0]
    assert [t.get_text() for t in ax.texts] == ["brg 1xBPFO"]
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["brg", "shaft", "stage1"]


def test_plot_one_annotation_per_found_bin_closest_first():
    spec, _ = hand_built()
    far = FreqLine("stage1", Kind.GMF, 1, 0, None, 50.4, 2.016)
    near = FreqLine("brg", Kind.BPFO, 1, 0, None, 49.9, 1.996)
    ax = mf.plot(spec, [Match(far, 50.0, 0.5, 30.0, True), Match(near, 50.0, 0.5, 30.0, True)], fmax=200)
    assert [t.get_text() for t in ax.texts] == ["brg 1xBPFO\nstage1 1xGMF"]
    markers = [l for l in ax.lines if l.get_marker() == "v"]
    assert len(markers) == 1
    brg = next(h for h in ax.get_legend().legend_handles if h.get_label() == "brg")
    assert markers[0].get_color() == ax.texts[0].get_color() == brg.get_color()
    assert sorted(round(l.get_xdata()[0], 6) for l in ax.lines if l.get_linestyle() == ":") == [49.9, 50.4]


def test_plot_palette_skips_grey():
    from matplotlib.colors import to_hex

    spec, _ = hand_built()
    lines = [FreqLine(f"c{i}", Kind.SHAFT, 1, 0, None, 10.0 + i, 1.0) for i in range(10)]
    ax = mf.plot(spec, [Match(x, x.hz, 0.01, 1.0, False) for x in lines], fmax=200)
    colours = [to_hex(h.get_color()) for h in ax.get_legend().legend_handles]
    assert len(colours) == 10 and to_hex("C7") not in colours


def test_plot_into_given_axes():
    from matplotlib.figure import Figure

    spec, matches = hand_built()
    given = Figure().add_subplot()
    assert mf.plot(spec, matches, ax=given) is given
    assert given.get_xlim() == (0.0, spec.fmax)


def test_plot_is_headless_without_pyplot(tmp_path):
    png = tmp_path / "plot.png"
    code = (
        "import sys, numpy as np, mechfreq as mf\n"
        "from mechfreq.dsp import Match, Spectrum\n"
        "from mechfreq.frequencies import FreqLine, Kind\n"
        "hz = np.arange(501) * 0.5\n"
        "psd = np.full(hz.size, 1e-6); psd[100] = 0.5\n"
        "line = FreqLine('brg', Kind.BPFO, 1, 0, None, 50.0, 2.0)\n"
        f"mf.plot(Spectrum(hz, psd, 0.75), [Match(line, 50.0, 0.6, 30.0, True)]).figure.savefig({str(png)!r})\n"
        "print('matplotlib.pyplot' in sys.modules)\n"
    )
    env = {k: v for k, v in os.environ.items() if k != "MPLBACKEND"}
    assert run_python(code, env) == "False"
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
