# Controls and Risk Memo: AI Savings Optimizer Agent

Jan 1, 2027 · Kamil Kolacek

**To:** [Client Name] CFO, Head of FinOps, Controller, Procurement, Cloud Platform Lead and Internal Audit
**From:** Kamil Kolacek
**Re:** Control design of the AI savings optimizer agent ahead of a pilot

*This memo assesses control design only, on synthetic sample data for the fictional Quillon Software, Inc. It is not an audit opinion, a model validation, a procurement recommendation or accounting advice.*

The AI savings optimizer agent is a planning tool for FinOps. For a plan month it reads four weeks of the LLM gateway's hourly log, each provider's rate card and provisioned-throughput price sheet, each skill's quality bar, eval results, latency need and prompt structure, and a control figure for the month. It prices the window at contract rates, scales it to the control figure, sizes routing, context trimming, prompt caching, batch and provisioned throughput for every skill, stacks them so no dollar is counted twice, sorts each opportunity into do now, pilot, defer or reject on thresholds a person signed off, and drafts a ranked register, a decision memo per pilot and the figures for a VP note. It reads files and writes files. It cannot change a route, prompt, cache setting, batch job, quota or provider setting, and it cannot buy, reserve or sign anything. Every commitment it sizes is a drafted purchase request for finance and provider management to decide. The main residual risks are savings estimated from eval results and a four-week window rather than measured after the change, thresholds tuned on synthetic data, purchase decisions that are not recorded in the agent, approvals that record a typed name rather than a verified login, and memo and VP figures sent to an AI model in the step Claude performs.

## Where the agent sits in the planning cycle

| Step | Who | What happens | Stops the cycle if |
| --- | --- | --- | --- |
| 1. Baseline | Python | Loads 8,064 hourly rows (28 days x 24 hours x 12 skills), ties them to the daily gateway log, prices them at contract rates and scales every skill by one factor so the window equals the month's control figure; 4 checks | Any check fails. The analyst looks before trusting the rest |
| 2. Workload profile | Python | Token mix, static prompt prefix against what is cached today, latency class and quality bar per skill; every model pool's load for every hour in input-token equivalents; 2 checks | Pool loads don't price back to the baseline |
| 3. Levers | Python | Routing, trimming, caching and batch for every skill, each alone, with its gate and quality margin; 3 checks | A passing lever raises cost, misses its bar or needs results faster than batch allows |
| 4. Stack and commit | Python | Passing levers applied in a fixed order, each on what the ones before left; provisioned throughput sized hour by hour on what is left, on both terms, with the 20% lower-volume test; 5 checks | The stack doesn't tie to the savings walk, or a unit count misses its minimum, break-even or downside test |
| 5. Register and memos | Python | Ranked register with approver and payback, a decision memo per pilot and purchase, VP figures; 2 checks | The ranking or the VP total doesn't tie |
| 6. Briefs and commentary | Claude Code, `/recommend`, then `check-briefs` and `check-vp-note` | One brief per memo and the VP commentary, from Python's figures only | A figure fails a check, a brief lacks a `Decision by:` line, or a purchase brief doesn't say nothing was bought |
| 7. Quality review | Skill owners | Confirm each bar and eval result behind a routing or trim change | A bar or eval the owner doesn't recognise |
| 8. Decide | Skill owners, quality sign-off, finance and provider management | Each approver decides their items; pilots run as an A/B test first | The agent never makes a change or a purchase |
| 9. Share | FinOps analyst | Signs off the commentary and shares `vp_note.md` | No name after `Approved by:` |

## Control matrix

