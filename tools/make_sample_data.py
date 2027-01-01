"""Make the synthetic sample data for the AI savings optimizer agent.

Second agent in the AI FinOps series. Same fictional company as ai-spend-anomaly-agent: Quillon Software,
Inc., an AI customer-service SaaS company. Every figure is made up; model names are illustrative tiers and
rates are illustrative contract rates, not any provider's real models or prices.

Reuses, unchanged, from ai-spend-anomaly-agent/data: gateway_usage_daily.csv, rate_card.csv, skills.csv,
business_volume.csv. Adds what savings analysis needs:
  gateway_usage_hourly.csv   hourly split of the clean baseline window (Oct 26 - Nov 22, 2026), sums to the daily log
  baseline_control.csv       the anomaly agent's January 2027 forecast once its fixes land (the month we size against)
  skill_policies.csv         quality bar, latency need, static prompt prefix, prefix variants, burst factor per skill
  routing_evals.csv          pass rate of each skill's cheaper same-provider model, by request difficulty bucket
  context_trim_evals.csv     one trim recipe per skill: tokens removed per request and the pass rate after it
  rate_card_options.csv      cache-write multiplier, cache TTL, batch discount and batch turnaround per model
  commitment_price_sheet.csv provisioned-throughput units: capacity, minimum units, monthly and 1-year prices
  lever_effort.csv           engineering days to put each lever in place
  truth_opportunities.csv    planted answers: what should be recommended, piloted or rejected, and why

Standard library only. Seeded, so every run writes the same files.
"""
import csv
import datetime as dt
import math
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "..", "ai-spend-anomaly-agent", "data")
SEED = 20270102
WINDOW = (dt.date(2026, 10, 26), dt.date(2026, 11, 22))  # Mon to Sun, 4 full weeks, no planted issue, before Cyber week
JAN_IF_FIXED = 429759.94  # ai-spend-anomaly-agent answer_key_vp_summary.csv, "January forecast if the running issues are fixed"

REUSED = ["gateway_usage_daily.csv", "rate_card.csv", "skills.csv", "business_volume.csv"]

# skill: quality_bar, current_pass_rate, max_latency_minutes, static_prefix_tokens, prefix_variants, burst_factor, profile
POLICIES = {
    "reply-draft":     (0.93, 0.97, 1,    2350, 6,  1.25, "global"),
    "case-summary":    (0.90, 0.94, 5,    1600, 3,  1.25, "global"),
    "answer-gen":      (0.95, 0.97, 1,    1200, 4,  1.30, "global"),
    "embed-index":     ("",   "",   1440, 0,    0,  1.00, "night"),
    "classify":        (0.97, 0.98, 1,    760,  2,  1.25, "global"),
    "route":           (0.97, 0.98, 1,    460,  2,  1.25, "global"),
    "email-draft":     (0.90, 0.95, 1,    450,  8,  1.30, "us_business"),
    "call-notes":      (0.90, 0.95, 30,   4500, 5,  1.40, "us_business"),
    "call-summary":    (0.92, 0.96, 60,   700,  2,  1.40, "us_business"),
    "code-review-bot": (0.90, 0.95, 10,   5000, 12, 1.50, "dev"),
    "test-gen":        (0.85, 0.93, 1440, 3000, 40, 1.50, "dev"),
    "eval-runs":       ("",   "",   1440, 0,    0,  1.50, "dev"),
}
POLICY_NOTES = {
    "reply-draft": "agent sees the draft while the customer waits",
    "case-summary": "summary shown when an agent opens the case",
    "answer-gen": "customer-facing answer in the help widget",
    "embed-index": "nightly re-index of help-center articles, 1-5 AM",
    "classify": "runs on every new ticket before routing",
    "route": "runs on every new ticket after classify",
    "email-draft": "sales rep is waiting in the CRM",
    "call-notes": "notes due in the CRM within 30 minutes of the call",
    "call-summary": "supervisors review summaries within the hour",
    "code-review-bot": "reviews a pull request while the author waits",
    "test-gen": "nightly test suite, needed by the next morning",
    "eval-runs": "offline model evaluation, no user waiting",
}

