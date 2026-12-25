# Power exponents: reassessment (2026-12-20)

**Status:** decided 2026-12-22: panel removed (option A); the PSY/GSADF replacement (option C) was not adopted because its episode dating failed null calibration, see [psy-gsadf-spike.md](psy-gsadf-spike.md). **Data:** `data/power_exponents.json` as of session 2026-12-18 (120 points per instrument, 2026-07-01 → 2026-12-18), methodology `power-exponents-dfa1-hill-v2`.

## TL;DR

Under simulation, the panel's numbers can't be told apart from what textbook null models of returns produce. In six months it has not shown anything a reader could act on, or anything specific to an AI bubble. The recommendation is to **retire DFA-1/Hill and replace it with an explosive-root bubble test (PSY/GSADF) on an AI-vs-market relative price**. That class of math was built to answer the question The Canary asks.

## 1. What the experiment measured

| Metric | Observed range, 4 instruments | Same estimator under null models (5–95%, 252 obs) |
|---|---|---|
| H (DFA-1, signed returns) | 0.33 – 0.56 (medians 0.40–0.49) | iid normal **0.37 – 0.61**; GARCH-t4 0.35 – 0.63 |
| H fit R² | 0.90 – 0.99 (median ~0.95) | iid normal **0.94 – 0.99** (median 0.978) |
| h_long (scales 25–63) | 0.27 – 0.79 | iid normal **0.25 – 0.72** |
| h_abs (absolute returns) | 0.45 – 0.79 (medians 0.52–0.68) | iid 0.40 – 0.63; **GARCH-t4 0.49 – 0.82** |
| Hill alpha (1000 obs, k≈100) | 2.65 – 3.58 (medians 2.9–3.3) | true Pareto α=3: **2.63 – 3.55**; GARCH-t4: 1.84 – 3.09 |
| \|h_baseline_z\| > 2 | 10–19% of days | 5% nominal if it were a real z-score |

Script: a temporary null-simulation script (not committed). It reuses `compute_dfa_scaling_law` and `hill_tail_estimate` directly.

## 2. What we learned

1. **H is noise at this window length.** Nearly every observed H falls inside the 90% band that iid Gaussian returns give with 252 observations. NVDA's 0.327 is the only marginal exception. The autumn "decline" in H (e.g. SPY 0.53 → 0.41) is about one null standard deviation. A 252-return DFA can't measure a persistence regime to the precision the dashboard implies.
2. **High R² carries no information.** Pure white noise gets a *higher* median R² (0.978) than the real series do (~0.95). A good straight-line fit is what any random walk produces, which the methodology doc already warns about.
3. **h_long can't be estimated.** It spans 0.25–0.72 under iid noise, because it rests on 4–5 boxes per scale. The short-vs-long split and the "crossover" language in the AI interpretations come from that variance.
4. **h_abs ≈ 0.6–0.7 is just volatility clustering.** A plain GARCH(1,1)-t reproduces it exactly. It is a stylized fact known since the 1990s, not an AI-specific signal.
5. **Alpha ≈ 3 is the known "inverse cubic law"** (Gopikrishnan et al. 1998; Gabaix 2009). Over six months it moved within its own sampling spread, and the 1000-day window makes it nearly static. On GARCH data Hill is also biased (α≈2.6 against a t4 tail of 4), so its level is hard to interpret.
6. **The baseline z-score works like a false-alarm generator.** Rolling windows overlap, so consecutive H values are strongly autocorrelated. |z|>2 fires 2–4× more often than the label suggests.
7. **The instruments mostly measure one thing.** H for QQQ and SPY correlates at 0.90. The "AI proxies" track the broad market, and nothing isolates AI-specific behavior.
8. **The AI interpretations add cost, not information.** That's four extra LLM calls a day. The text restates the numbers and then repeats the caveats. It has no signal to interpret.
9. **The engineering held up** and is worth reusing: atomic artifacts, provenance fields, failure isolation, stale-data handling, the frontend graph and instrument selector, and keeping diagnostics out of the editorial score.
10. **The process lesson: validate before publishing.** A null-model simulation like the one above takes an hour. It should be the gate for any next diagnostic, before UI and LLM plumbing.

Also open: `POWER_EXPONENTS_ENABLED` is passed by the workflow but `agent.py` never reads it.

## 3. Options

### A. Write up and scrap
Remove `src/power_exponents.py`, its tests, the dashboard panel, the four LLM calls and `data/power_exponents.json`. Keep this document. Moving `docs/power-exponents.md` to an archive section is optional.
- **Pro:** less code, about four fewer LLM calls a day, and the dashboard stays honest.
- **Con:** The Canary is left with only the LLM opinion and no quantitative counterweight.

