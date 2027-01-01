"""Reference calculation for the AI savings optimizer agent: proves the scope's math on the sample data.

Reads only the input files in ../data (never truth_opportunities.csv, except in the final scoring step),
sizes every lever, stacks them in a fixed order, sizes provisioned throughput on what is left, ranks the
opportunities and writes the answer keys the build's tests will compare against.

Lever order: 1 routing to a cheaper same-provider model, 2 context trimming, 3 prompt caching,
4 batch inference, 5 provisioned throughput (PTU-style commitments) on the remaining interactive load.
Standard library only.
"""
import collections
import csv
import datetime as dt
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# thresholds a FinOps analyst signs off (config.py in the build)
MIN_MONTHLY_SAVING = 500.0      # smaller opportunities are listed as "defer", not recommended
MIN_COMMIT_SAVING = 2000.0      # a purchase carries contract and monitoring overhead, so its bar is higher
CACHE_CEILING = 0.95            # already caching >= 95% of what's achievable: nothing to do
DO_NOW_MARGIN = 0.010           # quality margin over the bar to recommend without a pilot (1 point)
MAX_PAYBACK_MONTHS = 3.0
LOADED_DAY_USD = 1000.0         # loaded engineering cost per day
# commitments are sized for the downside: a unit count is kept only if it still saves at DOWNSIDE volume
DOWNSIDE = 0.80                 # commitment downside check: volume 20% below plan
LEVER_ORDER = ["routing", "trim", "caching", "batch", "commitment"]


def rd(name):
    with open(os.path.join(DATA, name)) as f:
        return list(csv.DictReader(f))


def wr(name, rows, fields=None):
    fields = fields or list(rows[0].keys())
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def money(x):
    return f"{x:,.2f}"


# ---------------------------------------------------------------- load
rates = {(r["provider"], r["model"]): (float(r["usd_per_1m_input"]), float(r["usd_per_1m_cached_input"]),
                                       float(r["usd_per_1m_output"])) for r in rd("rate_card.csv")}
opts = {(r["provider"], r["model"]): r for r in rd("rate_card_options.csv")}
skills = {r["skill"]: r for r in rd("skills.csv")}
pol = {r["skill"]: r for r in rd("skill_policies.csv")}
control = rd("baseline_control.csv")[0]
W0, W1 = dt.date.fromisoformat(control["window_start"]), dt.date.fromisoformat(control["window_end"])
NDAYS = (W1 - W0).days + 1
HOURS = NDAYS * 24
effort = {(r["lever"], r["target"]): int(r["engineering_days"]) for r in rd("lever_effort.csv")}
commit = collections.defaultdict(dict)
for r in rd("commitment_price_sheet.csv"):
    commit[(r["provider"], r["model"])][r["term"]] = r
routing = collections.defaultdict(list)
for r in rd("routing_evals.csv"):
    routing[r["skill"]].append(r)
trims = {r["skill"]: r for r in rd("context_trim_evals.csv")}

hourly = rd("gateway_usage_hourly.csv")
daily = [g for g in rd("gateway_usage_daily.csv") if W0.isoformat() <= g["date"] <= W1.isoformat()]

tie = []


def check(name, expected, got, ok, note=""):
    tie.append({"check": name, "expected": expected, "got": got, "pass": "yes" if ok else "NO", "note": note})


# ---------------------------------------------------------------- stage 1: baseline
hsum = collections.defaultdict(lambda: [0, 0, 0, 0])
for h in hourly:
    k = (h["date"], h["skill"], h["model"])
    for i, f in enumerate(("requests", "input_tokens", "cached_input_tokens", "output_tokens")):
        hsum[k][i] += int(h[f])
diffs = 0
for g in daily:
    k = (g["date"], g["skill"], g["model"])
    if hsum.get(k) != [int(g[f]) for f in ("requests", "input_tokens", "cached_input_tokens", "output_tokens")]:
        diffs += 1
