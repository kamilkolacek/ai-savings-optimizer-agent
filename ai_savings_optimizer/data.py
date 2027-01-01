"""Read the input files in data/.

The agent reads only these inputs. It never reads data/answer_key_*.csv or data/truth_*.csv;
those are for the tests and tools/score_run.py.
"""
import calendar
import collections
import csv
import datetime as dt
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def read_csv(name, data_dir=DATA_DIR):
    with open(Path(data_dir) / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def money(x):
    """1,234.56 (no dollar sign), the style of the data checks."""
    return f"{x:,.2f}"


def days_in(month):
    """31 for '2027-01'."""
    return calendar.monthrange(int(month[:4]), int(month[5:]))[1]


def month_name(month):
    return dt.date(int(month[:4]), int(month[5:]), 1).strftime("%B %Y")


class Inputs:
    """Everything the agent reads, loaded once."""

    def __init__(self, data_dir=DATA_DIR):
        self.data_dir = Path(data_dir)
        # contract rates per 1M tokens: (input, cached input, output)
        self.rates = {}
        for r in read_csv("rate_card.csv", data_dir):
            self.rates[(r["provider"], r["model"])] = (
                float(r["usd_per_1m_input"]), float(r["usd_per_1m_cached_input"]), float(r["usd_per_1m_output"]))
        # cache-write multiplier, cache TTL, batch discount and batch turnaround per model
        self.options = {}
        for r in read_csv("rate_card_options.csv", data_dir):
            self.options[(r["provider"], r["model"])] = {
                "cache_write_multiplier": float(r["cache_write_multiplier"]),
                "cache_ttl_minutes": float(r["cache_ttl_minutes"]),
                "batch_discount": float(r["batch_discount"]),
                "batch_turnaround_minutes": float(r["batch_turnaround_minutes"]),
            }
        self.skills = {r["skill"]: r for r in read_csv("skills.csv", data_dir)}
        self.policies = {r["skill"]: r for r in read_csv("skill_policies.csv", data_dir)}
        # the month's clean run rate and the window it comes from
        control = read_csv("baseline_control.csv", data_dir)[0]
        self.control_usd = float(control["value_usd"])
        self.control_text = control["value_usd"]
        self.window_start = dt.date.fromisoformat(control["window_start"])
        self.window_end = dt.date.fromisoformat(control["window_end"])
        # engineering days per (lever, target)
        self.effort = {(r["lever"], r["target"]): int(r["engineering_days"]) for r in read_csv("lever_effort.csv", data_dir)}
        # provisioned-throughput price sheet: (provider, model) -> {term: row}
        self.commit_sheet = collections.defaultdict(dict)
        for r in read_csv("commitment_price_sheet.csv", data_dir):
            self.commit_sheet[(r["provider"], r["model"])][r["term"]] = {
                "capacity_itpm_per_unit": float(r["capacity_itpm_per_unit"]),
                "min_units": int(r["min_units"]),
                "usd_per_unit_hour": float(r["usd_per_unit_hour"]),
            }
        # routing evals: skill -> [one row per difficulty bucket]
        self.routing_evals = collections.defaultdict(list)
        for r in read_csv("routing_evals.csv", data_dir):
            self.routing_evals[r["skill"]].append(r)
        self.trim_evals = {r["skill"]: r for r in read_csv("context_trim_evals.csv", data_dir)}
        self.hourly = read_csv("gateway_usage_hourly.csv", data_dir)
        self.daily = read_csv("gateway_usage_daily.csv", data_dir)

    def quality_bar(self, skill):
        """The skill owner's eval pass-rate bar, or None for a skill with no bar (batch-only jobs)."""
        text = self.policies[skill]["quality_bar"]
        return float(text) if text else None

    def window_days(self):
        return (self.window_end - self.window_start).days + 1
