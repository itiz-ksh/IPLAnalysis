"""
src/features/feature_engineering.py
─────────────────────────────────────────────────────────────────
Engineers all advanced features on top of the cleaned DataFrames.
Call: build_features(matches, balls) → (matches_fe, balls_fe)
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd
import numpy as np
from configs.config import FIVE_SEASONS


# ─────────────────────────────────────────────────────────────────
# MATCH-LEVEL FEATURES
# ─────────────────────────────────────────────────────────────────

def _match_features(matches: pd.DataFrame) -> pd.DataFrame:
    df = matches.copy()

    # toss_won_match already built in loader; ensure bool available
    df["toss_won_match_bool"] = df["toss_won_match"] == 1

    # Win margin normalised (runs wins are bounded ~200, wickets ~10)
    df["win_margin_norm"] = np.where(
        df["won_by_runs"].notna(),
        df["won_by_runs"] / 200.0,
        df["won_by_wickets"] / 10.0,
    )

    # Is chase (team batting second won)?
    df["is_chase_win"] = (
        (df["toss_decision"] == "field") & (df["toss_won_match"] == 1)
    ) | (
        (df["toss_decision"] == "bat") & (df["toss_won_match"] == 0)
    )

    # Season year as int for trending
    df["season_year"] = df["season"].str[:4].astype(int, errors="ignore")

    return df


# ─────────────────────────────────────────────────────────────────
# BALL-LEVEL FEATURES
# ─────────────────────────────────────────────────────────────────

def _ball_features(balls: pd.DataFrame, matches: pd.DataFrame) -> pd.DataFrame:
    df = balls.copy()

    # ── Run rate per over ────────────────────────────────────────
    over_runs = (
        df.groupby(["match_id", "innings", "over"])["runs_total"]
        .sum()
        .reset_index(name="over_runs")
    )
    df = df.merge(over_runs, on=["match_id", "innings", "over"], how="left")

    # ── Cumulative runs within innings ───────────────────────────
    df = df.sort_values(["match_id", "innings", "over", "ball_in_over"])
    df["cum_runs"] = (
        df.groupby(["match_id", "innings"])["runs_total"].cumsum()
    )

    # ── Legal ball index (excluding wides and no-balls) ──────────
    df["is_legal"] = ((df["is_wide"] == 0) & (df["is_noball"] == 0)).astype(int)

    # ── Boundary flag ────────────────────────────────────────────
    df["is_boundary"] = df["runs_batter"].isin([4, 6]).astype(int)
    df["is_six"]      = (df["runs_batter"] == 6).astype(int)
    df["is_four"]     = (df["runs_batter"] == 4).astype(int)
    df["is_dot"]      = ((df["runs_total"] == 0) & (df["is_wide"] == 0)).astype(int)

    # ── Batting winner flag already in loader; re-ensure ────────
    if "is_batting_winner" not in df.columns:
        df["is_batting_winner"] = (
            df["batting_team"] == df["match_winner"]
        ).astype(int)

    # ── Chase pressure index: cumulative required run rate ───────
    # Approximate: second innings, current cum_runs vs target
    # We estimate target from match winner context (simplified)
    # Full version would need 1st innings total per match
    first_inn = (
        df[df["innings"] == 1]
        .groupby("match_id")["runs_total"]
        .sum()
        .reset_index(name="first_inn_total")
    )
    df = df.merge(first_inn, on="match_id", how="left")
    df["required_at_ball"] = np.where(
        df["innings"] == 2,
        df["first_inn_total"] + 1 - df["cum_runs"],
        np.nan,
    )
    df["balls_remaining"] = np.where(
        df["innings"] == 2,
        120 - ((df["over"] - 1) * 6 + df["ball_in_over"]),
        np.nan,
    )
    df["chase_rrr"] = np.where(
        (df["innings"] == 2) & (df["balls_remaining"] > 0),
        df["required_at_ball"] / (df["balls_remaining"] / 6),
        np.nan,
    )

    # ── Phase run rate ───────────────────────────────────────────
    # (runs per legal ball × 6)
    df["ball_rr"] = df["runs_total"] * 6   # instantaneous contribution

    return df


# ─────────────────────────────────────────────────────────────────
# PLAYER-LEVEL AGGREGATES
# ─────────────────────────────────────────────────────────────────

def build_batter_stats(balls: pd.DataFrame, seasons=None) -> pd.DataFrame:
    """
    Aggregate batter stats (optionally filtered to specific seasons).
    Returns DataFrame with: batter, runs, balls_faced, fours, sixes,
                            innings, strike_rate, avg_per_innings
    """
    df = balls.copy()
    if seasons:
        df = df[df["season"].isin(seasons)]

    # Legal balls faced (exclude wides)
    df = df[df["is_wide"] == 0]

    agg = df.groupby("batter").agg(
        runs       = ("runs_batter", "sum"),
        balls_faced= ("is_legal", "sum"),
        fours      = ("is_four", "sum"),
        sixes      = ("is_six", "sum"),
        innings    = ("match_id", lambda x: df.loc[x.index].drop_duplicates(
                        subset=["match_id", "innings"])["match_id"].count()),
        matches    = ("match_id", "nunique"),
    ).reset_index()

    agg["strike_rate"] = (agg["runs"] / agg["balls_faced"].replace(0, np.nan) * 100).round(2)
    agg["avg"]         = (agg["runs"] / agg["matches"].replace(0, np.nan)).round(2)
    agg["boundary_pct"]= ((agg["fours"] * 4 + agg["sixes"] * 6) /
                          agg["runs"].replace(0, np.nan) * 100).round(1)
    return agg.sort_values("runs", ascending=False)


def build_bowler_stats(balls: pd.DataFrame, seasons=None) -> pd.DataFrame:
    """
    Aggregate bowler stats (optionally filtered to specific seasons).
    Returns DataFrame with: bowler, wickets, runs_conceded, overs,
                            economy, avg, bowling_sr
    """
    df = balls.copy()
    if seasons:
        df = df[df["season"].isin(seasons)]

    agg = df.groupby("bowler").agg(
        wickets       = ("wicket_count", "sum"),
        runs_conceded = ("runs_total", "sum"),
        legal_balls   = ("is_legal", "sum"),
        matches       = ("match_id", "nunique"),
    ).reset_index()

    agg["overs"]      = (agg["legal_balls"] / 6).round(1)
    agg["economy"]    = (agg["runs_conceded"] / agg["overs"].replace(0, np.nan)).round(2)
    agg["bowling_avg"]= (agg["runs_conceded"] / agg["wickets"].replace(0, np.nan)).round(2)
    agg["bowling_sr"] = (agg["legal_balls"] / agg["wickets"].replace(0, np.nan)).round(1)
    return agg.sort_values("wickets", ascending=False)


# ─────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────

def build_features(
    matches: pd.DataFrame,
    balls:   pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Apply all feature engineering.
    Returns enriched (matches_fe, balls_fe).
    """
    print("⚙️  Engineering features …")
    matches_fe = _match_features(matches)
    balls_fe   = _ball_features(balls, matches)
    print(f"   matches: {matches_fe.shape[1]} columns | balls: {balls_fe.shape[1]} columns")
    return matches_fe, balls_fe
