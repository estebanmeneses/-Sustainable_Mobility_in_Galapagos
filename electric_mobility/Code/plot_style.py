"""Shared figure style for journal submission (Elsevier artwork guidelines).

Figures are sized to the standard column widths (90, 140 or 190 mm) and at
most 240 mm high, use a sans-serif font (axis labels 8 pt, ticks and legends
7 pt) and colour-vision-deficiency-safe colours (Okabe-Ito for categories,
a single blue ramp for scenarios). Figures carry no title; panels are
labelled (a), (b), ... at the top left. Each figure is saved as a vector PDF
with embedded fonts and as a 600 dpi PNG.
"""
import os

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter

MM = 1 / 25.4   # inches per millimetre

WIDTH_SINGLE = 90 * MM
WIDTH_MEDIUM = 140 * MM
WIDTH_DOUBLE = 190 * MM
MAX_HEIGHT_MM = 240

FONT_SIZE       = 8   # axis labels
FONT_SIZE_SMALL = 7   # ticks, legends, panel labels
DPI             = 600
PAD_INCHES      = 0.02

# Okabe-Ito categorical palette (yellow is left out: too light on white).
OKABE_ITO = {
    "black":          "#000000",
    "orange":         "#E69F00",
    "sky_blue":       "#56B4E9",
    "bluish_green":   "#009E73",
    "blue":           "#0072B2",
    "vermillion":     "#D55E00",
    "reddish_purple": "#CC79A7",
}

INK       = "#000000"
INK_MUTED = "#4d4d4d"
GRID      = "#e0e0e0"
AXIS      = "#000000"

# Scenarios: one hue from light to dark, plus a line style for greyscale.
SCENARIO_COLORS     = {"Low": "#9ECAE1", "Medium": "#4292C6", "High": "#08306B"}
SCENARIO_LINESTYLES = {"Low": "-", "Medium": "--", "High": ":"}

# Vehicle colours, in stacking order. Vermillion and bluish green are never adjacent.
VEHICLE_COLORS = {
    "SUV":            OKABE_ITO["blue"],
    "Truck":          OKABE_ITO["vermillion"],
    "PickUp":         OKABE_ITO["sky_blue"],
    "Bus":            OKABE_ITO["orange"],
    "Motorcycle":     OKABE_ITO["reddish_purple"],
    "Micromobilidad": OKABE_ITO["bluish_green"],
}

SPEED_COLOR         = INK
TRACTION_COLOR      = OKABE_ITO["blue"]
REGEN_COLOR         = OKABE_ITO["vermillion"]
GRID_COLOR          = OKABE_ITO["orange"]
SOC_COLOR           = OKABE_ITO["blue"]
SOC_NO_CHARGE_COLOR = OKABE_ITO["vermillion"]

LINE_THIN   = 0.5   # dense 1 s series
LINE_NORMAL = 1.0   # summary curves


