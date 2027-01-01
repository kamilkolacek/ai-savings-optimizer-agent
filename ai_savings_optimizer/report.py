"""Stage 5b: the VP figures, the decision memos and the VP note.

Python writes every figure. Claude drafts the decision briefs (from each memo) and the VP
commentary (from the note's figures) through /recommend, figures.py checks every number in them,
and the note shows the commentary only once an analyst has signed it off with "Approved by:".

A commitment is a purchase. The agent drafts the purchase request and stops there: finance and
provider management decide, and nothing is bought, reserved or signed.
"""
from . import config as C
from .data import month_name
from .figures import unmatched_figures

LABEL = {"do": "Do now", "pilot": "Pilot", "defer": "Deferred", "reject": "Rejected"}
LEVER_NAME = {"routing": "Routing", "trim": "Trim", "caching": "Caching", "batch": "Batch", "commitment": "Commitment"}


def vp_figures(base, opps):
    """The headline figures, as (label, value) pairs, and a dict of the raw numbers."""
    baseline = base.month_cost(base.segs())
    rec = [o for o in opps if o["rec"] in ("do", "pilot")]
    total = sum(o["stacked"] for o in rec)
    do_now = sum(o["stacked"] for o in rec if o["rec"] == "do")
    raw = {"baseline": baseline, "optimized": baseline - total, "total": total, "share": total / baseline,
           "annual": total * 12, "do_now": do_now, "pilots": total - do_now, "recommended": len(rec),
           "deferred": sum(1 for o in opps if o["rec"] == "defer"),
           "rejected": sum(1 for o in opps if o["rec"] == "reject"),
           "one_time": sum(o["one_time"] for o in rec), "standalone": sum(o["standalone"] for o in rec)}
    figures = [
        ("January baseline (clean run rate)", f"{raw['baseline']:.2f}"),
        ("Optimized January cost, every recommendation in place", f"{raw['optimized']:.2f}"),
        ("Monthly saving, all recommendations", f"{raw['total']:.2f}"),
        ("Share of baseline", f"{raw['share']:.4f}"),
        ("Annual saving at January volume", f"{raw['annual']:.2f}"),
        ("Monthly saving, do-now items only", f"{raw['do_now']:.2f}"),
        ("Monthly saving, pilots (including the commitment purchase)", f"{raw['pilots']:.2f}"),
        ("Opportunities recommended", str(raw["recommended"])),
        ("Opportunities deferred", str(raw["deferred"])),
        ("Opportunities rejected", str(raw["rejected"])),
        ("One-time engineering cost of the recommendations", f"{raw['one_time']:.2f}"),
        ("Standalone sum of the recommendations (overstated)", f"{raw['standalone']:.2f}"),
    ]
    return figures, raw


def memo_name(o):
    return f"{o['rank']:02d}-{o['lever']}-{o['target'].replace('/', '-')}.md"


