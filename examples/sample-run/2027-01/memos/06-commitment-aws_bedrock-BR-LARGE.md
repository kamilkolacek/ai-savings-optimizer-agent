# Decision memo: Commitment on aws_bedrock/BR-LARGE

- **Rank in the register:** 6 of the recommendations
- **Verdict:** pilot
- **Decided by:** finance + provider management (purchase)
- **Monthly saving at its place in the stack:** $10,282.66 ($123,391.97 a year)
- **Monthly saving alone, before the levers ahead of it:** $12,409.22
- **Engineering days:** 2, one-time cost $2,000, payback 0.19 months

## Purchase request (draft)

Provisioned throughput on aws_bedrock/BR-LARGE, sized hour by hour on the load left after the workload levers.

| | Monthly term (recommended) | 1-year term (shown, not counted) |
|---|---:|---:|
| Units | 21 | 33 |
| Monthly saving against pay-as-you-go | $10,282.66 | $29,795.46 |
| Utilization | 77.3% | 73.0% |

- **Pay-as-you-go cost of the pool now:** $247,466.45 a month
- **Fixed cost of 21 units:** $98,431.20 a month at $6.300 a unit-hour
- **Break-even utilization:** 70.0%, against 77.3% expected
- **If volume comes in 20% lower:** still saves $7,564.29 a month
- **Provider minimum:** 1 unit; the busiest hour would need 103.0
- **What the monthly-average shortcut would buy:** 37 units, claiming $74,040.05 a month

Start on the monthly term. The 1-year term is the step after a quarter of steady use.

## Who decides

This is a draft purchase request. The agent has not bought, reserved or signed anything.
Finance and provider management decide whether to buy, and the engineering owner of the pool
confirms the load. Nothing happens until they do.
