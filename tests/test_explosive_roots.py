import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import explosive_roots as er  # noqa: E402


class ExplosiveRootTests(unittest.TestCase):
    def test_bsadf_matches_direct_adf_regressions(self):
        rng = np.random.default_rng(1)
        y = np.cumsum(rng.normal(size=120))
        m0, lags = 30, 1
        fast = er.bsadf_sequence(y, min_window=m0, lags=lags)
        for t in (40, 77, 119):
            # window rows [s, t-lags-1]  <=>  y[s : t+1]
            direct = max(er.adf_window(y[s:t + 1], lags=lags)
                         for s in range(0, t + 1 - (m0 + lags)))
            self.assertAlmostEqual(fast[t], direct, places=8)
        self.assertTrue(np.all(np.isnan(fast[:m0 + lags])))

    def test_detects_and_dates_a_simulated_bubble(self):
        rng = np.random.default_rng(7)
        n, t_e, t_c = 400, 250, 320
        # PSY (2015) DGP: random walk, explosive AR(1) phase, then collapse.
        y = np.full(n, 100.0)
        for t in range(1, n):
            e = rng.normal()
            if t_e <= t < t_c:
                y[t] = 1.02 * y[t - 1] + e
            elif t == t_c:
                y[t] = y[t_e] + e                      # collapse to pre-bubble level
            else:
                y[t] = y[t - 1] + e
        res = er.psy_test(y, reps=49, seed=3)
        self.assertGreater(res.gsadf, res.gsadf_cv)
        # Pointwise critical values can add short false episodes elsewhere;
        # require one episode that starts inside the true explosive phase.
        self.assertTrue(any(t_e <= ep.start < t_c for ep in res.episodes), res.episodes)

    def test_random_walk_false_alarm_rate_is_bounded(self):
        rng = np.random.default_rng(11)
        flagged = 0
        trials = 20
        for i in range(trials):
            y = np.cumsum(rng.normal(scale=0.01, size=250))
            res = er.psy_test(y, reps=49, seed=i)
            flagged += res.gsadf > res.gsadf_cv
        self.assertLessEqual(flagged, 4)  # nominal 5%; loose bound for 20 trials

    def test_accelerating_decline_is_labelled_down(self):
        bsadf = np.array([0.0, 2.0, 2.5, 3.0, 0.0])
        y = np.array([10.0, 9.0, 7.0, 4.0, 3.5])
        eps = er.date_stamp(bsadf, 1.0, 2, y)
        self.assertEqual([(e.start, e.end, e.direction) for e in eps], [(1, 3, "down")])
        eps = er.date_stamp(bsadf, 1.0, 2, -y)
        self.assertEqual(eps[0].direction, "up")

    def test_longest_run_and_calibrated_duration(self):
        self.assertEqual(er.longest_run_above(np.array([0, 2, 2, 0, 2, 2, 2, np.nan]), 1.0), 3)
        y = 100 + np.cumsum(np.random.default_rng(5).normal(size=200))
        cal = er.calibrate_min_duration(y, reps_cv=39, reps_null=39, seed=1)
        self.assertEqual(len(cal["null_longest_runs"]), 39)
        self.assertGreater(cal["min_duration"], int(np.quantile(cal["null_longest_runs"], 0.5)))
        self.assertEqual(len(cal["cv_pointwise"]), len(y))

    def test_rejects_bad_input(self):
        with self.assertRaises(ValueError):
            er.bsadf_sequence([1.0, np.nan, 2.0] * 20)
        with self.assertRaises(ValueError):
            er.bsadf_sequence(np.arange(50.0), min_window=3)


if __name__ == "__main__":
    unittest.main()
