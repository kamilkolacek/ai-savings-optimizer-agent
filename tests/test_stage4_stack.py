"""Stage 4: the decision rules, stacking without double counting, and commitments hour by hour."""
import unittest

from ai_savings_optimizer.commit import commit_cost, size_pool
from ai_savings_optimizer.profile import pool_load
from ai_savings_optimizer.stack import decide

from tests.helpers import MiniBase, MiniInputs, answer_key, as_text, read, sample_run


class TestDecide(unittest.TestCase):
    ok = {"passing": True, "margin": 0.02, "has_prefix": True}

    def test_each_rule(self):
        self.assertEqual(decide("batch", self.ok, 5000, 1, latency_need=1), "not a candidate")
        self.assertEqual(decide("caching", dict(self.ok, has_prefix=False), 5000, 1), "not a candidate")
        self.assertEqual(decide("trim", dict(self.ok, passing=False), 5000, 1), "reject")
        self.assertEqual(decide("trim", self.ok, 400, 0), "defer")                   # under $500 a month
        self.assertEqual(decide("trim", self.ok, 3000, 10), "defer")                 # pays back in 3.3 months
        self.assertEqual(decide("trim", dict(self.ok, margin=0.005), 5000, 1), "pilot")   # under a point
        self.assertEqual(decide("trim", self.ok, 5000, 1), "do")
        self.assertEqual(decide("commitment", {"passing": True, "margin": None}, 1500, 1), "defer")  # under $2,000
        self.assertEqual(decide("commitment", {"passing": True, "margin": None}, 2500, 1), "pilot")  # always a person


class TestStack(unittest.TestCase):
    def test_a_lever_after_another_saves_less_than_alone(self):
        opp = {(o["lever"], o["target"]): o for o in sample_run()["opps"]}
        rd = opp[("trim", "reply-draft")]
        self.assertAlmostEqual(rd["standalone"], 10168.01, places=2)
        self.assertAlmostEqual(rd["stacked"], 8303.88, places=2)             # after routing moved a fifth

    def test_stacking_shrinks_call_notes_items_into_defers(self):
        opp = {(o["lever"], o["target"]): o for o in sample_run()["opps"]}
        for lever in ("trim", "caching"):
            o = opp[(lever, "call-notes")]
            self.assertEqual(o["rec"], "defer")
            self.assertGreater(o["standalone"], 2000)
            self.assertLess(o["stacked"], 1000)

    def test_the_waterfall_equals_the_answer_key(self):
        self.assertEqual(read(sample_run()["out"] / "waterfall.csv"), answer_key("waterfall"))

    def test_the_commitments_equal_the_answer_key(self):
        self.assertEqual(read(sample_run()["out"] / "commitments.csv"), answer_key("commitments"))


def mini_pool(pattern, price=0.5):
    """Pool BIG: one unit serves 60K tokens an hour at `price` an hour; 1 token of load = 1 input token."""
    inputs = MiniInputs()
    inputs.add_skill("s")
    sheet = {"capacity_itpm_per_unit": 1000.0, "min_units": 1, "usd_per_unit_hour": price}
    inputs.commit_sheet[("p", "BIG")] = {"monthly": sheet, "1-year": dict(sheet, usd_per_unit_hour=price * 0.85)}
    base = MiniBase(inputs, hours=len(pattern))
    base.add("s", requests=1, unc=1.0, cac=0, out=0, pattern=pattern)
    return base


class TestCommitments(unittest.TestCase):
    def test_a_unit_count_must_still_save_at_20_percent_lower_volume(self):
        base = mini_pool([120_000.0] * 48)         # flat load of exactly 2 units
        load, burst = pool_load(base, base.segs(), ("p", "BIG"))
        two, _ = commit_cost(base, ("p", "BIG"), load, burst, 2, "monthly")
        one, _ = commit_cost(base, ("p", "BIG"), load, burst, 1, "monthly")
        self.assertLess(two, one)                  # 2 units are cheapest at plan volume...
        r = size_pool(base, base.segs(), ("p", "BIG"))
        self.assertEqual(r["best_n"], 1)           # ...but lose money at 80%, so the agent keeps 1
        self.assertGreater(r["downside_saving"], 0)

    def test_business_hours_load_fools_the_monthly_average(self):
        day = [180_000.0 if 9 <= h < 17 else 0.0 for h in range(24)]
        base = mini_pool(day * 2)
        r = size_pool(base, base.segs(), ("p", "BIG"))
        self.assertEqual(r["naive_n"], 1)
        self.assertGreater(r["naive_saving"], 0)   # the average says a unit pays off...
        self.assertEqual(r["best_n"], 0)           # ...hour by hour it sits idle 16 hours a day

    def test_the_sample_traps_are_refused(self):
        pools = {r["pool"]: r for r in sample_run()["pools"].values()}
        self.assertEqual(pools["gcp_vertex/VX-PRO"]["best_n"], 0)
        self.assertEqual(pools["gcp_vertex/VX-PRO"]["naive_n"], 26)
        self.assertEqual(pools["azure_openai/AZ-LARGE"]["best_n"], 0)
        self.assertEqual(pools["aws_bedrock/BR-LARGE"]["best_n"], 21)

    def test_five_stage4_checks_pass(self):
        rows = [c for c in sample_run()["checks"].rows if c["stage"] == 4]
        self.assertEqual([c["pass"] for c in rows], ["yes"] * 5)
        self.assertEqual(rows[0]["got"], "92,513.32")


class TestRegister(unittest.TestCase):
    def test_the_register_equals_the_answer_key_row_by_row(self):
        self.assertEqual(read(sample_run()["out"] / "register.csv"), answer_key("opportunities"))

    def test_as_text_helper_matches_a_csv_round_trip(self):
        self.assertEqual(as_text([{"a": 1, "b": ""}]), [{"a": "1", "b": ""}])


if __name__ == "__main__":
    unittest.main()
