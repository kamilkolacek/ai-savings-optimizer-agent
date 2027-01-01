"""Stage 1: the January baseline.

Loads the gateway's hourly log for the clean window (four full weeks before any anomaly), checks
it against the daily log, prices it at contract rates and scales it so the window's mix of skills
and hours costs exactly the month's control figure: the anomaly agent's forecast once its running
issues are fixed.

A "segment" is one slice of workload: a skill on one model, with four numbers for every hour of
the window (requests, uncached input tokens, cached input tokens, output tokens). The levers in
stage 3 work by splitting and reshaping segments; pricing them is always the same few lines here.
"""
import datetime as dt

from .data import days_in


def new_segment(row, hours):
    """An empty segment for the skill and model on one hourly row."""
    return {"skill": row["skill"], "team": row["team"], "provider": row["provider"], "model": row["model"],
            "role": "main",        # main, routed (moved to a cheaper model) or router (the routing call itself)
            "batch": False,        # True once the skill moves to batch inference
            "extra": 0.0,          # window dollars on top of tokens, such as cache-write premiums
            "req": [0.0] * hours, "unc": [0.0] * hours, "cac": [0.0] * hours, "out": [0.0] * hours}


def copy_segment(seg, **changes):
    """A copy of a segment with some fields changed (lists are copied, never shared)."""
    new = {k: (list(v) if isinstance(v, list) else v) for k, v in seg.items()}
    new.update(changes)
    return new


class Baseline:
    """The window's workload by hour, priced at contract rates and scaled to the plan month."""

    def __init__(self, inputs, month):
        self.inputs = inputs
        self.month = month
        self.window_days = inputs.window_days()
        self.hours = self.window_days * 24
        self.month_days = days_in(month)
        start = inputs.window_start
        # hour index: day number in the window x 24 + hour of day
        self.segments = {}
        for h in inputs.hourly:
            i = (dt.date.fromisoformat(h["date"]) - start).days * 24 + int(h["hour"])
            seg = self.segments.setdefault(h["skill"], new_segment(h, self.hours))
            seg["req"][i] += int(h["requests"])
            seg["cac"][i] += int(h["cached_input_tokens"])
            seg["unc"][i] += int(h["input_tokens"]) - int(h["cached_input_tokens"])
            seg["out"][i] += int(h["output_tokens"])
        self.window_cost = sum(self.cost(s) for s in self.segments.values())
        # to_month turns window dollars into plan-month dollars. volume turns one window hour's
        # tokens into one plan-month hour's tokens (the same factor, spread over 31 days, not 28).
        self.to_month = inputs.control_usd / self.window_cost
        self.volume = self.to_month * self.window_days / self.month_days

    def segs(self):
        return list(self.segments.values())

    def cost(self, seg):
        """A segment's window cost at contract rates, with the batch discount and any extra."""
        r_in, r_cached, r_out = self.inputs.rates[(seg["provider"], seg["model"])]
        c = (sum(seg["unc"]) * r_in + sum(seg["cac"]) * r_cached + sum(seg["out"]) * r_out) / 1e6
        if seg["batch"]:
            c *= 1 - self.inputs.options[(seg["provider"], seg["model"])]["batch_discount"]
        return c + seg["extra"]

    def month_cost(self, segs):
        """What a set of segments costs in the plan month."""
        return sum(self.cost(s) for s in segs) * self.to_month


BASELINE_COLUMNS = ["team", "skill", "provider", "model", "window_requests", "window_input_tokens",
                    "window_cached_input_tokens", "window_output_tokens", "window_cost_usd", "month_cost_usd",
                    "share_of_baseline"]


def baseline_rows(base):
    """baseline.csv: one row per skill and model, largest first."""
    rows = []
    total = base.month_cost(base.segs())
    for s in base.segs():
        m = base.month_cost([s])
        rows.append({"team": s["team"], "skill": s["skill"], "provider": s["provider"], "model": s["model"],
                     "window_requests": f"{sum(s['req']):.0f}",
                     "window_input_tokens": f"{sum(s['unc']) + sum(s['cac']):.0f}",
                     "window_cached_input_tokens": f"{sum(s['cac']):.0f}",
                     "window_output_tokens": f"{sum(s['out']):.0f}",
                     "window_cost_usd": f"{base.cost(s):.2f}", "month_cost_usd": f"{m:.2f}",
                     "share_of_baseline": f"{m / total:.4f}"})
    return sorted(rows, key=lambda r: -float(r["month_cost_usd"]))


def hourly_vs_daily(inputs):
    """Rows of the daily log (inside the window) that the hourly log doesn't add up to."""
    sums = {}
    for h in inputs.hourly:
        k = (h["date"], h["skill"], h["model"])
        t = sums.setdefault(k, [0, 0, 0, 0])
        for i, f in enumerate(("requests", "input_tokens", "cached_input_tokens", "output_tokens")):
            t[i] += int(h[f])
    w0, w1 = inputs.window_start.isoformat(), inputs.window_end.isoformat()
    differ = 0
    for g in inputs.daily:
        if w0 <= g["date"] <= w1:
            want = [int(g[f]) for f in ("requests", "input_tokens", "cached_input_tokens", "output_tokens")]
            differ += sums.get((g["date"], g["skill"], g["model"])) != want
    return differ
