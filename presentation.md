# Beyond the Coin Toss: Debunking Conventional Wisdom in IPL Cricket Analytics
*IPL Crunch ’26 Analytics Challenge Portfolio Submission & Slide Deck Outline*

## 📄 Slide/Page 1: Title & Executive Summary
### The Problem Statement
In professional T20 cricket, coaches, commentators, and fans rely heavily on traditional rules of thumb to guide match strategy. During pre-tournament interviews, team strategists and commentators frequently make assertions such as:
> *"Winning the toss is half the battle won. If we control the toss, we control the match."*
> *"Modern T20 matches are won or lost at the death. We focus our training almost entirely on the final 5 overs."*
> *"In the modern game, 200 is the new par. If we put 200 on the board, our bowlers can defend it with their eyes closed."*

This project was built to stress-test these assertions against **1,239 IPL matches** spanning **19 seasons (2008–2026)** and comprising over **300,000 deliveries**. 

### Key Outcomes
I chose these three core metrics to present to stakeholders because they demonstrate engineering optimization, analysis scale, and data-backed debunking of conventional wisdom:

| **45s → 0.9s** | **1,239** | **74.9%** |
| :---: | :---: | :---: |
| *Pipeline Run Time (Cached)* | *IPL Matches Analyzed* | *Win Rate of 200+ Scores* |

---

## 📄 Slide/Page 2: Architecture & Engineering Design
### Reproducible Project Architecture
I chose a modular, config-driven project structure because separating raw data processing, feature engineering, and visualization scripts guarantees code reproducibility and prevents "notebook sprawl." 

```
ipl-crunch-26/
├── configs/
│   └── config.py          # Central source of truth (seasons, colors, styles)
├── data/
│   ├── raw/               # 1,239 raw JSON files (never modified)
│   └── processed/         # Cached Parquet files
├── reports/
│   └── figures/           # 12 premium generated charts
├── src/
│   ├── utils/
│   │   ├── data_loader.py # Parsing + caching
│   │   └── plot_helpers.py# Dark-mode styling, watermarks
│   ├── features/
│   │   └── feature_engineering.py
│   └── analysis/          # Individual scripts for Q1–Q4
└── run_pipeline.py        # Master pipeline execution script
```

### The Caching Iteration

* **The Pivot**: I chose to implement a PyArrow-backed Parquet caching layer in `data_loader.py`. I chose Parquet because it preserves column data types and allows high-performance columnar reading. On subsequent runs, the pipeline checks the cache and runs in **under 1 second**, representing a **98% reduction in runtime**.

### Data Flow Diagram
```mermaid
graph TD
    A[Raw JSONs: 1,239 files] --> B{Cache Checked?}
    B -- No --> C[Parse Match & Ball events]
    C --> D[Save as Parquet matches.parquet & balls.parquet]
    B -- Yes --> E[Load cached Parquet files]
    D --> F[Feature Engineering]
    E --> F
    F --> G[Central Configuration configs/config.py]
    G --> H[Analysis Engine]
    H --> I[Q1 Toss Impact binomial test]
    H --> J[Q2 Phase Analysis winner vs loser]
    H --> K[Q3 Top 5 Players 2022-2026]
    H --> L[Q4 Hypothesis Engine 8 tests]
    H --> M[Advanced Venue & Evolution Analytics]
```

---

## 📄 Slide/Page 3: Toss Impact Analysis
### The Question
*Do teams that win the toss actually win more matches?*

### Analytical Methodology
* **Statistical Rigor**: I chose a **Binomial Test** (with a null hypothesis $H_0: p = 0.5$) rather than just plotting raw percentages. I chose this because comparing toss-win percentages directly is highly prone to noise, and we needed to mathematically prove if the margin was statistically significant or simple random variance.
* **Toss Decision Breakdown**: I chose to split the data by the captain's decision (*field first* vs. *bat first*) because the advantage lies not in the coin flip itself, but in how captains exploit the ground conditions.

### Findings & Evidence
* **Toss Winner Win Rate**: **51.6%** (626 wins out of 1,214 matches with clear outcomes).
* **Toss Loser Win Rate**: **48.4%** (588 wins).
* **Statistical Test**: Binomial $p$-value = **0.2630**.
* **Toss Decision Win Rates**: Choosing to **field first wins 54.8%** of matches, whereas choosing to **bat first wins only 45.5%**.

> [!IMPORTANT]
> **Key Insight**: The toss outcome itself is **statistically insignificant** ($p = 0.263 > 0.05$). However, the decision *after* winning the toss is highly significant. Captains who choose to field first secure a **9.3% win rate advantage** over those who choose to bat.

> [!WARNING]
> **What Didn't Work**: We initially generated a donut chart to compare toss winners and losers. I chose to throw this out and replace it with a two-bar vertical chart with a dashed baseline at 50% because the two-bar chart directly highlights the lack of divergence from the coin-flip baseline.

---

## 📄 Slide/Page 4: Game Phase Decisiveness
### The Question
*Which phase — Powerplay, Middle Overs, or Death Overs — is most linked to winning?*

### Analytical Methodology
* **Aggregating Runs**: I chose to calculate the average runs scored per phase per match for winners vs. losers. I chose a grouped bar chart with **delta ($\Delta$) markers** representing the runs gap between groups because it visually highlights which phase creates the largest separation.

### Findings & Evidence
Comparing average runs scored by winners vs. losers across all three phases:

| Phase | Winner Avg Runs | Loser Avg Runs | Run Gap ($\Delta$) |
| :--- | :---: | :---: | :---: |
| **Powerplay (Overs 1–6)** | 51.5 | 45.5 | **+5.9** |
| **Middle Overs (Overs 7–15)** | **74.6** | **66.8** | **+7.8** |
| **Death Overs (Overs 16–20)** | 47.4 | 43.3 | **+4.1** |

