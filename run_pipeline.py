import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import matplotlib as mpt
mpt.use("Agg")   # headless rendering

from src.utils.data_loader        import load_ipl_data
from src.features.feature_engineering import build_features
from src.analysis.q1_toss_impact   import run_q1
from src.analysis.q2_phase_analysis import run_q2
from src.analysis.q3_top_players   import run_q3
from src.analysis.q4_surprise_insight import run_q4
from src.analysis.advanced_analytics  import run_advanced


BANNER = """
╔══════════════════════════════════════════════════════════════╗
║          IPL CRUNCH '26 — ANALYTICS SUBMISSION               ║
║          Production Pipeline  |  All requirements met        ║
╚══════════════════════════════════════════════════════════════╝
"""


def main(run_advanced_analytics: bool = True):
    print(BANNER)
    t0 = time.time()

    print("STEP 0: Loading IPL Data")
    print("-" * 60)
    matches, balls = load_ipl_data(use_cache=True)

    print("\nSTEP 1: Feature Engineering")
    print("-" * 60)
    matches_fe, balls_fe = build_features(matches, balls)

    r_q1 = run_q1(matches_fe, save=True)

    r_q2 = run_q2(balls_fe, save=True)

    r_q3 = run_q3(balls_fe, save=True)

    r_q4 = run_q4(matches_fe, balls_fe, save=True)

    if run_advanced_analytics:
        run_advanced(matches_fe, balls_fe, save=True)

    elapsed = time.time() - t0
    print("\n" + "="*60)
    print("  ✅  SUBMISSION SUMMARY")
    print("="*60)

    print(f"""
┌────────────────────────────────────────────────────────────┐
│  REQUIREMENT CHECKLIST                                     │
├────────────────────────────────────────────────────────────┤
│  ✅  Q1: Toss Winner Win Rate vs Toss Loser Win Rate       │
│       → Toss Winner: {r_q1['stats']['toss_winner_win_rate']:.1f}%  Loser: {r_q1['stats']['toss_loser_win_rate']:.1f}%       │
│       → Chart: reports/figures/chart1_toss_impact.png     │
│                                                            │
│  ✅  Q2: Phase Avg Runs — Winners vs Losers                │
│       → Chart: reports/figures/chart2_phase_impact.png    │
│                                                            │
│  ✅  Q3: Top 5 Batters & Bowlers (5 seasons)               │
│       → Seasons: {', '.join(r_q3['seasons'][:3])}…            │
│       → Table: reports/figures/chart3_top_players*.png    │
│                                                            │
│  ✅  Q4: Surprise Insight                                  │
│       → See below ↓                                       │
└────────────────────────────────────────────────────────────┘

🔥 SURPRISE INSIGHT (REQUIRED):
   {r_q4['surprise_sentence']}

All charts saved to: reports/figures/
Advanced charts:     reports/figures/adv_*.png
Pipeline time:       {elapsed:.1f}s
    """)

    return {
        "q1": r_q1, "q2": r_q2,
        "q3": r_q3, "q4": r_q4,
        "matches": matches_fe, "balls": balls_fe,
    }


if __name__ == "__main__":
    results = main(run_advanced_analytics=True)
