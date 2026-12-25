# PSY/GSADF explosive-root spike: results (2026-12-20)

Follow-up to [power-exponents-reassessment.md](power-exponents-reassessment.md), option C.

- **Code:** `src/explosive_roots.py` (numpy only), tests in `tests/test_explosive_roots.py`.
- **Backtest:** `research/psy_backtest.py`, which writes `research/output/psy_results.json` and `psy_*.png`.
- **Settings:** ADF lag 1, PSY minimum window `r0 = 0.01 + 1.8/√T`, minimum episode length `log T` steps, 199 wild-bootstrap reps (Rademacher). Yahoo adjusted closes, last session 2026-12-18.

The test is **not wired into the dashboard or the agent**.

## How to read it

- **BSADF(t)** uses only data up to t. When it's above its 95% critical value, prices are moving more explosively than a random walk explains. The critical values here are bootstrapped from the *full* sample, so the backtest is not strictly real-time: thresholds at early dates use later volatility.
- **Pointwise episodes** compare BSADF with a per-date critical value. This is the standard PSY dating rule and it is sensitive.
- **Strict episodes** compare BSADF with the sample-wide GSADF critical value. This keeps the false-alarm rate at 5% across the whole sample.
- **Direction:** the right-tailed ADF with an intercept *also* fires on accelerating crashes below the window mean. Every episode is labelled up or down by the level change across it.

## Results

The whole-sample GSADF test is significant at 5% for **7 of 17 series**. In every case the statistic exceeds the threshold on a single day or week. The date matters, because it isn't always the event of interest:

| Significant series | Date of the maximum | What it reflects |
|---|---|---|
| Shanghai 2015 (daily) | 2014-12-08 | First leg of the bubble, six months before the peak |
| SOXX / SPY (weekly) | 2026-06-19 | Spring-2026 semiconductor melt-up |
| QQQ / SPY (weekly) | 2020-05-15 | 2020 rebound; borderline (3.324 vs 3.319) |
| NVDA, NVDA / SPY (daily) | 2026-11-20 | The November crash, not a run-up |
| 3033.HK, KWEB (daily) | 2024-10-02 | September-2024 stimulus spike |

These 5% levels are per series. They are not corrected for testing 17 overlapping series.

### Known-answer checks

| Series | GSADF vs cv95 | Up episode (pointwise) | Reference peak |
|---|---|---|---|
| Shanghai Composite, daily 2013-06 → 2016-06 | **4.07 > 3.83** | 2015-03-12 → 2015-06-18 (also 2014-11-24 → 2015-01-16) | 2015-06-12, then −49% |
| Nasdaq Composite, weekly 1995 → 2003 | 2.11 < 3.31 | 2000-02-04 → 2000-03-31 | 2000-03-10, then −77% |

Both bubbles are dated correctly, and the flags switch off within days of the top. The dot-com GSADF misses significance. The wild bootstrap reuses the bubble's own large increments, which inflates its null critical values; this is the cost of robustness.

### US: autumn 2026 correction (peak 5–6 Oct 2026)

| Series (daily 2024 →) | GSADF vs cv95 | Up episodes | Down episodes | After the peak |
|---|---|---|---|---|
| SOXX / SPY | 2.78 < 3.49 | 2026-04-16 → 06-04, 06-11 → 06-25 | none | −30% |
| SOXX | 2.05 < 3.55 | 2026-04-30 → 06-04 | none | −37% |
| QQQ / SPY | 3.26 < 3.82 | 2026-05-05 → 05-14, 05-21 → 06-04 | none | −10% |
| QQQ | 1.21 < 3.43 | 2024-07, 2026-05 (two short ones) | none | −20% |
| NVDA / SPY | **3.86 > 3.02** | none | **2026-11-09 → 11-20 (the crash)** | −44% |
| NVDA | **4.11 > 3.08** | 2024-06 (short) | **2026-11-12 → 11-20 (the crash)** | −50% |
| SPY | 1.11 < 3.67 | 2024-07 (short) | none | −12% |
| SOXX / SPY weekly 2015 → | **3.17 > 2.96** | 2020-11 → 2021-02, 2026-05 → 2026-06 | none | |

