# Decision memo: Commitment on gcp_vertex/VX-FLASH

- **Rank in the register:** 9 of the recommendations
- **Verdict:** pilot
- **Decided by:** finance + provider management (purchase)
- **Monthly saving at its place in the stack:** $2,650.70 ($31,808.42 a year)
- **Monthly saving alone, before the levers ahead of it:** $2,715.03
- **Engineering days:** 2, one-time cost $2,000, payback 0.75 months

## Purchase request (draft)

Provisioned throughput on gcp_vertex/VX-FLASH, sized hour by hour on the load left after the workload levers.

| | Monthly term (recommended) | 1-year term (shown, not counted) |
|---|---:|---:|
| Units | 7 | 7 |
| Monthly saving against pay-as-you-go | $2,650.70 | $4,338.09 |
| Utilization | 74.1% | 74.1% |

- **Pay-as-you-go cost of the pool now:** $23,901.23 a month
- **Fixed cost of 7 units:** $11,249.28 a month at $2.160 a unit-hour
- **Break-even utilization:** 60.0%, against 74.1% expected
- **If volume comes in 20% lower:** still saves $1,559.07 a month
- **Provider minimum:** 1 unit; the busiest hour would need 25.1
- **What the monthly-average shortcut would buy:** 9 units, claiming $9,437.87 a month

Start on the monthly term. The 1-year term is the step after a quarter of steady use.

## Who decides

This is a draft purchase request. The agent has not bought, reserved or signed anything.
Finance and provider management decide whether to buy, and the engineering owner of the pool
confirms the load. Nothing happens until they do.