check("Stage 1: hourly log adds to the daily gateway log, every day, skill and token type", "0", str(diffs), diffs == 0,
      "rows that differ")
check("Stage 1: baseline window has 4 full weeks of hourly rows", f"{NDAYS * 24 * 12:,}", f"{len(hourly):,}",
      len(hourly) == NDAYS * 24 * 12, f"{NDAYS} days x 24 hours x 12 skills")
bad_cache = sum(1 for h in hourly if int(h["cached_input_tokens"]) > int(h["input_tokens"]))
check("Stage 1: cached input never exceeds input", "0", str(bad_cache), bad_cache == 0)

HIDX = {}
for h in hourly:
    d = dt.date.fromisoformat(h["date"])
    HIDX[(h["date"], int(h["hour"]))] = (d - W0).days * 24 + int(h["hour"])


def zeros():
    return [0.0] * HOURS


# segment: skill, provider, model, role (main/routed/router), batch flag, hourly arrays req/unc/cac/out
base = {}
for h in hourly:
    key = h["skill"]
    if key not in base:
        base[key] = {"skill": key, "provider": h["provider"], "model": h["model"], "role": "main", "batch": False,
                     "req": zeros(), "unc": zeros(), "cac": zeros(), "out": zeros()}
    i = HIDX[(h["date"], int(h["hour"]))]
    s = base[key]
    s["req"][i] += int(h["requests"])
    s["cac"][i] += int(h["cached_input_tokens"])
    s["unc"][i] += int(h["input_tokens"]) - int(h["cached_input_tokens"])
    s["out"][i] += int(h["output_tokens"])


def seg_cost(s):
    ri, rc, ro = rates[(s["provider"], s["model"])]
    c = (sum(s["unc"]) * ri + sum(s["cac"]) * rc + sum(s["out"]) * ro) / 1e6
    if s["batch"]:
        c *= 1 - float(opts[(s["provider"], s["model"])]["batch_discount"])
    return c + s.get("extra", 0.0)


window_cost = sum(seg_cost(s) for s in base.values())
M = float(control["value_usd"]) / window_cost        # window dollars -> January dollars
VOL = M * NDAYS / 31                                  # window hourly volume -> January hourly volume
baseline_month = window_cost * M
check("Stage 1: January baseline = anomaly agent's January-if-fixed forecast", control["value_usd"],
      f"{baseline_month:.2f}", abs(baseline_month - float(control["value_usd"])) < 0.005,
      f"volume scale {VOL:.4f} on the {W0:%b %d}-{W1:%b %d} window")


def clone(s, **kw):
    t = {k: (list(v) if isinstance(v, list) else v) for k, v in s.items()}
    t.update(kw)
    return t


def month(segs):
    return sum(seg_cost(s) for s in segs) * M


def cheapest(provider):
    models = [m for (p, m) in rates if p == provider and m != "AZ-EMBED"]
    return min(models, key=lambda m: rates[(provider, m)][0])


def bar(skill):
    return float(pol[skill]["quality_bar"]) if pol[skill]["quality_bar"] else None


# ---------------------------------------------------------------- stage 2: workload profile checks
unknown = [r["skill"] for r in rd("routing_evals.csv") + rd("context_trim_evals.csv") if r["skill"] not in pol]
unknown += [k for k in base if k not in pol]
cheaper = all(rates[(skills[r["skill"]]["provider"], r["candidate_model"])][0] < rates[(skills[r["skill"]]["provider"], skills[r["skill"]]["model"])][0]
              for r in rd("routing_evals.csv"))
check("Stage 2: every skill has a policy row; every eval names a known skill and a cheaper same-provider model",
      "0 unknown, all cheaper", f"{len(unknown)} unknown, {'all cheaper' if cheaper else 'not all cheaper'}",
      not unknown and cheaper)

