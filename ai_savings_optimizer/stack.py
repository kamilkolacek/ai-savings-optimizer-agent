"""Stage 4a: stack the levers so no dollar is counted twice, then size the commitments.

The levers go in a fixed order (routing, trim, caching, batch), skill by skill. Each is measured
on what the ones before it left, and only recommended ones ("do" or "pilot") enter the stack. So
trimming reply-draft after routing has moved its simplest fifth to a cheaper model saves less than
trimming it alone, and the register shows both numbers. Commitments come last, sized on the load
the other levers leave: if a lever slips, the purchase is too small, never too big.
"""
from . import config as C
from .commit import commitment_reason, size_pool
from .levers import LEVERS


def decide(lever, info, saving, days, latency_need=None):
    """do, pilot, defer, reject or "not a candidate", by the rules in config.py."""
    if lever == "batch" and latency_need <= C.INTERACTIVE_MINUTES:
        return "not a candidate"            # someone is waiting for the answer: batch isn't even screened
    if lever == "caching" and not info["has_prefix"]:
        return "not a candidate"            # no static prompt prefix to cache
    if not info["passing"]:
        return "reject"                     # fails its gate: quality bar, latency, cache ceiling or no unit count saves
    payback = days * C.LOADED_DAY_USD / saving if saving > 0 else None
    floor = C.MIN_COMMIT_SAVING if lever == "commitment" else C.MIN_MONTHLY_SAVING
    if saving < floor or payback is None or payback > C.MAX_PAYBACK_MONTHS:
        return "defer"                      # passes, but too small or too slow to pay back
    if lever == "commitment":
        return "pilot"                      # a purchase is always a human decision
    if info["margin"] is not None and info["margin"] < C.DO_NOW_MARGIN:
        return "pilot"                      # clears the bar by under a point: A/B test first
    return "do"


def stack(base, standalone):
    """Returns (opportunities, waterfall, pools, optimized segments)."""
    inputs = base.inputs
    segs = base.segs()
    opps = []
    waterfall = [("January baseline (clean run rate)", base.month_cost(segs))]
    for lever in ("routing", "trim", "caching", "batch"):
        for skill in sorted(base.segments):
            after, info = LEVERS[lever](base, segs, skill)
            if info is None:
                continue
            saving = base.month_cost(segs) - base.month_cost(after)
            days = inputs.effort.get((lever, skill), 0)
            latency = float(inputs.policies[skill]["max_latency_minutes"])
            rec = decide(lever, info, saving, days, latency)
            opps.append({"lever": lever, "target": skill, "gate": info["passing"], "margin": info["margin"],
                         "standalone": standalone[(lever, skill)][0],
                         "stacked": saving if info["passing"] else 0.0,
                         "days": days, "reason": info["reason"], "rec": rec})
            if rec in ("do", "pilot"):
                segs = after                 # only recommendations enter the stack
        waterfall.append((f"after {lever}", base.month_cost(segs)))

    # commitments on what the workload levers left; "alone" is the same pool sized on the baseline
    pools = {p: size_pool(base, segs, p) for p in sorted(inputs.commit_sheet)}
    bought = 0.0
    for pool, r in pools.items():
        if r["payg_month"] == 0:
            continue
        key = f"{pool[0]}/{pool[1]}"
        info = {"passing": r["best_n"] > 0, "margin": None}
        days = inputs.effort.get(("commitment", key), 0)
        rec = decide("commitment", info, r["saving"], days)
        if rec == "pilot":
            bought += r["saving"]
        opps.append({"lever": "commitment", "target": key, "gate": info["passing"], "margin": None,
                     "standalone": size_pool(base, base.segs(), pool)["saving"],
                     "stacked": r["saving"] if info["passing"] else 0.0,
                     "days": days, "reason": commitment_reason(r), "rec": rec, "pool": r})
    waterfall.append((f"after commitments ({C.RECOMMENDED_TERM} term)", base.month_cost(segs) - bought))

    for o in opps:
        o["one_time"] = o["days"] * C.LOADED_DAY_USD
        o["payback"] = o["one_time"] / o["stacked"] if o["stacked"] > 0 else None
    return opps, waterfall, pools, segs


WATERFALL_COLUMNS = ["step", "monthly_cost_usd"]


def waterfall_rows(waterfall):
    return [{"step": step, "monthly_cost_usd": f"{cost:.2f}"} for step, cost in waterfall]