# skill, candidate model, [(bucket, request_share, input_factor, output_factor, candidate_pass_rate)]
# hard bucket's token factors are set so the request-weighted average factor is 1.0
ROUTING = [
    ("reply-draft", "BR-SMALL", [("simple", 0.20, 0.70, 0.80, 0.938), ("medium", 0.55, 1.00, 1.00, 0.900), ("hard", 0.25, None, None, 0.780)]),
    ("answer-gen", "BR-SMALL", [("simple", 0.30, 0.70, 0.80, 0.930), ("medium", 0.45, 1.00, 1.00, 0.860), ("hard", 0.25, None, None, 0.710)]),
    ("call-summary", "VX-FLASH", [("simple", 0.30, 0.60, 0.80, 0.950), ("medium", 0.50, 1.00, 1.00, 0.915), ("hard", 0.20, None, None, 0.800)]),
    ("call-notes", "AZ-MINI", [("simple", 0.45, 0.70, 0.80, 0.950), ("medium", 0.35, 1.00, 1.00, 0.915), ("hard", 0.20, None, None, 0.820)]),
    ("code-review-bot", "BR-SMALL", [("simple", 0.25, 0.60, 0.70, 0.860), ("medium", 0.45, 1.00, 1.00, 0.780), ("hard", 0.30, None, None, 0.640)]),
    ("test-gen", "AZ-MINI", [("simple", 0.30, 0.80, 0.90, 0.840), ("medium", 0.45, 1.00, 1.00, 0.760), ("hard", 0.25, None, None, 0.610)]),
]
ROUTER = {"input_tokens": 300, "output_tokens": 2}  # one classification call per request, on the cheapest same-provider model

# skill, recipe, input tokens removed per request (never from the static prefix), pass rate after
TRIMS = [
    ("answer-gen", "retrieve 6 passages instead of 8", 750, 0.962),
    ("reply-draft", "keep the last 6 ticket messages, not the whole thread", 250, 0.945),
    ("case-summary", "drop auto-reply and signature messages", 300, 0.935),
    ("call-notes", "cap CRM history at the 3 most recent calls", 2500, 0.925),
    ("call-summary", "drop filler words and silences from transcripts", 3000, 0.890),
    ("code-review-bot", "send the diff and touched files only, not the whole module", 3000, 0.930),
]

# provider, model: cache_write_multiplier (of the input rate), cache TTL minutes, batch discount, batch turnaround minutes
OPTIONS = {
    ("aws_bedrock", "BR-LARGE"): (1.25, 5, 0.50, 1440),
    ("aws_bedrock", "BR-SMALL"): (1.25, 5, 0.50, 1440),
    ("azure_openai", "AZ-LARGE"): (1.00, 5, 0.50, 1440),
    ("azure_openai", "AZ-MINI"): (1.00, 5, 0.50, 1440),
    ("azure_openai", "AZ-EMBED"): (1.00, 0, 0.50, 1440),
    ("gcp_vertex", "VX-PRO"): (1.00, 60, 0.50, 1440),
    ("gcp_vertex", "VX-FLASH"): (1.00, 60, 0.50, 1440),
}

# provider, model, capacity per unit (input-token-equivalents per minute), min units, monthly $/unit-hour, 1-year $/unit-hour
COMMIT = [
    ("aws_bedrock", "BR-LARGE", 50000, 1, 6.30, 5.355),
    ("aws_bedrock", "BR-SMALL", 200000, 1, 1.80, 1.53),
    ("azure_openai", "AZ-LARGE", 10000, 5, 0.90, 0.765),
    ("gcp_vertex", "VX-PRO", 40000, 1, 1.80, 1.53),
    ("gcp_vertex", "VX-FLASH", 200000, 1, 2.16, 1.836),
]

# lever, skill or pool, engineering days
EFFORT = [
    ("routing", "reply-draft", 15), ("routing", "call-summary", 12), ("routing", "call-notes", 8),
    ("routing", "answer-gen", 15), ("routing", "code-review-bot", 10), ("routing", "test-gen", 8),
    ("trim", "answer-gen", 5), ("trim", "reply-draft", 3), ("trim", "case-summary", 2), ("trim", "call-notes", 3),
    ("trim", "call-summary", 4), ("trim", "code-review-bot", 4),
    ("caching", "answer-gen", 3), ("caching", "case-summary", 2), ("caching", "call-notes", 2),
    ("caching", "test-gen", 2), ("caching", "email-draft", 2), ("caching", "reply-draft", 2),
    ("caching", "code-review-bot", 2), ("caching", "call-summary", 2), ("caching", "classify", 1), ("caching", "route", 1),
    ("batch", "embed-index", 3), ("batch", "eval-runs", 2), ("batch", "test-gen", 4), ("batch", "call-summary", 4),
    ("commitment", "aws_bedrock/BR-LARGE", 2), ("commitment", "aws_bedrock/BR-SMALL", 2),
    ("commitment", "azure_openai/AZ-LARGE", 2), ("commitment", "gcp_vertex/VX-PRO", 2), ("commitment", "gcp_vertex/VX-FLASH", 2),
]

