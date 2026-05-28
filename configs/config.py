"""
IPL Crunch '26 — Central Configuration
All paths, constants, and style tokens live here.
Edit this file to adapt the pipeline to any environment.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_RAW       = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
DATA_INTERIM   = ROOT / "data" / "interim"

REPORTS_DIR    = ROOT / "reports"
FIGURES_DIR    = REPORTS_DIR / "figures"
TABLES_DIR     = REPORTS_DIR / "tables"
OUTPUTS_DIR    = ROOT / "outputs"
CHARTS_DIR     = OUTPUTS_DIR / "charts"

for d in [DATA_PROCESSED, DATA_INTERIM, FIGURES_DIR, TABLES_DIR, CHARTS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

FIVE_SEASONS = ["2022", "2023", "2024", "2025", "2026"]

POWERPLAY  = (1, 6)    # overs 1–6
MIDDLE     = (7, 15)   # overs 7–15
DEATH      = (16, 20)  # overs 16–20

PALETTE = {
    "bg_dark":      "#0D1117",
    "bg_card":      "#161B22",
    "accent_gold":  "#F0B429",
    "accent_blue":  "#2D9CDB",
    "accent_green": "#27AE60",
    "accent_red":   "#EB5757",
    "accent_purple":"#BB6BD9",
    "accent_orange":"#F2994A",
    "text_primary": "#E6EDF3",
    "text_muted":   "#8B949E",
    "grid_line":    "#21262D",
    "winner_color": "#F0B429",   # gold = winner
    "loser_color":  "#2D9CDB",   # blue = loser
    "toss_win":     "#27AE60",
    "toss_lose":    "#EB5757",
    "powerplay":    "#2D9CDB",
    "middle":       "#F2994A",
    "death":        "#EB5757",
}

PHASE_COLORS = {
    "Powerplay (1-6)":   PALETTE["powerplay"],
    "Middle (7-15)":     PALETTE["middle"],
    "Death (16-20)":     PALETTE["death"],
}

MPL_RC = {
    "figure.facecolor":     PALETTE["bg_dark"],
    "axes.facecolor":       PALETTE["bg_card"],
    "axes.edgecolor":       PALETTE["grid_line"],
    "axes.labelcolor":      PALETTE["text_primary"],
    "axes.titlecolor":      PALETTE["text_primary"],
    "axes.grid":            True,
    "grid.color":           PALETTE["grid_line"],
    "grid.linestyle":       "--",
    "grid.alpha":           0.6,
    "xtick.color":          PALETTE["text_muted"],
    "ytick.color":          PALETTE["text_muted"],
    "text.color":           PALETTE["text_primary"],
    "legend.facecolor":     PALETTE["bg_card"],
    "legend.edgecolor":     PALETTE["grid_line"],
    "legend.labelcolor":    PALETTE["text_primary"],
    "font.family":          "DejaVu Sans",
    "font.size":            11,
    "axes.titlesize":       15,
    "axes.labelsize":       12,
    "figure.dpi":           150,
    "savefig.dpi":          200,
    "savefig.bbox":         "tight",
    "savefig.facecolor":    PALETTE["bg_dark"],
}

SAVE_DPI = 200
