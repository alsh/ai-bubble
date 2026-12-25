"""PSY/GSADF backtest spike: known bubbles, the 2026 US correction, China tech.

Run from the repository root:

    python research/psy_backtest.py [--reps 199] [--refresh]

Writes research/output/psy_results.json and one PNG per case group. Raw prices
are cached in research/output/cache/ (git-ignored) and are never published.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import explosive_roots as er  # noqa: E402

OUT = os.path.join(ROOT, "research", "output")
CACHE = os.path.join(OUT, "cache")

# name: (numerator, denominator or None, start, end, frequency, reference peak)
CASES = {
    "validation": {
        "Nasdaq dot-com (weekly)": ("^IXIC", None, "1995-01-01", "2003-12-31", "W", "2000-03-10"),
        "Shanghai 2015 (daily)": ("000001.SS", None, "2013-06-01", "2016-06-30", "D", "2015-06-12"),
    },
    "us_2026": {
        "SOXX / SPY": ("SOXX", "SPY", "2024-01-01", None, "D", "2026-10-05"),
        "NVDA / SPY": ("NVDA", "SPY", "2024-01-01", None, "D", "2026-10-06"),
        "QQQ / SPY": ("QQQ", "SPY", "2024-01-01", None, "D", "2026-10-06"),
        "SOXX": ("SOXX", None, "2024-01-01", None, "D", "2026-10-05"),
        "NVDA": ("NVDA", None, "2024-01-01", None, "D", "2026-10-06"),
        "QQQ": ("QQQ", None, "2024-01-01", None, "D", "2026-10-06"),
        "SPY": ("SPY", None, "2024-01-01", None, "D", "2026-10-06"),
    },
    "us_long_weekly": {
        "SOXX / SPY (weekly)": ("SOXX", "SPY", "2015-01-01", None, "W", "2026-10-05"),
        "NVDA / SPY (weekly)": ("NVDA", "SPY", "2015-01-01", None, "W", "2026-10-06"),
        "QQQ / SPY (weekly)": ("QQQ", "SPY", "2015-01-01", None, "W", "2026-10-06"),
    },
    "china": {
        "HS Tech ETF 3033.HK": ("3033.HK", None, "2023-06-01", None, "D", "2025-10-02"),
        "3033.HK / HSI": ("3033.HK", "^HSI", "2023-06-01", None, "D", "2025-10-02"),
        "KWEB": ("KWEB", None, "2023-06-01", None, "D", "2025-10-02"),
        "KWEB / SPY": ("KWEB", "SPY", "2023-06-01", None, "D", "2025-10-02"),
        "Shanghai Composite": ("000001.SS", None, "2023-06-01", None, "D", "2026-05-13"),
    },
}
NULL_SHUFFLES = {"SOXX / SPY": 20, "HS Tech ETF 3033.HK": 20}


def load_prices(symbols: list[str], refresh: bool) -> pd.DataFrame:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, "closes.pkl")
    if os.path.exists(path) and not refresh:
        frame = pd.read_pickle(path)
        if set(symbols) <= set(frame.columns):
            return frame
    import yfinance as yf
    frame = yf.download(symbols, start="1994-01-01", auto_adjust=True,
                        progress=False)["Close"]
    frame.to_pickle(path)
    return frame


def build_series(frame, num, den, start, end, freq) -> pd.Series:
    cols = [num] + ([den] if den else [])
    data = frame[cols].loc[start:end].dropna()
    if freq == "W":
        data = data.resample("W-FRI").last().dropna()
    series = np.log(data[num]) - (np.log(data[den]) if den else 0.0)
    return series.astype(float)


def summarize(name, series, res, peak: str | None) -> dict:
    idx = series.index
    label = lambda i: idx[i].strftime("%Y-%m-%d")  # noqa: E731
    fmt = lambda eps: [{"start": label(e.start), "end": label(e.end),  # noqa: E731
                        "direction": e.direction, "peak_excess": label(e.peak_index),
                        "steps": e.end - e.start + 1} for e in eps]
    episodes, strict = fmt(res.episodes), fmt(res.episodes_strict)
    out = {
        "name": name, "observations": len(series),
        "first": label(0), "last": label(len(series) - 1),
        "gsadf": round(res.gsadf, 3), "gsadf_cv95": round(res.gsadf_cv, 3),
        "gsadf_rejects_unit_root": bool(res.gsadf > res.gsadf_cv),
        "min_window": res.min_window, "min_duration": res.min_duration,
        "episodes": episodes, "episodes_strict": strict,
        "latest_bsadf": round(float(res.bsadf[-1]), 3),
        "latest_cv95": round(float(res.cv_pointwise[-1]), 3),
    }
    if peak:
        p = int(idx.searchsorted(pd.Timestamp(peak)))
        p = min(p, len(idx) - 1)
        before = [e for e in res.episodes if e.start <= p and e.direction == "up"]
        last = before[-1] if before else None
        window = series.iloc[p:]
        out["reference_peak"] = label(p)
        out["flagged_at_peak"] = bool(last is not None and last.end >= p)
        up_strict = [e for e in res.episodes_strict if e.start <= p and e.direction == "up"]
        out["strict_up_episode_before_peak"] = (
            {"start": label(up_strict[-1].start), "end": label(up_strict[-1].end)}
            if up_strict else None)
        if last is not None:
            out["last_episode_before_peak"] = {
                "start": label(last.start), "end": label(last.end),
                "lead_steps_start_to_peak": p - last.start,
                "end_minus_peak_steps": last.end - p,
            }
        # Drawdown after the reference peak, in the tested (log) series.
        out["max_drawdown_after_peak_pct"] = round(
            float((np.exp(window.min() - series.iloc[p]) - 1) * 100), 1)
        # Share of the pre-peak year the test was flagged.
        lo = max(0, p - (52 if len(idx) and (idx[1] - idx[0]).days >= 5 else 252))
        above = res.bsadf[lo:p + 1] > res.cv_pointwise[lo:p + 1]
        out["share_flagged_prior_year"] = round(float(np.nanmean(above)), 3)
    return out


def shuffled_null(series, reps, shuffles, seed=0) -> dict:
    rng = np.random.default_rng(seed)
    r = np.diff(series.values)
    hits = 0
    episode_steps, strict_any = [], []
    for i in range(shuffles):
        path = np.concatenate([[series.values[0]],
                               series.values[0] + np.cumsum(rng.permutation(r))])
        res = er.psy_test(path, reps=reps, seed=1000 + i)
        hits += res.gsadf > res.gsadf_cv
        episode_steps.append(sum(e.end - e.start + 1 for e in res.episodes))
        strict_any.append(bool(res.episodes_strict))
    return {"shuffles": shuffles, "gsadf_rejections": int(hits),
            "mean_flagged_steps": float(np.mean(episode_steps)),
            "max_flagged_steps": int(np.max(episode_steps)),
            "share_with_any_episode": float(np.mean([s > 0 for s in episode_steps])),
            "share_with_strict_episode": float(np.mean(strict_any))}


def plot_group(group, rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(rows), 2, figsize=(14, 2.6 * len(rows)),
                             squeeze=False, gridspec_kw={"width_ratios": [1, 1]})
    for ax_row, (name, series, res, peak) in zip(axes, rows):
        a, b = ax_row
        a.plot(series.index, series.values, lw=1, color="#3b6ea5")
        a.set_title(f"{name}: log level", fontsize=9)
        b.plot(series.index, res.bsadf, lw=1, color="#222", label="BSADF")
        b.plot(series.index, res.cv_pointwise, lw=1, color="#c0392b", ls="--", label="95% cv (pointwise)")
        b.axhline(res.gsadf_cv, lw=0.8, color="#c0392b", ls=":", label="95% cv (sample-wide)")
        b.set_title(f"GSADF {res.gsadf:.2f} (cv {res.gsadf_cv:.2f})", fontsize=9)
        for ax in (a, b):
            for e in res.episodes:
                color = "#f5b041" if e.direction == "up" else "#85c1e9"
                ax.axvspan(series.index[e.start], series.index[e.end], color=color, alpha=0.35, lw=0)
            for e in res.episodes_strict:
                ax.axvspan(series.index[e.start], series.index[e.end], color="none",
                           hatch="///", edgecolor="#c0392b", lw=0)
            if peak:
                ax.axvline(pd.Timestamp(peak), color="#7d3c98", lw=0.8, ls=":")
            ax.tick_params(labelsize=7)
        b.legend(fontsize=7, loc="upper left")
    fig.suptitle(f"PSY/GSADF: {group} (orange = up episode, blue = down episode, hatched = sample-wide strict, purple dotted = reference peak)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reps", type=int, default=199)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--skip-null", action="store_true")
    args = parser.parse_args()

    symbols = sorted({s for g in CASES.values() for c in g.values() for s in c[:2] if s})
    frame = load_prices(symbols, args.refresh)
    results = {"generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
               "method": "PSY BSADF/GSADF, ADF lags=1, wild-bootstrap 95% cv",
               "bootstrap_reps": args.reps, "groups": {}, "null": {}}
    built = {}
    for group, cases in CASES.items():
        rows, summaries = [], []
        for name, (num, den, start, end, freq, peak) in cases.items():
            series = build_series(frame, num, den, start, end, freq)
            res = er.psy_test(series.values, reps=args.reps, seed=42)
            built[name] = series
            rows.append((name, series, res, peak))
            summaries.append(summarize(name, series, res, peak))
            print(f"[{group}] {name}: GSADF {res.gsadf:.2f} cv {res.gsadf_cv:.2f}, "
                  f"{len(res.episodes)} episodes", flush=True)
        results["groups"][group] = summaries
        plot_group(group, rows, os.path.join(OUT, f"psy_{group}.png"))
    if not args.skip_null:
        for name, n in NULL_SHUFFLES.items():
            results["null"][name] = shuffled_null(built[name], max(49, args.reps // 4), n)
            print(f"[null] {name}: {results['null'][name]}", flush=True)
    with open(os.path.join(OUT, "psy_results.json"), "w") as fh:
        json.dump(results, fh, indent=2)


if __name__ == "__main__":
    main()
