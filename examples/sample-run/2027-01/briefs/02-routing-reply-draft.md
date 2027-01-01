# Pilot: route the simplest reply-draft requests to BR-SMALL

**Decided by:** skill owner + quality sign-off (Engineering manager, Support Copilot)

**Saving:** $12,952.33 a month ($155,427.99 a year) at its place in the plan. It takes 15 engineering
days, a one-time cost of $15,000, and pays back in 1.16 months.

**The change:** simple requests to BR-SMALL. The cheaper model clears the 93% quality bar on simple
requests, but only by 0.8 points, which is too close to switch all at once.

**The test:** 10% of reply-draft traffic for 14 days, scored on the same eval the bar comes from.
- Go if the pass rate on the test traffic stays at or above 93%.
- Stop if it falls below the bar on any day, and send all traffic back to BR-LARGE.

The agent has changed no route, prompt or setting. Nothing starts until the skill owner and quality
sign-off say so.

Decision by:
