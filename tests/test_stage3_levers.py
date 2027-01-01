"""Stage 3: each lever on hand-made numbers, then on the sample."""
import math
import unittest

from ai_savings_optimizer.levers import batch, caching, routing, trim

from tests.helpers import MiniBase, MiniInputs, read, sample_run


def world(**policy):
    """One skill 's' on model BIG (10x the price of SMALL), one hour."""
    inputs = MiniInputs()
    inputs.add_skill("s", **policy)
    return inputs, MiniBase(inputs, hours=1)


def bucket(name, share, in_f, out_f, pass_rate, router_in=100):
    return {"skill": "s", "candidate_model": "SMALL", "bucket": name, "request_share": str(share),
            "input_token_factor": str(in_f), "output_token_factor": str(out_f), "candidate_pass_rate": str(pass_rate),
            "router_input_tokens": str(router_in), "router_output_tokens": "0"}


def saving(base, after):
    return base.month_cost(base.segs()) - base.month_cost(after)


class TestRouting(unittest.TestCase):
    def setUp(self):
        self.inputs, self.base = world(bar="0.9")
        self.base.add("s", requests=100, unc=100_000, cac=0, out=10_000)      # costs $1.50

    def test_only_buckets_that_clear_the_bar_move_and_the_router_is_charged(self):
        self.inputs.routing_evals["s"] = [bucket("simple", 0.4, 0.5, 0.5, 0.95), bucket("hard", 0.6, 4 / 3, 4 / 3, 0.80)]
        after, info = routing(self.base, self.base.segs(), "s")
        # kept on BIG: 60 requests, 80K in, 8K out = $1.20; moved to SMALL: 20K in, 2K out = $0.03;
        # router: 100 requests x 100 tokens on SMALL = $0.01. Total $1.24, so the saving is $0.26
        self.assertAlmostEqual(saving(self.base, after), 0.26)
        self.assertEqual([s["role"] for s in after], ["main", "routed", "router"])
        self.assertAlmostEqual(info["margin"], 0.05)
        self.assertEqual(info["reason"], "simple requests to SMALL")

    def test_a_model_that_misses_the_bar_everywhere_changes_nothing(self):
        self.inputs.routing_evals["s"] = [bucket("simple", 0.4, 0.5, 0.5, 0.85), bucket("hard", 0.6, 4 / 3, 4 / 3, 0.80)]
        after, info = routing(self.base, self.base.segs(), "s")
        self.assertEqual(after, self.base.segs())
        self.assertFalse(info["passing"])
        self.assertEqual(info["reason"], "SMALL misses the 90% bar on every bucket (best 85.0%)")

    def test_an_expensive_router_can_cost_more_than_it_saves(self):
        self.inputs.routing_evals["s"] = [bucket("simple", 0.4, 0.5, 0.5, 0.95, router_in=10_000)]
        after, _ = routing(self.base, self.base.segs(), "s")
        self.assertLess(saving(self.base, after), 0)

    def test_a_skill_with_no_eval_is_not_screened(self):
        self.assertEqual(routing(self.base, self.base.segs(), "s")[1], None)


class TestTrim(unittest.TestCase):
    def setUp(self):
        self.inputs, self.base = world(bar="0.9")
        self.base.add("s", requests=100, unc=100_000, cac=5_000, out=0)

    def test_trimmed_tokens_come_off_the_uncached_input(self):
        self.inputs.trim_evals["s"] = {"recipe": "shorter history", "input_tokens_removed_per_request": "300",
                                       "pass_rate_after": "0.95"}
        after, info = trim(self.base, self.base.segs(), "s")
        self.assertAlmostEqual(saving(self.base, after), 100 * 300 * 10 / 1e6)
        self.assertEqual(after[0]["cac"], self.base.segs()[0]["cac"])       # the cached prefix is untouched
        self.assertEqual(info["reason"], "shorter history")

    def test_a_trim_below_the_bar_is_refused(self):
        self.inputs.trim_evals["s"] = {"recipe": "drop filler", "input_tokens_removed_per_request": "300",
                                       "pass_rate_after": "0.85"}
        after, info = trim(self.base, self.base.segs(), "s")
        self.assertEqual(after, self.base.segs())
        self.assertEqual(info["reason"], "drop filler: 85.0% against a 90% bar")