- **The spring-2026 semiconductor/Nasdaq melt-up was explosive** (April–June). Semis relative to the market show it most clearly.
- **The October peak itself was not.** The flags turned off about four months before the top. The final leg was a grind up, not an acceleration. **No series was flagged at the peak.**
- **NVDA's 2025–26 rise was never explosive.** The significant result is the *crash* in November, which the direction label correctly marks as down.
- In the longer weekly view, semis relative to SPY have two explosive episodes in 11 years: 2020-11 → 2021-02 (followed by the 2022 semis bear market) and 2026-05 → 06 (followed by the autumn 2026 correction). Both preceded large drawdowns, but with lags of 4–10 months.

### China

| Series (daily 2023-06 →) | GSADF vs cv95 | Up episodes | Down episodes | Context |
|---|---|---|---|---|
| HS Tech ETF 3033.HK | **4.09 > 3.34** | 2024-09-27 → 10-07 | | Sep-2024 stimulus spike; peak 2025-10-02, then −50% |
| KWEB | **3.19 > 3.01** | 2025-09-11 → 09-22 | | Significance comes from the 2024-10-02 stimulus spike, not this episode, which ended 8 trading days before the 2025-10-02 peak (then −49%) |
| 3033.HK / HSI | 2.06 < 3.07 | | 2024-01, 2026-02 | |
| KWEB / SPY | 2.40 < 3.24 | | seven, 2026-02 → 2026-11 | Grinding underperformance during the 2026 decline |
| Shanghai Composite | 2.32 < 4.60 | 2025-08-15 → 08-26 | 2024-09 (pre-stimulus slide) | Peak 2026-05-13, then −18% |

- KWEB has a short pointwise episode about two weeks before its October 2025 top, but it is **not a reliable warning**: it plays no part in KWEB's significant GSADF result, and it disappears with another bootstrap seed (step 2).
- The September 2024 Hang Seng Tech jump was a policy shock. PSY flags it like any other explosive move; it can't tell a policy shock from a bubble.

### Null check: shuffled returns (order destroyed, distribution kept)

| Surrogates of | GSADF false rejections | Any pointwise episode | Most flagged days in one surrogate (total) | Any strict episode |
|---|---|---|---|---|
| SOXX / SPY (20) | 0 / 20 | **80%** | 135 days | 0% |
| 3033.HK (20) | 0 / 20 | **65%** | 91 days | 0% |

**Pointwise episodes are mostly noise.** Short episodes of one to six weeks show up in most random reshufflings. Step 2 compares episode lengths with the null directly. The strict rule never fires on surrogates, but it also never fires on the real data: no real BSADF stays above the sample-wide value for `log T` consecutive days.

**Now (2026-12-18):** no series is in an explosive episode in either direction.

## Step 2: null-calibrated dating (`research/psy_calibration.py`)

Critical values come from 199 wild-bootstrap paths. A second, independent set of 199 null paths measures the **longest run** each spends above those critical values. The 95% quantile of that run length becomes the minimum episode length, which keeps the chance of *any* false episode in the sample near 5%. Output: `research/output/psy_calibration.json` and `psy_calibrated.png`.

| Series | False-episode rate with the default `log T` = 6-step rule | Null longest run: median / 90% / 95% | Calibrated minimum length | Longest real episode | Survives |
|---|---|---|---|---|---|
| Shanghai 2015 (daily) | 76% | 11 / 52 / 83 days | 84 | 72 days (≈ p 0.08) | no |
| Nasdaq dot-com (weekly) | 50% | 6 / 33 / 52 weeks | 53 | 9 weeks | no |
| SOXX / SPY (daily) | 69% | 11 / 38 / 53 days | 55 | 35 days (≈ p 0.12) | no |
| QQQ / SPY (daily) | 75% | 12 / 34 / 48 days | 50 | 11 days | no |
| NVDA / SPY (daily) | 74% | 10 / 30 / 49 days | 50 | 10 days | no |
| KWEB (daily) | 78% | 13 / 49 / 74 days | 76 | 0* | no |
| 3033.HK (daily) | 74% | 13 / 41 / 67 days | 69 | 7 days | no |
| SOXX / SPY (weekly) | 75% | 11 / 38 / 61 weeks | 63 | 21 weeks | no |

