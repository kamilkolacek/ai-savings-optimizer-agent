"""Every threshold the agent uses, in one place.

A FinOps analyst reviews and signs off this file. The agent never changes it or tunes
itself. Change a number here and rerun; the tests show what moved.
"""

# ---- The month being planned
# baseline_control.csv holds the anomaly agent's forecast for this month once its running issues
# are fixed. The optimizer sizes savings against that figure, so the two agents never claim the
# same dollars.
PLAN_MONTH = "2027-01"

# ---- Decision rules for each opportunity
MIN_MONTHLY_SAVING = 500.0      # a change that saves less than $500 a month is deferred
MIN_COMMIT_SAVING = 2000.0      # a purchase has contract and monitoring overhead, so its bar is $2,000
MAX_PAYBACK_MONTHS = 3.0        # engineering cost must pay back within 3 months
LOADED_DAY_USD = 1000.0         # loaded cost of one engineering day, for the payback
DO_NOW_MARGIN = 0.010           # a routing or trim change that clears its quality bar by under
                                # 1 point goes to an A/B pilot first, not straight to "do now"

# ---- Levers
CACHE_CEILING = 0.95            # a skill already caching 95% of what it could is at its ceiling
INTERACTIVE_MINUTES = 10        # a skill that needs an answer this fast isn't even screened for batch

# ---- Provisioned throughput (commitments)
# A unit count is kept only if it still saves money when volume comes in 20% below plan.
DOWNSIDE_VOLUME = 0.80
# The term the agent recommends. The 1-year term is always shown beside it, never counted.
RECOMMENDED_TERM = "monthly"

# ---- The order the levers are applied in
# Workload levers first, because they shrink the load a commitment has to cover. Each is measured
# on what the ones before it left, so no dollar is counted twice.
LEVER_ORDER = ["routing", "trim", "caching", "batch", "commitment"]

# ---- Who approves each kind of change (shown in the register)
APPROVER = {
    "routing": "skill owner + quality sign-off",
    "trim": "skill owner + quality sign-off",
    "caching": "skill owner",
    "batch": "skill owner",
    "commitment": "finance + provider management (purchase)",
}

# ---- Pilots
AB_TEST_SHARE = 0.10            # a routing or trim pilot runs on 10% of the skill's traffic first
AB_TEST_DAYS = 14               # ...for two weeks, before the skill owner decides
