# Decision memo: Routing on reply-draft

- **Rank in the register:** 2 of the recommendations
- **Verdict:** pilot
- **Decided by:** skill owner + quality sign-off
- **Monthly saving at its place in the stack:** $12,952.33 ($155,427.99 a year)
- **Monthly saving alone, before the levers ahead of it:** $12,952.33
- **Engineering days:** 15, one-time cost $15,000, payback 1.16 months

## Pilot plan (draft)

- **Change:** simple requests to BR-SMALL
- **Quality margin:** 0.8 points over the skill owner's bar of 93%
- **A/B test:** 10% of reply-draft traffic for 14 days, on the same eval the bar comes from
- **Go if:** the pass rate on the test traffic stays at or above 93%
- **Stop if:** it falls below the bar on any day; all traffic goes back to BR-LARGE

## Who decides

The skill owner (Engineering manager, Support Copilot) and quality sign-off decide whether to run the test and whether to keep the change. The agent changes no route, prompt or setting.
