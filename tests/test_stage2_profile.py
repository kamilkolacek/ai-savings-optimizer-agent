"""Stage 2: the workload profile and the hourly load of each model pool."""
import copy
import unittest

from ai_savings_optimizer.profile import (all_routes_cheaper, latency_class, payg_month, pool_load,
                                          unknown_skills)

from tests.helpers import MiniBase, MiniInputs, read, sample_run


class TestProfile(unittest.TestCase):
    def test_one_row_per_skill_with_the_cache_gap_the_scope_planted(self):
        rows = {r["skill"]: r for r in read(sample_run()["out"] / "profile.csv")}
        self.assertEqual(len(rows), 12)
        # answer-gen has a 1,200-token static prefix but caches only about half of it today
        self.assertEqual(rows["answer-gen"]["static_prefix_tokens"], "1200")
        self.assertTrue(550 <= int(rows["answer-gen"]["cached_tokens_per_request_now"]) <= 650)
        self.assertEqual(rows["call-summary"]["latency_class"], "within the hour")
        self.assertEqual(rows["test-gen"]["latency_class"], "offline")

    def test_latency_classes(self):
        self.assertEqual([latency_class(m) for m in (1, 10, 11, 60, 1440)],
                         ["interactive", "interactive", "within the hour", "within the hour", "offline"])

    def test_pool_hours_cover_every_pool_and_hour(self):
        rows = read(sample_run()["out"] / "pool_hours.csv")
        self.assertEqual(len(rows), 5 * 672)
        br = [float(r["units_needed"]) for r in rows if r["pool"] == "aws_bedrock/BR-LARGE"]
        # the busiest hour before any lever; the levers bring it down to the 103.0 in commitments.csv
        self.assertAlmostEqual(max(br), 124.08, delta=0.005)


class TestTokenEquivalents(unittest.TestCase):
    def test_cached_and_output_tokens_count_at_their_price_ratio_to_input(self):
        inputs = MiniInputs()
        inputs.add_skill("s")
        base = MiniBase(inputs, hours=1)
        base.add("s", requests=1, unc=1000, cac=1000, out=100)
        load, burst = pool_load(base, base.segs(), ("p", "BIG"))
        self.assertAlmostEqual(load[0], 1000 + 1000 * 0.1 + 100 * 5)
        # so pay-as-you-go = load x input rate = the segment's cost
        self.assertAlmostEqual(payg_month(base, ("p", "BIG"), load), base.cost(base.segments["s"]))

    def test_batch_work_leaves_the_pool(self):
        inputs = MiniInputs()
        inputs.add_skill("s")
        base = MiniBase(inputs, hours=1)
        base.add("s", 1, 1000, 0, 0)["batch"] = True
        self.assertEqual(pool_load(base, base.segs(), ("p", "BIG"))[0], [0.0])

    def test_burst_factor_weights_the_load(self):
        inputs = MiniInputs()
        inputs.add_skill("s", burst="1.5")
        base = MiniBase(inputs, hours=1)
        base.add("s", 1, 1000, 0, 0)
        load, burst = pool_load(base, base.segs(), ("p", "BIG"))
        self.assertAlmostEqual(burst[0] / load[0], 1.5)


class TestStage2Checks(unittest.TestCase):
    def test_two_stage2_checks_pass(self):
        rows = [c for c in sample_run()["checks"].rows if c["stage"] == 2]
        self.assertEqual([c["pass"] for c in rows], ["yes", "yes"])
        self.assertEqual(rows[1]["got"], "429,759.94")

    def test_an_eval_for_an_unknown_skill_or_a_pricier_model_is_caught(self):
        r = sample_run()
        inputs = copy.deepcopy(r["inputs"])
        inputs.trim_evals["made-up-skill"] = {"skill": "made-up-skill"}
        self.assertEqual(unknown_skills(inputs, r["base"]), ["made-up-skill"])
        self.assertTrue(all_routes_cheaper(inputs))
        inputs.routing_evals["call-notes"][0] = dict(inputs.routing_evals["call-notes"][0], candidate_model="AZ-LARGE")
        self.assertFalse(all_routes_cheaper(inputs))


if __name__ == "__main__":
    unittest.main()