# ---------------------------------------------------------------- stage 3 lever functions
def apply_routing(segs, skill):
    """Move passing difficulty buckets to the cheaper same-provider model; add the router call."""
    rows = routing.get(skill, [])
    if not rows:
        return segs, None
    b = bar(skill)
    passing = [r for r in rows if float(r["candidate_pass_rate"]) >= b]
    best_fail = max((float(r["candidate_pass_rate"]) for r in rows), default=0)
    info = {"candidate": rows[0]["candidate_model"], "passing": [r["bucket"] for r in passing],
            "margin": min((float(r["candidate_pass_rate"]) - b for r in passing), default=best_fail - b)}
    if not passing:
        return segs, info
    fr = sum(float(r["request_share"]) for r in passing)
    fi = sum(float(r["request_share"]) * float(r["input_token_factor"]) for r in passing)
    fo = sum(float(r["request_share"]) * float(r["output_token_factor"]) for r in passing)
    info["request_share"], info["input_share"], info["output_share"] = fr, fi, fo
    out = []
    for s in segs:
        if s["skill"] != skill or s["role"] != "main":
            out.append(s)
            continue
        # the static prefix is per request, so cached tokens move with requests; the rest of the input with its factor
        inp = [u + c for u, c in zip(s["unc"], s["cac"])]
        m_cac = [c * fr for c in s["cac"]]
        m_unc = [max(0.0, i * fi - c) for i, c in zip(inp, m_cac)]
        k_cac = [c - mc for c, mc in zip(s["cac"], m_cac)]
        k_unc = [max(0.0, i * (1 - fi) - c) for i, c in zip(inp, k_cac)]
        keep = clone(s, req=[x * (1 - fr) for x in s["req"]], unc=k_unc, cac=k_cac, out=[x * (1 - fo) for x in s["out"]])
        moved = clone(s, model=rows[0]["candidate_model"], role="routed", req=[x * fr for x in s["req"]],
                      unc=m_unc, cac=m_cac, out=[x * fo for x in s["out"]])
        router = clone(s, model=cheapest(s["provider"]), role="router",
                       req=list(s["req"]), unc=[x * int(rows[0]["router_input_tokens"]) for x in s["req"]],
                       cac=zeros(), out=[x * int(rows[0]["router_output_tokens"]) for x in s["req"]])
        out += [keep, moved, router]
    return out, info


def apply_trim(segs, skill):
    t = trims.get(skill)
    if not t:
        return segs, None
    b = bar(skill)
    info = {"recipe": t["recipe"], "margin": float(t["pass_rate_after"]) - b,
            "passing": float(t["pass_rate_after"]) >= b}
    if not info["passing"]:
        return segs, info
    n = int(t["input_tokens_removed_per_request"])
    out = []
    for s in segs:
        if s["skill"] == skill and s["role"] in ("main", "routed"):
            f = 1.0 if s["role"] == "main" else 1.0
            s = clone(s, unc=[max(0.0, u - n * r * f) for u, r in zip(s["unc"], s["req"])])
        out.append(s)
    return out, info


def cache_target(s):
    """Expected cached tokens per hour if the whole static prefix is cached: Poisson arrivals per prefix variant."""
    p = pol[s["skill"]]
    S, V = int(p["static_prefix_tokens"]), int(p["prefix_variants"])
    ttl = float(opts[(s["provider"], s["model"])]["cache_ttl_minutes"])
    hits, misses = zeros(), zeros()
    for i, r in enumerate(s["req"]):
        if r <= 0 or S == 0 or ttl == 0:
            continue
        lam = r * VOL / 60.0 / V                      # January requests per minute per variant
        hit = 1 - math.exp(-lam * ttl)
        hits[i] = r * hit * S
        misses[i] = r * (1 - hit) * S
    return hits, misses


