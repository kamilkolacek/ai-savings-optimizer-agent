# Executive Memo: The AI Savings Plan for January 2027

Jan 1, 2027 · Kamil Kolacek

**To:** Chief Financial Officer, Quillon Software, Inc.
**Cc:** Chief Technology Officer; Head of FinOps
**From:** Kamil Kolacek
**Re:** How much of our AI spend we don't need, where it sits, what can start now and the three decisions that wait on us

*Illustrative memo. Quillon Software, Inc., its teams, models, contract rates and every figure below come from the synthetic sample data in the ai-savings-optimizer-agent repository. Model names are tiers, not real products, and the rates are illustrative. Nothing here is investment or accounting advice.*

Once December's incidents are fixed, our AI run rate for January is $429,760. The AI savings optimizer agent found $92,513 a month of that we don't need to spend, 21.5%, or about $1.11M a year at January volume. $66,628 a month can start now with the skill owners' sign-off. The other $25,886 waits on one quality pilot and two provisioned-throughput purchases that finance decides. The engineering work to get there is about 67 days, $67,000 at a loaded $1,000 a day, which the savings pay back in under a month. The agent has bought nothing and changed nothing.

## January at a glance

| | Monthly | Annual at January volume |
| --- | --- | --- |
| Clean January run rate | $429,760 | |
| Savings, everything recommended | $92,513 (21.5%) | $1,110,160 |
| Can start now (11 changes) | $66,628 | |
| Waits on a pilot or a purchase (3 items) | $25,886 | |
| January cost with every recommendation in place | $337,247 | |
| One-time engineering cost | $67,000 | payback about 0.7 months |

The baseline is the anomaly agent's January forecast once its running incidents are fixed, so the two agents never claim the same dollars. Nothing here assumes those incidents stay open.

## Where the savings come from

| Lever | What it does | Monthly saving | Share |
| --- | --- | --- | --- |
| Routing | Easy requests go to a cheaper model at the same provider, only where they clear the skill's quality bar | $34,442 | 37% |
| Context trimming | Send the model less: fewer retrieved passages, shorter ticket history, only the code that changed | $26,732 | 29% |
| Commitments | Provisioned throughput on the load left after the other levers, monthly term | $12,933 | 14% |
| Prompt caching | Cache the parts of each prompt that repeat | $12,719 | 14% |
| Batch | Run work that can wait a day at the batch discount | $5,687 | 6% |
| **Total** | | **$92,513** | **100%** |

Each lever is measured on what the ones before it left. Counted one by one, the same 14 items add to $96,568, so the plan leaves out $4,055 that a simple sum would have counted twice. Most of the plan is sending the models less work, not buying capacity.

## The top recommendations

| # | Change | Team | Monthly saving | Quality vs bar | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Retrieve 6 passages instead of 8 on answer-gen | Knowledge Search | $15,164 | 96.2% vs 95% | Do now |
| 2 | Route simple reply drafts to BR-SMALL | Support Copilot | $12,952 | 93.8% vs 93% | Pilot first |
| 3 | Route simple and medium call notes to AZ-MINI | Sales Assistant | $10,810 | 91.5% vs 90% | Do now |
| 4 | Cache more of answer-gen's fixed prompt (51% cached today) | Knowledge Search | $10,782 | no change | Do now |
| 5 | Route simple call summaries to VX-FLASH | Voice Insights | $10,680 | 95.0% vs 92% | Do now |
| 6 | 21 provisioned-throughput units on BR-LARGE, monthly term | Finance | $10,283 | no change | Purchase to decide |
| 7 | Keep the last 6 ticket messages, not the whole thread, on reply-draft | Support Copilot | $8,304 | 94.5% vs 93% | Do now |

Seven more items add $13,540 a month: batch for the nightly test suite, the re-index and offline evals, trimming code review and case summaries, caching case summaries, and 7 VX-FLASH units. The full ranked list, with payback and approver for each, is in the register.