# Planted answers. expected: do (recommend now), pilot (recommend, A/B first), reject (must not be recommended)
TRUTH = [
    ("O1", "routing", "reply-draft", "pilot", "simplest fifth of drafts passes on BR-SMALL, but by under a point (93.8% vs 93%): A/B on 10% first"),
    ("O2", "routing", "call-summary", "do", "short calls pass on VX-FLASH (95% vs 92%); medium misses by half a point"),
    ("O3", "routing", "call-notes", "do", "simple and medium calls pass on AZ-MINI"),
    ("O4", "trim", "answer-gen", "do", "6 passages instead of 8 holds quality (96.2% vs 95%)"),
    ("O5", "trim", "code-review-bot", "do", "diff-only context holds quality (93% vs 90%)"),
    ("O6", "trim", "reply-draft", "do", "shorter history holds quality (94.5% vs 93%)"),
    ("O7", "trim", "case-summary", "do", "dropping auto-replies holds quality (93.5% vs 90%)"),
    ("O8", "caching", "answer-gen", "do", "static prefix 1,200 tokens but only ~600 cached"),
    ("O9", "caching", "case-summary", "do", "static prefix 1,600 tokens but only ~750 cached"),
    ("O10", "batch", "eval-runs", "do", "offline, no user waiting"),
    ("O11", "batch", "test-gen", "do", "nightly suite, 24-hour turnaround is fine"),
    ("O12", "batch", "embed-index", "do", "nightly re-index, small dollars"),
    ("O13", "commitment", "aws_bedrock/BR-LARGE", "pilot", "24/7 support load keeps a base of units busy, sized to still save at 20% lower volume; a purchase is a human decision"),
    ("O14", "commitment", "gcp_vertex/VX-FLASH", "pilot", "triage runs on every ticket around the clock; small but steady"),
    ("D1", "trim", "call-notes", "defer", "worth ~$3.8K alone, under $1K once routing has moved 80% of calls to AZ-MINI"),
    ("D2", "caching", "call-notes", "defer", "worth ~$2.7K alone, under $1K once routing has moved 80% of calls to AZ-MINI"),
    ("D3", "caching", "test-gen", "defer", "40 prefix variants at low overnight traffic cut the hit rate; too small to pay back"),
    ("D4", "commitment", "aws_bedrock/BR-SMALL", "defer", "saves under $1K a month, below the bar for a purchase"),
    ("X1", "routing", "answer-gen", "reject", "biggest line item, but BR-SMALL misses the 95% bar on every bucket"),
    ("X2", "trim", "call-summary", "reject", "trimmed transcripts fall to 89% against a 92% bar"),
    ("X3", "batch", "call-summary", "reject", "supervisors need summaries within 60 minutes; batch turnaround is 24 hours"),
    ("X4", "commitment", "gcp_vertex/VX-PRO", "reject", "monthly average says 26 units pay off; hour by hour they sit idle nights and weekends and lose money"),
    ("X5", "commitment", "azure_openai/AZ-LARGE", "reject", "the 5-unit minimum sits idle outside business hours; no unit count beats pay-as-you-go"),
    ("X6", "caching", "reply-draft", "reject", "already caches 97% of its static prefix: nothing left"),
    ("X7", "routing", "test-gen", "reject", "AZ-MINI misses the 85% bar by a point on simple requests"),
    ("X8", "routing", "code-review-bot", "reject", "BR-SMALL misses the 90% bar on every bucket"),
]


def profile_weights(kind, hour, weekend):
    """Relative request weight for an hour of the day, Pacific time."""
    if kind == "global":  # support runs around the clock for customers in every region, peaks in US daytime
        return 0.55 + 0.9 * math.exp(-((hour - 12) / 4.5) ** 2)
    if kind == "us_business":  # US customers' calls and sales reps, 7 AM to 6 PM
        return 1.0 if 7 <= hour <= 18 else 0.01
    if kind == "dev":
        return 1.0 if 8 <= hour <= 19 else 0.05
    if kind == "night":
        return 1.0 if 1 <= hour <= 4 else 0.0
    raise ValueError(kind)


def split(total, weights):
    """Split an integer total across weights so the parts add back exactly (largest remainder)."""
    s = sum(weights)
    raw = [total * w / s for w in weights]
    parts = [int(math.floor(x)) for x in raw]
    left = total - sum(parts)
    order = sorted(range(len(raw)), key=lambda i: (raw[i] - parts[i], -i), reverse=True)
    for i in order[:left]:
        parts[i] += 1
    return parts