def apply_caching(segs, skill):
    info = {"segments": []}
    out = []
    for s in segs:
        if s["skill"] != skill or s["role"] == "router":
            out.append(s)
            continue
        target, misses = cache_target(s)
        cur, tgt = sum(s["cac"]), sum(target)
        ratio = cur / tgt if tgt else 1.0
        info["segments"].append((s["model"], cur, tgt, ratio))
        if tgt == 0 or ratio >= CACHE_CEILING:
            out.append(s)
            continue
        ri = rates[(s["provider"], s["model"])][0]
        mult = float(opts[(s["provider"], s["model"])]["cache_write_multiplier"])
        new_cac = [max(c, t) for c, t in zip(s["cac"], target)]
        new_unc = [max(0.0, u - (nc - c)) for u, c, nc in zip(s["unc"], s["cac"], new_cac)]
        premium = sum(misses) * ri * (mult - 1) / 1e6
        out.append(clone(s, cac=new_cac, unc=new_unc, extra=s.get("extra", 0.0) + premium))
    info["ceiling"] = all(r >= CACHE_CEILING or t == 0 for _, _, t, r in info["segments"])
    return out, info


def apply_batch(segs, skill):
    p = pol[skill]
    prov = skills[skill]["provider"]
    turn = float(opts[(prov, skills[skill]["model"])]["batch_turnaround_minutes"])
    ok = float(p["max_latency_minutes"]) >= turn
    info = {"latency_need": p["max_latency_minutes"], "turnaround": turn, "passing": ok}
    if not ok:
        return segs, info
    return [clone(s, batch=True) if s["skill"] == skill else s for s in segs], info


LEVERS = {"routing": apply_routing, "trim": apply_trim, "caching": apply_caching, "batch": apply_batch}


# ---------------------------------------------------------------- stage 4: commitments
def pool_load(segs, pool):
    """January hourly load for a pool in input-token-equivalents, with each hour's load-weighted burst factor."""
    ri, rc, ro = rates[pool]
    L, LB = zeros(), zeros()
    for s in segs:
        if (s["provider"], s["model"]) != pool or s["batch"]:
            continue
        b = float(pol[s["skill"]]["burst_factor"])
        for i in range(HOURS):
            x = (s["unc"][i] + s["cac"][i] * rc / ri + s["out"][i] * ro / ri) * VOL
            L[i] += x
            LB[i] += x * b
    return L, LB


def commit_cost(pool, L, LB, n, term, scale=1.0):
    """January cost of a pool with n committed units; load beyond usable capacity spills to pay-as-you-go."""
    sheet = commit[pool][term]
    cap = float(sheet["capacity_itpm_per_unit"]) * 60 * n     # tokens per hour
    ri = rates[pool][0]
    spill = served = 0.0
    for l, lb in zip(L, LB):
        l, lb = l * scale, lb * scale
        if l <= 0:
            continue
        burst = lb / l
        s_ = min(l, cap / burst)
        served += s_
        spill += l - s_
    hours_jan = 31 * 24
    fixed = n * float(sheet["usd_per_unit_hour"]) * hours_jan
    payg = spill * ri / 1e6 * 31 / NDAYS
    util = served / (cap * HOURS) if n else 0.0
    return fixed + payg, util


