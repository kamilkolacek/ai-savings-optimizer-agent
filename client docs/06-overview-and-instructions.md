# Overview and Instructions: AI Savings Optimizer Agent

Jan 1, 2027 · Kamil Kolacek

*For the FinOps analyst who runs it when a new month is planned. Every example uses the synthetic sample data for the fictional Quillon Software, Inc.*

## What it is

A Claude Code agent for AI FinOps. It reads the LLM gateway's hourly log, each provider's rate card and provisioned-throughput price sheet, and each skill's quality bar, evals and latency need. It sizes five savings levers in dollars with their quality and latency trade-offs, stacks them so nothing is counted twice, sizes commitments hour by hour, and drafts a ranked register, a decision memo for every pilot and purchase, and a note for a VP.

| Part | What it does | Who or what does it |
| --- | --- | --- |
| Baseline | Four weeks of hourly usage priced at contract rates and scaled to the month's control figure | Python |
| Workload profile | Token mix, static prompt prefix against what is cached today, latency class and quality bar per skill; every model pool's load hour by hour | Python |
| Levers | Routing, context trimming, prompt caching and batch, each sized alone with its gate | Python |
| Stack and commit | The passing levers in a fixed order, then provisioned throughput on what is left, on both terms, with the 20% lower-volume test | Python |
| Register and memos | Ranked register with approver and payback, a decision memo per pilot and purchase, the VP figures | Python |
| Briefs and commentary | One brief per memo and the VP commentary, from Python's figures only | Claude Code, `/recommend` |
| Decide | Each approver decides their items; pilots run as an A/B test first; finance decides every purchase | People |

The agent reads files and writes files. It never changes a route, prompt, cache setting, batch job, quota or provider setting, and it never buys, reserves or signs anything.

## Who does what each plan

| Role | Task |
| --- | --- |
| FinOps analyst | Loads the inputs, runs the agent and `/recommend`, sends approved briefs to their approvers, signs off the VP commentary |
| Head of FinOps | Approves the control figure and threshold changes, reads every pilot and purchase, shares the VP note |
| Skill owners | Own the quality bars and evals; decide routing, trim, caching and batch changes |
| Quality sign-off | Confirms the eval behind each routing and trim change, and each pilot's A/B result |
| Finance and provider management | Decide every provisioned-throughput purchase and its term; keep rate cards and price sheets current |

## When to run it

Once the month's control figure is agreed, usually after the anomaly agent's month-end run has produced its forecast with the running incidents fixed. The Python run takes about a second. Allow time for the skill owners' review of quality bars and for the purchase decisions.

## What to prepare

All files go in `data/`; `data/README.md` describes every column.

| Group | Files | Source |
| --- | --- | --- |
| Usage | Gateway log by day; the clean four-week window by hour, skill and model | The internal LLM gateway |
| Control figure | The month's clean run rate and the window dates | The anomaly agent's forecast, approved by the Head of FinOps |
| Contract | Rate card per 1M input, cached input and output tokens; cache-write multiplier, cache lifetime, batch discount and turnaround per model | Provider management |
| Capacity | Provisioned-throughput units per model: capacity, minimum units, monthly and 1-year price per unit-hour | Provider management |
| Structure | Skills list with team, cloud, model, environment, owner and approved models | Engineering |
| Policy | Per skill: quality bar, current pass rate, latency need, static prompt prefix, prefix variants, burst factor, traffic pattern | Skill owners |
| Evals | Routing evals by difficulty bucket; one trim recipe per skill with its pass rate | Skill owners and quality |
| Effort | Engineering days to put each lever in place | Engineering |

Before running, check three things: the window is four full weeks with no incident in it, the control figure is the approved one, and each skill's eval results are current.

## How to run it

```bash
# 1. Get the code (Python 3.10 or later, standard library only)
git clone https://github.com/kamilkolacek/ai-savings-optimizer-agent.git
cd ai-savings-optimizer-agent
python3 -m unittest discover tests -v

# 2. Plan the month
python3 -m ai_savings_optimizer 2027-01
```

Then, in Claude Code and the terminal:

| Step | Command |
| --- | --- |
| Draft one brief per memo and the VP commentary | `/recommend 2027-01` |
| Check every figure in the briefs | `python3 -m ai_savings_optimizer check-briefs output/2027-01` |
| Check every figure in the commentary | `python3 -m ai_savings_optimizer check-vp-note output/2027-01/vp_commentary_draft.md` |
| After adding your name after `Approved by:`, rebuild the note with it | `python3 -m ai_savings_optimizer 2027-01 --commentary output/2027-01/vp_commentary_draft.md` |

To see the whole run with the approved sample commentary, and score it against the planted answers:

```bash
python3 -m ai_savings_optimizer 2027-01 --commentary examples/sample-run/vp_commentary.md
python3 tools/score_run.py output/2027-01
```

## What comes out

Each run writes `output/<month>/`.