### B. Improve the existing experiment
Changes that would make it statistically defensible:
- Show null bands (iid, shuffled, GARCH) on the charts, or plot H minus the null median and drop the z-score.
- Replace DFA-1 with a better-conditioned estimator: a local Whittle / GPH on |r| for long memory, or DFA on a longer window (≥1000 obs).
- Replace Hill with a POT/GPD fit plus a Hill plot, or with time-varying tails from a fitted GARCH-t.
- Run a pre-registered backtest (e.g. 2000, 2008, 2020, 2022 drawdowns) with walk-forward holdouts.

**Verdict:** after these fixes the panel would *still* describe generic return statistics. Neither long memory nor tail index has a solid theoretical or empirical link to bubbles. It's a lot of work for a measurement that answers the wrong question. **Not recommended.**

### C. New math aimed at the actual question (recommended)
The Canary asks whether AI equity prices are in an explosive, bubble-like phase. Econometrics has standard tools for exactly that:

1. **PSY / GSADF explosive-root test** (Phillips, Shi & Yu 2015; Phillips, Wu & Yu 2011). These are recursive right-tailed ADF tests. They date-stamp periods where log prices grow faster than a random walk (an explosive AR root), and the Dallas Fed and BIS use them for asset-bubble monitoring. Apply them to:
   - the **AI-vs-market relative price**, log(SOXX/SPY) and log(QQQ/SPY), which removes the common market factor that drowns the current panel (point 7);
   - optionally to price-to-earnings or price-to-sales where fundamentals exist.
   - Output: a BSADF statistic over time against a bootstrapped 95% critical value, with "explosive episode" date ranges.
   - It's numpy-only, 5–20 years of daily or weekly data from the existing yfinance fetch, and costs no LLM calls.
   - It's validated by construction. Critical values come from simulation under a random-walk null, which is exactly the gate this experiment lacked. Historical checks are easy: 1999–2000 Nasdaq, 2021 semis, NVDA 2023–24.
   - Caveats: it detects *explosiveness*, not imminent collapse. It is sensitive to minimum window and lag choices, and it can flag strong fundamental growth as "explosive".
2. **LPPLS** (Sornette, Johansen, Ledoit). A log-periodic power-law fit that estimates a critical time t_c. It's the famous "bubble power law", but fits are notoriously unstable and prone to overfitting, and they need large ensemble fitting (the FCO "DS LPPLS Confidence" approach). It could be a stage-two add-on that reuses PSY episodes as candidate windows. Not recommended as a starting point.
3. **Cheap structural fragility indicators**, which are descriptive and easy to validate:
   - *Concentration:* the share of the top-10 names in S&P 500 or QQQ market cap.
   - *Absorption ratio* (Kritzman et al. 2011): the variance share of the first PCA factors across a stock basket. Rising coupling means more fragility.
   - *Critical-slowing-down early-warning signals* (Scheffer et al. 2009): rolling lag-1 autocorrelation and variance with Kendall-τ trend tests and surrogate-data nulls. This one is closest in spirit to the current experiment, but it comes with a proper null test.

## 4. Recommendation and rollout

1. **Now:** freeze the panel. Stop the four interpretation LLM calls, and remove the dead `POWER_EXPONENTS_ENABLED` variable or wire it up.
2. **Spike, about a day:** implement PSY/GSADF in a standalone module with simulated critical values. Back-test it on log(SOXX/SPY), log(QQQ/SPY) and NVDA (2015 onward), plus Nasdaq 1995–2002 if data allows. Gate: it must flag the known episodes and stay quiet on shuffled or random-walk surrogates.
3. **If the gate passes:** replace the power-exponents panel with it, reusing the artifact, provenance and graph infrastructure. Keep it out of the editorial score at first, as with the current panel. Later it could become an input to the editorial prompt as a quantitative anchor.
4. **If the gate fails:** go with option A, and consider concentration and the absorption ratio as a lightweight descriptive panel.

## References

- P. C. B. Phillips, S. Shi, J. Yu (2015), *Testing for Multiple Bubbles*, International Economic Review 56(4). doi:10.1111/iere.12132
- P. C. B. Phillips, Y. Wu, J. Yu (2011), *Explosive Behavior in the 1990s Nasdaq*, International Economic Review 52(1). doi:10.1111/j.1468-2354.2010.00625.x
- D. Sornette (2003), *Why Stock Markets Crash*, Princeton UP; Filimonov & Sornette (2013), *A stable and robust calibration scheme of the LPPL model*, Physica A 392.
- M. Kritzman, Y. Li, S. Page, R. Rigobon (2011), *Principal Components as a Measure of Systemic Risk*, J. Portfolio Management 37(4).
- M. Scheffer et al. (2009), *Early-warning signals for critical transitions*, Nature 461.
- P. Gopikrishnan et al. (1998), *Inverse cubic law for the distribution of stock price variations*, Eur. Phys. J. B 3; X. Gabaix (2009), *Power Laws in Economics and Finance*, Annu. Rev. Econ. 1.
- R. Cont (2001), *Empirical properties of asset returns: stylized facts and statistical issues*, Quantitative Finance 1.