def size_pool(segs, pool):
    L, LB = pool_load(segs, pool)
    ri = rates[pool][0]
    payg = sum(L) * ri / 1e6 * 31 / NDAYS
    res = {"pool": f"{pool[0]}/{pool[1]}", "payg_month": payg}
    if payg == 0:
        return res | {"best_n": 0, "saving": 0.0}
    mn = int(commit[pool]["monthly"]["min_units"])
    capu = float(commit[pool]["monthly"]["capacity_itpm_per_unit"]) * 60
    peak_units = max(lb / capu for lb in LB)
    results = {}
    for term in ("monthly", "1-year"):
        best = (payg, 0, 0.0)
        for n in range(mn, int(math.ceil(peak_units)) + 2):
            c, u = commit_cost(pool, L, LB, n, term)
            dc, _ = commit_cost(pool, L, LB, n, term, DOWNSIDE)
            if c < best[0] - 1e-9 and dc <= payg * DOWNSIDE:   # sized for the downside: still no loss at 20% lower volume
                best = (c, n, u)
        results[term] = best
    c, n, u = results["monthly"]
    price = float(commit[pool]["monthly"]["usd_per_unit_hour"])
    avg_load_min = sum(L) / HOURS / 60
    naive_n = max(mn, round(avg_load_min / float(commit[pool]["monthly"]["capacity_itpm_per_unit"])))
    naive_cost = naive_n * price * 31 * 24
    down_payg = payg * DOWNSIDE
    down_c, _ = commit_cost(pool, L, LB, n, "monthly", DOWNSIDE) if n else (down_payg, 0)
    res.update({
        "best_n": n, "best_cost": c, "saving": payg - c, "utilization": u,
        "breakeven_util": price / (capu * ri / 1e6),
        "year_n": results["1-year"][1], "year_saving": payg - results["1-year"][0],
        "year_utilization": results["1-year"][2],
        "naive_n": naive_n, "naive_saving": payg - naive_cost if naive_n else 0.0,
        "naive_util": avg_load_min / (naive_n * float(commit[pool]["monthly"]["capacity_itpm_per_unit"])) if naive_n else 0,
        "min_units": mn, "peak_units": peak_units, "downside_saving": down_payg - down_c,
        "min_units_cost": mn * price * 31 * 24,
    })
    return res


_segs = list(base.values())
_pooled = sum(size_pool(_segs, p)["payg_month"] for p in commit)
_other = month([s for s in _segs if (s["provider"], s["model"]) not in commit])
check("Stage 2: pool loads at rate-card weights, priced at the input rate, add back to the baseline",
      money(baseline_month), money(_pooled + _other), abs(_pooled + _other - baseline_month) < 0.01,
      "input-token-equivalents: cached and output tokens weighted by their price ratio to input")

# ---------------------------------------------------------------- run: standalone and stacked
base_segs = list(base.values())
order = sorted(base)


def describe(lever, sk, info):
    """Gate result, quality margin and the reason line for one lever on one skill."""
    if lever == "routing":
        m = info["margin"]
        ok = bool(info["passing"])
        why = (f"{' and '.join(info['passing'])} requests to {info['candidate']}" if ok else
               f"{info['candidate']} misses the {bar(sk):.0%} bar on every bucket (best {bar(sk) + m:.1%})")
        return ok, m, why
    if lever == "trim":
        m = info["margin"]
        ok = info["passing"]
        why = info["recipe"] if ok else f"{info['recipe']}: {bar(sk) + m:.1%} against a {bar(sk):.0%} bar"
        return ok, m, why
    if lever == "caching":
        cur_t = sum(c for _, c, _, _ in info["segments"])
        tgt_t = sum(t for _, _, t, _ in info["segments"])
        why = f"caches {cur_t / tgt_t:.0%} of the achievable static prefix" if tgt_t else "no static prefix"
        return not info["ceiling"], None, why
    ok = info["passing"]
    return ok, None, f"needs results within {info['latency_need']} min; batch turnaround {info['turnaround']:.0f} min"


INTERACTIVE_MINUTES = 10        # batch is not even screened for skills that need an answer this fast


def decide(lever, ok, margin, saving, days, sk=None, info=None):
    if lever == "batch" and float(pol[sk]["max_latency_minutes"]) <= INTERACTIVE_MINUTES:
        return "not a candidate"
    if lever == "caching" and not any(t for _, _, t, _ in info["segments"]):
        return "not a candidate"
    if not ok:
        return "reject"
    payback = days * LOADED_DAY_USD / saving if saving > 0 else None
    floor = MIN_COMMIT_SAVING if lever == "commitment" else MIN_MONTHLY_SAVING
    if saving < floor or payback is None or payback > MAX_PAYBACK_MONTHS:
        return "defer"
    if lever == "commitment":
        return "pilot"          # a purchase is always a human decision; start on the monthly term
    if margin is not None and margin < DO_NOW_MARGIN:
        return "pilot"
    return "do"


opps = []
standalone = {}
for lever in ["routing", "trim", "caching", "batch"]:
    for sk in order:
        segs, info = LEVERS[lever](base_segs, sk)
        if info is not None:
            standalone[(lever, sk)] = month(base_segs) - month(segs)

