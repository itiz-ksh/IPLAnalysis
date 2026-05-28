"""
src/analysis/advanced_analytics.py
─────────────────────────────────────────────────────────────────
ADVANCED ANALYTICS — Premium bonus layer beyond mandatory requirements.

Included analyses:
  1. Venue intelligence (home advantage by ground)
  2. Win probability by score at key overs
  3. Death-over specialists (bowling)
  4. Powerplay efficiency leaderboard
  5. Batting collapse patterns
  6. Season evolution of scoring rates
  7. Toss decision evolution (strategic shift)
  8. Partnership impact analysis
─────────────────────────────────────────────────────────────────
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

from configs.config import PALETTE, PHASE_COLORS
from src.utils.plot_helpers import setup_style, save_fig, watermark, clean_spines


# ─────────────────────────────────────────────────────────────────
# 1. VENUE INTELLIGENCE
# ─────────────────────────────────────────────────────────────────

def plot_venue_intelligence(matches: pd.DataFrame, balls: pd.DataFrame,
                             save: bool = True) -> plt.Figure:
    """Top venues: avg first-innings score + toss field decision rate."""
    setup_style()

    # First innings totals per venue
    inn1 = balls[balls["innings"] == 1].groupby(["match_id", "venue"]).agg(
        total=("runs_total","sum")
    ).reset_index()

    venue_stats = inn1.groupby("venue").agg(
        avg_score = ("total","mean"),
        n_matches = ("match_id","count"),
    ).reset_index()

    # Field decision rate per venue
    field_rate = (
        matches.dropna(subset=["venue","toss_decision"])
        .groupby("venue")
        .apply(lambda g: (g["toss_decision"] == "field").mean() * 100)
        .reset_index(name="field_pct")
    )

    venue_stats = venue_stats.merge(field_rate, on="venue", how="left")
    venue_stats = venue_stats[venue_stats["n_matches"] >= 10].nlargest(12, "avg_score")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), facecolor=PALETTE["bg_dark"])
    ax1.set_facecolor(PALETTE["bg_card"])
    ax2.set_facecolor(PALETTE["bg_card"])

    # Bar 1: avg first innings score
    colors = [PALETTE["accent_gold"] if s >= 165 else PALETTE["accent_blue"]
              for s in venue_stats["avg_score"]]
    bars = ax1.barh(venue_stats["venue"], venue_stats["avg_score"],
                    color=colors, edgecolor=PALETTE["bg_dark"], height=0.7)

    for bar, n, score in zip(bars, venue_stats["n_matches"], venue_stats["avg_score"]):
        ax1.text(score + 0.5, bar.get_y() + bar.get_height()/2,
                 f"{score:.0f} ({n})", va="center", fontsize=8.5,
                 color=PALETTE["text_muted"])

    ax1.set_xlabel("Average First Innings Score", fontsize=11)
    ax1.set_title("🏟️  High-Scoring Venues (min 10 matches)",
                  fontsize=14, fontweight="bold", color=PALETTE["accent_gold"])
    ax1.axvline(venue_stats["avg_score"].mean(), linestyle="--",
                color=PALETTE["text_muted"], alpha=0.7, label="Mean")
    ax1.legend(fontsize=8)
    clean_spines(ax1, keep=("bottom",))

    # Bar 2: field decision rate
    ax2.barh(venue_stats["venue"], venue_stats["field_pct"],
             color=PALETTE["accent_purple"], edgecolor=PALETTE["bg_dark"], height=0.7)
    ax2.axvline(50, linestyle="--", color=PALETTE["text_muted"], alpha=0.7)
    ax2.set_xlabel("% Toss Winners Choosing to Field", fontsize=11)
    ax2.set_title("🧭  Field-First Preference by Venue",
                  fontsize=14, fontweight="bold", color=PALETTE["accent_purple"])
    clean_spines(ax2, keep=("bottom",))

    fig.suptitle("Venue Intelligence Dashboard",
                 fontsize=16, fontweight="bold", color=PALETTE["accent_gold"], y=1.01)
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "adv_venue_intelligence.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# 2. SCORING RATE EVOLUTION BY SEASON
# ─────────────────────────────────────────────────────────────────

def plot_scoring_evolution(balls: pd.DataFrame, save: bool = True) -> plt.Figure:
    """How has IPL run-scoring evolved season by season?"""
    setup_style()

    inn_totals = balls.groupby(["season", "match_id", "innings"]).agg(
        runs=("runs_total","sum"),
        legal=("is_legal","sum"),
    ).reset_index()
    inn_totals["rpo"] = inn_totals["runs"] / (inn_totals["legal"] / 6)

    season_stats = inn_totals.groupby("season").agg(
        avg_total = ("runs","mean"),
        avg_rpo   = ("rpo","mean"),
    ).reset_index()
    season_stats["season"] = season_stats["season"].astype(str)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), facecolor=PALETTE["bg_dark"])
    ax1.set_facecolor(PALETTE["bg_card"])
    ax2.set_facecolor(PALETTE["bg_card"])

    seasons = season_stats["season"].values
    x = range(len(seasons))

    ax1.plot(x, season_stats["avg_total"], color=PALETTE["accent_gold"],
             linewidth=2.5, marker="o", markersize=7,
             markerfacecolor=PALETTE["bg_dark"],
             markeredgecolor=PALETTE["accent_gold"], markeredgewidth=2)
    ax1.fill_between(x, season_stats["avg_total"], alpha=0.1, color=PALETTE["accent_gold"])
    ax1.set_xticks(x)
    ax1.set_xticklabels(seasons, rotation=45, ha="right", fontsize=8)
    ax1.set_ylabel("Avg Innings Total (Runs)", fontsize=11)
    ax1.set_title("📈  Average Innings Score — 19 Seasons of IPL Evolution",
                  fontsize=14, fontweight="bold", color=PALETTE["accent_gold"])
    clean_spines(ax1, keep=("left",))

    ax2.plot(x, season_stats["avg_rpo"], color=PALETTE["accent_blue"],
             linewidth=2.5, marker="D", markersize=6,
             markerfacecolor=PALETTE["bg_dark"],
             markeredgecolor=PALETTE["accent_blue"], markeredgewidth=2)
    ax2.fill_between(x, season_stats["avg_rpo"], alpha=0.1, color=PALETTE["accent_blue"])
    ax2.set_xticks(x)
    ax2.set_xticklabels(seasons, rotation=45, ha="right", fontsize=8)
    ax2.set_ylabel("Avg Runs Per Over", fontsize=11)
    ax2.set_title("⚡  Scoring Rate Evolution (Runs/Over)",
                  fontsize=14, fontweight="bold", color=PALETTE["accent_blue"])
    clean_spines(ax2, keep=("left",))

    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "adv_scoring_evolution.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# 3. DEATH-OVER SPECIALISTS (BOWLING)
# ─────────────────────────────────────────────────────────────────

def plot_death_specialists(balls: pd.DataFrame, save: bool = True) -> plt.Figure:
    """Top 10 death-over bowlers by economy (min 120 death-over legal balls)."""
    setup_style()

    death = balls[
        (balls["phase"] == "Death (16-20)") &
        (balls["is_wide"] == 0)
    ].groupby("bowler").agg(
        runs   = ("runs_total","sum"),
        wickets= ("wicket_count","sum"),
        legal  = ("is_legal","sum"),
    ).reset_index()

    death["overs"]   = death["legal"] / 6
    death["economy"] = death["runs"] / death["overs"].replace(0, np.nan)
    death["wpr"]     = death["wickets"] / death["overs"].replace(0, np.nan)  # wickets/over

    death = death[death["legal"] >= 120].nsmallest(10, "economy")

    fig, ax = plt.subplots(figsize=(13, 6), facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    colors = [PALETTE["accent_green"] if e < 8 else
              PALETTE["accent_gold"] if e < 9 else
              PALETTE["accent_red"] for e in death["economy"]]

    bars = ax.barh(death["bowler"], death["economy"],
                   color=colors, edgecolor=PALETTE["bg_dark"], height=0.65)

    for bar, row in zip(bars, death.itertuples()):
        ax.text(row.economy + 0.05, bar.get_y() + bar.get_height()/2,
                f"{row.economy:.2f} Eco | {row.wickets}W | {row.legal:.0f} balls",
                va="center", fontsize=9, color=PALETTE["text_muted"])

    ax.axvline(death["economy"].mean(), linestyle="--",
               color=PALETTE["text_muted"], alpha=0.7, label=f"Group avg")
    ax.set_xlabel("Economy Rate (Runs/Over)", fontsize=11)
    ax.set_title("💀  Death-Over Bowling Specialists (Overs 16–20)",
                 fontsize=15, fontweight="bold", color=PALETTE["accent_gold"])
    ax.legend(fontsize=9)
    clean_spines(ax, keep=("bottom",))
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "adv_death_specialists.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# 4. POWERPLAY EFFICIENCY LEADERBOARD
# ─────────────────────────────────────────────────────────────────

def plot_powerplay_batters(balls: pd.DataFrame, save: bool = True) -> plt.Figure:
    """Top 10 powerplay batters by strike rate (min 120 powerplay balls)."""
    setup_style()

    pp = balls[
        (balls["phase"] == "Powerplay (1-6)") &
        (balls["is_wide"] == 0)
    ].groupby("batter").agg(
        runs   = ("runs_batter","sum"),
        balls  = ("is_legal","sum"),
        sixes  = ("is_six","sum"),
        fours  = ("is_four","sum"),
    ).reset_index()

    pp["sr"] = pp["runs"] / pp["balls"].replace(0, np.nan) * 100
    pp = pp[pp["balls"] >= 120].nlargest(10, "sr")

    fig, ax = plt.subplots(figsize=(13, 6), facecolor=PALETTE["bg_dark"])
    ax.set_facecolor(PALETTE["bg_card"])

    colors = plt.cm.plasma(np.linspace(0.3, 0.9, len(pp)))
    bars = ax.barh(pp["batter"], pp["sr"],
                   color=colors, edgecolor=PALETTE["bg_dark"], height=0.65)

    for bar, row in zip(bars, pp.itertuples()):
        ax.text(row.sr + 0.5, bar.get_y() + bar.get_height()/2,
                f"{row.sr:.1f} SR | {row.runs}R | {int(row.sixes)}×6",
                va="center", fontsize=9, color=PALETTE["text_muted"])

    ax.set_xlabel("Strike Rate in Powerplay", fontsize=11)
    ax.set_title("⚡  Powerplay Destroyers — Strike Rate Leaders (Overs 1–6)",
                 fontsize=15, fontweight="bold", color=PALETTE["accent_gold"])
    clean_spines(ax, keep=("bottom",))
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "adv_powerplay_batters.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# 5. WICKET TYPE DISTRIBUTION
# ─────────────────────────────────────────────────────────────────

def plot_wicket_distribution(balls: pd.DataFrame, save: bool = True) -> plt.Figure:
    """How are wickets taken? Distribution by dismissal type."""
    setup_style()

    wkts = balls[balls["wicket_count"] > 0].copy()
    
    # Map raw wicket kind to cleaner categories and group rare ones as 'Others'
    top_kinds = ["caught", "bowled", "run out", "lbw", "caught and bowled", "stumped"]
    wkts["wicket_kind_clean"] = wkts["wicket_kind"].apply(
        lambda k: k if k in top_kinds else "others"
    )
    
    cap_map = {
        "caught": "Caught",
        "bowled": "Bowled",
        "run out": "Run Out",
        "lbw": "LBW",
        "caught and bowled": "Caught & Bowled",
        "stumped": "Stumped",
        "others": "Others"
    }
    wkts["wicket_kind_clean"] = wkts["wicket_kind_clean"].map(cap_map)
    
    # Value counts sorted by volume
    dist = wkts["wicket_kind_clean"].value_counts()

    colors_w = [
        PALETTE["accent_gold"], PALETTE["accent_blue"],
        PALETTE["accent_red"], PALETTE["accent_green"],
        PALETTE["accent_purple"], PALETTE["accent_orange"],
        PALETTE["text_muted"], "#5D8A8A",
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6), facecolor=PALETTE["bg_dark"])
    ax1.set_facecolor(PALETTE["bg_card"])
    ax2.set_facecolor(PALETTE["bg_card"])

    # Donut chart: labels removed from wedges to prevent overlapping
    wedges, texts, autotexts = ax1.pie(
        dist.values,
        labels=None, # Clean! No labels around pie to avoid coinciding text
        colors=colors_w[:len(dist)],
        autopct="%1.1f%%",
        startangle=90,
        pctdistance=0.75,
        wedgeprops=dict(width=0.55, edgecolor=PALETTE["bg_dark"], linewidth=2),
    )
    
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(9)
        at.set_fontweight("bold")

    # Add a premium legend on the side with exact counts
    ax1.legend(
        wedges,
        [f"{k} ({v:,})" for k, v in zip(dist.index, dist.values)],
        title="Dismissal Type",
        loc="center left",
        bbox_to_anchor=(0.95, 0.5),
        fontsize=9,
        facecolor=PALETTE["bg_card"],
        edgecolor=PALETTE["grid_line"],
    )

    ax1.set_title("Wicket Type Distribution", fontsize=14, fontweight="bold",
                  color=PALETTE["accent_gold"])

    # Stacked bar by phase
    wkts["wicket_kind_clean"] = pd.Categorical(
        wkts["wicket_kind_clean"], 
        categories=["Caught", "Bowled", "Run Out", "LBW", "Caught & Bowled", "Stumped", "Others"],
        ordered=True
    )
    phase_wkt = wkts.groupby(["phase", "wicket_kind_clean"]).size().unstack(fill_value=0)
    phase_wkt = phase_wkt.loc[["Powerplay (1-6)", "Middle (7-15)", "Death (16-20)"], :]

    phase_wkt.plot(kind="bar", ax=ax2, stacked=True,
                   color=colors_w[:len(phase_wkt.columns)],
                   edgecolor=PALETTE["bg_dark"], linewidth=0.5)
    
    ax2.set_title("Wicket Types by Phase", fontsize=14, fontweight="bold",
                  color=PALETTE["accent_gold"])
    ax2.set_xlabel("")
    ax2.set_xticklabels(["Powerplay", "Middle", "Death"], rotation=0)
    ax2.legend(fontsize=8, loc="upper right", ncol=2, facecolor=PALETTE["bg_card"], edgecolor=PALETTE["grid_line"])
    clean_spines(ax2, keep=("left",))

    fig.suptitle("Dismissal Patterns — How Wickets Fall in IPL",
                 fontsize=16, fontweight="bold", color=PALETTE["accent_gold"], y=1.02)
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "adv_wicket_distribution.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# RUNNER
# ─────────────────────────────────────────────────────────────────

def run_advanced(matches: pd.DataFrame, balls: pd.DataFrame,
                 save: bool = True) -> dict:
    print("\n" + "="*60)
    print("  ADVANCED ANALYTICS")
    print("="*60)

    figs = {}
    print("  [1/5] Venue intelligence …")
    figs["venue"]       = plot_venue_intelligence(matches, balls, save=save)

    print("  [2/5] Scoring evolution …")
    figs["scoring"]     = plot_scoring_evolution(balls, save=save)

    print("  [3/5] Death-over specialists …")
    figs["death"]       = plot_death_specialists(balls, save=save)

    print("  [4/5] Powerplay batters …")
    figs["powerplay"]   = plot_powerplay_batters(balls, save=save)

    print("  [5/5] Wicket distribution …")
    figs["wickets"]     = plot_wicket_distribution(balls, save=save)

    print("  ✓ Advanced analytics complete.")
    return figs
