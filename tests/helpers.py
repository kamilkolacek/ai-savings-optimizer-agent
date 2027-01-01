"""Shared test helpers. Only the tests and tools/score_run.py read the answer keys and the truth file."""
import collections
import csv
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

from ai_savings_optimizer.__main__ import run
from ai_savings_optimizer.baseline import Baseline, new_segment
from ai_savings_optimizer.data import DATA_DIR

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "examples" / "sample-run"
COMMENTARY = SAMPLE / "vp_commentary.md"
MONTH = "2027-01"
sys.path.insert(0, str(ROOT / "tools"))
import score_run  # noqa: E402  tools/score_run.py, which scores a run against the planted answers


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def answer_key(name):
    return read(DATA_DIR / f"answer_key_{name}.csv")


def as_text(rows):
    """Rows with every value as text, the way csv.DictReader gives them back."""
    return [{k: str(v) for k, v in r.items()} for r in rows]


@lru_cache(maxsize=1)
def sample_run():
    """One full run on the sample data with the approved sample commentary, into a temporary folder."""
    out = Path(tempfile.mkdtemp(prefix="aso_test_"))
    code, result = run(MONTH, out, COMMENTARY, quiet=True)
    assert code == 0, "the sample run failed its data checks"
    return result


# ---------------------------------------------------------------- a tiny made-up world for lever tests
class MiniInputs:
    """Just enough of data.Inputs for one or two skills on a made-up provider 'p'."""

    def __init__(self):
        # BIG costs 10x SMALL; SMALL is the cheapest model, so it also runs the router call
        self.rates = {("p", "BIG"): (10.0, 1.0, 50.0), ("p", "SMALL"): (1.0, 0.1, 5.0)}
        self.options = {m: {"cache_write_multiplier": 1.25, "cache_ttl_minutes": 5.0, "batch_discount": 0.5,
                            "batch_turnaround_minutes": 1440.0} for m in self.rates}
        self.skills = {}
        self.policies = {}
        self.routing_evals = collections.defaultdict(list)
        self.trim_evals = {}
        self.effort = {}
        self.commit_sheet = collections.defaultdict(dict)

    def add_skill(self, skill, bar="0.9", latency="1", prefix="1000", variants="1", burst="1.0"):
        self.skills[skill] = {"team": "team-a", "skill": skill, "provider": "p", "model": "BIG", "owner": "Owner A"}
        self.policies[skill] = {"quality_bar": bar, "max_latency_minutes": latency, "static_prefix_tokens": prefix,
                                "prefix_variants": variants, "burst_factor": burst}

    def quality_bar(self, skill):
        text = self.policies[skill]["quality_bar"]
        return float(text) if text else None


class MiniBase(Baseline):
    """A Baseline over a made-up world: `hours` hours, volume 1 (window = month)."""

    def __init__(self, inputs, hours=24):
        self.inputs = inputs
        self.month = MONTH
        self.hours = hours
        self.window_days = hours / 24
        self.month_days = hours / 24
        self.to_month = 1.0
        self.volume = 1.0
        self.segments = {}

    def add(self, skill, requests, unc, cac, out, pattern=None):
        """A segment with the same tokens every hour, or scaled by pattern[hour] (0 = idle)."""
        seg = new_segment({"skill": skill, "team": "team-a", "provider": "p", "model": "BIG"}, self.hours)
        for i in range(self.hours):
            f = pattern[i] if pattern else 1.0
            seg["req"][i], seg["unc"][i], seg["cac"][i], seg["out"][i] = requests * f, unc * f, cac * f, out * f
        self.segments[skill] = seg
        return seg