\* With this bootstrap seed, KWEB's September-2025 episode no longer crossed the critical value at all. The earlier result depended on the seed.

Sensitivity grid: lag order 0/1/2 and minimum window ×0.75/×1/×1.5 on SOXX/SPY, KWEB and Shanghai 2015. **No calibrated episode survives in any of the 15 configurations.**

What this shows:

- **The standard PSY dating rule is far too loose on daily prices.** It has a 50–78% chance of producing a false episode somewhere in a 3-year sample. BSADF is highly persistent: once a window start produces a large statistic, it stays large as the end extends, so null paths sit above the critical value for weeks. The asymptotic `log T` rule doesn't account for that.
- **With episode length calibrated to a 5% false-alarm rate, no individual episode can be confirmed, including the two textbook bubbles.** Shanghai 2015 comes closest at about p 0.08. This applies to the length-based dating rule only. The GSADF test is a separate 5% test and is significant for 7 of 17 series (see Results). The length rule also has low power: it ignores how far BSADF exceeds the threshold.
- **Earlier results depended on the seed.** KWEB's single "pre-peak warning" disappears with a different bootstrap draw.

## Verdict against the gate

**The gate is not passed.** The test detects some explosive behaviour, but it can't date episodes reliably on this data:

- GSADF finds significant explosiveness in 7 of 17 series and gave 0/40 false rejections on shuffled returns. It says only that something explosive happened somewhere in the sample, and two of the seven are crashes.
- Episode dating is the part a dashboard needs. With the standard rule, false episodes are common. With the length-calibrated rule, nothing is flagged.
- No series was flagged at the October 2026 or October 2025 peaks.

The episode dates in the first-pass tables are kept as a record. **No single one should be read as evidence**: their lengths are all within the null's 95% range.

## Decision: do not replace the panel with a PSY flag

A dashboard "explosive / not explosive" flag would repeat the power-exponents mistake: a precise-looking signal that the data cannot support. Recommendations:

1. **Remove the power-exponents panel regardless,** with its LLM calls, unused workflow variable and data file. Done in December 2026.
2. **Keep this spike as a documented research result.** `src/explosive_roots.py` and both research scripts stay in the repository for reproducibility and are not imported by the agent.
3. **If a quantitative panel is wanted later,** use one of these instead:
   - **PSY in the setting it was designed for:** a monthly valuation ratio over a long history, such as Shiller CAPE or price/dividend since 1871. That gives T ≈ 1,800 months, and `log T` ≈ 7 months is a meaningful duration. This answers "is the broad US market valuation explosive?", not an AI-specific question.
   - **Plain descriptive context with no test statistic:** valuation percentiles versus history, top-10 market-cap concentration, and the size of current drawdowns. These are honest numbers that need no null-model calibration.

## Original next steps (superseded by step 2)

1. **Calibrate the episode rule to the null.** Require an up episode to be longer than the 95th percentile of the longest shuffled-surrogate run (on the order of 3–6 months daily), or use the Phillips–Shi (2020) rolling-horizon familywise critical values. Report the empirical false-alarm rate.
2. **Test valuation ratios, not just prices**, as PSY intended (price/dividend in the original). Use forward P/E or price-to-sales for SOXX and NVDA, if a free point-in-time source exists. This separates "fast fundamental growth" from "price outrunning fundamentals".
3. **Run a sensitivity grid** over lag order (0/1/BIC), minimum window, an iid-Gaussian vs. a wild-bootstrap null, and daily vs. weekly data. Make sure the 2026 conclusions don't hinge on one setting.
4. **Possible product shape:** a small panel that reports "explosive up / explosive down / none" per series with its episode history, an "explosive ≠ overvalued, not a forecast" disclaimer, and no LLM interpretation. Do this only after steps 1–3.
