"""Stage 3: the four workload levers.

Each lever takes a list of segments and a skill, and returns the reshaped segments and a note of
what it found (the gate result, the quality margin, the reason). A lever whose gate fails returns
the segments unchanged. The saving is always "cost before - cost after", so every overhead a lever
brings (the router's own calls, cache-write premiums) is already netted off.

  routing   move the difficulty buckets that clear the quality bar to a cheaper model at the same provider
  trim      remove context tokens from every request, if the pass rate after the trim clears the bar
  caching   cache the whole static prompt prefix, at the hit rate the traffic can actually reach
  batch     move a skill to batch inference, if it can wait for the batch turnaround
"""
import math

from . import config as C
from .baseline import copy_segment


def cheapest_model(inputs, provider):
    """The provider's cheapest chat model (by input rate); it runs the router call."""
    models = [m for (p, m) in inputs.rates if p == provider and m != "AZ-EMBED"]
    return min(models, key=lambda m: inputs.rates[(provider, m)][0])


# ---------------------------------------------------------------- 1. routing
def routing(base, segs, skill):
    inputs = base.inputs
    rows = inputs.routing_evals.get(skill, [])
    if not rows:
        return segs, None                     # no cheaper model was evaluated for this skill
    bar = inputs.quality_bar(skill)
    candidate = rows[0]["candidate_model"]
    passing = [r for r in rows if float(r["candidate_pass_rate"]) >= bar]
    best = max(float(r["candidate_pass_rate"]) for r in rows)
    margin = min(float(r["candidate_pass_rate"]) - bar for r in passing) if passing else best - bar
    if passing:
        reason = f"{' and '.join(r['bucket'] for r in passing)} requests to {candidate}"
    else:
        reason = f"{candidate} misses the {bar:.0%} bar on every bucket (best {bar + margin:.1%})"
    info = {"passing": bool(passing), "margin": margin, "reason": reason}
    if not passing:
        return segs, info
    # shares of the skill's requests, input and output that move (simple requests are shorter,
    # so moving 20% of requests moves less than 20% of the tokens)
    f_req = sum(float(r["request_share"]) for r in passing)
    f_in = sum(float(r["request_share"]) * float(r["input_token_factor"]) for r in passing)
    f_out = sum(float(r["request_share"]) * float(r["output_token_factor"]) for r in passing)
    router_in, router_out = int(rows[0]["router_input_tokens"]), int(rows[0]["router_output_tokens"])
    out = []
    for s in segs:
        if s["skill"] != skill or s["role"] != "main":
            out.append(s)
            continue
        total_in = [u + c for u, c in zip(s["unc"], s["cac"])]
        # the static prefix is the same for every request, so cached tokens move with requests
        moved_cac = [c * f_req for c in s["cac"]]
        moved_unc = [max(0.0, t * f_in - c) for t, c in zip(total_in, moved_cac)]
        kept_cac = [c - m for c, m in zip(s["cac"], moved_cac)]
        kept_unc = [max(0.0, t * (1 - f_in) - c) for t, c in zip(total_in, kept_cac)]
        kept = copy_segment(s, req=[x * (1 - f_req) for x in s["req"]], unc=kept_unc, cac=kept_cac,
                            out=[x * (1 - f_out) for x in s["out"]])
        moved = copy_segment(s, model=candidate, role="routed", req=[x * f_req for x in s["req"]],
                             unc=moved_unc, cac=moved_cac, out=[x * f_out for x in s["out"]])
        # every request of the skill now also pays for one small router call on the cheapest model
        router = copy_segment(s, model=cheapest_model(inputs, s["provider"]), role="router", req=list(s["req"]),
                              unc=[x * router_in for x in s["req"]], cac=[0.0] * base.hours,
                              out=[x * router_out for x in s["req"]])
        out += [kept, moved, router]
    return out, info


# ---------------------------------------------------------------- 2. context trimming
def trim(base, segs, skill):
    t = base.inputs.trim_evals.get(skill)
    if not t:
        return segs, None
    bar = base.inputs.quality_bar(skill)
    after = float(t["pass_rate_after"])
    info = {"passing": after >= bar, "margin": after - bar,
            "reason": t["recipe"] if after >= bar else f"{t['recipe']}: {after:.1%} against a {bar:.0%} bar"}
    if not info["passing"]:
        return segs, info
    removed = int(t["input_tokens_removed_per_request"])
    out = []
    for s in segs:
        if s["skill"] == skill and s["role"] in ("main", "routed"):
            # trimmed tokens come out of the uncached input, never the cacheable prefix
            s = copy_segment(s, unc=[max(0.0, u - removed * r) for u, r in zip(s["unc"], s["req"])])
        out.append(s)
    return out, info