### The Middle-Overs Gap
* **The Death-Over Bias**: conventional wisdom dictates that the final overs are the most critical. 
* **The Reality**: The **Middle Overs (Overs 7–15)** showed the largest gap between winners and losers ($\Delta = 7.8$ runs), which is **90% larger** than the gap in the death overs ($\Delta = 4.1$ runs).

> [!TIP]
> **Key Insight**: Teams that dominate the middle overs win approximately **44% of the total runs advantage** across the match. This phase is the most decisive because it represents 45% of the total deliveries where run accumulation and wicket preservation must be balanced.

---

## 📄 Slide/Page 5: Player Leaderboards (2022–2026)
### The Question
*Who are the top 5 batters and top 5 bowlers across 5 seasons?*

### Analytical Methodology
* **Strict Filter Scope**: I chose the 5 most recent complete seasons (**2022, 2023, 2024, 2025, and 2026**) as the time boundary. 
* **Rigor in Ranking**: Batters are ranked by **Total Runs** (with Strike Rate and Average per Match as secondary context). Bowlers are ranked by **Total Wickets** (with Economy Rate and Average as context).

> [!WARNING]
> **What Didn't Work**: In our first iteration of the player aggregation script, we loaded all-time historical data. This resulted in retired players dominating the lists. I chose to pivot and implement a season filter array in our configuration file to ensure the player analysis reflects only the last 5 seasons.

### The Elite Performers (2022–2026)

#### Top 5 Batters by Runs
| Rank | Player | Runs | Matches | Strike Rate | Avg/Match | 4s | 6s |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 🥇 **1** | **Shubman Gill** | **3,065** | 73 | 152.79 | 41.99 | 292 | 113 |
| 🥈 **2** | V Kohli | **2,935** | 74 | 145.08 | 39.66 | 284 | 102 |
| 🥉 **3** | JC Buttler | **2,621** | 69 | 150.55 | 37.99 | 260 | 119 |
| **4** | KL Rahul | **2,549** | 64 | 143.44 | 39.83 | 227 | 105 |
| **5** | B Sai Sudharsan | **2,431** | 54 | 149.97 | 45.02 | 245 | 82 |

#### Top 5 Bowlers by Wickets
| Rank | Player | Wickets | Matches | Economy | Avg | SR |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| 🥇 **1** | **YS Chahal** | **99** | 71 | 8.83 | 23.62 | 16.1 |
| 🥈 **2** | B Kumar | **87** | 72 | 8.68 | 26.64 | 18.4 |
| 🥉 **3** | Rashid Khan | **86** | 74 | 8.32 | 26.83 | 19.3 |
| **4** | Arshdeep Singh | **86** | 72 | 9.46 | 28.86 | 18.3 |
| **5** | HV Patel | **83** | 60 | 9.47 | 23.61 | 15.0 |

---

## 📄 Slide/Page 6: The 200+ Score Guarantee Myth
### The Question
*One genuine surprising insight discovered from the data (backed by evidence).*

### Analytical Methodology
I chose to build a **Hypothesis Testing Engine** in `q4_surprise_insight.py` that evaluated **8 distinct hypotheses** and ranked them using a custom **"Evidence × Effect"** score:
$$\text{Score} = \text{Effect Size} \times (-\log_{10}(p\text{-value}))$$
I chose this systematic approach because manual selection of "surprise" insights is highly vulnerable to subjective bias.

### Top Ranked Hypotheses
1. **200+ Score Guarantee Myth** (Score: **368.95**, $p < 0.0001$)
2. **Death-Over Dot Ball Paradox** (Score: **75.74**, $p < 0.0001$)
3. **Field-First Trend Acceleration** (Score: **58.77**, $p = 0.0021$)

### The Winning Surprising Insight
> **"Posting 200+ scores only wins 74.9% of matches — just 36.9% more than teams scoring under 200 — debunking the myth that 200+ is a 'guaranteed win' total in modern T20 cricket."**

* **The Evidence**: In 1,239 IPL matches, a team scoring 200+ in the first innings still loses **25.1% of the time**. Chasing teams have adapted to high-run pressure, meaning that bowling units are now the true differentiators in high-scoring encounters.

---

## 📄 Slide/Page 7: Retrospective & What I'd Do Differently
### Technical Retrospective
* **Configuration is King**: Setting up a centralized design system and season definition in `config.py` saved us during iterations. When we had to shift our player stats filter from all-time to the last 5 seasons, it was a single line change that propagated through the entire codebase.
* **Group Minor Categories**: In our advanced wicket distribution chart, we initially plotted all 10 dismissal types. This caused the labels for rare types (like *obstructing the field*) to overlap on the donut chart. I chose to map these to an "Others" category and shift the labels to a sidebar legend. This iteration completely resolved the overlap.

### What I'd Do Differently Next Time
1. **Implement an Upstream Schema Validator**:
   * *Why*: I chose to write custom pandas column mappings for wide runs and wickets. An upstream Pydantic schema validation layer would have caught mismatched JSON keys (like missing bowler details in washed-out matches) before they reached our loader.
2. **Deploy an Interactive Dashboard (Streamlit/Plotly)**:
   * *Why*: I chose static Matplotlib charts because they give precise pixel-control over color weights and sports-brand watermarking. However, static charts limit interactive venue and player filtering.
3. **Automate 50+ Hypothesis Evaluations**:
   * *Why*: Our Q4 ranking engine was limited to 8 hard-coded hypotheses. I would build a dynamic feature generator that correlates all engineered metrics against the match outcome to surface even more counter-intuitive insights.
