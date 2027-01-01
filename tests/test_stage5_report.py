"""Stage 5: the VP figures, the decision memos, the checkers and the 22 checks of the scope."""
import contextlib
import filecmp
import io
import tempfile
import unittest
from pathlib import Path

from ai_savings_optimizer.__main__ import check_briefs, run
from ai_savings_optimizer.report import check_brief, check_commentary

from tests.helpers import MONTH, SAMPLE, answer_key, read, sample_run, score_run


class TestVpNote(unittest.TestCase):
    def test_every_vp_figure_equals_its_answer_key(self):
        got = [{"figure": k, "value": v} for k, v in sample_run()["figures"]]
        self.assertEqual(got, answer_key("vp_summary"))
        self.assertEqual(read(sample_run()["out"] / "vp_figures.csv"), answer_key("vp_summary"))

    def test_the_note_shows_the_headline_figures(self):
        note = sample_run()["note"]
        for text in ("$92,513.32 a month", "(21.5%)", "$429,759.94", "$66,627.62", "$25,885.70", "$1,110,159.87",
                     "$337,246.62", "$96,568.34", "$7,564.29"):
            self.assertIn(text, note)

    def test_the_note_says_the_agent_buys_nothing(self):
        self.assertIn("The agent buys nothing.", sample_run()["note"])

    def test_the_note_lists_every_deferred_and_rejected_item(self):
        left_out = sample_run()["note"].split("## Left out, with the reason")[1].split("## Decisions")[0]
        self.assertEqual(left_out.count("\n- "), 18)
        self.assertIn("Commitment on gcp_vertex/VX-PRO: rejected", left_out)

    def test_approved_commentary_goes_into_the_note(self):
        self.assertEqual(sample_run()["commentary_status"], "approved")
        self.assertIn("Approved by: Sample analyst", sample_run()["note"])

    def test_commentary_with_a_made_up_figure_or_no_sign_off_is_left_out(self):
        note = sample_run()["note"].split("## Commentary")[0]
        self.assertTrue(any("$34.4K" in p for p in check_commentary("Routing saves $34.4K.\nApproved by: A. Analyst",
                                                                     note)))
        self.assertTrue(any("Approved by" in p for p in check_commentary("It saves $92,513.32.", note)))
        self.assertEqual(check_commentary("It saves $92,513.32 ($92.5K, 21.5%).\nApproved by: A. Analyst", note), [])

    def test_without_commentary_the_note_says_it_is_waiting(self):
        code, result = run(MONTH, Path(tempfile.mkdtemp(prefix="aso_test_")), None, quiet=True)
        self.assertEqual(code, 0)
        self.assertIn("Commentary waiting for analyst review", result["note"])


class TestMemos(unittest.TestCase):
    def test_one_memo_per_pilot(self):
        self.assertEqual(sorted(sample_run()["memos"]), ["02-routing-reply-draft.md",
                                                          "06-commitment-aws_bedrock-BR-LARGE.md",
                                                          "09-commitment-gcp_vertex-VX-FLASH.md"])

    def test_the_purchase_memo_is_a_draft_request_for_people_to_decide(self):
        memo = sample_run()["memos"]["06-commitment-aws_bedrock-BR-LARGE.md"]
        for text in ("| Units | 21 | 33 |", "$98,431.20", "77.3%", "70.0%", "$7,564.29", "37 units",
                     "The agent has not bought, reserved or signed anything."):
            self.assertIn(text, memo)

    def test_the_routing_memo_carries_the_ab_plan(self):
        memo = sample_run()["memos"]["02-routing-reply-draft.md"]
        self.assertIn("10% of reply-draft traffic for 14 days", memo)
        self.assertIn("0.8 points over", memo)


class TestBriefs(unittest.TestCase):
    def test_the_sample_briefs_pass(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(check_briefs(SAMPLE / MONTH), 0)

    def test_a_brief_with_a_made_up_figure_no_decision_line_or_no_not_bought_fails(self):
        memo = sample_run()["memos"]["06-commitment-aws_bedrock-BR-LARGE.md"]
        self.assertTrue(any("$50,000" in p for p in check_brief(
            "Buy 21 units to save $50,000. Nothing has been bought.\nDecision by:", memo)))
        self.assertTrue(any("Decision by" in p for p in check_brief("Buy 21 units. Nothing has been bought.", memo)))
        self.assertTrue(any("bought" in p for p in check_brief("Buy 21 units.\nDecision by:", memo)))
        self.assertEqual(check_brief("Buy 21 units ($10.3K a month). Nothing has been bought.\nDecision by:", memo), [])


class TestScope(unittest.TestCase):
    def test_two_stage5_checks_pass(self):
        rows = [c for c in sample_run()["checks"].rows if c["stage"] == 5]
        self.assertEqual([c["pass"] for c in rows], ["yes", "yes"])

    def test_all_22_checks_pass_and_match_the_answer_key(self):
        got = score_run.score(sample_run()["out"])
        want = answer_key("tieouts")
        self.assertEqual(len(got), 22)
        for g, w in zip(got, want):
            self.assertEqual((g["check"], g["expected"], g["got"], g["pass"]),
                             (w["check"], w["expected"], w["got"], w["pass"]))

    def test_the_saved_sample_run_matches_a_fresh_run(self):
        fresh, saved = sample_run()["out"], SAMPLE / MONTH
        for f in sorted(fresh.rglob("*")):
            if f.is_file():
                rel = f.relative_to(fresh)
                self.assertTrue(filecmp.cmp(f, saved / rel, shallow=False),
                                f"{rel} differs: rerun the sample (see CLAUDE.md)")


if __name__ == "__main__":
    unittest.main()
