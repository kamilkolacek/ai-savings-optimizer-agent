"""Stage 2: the workload profile.

Per skill: token mix, how much of the static prompt prefix is cached today, latency class and
quality bar. Per model pool (the models that sell provisioned throughput): the load in every hour
of the window, in input-token equivalents, and how many units that hour would need.

Input-token equivalents put three token prices on one scale: a cached token counts as
(cached rate / input rate) of an input token and an output token as (output rate / input rate).
So a pool's pay-as-you-go cost is simply its load x the input rate, and a unit's capacity
(input tokens a minute) can be compared with it directly.
"""
import datetime as dt


def latency_class(minutes):
    if minutes <= 10:
        return "interactive"
    if minutes < 1440:
        return "within the hour"
    return "offline"


def pool_load(base, segs, pool):
    """Plan-month load of one pool, hour by hour, in input-token equivalents.

    Returns (load, burst_load): burst_load weights each skill's load by its burst factor, because
    traffic inside an hour isn't flat and a unit can only serve its capacity minute by minute.
    Batch work leaves the pool: it runs on the batch service, not on provisioned units."""
    r_in, r_cached, r_out = base.inputs.rates[pool]
    load, burst = [0.0] * base.hours, [0.0] * base.hours
    for s in segs:
        if (s["provider"], s["model"]) != pool or s["batch"]:
            continue
        b = float(base.inputs.policies[s["skill"]]["burst_factor"])
        for i in range(base.hours):
            x = (s["unc"][i] + s["cac"][i] * r_cached / r_in + s["out"][i] * r_out / r_in) * base.volume
            load[i] += x
            burst[i] += x * b
    return load, burst


def payg_month(base, pool, load):
    """A pool's pay-as-you-go cost for the plan month: load x input rate, window hours -> month."""
    return sum(load) * base.inputs.rates[pool][0] / 1e6 * base.month_days / base.window_days


PROFILE_COLUMNS = ["team", "skill", "provider", "model", "month_requests", "input_tokens_per_request",
                   "output_tokens_per_request", "cached_share_of_input", "static_prefix_tokens",
                   "cached_tokens_per_request_now", "prefix_variants", "quality_bar", "current_pass_rate",
                   "latency_need_minutes", "latency_class", "traffic_pattern", "month_cost_usd"]


def profile_rows(base):
    rows = []
    for s in base.segs():
        p = base.inputs.policies[s["skill"]]
        req, unc, cac, out = sum(s["req"]), sum(s["unc"]), sum(s["cac"]), sum(s["out"])
        rows.append({"team": s["team"], "skill": s["skill"], "provider": s["provider"], "model": s["model"],
                     "month_requests": f"{req * base.volume * base.month_days / base.window_days:.0f}",
                     "input_tokens_per_request": f"{(unc + cac) / req:.0f}",
                     "output_tokens_per_request": f"{out / req:.0f}",
                     "cached_share_of_input": f"{cac / (unc + cac):.3f}",
                     "static_prefix_tokens": p["static_prefix_tokens"],
                     "cached_tokens_per_request_now": f"{cac / req:.0f}",
                     "prefix_variants": p["prefix_variants"], "quality_bar": p["quality_bar"],
                     "current_pass_rate": p["current_pass_rate"], "latency_need_minutes": p["max_latency_minutes"],
                     "latency_class": latency_class(float(p["max_latency_minutes"])),
                     "traffic_pattern": p["traffic_pattern"], "month_cost_usd": f"{base.month_cost([s]):.2f}"})
    return rows


POOL_HOUR_COLUMNS = ["pool", "date", "hour", "load_tokens", "burst_weighted_load_tokens", "units_needed"]


def pool_hour_rows(base, segs):
    """pool_hours.csv: every pool, every hour of the window, at plan-month volume."""
    rows = []
    for pool in sorted(base.inputs.commit_sheet):
        load, burst = pool_load(base, segs, pool)
        cap_hour = base.inputs.commit_sheet[pool]["monthly"]["capacity_itpm_per_unit"] * 60
        for i in range(base.hours):
            d = base.inputs.window_start + dt.timedelta(days=i // 24)
            rows.append({"pool": f"{pool[0]}/{pool[1]}", "date": d.isoformat(), "hour": i % 24,
                         "load_tokens": f"{load[i]:.0f}", "burst_weighted_load_tokens": f"{burst[i]:.0f}",
                         "units_needed": f"{burst[i] / cap_hour:.2f}"})
    return rows


def unknown_skills(inputs, base):
    """Skills named in an eval or the log that have no policy row."""
    named = [r["skill"] for rows in inputs.routing_evals.values() for r in rows] + list(inputs.trim_evals)
    return [s for s in named + list(base.segments) if s not in inputs.policies]


def all_routes_cheaper(inputs):
    """Every routing eval names a model at the same provider with a cheaper input rate."""
    for skill, rows in inputs.routing_evals.items():
        prov, model = inputs.skills[skill]["provider"], inputs.skills[skill]["model"]
        for r in rows:
            if (prov, r["candidate_model"]) not in inputs.rates:
                return False
            if inputs.rates[(prov, r["candidate_model"])][0] >= inputs.rates[(prov, model)][0]:
                return False
    return True
