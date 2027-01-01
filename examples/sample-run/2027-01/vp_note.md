# AI savings plan, January 2027

The plan saves **$92,513.32 a month** (21.5%) of the $429,759.94 clean run rate, $1,110,159.87 a year at January volume. **$66,627.62** can start now; **$25,885.70** waits on a pilot or a purchase decision. 14 opportunities are recommended, 6 deferred and 12 rejected.

The biggest single item is trim on answer-gen: retrieve 6 passages instead of 8, $15,163.51 a month.

## Where the savings come from

| Step | Monthly cost |
|---|---:|
| January baseline (clean run rate) | $429,759.94 |
| after routing | $395,318.13 |
| after trim | $368,586.62 |
| after caching | $355,867.30 |
| after batch | $350,179.98 |
| after commitments (monthly term) | $337,246.62 |

Each lever is measured on what the ones before it left. Counted alone, the same items would add to $96,568.34, so $4,055.02 of overlap is left out.

## Recommendations

| Rank | Lever | Target | Verdict | Monthly saving | Payback (months) | Decided by |
|---:|---|---|---|---:|---:|---|
| 1 | Trim | answer-gen | Do now | $15,163.51 | 0.33 | skill owner + quality sign-off |
| 2 | Routing | reply-draft | Pilot | $12,952.33 | 1.16 | skill owner + quality sign-off |
| 3 | Routing | call-notes | Do now | $10,809.80 | 0.74 | skill owner + quality sign-off |
| 4 | Caching | answer-gen | Do now | $10,781.70 | 0.28 | skill owner |
| 5 | Routing | call-summary | Do now | $10,679.68 | 1.12 | skill owner + quality sign-off |
| 6 | Commitment | aws_bedrock/BR-LARGE | Pilot | $10,282.66 | 0.19 | finance + provider management (purchase) |
| 7 | Trim | reply-draft | Do now | $8,303.88 | 0.36 | skill owner + quality sign-off |
| 8 | Batch | test-gen | Do now | $3,204.19 | 1.25 | skill owner |
| 9 | Commitment | gcp_vertex/VX-FLASH | Pilot | $2,650.70 | 0.75 | finance + provider management (purchase) |
| 10 | Trim | code-review-bot | Do now | $2,501.07 | 1.60 | skill owner + quality sign-off |
| 11 | Caching | case-summary | Do now | $1,937.61 | 1.03 | skill owner |
| 12 | Batch | embed-index | Do now | $1,405.64 | 2.13 | skill owner |
| 13 | Batch | eval-runs | Do now | $1,077.49 | 1.86 | skill owner |
| 14 | Trim | case-summary | Do now | $763.06 | 2.62 | skill owner + quality sign-off |

## Purchases to decide

| Pool | Pay-as-you-go a month | Units (monthly term) | Saving | If volume is 20% lower | 1-year term |
|---|---:|---:|---:|---:|---|
| aws_bedrock/BR-LARGE | $247,466.45 | 21, 77.3% used | $10,282.66 | $7,564.29 | 33 units, $29,795.46 |
| gcp_vertex/VX-FLASH | $23,901.23 | 7, 74.1% used | $2,650.70 | $1,559.07 | 7 units, $4,338.09 |

The agent buys nothing. Each purchase is a drafted request for finance and provider management, on the monthly term. The 1-year term would add $21,200.19 a month and is not counted in the plan.

## Left out, with the reason

- Trim on call-notes: deferred, $932.22 a month once stacked. Cap CRM history at the 3 most recent calls.
- Caching on call-notes: deferred, $651.46 a month once stacked. Caches 21% of the achievable static prefix.
- Caching on call-summary: deferred, $202.36 a month once stacked. Caches 92% of the achievable static prefix.
- Caching on email-draft: deferred, $11.93 a month once stacked. Caches 89% of the achievable static prefix.
- Caching on test-gen: deferred, $306.29 a month once stacked. Caches 54% of the achievable static prefix.
- Commitment on aws_bedrock/BR-SMALL: deferred, $791.54 a month once stacked. 2 units, 78% used (break-even 60%); 1-year term: 3 units save 1,360.45.
- Routing on answer-gen: rejected. BR-SMALL misses the 95% bar on every bucket (best 93.0%).
- Routing on code-review-bot: rejected. BR-SMALL misses the 90% bar on every bucket (best 86.0%).
- Routing on test-gen: rejected. AZ-MINI misses the 85% bar on every bucket (best 84.0%).
- Trim on call-summary: rejected. Drop filler words and silences from transcripts: 89.0% against a 92% bar.
- Caching on classify: rejected. Caches 99% of the achievable static prefix.
- Caching on code-review-bot: rejected. Caches 96% of the achievable static prefix.
- Caching on reply-draft: rejected. Caches 97% of the achievable static prefix.
- Caching on route: rejected. Caches 98% of the achievable static prefix.
- Batch on call-notes: rejected. Needs results within 30 min; batch turnaround 1440 min.
- Batch on call-summary: rejected. Needs results within 60 min; batch turnaround 1440 min.
- Commitment on azure_openai/AZ-LARGE: rejected. Monthly average says 5 units saving 2,312.15; hour by hour no unit count beats pay-as-you-go (minimum 5 units).
- Commitment on gcp_vertex/VX-PRO: rejected. Monthly average says 26 units saving 24,011.34; hour by hour no unit count beats pay-as-you-go (minimum 1 unit).

## Decisions needed

- Routing on reply-draft ($12,952.33 a month): skill owner + quality sign-off; memo in memos/02-routing-reply-draft.md
- Commitment on aws_bedrock/BR-LARGE ($10,282.66 a month): finance + provider management (purchase); memo in memos/06-commitment-aws_bedrock-BR-LARGE.md
- Commitment on gcp_vertex/VX-FLASH ($2,650.70 a month): finance + provider management (purchase); memo in memos/09-commitment-gcp_vertex-VX-FLASH.md

## Commentary

The plan saves $92,513.32 a month, 21.5% of the $429,759.94 clean January run rate, or about $1.11M a
year. $66,627.62 of it can start now; the other $25,885.70 waits on one A/B pilot and two purchase
decisions.

Most of it comes from sending the models less work. Retrieving 6 passages instead of 8 on answer-gen
saves $15,163.51 a month on its own, and routing the easy requests on reply-draft, call-notes and
call-summary to cheaper models at the same provider saves $10.7K to $13.0K a month each. Every item is
measured after the ones ahead of it, so the total leaves out $4,055.02 of overlap that a simple sum
would have counted twice.

Three decisions are open. The reply-draft routing clears its quality bar by under a point, so it runs
on a slice of traffic first. The two purchases, 21 units of BR-LARGE and 7 of VX-FLASH on the monthly
term, are requests for finance and provider management: the BR-LARGE units still save $7,564.29 a month
if volume comes in 20% lower. The agent has bought nothing.

What we left out matters as much. The monthly-average shortcut would have bought VX-PRO units that
claim $24,011.34 a month but sit idle outside business hours, and routing answer-gen to BR-SMALL
would have missed its 95% quality bar. 6 smaller items are deferred and 12 are rejected, each with
its reason in the register.

Approved by: Sample analyst (synthetic sign-off for the demo)

---

Every figure above comes from the register. All data is synthetic, and the rates are illustrative. The agent only drafts: it changes no route, prompt, cache, batch job or quota, and buys nothing.