| Output | For |
| --- | --- |
| `vp_note.md` | The VP: the plan's total, the savings walk, the ranked recommendations, purchases to decide, what was left out and why, approved commentary |
| `tieout.md`, `.csv` | The analyst: the 16 data checks |
| `baseline.csv` | The window by skill and model, window cost and plan-month cost |
| `profile.csv`, `pool_hours.csv` | The workload profile; every pool's load every hour, and the units each hour would need |
| `levers_standalone.csv` | Every lever on every skill, alone, with its gate, quality margin and reason |
| `waterfall.csv` | The savings walk, lever by lever |
| `commitments.csv` | Each pool on both terms: best units, saving, utilization against break-even, the 20% lower-volume result and the monthly-average shortcut |
| `register.csv` | Every opportunity: rank, verdict, stacked and standalone saving, margin, engineering days, payback, approver, reason |
| `memos/NN-*.md` | A decision memo per pilot: the A/B plan, or the drafted purchase request |
| `vp_figures.csv` | Every figure the VP note uses |
| `briefs/NN-*.md` | Claude's decision briefs, after `/recommend` |

## What it found in the sample

| Finding | Sample result |
| --- | --- |
| January baseline | $429,760, four weeks of hourly usage (8,064 rows) scaled by 1.2156 |
| Levers sized | 36 lever and skill pairs, 17 pass their gate |
| The plan | $92,513 a month, 21.5% of the baseline, about $1.11M a year |
| By lever | Routing $34,442; trim $26,732; commitments $12,933; caching $12,719; batch $5,687 |
| Overlap left out | $4,055: the same items counted alone add to $96,568 |
| Verdicts | 11 do now ($66,628), 3 pilots ($25,886), 6 deferred, 12 rejected |
| Largest item | Trim answer-gen to 6 retrieved passages, $15,164 a month, 96.2% against a 95% bar |
| Purchases to decide | 21 units of BR-LARGE ($10,283 a month) and 7 of VX-FLASH ($2,651), monthly term |
| Trap refused | VX-PRO: the monthly average says 26 units save $24,011; hour by hour no unit count beats pay-as-you-go |
| Checks | 16 of 16 in the run; 22 of 22 against the answer key |

## Thresholds

| Rule | Default | Where |
| --- | --- | --- |
| Smallest change worth making | $500 a month | `MIN_MONTHLY_SAVING` |
| Smallest purchase worth making | $2,000 a month | `MIN_COMMIT_SAVING` |
| Longest payback | 3 months, at $1,000 an engineering day | `MAX_PAYBACK_MONTHS`, `LOADED_DAY_USD` |
| Quality margin before a change skips the pilot | 1 point over the bar | `DO_NOW_MARGIN` |
| Cache ceiling | Already caching 95% of what it could | `CACHE_CEILING` |
| Downside test for a purchase | Still saves at 80% of planned volume | `DOWNSIDE_VOLUME` |
| Recommended term | Monthly; the 1-year term is shown, never counted | `RECOMMENDED_TERM` |
| Pilot | 10% of the skill's traffic for 14 days | `AB_TEST_SHARE`, `AB_TEST_DAYS` |

Verdicts: reject if it fails its gate; defer if it passes but saves under the floor or pays back too slowly; pilot if it is a purchase or clears its quality bar by under a point; do now otherwise. All thresholds live in `ai_savings_optimizer/config.py`. Change them by pull request, with the Head of FinOps' approval.

## How to review

1. **Data checks passed.** `tieout.md` must say 16 of 16. A failure means the hourly log, the control figure or a rate file is off: fix it at the source, never by editing the output.
2. **Read the walk before the register.** It shows how much each lever adds once the ones before it are counted, and how much overlap a simple sum would have double counted.
3. **Check each quality bar with its owner.** The agent reads the bars and eval results; it does not run evals. A stale eval makes a routing or trim saving unreliable.
4. **Read every pilot memo.** A pilot clears its bar by under a point or is a purchase. Confirm the A/B plan and its stop rule before the skill owner starts.
5. **Read each purchase as a request, not a decision.** Check utilization against break-even, the 20% lower-volume result and what the monthly-average shortcut would have bought. The monthly term comes first.
6. **Read what was left out.** Every deferred and rejected item has a reason; a trap that fooled the shortcut is as useful to the VP as a saving.
7. **Read each brief against its memo.** The checker proves each figure is in the memo, not that it is in the right sentence.
8. **Sign off the commentary last.** Read it against the note's figures, add your name, and rebuild the note.

## Setting it up for a new client

- Export four clean weeks of hourly usage from the client's gateway, or from the providers' own usage logs where there is no gateway.
- Load the current contract rates, cache and batch terms, and the real provisioned-throughput price sheets with their minimum terms.
- Collect each skill's quality bar and current eval results from its owner, and one trim recipe per skill to test.
- Agree the control figure and the thresholds with the Head of FinOps before a live plan.
- Run from a private copy and confirm the AI policy allows memo figures and contract rates in the Claude step.

## Limits

- **One plan month at a time, against one control figure.** No seasonality.
- **Same-provider routing only.** Moving a skill to another provider needs contract and data review first.
- **Evals are inputs.** The agent reads quality bars and pass rates; it does not run evals.
- **Flat commitment prices.** No tiered discounts or reserved-capacity marketplaces.
- **Estimates, not measured savings.** The plan shows what each change should save; measure it after each change.
- **Sample drafts are a ceiling.** The saved briefs and commentary were written with the scope in view.
- **Not a decision system.** It sizes and drafts; people decide every change and every purchase.
