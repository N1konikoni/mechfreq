"""Annotated spectrum plot. The only module that touches matplotlib, and only inside `plot()`,
so `import mechfreq` works without a display and without importing matplotlib."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from .dsp import Match, Spectrum

if TYPE_CHECKING:
    from matplotlib.axes import Axes

PALETTE = tuple(f"C{i}" for i in range(10) if i != 7)
"""tab10 without C7, whose grey is too close to the grey spectrum trace."""


def plot(spec: Spectrum, matches: Sequence[Match], *, ax: Axes | None = None,
         fmax: float | None = None, title: str | None = None) -> Axes:
    """Amplitude spectrum with every expected line marked.

    - Each match draws a vertical line at line.hz, one colour per component, faint when
      absent and solid when present.
    - Present matches get a marker at (found_hz, amplitude) and the line's label, rotated.
      Matches found in the same bin share one marker and one annotation listing their labels,
      closest line (smallest |line.hz - found_hz|) first, coloured by the closest line's component.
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
    by_bin: dict[float, list[Match]] = {}
    for m in shown:
        ax.axvline(m.line.hz, ls=":", lw=0.8, color=colour[m.line.component], alpha=0.9 if m.present else 0.25)
        if m.present:
            by_bin.setdefault(m.found_hz, []).append(m)
    for found_hz, group in by_bin.items():
        group.sort(key=lambda m: abs(m.line.hz - found_hz))
        c = colour[group[0].line.component]
        ax.plot(found_hz, group[0].amplitude, "v", color=c, ms=5)
        ax.annotate("\n".join(m.line.label for m in group), (found_hz, group[0].amplitude), xytext=(0, 5),
                    textcoords="offset points", rotation=90, fontsize=7, ha="center", va="bottom",
                    multialignment="left", color=c)

    if colour:
        handles = [Line2D([], [], color=c, lw=1.5, label=name) for name, c in colour.items()]
        ax.legend(handles=handles, fontsize=7, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.set_xlim(0, top)
    if amp.size:
        ax.set_ylim(0, 1.5 * float(amp.max()) or 1.0)
    ax.set_xlabel("Frequency [Hz]")
    ax.set_ylabel("Amplitude")
    if title:
        ax.set_title(title)
    return ax
