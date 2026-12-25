"""Step 2: calibrate PSY episode length against a null, then re-date the cases.

Run from the repository root after research/psy_backtest.py has cached prices:

    python research/psy_calibration.py [--reps 199]

Writes research/output/psy_calibration.json and psy_calibrated.png.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import explosive_roots as er  # noqa: E402
from psy_backtest import CASES, OUT, build_series, load_prices  # noqa: E402

# Cases carried into calibration: known answers plus candidate dashboard series.
SELECTED = [
    ("validation", "Shanghai 2015 (daily)"),
    ("validation", "Nasdaq dot-com (weekly)"),
    ("us_2026", "SOXX / SPY"),
    ("us_2026", "QQQ / SPY"),
    ("us_2026", "NVDA / SPY"),
    ("china", "KWEB"),
    ("china", "HS Tech ETF 3033.HK"),
    ("us_long_weekly", "SOXX / SPY (weekly)"),
]
# Sensitivity grid on the main candidate series.
GRID_CASES = ["SOXX / SPY", "KWEB", "Shanghai 2015 (daily)"]
GRID = [(0, 1.0), (1, 1.0), (2, 1.0), (1, 1.5), (1, 0.75)]  # (lags, min-window factor)


def episodes_json(series, eps):
    return [{"start": series.index[e.start].strftime("%Y-%m-%d"),
             "end": series.index[e.end].strftime("%Y-%m-%d"),
             "direction": e.direction, "steps": e.end - e.start + 1} for e in eps]


def run_case(series, reps, lags=1, window_factor=1.0, seed=7):
    y = series.values
    m0 = int(er.default_min_window(len(y)) * window_factor)
    cal = er.calibrate_min_duration(y, min_window=m0, lags=lags, reps_cv=reps,
                                    reps_null=reps, seed=seed)
    bsadf = er.bsadf_sequence(y, min_window=m0, lags=lags)
    loose = er.date_stamp(bsadf, cal["cv_pointwise"], cal["default_min_duration"], y)
    strict = er.date_stamp(bsadf, cal["cv_pointwise"], cal["min_duration"], y)
    return cal, bsadf, loose, strict


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reps", type=int, default=199)
    args = parser.parse_args()
    symbols = sorted({s for g in CASES.values() for c in g.values() for s in c[:2] if s})
    frame = load_prices(symbols, refresh=False)

    out = {"method": "wild-bootstrap pointwise cv; min duration = 95% quantile of the "
                     "longest null run (+1), from an independent null set",
           "reps": args.reps, "cases": [], "sensitivity": []}
    plots = []
    for group, name in SELECTED:
        num, den, start, end, freq, peak = CASES[group][name]
        series = build_series(frame, num, den, start, end, freq)
        cal, bsadf, loose, strict = run_case(series, args.reps)
        runs = cal["null_longest_runs"]
        row = {
            "name": name, "observations": len(series), "frequency": freq,
            "reference_peak": peak,
            "default_min_duration": cal["default_min_duration"],
            "calibrated_min_duration": cal["min_duration"],
            "null_share_any_default_episode": float(np.mean(runs >= cal["default_min_duration"])),
            "null_longest_run_quantiles": {q: float(np.quantile(runs, q / 100))
                                           for q in (50, 90, 95, 99)},
            "episodes_default": episodes_json(series, loose),
            "episodes_calibrated": episodes_json(series, strict),
            "latest_state": ("explosive " + strict[-1].direction
                             if strict and strict[-1].end == len(series) - 1 else "none"),
        }
        out["cases"].append(row)
        plots.append((name, series, bsadf, cal["cv_pointwise"], loose, strict, peak))
        print(f"{name}: default L={row['default_min_duration']} "
              f"(null FWE {row['null_share_any_default_episode']:.0%}) -> calibrated "
              f"L={row['calibrated_min_duration']}; survivors "
              f"{[(e['start'], e['end'], e['direction']) for e in row['episodes_calibrated']]}",
              flush=True)

    for name in GRID_CASES:
        group = next(g for g, n in SELECTED if n == name)
        num, den, start, end, freq, _ = CASES[group][name]
        series = build_series(frame, num, den, start, end, freq)
        for lags, factor in GRID:
            cal, _, _, strict = run_case(series, max(99, args.reps // 2), lags, factor)
            entry = {"name": name, "lags": lags, "min_window": cal["min_window"],
                     "calibrated_min_duration": cal["min_duration"],
                     "episodes_calibrated": episodes_json(series, strict)}
            out["sensitivity"].append(entry)
            print(f"[grid] {name} lags={lags} m0={cal['min_window']} "
                  f"L={cal['min_duration']}: "
                  f"{[(e['start'], e['end'], e['direction']) for e in entry['episodes_calibrated']]}",
                  flush=True)

    with open(os.path.join(OUT, "psy_calibration.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    plot(plots, os.path.join(OUT, "psy_calibrated.png"))


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(rows), 1, figsize=(12, 2.2 * len(rows)), squeeze=False)
    for ax, (name, series, bsadf, cv, loose, strict, peak) in zip(axes[:, 0], rows):
        ax.plot(series.index, bsadf, lw=0.9, color="#222", label="BSADF")
        ax.plot(series.index, cv, lw=0.9, color="#c0392b", ls="--", label="95% cv")
        for e in loose:
            ax.axvspan(series.index[e.start], series.index[e.end], color="#d5d8dc", alpha=0.6, lw=0)
        for e in strict:
            color = "#f5b041" if e.direction == "up" else "#85c1e9"
            ax.axvspan(series.index[e.start], series.index[e.end], color=color, alpha=0.8, lw=0)
        if peak:
            ax.axvline(pd.Timestamp(peak), color="#7d3c98", lw=0.8, ls=":")
        ax.set_title(name, fontsize=9)
        ax.tick_params(labelsize=7)
    axes[0, 0].legend(fontsize=7, loc="upper left")
    fig.suptitle("Calibrated PSY dating (grey = default log T rule, orange/blue = "
                 "null-calibrated up/down, purple dotted = reference peak)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