cur = base_segs
waterfall = [("January baseline (clean run rate)", month(cur))]
for lever in ["routing", "trim", "caching", "batch"]:
    for sk in order:
        segs, info = LEVERS[lever](cur, sk)
        if info is None:
            continue
        saving = month(cur) - month(segs)
        ok, margin, why = describe(lever, sk, info)
        days = effort.get((lever, sk), 0)
        rec = decide(lever, ok, margin, saving, days, sk, info)
        opps.append({"lever": lever, "target": sk, "gate": ok, "margin": margin, "standalone": standalone[(lever, sk)],
                     "stacked": saving if ok else 0.0, "days": days, "reason": why, "rec": rec})
        if rec in ("do", "pilot"):
            cur = segs          # only recommendations enter the stack
    waterfall.append((f"after {lever}", month(cur)))

pool_res = {p: size_pool(cur, p) for p in sorted(commit)}
ptu_total = 0.0
for p, r in pool_res.items():
    key = f"{p[0]}/{p[1]}"
    if r["payg_month"] == 0:
        continue
    ok = r["best_n"] > 0
    if ok:
        why = (f"{r['best_n']} units, {r['utilization']:.0%} used (break-even {r['breakeven_util']:.0%}); "
               f"1-year term: {r['year_n']} units save {money(r['year_saving'])}")
    else:
        why = (f"monthly average says {r['naive_n']} units saving {money(r['naive_saving'])}; hour by hour "
               f"no unit count beats pay-as-you-go (minimum {r['min_units']} unit{'s' if r['min_units'] > 1 else ''})")
    days = effort.get(("commitment", key), 0)
    rec = decide("commitment", ok, None, r["saving"], days)
    if rec == "pilot":
        ptu_total += r["saving"]
    opps.append({"lever": "commitment", "target": key, "gate": ok, "margin": None,
                 "standalone": size_pool(base_segs, p)["saving"], "stacked": r["saving"] if ok else 0.0,
                 "days": days, "reason": why, "rec": rec})
optimized = month(cur) - ptu_total
waterfall.append(("after commitments (monthly term)", optimized))

for o in opps:
    o["one_time"] = o["days"] * LOADED_DAY_USD
    o["payback"] = o["one_time"] / o["stacked"] if o["stacked"] > 0 else None

rank = sorted([o for o in opps if o["rec"] in ("do", "pilot")], key=lambda o: -o["stacked"])
for i, o in enumerate(rank, 1):
    o["rank"] = i
APPROVER = {"routing": "skill owner + quality sign-off", "trim": "skill owner + quality sign-off",
            "caching": "skill owner", "batch": "skill owner",
            "commitment": "finance + provider management (purchase)"}
rows = []
REC_ORDER = ["do", "pilot", "defer", "reject"]
for o in sorted([o for o in opps if o["rec"] != "not a candidate"],
                key=lambda o: (o.get("rank", 999), REC_ORDER.index(o["rec"]), LEVER_ORDER.index(o["lever"]), -o["standalone"])):
    rows.append({"rank": o.get("rank", ""), "lever": o["lever"], "target": o["target"],
                 "recommendation": o["rec"], "stacked_monthly_saving_usd": f"{o['stacked']:.2f}",
                 "standalone_monthly_saving_usd": f"{o['standalone']:.2f}",
                 "annual_saving_usd": f"{o['stacked'] * 12:.2f}" if o["rec"] in ("do", "pilot") else "",
                 "quality_margin_pts": f"{o['margin'] * 100:.1f}" if o["margin"] is not None else "",
                 "engineering_days": o["days"], "one_time_cost_usd": f"{o['one_time']:.0f}",
                 "payback_months": f"{o['payback']:.2f}" if o["payback"] is not None else "",
                 "approver": APPROVER[o["lever"]], "why": o["reason"]})
