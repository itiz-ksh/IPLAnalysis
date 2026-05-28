"""
src/utils/data_loader.py
─────────────────────────────────────────────────────────────────
Parses all Cricsheet JSON match files into two clean DataFrames:
  • matches_df  — one row per match (match-level)
  • balls_df    — one row per delivery (ball-level)

Usage:
    from src.utils.data_loader import load_ipl_data
    matches, balls = load_ipl_data()
"""

import json
import glob
import logging
from pathlib import Path

import pandas as pd
import numpy as np
import sys
import os

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from configs.config import DATA_RAW, DATA_PROCESSED, POWERPLAY, MIDDLE, DEATH

log = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────
# INTERNAL HELPERS
# ─────────────────────────────────────────────────────────────────

def _get_phase(over_number: int) -> str:
    """Map 1-indexed over number to phase label."""
    if POWERPLAY[0] <= over_number <= POWERPLAY[1]:
        return "Powerplay (1-6)"
    elif MIDDLE[0] <= over_number <= MIDDLE[1]:
        return "Middle (7-15)"
    else:
        return "Death (16-20)"


def _parse_match(filepath: str) -> tuple[dict, list[dict]]:
    """
    Parse a single Cricsheet JSON file.
    Returns (match_row_dict, list_of_ball_row_dicts).
    """
    with open(filepath, encoding="utf-8") as fh:
        raw = json.load(fh)

    info     = raw["info"]
    match_id = Path(filepath).stem

    # ── Match-level extraction ────────────────────────────────────
    toss     = info.get("toss", {})
    outcome  = info.get("outcome", {})
    teams    = info.get("teams", [])
    dates    = info.get("dates", [])
    season   = str(info.get("season", "")).strip()

    # Normalize season like "2007/08" → "2007/08" (keep as-is for grouping)
    winner          = outcome.get("winner", None)
    toss_winner     = toss.get("winner", None)
    toss_decision   = toss.get("decision", None)     # bat / field
    won_by_runs     = outcome.get("by", {}).get("runs", None)
    won_by_wickets  = outcome.get("by", {}).get("wickets", None)

    match_row = {
        "match_id":       match_id,
        "season":         season,
        "date":           dates[0] if dates else None,
        "venue":          info.get("venue", None),
        "city":           info.get("city", None),
        "team1":          teams[0] if len(teams) > 0 else None,
        "team2":          teams[1] if len(teams) > 1 else None,
        "toss_winner":    toss_winner,
        "toss_decision":  toss_decision,
        "winner":         winner,
        "won_by_runs":    won_by_runs,
        "won_by_wickets": won_by_wickets,
        "player_of_match": info.get("player_of_match", [None])[0],
        "toss_won_match": 1 if (winner and toss_winner and winner == toss_winner) else (
                          0 if (winner and toss_winner) else None),
        # Did the team that won the toss choose to bat?
        "toss_bat_first": 1 if toss_decision == "bat" else 0,
    }

    # ── Ball-level extraction ─────────────────────────────────────
    ball_rows = []
    innings_data = raw.get("innings", [])

    for inn_idx, innings in enumerate(innings_data):
        batting_team = innings.get("team", None)
        bowling_team = [t for t in teams if t != batting_team]
        bowling_team = bowling_team[0] if bowling_team else None

        for over_data in innings.get("overs", []):
            over_num = over_data["over"] + 1   # Cricsheet is 0-indexed

            for ball_idx, delivery in enumerate(over_data.get("deliveries", [])):
                runs      = delivery.get("runs", {})
                extras    = delivery.get("extras", {})
                wickets   = delivery.get("wickets", [])

                # Count legal deliveries (not wides/no-balls for ball count)
                is_wide   = "wides"    in extras
                is_noball = "noballs"  in extras

                ball_row = {
                    "match_id":       match_id,
                    "season":         season,
                    "date":           dates[0] if dates else None,
                    "venue":          info.get("venue", None),
                    "innings":        inn_idx + 1,
                    "over":           over_num,
                    "ball_in_over":   ball_idx + 1,
                    "batting_team":   batting_team,
                    "bowling_team":   bowling_team,
                    "batter":         delivery.get("batter", None),
                    "non_striker":    delivery.get("non_striker", None),
                    "bowler":         delivery.get("bowler", None),
                    "runs_batter":    runs.get("batter", 0),
                    "runs_extras":    runs.get("extras", 0),
                    "runs_total":     runs.get("total", 0),
                    "is_wide":        int(is_wide),
                    "is_noball":      int(is_noball),
                    "extras_wides":   extras.get("wides", 0),
                    "extras_noballs": extras.get("noballs", 0),
                    "extras_byes":    extras.get("byes", 0),
                    "extras_legbyes": extras.get("legbyes", 0),
                    "wicket_count":   len(wickets),
                    "wicket_kind":    wickets[0]["kind"] if wickets else None,
                    "player_out":     wickets[0]["player_out"] if wickets else None,
                    "phase":          _get_phase(over_num),
                    "match_winner":   winner,
                    "toss_winner":    toss_winner,
                    "toss_decision":  toss_decision,
                }
                ball_rows.append(ball_row)

    return match_row, ball_rows


# ─────────────────────────────────────────────────────────────────
# PUBLIC API
# ─────────────────────────────────────────────────────────────────

def load_ipl_data(
    raw_dir: str | Path = DATA_RAW,
    use_cache: bool = True,
    verbose: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load and parse all IPL Cricsheet JSON files.

    Parameters
    ----------
    raw_dir   : directory containing *.json match files
    use_cache : if True, load from parquet cache when available
    verbose   : print progress

    Returns
    -------
    matches_df, balls_df
    """
    matches_cache = DATA_PROCESSED / "matches.parquet"
    balls_cache   = DATA_PROCESSED / "balls.parquet"

    if use_cache and matches_cache.exists() and balls_cache.exists():
        if verbose:
            print("✓ Loading from cache …")
        return pd.read_parquet(matches_cache), pd.read_parquet(balls_cache)

    files = sorted(glob.glob(str(Path(raw_dir) / "*.json")))
    if not files:
        raise FileNotFoundError(f"No JSON files found in {raw_dir}")

    if verbose:
        print(f"Parsing {len(files)} match files …")

    all_match_rows = []
    all_ball_rows  = []

    for i, fp in enumerate(files):
        try:
            match_row, ball_rows = _parse_match(fp)
            all_match_rows.append(match_row)
            all_ball_rows.extend(ball_rows)
        except Exception as e:
            log.warning(f"Skipping {fp}: {e}")

        if verbose and (i + 1) % 200 == 0:
            print(f"  … {i+1}/{len(files)}")

    matches_df = pd.DataFrame(all_match_rows)
    balls_df   = pd.DataFrame(all_ball_rows)

    # ── Type fixes ───────────────────────────────────────────────
    matches_df["date"] = pd.to_datetime(matches_df["date"], errors="coerce")
    balls_df["date"]   = pd.to_datetime(balls_df["date"], errors="coerce")

    for col in ["won_by_runs", "won_by_wickets", "toss_won_match"]:
        matches_df[col] = pd.to_numeric(matches_df[col], errors="coerce")

    # ── Tag winning/losing team on each delivery ─────────────────
    balls_df["is_batting_winner"] = (
        balls_df["batting_team"] == balls_df["match_winner"]
    ).astype(int)

    # ── Save cache ───────────────────────────────────────────────
    matches_df.to_parquet(matches_cache, index=False)
    balls_df.to_parquet(balls_cache, index=False)

    if verbose:
        print(f"✓ Parsed: {len(matches_df)} matches | {len(balls_df):,} deliveries")
        print(f"  Seasons: {sorted(matches_df['season'].unique())}")

    return matches_df, balls_df
