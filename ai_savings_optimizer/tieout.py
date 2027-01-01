"""Data checks the agent runs on itself: 4 after stage 1, 2 after stage 2, 3 after stage 3,
5 after stage 4 and 2 after stage 5.

Each check works a figure out two ways, or tests a rule every recommendation must keep. A failed
check stops nothing on its own, but the run prints it and tieout.md shows FAIL, so a person looks
before trusting the rest. Scoring the verdicts against the planted answers is tools/score_run.py's
job, not the agent's.
"""
from .baseline import hourly_vs_daily
from .data import money
from .profile import all_routes_cheaper, payg_month, pool_load, unknown_skills

CHECK_COLUMNS = ["stage", "check", "expected", "got", "pass", "note"]


class Checks:
    def __init__(self):
        self.rows = []

    def add(self, stage, name, expected, got, ok=None, note=""):
        ok = (expected == got) if ok is None else ok
        self.rows.append({"stage": stage, "check": name, "expected": expected, "got": got,
                          "pass": "yes" if ok else "NO", "note": note})

    def count(self, stage=None):
        rows = [r for r in self.rows if stage is None or r["stage"] == stage]
        return sum(r["pass"] == "yes" for r in rows), len(rows)


def stage1_checks(checks, base):
    inputs = base.inputs
    differ = hourly_vs_daily(inputs)
    checks.add(1, "Stage 1: hourly log adds to the daily gateway log, every day, skill and token type", "0",
               str(differ), note="rows that differ")
    n_skills = len({h["skill"] for h in inputs.hourly})
    want = base.window_days * 24 * n_skills
    checks.add(1, "Stage 1: baseline window has 4 full weeks of hourly rows", f"{want:,}", f"{len(inputs.hourly):,}",
               note=f"{base.window_days} days x 24 hours x {n_skills} skills")
    bad = sum(1 for h in inputs.hourly if int(h["cached_input_tokens"]) > int(h["input_tokens"]))
    checks.add(1, "Stage 1: cached input never exceeds input", "0", str(bad))
    month = base.month_cost(base.segs())
    w0, w1 = inputs.window_start, inputs.window_end
    checks.add(1, "Stage 1: January baseline = anomaly agent's January-if-fixed forecast", inputs.control_text,
               f"{month:.2f}", abs(month - inputs.control_usd) < 0.005,
               note=f"volume scale {base.volume:.4f} on the {w0:%b %d}-{w1:%b %d} window")


def stage2_checks(checks, base):
    inputs = base.inputs
    unknown = unknown_skills(inputs, base)
    cheaper = all_routes_cheaper(inputs)
    checks.add(2, "Stage 2: every skill has a policy row; every eval names a known skill and a cheaper same-provider model",
               "0 unknown, all cheaper", f"{len(unknown)} unknown, {'all cheaper' if cheaper else 'not all cheaper'}")
    segs = base.segs()
    pooled = sum(payg_month(base, p, pool_load(base, segs, p)[0]) for p in inputs.commit_sheet)
    other = base.month_cost([s for s in segs if (s["provider"], s["model"]) not in inputs.commit_sheet])
    month = base.month_cost(segs)
    checks.add(2, "Stage 2: pool loads at rate-card weights, priced at the input rate, add back to the baseline",
               money(month), money(pooled + other), abs(pooled + other - month) < 0.01,
               note="input-token-equivalents: cached and output tokens weighted by their price ratio to input")


def stage3_checks(checks, base, opps):
    inputs = base.inputs
    rec = [o for o in opps if o["rec"] in ("do", "pilot")]
    neg = [o for o in opps if o["gate"] and o["stacked"] < 0]
    checks.add(3, "Stage 3: no passing lever raises cost after its overheads (router calls, cache writes)", "0",
               str(len(neg)), note=", ".join(f"{o['lever']} {o['target']}" for o in neg))
    short = [o for o in rec if o["lever"] in ("routing", "trim") and o["margin"] < 0]
    checks.add(3, "Stage 3: nothing recommended misses its quality bar", "0", str(len(short)))
    slow = []
    for o in rec:
        if o["lever"] == "batch":
            sk = inputs.skills[o["target"]]
            turnaround = inputs.options[(sk["provider"], sk["model"])]["batch_turnaround_minutes"]
            if float(inputs.policies[o["target"]]["max_latency_minutes"]) < turnaround:
                slow.append(o["target"])
    checks.add(3, "Stage 3: nothing moved to batch needs results faster than the batch turnaround", "0",
               str(len(slow)))


def stage4_checks(checks, raw, opps, pools):
    rec = [o for o in opps if o["rec"] in ("do", "pilot")]
    stacked = sum(o["stacked"] for o in rec)
    checks.add(4, "Stage 4: the recommendations' stacked savings add to baseline minus optimized cost",
               money(raw["baseline"] - raw["optimized"]), money(stacked),
               abs(stacked - (raw["baseline"] - raw["optimized"])) < 0.01)
    alone = sum(o["standalone"] for o in rec)
    checks.add(4, "Stage 4: standalone savings overstate the stack (overlap is shown, never double counted)",
               "standalone > stacked", f"{money(alone)} > {money(stacked)}", alone > stacked,
               note=f"overlap {money(alone - stacked)}")
    bought = [r for r in pools.values() if r["best_n"] > 0]
    ok = all(r["best_n"] >= r["min_units"] for r in bought)
    checks.add(4, "Stage 4: every unit count respects the provider minimum", "yes", "yes" if ok else "no")
    ok = all(r["utilization"] >= r["breakeven_util"] for r in bought)
    checks.add(4, "Stage 4: every commitment's utilization clears its break-even", "yes", "yes" if ok else "no")
    ok = all(r["downside_saving"] > 0 for r in bought)
    checks.add(4, "Stage 4: every commitment still saves with volume 20% below plan", "yes", "yes" if ok else "no")


def stage5_checks(checks, opps, raw):
    ranked = sorted([o for o in opps if "rank" in o], key=lambda o: o["rank"])
    ok = all(ranked[i]["stacked"] >= ranked[i + 1]["stacked"] for i in range(len(ranked) - 1))
    checks.add(5, "Stage 5: the register is ranked by stacked monthly saving", "yes", "yes" if ok else "no")
    reg_total = sum(o["stacked"] for o in ranked)
    checks.add(5, "Stage 5: VP note total = sum of the ranked register", money(raw["total"]), money(reg_total),
               abs(raw["total"] - reg_total) < 0.005)


def tieout_markdown(checks, month):
    passed, total = checks.count()
    lines = [f"# Data checks, plan for {month}", "", f"{passed} of {total} pass.", "",
             "| Stage | Check | Expected | Got | Pass | Note |", "|---:|---|---|---|---|---|"]
    for r in checks.rows:
        lines.append(f"| {r['stage']} | {r['check']} | {r['expected']} | {r['got']} | {r['pass']} | {r['note']} |")
    return "\n".join(lines) + "\n"
