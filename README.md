# Beyond the Coin Toss: Debunking Conventional Wisdom in IPL Cricket Analytics
*IPL Crunch ’26 Analytics Submission | 100% Reproducible Pipeline*

---

## 🏆 Key Findings

* **Q1: The Toss Paradox**: Toss winners win just **51.6%** of matches—statistically insignificant ($p = 0.263$). However, captains choosing to **field first win 54.8%** of the time compared to only **45.5%** when batting first.
* **Q2: The Decisive Phase**: Contrary to the "death overs are everything" myth, the **Middle Overs (7–15)** show the largest scoring gap between winners and losers ($\Delta = 7.8$ runs), compared to the Death Overs ($\Delta = 4.1$ runs).
* **Q3: Modern Champions (2022–2026)**:
  * **Top Batter**: Shubman Gill (3,065 runs, 152.79 Strike Rate)
  * **Top Bowler**: Yuzvendra Chahal (99 wickets, 8.83 Economy)
* **Q4: The 200+ Run Myth**: Posting a score of 200+ in the first innings only wins **74.9%** of the time (p < 0.0001), debunking the idea that 200+ is a guaranteed victory in modern IPL matches.

---

## 🚀 One-Command Reproduction

You can reproduce the entire analysis, run the statistical hypothesis engines, and regenerate all 12 premium visualizations in a single command.

### 1. Prerequisites
Ensure you have the required analytical libraries installed:
```bash
pip install pandas numpy matplotlib scipy pyarrow
```

### 2. Execution
Run the master pipeline script from the root of the project:
```bash
python3 run_pipeline.py
```

* **Data Loading Output**: 
  * First run: parses all 1,239 nested JSON files (~45 seconds).
  * Subsequent runs: loads from the PyArrow Parquet cache in **under 1 second**.

---

## 🏗️ Repository Architecture

* `configs/config.py`: Central design tokens, color palette, and season filters (single source of truth).
* `data/processed/`: Parquet cache of parsed matches and ball-by-ball deliveries.
* `reports/figures/`: Destination folder for all 12 generated premium plots.
* `src/utils/data_loader.py`: JSON parsing engine with automatic schema alignment and caching.
* `src/utils/plot_helpers.py`: Global styling script setting up dark mode theme and watermarks.
* `src/analysis/`:
  * `q1_toss_impact.py`: Binomial test and toss-decision breakdown.
  * `q2_phase_analysis.py`: Run aggregation and phase delta calculation.
  * `q3_top_players.py`: Tabular representations of 5-season player metrics.
  * `q4_surprise_insight.py`: 8-hypothesis testing and ranking engine.
  * `advanced_analytics.py`: Advanced venue intelligence, death specialists, and wicket type trends.

---

## 📊 Outputs Checklist
When you run the pipeline, the following files are saved to `reports/figures/`:

| **Required Visuals** | **Description** |
| :--- | :--- |
| `chart1_toss_impact.png` | Two-bar vertical chart showing win rate against 50% baseline. |
| `chart2_phase_impact.png` | Grouped bar chart comparing winners vs losers with delta ($\Delta$) annotations. |
| `chart3_top_players_table.png` | Premium styled table displaying top batters & bowlers. |
| `chart4_surprise_insight.png` | Plot contrasting chasing win rate & the field-first strategic trend. |

| **Advanced Visuals (Bonus)** | **Description** |
| :--- | :--- |
| `chart1b_toss_seasonal_trend.png`| Season-by-season toss winner win rate trend (19 seasons). |
| `chart2b_phase_dotball.png` | Dot ball percentage comparison between winners and losers. |
| `chart3b_top_players_bars.png` | Horizontal bar chart of player leaderboards. |
| `adv_venue_intelligence.png` | Average first-innings score and field decision rate by ground. |
| `adv_scoring_evolution.png` | Historical trend of innings totals and Runs Per Over (RPO). |
| `adv_death_specialists.png` | Top 10 death bowlers ranked by economy rate. |
| `adv_powerplay_batters.png` | Top 10 Powerplay hitters ranked by strike rate. |
| `adv_wicket_distribution.png` | Donut & stacked bar distribution of wickets (without label overlap). |
