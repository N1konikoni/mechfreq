"""Annotated spectrum plot. The only module that touches matplotlib, and only inside `plot()`,
so `import mechfreq` works without a display and without importing matplotlib."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

import numpy as np
from numpy.typing import NDArray

from .dsp import Match, Spectrum

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.text import Annotation

PALETTE = (
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#bcbd22", "#17becf",
    "#aec7e8", "#ffbb78", "#98df8a", "#ff9896", "#c5b0d5", "#c49c94", "#f7b6d2", "#dbdb8d", "#9edae5",
)
"""tab20 without its grey pair, which is too close to the grey spectrum trace. The nine dark colours
come first (tab10's order), then their light partners, so up to 18 components get distinct colours."""

RISE_PT = 12.0
"""Height of a label's bottom edge above its marker; the leader line spans it."""
GAP_PT = 1.0
"""Smallest horizontal gap between two label boxes."""
BOX_PAD_PT = 0.8
"""Padding of the white box behind each label, which keeps the dotted lines from cutting through its text."""
TOP_PAD_PT = 4.0
"""Smallest gap between the highest label and the top of the axes, which keeps labels off the title."""
SIZE_SLACK = 0.1
"""Fraction added to each measured label box. Text extents do not scale exactly with dpi (label
heights differ by up to 6 % between 60 and 300 dpi with matplotlib 3.11), and a figure laid out
at one dpi is often saved at another."""


def peaks(matches: Iterable[Match]) -> list[list[Match]]:
    """Present matches grouped by found bin, in frequency order, each group nearest line first
    (smallest |line.hz - found_hz|, ties in input order). plot() draws one marker and label per group,
    and `annotate` prints one row per group, so a line that only borrows a neighbour's peak is never
    shown as a finding of its own."""
    by_bin: dict[float, list[Match]] = {}
    for m in matches:
        if m.present:
            by_bin.setdefault(m.found_hz, []).append(m)
    return [sorted(group, key=lambda m: abs(m.line.hz - hz)) for hz, group in sorted(by_bin.items())]


def plot(spec: Spectrum, matches: Sequence[Match], *, ax: Axes | None = None,
         fmax: float | None = None, title: str | None = None, logy: bool = False) -> Axes:
    """Amplitude spectrum with every expected line marked.

    - Each match draws a vertical line at line.hz, one colour per component, faint when
      absent and solid when present.
    - Present matches get a marker at (found_hz, amplitude) and the line's label, rotated.
      Matches found in the same bin share one marker and one annotation listing their labels
      in peaks() order, coloured by the nearest line's component.
    - Labels are moved sideways as little as possible so their boxes do not overlap, each with a
      thin leader line back to its marker, and the amplitude axis gets enough headroom to keep
      every label inside the axes, clear of the title. Both are computed from the figure's size
      and dpi when plot() runs. Saving at another dpi keeps them; resizing the figure afterwards
      can make labels overlap again, so for another size pass `ax` from a figure of that size.
      Labels wider in total than the axes are spaced evenly and do overlap. A white box behind
      each label keeps the dotted lines from cutting through its text.
    - logy draws the amplitude on a log axis, so weak lines next to strong ones stay visible.
    - Legend: one entry per component. x-axis limited to [0, fmax or spec.fmax].
    Returns the Axes; the caller saves or shows the figure (`ax.figure.savefig(...)`).
    """
    # pyplot keeps global figure state and picks a GUI backend; a bare Figure works headless.
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D

    if ax is None:
        ax = Figure(figsize=(11, 4.5), layout="constrained").add_subplot()
    top = spec.fmax if fmax is None else fmax
    sel = spec.hz <= top
    amp = spec.amplitude[sel]
    ax.plot(spec.hz[sel], amp, lw=0.7, color="0.35")

    shown = [m for m in matches if m.line.hz <= top]
    colour = {c: PALETTE[i % len(PALETTE)] for i, c in enumerate(dict.fromkeys(m.line.component for m in shown))}
    for m in shown:
        ax.axvline(m.line.hz, ls=":", lw=0.8, color=colour[m.line.component], alpha=0.9 if m.present else 0.25)
    box = dict(fc="white", ec="none", alpha=0.85, pad=BOX_PAD_PT)
    labels = []
    for group in peaks(shown):
        near = group[0]
        c = colour[near.line.component]
        ax.plot(near.found_hz, near.amplitude, "v", color=c, ms=5)
        labels.append(ax.annotate(
            "\n".join(m.line.label for m in group), (near.found_hz, near.amplitude), xytext=(0, RISE_PT),
            textcoords="offset points", rotation=90, fontsize=7, ha="center", va="bottom",
            multialignment="left", color=c, bbox=box, in_layout=False,
            arrowprops=dict(arrowstyle="-", lw=0.5, color=c, shrinkA=0, shrinkB=4, relpos=(0.5, 0.0))))

    if colour:
        handles = [Line2D([], [], color=c, lw=1.5, label=name) for name, c in colour.items()]
        ax.legend(handles=handles, fontsize=7, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.set_xlim(0, top)
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel("Amplitude")
    if title:
        ax.set_title(title)
    if amp.size:
        _fit_labels(ax, labels, amp, logy)
    return ax


def _fit_labels(ax: Axes, labels: list[Annotation], amp: NDArray[np.float64], logy: bool) -> None:
    """Set the amplitude range so every label fits under the top of the axes, then move each label
    sideways (an x offset in points from its marker) so no two label boxes overlap.
    A label is measured by its white box, since an Annotation's own extent includes its leader line.

    With f the axis scale (identity or log10), b the bottom of the axis and H the axes height in
    pixels, a label of height h (its box plus SIZE_SLACK) above a peak of amplitude a fits when
    f(top) - f(b) >= (f(a) - f(b)) * H / (H - rise - pad - h). The denominator is kept at 0.2 H or
    more, so a label nearly as tall as the axes sticks out at the top instead of flattening the plot.
    Setting the range changes the tick labels, and a new layout can change H, so the range is
    recomputed until H holds still. The label boxes themselves do not depend on the range.
    """
    fig = ax.figure.figure  # the root Figure, also for an Axes inside a SubFigure
    pt = fig.dpi / 72
    if logy:
        pos = amp[amp > 0]
        if not pos.size:
            return
        bottom = float(np.percentile(pos, 1)) / 2
        f, f_inv = np.log10, lambda v: 10.0 ** v
    else:
        bottom = 0.0
        f, f_inv = (lambda v: v), (lambda v: v)

    fig.draw_without_rendering()
    size = [t.get_bbox_patch().get_window_extent() for t in labels]
    for _ in range(5):
        height = ax.get_window_extent().height
        need = [1.1 * (f(float(amp.max())) - f(bottom))]
        for t, s in zip(labels, size):
            room = height - (RISE_PT + TOP_PAD_PT) * pt - (1 + SIZE_SLACK) * s.height
            need.append((f(t.xy[1]) - f(bottom)) * height / max(room, 0.2 * height))
        ax.set_ylim(bottom, f_inv(f(bottom) + max(need)) or 1.0)
        fig.draw_without_rendering()
        if ax.get_window_extent().height == height:
            break
    if not labels:
        return

    box = ax.get_window_extent()
    marker_x = ax.transData.transform([t.xy for t in labels])[:, 0]
    width = np.array([(1 + SIZE_SLACK) * s.width for s in size])
    centre = _spread(marker_x, width, box.x0, box.x1, GAP_PT * pt)
    for t, dx in zip(labels, (centre - marker_x) / pt):
        t.xyann = (float(dx), RISE_PT)


def _spread(want: NDArray[np.float64], width: NDArray[np.float64], lo: float, hi: float,
            gap: float) -> NDArray[np.float64]:
    """Centres closest to `want` (sorted; least squares) such that neighbouring boxes of the given
    widths are at least `gap` apart and every box lies inside [lo, hi].

    With off_i the distance from box 0 to box i when packed tight, the constraint is that
    want_i - off_i never decreases: isotonic regression, solved by pooling adjacent violators
    into their mean, then clipped to the bounds. Boxes too wide to fit are spaced evenly.
    """
    off = np.concatenate(([0.0], np.cumsum((width[:-1] + width[1:]) / 2 + gap)))
    first, last = lo + width[0] / 2, hi - width[-1] / 2
    if last - first < off[-1]:
        return np.linspace(first, last, want.size)
    means: list[float] = []
    counts: list[int] = []
    for v in want - off:
        means.append(float(v))
        counts.append(1)
        while len(means) > 1 and means[-2] > means[-1]:
            m, n = means.pop(), counts.pop()
            means[-1] = (means[-1] * counts[-1] + m * n) / (counts[-1] + n)
            counts[-1] += n
    return np.clip(np.repeat(means, counts), first, last - off[-1]) + off
