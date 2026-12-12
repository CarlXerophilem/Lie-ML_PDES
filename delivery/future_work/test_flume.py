"""Replay checks for the pinned QM4ZOO metadata-only evaluation."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from flume import (
    COMPOSITION_RIDGES,
    SEEDS,
    evaluate,
    fit_gsd,
    gsd_predict,
    load_runs,
    mass_fit,
    mass_predict,
    pinned_bytes,
)


class FlumeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strict, cls.legacy, cls.provenance = load_runs()

    def test_source_key_correction_not_imputation(self):
        strict = {r.key: r for r in self.strict}
        legacy = {r.key: r for r in self.legacy}
        self.assertEqual(len(strict), 24)
        self.assertEqual(len(legacy), 24)
        self.assertEqual(set(strict) - set(legacy), {"UC3_C7_LF_33"})
        self.assertEqual(set(legacy) - set(strict), {"UC3_C7_SF_34"})
        self.assertAlmostEqual(strict["UC3_C7_LF_33"].report_mass_kg, 106.41995)
        self.assertEqual(strict["UC3_C7_LF_33"].q_clips_l_s, (1.5, 1.5, 1.5))
        self.assertEqual(len(strict["UC1_C2_SF_07"].missing_mass_row_names), 4)
        self.assertEqual(self.provenance["mass_rows_without_values"], 4)

    def test_exact_crlf_reconstruction_only(self):
        content = b"1\tA\r\n2\tB\r\n"
        expected = sha256(content).hexdigest()
        with TemporaryDirectory() as td:
            f = Path(td) / "input.txt"
            f.write_bytes(content.replace(b"\r\n", b"\n"))
            self.assertEqual(pinned_bytes(f, expected), content)
            f.write_bytes(content.replace(b"B", b"C"))
            with self.assertRaises(ValueError):
                pinned_bytes(f, expected)

    def test_composition_is_sample_support_only(self):
        r = {r.key: r for r in self.strict}
        self.assertIsNone(r["UC3_C7_LF_33"].gsd_target)
        self.assertEqual(sum(s.gsd_target is not None for s in self.strict), 21)
        self.assertEqual(sum(s.gsd_mass_coverage == 1 for s in self.strict), 18)
        self.assertLess(r["UC1_C2_LF_06"].gsd_mass_coverage, 1)
        for s in self.strict:
            if s.gsd_target is not None:
                self.assertAlmostEqual(sum(s.gsd_target), 1)
                self.assertGreaterEqual(min(s.gsd_target), 0)

    def test_held_out_targets_never_enter_predictions(self):
        from dataclasses import replace

        before = evaluate(self.strict, "upstream")
        changed = [
            (
                replace(r, report_mass_kg=r.report_mass_kg * 100, gsd_target=(1.0,) + (0.0,) * 7)
                if r.uc == "UC1"
                else r
            )
            for r in self.strict
        ]
        after = evaluate(changed, "upstream")
        fold = next(f for f in before["folds"] if f["held_out"] == "UC1")
        perturbed = next(f for f in after["folds"] if f["held_out"] == "UC1")
        self.assertEqual(fold["fit"], perturbed["fit"])
        self.assertEqual({k["key"] for k in fold["predictions"]} & set(fold["train_keys"]), set())
        for a, b in zip(fold["predictions"], perturbed["predictions"]):
            self.assertEqual(a["mass_predictions_kg"], b["mass_predictions_kg"])
            self.assertEqual(a["gsd_predictions"], b["gsd_predictions"])
            self.assertNotEqual(a["observed_mass_kg"], b["observed_mass_kg"])

    def test_models_in_edge_cases(self):
        q, y = np.full(3, 1.5), np.log([1.0, 2.0, 8.0])
        fit = mass_fit(q, y, "power")
        self.assertAlmostEqual(fit[1], 0)
        self.assertAlmostEqual(mass_predict([2.3], "power", fit)[0], y.mean())
        q = np.array([1.2, 1.3, 2.1, 2.2])
        fit = mass_fit(q, np.log([2.0, 3.0, 10.0, 20.0]), "threshold_hybrid", 1.4, 0.001)
        self.assertTrue(np.all(fit[1:] >= 0))
        self.assertTrue(np.all(np.diff(mass_predict(q, "threshold_hybrid", fit, 1.4)) >= 0))
        p = np.array([[0.0, 1.0], [0.8, 0.2], [0.3, 0.7], [0.6, 0.4]])
        p_hat = gsd_predict(q, fit_gsd(q, p, COMPOSITION_RIDGES[0]))
        self.assertTrue(np.all(p_hat > 0))
        np.testing.assert_allclose(p_hat.sum(axis=1), 1)

    def test_multiple_bootstraps_are_replayable_and_not_identical(self):
        a = evaluate(self.strict, "upstream", SEEDS[0])
        b = evaluate(self.strict, "upstream", SEEDS[0])
        c = evaluate(self.strict, "upstream", SEEDS[1])
        self.assertEqual(a, b)
        self.assertNotEqual(a["pooled_mass_metrics"], c["pooled_mass_metrics"])
        for report in (a, b, c):
            self.assertEqual(sum(f["n_test"] for f in report["folds"]), 24)
            for fold in report["folds"]:
                self.assertTrue(all(not k.startswith(fold["held_out"]) for k in fold["train_keys"]))


if __name__ == "__main__":
    unittest.main()
