"""Stage 5a: the ranked register.

Every opportunity the agent screened, with its verdict and reason: the recommendations ranked by
the saving each adds at its place in the stack, then the deferred and rejected ones. The rejected
traps stay in on purpose: they show what a shallow analysis would have recommended and why not.
"""
from . import config as C

VERDICT_ORDER = ["do", "pilot", "defer", "reject"]
REGISTER_COLUMNS = ["rank", "lever", "target", "recommendation", "stacked_monthly_saving_usd",
                    "standalone_monthly_saving_usd", "annual_saving_usd", "quality_margin_pts", "engineering_days",
                    "one_time_cost_usd", "payback_months", "approver", "why"]


def rank(opps):
    """Number the recommendations 1, 2, 3... by stacked monthly saving, largest first."""
    recommended = sorted([o for o in opps if o["rec"] in ("do", "pilot")], key=lambda o: -o["stacked"])
    for i, o in enumerate(recommended, 1):
        o["rank"] = i
    return recommended


def register_rows(opps):
    shown = [o for o in opps if o["rec"] != "not a candidate"]
    shown.sort(key=lambda o: (o.get("rank", 999), VERDICT_ORDER.index(o["rec"]), C.LEVER_ORDER.index(o["lever"]),
                              -o["standalone"]))
    rows = []
    for o in shown:
        recommended = o["rec"] in ("do", "pilot")
        rows.append({"rank": o.get("rank", ""), "lever": o["lever"], "target": o["target"],
                     "recommendation": o["rec"], "stacked_monthly_saving_usd": f"{o['stacked']:.2f}",
                     "standalone_monthly_saving_usd": f"{o['standalone']:.2f}",
                     "annual_saving_usd": f"{o['stacked'] * 12:.2f}" if recommended else "",
                     "quality_margin_pts": f"{o['margin'] * 100:.1f}" if o["margin"] is not None else "",
                     "engineering_days": o["days"], "one_time_cost_usd": f"{o['one_time']:.0f}",
                     "payback_months": f"{o['payback']:.2f}" if o["payback"] is not None else "",
                     "approver": C.APPROVER[o["lever"]], "why": o["reason"]})
    return rows
