"""Shared chart style, in the manner of figures in an academic finance working paper.

Computer Modern type to match the report's Latin Modern text, a full black frame with
inward ticks on all four sides and no grid. Colour is mostly Imperial navy and grey, with
one orange accent for the series a figure is about. Each series also has its own line
style and marker, so every figure still reads when printed in black and white.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cycler import cycler

NAVY = "#002147"    # Imperial navy: the main series
ORANGE = "#D24000"  # the one accent: the series or event a figure highlights
GREY = "#8C8C8C"    # a third series and reference marks
LIGHT = "#C8C8C8"   # context drawn behind the data, such as the other months
BAND = "#E6E6E6"    # confidence bands and shaded periods
INK = "#000000"     # frame, zero lines and fitted lines
MUTED = "#404040"   # annotation text

# (colour, line style, marker, filled marker) for the first, second and third series
SERIES = [(NAVY, "-", "o", True), (ORANGE, "--", "s", False), (GREY, ":", "^", True)]


def line_kw(i: int, ms: float = 3.5) -> dict:
    """Plot keywords for series i: colour, dash, marker, and an open marker for the second series."""
    colour, ls, marker, filled = SERIES[i]
    return dict(color=colour, ls=ls, marker=marker, ms=ms, mfc=colour if filled else "white", mec=colour, mew=0.9)


def panel(ax, i: int, text: str) -> None:
    """Title a subplot as 'Panel A: text', 'Panel B: text' and so on."""
    ax.set_title(f"Panel {'ABCDEF'[i]}: {text}")


def zero(ax, axis: str = "y") -> None:
    """A thin black line at zero."""
    (ax.axhline if axis == "y" else ax.axvline)(0, color=INK, lw=0.5, zorder=1)


def apply() -> None:
    """Set matplotlib's defaults so every chart in the report looks the same."""
    plt.rcParams.update({
        "font.family": ["cmr10", "STIXGeneral"], "mathtext.fontset": "cm", "axes.formatter.use_mathtext": True,
        "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "axes.titleweight": "normal",
        "axes.titlelocation": "center", "axes.titlepad": 5, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": INK, "axes.linewidth": 0.6,
        "xtick.color": INK, "ytick.color": INK, "xtick.direction": "in", "ytick.direction": "in",
        "xtick.top": True, "ytick.right": True, "xtick.major.size": 3.5, "ytick.major.size": 3.5,
        "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.grid": False,
        "axes.prop_cycle": cycler(color=[NAVY, ORANGE, GREY]), "lines.linewidth": 1.1, "lines.markersize": 3.5,
        "errorbar.capsize": 2, "legend.frameon": True, "legend.fancybox": False, "legend.edgecolor": INK,
        "legend.framealpha": 1, "legend.fontsize": 8, "legend.handlelength": 2.6, "legend.borderpad": 0.4,
        "patch.linewidth": 0.5, "hatch.linewidth": 0.5, "pdf.fonttype": 42,
    })
