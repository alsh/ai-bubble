"""PSY/GSADF explosive-root tests (research spike, not wired into the dashboard).

Implements the recursive right-tailed ADF tests of Phillips, Shi & Yu (2015,
"Testing for Multiple Bubbles", International Economic Review 56(4)):

* ADF(r1, r2): t-statistic of ``b`` in
  ``dy_t = a + b*y_{t-1} + sum_i phi_i*dy_{t-i} + e_t`` over one window.
* BSADF(r2): sup of ADF over all window starts r1 for a fixed end r2. It uses
  only observations up to r2, so the BSADF sequence is a real-time statistic.
* GSADF: sup of BSADF over all ends: one test for "any explosive episode".

Critical values come from a heteroskedasticity-robust wild bootstrap of the
unit-root null (Phillips & Shi 2020, "Real time monitoring of asset markets:
bubbles and crises", Handbook of Statistics 42). An episode is date-stamped
when BSADF exceeds its critical value for at least ``min_duration`` steps.

Explosiveness means prices grew faster than a random walk can explain. It does
not by itself mean overvaluation, and it is not a crash forecast.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


def default_min_window(n: int) -> int:
    """PSY rule of thumb r0 = 0.01 + 1.8/sqrt(T), as a count of observations."""
    return max(int(math.floor((0.01 + 1.8 / math.sqrt(n)) * n)), 10)


def default_min_duration(n: int, delta: float = 1.0) -> int:
    """PSY date-stamping rule: an episode must last at least delta*log(T) steps."""
    return max(int(math.floor(delta * math.log(n))), 1)


def _design(y: np.ndarray, lags: int) -> tuple[np.ndarray, np.ndarray]:
    """Regression rows for t = lags+1 .. T-1: Z = [1, y_{t-1}, dy_{t-1..t-lags}]."""
    dy = np.diff(y)
    rows = len(y) - 1 - lags
    if rows <= 0:
        raise ValueError("series too short for the requested lag order")
    columns = [np.ones(rows), y[lags:-1]]
    for i in range(1, lags + 1):
        columns.append(dy[lags - i:len(dy) - i])
    return np.column_stack(columns), dy[lags:]


def bsadf_sequence(y, *, min_window: int | None = None, lags: int = 1) -> np.ndarray:
    """Return BSADF aligned to ``y``: NaN where fewer than min_window rows exist.

    All window regressions come from cumulative sums of cross products, so one
    call costs O(T^2) small solves, vectorized over every window start.
    """
    y = np.asarray(y, dtype=float)
    if y.ndim != 1 or not np.all(np.isfinite(y)):
        raise ValueError("y must be a finite one-dimensional series")
    n = len(y)
    m0 = default_min_window(n) if min_window is None else int(min_window)
    z, d = _design(y, lags)
    rows, p = z.shape
    if m0 <= p + 1:
        raise ValueError("min_window must exceed the number of regressors + 1")

    zero = np.zeros((1, p, p))
    czz = np.concatenate([zero, np.cumsum(z[:, :, None] * z[:, None, :], axis=0)])
    czd = np.concatenate([np.zeros((1, p)), np.cumsum(z * d[:, None], axis=0)])
    cdd = np.concatenate([[0.0], np.cumsum(d * d)])

    out = np.full(n, np.nan)
    for end in range(m0 - 1, rows):           # inclusive last row of the window
        starts = np.arange(0, end - m0 + 2)   # window rows [start, end]
        xtx = czz[end + 1] - czz[starts]
        xtd = czd[end + 1] - czd[starts]
        dd = cdd[end + 1] - cdd[starts]
        m = (end + 1 - starts).astype(float)
        try:
            inv = np.linalg.inv(xtx)
        except np.linalg.LinAlgError:
            inv = np.linalg.pinv(xtx)
        beta = np.einsum("nij,nj->ni", inv, xtd)
        ssr = np.maximum(dd - np.einsum("ni,ni->n", beta, xtd), 0.0)
        sigma2 = ssr / (m - p)
        se = np.sqrt(sigma2 * inv[:, 1, 1])
        with np.errstate(divide="ignore", invalid="ignore"):
            stats = np.where(se > 0, beta[:, 1] / se, np.nan)
        if np.any(np.isfinite(stats)):
            out[end + lags + 1] = np.nanmax(stats)
    return out


def adf_window(y, *, lags: int = 1) -> float:
    """Plain ADF t-statistic on the whole series (reference implementation)."""
    z, d = _design(np.asarray(y, dtype=float), lags)
    beta, *_ = np.linalg.lstsq(z, d, rcond=None)
    resid = d - z @ beta
    sigma2 = resid @ resid / (len(d) - z.shape[1])
    cov = sigma2 * np.linalg.inv(z.T @ z)
    return float(beta[1] / math.sqrt(cov[1, 1]))


def wild_bootstrap_bsadf(y, *, min_window: int | None = None, lags: int = 1,
                         reps: int = 199, seed: int = 0) -> np.ndarray:
    """BSADF sequences under a unit-root null with the data's heteroskedasticity.

    Each replicate rebuilds a driftless random walk from the demeaned observed
    increments multiplied by Rademacher signs, which keeps volatility clustering
    in time but removes any explosive drift. Returns an array (reps, T).
    """
    y = np.asarray(y, dtype=float)
    rng = np.random.default_rng(seed)
    e = np.diff(y)
    e = e - e.mean()
    sims = np.empty((reps, len(y)))
    for b in range(reps):
        w = rng.choice((-1.0, 1.0), size=len(e))
        path = np.concatenate([[y[0]], y[0] + np.cumsum(w * e)])
        sims[b] = bsadf_sequence(path, min_window=min_window, lags=lags)
    return sims


@dataclass(frozen=True)
class Episode:
    start: int
    end: int          # inclusive index of the last flagged step
    peak_index: int   # index of max BSADF/critical-value excess in the episode
    direction: str = "up"  # "up" bubble-like rise, "down" accelerating decline


@dataclass
class PSYResult:
    bsadf: np.ndarray
    cv_pointwise: np.ndarray  # 95% bootstrap quantile per date
    gsadf: float
    gsadf_cv: float           # 95% bootstrap quantile of the sample sup
    episodes: list[Episode]          # pointwise cv: sensitive, many false alarms
    episodes_strict: list[Episode]   # sample-wide GSADF cv: 5% familywise
    min_window: int
    min_duration: int
    lags: int
    reps: int


def date_stamp(bsadf: np.ndarray, cv, min_duration: int, y=None) -> list[Episode]:
    """Runs of BSADF > cv lasting at least ``min_duration`` steps.

    The right-tailed ADF with an intercept also rejects for an accelerating
    *decline* (a crash below the window mean), so when ``y`` is given each
    episode is labelled by the sign of the level change across it.
    """
    cv = np.broadcast_to(np.asarray(cv, dtype=float), bsadf.shape)
    above = np.nan_to_num(bsadf, nan=-np.inf) > np.nan_to_num(cv, nan=np.inf)
    episodes, start = [], None
    for i, flag in enumerate(np.append(above, False)):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            if i - start >= min_duration:
                seg = bsadf[start:i] - cv[start:i]
                direction = "up"
                if y is not None:
                    direction = "up" if y[i - 1] >= y[max(start - 1, 0)] else "down"
                episodes.append(Episode(start, i - 1, start + int(np.nanargmax(seg)),
                                        direction))
            start = None
    return episodes


def longest_run_above(bsadf: np.ndarray, cv) -> int:
    """Length of the longest consecutive run with BSADF > cv."""
    above = np.nan_to_num(bsadf, nan=-np.inf) > np.nan_to_num(
        np.broadcast_to(np.asarray(cv, dtype=float), bsadf.shape), nan=np.inf)
    best = run = 0
    for flag in above:
        run = run + 1 if flag else 0
        best = max(best, run)
    return best


def calibrate_min_duration(y, *, min_window: int | None = None, lags: int = 1,
                           reps_cv: int = 199, reps_null: int = 199, alpha: float = 0.05,
                           seed: int = 0) -> dict:
    """Null-calibrated episode length: the familywise version of PSY dating.

    Critical values come from one set of wild-bootstrap paths. A second,
    independent set measures how long null paths stay above those values. The
    (1 - alpha) quantile of the longest null run is the minimum duration that
    keeps the chance of *any* false episode in the sample near alpha.
    """
    y = np.asarray(y, dtype=float)
    n = len(y)
    m0 = default_min_window(n) if min_window is None else int(min_window)
    sims = wild_bootstrap_bsadf(y, min_window=m0, lags=lags, reps=reps_cv, seed=seed)
    cv = np.full(n, np.nan)
    valid = np.any(np.isfinite(sims), axis=0)
    cv[valid] = np.nanpercentile(sims[:, valid], 100.0 * (1.0 - alpha), axis=0)
    null = wild_bootstrap_bsadf(y, min_window=m0, lags=lags, reps=reps_null, seed=seed + 1)
    runs = np.array([longest_run_above(row, cv) for row in null])
    duration = int(np.ceil(np.quantile(runs, 1.0 - alpha))) + 1
    return {"cv_pointwise": cv, "min_duration": duration, "null_longest_runs": runs,
            "default_min_duration": default_min_duration(n), "min_window": m0}


def psy_test(y, *, min_window: int | None = None, lags: int = 1, reps: int = 199,
             alpha: float = 0.05, min_duration: int | None = None,
             seed: int = 0) -> PSYResult:
    """Full PSY procedure: BSADF, bootstrap critical values, GSADF, episodes."""
    y = np.asarray(y, dtype=float)
    n = len(y)
    m0 = default_min_window(n) if min_window is None else int(min_window)
    dur = default_min_duration(n) if min_duration is None else int(min_duration)
    stat = bsadf_sequence(y, min_window=m0, lags=lags)
    sims = wild_bootstrap_bsadf(y, min_window=m0, lags=lags, reps=reps, seed=seed)
    q = 100.0 * (1.0 - alpha)
    cv = np.full(n, np.nan)
    valid = np.isfinite(stat)
    cv[valid] = np.nanpercentile(sims[:, valid], q, axis=0)
    gsadf_cv = float(np.nanpercentile(np.nanmax(sims, axis=1), q))
    return PSYResult(
        bsadf=stat, cv_pointwise=cv, gsadf=float(np.nanmax(stat)), gsadf_cv=gsadf_cv,
        episodes=date_stamp(stat, cv, dur, y),
        episodes_strict=date_stamp(stat, gsadf_cv, dur, y), min_window=m0, min_duration=dur,
        lags=lags, reps=reps,
    )