def memo_markdown(base, o):
    """One decision memo per pilot: what is proposed, the figures, and who decides."""
    title = f"{LEVER_NAME[o['lever']]} on {o['target']}"
    lines = [f"# Decision memo: {title}", "",
             f"- **Rank in the register:** {o['rank']} of the recommendations",
             f"- **Verdict:** pilot",
             f"- **Decided by:** {C.APPROVER[o['lever']]}",
             f"- **Monthly saving at its place in the stack:** ${o['stacked']:,.2f} (${o['stacked'] * 12:,.2f} a year)",
             f"- **Monthly saving alone, before the levers ahead of it:** ${o['standalone']:,.2f}",
             f"- **Engineering days:** {o['days']}, one-time cost ${o['one_time']:,.0f}, payback {o['payback']:.2f} months",
             ""]
    if o["lever"] == "commitment":
        r = o["pool"]
        lines += [
            "## Purchase request (draft)", "",
            f"Provisioned throughput on {r['pool']}, sized hour by hour on the load left after the workload levers.",
            "",
            "| | Monthly term (recommended) | 1-year term (shown, not counted) |",
            "|---|---:|---:|",
            f"| Units | {r['best_n']} | {r['year_n']} |",
            f"| Monthly saving against pay-as-you-go | ${r['saving']:,.2f} | ${r['year_saving']:,.2f} |",
            f"| Utilization | {r['utilization']:.1%} | {r['year_utilization']:.1%} |",
            "",
            f"- **Pay-as-you-go cost of the pool now:** ${r['payg_month']:,.2f} a month",
            f"- **Fixed cost of {r['best_n']} units:** ${r['monthly_fixed']:,.2f} a month at ${r['price']:.3f} a unit-hour",
            f"- **Break-even utilization:** {r['breakeven_util']:.1%}, against {r['utilization']:.1%} expected",
            f"- **If volume comes in 20% lower:** still saves ${r['downside_saving']:,.2f} a month",
            f"- **Provider minimum:** {r['min_units']} unit{'s' if r['min_units'] > 1 else ''}; "
            f"the busiest hour would need {r['peak_units']:.1f}",
            f"- **What the monthly-average shortcut would buy:** {r['naive_n']} units, claiming ${r['naive_saving']:,.2f} a month",
            "",
            "Start on the monthly term. The 1-year term is the step after a quarter of steady use.",
            "",
            "## Who decides",
            "",
            "This is a draft purchase request. The agent has not bought, reserved or signed anything.",
            "Finance and provider management decide whether to buy, and the engineering owner of the pool",
            "confirms the load. Nothing happens until they do.",
        ]
    else:
        share = f"{C.AB_TEST_SHARE:.0%}"
        lines += [
            "## Pilot plan (draft)", "",
            f"- **Change:** {o['reason']}",
            f"- **Quality margin:** {o['margin'] * 100:.1f} points over the skill owner's bar of "
            f"{base.inputs.quality_bar(o['target']):.0%}",
            f"- **A/B test:** {share} of {o['target']} traffic for {C.AB_TEST_DAYS} days, on the same eval the bar comes from",
            f"- **Go if:** the pass rate on the test traffic stays at or above {base.inputs.quality_bar(o['target']):.0%}",
            f"- **Stop if:** it falls below the bar on any day; all traffic goes back to "
            f"{base.inputs.skills[o['target']]['model']}",
            "",
            "## Who decides",
            "",
            f"The skill owner ({base.inputs.skills[o['target']]['owner']}) and quality sign-off decide whether to run "
            "the test and whether to keep the change. The agent changes no route, prompt or setting.",
        ]
    return "\n".join(lines) + "\n"


