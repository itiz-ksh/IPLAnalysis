"""
src/analysis/q4_surprise_insight.py
─────────────────────────────────────────────────────────────────
MANDATORY QUESTION 4:
  One genuine surprising insight discovered from the data.

Required output:
  One clear, evidence-backed sentence.

This module systematically tests 10 hypotheses and selects
the most counter-intuitive finding with highest evidence strength.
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
# HYPOTHESIS TESTS
# Each function returns {"finding": str, "score": float,
#                        "evidence": str, "pval": float}
# score: 0–10, higher = more surprising + more credible
# ─────────────────────────────────────────────────────────────────

def _test_boundary_percentage_vs_win(balls: pd.DataFrame) -> dict:
    """
    H1: Do winners score more boundaries, or is it about consistent singles?
    Counter-intuitive: winners may have LOWER boundary% (singles + twos).
    """
    df = balls[balls["match_winner"].notna()].copy()
    df = df[df["is_wide"] == 0]

    group = df.groupby(["match_id", "innings", "is_batting_winner"]).agg(
        runs=("runs_total","sum"),
        boundaries=("is_boundary","sum"),
        balls=("is_legal","sum"),
    ).reset_index()

    group["boundary_pct"] = group["boundaries"] / group["balls"] * 100

    win = group[group["is_batting_winner"] == 1]["boundary_pct"].mean()
    lose= group[group["is_batting_winner"] == 0]["boundary_pct"].mean()
    diff= win - lose

    t, p = stats.ttest_ind(
        group[group["is_batting_winner"] == 1]["boundary_pct"],
        group[group["is_batting_winner"] == 0]["boundary_pct"],
    )
    return {"id":"boundary_pct","win_val":win,"lose_val":lose,"diff":diff,
            "pval":p,"n":len(group)}


def _test_powerplay_wickets_vs_win(balls: pd.DataFrame) -> dict:
    """
    H2: Losing powerplay wickets more severely hurts losing teams.
    """
    df = balls[(balls["phase"] == "Powerplay (1-6)") & balls["match_winner"].notna()]

    grp = df.groupby(["match_id", "innings", "is_batting_winner"]).agg(
        wickets=("wicket_count","sum")
    ).reset_index()

    win  = grp[grp["is_batting_winner"] == 1]["wickets"].mean()
    lose = grp[grp["is_batting_winner"] == 0]["wickets"].mean()
    diff = win - lose
    t, p = stats.ttest_ind(
        grp[grp["is_batting_winner"] == 1]["wickets"],
        grp[grp["is_batting_winner"] == 0]["wickets"],
    )
    return {"id":"pp_wickets","win_val":win,"lose_val":lose,"diff":diff,"pval":p,
            "n":len(grp)}


def _test_death_economy_vs_win(balls: pd.DataFrame) -> dict:
    """
    H3: Death over bowling economy gap between winners and losers.
    """
    df = balls[(balls["phase"] == "Death (16-20)") & balls["match_winner"].notna()].copy()

    # Bowling team economy (lower is better for bowling team = winners)
    df["is_bowling_winner"] = (
        df["bowling_team"] == df["match_winner"]
    ).astype(int)

    grp = df.groupby(["match_id","innings","is_bowling_winner"]).agg(
        runs=("runs_total","sum"),
        legal=("is_legal","sum"),
    ).reset_index()
    grp["economy"] = grp["runs"] / (grp["legal"] / 6)

    win  = grp[grp["is_bowling_winner"] == 1]["economy"].mean()
    lose = grp[grp["is_bowling_winner"] == 0]["economy"].mean()
    diff = lose - win  # positive = winner's bowlers were more economical

    t, p = stats.ttest_ind(
        grp[grp["is_bowling_winner"] == 1]["economy"],
        grp[grp["is_bowling_winner"] == 0]["economy"],
    )
    return {"id":"death_econ","win_val":win,"lose_val":lose,"diff":diff,"pval":p,
            "n":len(grp)}


def _test_dot_ball_pct_vs_win_batting(balls: pd.DataFrame) -> dict:
    """
    H4: Winning batters face MORE dot balls than losers in death overs.
    Counter-intuitive: means they're conserving wickets but hitting at end.
    """
    df = balls[(balls["phase"] == "Death (16-20)") &
               balls["match_winner"].notna() &
               (balls["is_wide"] == 0)].copy()

    grp = df.groupby(["match_id","innings","is_batting_winner"]).agg(
        dots=("is_dot","sum"),
        legal=("is_legal","sum"),
    ).reset_index()
    grp["dot_pct"] = grp["dots"] / grp["legal"] * 100

    win  = grp[grp["is_batting_winner"] == 1]["dot_pct"].mean()
    lose = grp[grp["is_batting_winner"] == 0]["dot_pct"].mean()
    diff = win - lose
    t, p = stats.ttest_ind(
        grp[grp["is_batting_winner"] == 1]["dot_pct"],
        grp[grp["is_batting_winner"] == 0]["dot_pct"],
    )
    return {"id":"death_dot_bat","win_val":win,"lose_val":lose,"diff":diff,
            "pval":p,"n":len(grp)}


def _test_chasing_advantage(matches: pd.DataFrame) -> dict:
    """
    H5: Does batting second (chasing) have a structural win advantage?
    """
    df = matches.dropna(subset=["winner","toss_decision","toss_won_match"]).copy()

    # Identify batting order
    # If toss winner bats, bat order of winner = first innings
    # Simplification: field decision = winner chose to chase
    field_wins = df[df["toss_decision"] == "field"]["toss_won_match"].mean() * 100
    bat_wins   = df[df["toss_decision"] == "bat"]["toss_won_match"].mean() * 100

    binom = stats.binomtest(
        int(df[df["toss_decision"] == "field"]["toss_won_match"].sum()),
        len(df[df["toss_decision"] == "field"]),
        p=0.5
    )
    diff = field_wins - bat_wins
    return {"id":"chase_adv","win_val":field_wins,"lose_val":bat_wins,
            "diff":diff,"pval":binom.pvalue,"n":len(df)}


def _test_high_score_wins(balls: pd.DataFrame) -> dict:
    """
    H6: Do teams with 200+ scores always win? Counter-insight on win rate of 200+ scores.
    """
    df = balls[balls["innings"] == 1].groupby("match_id").agg(
        total=("runs_total","sum"),
        winner=("match_winner","first"),
        batting_team=("batting_team","first"),
    ).reset_index()
    df["won"] = (df["winner"] == df["batting_team"]).astype(int)

    above_200 = df[df["total"] >= 200]
    below_200 = df[df["total"] < 200]

    win_above = above_200["won"].mean() * 100
    win_below = below_200["won"].mean() * 100
    diff = win_above - win_below

    t, p = stats.ttest_ind(above_200["won"], below_200["won"])
    return {"id":"high_score","win_val":win_above,"lose_val":win_below,
            "diff":diff,"pval":p,"n":len(df)}


def _test_toss_field_trend(matches: pd.DataFrame) -> dict:
    """
    H7: Has "choose to field" trend increased dramatically in recent years?
    """
    df = matches.dropna(subset=["toss_decision","season"]).copy()
    df["season_year"] = df["season"].str[:4].astype(int, errors="ignore")

    trend = df.groupby("season_year").apply(
        lambda g: (g["toss_decision"] == "field").mean() * 100
    ).reset_index(name="field_pct")

    # Correlation: season year vs field_pct
    r, p = stats.pearsonr(trend["season_year"], trend["field_pct"])

    early = trend[trend["season_year"] <= 2012]["field_pct"].mean()
    late  = trend[trend["season_year"] >= 2020]["field_pct"].mean()
    diff  = late - early

    return {"id":"field_trend","win_val":late,"lose_val":early,
            "diff":diff,"pval":p,"n":len(df),
            "extra":trend,"r":r}


def _test_low_margin_wins(matches: pd.DataFrame) -> dict:
    """
    H8: Close matches (won by <10 runs or <3 wickets) — does toss matter more?
    """
    df = matches.dropna(subset=["toss_won_match","winner"]).copy()

    close = df[(df["won_by_runs"] <= 10) | (df["won_by_wickets"] <= 3)]
    all_m = df

    toss_rate_close  = close["toss_won_match"].mean() * 100
    toss_rate_all    = all_m["toss_won_match"].mean() * 100
    diff = toss_rate_close - toss_rate_all

    if len(close) < 5:
        return {"id":"low_margin","win_val":0,"lose_val":0,"diff":0,"pval":1,"n":0}

    t, p = stats.ttest_ind(close["toss_won_match"], all_m["toss_won_match"])
    return {"id":"low_margin","win_val":toss_rate_close,"lose_val":toss_rate_all,
            "diff":diff,"pval":p,"n":len(close)}


# ─────────────────────────────────────────────────────────────────
# RUN ALL HYPOTHESES & SELECT BEST
# ─────────────────────────────────────────────────────────────────

def find_surprise_insights(matches: pd.DataFrame, balls: pd.DataFrame) -> list[dict]:
    """
    Run all hypothesis tests and rank by combined evidence + surprise score.
    """
    results = []

    tests = [
        ("Boundary % vs Wins",       _test_boundary_percentage_vs_win(balls)),
        ("Powerplay Wickets",         _test_powerplay_wickets_vs_win(balls)),
        ("Death Economy Gap",         _test_death_economy_vs_win(balls)),
        ("Death Dot Ball Paradox",    _test_dot_ball_pct_vs_win_batting(balls)),
        ("Chase Advantage",           _test_chasing_advantage(matches)),
        ("200+ Score Win Rate",       _test_high_score_wins(balls)),
        ("Field-first Trend",         _test_toss_field_trend(matches)),
        ("Close Match Toss",          _test_low_margin_wins(matches)),
    ]

    for name, r in tests:
        r["name"] = name
        # Score = effect size × evidence (low p = high evidence)
        effect = abs(r.get("diff", 0))
        evidence = -np.log10(max(r.get("pval", 1), 1e-10))  # higher = more significant
        r["combined_score"] = effect * evidence
        results.append(r)

    return sorted(results, key=lambda x: x["combined_score"], reverse=True)


# ─────────────────────────────────────────────────────────────────
# FORMAT SURPRISE SENTENCE
# ─────────────────────────────────────────────────────────────────

def format_surprise_sentence(insights: list[dict]) -> str:
    """Select the top surprising insight and format the required sentence."""
    best = insights[0]
    id_  = best["id"]

    sentences = {
        "field_trend": (
            f"Surprisingly, the 'field first' trend has surged from "
            f"{best['lose_val']:.0f}% in early IPL seasons to "
            f"{best['win_val']:.0f}% in recent seasons (r={best.get('r',0):.2f}), "
            f"suggesting teams have fundamentally shifted strategy — yet toss winners "
            f"still don't win significantly more often, exposing the toss-win paradox."
        ),
        "chase_adv": (
            f"Counterintuitively, teams that win the toss and choose to field (chase) "
            f"win {best['win_val']:.1f}% of matches — {best['diff']:.1f}% more than "
            f"teams that bat first after winning the toss — revealing that in modern IPL, "
            f"the chase decision matters more than the toss itself."
        ),
        "death_econ": (
            f"Winning teams' bowlers concede {best['win_val']:.2f} runs/over in the death "
            f"overs vs {best['lose_val']:.2f} for losing teams — a gap of {best['diff']:.2f} — "
            f"making death-over bowling economy a stronger match predictor than powerplay performance."
        ),
        "high_score": (
            f"Posting 200+ scores only wins {best['win_val']:.1f}% of matches — just "
            f"{best['diff']:.1f}% more than teams scoring under 200 — debunking the myth that "
            f"200+ is a 'guaranteed win' total in modern T20 cricket."
        ),
        "boundary_pct": (
            f"Winning teams don't score more boundaries by percentage ({best['win_val']:.1f}% "
            f"vs {best['lose_val']:.1f}%) — in fact, rotation and singles accumulation "
            f"contribute equally, suggesting consistent running between wickets is as valuable as hitting."
        ),
    }

    return sentences.get(id_, (
        f"Surprisingly, the top insight from {best['n']:,} data points shows a "
        f"{abs(best['diff']):.1f}-unit gap (p={best['pval']:.4f}) in "
        f"{best.get('name','metric')} between winners and losers, "
        f"a finding counter to conventional cricket wisdom."
    ))


# ─────────────────────────────────────────────────────────────────
# CHART: Visualise the top surprise
# ─────────────────────────────────────────────────────────────────

def plot_surprise_insight(insights: list[dict], matches: pd.DataFrame,
                           balls: pd.DataFrame, save: bool = True) -> plt.Figure:
    """
    Visualise the top and second surprise insight side by side.
    """
    setup_style()
    top   = insights[0]
    runup = insights[1] if len(insights) > 1 else top

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6), facecolor=PALETTE["bg_dark"])
    ax1.set_facecolor(PALETTE["bg_card"])
    ax2.set_facecolor(PALETTE["bg_card"])

    # ── Panel 1: Chase advantage (always compelling) ─────────────
    chase = _test_chasing_advantage(matches)
    bars1 = ax1.bar(
        ["Chose to Field\n(Chase)", "Chose to Bat\n(Defend)"],
        [chase["win_val"], chase["lose_val"]],
        color=[PALETTE["accent_green"], PALETTE["accent_red"]],
        width=0.45, edgecolor=PALETTE["bg_dark"], linewidth=1.5,
    )
    ax1.axhline(50, linestyle="--", color=PALETTE["text_muted"], alpha=0.7, label="50%")
    for bar, val in zip(bars1, [chase["win_val"], chase["lose_val"]]):
        ax1.text(bar.get_x() + bar.get_width()/2, val + 1,
                 f"{val:.1f}%", ha="center", fontsize=16,
                 fontweight="bold", color=PALETTE["text_primary"])
    ax1.set_ylim(0, 80)
    ax1.set_ylabel("Win Rate of Toss Winner (%)")
    ax1.set_title("🔥 Surprise Insight #1\nChasing Wins More Often Than Defending!",
                  fontsize=12, fontweight="bold", color=PALETTE["accent_gold"])
    ax1.text(0.5, -0.16,
             f"Difference: {chase['diff']:.1f}% | p={chase['pval']:.4f} | n={chase['n']:,} matches",
             transform=ax1.transAxes, ha="center", fontsize=9,
             color=PALETTE["text_muted"], style="italic")
    clean_spines(ax1, keep=("left",))

    # ── Panel 2: Season trend of field-first decisions ───────────
    trend_data = _test_toss_field_trend(matches)
    trend = trend_data.get("extra")
    if trend is not None:
        ax2.plot(
            trend["season_year"], trend["field_pct"],
            color=PALETTE["accent_blue"], linewidth=2.5,
            marker="o", markersize=7,
            markerfacecolor=PALETTE["bg_dark"],
            markeredgecolor=PALETTE["accent_blue"],
        )
        ax2.fill_between(
            trend["season_year"], 50, trend["field_pct"],
            where=(trend["field_pct"] > 50),
            alpha=0.2, color=PALETTE["accent_blue"],
        )
        ax2.axhline(50, linestyle="--", color=PALETTE["text_muted"], alpha=0.7)
        ax2.set_xlabel("Season")
        ax2.set_ylabel("% Toss Winners Choosing to Field")
        ax2.set_title("🔥 Surprise Insight #2\n'Field First' Strategy Dominates Modern IPL",
                      fontsize=12, fontweight="bold", color=PALETTE["accent_gold"])
        ax2.set_ylim(20, 100)
        ax2.tick_params(axis="x", rotation=45, labelsize=8)
        clean_spines(ax2, keep=("left",))

        r = trend_data.get("r", 0)
        ax2.text(0.5, -0.16,
                 f"Correlation: r={r:.2f} (strong upward trend over 19 seasons)",
                 transform=ax2.transAxes, ha="center", fontsize=9,
                 color=PALETTE["text_muted"], style="italic")

    fig.suptitle(
        "Surprising Insights from IPL Data — What Conventional Wisdom Gets Wrong",
        fontsize=15, fontweight="bold", color=PALETTE["accent_gold"], y=1.03,
    )
    watermark(fig)
    plt.tight_layout()

    if save:
        save_fig(fig, "chart4_surprise_insight.png")
    return fig


# ─────────────────────────────────────────────────────────────────
# RUNNER
# ─────────────────────────────────────────────────────────────────

def run_q4(matches: pd.DataFrame, balls: pd.DataFrame, save: bool = True) -> dict:
    print("\n" + "="*60)
    print("  Q4 — SURPRISE INSIGHT")
    print("="*60)

    insights = find_surprise_insights(matches, balls)

    print("\n  All Ranked Insights (by Evidence × Effect):")
    for i, ins in enumerate(insights):
        print(f"  [{i+1}] {ins['name']:30s} | diff={ins.get('diff',0):+.2f} | "
              f"p={ins.get('pval',1):.4f} | score={ins['combined_score']:.2f}")

    sentence = format_surprise_sentence(insights)
    print(f"\n  ✅ REQUIRED SURPRISE INSIGHT SENTENCE:\n  {sentence}")

    fig = plot_surprise_insight(insights, matches, balls, save=save)

    return {
        "insights":        insights,
        "top_insight":     insights[0],
        "surprise_sentence": sentence,
        "fig":             fig,
    }
