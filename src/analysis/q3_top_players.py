"""
src/analysis/q3_top_players.py
─────────────────────────────────────────────────────────────────
MANDATORY QUESTION 3:
  Who are the top 5 batters and top 5 bowlers across 5 seasons?

Required output:
  Table — Top 5 Batters by Runs   (5 most recent complete seasons)
  Table — Top 5 Bowlers by Wickets (same 5 seasons)
─────────────────────────────────────────────────────────────────
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyBboxPatch

from configs.config import PALETTE, FIVE_SEASONS
from src.utils.plot_helpers import setup_style, save_fig, watermark, clean_spines
from src.features.feature_engineering import build_batter_stats, build_bowler_stats


# ─────────────────────────────────────────────────────────────────
# SEASON SELECTION HELPER
# ─────────────────────────────────────────────────────────────────

def select_five_seasons(balls: pd.DataFrame) -> list[str]:
    """
    Return the 5 most recent seasons present in the dataset.
    Always uses FIVE_SEASONS from config; falls back to auto-detect.
    """
    available = sorted(balls["season"].dropna().unique())

    # Try to use configured seasons
    valid = [s for s in FIVE_SEASONS if s in available]
    if len(valid) >= 5:
        return valid[-5:]

    # Fallback: last 5 available
    return list(available[-5:])


# ─────────────────────────────────────────────────────────────────
# COMPUTE TOP PLAYERS
# ─────────────────────────────────────────────────────────────────

def get_top_batters(balls: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Top N batters by total runs across the selected 5 seasons.
    Returns clean table with Rank, Player, Runs, Matches, SR, Avg.
    """
    seasons = select_five_seasons(balls)
    stats   = build_batter_stats(balls, seasons=seasons)

    top = stats.nlargest(n, "runs").copy()
    top.insert(0, "Rank", range(1, n + 1))
    top = top.rename(columns={
        "batter":       "Player",
        "runs":         "Runs",
        "matches":      "Matches",
        "strike_rate":  "Strike Rate",
        "avg":          "Avg/Match",
        "fours":        "4s",
        "sixes":        "6s",
    })

    return top[["Rank", "Player", "Runs", "Matches", "Strike Rate", "Avg/Match", "4s", "6s"]], seasons