# ---------------------------------------------------------------- 3. prompt caching
def cache_target(base, seg):
    """Cached and missed prefix tokens per hour if the whole static prefix were cached.

    With lam requests a minute per prefix variant and a cache that lives ttl minutes, the chance
    the previous request for that prefix is still in the cache is 1 - e^(-lam x ttl)."""
    p = base.inputs.policies[seg["skill"]]
    prefix, variants = int(p["static_prefix_tokens"]), int(p["prefix_variants"])
    ttl = base.inputs.options[(seg["provider"], seg["model"])]["cache_ttl_minutes"]
    hits, misses = [0.0] * base.hours, [0.0] * base.hours
    for i, r in enumerate(seg["req"]):
        if r <= 0 or prefix == 0 or ttl == 0:
            continue
        lam = r * base.volume / 60.0 / variants       # plan-month requests a minute per variant
        hit = 1 - math.exp(-lam * ttl)
        hits[i] = r * hit * prefix
        misses[i] = r * (1 - hit) * prefix
    return hits, misses


def caching(base, segs, skill):
    inputs = base.inputs
    found = []            # (model, cached now, achievable) per segment of the skill
    out = []
    for s in segs:
        if s["skill"] != skill or s["role"] == "router":
            out.append(s)
            continue
        target, misses = cache_target(base, s)
        now, goal = sum(s["cac"]), sum(target)
        found.append((s["model"], now, goal))
        if goal == 0 or now / goal >= C.CACHE_CEILING:
            out.append(s)                             # nothing to cache, or already at the ceiling
            continue
        r_in = inputs.rates[(s["provider"], s["model"])][0]
        write_mult = inputs.options[(s["provider"], s["model"])]["cache_write_multiplier"]
        new_cac = [max(c, t) for c, t in zip(s["cac"], target)]
        new_unc = [max(0.0, u - (nc - c)) for u, c, nc in zip(s["unc"], s["cac"], new_cac)]
        # some providers charge extra to write a prefix into the cache, on every miss
        premium = sum(misses) * r_in * (write_mult - 1) / 1e6
        out.append(copy_segment(s, cac=new_cac, unc=new_unc, extra=s["extra"] + premium))
    now_t, goal_t = sum(f[1] for f in found), sum(f[2] for f in found)
    at_ceiling = all(g == 0 or n / g >= C.CACHE_CEILING for _, n, g in found)
    info = {"passing": not at_ceiling, "margin": None, "has_prefix": goal_t > 0,
            "reason": f"caches {now_t / goal_t:.0%} of the achievable static prefix" if goal_t else "no static prefix"}
    return out, info


# ---------------------------------------------------------------- 4. batch inference
def batch(base, segs, skill):
    inputs = base.inputs
    need = inputs.policies[skill]["max_latency_minutes"]
    prov, model = inputs.skills[skill]["provider"], inputs.skills[skill]["model"]
    turnaround = inputs.options[(prov, model)]["batch_turnaround_minutes"]
    ok = float(need) >= turnaround
    info = {"passing": ok, "margin": None, "latency_need": float(need),
            "reason": f"needs results within {need} min; batch turnaround {turnaround:.0f} min"}
    if not ok:
        return segs, info
    return [copy_segment(s, batch=True) if s["skill"] == skill else s for s in segs], info


LEVERS = {"routing": routing, "trim": trim, "caching": caching, "batch": batch}

STANDALONE_COLUMNS = ["lever", "target", "gate", "quality_margin_pts", "standalone_monthly_saving_usd", "why"]


def standalone(base):
    """Every lever on every skill, each alone on the baseline: {(lever, skill): (saving, info)}."""
    segs = base.segs()
    before = base.month_cost(segs)
    found = {}
    for lever in ("routing", "trim", "caching", "batch"):
        for skill in sorted(base.segments):
            after, info = LEVERS[lever](base, segs, skill)
            if info is not None:
                found[(lever, skill)] = (before - base.month_cost(after), info)
    return found


def standalone_rows(found):
    rows = []
    for (lever, skill), (saving, info) in found.items():
        rows.append({"lever": lever, "target": skill, "gate": "pass" if info["passing"] else "fail",
                     "quality_margin_pts": f"{info['margin'] * 100:.1f}" if info["margin"] is not None else "",
                     "standalone_monthly_saving_usd": f"{saving:.2f}", "why": info["reason"]})
    return rows
