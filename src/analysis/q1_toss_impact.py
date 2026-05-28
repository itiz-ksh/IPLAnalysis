"""
src/analysis/q1_toss_impact.py
─────────────────────────────────────────────────────────────────
MANDATORY QUESTION 1:
  Do teams that win the toss actually win more matches?

Required output:
  Chart 1 — Two-bar chart: toss-winner win rate vs toss-loser win rate
─────────────────────────────────────────────────────────────────
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from scipy import stats

from configs.config import PALETTE
from src.utils.plot_helpers import setup_style, save_fig, watermark, clean_spines


# ─────────────────────────────────────────────────────────────────
# CORE COMPUTATION
# ─────────────────────────────────────────────────────────────────

def compute_toss_win_rates(matches: pd.DataFrame) -> dict:
    """
    Compute toss winner and toss loser win rates, plus supporting stats.
    Only includes matches with a known toss winner and match winner.
    """
    df = matches.dropna(subset=["toss_winner", "winner"]).copy()
    df = df[df["winner"] != ""]

    total      = len(df)
    toss_wins  = int(df["toss_won_match"].sum())
    toss_losses= total - toss_wins

    toss_win_rate  = toss_wins  / total * 100
    toss_lose_rate = toss_losses / total * 100

    # ── Chi-squared test for statistical significance ─────────────
    observed   = np.array([[toss_wins, toss_losses],
                            [total - toss_wins, toss_wins]])
    # Simpler: binomial test — is win rate significantly != 50%?
    binom_result = stats.binomtest(toss_wins, total, p=0.5, alternative="two-sided")
    p_value    = binom_result.pvalue
    significant = p_value < 0.05

    # ── Toss decision breakdown ───────────────────────────────────
    bat_first = df[df["toss_decision"] == "bat"]
    field_first= df[df["toss_decision"] == "field"]

    bat_first_win_rate  = bat_first["toss_won_match"].mean() * 100  if len(bat_first)  else 0
    field_first_win_rate= field_first["toss_won_match"].mean() * 100 if len(field_first) else 0

    # ── Season-wise toss win rate (for trend) ────────────────────
    seasonal = (
        df.groupby("season")
        .apply(lambda g: g["toss_won_match"].mean() * 100)
        .reset_index(name="toss_win_rate")
    )

    return {
        "total_matches":        total,
        "toss_winner_wins":     toss_wins,
        "toss_winner_win_rate": toss_win_rate,
        "toss_loser_win_rate":  toss_lose_rate,
        "p_value":              p_value,
        "significant":          significant,
        "bat_first_win_rate":   bat_first_win_rate,
        "field_first_win_rate": field_first_win_rate,
        "seasonal":             seasonal,
        "n_bat_first":          len(bat_first),
        "n_field_first":        len(field_first),
    }


# ─────────────────────────────────────────────────────────────────
# REQUIRED CHART 1 — TWO-BAR
# ─────────────────────────────────────────────────────────────────

def plot_toss_impact(stats_dict: dict, save: bool = True) -> plt.Figure:
    """
    MANDATORY: Two-bar chart — Toss Winner Win Rate vs Toss Loser Win Rate.
    """
    setup_style()

    wr   = stats_dict["toss_winner_win_rate"]
    lr   = stats_dict["toss_loser_win_rate"]
    n    = stats_dict["total_matches"]
    pval = stats_dict["p_value"]

    labels = ["🏆 Toss Winner\nWin Rate", "💔 Toss Loser\nWin Rate"]
    values = [wr, lr]
    colors = [PALETTE["toss_win"], PALETTE["toss_lose"]]

    fig, ax = plt.subplots(figsize=(10, 7), facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    bars = ax.bar(
        labels, values, color=colors,
        width=0.45, edgecolor=PALETTE["bg_dark"], linewidth=2,
        zorder=3,
    )

    # ── Gradient bar effect via alpha overlay ────────────────────
    for bar, col in zip(bars, colors):
        ax.bar(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            width=bar.get_width() * 0.3,
            color="white", alpha=0.08,
            zorder=4,
        )

    # ── 50% reference line ───────────────────────────────────────
    ax.axhline(50, color=PALETTE["text_muted"], linestyle="--",
               linewidth=1.5, alpha=0.8, zorder=2, label="50% baseline")

    # ── Value annotations ────────────────────────────────────────
    for bar, val, col in zip(bars, values, colors):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 1.2,
            f"{val:.1f}%",
            ha="center", va="bottom",
            fontsize=22, fontweight="bold", color=col, zorder=5,
        )
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val / 2,
            f"{'Win' if val == wr else 'Lose'}\n{int(val/100*n):,} / {n:,}",
            ha="center", va="center",
            fontsize=10, color="white", alpha=0.85, zorder=5,
        )

    # ── Statistical significance badge ───────────────────────────
    sig_text  = f"p = {pval:.3f} {'✓ Significant' if pval < 0.05 else '✗ Not Significant'}"
    sig_color = PALETTE["accent_green"] if pval < 0.05 else PALETTE["accent_red"]
    ax.text(
        0.98, 0.97, sig_text,
        transform=ax.transAxes, ha="right", va="top",
        fontsize=10, color=sig_color,
        bbox=dict(boxstyle="round,pad=0.4", facecolor=PALETTE["bg_dark"],
                  edgecolor=sig_color, linewidth=1.5),
        zorder=6,
    )

    # ── Styling ──────────────────────────────────────────────────
    ax.set_ylim(0, max(values) + 10)
    ax.set_ylabel("Win Rate (%)", fontsize=12, color=PALETTE["text_muted"], labelpad=10)
    ax.set_title(
        "Toss Impact on Match Outcome",
        fontsize=18, fontweight="bold", color=PALETTE["accent_gold"], pad=18,
    )
    subtitle = (
        f"Based on {n:,} IPL matches (2008–2026)  ·  "
        f"Field-first win rate: {stats_dict['field_first_win_rate']:.1f}%  |  "
        f"Bat-first: {stats_dict['bat_first_win_rate']:.1f}%"
    )
    ax.text(
        0.5, -0.12, subtitle,
        transform=ax.transAxes, ha="center", fontsize=9,
        color=PALETTE["text_muted"], style="italic",
    )
    clean_spines(ax, keep=("left",))
    ax.set_yticks(range(0, 101, 10))
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{int(v)}%"))
    ax.tick_params(axis="x", labelsize=12, colors=PALETTE["text_primary"])
    ax.grid(axis="y", color=PALETTE["grid_line"], linestyle="--", alpha=0.7, zorder=1)
    ax.legend(fontsize=9, loc="upper right")

    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart1_toss_impact.png")

    return fig


# ─────────────────────────────────────────────────────────────────
# BONUS: Seasonal trend + decision breakdown (not replacing Chart 1)
# ─────────────────────────────────────────────────────────────────

def plot_toss_seasonal_trend(stats_dict: dict, save: bool = True) -> plt.Figure:
    """BONUS: Season-wise toss win rate trend (supplemental, not mandatory)."""
    setup_style()
    seasonal = stats_dict["seasonal"]

    fig, ax = plt.subplots(figsize=(14, 5), facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    seasons = seasonal["season"].astype(str)
    rates   = seasonal["toss_win_rate"].values

    ax.plot(
        seasons, rates,
        color=PALETTE["accent_gold"], linewidth=2.5,
        marker="o", markersize=8, markerfacecolor=PALETTE["bg_dark"],
        markeredgecolor=PALETTE["accent_gold"], markeredgewidth=2,
        zorder=3,
    )
    ax.fill_between(
        range(len(seasons)), rates, 50,
        where=(rates >= 50),
        alpha=0.15, color=PALETTE["toss_win"], label="Above 50%",
    )
    ax.fill_between(
        range(len(seasons)), rates, 50,
        where=(rates < 50),
        alpha=0.15, color=PALETTE["toss_lose"], label="Below 50%",
    )
    ax.axhline(50, color=PALETTE["text_muted"], linestyle="--",
               linewidth=1.5, alpha=0.8, label="50% baseline")

    ax.set_xticks(range(len(seasons)))
    ax.set_xticklabels(seasons, rotation=45, ha="right", fontsize=9)
    ax.set_ylabel("Toss Winner Win Rate (%)", fontsize=11)
    ax.set_title("Toss Advantage by Season — Is It Growing or Fading?",
                 fontsize=15, fontweight="bold", color=PALETTE["accent_gold"])

    # Annotate each point
    for i, (s, r) in enumerate(zip(seasons, rates)):
        ax.annotate(f"{r:.0f}%", (i, r),
                    textcoords="offset points", xytext=(0, 10),
                    ha="center", fontsize=7.5, color=PALETTE["text_muted"])

    ax.set_ylim(30, 75)
    ax.legend(fontsize=9)
    clean_spines(ax, keep=("left",))
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart1b_toss_seasonal_trend.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# GENERATE INSIGHT SENTENCE
# ─────────────────────────────────────────────────────────────────

def toss_insight_sentence(stats_dict: dict) -> str:
    wr  = stats_dict["toss_winner_win_rate"]
    sig = stats_dict["significant"]
    fwr = stats_dict["field_first_win_rate"]
    bwr = stats_dict["bat_first_win_rate"]
    pv  = stats_dict["p_value"]

    insight = (
        f"Toss winners win {wr:.1f}% of matches — "
        f"{'a statistically significant' if sig else 'a marginal'} edge (p={pv:.3f}); "
        f"crucially, teams that choose to field first win {fwr:.1f}% of the time vs "
        f"{bwr:.1f}% when batting first, revealing that the decision after winning "
        f"the toss matters more than the toss itself."
    )
    return insight


# ─────────────────────────────────────────────────────────────────
# RUNNER
# ─────────────────────────────────────────────────────────────────

def run_q1(matches: pd.DataFrame, save: bool = True) -> dict:
    print("\n" + "="*60)
    print("  Q1 — TOSS IMPACT ANALYSIS")
    print("="*60)

    stats = compute_toss_win_rates(matches)

    print(f"  Total matches analysed : {stats['total_matches']:,}")
    print(f"  Toss Winner Win Rate   : {stats['toss_winner_win_rate']:.1f}%")
    print(f"  Toss Loser  Win Rate   : {stats['toss_loser_win_rate']:.1f}%")
    print(f"  p-value (binomial test): {stats['p_value']:.4f}  {'✓ Significant' if stats['significant'] else '✗ Not Significant'}")
    print(f"\n  Insight: {toss_insight_sentence(stats)}")

    fig1 = plot_toss_impact(stats, save=save)
    fig2 = plot_toss_seasonal_trend(stats, save=save)

    return {"stats": stats, "fig_main": fig1, "fig_trend": fig2,
            "insight": toss_insight_sentence(stats)}