def get_top_bowlers(balls: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Top N bowlers by total wickets across the selected 5 seasons.
    Returns clean table with Rank, Player, Wickets, Matches, Economy, Avg.
    """
    seasons = select_five_seasons(balls)
    stats   = build_bowler_stats(balls, seasons=seasons)

    top = stats.nlargest(n, "wickets").copy()
    top.insert(0, "Rank", range(1, n + 1))
    top = top.rename(columns={
        "bowler":       "Player",
        "wickets":      "Wickets",
        "matches":      "Matches",
        "economy":      "Economy",
        "bowling_avg":  "Avg",
        "bowling_sr":   "SR",
        "overs":        "Overs",
    })

    return top[["Rank", "Player", "Wickets", "Matches", "Economy", "Avg", "SR"]], seasons


# ─────────────────────────────────────────────────────────────────
# PRINT TABLES (required format)
# ─────────────────────────────────────────────────────────────────

def print_required_tables(batters: pd.DataFrame, bowlers: pd.DataFrame,
                           seasons: list[str]):
    print(f"\n  Seasons analysed: {', '.join(seasons)}")
    print("\n  ┌─────────────────────────────────────────────────────┐")
    print("  │            TOP 5 BATTERS (by Total Runs)            │")
    print("  └─────────────────────────────────────────────────────┘")
    print(batters.to_string(index=False))

    print("\n  ┌─────────────────────────────────────────────────────┐")
    print("  │           TOP 5 BOWLERS (by Total Wickets)          │")
    print("  └─────────────────────────────────────────────────────┘")
    print(bowlers.to_string(index=False))


# ─────────────────────────────────────────────────────────────────
# REQUIRED CHART 3 — PREMIUM TABLE VISUALIZATION
# ─────────────────────────────────────────────────────────────────

def _draw_premium_table(ax, df: pd.DataFrame, title: str,
                         header_color: str, accent_color: str):
    """Draw a visually rich table on a matplotlib axis."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    cols      = list(df.columns)
    n_cols    = len(cols)
    n_rows    = len(df)

    row_height = 0.13
    col_width  = 1.0 / n_cols
    header_y   = 0.87

    # ── Title ────────────────────────────────────────────────────
    ax.text(0.5, 0.96, title,
            ha="center", va="center", fontsize=13, fontweight="bold",
            color=accent_color, transform=ax.transAxes)

    # ── Header row ───────────────────────────────────────────────
    for j, col in enumerate(cols):
        x = j * col_width + col_width / 2
        ax.add_patch(FancyBboxPatch(
            (j * col_width, header_y - row_height / 2),
            col_width, row_height,
            boxstyle="round,pad=0.002",
            facecolor=header_color, edgecolor="none",
        ))
        ax.text(x, header_y, col,
                ha="center", va="center", fontsize=8.5,
                fontweight="bold", color=PALETTE["text_primary"])

    # ── Data rows ────────────────────────────────────────────────
    medal_colors = {1: "#FFD700", 2: "#C0C0C0", 3: "#CD7F32"}

    for i, row in enumerate(df.itertuples(index=False)):
        y = header_y - (i + 1) * row_height
        bg = PALETTE["bg_card"] if i % 2 == 0 else PALETTE["bg_dark"]

        for j, val in enumerate(row):
            x = j * col_width + col_width / 2
            ax.add_patch(FancyBboxPatch(
                (j * col_width, y - row_height / 2),
                col_width, row_height,
                boxstyle="round,pad=0.002",
                facecolor=bg, edgecolor="none",
            ))

            # Special: Rank column with medals
            if j == 0:
                medal = medal_colors.get(int(val), None)
                text_c = medal if medal else PALETTE["text_muted"]
                ax.text(x, y, str(val),
                        ha="center", va="center", fontsize=10,
                        fontweight="bold", color=text_c)
            # Special: Player name
            elif j == 1:
                ax.text(x, y, str(val),
                        ha="center", va="center", fontsize=9,
                        fontweight="bold", color=PALETTE["text_primary"])
            # Key stat (runs or wickets)
            elif j == 2:
                ax.text(x, y, str(val),
                        ha="center", va="center", fontsize=11,
                        fontweight="bold", color=accent_color)
            else:
                ax.text(x, y, str(val),
                        ha="center", va="center", fontsize=8.5,
                        color=PALETTE["text_muted"])


def plot_top_players_table(batters: pd.DataFrame, bowlers: pd.DataFrame,
                            seasons: list[str], save: bool = True) -> plt.Figure:
    """
    MANDATORY: Premium table visualization of top 5 batters and bowlers.
    """
    setup_style()

    fig = plt.figure(figsize=(18, 7), facecolor=PALETTE["bg_dark"])

    gs = gridspec.GridSpec(1, 2, figure=fig, wspace=0.05)
    ax_bat = fig.add_subplot(gs[0])
    ax_bow = fig.add_subplot(gs[1])

    ax_bat.set_facecolor(PALETTE["bg_dark"])
    ax_bow.set_facecolor(PALETTE["bg_dark"])

    _draw_premium_table(
        ax_bat, batters,
        title=f"🏏 Top 5 Batters — Seasons {', '.join(seasons)}",
        header_color="#1C2526",
        accent_color=PALETTE["accent_gold"],
    )
    _draw_premium_table(
        ax_bow, bowlers,
        title=f"🎯 Top 5 Bowlers — Seasons {', '.join(seasons)}",
        header_color="#1C2526",
        accent_color=PALETTE["accent_blue"],
    )

    fig.suptitle(
        "Elite Performers — Top 5 Batters & Bowlers (Last 5 IPL Seasons)",
        fontsize=17, fontweight="bold",
        color=PALETTE["accent_gold"], y=1.02,
    )
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart3_top_players_table.png")

    return fig


# ─────────────────────────────────────────────────────────────────
# BONUS: Horizontal bar chart version (supplemental)
# ─────────────────────────────────────────────────────────────────

def plot_top_players_bars(batters: pd.DataFrame, bowlers: pd.DataFrame,
                           seasons: list[str], save: bool = True) -> plt.Figure:
    """BONUS: Horizontal bars for top batters and bowlers."""
    setup_style()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6),
                                    facecolor=PALETTE["bg_dark"])
    ax1.set_facecolor(PALETTE["bg_card"])
    ax2.set_facecolor(PALETTE["bg_card"])

    # Batters
    ax1.barh(
        batters["Player"][::-1],
        batters["Runs"][::-1],
        color=PALETTE["accent_gold"], edgecolor=PALETTE["bg_dark"],
        linewidth=1.5, height=0.6,
    )
    for i, (player, runs) in enumerate(zip(batters["Player"][::-1], batters["Runs"][::-1])):
        ax1.text(runs + 15, i, f"{runs:,}", va="center", fontsize=10,
                 fontweight="bold", color=PALETTE["accent_gold"])
    ax1.set_xlabel("Total Runs", fontsize=11, color=PALETTE["text_muted"])
    ax1.set_title(f"🏏 Top 5 Batters\n({', '.join(seasons)})",
                  fontsize=13, fontweight="bold", color=PALETTE["accent_gold"])
    clean_spines(ax1, keep=("bottom",))
    ax1.tick_params(axis="y", labelsize=10, colors=PALETTE["text_primary"])
    ax1.grid(axis="x", color=PALETTE["grid_line"], linestyle="--", alpha=0.6)

    # Bowlers
    ax2.barh(
        bowlers["Player"][::-1],
        bowlers["Wickets"][::-1],
        color=PALETTE["accent_blue"], edgecolor=PALETTE["bg_dark"],
        linewidth=1.5, height=0.6,
    )
    for i, (player, wkts) in enumerate(zip(bowlers["Player"][::-1], bowlers["Wickets"][::-1])):
        ax2.text(wkts + 0.5, i, f"{wkts}", va="center", fontsize=10,
                 fontweight="bold", color=PALETTE["accent_blue"])
    ax2.set_xlabel("Total Wickets", fontsize=11, color=PALETTE["text_muted"])
    ax2.set_title(f"🎯 Top 5 Bowlers\n({', '.join(seasons)})",
                  fontsize=13, fontweight="bold", color=PALETTE["accent_blue"])
    clean_spines(ax2, keep=("bottom",))
    ax2.tick_params(axis="y", labelsize=10, colors=PALETTE["text_primary"])
    ax2.grid(axis="x", color=PALETTE["grid_line"], linestyle="--", alpha=0.6)

    fig.suptitle(
        "Top Performers — Last 5 IPL Seasons",
        fontsize=16, fontweight="bold", color=PALETTE["accent_gold"], y=1.03,
    )
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart3b_top_players_bars.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# RUNNER
# ─────────────────────────────────────────────────────────────────

def run_q3(balls: pd.DataFrame, save: bool = True) -> dict:
    print("\n" + "="*60)
    print("  Q3 — TOP 5 BATTERS & BOWLERS (5 SEASONS)")
    print("="*60)

    batters, seasons = get_top_batters(balls, n=5)
    bowlers, _       = get_top_bowlers(balls, n=5)

    print_required_tables(batters, bowlers, seasons)

    fig1 = plot_top_players_table(batters, bowlers, seasons, save=save)
    fig2 = plot_top_players_bars(batters, bowlers, seasons, save=save)

    return {
        "top_batters": batters,
        "top_bowlers": bowlers,
        "seasons":     seasons,
        "fig_table":   fig1,
        "fig_bars":    fig2,
    }