class TestCaching(unittest.TestCase):
    def test_the_hit_rate_comes_from_traffic_per_prefix_and_the_ttl(self):
        inputs, base = world(prefix="1000", variants="1")
        base.add("s", requests=60, unc=100_000, cac=0, out=0)       # 1 request a minute, 5-minute cache
        after, info = caching(base, base.segs(), "s")
        hit = 1 - math.exp(-5)
        cached = 60 * hit * 1000
        premium = 60 * (1 - hit) * 1000 * 10 * 0.25 / 1e6          # cache writes cost 1.25x input
        self.assertAlmostEqual(sum(after[0]["cac"]), cached)
        self.assertAlmostEqual(saving(base, after), cached * (10 - 1) / 1e6 - premium)
        self.assertEqual(info["reason"], "caches 0% of the achievable static prefix")

    def test_a_skill_at_its_cache_ceiling_is_left_alone(self):
        inputs, base = world(prefix="1000", variants="1")
        hit = 1 - math.exp(-5)
        base.add("s", requests=60, unc=100_000, cac=60 * hit * 1000 * 0.96, out=0)
        after, info = caching(base, base.segs(), "s")
        self.assertEqual(after, base.segs())
        self.assertFalse(info["passing"])

    def test_more_prefix_variants_mean_fewer_hits(self):
        _, one = world(prefix="1000", variants="1")
        _, forty = world(prefix="1000", variants="40")
        for b in (one, forty):
            b.add("s", requests=60, unc=100_000, cac=0, out=0)
        self.assertGreater(saving(one, caching(one, one.segs(), "s")[0]),
                           saving(forty, caching(forty, forty.segs(), "s")[0]))

    def test_no_static_prefix_means_no_candidate(self):
        _, base = world(prefix="0")
        base.add("s", requests=60, unc=100_000, cac=0, out=0)
        self.assertFalse(caching(base, base.segs(), "s")[1]["has_prefix"])


class TestBatch(unittest.TestCase):
    def test_a_skill_that_can_wait_a_day_moves_at_half_price(self):
        _, base = world(latency="1440")
        base.add("s", requests=100, unc=100_000, cac=0, out=0)
        after, info = batch(base, base.segs(), "s")
        self.assertAlmostEqual(saving(base, after), 0.5)
        self.assertTrue(info["passing"])

    def test_a_skill_that_needs_results_within_the_hour_stays(self):
        _, base = world(latency="60")
        base.add("s", requests=100, unc=100_000, cac=0, out=0)
        after, info = batch(base, base.segs(), "s")
        self.assertEqual(after, base.segs())
        self.assertEqual(info["reason"], "needs results within 60 min; batch turnaround 1440 min")


class TestOnTheSample(unittest.TestCase):
    def test_36_pairs_sized_alone(self):
        rows = read(sample_run()["out"] / "levers_standalone.csv")
        self.assertEqual(len(rows), 36)
        alone = {(r["lever"], r["target"]): r for r in rows}
        self.assertEqual(alone[("trim", "answer-gen")]["standalone_monthly_saving_usd"], "15163.51")
        self.assertEqual(alone[("trim", "call-summary")]["gate"], "fail")               # 89% against 92%
        self.assertEqual(alone[("routing", "answer-gen")]["gate"], "fail")              # the biggest line item
        self.assertEqual(alone[("caching", "reply-draft")]["gate"], "fail")             # already at 97%

    def test_three_stage3_checks_pass(self):
        rows = [c for c in sample_run()["checks"].rows if c["stage"] == 3]
        self.assertEqual([c["pass"] for c in rows], ["yes"] * 3)


if __name__ == "__main__":
    unittest.main()
