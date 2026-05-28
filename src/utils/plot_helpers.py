"""
src/utils/plot_helpers.py
─────────────────────────────────────────────────────────────────
Shared plotting utilities:
  • setup_style()       — apply global MPL dark theme
  • styled_bar()        — premium bar chart wrapper
  • add_value_labels()  — annotate bars
  • save_figure()       — save with consistent settings
  • watermark()         — add "IPL Crunch '26" stamp
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import matplotlib
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mticker
import numpy as np
from configs.config import PALETTE, MPL_RC, SAVE_DPI, FIGURES_DIR, CHARTS_DIR


# ─────────────────────────────────────────────────────────────────
# GLOBAL STYLE
# ─────────────────────────────────────────────────────────────────

def setup_style():
    """Apply the premium dark-mode IPL analytics theme globally."""
    matplotlib.rcParams.update(MPL_RC)
    plt.rcParams.update(MPL_RC)


# ─────────────────────────────────────────────────────────────────
# VALUE LABELS ON BARS
# ─────────────────────────────────────────────────────────────────

def add_value_labels(
    ax,
    fmt: str = "{:.1f}",
    color: str = None,
    fontsize: int = 11,
    padding: float = 0.5,
    suffix: str = "",
    ha: str = "center",
):
    """Annotate each bar (vertical or horizontal) with its value."""
    color = color or PALETTE["text_primary"]
    for patch in ax.patches:
        w = patch.get_width()
        h = patch.get_height()
        x = patch.get_x()
        y = patch.get_y()

        # Detect orientation
        if h > w * 2:  # vertical bar
            val = h
            ax.text(
                x + w / 2,
                y + h + padding,
                fmt.format(val) + suffix,
                ha=ha, va="bottom",
                color=color, fontsize=fontsize, fontweight="bold",
            )
        else:           # horizontal bar
            val = w
            ax.text(
                x + w + padding,
                y + h / 2,
                fmt.format(val) + suffix,
                ha="left", va="center",
                color=color, fontsize=fontsize, fontweight="bold",
            )


# ─────────────────────────────────────────────────────────────────
# WATERMARK
# ─────────────────────────────────────────────────────────────────

def watermark(fig, text: str = "IPL Crunch '26 | @AnalyticsEdge"):
    """Add a subtle watermark at the bottom of the figure."""
    fig.text(
        0.99, 0.005, text,
        ha="right", va="bottom",
        fontsize=8, color=PALETTE["text_muted"], alpha=0.6,
        style="italic",
    )


# ─────────────────────────────────────────────────────────────────
# FIGURE CREATION HELPER
# ─────────────────────────────────────────────────────────────────

def new_fig(figsize=(12, 6), title: str = "", subtitle: str = ""):
    """Create a figure with the dark background and optional title block."""
    setup_style()
    fig, ax = plt.subplots(figsize=figsize, facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    if title:
        fig.suptitle(
            title, fontsize=17, fontweight="bold",
            color=PALETTE["accent_gold"], y=0.98,
        )
    if subtitle:
        fig.text(
            0.5, 0.91, subtitle,
            ha="center", fontsize=11,
            color=PALETTE["text_muted"], style="italic",
        )
    watermark(fig)
    return fig, ax


def new_fig_multi(nrows=1, ncols=2, figsize=(16, 6), title="", subtitle=""):
    """Multi-panel figure."""
    setup_style()
    fig, axes = plt.subplots(
        nrows, ncols, figsize=figsize,
        facecolor=PALETTE["bg_dark"],
    )
    for ax in np.array(axes).flatten():
        ax.set_facecolor(PALETTE["bg_card"])

    if title:
        fig.suptitle(
            title, fontsize=17, fontweight="bold",
            color=PALETTE["accent_gold"], y=1.02,
        )
    if subtitle:
        fig.text(
            0.5, 0.96, subtitle,
            ha="center", fontsize=10,
            color=PALETTE["text_muted"], style="italic",
        )
    watermark(fig)
    return fig, axes


# ─────────────────────────────────────────────────────────────────
# SAVE HELPER
# ─────────────────────────────────────────────────────────────────

def save_fig(fig, filename: str, subdir: str = "figures"):
    """Save figure to reports/figures or outputs/charts."""
    out_dir = FIGURES_DIR if subdir == "figures" else CHARTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    fig.savefig(str(path), dpi=SAVE_DPI, bbox_inches="tight",
                facecolor=PALETTE["bg_dark"])
    print(f"  ✓ Saved → {path}")
    return path


# ─────────────────────────────────────────────────────────────────
# LEGEND PATCH BUILDER
# ─────────────────────────────────────────────────────────────────

def make_legend_patches(labels_colors: dict) -> list:
    return [
        mpatches.Patch(color=c, label=l)
        for l, c in labels_colors.items()
    ]


# ─────────────────────────────────────────────────────────────────
# SPINE CLEANUP
# ─────────────────────────────────────────────────────────────────

def clean_spines(ax, keep=("left",)):
    """Remove all spines except the ones in `keep`."""
    for spine in ax.spines.values():
        spine.set_visible(False)
    for side in keep:
        ax.spines[side].set_visible(True)
        ax.spines[side].set_color(PALETTE["grid_line"])
        ax.spines[side].set_linewidth(0.8)