| Objective | Risk | Control in the agent | Control the client adds | Evidence |
| --- | --- | --- | --- | --- |
| Complete and accurate inputs | The hourly log is partial, or tokens are read wrong | Hourly log tied to the daily log for every day, skill and token type; 4 full weeks required; cached input never above input | FinOps confirms the gateway export and the window before the run | `tieout.md` |
| One baseline for both agents | Savings are claimed on dollars the anomaly work already recovers | Baseline scaled to one control figure, the anomaly agent's January forecast once its running incidents are fixed | The Head of FinOps approves the control figure each month | `baseline_control.csv`, `tieout.md` |
| Correct arithmetic | A lever, the stack or a commitment is sized wrong | Tested standard-library Python; register, savings walk, commitments and VP figures identical to answer keys built by a separate script; 62 tests | Run the tests on every code change before it reaches `main` | Test results |
| No double counting | Savings that overlap are added together | Levers stacked in a fixed order; the standalone sum is shown beside the stacked total and a check requires it to be larger | The analyst reads the overlap line in the VP note | `waterfall.csv`, `vp_note.md` |
| Quality protected | A cheaper model or shorter prompt makes answers worse | Every routing and trim change must clear the skill owner's eval bar; a margin under 1 point goes to a pilot; a check fails anything recommended below its bar | Skill owners own the bars and the evals; a 10% A/B test for 14 days before any pilot is kept | `levers_standalone.csv`, memos |
| Customers not kept waiting | Interactive work is moved to a 24-hour batch | Batch only where the skill's latency need allows the turnaround; a check fails anything else | Skill owners confirm latency needs | `profile.csv`, `tieout.md` |
| Commitments sized on real load | Capacity is bought on monthly averages and sits idle | Provisioned throughput sized hour by hour on the load left after the other levers; kept only if it clears break-even and still saves at 20% lower volume; the monthly-average answer shown beside it | Finance and provider management decide every purchase, monthly term first | `commitments.csv`, memos |
| Thresholds owned by a person | Floors or margins are tuned to inflate the plan | Every threshold in one file, `config.py`, signed off by an analyst; the agent never changes it | Threshold changes by pull request with the Head of FinOps' approval | `config.py`, git history |
| No invented figures | A brief or the VP note quotes a number the run does not have | `check-briefs` and `check-vp-note` fail any figure not in the memo or note | The analyst reads each brief against its memo | Checker output |
| Commentary approved | Draft commentary reaches a VP unreviewed | The note shows commentary only when it passes the check and carries an `Approved by:` name | Approval tied to a login or a signed pull request | `vp_note.md` |
| No action in any system | The agent changes a route or setting, or buys capacity | Files only; no cloud, gateway, billing, procurement, email or Slack credentials; tests confirm no network calls and writes only to its output folder | Keep the run folder access-controlled | `HUMAN_IN_THE_LOOP.md`, tests |
| Agent cannot see the answers | Results look better than they are | The package never reads the truth file or answer keys; a test checks it | Score the pilot on savings measured after each change | Tests, `tools/score_run.py` |

## Segregation of duties

| Role | Does | Must not |
| --- | --- | --- |
| FinOps analyst (preparer) | Loads the inputs, runs the agent and `/recommend`, sends approved briefs to their approvers, signs off the VP commentary | Change thresholds in the same cycle they are used; approve a purchase |
| Head of FinOps (reviewer) | Approves the control figure and threshold changes, reads every pilot and purchase | Approve a purchase alone |
| Skill owners | Own the quality bars and evals; decide routing, trim, caching and batch changes on their skills | Change a bar after seeing the result it would give |
| Quality sign-off | Confirms the eval behind each routing and trim change and the A/B result | Sign off their own team's change |
| Finance and provider management | Decide every provisioned-throughput purchase and its term; keep rate cards and price sheets current | Edit a price sheet to make a purchase clear its break-even |
| Code owner | Merges code and threshold changes after tests and review | Run the monthly cycle on unmerged code |

## Purchases: how a commitment is framed

A commitment is always a drafted purchase request. On the sample, the agent drafts two: 21 units on BR-LARGE and 7 on VX-FLASH, both on the monthly term. For each, the memo shows the pay-as-you-go cost of the pool, the fixed cost of the units, expected utilization against break-even, the saving if volume comes in 20% lower, the provider minimum, the busiest hour, what the monthly-average shortcut would buy, and the 1-year term beside it, shown but not counted. The memo says in its own words that nothing has been bought, reserved or signed, and `check-briefs` fails a purchase brief that doesn't say so. The client's procurement policy, approval limits and contract review apply in full: the agent's output is an input to that process, not a substitute for it.

## Data handling

| Step | Where it runs | What leaves the machine |
| --- | --- | --- |
| Baseline, profile, levers, stack, commitments, register, memos, VP figures, checks | Locally in standard-library Python; no network calls, no API key | Nothing |
| `/recommend` (Claude Code) | Claude Code session on the same machine | What Claude reads: the memos, the register and the VP note's figures. Sent to Anthropic's model under the client's Claude account terms |
| Briefs and the VP note | The client's own email, tracker or procurement system, by the analyst | Approved drafts, by a person |

Gateway logs hold skill names, model names and token counts; real logs can also hold user or tenant identifiers, which the agent does not need. Rate cards, provisioned-throughput prices and commitment terms are commercially sensitive; treat them like the contracts themselves. Before real data goes through the Claude step, the client should confirm its AI policy allows memo figures and contract rates to be sent, run from a private copy of the repository, and keep inputs and outputs out of version control.

## Audit trail