wr("answer_key_opportunities.csv", rows)
wr("answer_key_waterfall.csv", [{"step": a, "monthly_cost_usd": f"{b:.2f}"} for a, b in waterfall])
crow = []
for p, r in pool_res.items():
    if r["payg_month"] == 0:
        continue
    crow.append({"pool": r["pool"], "payg_monthly_usd": f"{r['payg_month']:.2f}", "min_units": r["min_units"],
                 "peak_units_needed": f"{r['peak_units']:.1f}", "best_units_monthly": r["best_n"],
                 "monthly_term_saving_usd": f"{r['saving']:.2f}", "utilization": f"{r['utilization']:.3f}",
                 "breakeven_utilization": f"{r['breakeven_util']:.3f}",
                 "best_units_1yr": r["year_n"], "one_year_term_saving_usd": f"{r['year_saving']:.2f}",
                 "naive_units": r["naive_n"], "naive_saving_usd": f"{r['naive_saving']:.2f}",
                 "saving_if_volume_20pct_lower_usd": f"{r['downside_saving']:.2f}" if r["best_n"] else ""})
wr("answer_key_commitments.csv", crow)

# ---------------------------------------------------------------- tie-outs on the stack
rec = [o for o in opps if o["rec"] in ("do", "pilot")]
stack_sum = sum(o["stacked"] for o in opps if o["rec"] in ("do", "pilot"))
check("Stage 4: the recommendations' stacked savings add to baseline minus optimized cost", money(baseline_month - optimized),
      money(stack_sum), abs(stack_sum - (baseline_month - optimized)) < 0.01)
sa = sum(o["standalone"] for o in rec)
sr = sum(o["stacked"] for o in rec)
check("Stage 4: standalone savings overstate the stack (overlap is shown, never double counted)", "standalone > stacked",
      f"{money(sa)} > {money(sr)}", sa > sr, f"overlap {money(sa - sr)}")
neg = [o for o in opps if o["gate"] and o["stacked"] < 0]
check("Stage 3: no passing lever raises cost after its overheads (router calls, cache writes)", "0", str(len(neg)),
      len(neg) == 0)
fails = [o for o in opps if o["lever"] in ("routing", "trim") and o["gate"] and o["margin"] < 0]
check("Stage 3: nothing recommended misses its quality bar", "0", str(len(fails)), len(fails) == 0)
lat = [o for o in opps if o["lever"] == "batch" and o["gate"] and float(pol[o["target"]]["max_latency_minutes"]) < 1440]
check("Stage 3: nothing moved to batch needs results faster than the batch turnaround", "0", str(len(lat)), len(lat) == 0)
batched_in_pool = sum(1 for s in cur if s["batch"] and (s["provider"], s["model"]) in commit and False)
ok_units = all(r["best_n"] == 0 or r["best_n"] >= r["min_units"] for r in pool_res.values())
check("Stage 4: every unit count respects the provider minimum", "yes", "yes" if ok_units else "no", ok_units)
brk = all(r["best_n"] == 0 or r["utilization"] >= r["breakeven_util"] for r in pool_res.values())
check("Stage 4: every commitment's utilization clears its break-even", "yes", "yes" if brk else "no", brk)
down = all(r["best_n"] == 0 or r["downside_saving"] > 0 for r in pool_res.values())
check("Stage 4: every commitment still saves with volume 20% below plan", "yes", "yes" if down else "no", down)
vx = pool_res[("gcp_vertex", "VX-PRO")]
check("Stage 4: the monthly-average method would buy VX-PRO units that lose money hour by hour",
      "naive saving > 0 and best units = 0", f"naive {money(vx['naive_saving'])}, best {vx['best_n']}",
      vx["naive_saving"] > 0 and vx["best_n"] == 0)

# ---------------------------------------------------------------- score against the planted answers (tests only)
truth = rd("truth_opportunities.csv")
by = {(o["lever"], o["target"]): o for o in opps}
hits, wrong = 0, []
for t in truth:
    o = by.get((t["lever"], t["target"]))
    got = o["rec"] if o else "missing"
    want = t["expected"]
    ok = got == want
    hits += ok
    if not ok:
        wrong.append(f"{t['id']} want {want} got {got}")
