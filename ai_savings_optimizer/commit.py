"""Stage 4b: provisioned throughput (commitments), sized hour by hour.

A unit buys a fixed capacity (input-token equivalents a minute) for a fixed price an hour, busy
or not. Each hour, N units serve what they can after the hour's burst factor, and the rest spills
to pay-as-you-go. The agent tries every unit count from the provider's minimum up, for both terms,
and keeps the cheapest one that still saves money if volume comes in 20% below plan.

It also works out what the common shortcut would buy: divide the month's average load by a unit's
capacity. That assumes every unit is busy every hour, which is wrong for business-hours skills.

The agent never buys anything. A commitment is always a "pilot" in the register: a purchase
request for finance and provider management to decide.
"""
import math

from . import config as C
from .profile import payg_month, pool_load


def commit_cost(base, pool, load, burst, units, term, scale=1.0):
    """(Plan-month cost with `units` committed, utilization) at `scale` x the planned volume."""
    sheet = base.inputs.commit_sheet[pool][term]
    cap = sheet["capacity_itpm_per_unit"] * 60 * units      # tokens an hour
    served = spill = 0.0
    for l, lb in zip(load, burst):
        l, lb = l * scale, lb * scale
        if l <= 0:
            continue
        burst_factor = lb / l
        s = min(l, cap / burst_factor)          # a bursty hour can use less of the capacity
        served += s
        spill += l - s
    fixed = units * sheet["usd_per_unit_hour"] * (base.month_days * 24)
    payg = spill * base.inputs.rates[pool][0] / 1e6 * base.month_days / base.window_days
    util = served / (cap * base.hours) if units else 0.0
    return fixed + payg, util


def size_pool(base, segs, pool):
    """Everything the register and the purchase memo need for one pool."""
    load, burst = pool_load(base, segs, pool)
    payg = payg_month(base, pool, load)
    res = {"pool": f"{pool[0]}/{pool[1]}", "payg_month": payg}
    if payg == 0:
        return res | {"best_n": 0, "saving": 0.0}
    monthly = base.inputs.commit_sheet[pool]["monthly"]
    min_units = monthly["min_units"]
    cap_hour = monthly["capacity_itpm_per_unit"] * 60
    peak_units = max(b / cap_hour for b in burst)
    best = {}
    for term in ("monthly", "1-year"):
        choice = (payg, 0, 0.0)                 # (cost, units, utilization); 0 units = stay on pay-as-you-go
        for n in range(min_units, int(math.ceil(peak_units)) + 2):
            cost, util = commit_cost(base, pool, load, burst, n, term)
            down_cost, _ = commit_cost(base, pool, load, burst, n, term, C.DOWNSIDE_VOLUME)
            if cost < choice[0] - 1e-9 and down_cost <= payg * C.DOWNSIDE_VOLUME:
                choice = (cost, n, util)
        best[term] = choice
    cost, n, util = best["monthly"]
    price = monthly["usd_per_unit_hour"]
    # the shortcut: the month's average load over one unit's capacity
    avg_per_minute = sum(load) / base.hours / 60
    naive_n = max(min_units, round(avg_per_minute / monthly["capacity_itpm_per_unit"]))
    naive_cost = naive_n * price * (base.month_days * 24)
    down_payg = payg * C.DOWNSIDE_VOLUME
    down_cost = commit_cost(base, pool, load, burst, n, "monthly", C.DOWNSIDE_VOLUME)[0] if n else down_payg
    res.update({
        "best_n": n, "best_cost": cost, "saving": payg - cost, "utilization": util,
        "breakeven_util": price / (cap_hour * base.inputs.rates[pool][0] / 1e6),
        "year_n": best["1-year"][1], "year_saving": payg - best["1-year"][0], "year_utilization": best["1-year"][2],
        "naive_n": naive_n, "naive_saving": payg - naive_cost if naive_n else 0.0,
        "min_units": min_units, "peak_units": peak_units, "downside_saving": down_payg - down_cost,
        "price": price, "monthly_fixed": n * price * (base.month_days * 24),
    })
    return res


def commitment_reason(r):
    money = lambda x: f"{x:,.2f}"  # noqa: E731
    if r["best_n"] > 0:
        return (f"{r['best_n']} units, {r['utilization']:.0%} used (break-even {r['breakeven_util']:.0%}); "
                f"1-year term: {r['year_n']} units save {money(r['year_saving'])}")
    plural = "s" if r["min_units"] > 1 else ""
    return (f"monthly average says {r['naive_n']} units saving {money(r['naive_saving'])}; hour by hour "
            f"no unit count beats pay-as-you-go (minimum {r['min_units']} unit{plural})")


COMMITMENT_COLUMNS = ["pool", "payg_monthly_usd", "min_units", "peak_units_needed", "best_units_monthly",
                      "monthly_term_saving_usd", "utilization", "breakeven_utilization", "best_units_1yr",
                      "one_year_term_saving_usd", "naive_units", "naive_saving_usd",
                      "saving_if_volume_20pct_lower_usd"]


def commitment_rows(pools):
    rows = []
    for r in pools.values():
        if r["payg_month"] == 0:
            continue
        rows.append({"pool": r["pool"], "payg_monthly_usd": f"{r['payg_month']:.2f}", "min_units": r["min_units"],
                     "peak_units_needed": f"{r['peak_units']:.1f}", "best_units_monthly": r["best_n"],
                     "monthly_term_saving_usd": f"{r['saving']:.2f}", "utilization": f"{r['utilization']:.3f}",
                     "breakeven_utilization": f"{r['breakeven_util']:.3f}", "best_units_1yr": r["year_n"],
                     "one_year_term_saving_usd": f"{r['year_saving']:.2f}", "naive_units": r["naive_n"],
                     "naive_saving_usd": f"{r['naive_saving']:.2f}",
                     "saving_if_volume_20pct_lower_usd": f"{r['downside_saving']:.2f}" if r["best_n"] else ""})
    return rows