def vp_note_markdown(base, raw, opps, waterfall, pools, commentary=None):
    """The one-page note for a VP."""
    M = month_name(base.month)
    rec = sorted([o for o in opps if o["rec"] in ("do", "pilot")], key=lambda o: o["rank"])
    top = rec[0]
    buys = [o for o in rec if o["lever"] == "commitment"]
    lines = [
        f"# AI savings plan, {M}",
        "",
        f"The plan saves **${raw['total']:,.2f} a month** ({raw['share']:.1%}) of the ${raw['baseline']:,.2f} "
        f"clean run rate, ${raw['annual']:,.2f} a year at {M.split()[0]} volume. **${raw['do_now']:,.2f}** can start now; "
        f"**${raw['pilots']:,.2f}** waits on a pilot or a purchase decision. {raw['recommended']} opportunities are "
        f"recommended, {raw['deferred']} deferred and {raw['rejected']} rejected.",
        "",
        f"The biggest single item is {LEVER_NAME[top['lever']].lower()} on {top['target']}: {top['reason']}, "
        f"${top['stacked']:,.2f} a month.",
        "",
        "## Where the savings come from",
        "",
        "| Step | Monthly cost |",
        "|---|---:|",
    ]
    lines += [f"| {step} | ${cost:,.2f} |" for step, cost in waterfall]
    lines += [
        "",
        f"Each lever is measured on what the ones before it left. Counted alone, the same items would add to "
        f"${raw['standalone']:,.2f}, so ${raw['standalone'] - raw['total']:,.2f} of overlap is left out.",
        "",
        "## Recommendations",
        "",
        "| Rank | Lever | Target | Verdict | Monthly saving | Payback (months) | Decided by |",
        "|---:|---|---|---|---:|---:|---|",
    ]
    lines += [f"| {o['rank']} | {LEVER_NAME[o['lever']]} | {o['target']} | {LABEL[o['rec']]} | ${o['stacked']:,.2f} | "
              f"{o['payback']:.2f} | {C.APPROVER[o['lever']]} |" for o in rec]
    lines += [
        "",
        "## Purchases to decide",
        "",
        "| Pool | Pay-as-you-go a month | Units (monthly term) | Saving | If volume is 20% lower | 1-year term |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for o in buys:
        r = o["pool"]
        lines.append(f"| {r['pool']} | ${r['payg_month']:,.2f} | {r['best_n']}, {r['utilization']:.1%} used | "
                     f"${r['saving']:,.2f} | ${r['downside_saving']:,.2f} | {r['year_n']} units, ${r['year_saving']:,.2f} |")
    upside = sum(o["pool"]["year_saving"] - o["pool"]["saving"] for o in buys)
    lines += [
        "",
        f"The agent buys nothing. Each purchase is a drafted request for finance and provider management, on the "
        f"monthly term. The 1-year term would add ${upside:,.2f} a month and is not counted in the plan.",
        "",
        "## Left out, with the reason",
        "",
    ]
    for o in sorted([o for o in opps if o["rec"] in ("defer", "reject")],
                    key=lambda o: (o["rec"] != "defer", C.LEVER_ORDER.index(o["lever"]), o["target"])):
        what = (f"deferred, ${o['stacked']:,.2f} a month once stacked" if o["rec"] == "defer" else "rejected")
        lines.append(f"- {LEVER_NAME[o['lever']]} on {o['target']}: {what}. {o['reason'][0].upper()}{o['reason'][1:]}.")
    lines += ["", "## Decisions needed", ""]
    for o in rec:
        if o["rec"] == "pilot":
            lines.append(f"- {LEVER_NAME[o['lever']]} on {o['target']} (${o['stacked']:,.2f} a month): "
                         f"{C.APPROVER[o['lever']]}; memo in memos/{memo_name(o)}")
    lines += ["", "## Commentary", ""]
    if commentary:
        lines.append(commentary.strip())
    else:
        lines.append("Commentary waiting for analyst review. Run /recommend in Claude Code, check it with "
                     "check-vp-note, add a name after \"Approved by:\" and rerun with --commentary.")
    lines += ["", "---", "", "Every figure above comes from the register. All data is synthetic, and the rates are "
              "illustrative. The agent only drafts: it changes no route, prompt, cache, batch job or quota, and "
              "buys nothing."]
    return "\n".join(lines) + "\n"


def check_commentary(commentary_text, note_figures_text):
    """Problems with Claude's VP commentary, or [] if it is clean and signed off."""
    problems = [f"figure not in the VP note: {x}" for x in unmatched_figures(commentary_text, note_figures_text)]
    if not any(line.lower().startswith("approved by:") and line.split(":", 1)[1].strip()
               for line in commentary_text.splitlines()):
        problems.append("no \"Approved by:\" line with a name")
    return problems


def check_brief(brief_text, memo_text):
    """Problems with Claude's decision brief for one memo, or [] if it is clean."""
    problems = [f"figure not in the memo: {x}" for x in unmatched_figures(brief_text, memo_text)]
    if not any(line.lower().startswith("decision by:") for line in brief_text.splitlines()):
        problems.append("no \"Decision by:\" line for the approver")
    buying = "purchase request" in memo_text.lower()
    if buying and "not bought" not in brief_text.lower() and "nothing has been bought" not in brief_text.lower():
        problems.append("a purchase brief must say nothing has been bought")
    return problems