## By team

| Team | January run rate | Savings | Share of its spend |
| --- | --- | --- | --- |
| Knowledge Search | $153,635 | $27,351 | 17.8% |
| Support Copilot | $142,514 | $23,957 | 16.8% |
| Voice Insights | $73,376 | $10,680 | 14.6% |
| Ticket Triage | $20,035 | none of its own | |
| Developer Productivity | $19,317 | $5,705 | 29.5% |
| Sales Assistant | $18,728 | $10,810 | 57.7% |
| Data Science | $2,155 | $1,077 | 50.0% |
| Commitments (pool-wide) | | $12,933 | |
| **Total** | **$429,760** | **$92,513** | **21.5%** |

Ticket Triage already runs on the small VX-FLASH model and caches almost all it can, so it has no change of its own. It gains from the VX-FLASH commitment, which is counted on its own line.

## What we are choosing not to do

Leaving things out is half the value of the plan:

- **A VX-PRO commitment.** Dividing the month's load by a unit's capacity says 26 units would save $24,011 a month. VX-PRO runs in US business hours, so hour by hour the units would sit idle every night and weekend, and no unit count beats pay-as-you-go. The same shortcut would have bought 37 BR-LARGE units claiming $74,040; the hour-by-hour answer is 21.
- **Cheaper models that miss the bar.** Routing answer-gen, code review or test generation to a smaller model fails each skill owner's quality bar on every kind of request, so none is recommended.
- **Batch for work people wait on.** Call notes are needed within 30 minutes and call summaries within an hour, so neither can wait a day for the batch discount.
- **Small items.** Six items pass their gates but save too little once stacked, or pay back too slowly, and are deferred with their reasons. Twelve are rejected.

## Decisions needed

1. **Skill owners, this month.** Ask the Knowledge Search, Sales Assistant, Voice Insights, Support Copilot, Developer Productivity and Data Science engineering managers to schedule the 11 do-now changes, each with its quality sign-off where the register asks for one. Together they are $66,628 a month.
2. **The reply-draft pilot.** Agree that Support Copilot runs simple reply drafts on BR-SMALL for 10% of traffic for 14 days, and keeps the change only if quality stays at or above the 93% bar. It clears the bar by under a point, which is why it is a pilot. Worth $12,952 a month.
3. **The BR-LARGE purchase.** Finance and provider management decide on 21 units on the monthly term: $98,431 a month fixed against $247,466 on pay-as-you-go for that pool, a net $10,283 a month saved, 77% used against a 70% break-even, and still $7,564 a month saved if volume comes in 20% lower. The 1-year term (33 units, $29,795 a month) is the step after a quarter of steady use, not part of this plan.
4. **The VX-FLASH purchase.** The same decision for 7 units on VX-FLASH, $2,651 a month, 74% used against a 60% break-even.
5. **Thresholds.** Confirm the thresholds the Head of FinOps signs off: $500 a month for a change and $2,000 for a purchase, a 3-month payback at $1,000 an engineering day, a 1-point quality margin before a change skips the pilot, and the 20% lower-volume test for every purchase.

## How this was produced

The open-source AI savings optimizer agent read four weeks of the LLM gateway's hourly log (Oct 26 to Nov 22, 2026), the three providers' rate cards and provisioned-throughput price sheets, each skill's quality bar and eval results, and its latency needs. It priced the window at contract rates, scaled it to the January run rate, sized five levers for every skill, stacked them so nothing is counted twice and sized commitments hour by hour. Python did every calculation, and 16 of 16 data checks pass. Claude Code drafted the decision briefs and the commentary from Python's figures only, and a checker fails any figure that is not in the run. The agent changed no route, prompt, cache setting, batch job or quota, and bought nothing. Every figure comes from a fresh run on the sample data, which matches the saved sample in `examples/sample-run/` file for file and the repo's answer keys line for line.