def write(name, rows, fields):
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    rng = random.Random(SEED)
    os.makedirs(DATA, exist_ok=True)
    for name in REUSED:
        shutil.copyfile(os.path.join(SRC, name), os.path.join(DATA, name))

    # ---- hourly split of the baseline window ----
    hourly = []
    with open(os.path.join(DATA, "gateway_usage_daily.csv")) as f:
        for g in csv.DictReader(f):
            d = dt.date.fromisoformat(g["date"])
            if not (WINDOW[0] <= d <= WINDOW[1]):
                continue
            kind = POLICIES[g["skill"]][6]
            w = [profile_weights(kind, h, d.weekday() >= 5) * (rng.lognormvariate(0, 0.05) if profile_weights(kind, h, False) > 0 else 0)
                 for h in range(24)]
            req = split(int(g["requests"]), w)
            cached = split(int(g["cached_input_tokens"]), w)
            unc = split(int(g["input_tokens"]) - int(g["cached_input_tokens"]), w)
            out = split(int(g["output_tokens"]), w)
            for h in range(24):
                hourly.append({"date": g["date"], "hour": h, "team": g["team"], "skill": g["skill"], "env": g["env"],
                               "provider": g["provider"], "model": g["model"], "requests": req[h],
                               "input_tokens": unc[h] + cached[h], "cached_input_tokens": cached[h],
                               "output_tokens": out[h]})
    write("gateway_usage_hourly.csv", hourly, list(hourly[0].keys()))

    write("baseline_control.csv", [{
        "figure": "January 2027 AI spend if the anomaly agent's running issues are fixed",
        "value_usd": f"{JAN_IF_FIXED:.2f}",
        "source": "ai-spend-anomaly-agent, answer_key_vp_summary.csv",
        "window_start": WINDOW[0].isoformat(), "window_end": WINDOW[1].isoformat(),
        "note": "the optimizer scales the clean window's workload pro rata to this figure",
    }], ["figure", "value_usd", "source", "window_start", "window_end", "note"])

    teams = {}
    with open(os.path.join(DATA, "skills.csv")) as f:
        for s in csv.DictReader(f):
            teams[s["skill"]] = s["team"]
    write("skill_policies.csv", [{
        "team": teams[k], "skill": k, "quality_bar": v[0], "current_pass_rate": v[1], "max_latency_minutes": v[2],
        "static_prefix_tokens": v[3], "prefix_variants": v[4], "burst_factor": v[5], "traffic_pattern": v[6],
        "note": POLICY_NOTES[k]} for k, v in POLICIES.items()],
        ["team", "skill", "quality_bar", "current_pass_rate", "max_latency_minutes", "static_prefix_tokens",
         "prefix_variants", "burst_factor", "traffic_pattern", "note"])

    rows = []
    for skill, cand, buckets in ROUTING:
        known_in = sum(s * fi for _, s, fi, _, _ in buckets if fi is not None)
        known_out = sum(s * fo for _, s, _, fo, _ in buckets if fo is not None)
        for b, share, fi, fo, pr in buckets:
            if fi is None:
                fi = (1 - known_in) / share
                fo = (1 - known_out) / share
            rows.append({"skill": skill, "candidate_model": cand, "bucket": b, "request_share": f"{share:.2f}",
                         "input_token_factor": f"{fi:.4f}", "output_token_factor": f"{fo:.4f}",
                         "candidate_pass_rate": f"{pr:.3f}", "router_input_tokens": ROUTER["input_tokens"],
                         "router_output_tokens": ROUTER["output_tokens"]})
    write("routing_evals.csv", rows, list(rows[0].keys()))

    write("context_trim_evals.csv", [{"skill": s, "recipe": r, "input_tokens_removed_per_request": n,
                                      "pass_rate_after": f"{p:.3f}"} for s, r, n, p in TRIMS],
          ["skill", "recipe", "input_tokens_removed_per_request", "pass_rate_after"])

    write("rate_card_options.csv", [{"provider": p, "model": m, "cache_write_multiplier": v[0],
                                     "cache_ttl_minutes": v[1], "batch_discount": v[2],
                                     "batch_turnaround_minutes": v[3]} for (p, m), v in OPTIONS.items()],
          ["provider", "model", "cache_write_multiplier", "cache_ttl_minutes", "batch_discount", "batch_turnaround_minutes"])

    rows = []
    for p, m, cap, mn, monthly, yearly in COMMIT:
        for term, price in (("monthly", monthly), ("1-year", yearly)):
            rows.append({"provider": p, "model": m, "term": term, "capacity_itpm_per_unit": cap, "min_units": mn,
                         "usd_per_unit_hour": f"{price:.3f}",
                         "note": "illustrative provisioned-throughput price for a fictional contract"})
    write("commitment_price_sheet.csv", rows, list(rows[0].keys()))

    write("lever_effort.csv", [{"lever": a, "target": b, "engineering_days": c} for a, b, c in EFFORT],
          ["lever", "target", "engineering_days"])
    write("truth_opportunities.csv", [{"id": a, "lever": b, "target": c, "expected": d, "why": e} for a, b, c, d, e in TRUTH],
          ["id", "lever", "target", "expected", "why"])
    print(f"wrote {len(hourly):,} hourly rows and the option files to {os.path.normpath(DATA)}")


if __name__ == "__main__":
    main()
