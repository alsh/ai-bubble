# PSY/GSADF explosive-root spike: results (2026-12-20)

Follow-up to [power-exponents-reassessment.md](power-exponents-reassessment.md), option C.

- **Code:** `src/explosive_roots.py` (numpy only), tests in `tests/test_explosive_roots.py`.
- **Backtest:** `research/psy_backtest.py`, which writes `research/output/psy_results.json` and `psy_*.png`.
- **Settings:** ADF lag 1, PSY minimum window `r0 = 0.01 + 1.8/√T`, minimum episode length `log T` steps, 199 wild-bootstrap reps (Rademacher). Yahoo adjusted closes, last session 2026-12-18.

The test is **not wired into the dashboard or the agent**.

## How to read it

- **BSADF(t)** uses only data up to t, so it can be read in real time. When it's above its 95% critical value, prices are growing faster than a random walk explains.
- **Pointwise episodes** compare BSADF with a per-date critical value. This is the standard PSY dating rule and it is sensitive.
- **Strict episodes** compare BSADF with the sample-wide GSADF critical value. This keeps the false-alarm rate at 5% across the whole sample.
- **Direction:** the right-tailed ADF with an intercept *also* fires on accelerating crashes below the window mean. Every episode is labelled up or down by the level change across it.

## Results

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
- **The October peak itself was not.** The flags turned off about four months before the top. The final leg was a grind up, not an acceleration. **The test gave no warning at the peak.**
- **NVDA's 2025–26 rise was never explosive.** Its only significant episode is the *crash* in November, which the direction label correctly marks as down.
- In the longer weekly view, semis relative to SPY have two explosive episodes in 11 years: 2020-11 → 2021-02 (followed by the 2022 semis bear market) and 2026-05 → 06 (followed by the autumn 2026 correction). Both preceded large drawdowns, but with lags of 4–10 months.

### China

| Series (daily 2023-06 →) | GSADF vs cv95 | Up episodes | Down episodes | Context |
|---|---|---|---|---|
| HS Tech ETF 3033.HK | **4.09 > 3.34** | 2024-09-27 → 10-07 | | Sep-2024 stimulus spike; peak 2025-10-02, then −50% |
| KWEB | **3.19 > 3.01** | **2025-09-11 → 09-22** | | 8 trading days before the 2025-10-02 peak, then −49% |
| 3033.HK / HSI | 2.06 < 3.07 | | 2024-01, 2026-02 | |
| KWEB / SPY | 2.40 < 3.24 | | seven, 2026-02 → 2026-11 | Grinding underperformance during the 2026 decline |
| Shanghai Composite | 2.32 < 4.60 | 2025-08-15 → 08-26 | 2024-09 (pre-stimulus slide) | Peak 2026-05-13, then −18% |

- **KWEB's acceleration into the October 2025 top is the closest thing to a real-time warning in the whole spike.** It came about two weeks before the peak.
- The September 2024 Hang Seng Tech jump was a policy shock. PSY flags it like any other explosive move; it can't tell a policy shock from a bubble.

### Null check: shuffled returns (order destroyed, distribution kept)

| Surrogates of | GSADF false rejections | Any pointwise episode | Longest flagged run | Any strict episode |
|---|---|---|---|---|
| SOXX / SPY (20) | 0 / 20 | **80%** | 135 days | 0% |
| 3033.HK (20) | 0 / 20 | **65%** | 91 days | 0% |

**Pointwise episodes are mostly noise.** Short episodes of one to six weeks show up in most random reshufflings. Most of the US and China episodes above fall in the length range that shuffled series also produce; only Shanghai 2015, at about 3 months, stands out. The strict rule never fires on surrogates, but it also never fires on the real data: no real BSADF stays above the sample-wide value for `log T` consecutive days.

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
- **At a 5% familywise false-alarm rate, the test can't confirm any episode on this data, including the two textbook bubbles.** Shanghai 2015 comes closest at about p 0.08.
- **Earlier results depended on the seed.** KWEB's single "pre-peak warning" disappears with a different bootstrap draw.

## Verdict against the gate

**The gate is not passed.** "Flag known episodes" and "stay quiet on the null" cannot both hold on daily or weekly price data over 3–9 years. With the standard rule, episodes are mostly noise. With a calibrated rule, nothing is ever flagged.

The first-pass table above is kept as a record but **should not be read as evidence**. Its episodes all sit inside the null's normal range.

## Decision: do not replace the panel with a PSY flag

A dashboard "explosive / not explosive" flag would repeat the power-exponents mistake: a precise-looking signal that the data cannot support. Recommendations:

1. **Finish step 1 regardless:** remove the power-exponents panel, its LLM calls, the unused workflow variable and its data file.
2. **Keep this spike as a documented negative result.** `src/explosive_roots.py` and both research scripts stay on the branch for reproducibility and are not imported by the agent.
3. **If a quantitative panel is wanted later,** use one of these instead:
   - **PSY in the setting it was designed for:** a monthly valuation ratio over a long history, such as Shiller CAPE or price/dividend since 1871. That gives T ≈ 1,800 months, and `log T` ≈ 7 months is a meaningful duration. This answers "is the broad US market valuation explosive?", not an AI-specific question.
   - **Plain descriptive context with no test statistic:** valuation percentiles versus history, top-10 market-cap concentration, and the size of current drawdowns. These are honest numbers that need no null-model calibration.

## Original next steps (superseded by step 2)

1. **Calibrate the episode rule to the null.** Require an up episode to be longer than the 95th percentile of the longest shuffled-surrogate run (on the order of 3–6 months daily), or use the Phillips–Shi (2020) rolling-horizon familywise critical values. Report the empirical false-alarm rate.
2. **Test valuation ratios, not just prices**, as PSY intended (price/dividend in the original). Use forward P/E or price-to-sales for SOXX and NVDA, if a free point-in-time source exists. This separates "fast fundamental growth" from "price outrunning fundamentals".
3. **Run a sensitivity grid** over lag order (0/1/BIC), minimum window, an iid-Gaussian vs. a wild-bootstrap null, and daily vs. weekly data. Make sure the 2026 conclusions don't hinge on one setting.
4. **Possible product shape:** a small panel that reports "explosive up / explosive down / none" per series with its episode history, an "explosive ≠ overvalued, not a forecast" disclaimer, and no LLM interpretation. Do this only after steps 1–3.