| Recorded today | File |
| --- | --- |
| Every data check, expected against got, pass or fail | `tieout.md`, `tieout.csv` |
| The baseline by skill and model, window and plan-month cost | `baseline.csv` |
| The workload profile and every pool's hourly load | `profile.csv`, `pool_hours.csv` |
| Every lever on every skill, alone, with its gate and margin | `levers_standalone.csv` |
| The savings walk | `waterfall.csv` |
| Every pool on both terms, with the downside and the shortcut | `commitments.csv` |
| Every opportunity with verdict, saving, payback, approver and reason | `register.csv` |
| A decision memo per pilot and purchase | `memos/` |
| The VP figures and the note with approved commentary | `vp_figures.csv`, `vp_note.md` |
| Threshold history | `config.py` in git |

Not recorded today: each approver's decision and date, the A/B result of a pilot, whether a purchase was made and on what term, and the saving measured after each change. See the gaps below.

## Model risk and accuracy

| Measure | Result on the sample |
| --- | --- |
| Data checks in the run | 16 of 16 pass |
| Scope tie-outs scored by `tools/score_run.py` | 22 of 22, check by check as in the answer key |
| Planted opportunities recommended now | 11 of 11 |
| Planted pilots (one close quality call, two purchases) | 3 of 3 |
| Planted defers | 4 of 4 |
| Planted traps refused | 8 of 8, including the VX-PRO commitment the monthly average says saves $24,011 a month |
| Recommended but not planted | 0 |
| Register, savings walk, commitments and VP figures | Identical to the answer keys |

Three cautions. First, the sample was built with its answers planted, and the thresholds were set with it in view, so a perfect score shows the logic works as designed, not that it will be perfect on real traffic. Second, every saving is an estimate: routing and trimming assume the eval pass rates hold on live traffic, caching assumes the hit-rate formula matches real arrival patterns, and the baseline assumes January looks like the four-week window scaled to the control figure. The pilot should measure the saving after each change, not only count recommendations. Third, rates and commitment prices in the sample are illustrative; real price sheets have tiers, minimum terms and regional differences the sample does not have.

## Notes on the sample

The decision briefs in `examples/sample-run/2027-01/briefs/` and the VP commentary in `examples/sample-run/vp_commentary.md` were written in a Claude Code session that had seen the scope, as the repository's README says. They pass both checkers and show what good output looks like, not how often the drafting step gets there unaided. The `Approved by:` line is a synthetic sign-off for the demo, and the `Decision by:` lines are left blank for the approvers. Every figure in the plan comes from Python alone and does not depend on those drafts.

## AI-specific risks

| Risk | How it could happen | Mitigation in the design | Residual risk |
| --- | --- | --- | --- |
| Instructions hidden in data | A skill note or eval label tells Claude to change a figure or mark a purchase approved | Claude only drafts; Python computes every figure and verdict; the checkers fail anything not in the memo; a person decides | Low, if the analyst reads each brief |
| Invented figure | A brief rounds or misquotes a number | `check-briefs` and `check-vp-note` fail any figure not in the memo or note | A real number in the wrong sentence; the analyst catches it |
| A purchase read as approved | A brief sounds like a recommendation to buy now | Purchase briefs must say nothing has been bought; the memo names finance and provider management as deciders | Readers may still skim past it; the procurement process is the backstop |
| Rosy totals | A plan is read as banked savings | Quality gates, same-provider routing only, commitments sized for the downside, the 1-year term and deferred items left out | Savings are estimates until measured after each change |
| Overfitting to the sample | Thresholds look perfect because they were set on the same data | Disclosed above | Medium until the pilot measures real changes |

## Gaps and remediation

| Gap | Status | Control now | Next step | Needed by |
| --- | --- | --- | --- | --- |
| Approver decisions are not recorded by the agent | Open | Approvers decide in their own channels | Add a decisions file with item, decision, date and name, read on the next run | Pilot |
| Savings are not measured after a change | Open | Estimates from evals and the window | Compare each changed skill's cost per request before and after, and report realised against planned | Pilot |
| Commentary approver is a typed name | Open | `Approved by:` line required; note withholds commentary without it | Tie approval to a login or a signed pull request | Pilot |
| Thresholds tuned on synthetic data | Open | One signed-off file; tests show what moves | Backtest on the client's last [3] months of gateway logs and agree thresholds with the Head of FinOps | Pilot |
| Real rate cards and price sheets are more complex | Open | Flat rates per unit-hour | Load the client's actual contract rates, tiers, minimum terms and regions | Pilot |
| Quality bars and evals are inputs | By design | Owners supply them | Link to the client's own eval runs so pass rates are current | Production |
| One plan month, no seasonality | By design for version 1 | One control figure per month | Plan a quarter with a seasonal volume forecast | Production |
| Routing stays inside a provider | By design | Same-provider routing only | Cross-provider routing needs contract and data-residency review first | Later |
