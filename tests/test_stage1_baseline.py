"""Stage 1: the hourly log, contract pricing and the January baseline."""
import copy
import tempfile
import unittest
from pathlib import Path

from ai_savings_optimizer.__main__ import run
from ai_savings_optimizer.baseline import hourly_vs_daily

from tests.helpers import MiniBase, MiniInputs, read, sample_run


class TestBaseline(unittest.TestCase):
    def test_the_baseline_equals_the_anomaly_agents_january_if_fixed_figure(self):
        base = sample_run()["base"]
        self.assertAlmostEqual(base.month_cost(base.segs()), 429759.94, places=2)

    def test_the_window_is_four_weeks_and_scales_by_one_factor(self):
        base = sample_run()["base"]
        self.assertEqual((base.window_days, base.hours, base.month_days), (28, 672, 31))
        self.assertAlmostEqual(base.window_cost, 353534.52, places=2)
        self.assertAlmostEqual(base.volume, 1.0980, places=4)
        self.assertAlmostEqual(base.volume, base.to_month * 28 / 31, places=12)

    def test_one_segment_per_skill(self):
        self.assertEqual(len(sample_run()["base"].segments), 12)

    def test_baseline_csv_adds_to_the_baseline_and_shares_add_to_one(self):
        rows = read(sample_run()["out"] / "baseline.csv")
        self.assertEqual(len(rows), 12)
        self.assertAlmostEqual(sum(float(r["month_cost_usd"]) for r in rows), 429759.94, places=1)
        self.assertAlmostEqual(sum(float(r["share_of_baseline"]) for r in rows), 1.0, places=3)
        self.assertEqual(rows[0]["skill"], "answer-gen")        # the biggest line item

    def test_pricing_uses_the_contract_rates_the_batch_discount_and_extras(self):
        inputs = MiniInputs()
        inputs.add_skill("s")
        base = MiniBase(inputs, hours=1)
        seg = base.add("s", requests=1, unc=1_000_000, cac=1_000_000, out=100_000)
        self.assertAlmostEqual(base.cost(seg), 10 + 1 + 5)               # $10 + $1 + 0.1M x $50
        seg["batch"] = True
        self.assertAlmostEqual(base.cost(seg), 8)                        # half price on batch
        seg["extra"] = 2.0
        self.assertAlmostEqual(base.cost(seg), 10)                       # extras are not discounted


class TestStage1Checks(unittest.TestCase):
    def test_four_stage1_checks_pass(self):
        rows = [c for c in sample_run()["checks"].rows if c["stage"] == 1]
        self.assertEqual([c["pass"] for c in rows], ["yes"] * 4)
        self.assertEqual(rows[1]["got"], "8,064")

    def test_a_changed_hourly_row_is_caught(self):
        inputs = copy.deepcopy(sample_run()["inputs"])
        self.assertEqual(hourly_vs_daily(inputs), 0)
        inputs.hourly[5]["output_tokens"] = str(int(inputs.hourly[5]["output_tokens"]) + 1)
        self.assertEqual(hourly_vs_daily(inputs), 1)

    def test_another_month_is_refused_until_config_changes(self):
        code, result = run("2027-02", Path(tempfile.mkdtemp(prefix="aso_test_")), quiet=True)
        self.assertEqual((code, result), (1, {}))


if __name__ == "__main__":
    unittest.main()
