"""
src/analysis/q2_phase_analysis.py
─────────────────────────────────────────────────────────────────
MANDATORY QUESTION 2:
  Which phase — Powerplay, Middle Overs, Death — is most linked to winning?

Required output:
  Chart 2 — Average runs per phase: Winners vs Losers
             (Powerplay / Middle / Death)
─────────────────────────────────────────────────────────────────
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from configs.config import PALETTE, PHASE_COLORS
from src.utils.plot_helpers import setup_style, save_fig, watermark, clean_spines


# ─────────────────────────────────────────────────────────────────
# PHASE ORDER
# ─────────────────────────────────────────────────────────────────
PHASE_ORDER = ["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"]
PHASE_SHORT = ["Powerplay\n(Overs 1–6)", "Middle Overs\n(7–15)", "Death Overs\n(16–20)"]


# ─────────────────────────────────────────────────────────────────
# CORE COMPUTATION
# ─────────────────────────────────────────────────────────────────

def compute_phase_stats(balls: pd.DataFrame) -> pd.DataFrame:
    """
    For each phase × winner/loser group, compute:
      • avg_runs_per_match     (total phase runs / matches)
      • avg_wickets_per_match
      • economy               (runs per over per match)
      • dot_ball_pct
    Only includes innings where a match winner is known.
    """
    df = balls.dropna(subset=["match_winner", "phase"]).copy()
    df = df[df["phase"].isin(PHASE_ORDER)]

    # Label: is this batting team the winner?
    df["outcome"] = np.where(df["is_batting_winner"] == 1, "Winner", "Loser")

    # Aggregate per match × innings × phase × outcome
    match_phase = (
        df.groupby(["match_id", "innings", "phase", "outcome"])
        .agg(
            phase_runs   = ("runs_total", "sum"),
            phase_wickets= ("wicket_count", "sum"),
            legal_balls  = ("is_legal", "sum"),
            dot_balls    = ("is_dot", "sum"),
            boundaries   = ("is_boundary", "sum"),
        )
        .reset_index()
    )

    # Average per phase × outcome
    summary = (
        match_phase.groupby(["phase", "outcome"])
        .agg(
            avg_runs     = ("phase_runs", "mean"),
            avg_wickets  = ("phase_wickets", "mean"),
            avg_legal    = ("legal_balls", "mean"),
            avg_dots     = ("dot_balls", "mean"),
            avg_boundaries= ("boundaries", "mean"),
            n            = ("match_id", "count"),
        )
        .reset_index()
    )

    summary["economy"]   = (summary["avg_runs"] / (summary["avg_legal"] / 6)).round(2)
    summary["dot_pct"]   = (summary["avg_dots"] / summary["avg_legal"] * 100).round(1)
    summary["phase"]     = pd.Categorical(summary["phase"], PHASE_ORDER, ordered=True)
    summary = summary.sort_values("phase")

    return summary


# ─────────────────────────────────────────────────────────────────
# REQUIRED CHART 2 — GROUPED BAR: winners vs losers, all 3 phases
# ─────────────────────────────────────────────────────────────────

def plot_phase_impact(summary: pd.DataFrame, save: bool = True) -> plt.Figure:
    """
    MANDATORY: Grouped bar chart — avg runs per phase, winners vs losers.
    """
    setup_style()

    winners = summary[summary["outcome"] == "Winner"].sort_values("phase")
    losers  = summary[summary["outcome"] == "Loser"].sort_values("phase")

    phases     = PHASE_SHORT
    win_runs   = winners["avg_runs"].values
    lose_runs  = losers["avg_runs"].values

    x = np.arange(len(phases))
    w = 0.32

    fig, ax = plt.subplots(figsize=(13, 7), facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    bars_w = ax.bar(x - w/2, win_runs,  width=w, color=PALETTE["winner_color"],
                    label="Match Winner", edgecolor=PALETTE["bg_dark"],
                    linewidth=1.5, zorder=3)
    bars_l = ax.bar(x + w/2, lose_runs, width=w, color=PALETTE["loser_color"],
                    label="Match Loser",  edgecolor=PALETTE["bg_dark"],
                    linewidth=1.5, zorder=3)

    # ── Value annotations ────────────────────────────────────────
    for bar, val in zip(bars_w, win_runs):
        ax.text(bar.get_x() + bar.get_width()/2, val + 0.5,
                f"{val:.1f}", ha="center", va="bottom",
                fontsize=12, fontweight="bold", color=PALETTE["winner_color"])

    for bar, val in zip(bars_l, lose_runs):
        ax.text(bar.get_x() + bar.get_width()/2, val + 0.5,
                f"{val:.1f}", ha="center", va="bottom",
                fontsize=12, fontweight="bold", color=PALETTE["loser_color"])

    # ── Delta annotation (gap) ───────────────────────────────────
    for i, (wr, lr, ph) in enumerate(zip(win_runs, lose_runs, PHASE_ORDER)):
        delta = wr - lr
        sign  = "+" if delta >= 0 else ""
        col   = PALETTE["accent_green"] if delta >= 0 else PALETTE["accent_red"]
        ax.text(
            i, max(wr, lr) + 4.5,
            f"Δ {sign}{delta:.1f}",
            ha="center", va="bottom", fontsize=10,
            color=col, fontweight="bold",
        )

    # ── Phase color bands ────────────────────────────────────────
    phase_colors_list = list(PHASE_COLORS.values())
    for i, pc in enumerate(phase_colors_list):
        ax.axvspan(i - 0.5, i + 0.5, alpha=0.04, color=pc, zorder=1)

    # ── Styling ──────────────────────────────────────────────────
    ax.set_xticks(x)
    ax.set_xticklabels(phases, fontsize=13, color=PALETTE["text_primary"])
    ax.set_ylabel("Average Runs per Match (in Phase)", fontsize=12,
                  color=PALETTE["text_muted"], labelpad=10)
    ax.set_title(
        "Which Phase Separates Winners from Losers?",
        fontsize=18, fontweight="bold", color=PALETTE["accent_gold"], pad=20,
    )
    ax.set_ylim(0, max(win_runs.max(), lose_runs.max()) + 15)

    legend = ax.legend(fontsize=11, loc="upper right",
                       facecolor=PALETTE["bg_card"],
                       edgecolor=PALETTE["grid_line"])

    clean_spines(ax, keep=("left",))
    ax.grid(axis="y", color=PALETTE["grid_line"], linestyle="--", alpha=0.7, zorder=0)

    subtitle = (
        "Higher Δ = phase more influential in separating winners from losers"
    )
    ax.text(0.5, -0.11, subtitle, transform=ax.transAxes,
            ha="center", fontsize=9, color=PALETTE["text_muted"], style="italic")

    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart2_phase_impact.png")

    return fig


# ─────────────────────────────────────────────────────────────────
# BONUS: Dot ball % per phase (supplemental insight)
# ─────────────────────────────────────────────────────────────────

def plot_phase_dotball(summary: pd.DataFrame, save: bool = True) -> plt.Figure:
    """BONUS: Dot ball percentage per phase, winners vs losers."""
    setup_style()

    winners = summary[summary["outcome"] == "Winner"].sort_values("phase")
    losers  = summary[summary["outcome"] == "Loser"].sort_values("phase")

    x = np.arange(len(PHASE_SHORT))
    w = 0.32

    fig, ax = plt.subplots(figsize=(12, 5), facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    ax.bar(x - w/2, winners["dot_pct"].values, width=w,
           color=PALETTE["winner_color"], label="Match Winner",
           edgecolor=PALETTE["bg_dark"], linewidth=1.5, alpha=0.9)
    ax.bar(x + w/2, losers["dot_pct"].values, width=w,
           color=PALETTE["loser_color"], label="Match Loser",
           edgecolor=PALETTE["bg_dark"], linewidth=1.5, alpha=0.9)

    ax.set_xticks(x)
    ax.set_xticklabels(PHASE_SHORT, fontsize=11)
    ax.set_ylabel("Dot Ball %", fontsize=11)
    ax.set_title("Dot Ball Pressure by Phase — Bowling Discipline",
                 fontsize=14, fontweight="bold", color=PALETTE["accent_gold"])
    ax.legend()
    clean_spines(ax, keep=("left",))
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart2b_phase_dotball.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# GENERATE INSIGHT
# ─────────────────────────────────────────────────────────────────

def phase_insight_sentence(summary: pd.DataFrame) -> str:
    winners = summary[summary["outcome"] == "Winner"].sort_values("phase")
    losers  = summary[summary["outcome"] == "Loser"].sort_values("phase")

    deltas = {}
    for p, wr, lr in zip(PHASE_ORDER,
                          winners["avg_runs"].values,
                          losers["avg_runs"].values):
        deltas[p] = wr - lr

    best_phase = max(deltas, key=deltas.get)
    delta_val  = deltas[best_phase]

    return (
        f"The {best_phase} shows the largest gap between winners and losers "
        f"(Δ = {delta_val:.1f} runs), making it the most decisive phase; "
        f"teams that dominate this phase win approximately "
        f"{(delta_val / sum(deltas.values()) * 100):.0f}% of the phase-related advantage."
    )


# ─────────────────────────────────────────────────────────────────
# RUNNER
# ─────────────────────────────────────────────────────────────────

def run_q2(balls: pd.DataFrame, save: bool = True) -> dict:
    print("\n" + "="*60)
    print("  Q2 — PHASE IMPACT ANALYSIS")
    print("="*60)

    summary = compute_phase_stats(balls)

    print("\n  Phase Summary (avg runs per match):")
    print(summary[["phase", "outcome", "avg_runs", "economy", "dot_pct"]].to_string(index=False))

    insight = phase_insight_sentence(summary)
    print(f"\n  Insight: {insight}")

    fig1 = plot_phase_impact(summary, save=save)
    fig2 = plot_phase_dotball(summary, save=save)

    return {"summary": summary, "fig_main": fig1, "fig_dotball": fig2,
            "insight": insight}