LABEL = {"do": "recommended now", "pilot": "recommended as a pilot", "defer": "deferred (passes, too small once stacked)",
         "reject": "rejected (traps)"}
for cat in ("do", "pilot", "defer", "reject"):
    want = [t for t in truth if t["expected"] == cat]
    got = [t for t in want if (by.get((t["lever"], t["target"])) or {}).get("rec") == cat]
    check(f"Stage 5: planted {LABEL[cat]}", str(len(want)), str(len(got)), len(want) == len(got),
          "; ".join(w for w in wrong if f"want {cat} " in w))
extra = [o for o in rec if not any(t["lever"] == o["lever"] and t["target"] == o["target"] for t in truth)]
check("Stage 5: nothing recommended that wasn't planted", "0", str(len(extra)), not extra,
      ", ".join(f"{o['lever']} {o['target']} {money(o['stacked'])}" for o in extra))
ranked_ok = all(rank[i]["stacked"] >= rank[i + 1]["stacked"] for i in range(len(rank) - 1))
check("Stage 5: the register is ranked by stacked monthly saving", "yes", "yes" if ranked_ok else "no", ranked_ok)

total_rec = sum(o["stacked"] for o in rec)
do_now = sum(o["stacked"] for o in rec if o["rec"] == "do")
vp = [("January baseline (clean run rate)", baseline_month),
      ("Optimized January cost, every recommendation in place", baseline_month - total_rec),
      ("Monthly saving, all recommendations", total_rec),
      ("Share of baseline", total_rec / baseline_month),
      ("Annual saving at January volume", total_rec * 12),
      ("Monthly saving, do-now items only", do_now),
      ("Monthly saving, pilots (including the commitment purchase)", total_rec - do_now),
      ("Opportunities recommended", len(rec)),
      ("Opportunities deferred", sum(1 for o in opps if o["rec"] == "defer")),
      ("Opportunities rejected", sum(1 for o in opps if o["rec"] == "reject")),
      ("One-time engineering cost of the recommendations", sum(o["one_time"] for o in rec)),
      ("Standalone sum of the recommendations (overstated)", sa)]
wr("answer_key_vp_summary.csv", [{"figure": a, "value": f"{b:.4f}" if a == "Share of baseline" else
                                  (str(b) if isinstance(b, int) else f"{b:.2f}")} for a, b in vp])
reg_total = sum(o["stacked"] for o in rank)
check("Stage 5: VP note total = sum of the ranked register", money(total_rec), money(reg_total),
      abs(total_rec - reg_total) < 0.005)
tie.sort(key=lambda t: t["check"][:7])
wr("answer_key_tieouts.csv", tie, ["check", "expected", "got", "pass", "note"])

# ---------------------------------------------------------------- print
print(f"window cost ${window_cost:,.2f}; monthly multiplier {M:.6f}; volume scale {VOL:.4f}")
for a, b in waterfall:
    print(f"  {a:<40} {b:>12,.2f}")
print()
for r in rows:
    print(f"{str(r['rank']):>3} {r['lever']:<10} {r['target']:<22} {r['recommendation']:<16} "
          f"{float(r['stacked_monthly_saving_usd']):>10,.0f} {float(r['standalone_monthly_saving_usd']):>10,.0f} "
          f"{r['quality_margin_pts']:>5} {r['payback_months']:>6}  {r['why']}")
print()
for r in crow:
    print(r)
print()
for a, b in vp:
    print(f"  {a:<60} {b:,.4f}" if isinstance(b, float) else f"  {a:<60} {b}")
print()
for t in tie:
    print(f"[{t['pass']:>3}] {t['check']}: expected {t['expected']}, got {t['got']} {t['note']}")
print(f"{sum(t['pass'] == 'yes' for t in tie)} of {len(tie)} pass")