def apply() -> None:
    mpl.rcParams.update({
        "font.family":       "sans-serif",
        "font.sans-serif":   ["Arial", "Helvetica", "Liberation Sans", "DejaVu Sans"],
        "font.size":         FONT_SIZE_SMALL,
        "axes.titlesize":    FONT_SIZE_SMALL,
        "axes.titleweight":  "bold",
        "axes.titlelocation": "left",
        "axes.labelsize":    FONT_SIZE,
        "xtick.labelsize":   FONT_SIZE_SMALL,
        "ytick.labelsize":   FONT_SIZE_SMALL,
        "legend.fontsize":   FONT_SIZE_SMALL,
        "legend.title_fontsize": FONT_SIZE_SMALL,
        "legend.frameon":    False,
        "legend.handlelength": 2.4,
        "text.color":        INK,
        "axes.labelcolor":   INK,
        "axes.edgecolor":    AXIS,
        "axes.linewidth":    0.6,
        "axes.spines.top":   False,
        "axes.spines.right": False,
        "axes.grid":         True,
        "axes.grid.axis":    "y",
        "axes.axisbelow":    True,
        "grid.color":        GRID,
        "grid.linewidth":    0.5,
        "grid.linestyle":    "-",
        "xtick.color":       AXIS,
        "ytick.color":       AXIS,
        "xtick.labelcolor":  INK,
        "ytick.labelcolor":  INK,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.minor.width": 0.5,
        "xtick.major.size":  2.5,
        "ytick.major.size":  2.5,
        "xtick.minor.size":  1.5,
        "lines.linewidth":   LINE_NORMAL,
        "patch.linewidth":   0.5,
        "figure.facecolor":  "white",
        "axes.facecolor":    "white",
        "savefig.facecolor": "white",
        "figure.dpi":        100,
        "savefig.dpi":       DPI,   # also used for rasterized artists inside PDFs
        "pdf.fonttype":      42,    # embed TrueType fonts so text stays editable
        "ps.fonttype":       42,
        "path.simplify":     True,
        # Constrained-layout padding equals the 0.02 in outer margin, so the
        # saved file keeps the exact column width.
        "figure.constrained_layout.w_pad": PAD_INCHES,
        "figure.constrained_layout.h_pad": PAD_INCHES,
    })


def figure(width: float, height_mm: float, nrows: int = 1, ncols: int = 1, **kwargs):
    """Creates a figure of the given width (inches) and height (mm)."""
    if height_mm > MAX_HEIGHT_MM:
        raise ValueError(f"Figure height {height_mm} mm exceeds {MAX_HEIGHT_MM} mm")
    return plt.subplots(nrows, ncols, figsize=(width, height_mm * MM),
                        layout="constrained", **kwargs)


def _hour_label(value, _pos) -> str:
    return f"{int(round(value)):02d}"


def time_axis(ax, start: float = 0, end: float = 24, step: int = 3,
              minor_step: float = 1) -> None:
    """Formats an x-axis in hours of the day, labelled 00, 03, ..., 24."""
    ax.set_xlim(start, end)
    ax.set_xticks(np.arange(start, end + 0.01, step))
    ax.set_xticks(np.arange(start, end + 0.01, minor_step), minor=True)
    ax.xaxis.set_major_formatter(FuncFormatter(_hour_label))
    if ax.get_subplotspec().is_last_row():
        ax.set_xlabel("Time [h]")


def band_labels(band_hours: int = 3) -> list:
    """Labels for the daily time bands: 00–03, 03–06, ..."""
    return [f"{h:02d}–{h + band_hours:02d}" for h in range(0, 24, band_hours)]


def change_points(*series) -> np.ndarray:
    """Indices needed to draw piecewise-constant series exactly.

    Keeps the first and last sample and the samples on both sides of every
    change, which removes the long constant stretches from vector output.
    """
    stacked = np.vstack(series)
    changed = np.any(np.diff(stacked, axis=1) != 0, axis=0)
    idx = np.flatnonzero(changed)
    keep = np.unique(np.concatenate(([0, stacked.shape[1] - 1], idx, idx + 1)))
    return keep


def panel_label(ax, label: str, text: str = "") -> None:
    """Writes a panel label such as '(a)' or '(a) Santa Cruz' at the top left of the axes."""
    ax.set_title(f"({label}) {text}".strip(), loc="left", pad=3)


def legend_below(fig, handles=None, labels=None, ncols: int = 3, **kwargs):
    """Places a frameless figure legend under the axes."""
    if handles is None:
        handles, labels = fig.axes[0].get_legend_handles_labels()
    return fig.legend(handles, labels, loc="outside lower center", ncols=ncols, **kwargs)


def save(fig, save_path: str) -> None:
    """Saves the figure as vector PDF and 600 dpi PNG next to each other."""
    base, _ = os.path.splitext(save_path)
    fig.savefig(base + ".pdf")
    fig.savefig(base + ".png")
    plt.close(fig)


apply()
