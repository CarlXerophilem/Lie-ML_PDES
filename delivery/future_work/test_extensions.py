"""Offline checks for the follow-up experiments."""
import json
from pathlib import Path
import unittest

from extensions import jump, resonance, wet_step
from flume import load_runs
from inlet import evaluate, summarize

LOGS = Path(__file__).resolve().parents[1]/"logs/future_work"


class FollowUp(unittest.TestCase):
    def test_hydrograph(self):
        data = b"date time 0 9 1 44\ndate time 1 1 0 52\ndate time 1 2 3 63\n"
        self.assertEqual(summarize(data), dict(active_samples=2, meter_l_s=1.5,
                                              command_l_s=1., feed_fraction=.5))
        self.assertEqual(summarize(data), summarize(data.replace(b"63", b"-999")))
        with self.assertRaises(ValueError):
            summarize(data.replace(b" 1 2 ", b" 1 nan "))

    def test_all_configurations(self):
        runs, _, _ = load_runs()
        d = json.loads((LOGS/"inlet.json").read_text())
        result = evaluate(runs, d["measurements"], "upstream")
        for model, scores in result.items():
            self.assertEqual(set(scores["folds"]), {"UC1", "UC2", "UC3"})
            self.assertAlmostEqual(scores["log_rmse"], d["upstream"][model]["log_rmse"])
        self.assertAlmostEqual(result["clip"]["log_rmse"], .603890527)

    def test_surface_split(self):
        maps = json.loads((LOGS/"surface.json").read_text())["per_map"]
        self.assertEqual(len(maps), 11)
        for row in maps:
            self.assertTrue(all(c[0] != row["case"][0] for c in row["trained_cases"]))
            self.assertEqual(row["target_event"], row["from_event"]+1)
            self.assertNotEqual((row["case"], row["target_event"]), ("O4", 3))

    def test_node(self):
        for q, value, roots in [(2, "160/81", 1), (3, "46349/2592", 0), (4, "-96", 1)]:
            result = resonance(q)
            self.assertEqual(result["k6"], value)
            self.assertEqual(len(result["compatible_intervals"]), roots)

    def test_ring(self):
        data = jump()
        self.assertLess(data["momentum_defect"], 1e-10)
        self.assertGreater(data["energy_drop"], 0)
        self.assertAlmostEqual(data["radius"], 1.00121577)

    def test_wet_refinement(self):
        previous = 1.
        for cells in (100, 200, 400):
            result = wet_step(cells)
            self.assertLess(result["volume_defect"], 1e-11)
            self.assertLess(result["depth_mae_m"], previous)
            previous = result["depth_mae_m"]
