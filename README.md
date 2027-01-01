# ai-savings-optimizer-agent

![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

**An open-source Claude Code agent for AI FinOps. It reads an LLM gateway log, three providers' rate cards and provisioned-throughput price sheets, sizes five savings levers in dollars with their quality and latency trade-offs, stacks them so nothing is counted twice, sizes commitments hour by hour, and drafts a ranked register, a decision memo for every pilot and purchase, and a note for a VP.**

The second of a series of AI FinOps agents, each in its own repo. It follows [ai-spend-anomaly-agent](https://github.com/kamilkolacek/ai-spend-anomaly-agent): same fictional company, **Quillon Software, Inc.**, an AI customer-service SaaS company that runs 12 AI skills on Bedrock, Azure OpenAI and Vertex AI style billing. All data is synthetic.

> Python does every figure. Claude writes the decision briefs and the commentary from Python's figures only. A person approves every change and every purchase. The agent never changes a route, prompt, cache setting, batch job or quota, and it never buys or signs anything.

---

## Watch it run

[**AI Savings Optimizer Agent Step-by-Step Video**](media/AI%20Savings%20Optimizer%20Agent%20Step-by-Step%20Video.mp4) (2 min 25 s, narrated): one January 2027 plan from the gateway log to the decision briefs, step by step. The screens are mock-ups of the repo's synthetic sample data, every figure comes from a real run of the sample, and the voice is [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (Apache 2.0) with original synthesized music.

---

## The problem

Once AI spend is under control, the next question is how much of it doesn't need to be spent at all. Five levers come up every time, and each one is easy to get wrong.

- **Cheaper models fail quietly.** Routing to a smaller model saves money until answers get worse. Only the requests that clear the skill's quality bar should move, and the router's own calls cost something.
- **Savings get counted twice.** Trimming a prompt and then caching it, or routing traffic and then buying capacity for it, overlap. Adding each lever's standalone saving overstates the total.
- **Caching has a ceiling.** The hit rate depends on traffic per prompt prefix and how long the cache lives, not on a guess.
- **Batch only fits work that can wait.** A 24-hour turnaround is fine for a nightly job and useless while a customer waits.
- **Commitments look better on averages.** Divide a month's load by a unit's capacity and provisioned throughput always pays. Hour by hour, business-hours load leaves units idle every night and weekend.

## Results on the sample data

Quillon's January 2027 plan, scored against the planted answers in [`data/`](data/) by [`tools/score_run.py`](tools/score_run.py):

| Check | Result |
|---|---|
| Scope tie-outs: baseline, profile, levers, stack, commitments, register, VP note | **22 of 22** pass, check by check as in the answer key |
| Planted opportunities recommended now | **11 of 11** |
| Planted pilots (one close quality call, two purchases) | **3 of 3** |
| Planted defers (pass every gate, too small once stacked) | **4 of 4** |
| Planted traps refused | **8 of 8** |
| Recommended but not planted | **0** |
| Register, savings walk, commitments and VP figures | **identical** to the answer keys |

What the run says:

- **The plan saves $92,513 a month, 21.5% of the $429,760 clean January run rate**, about $1.11M a year. $66,628 can start now; $25,886 waits on one A/B pilot and two purchase decisions.
- **The biggest single item is trimming answer-gen's retrieval from 8 passages to 6**: $15,164 a month, with quality at 96.2% against a 95% bar.
- **The purchase to decide is 21 provisioned-throughput units on BR-LARGE** on the monthly term: $10,283 a month, 77% used against a 70% break-even, and still $7,564 a month if volume comes in 20% lower. 33 units on a 1-year term would save $29,795, shown but not counted.
- **Counted alone, the same 14 items would add to $96,568.** Stacking them in order leaves out $4,055 of overlap.
- **The traps it refuses include a VX-PRO commitment** that the monthly average says saves $24,011 a month. VX-PRO runs in US business hours, so hour by hour no unit count beats pay-as-you-go.

### Why about a fifth

The total is meant to read like a first-quarter plan a FinOps lead would sign, not a best case:

- **Quality gates.** Every routing and trim change has to clear an eval bar the skill owner sets, and the closest call runs as an A/B pilot first.
- **Same-provider routing only.** No change of contract or of where data goes.
- **Commitments sized for the downside.** A unit count counts only if it still saves at 20% lower volume, on the monthly term.
- **Upside left out.** The 1-year term and the deferred items are shown, not counted.

The baseline is ai-spend-anomaly-agent's January forecast *once its running incidents are fixed*, so the two agents never claim the same dollars.

The saved decision briefs and commentary in [`examples/sample-run/`](examples/sample-run/) were written in a Claude Code session that had seen the scope, so treat their wording as a ceiling. Every figure above comes from Python alone.

---

## 2-minute quick start

**You need:** Python 3.10+ and [Claude Code](https://docs.claude.com/en/docs/claude-code/overview). No packages to install (standard library only).

```bash
# 1. Get the code
git clone https://github.com/kamilkolacek/ai-savings-optimizer-agent.git
cd ai-savings-optimizer-agent

# 2. Plan January on the sample data, with the approved sample commentary (under a second)
python3 -m ai_savings_optimizer 2027-01 --commentary examples/sample-run/vp_commentary.md

# 3. Score the run against the planted answers
python3 tools/score_run.py output/2027-01
```

You'll see:

```
Stage 1, baseline: 8,064 hourly rows, January 2027 baseline $429,760 (window cost x 1.2156); 4 of 4 checks pass
Stage 2, profile: 12 skills, 5 model pools hour by hour; 2 of 2 checks pass
Stage 3, levers: 36 lever and skill pairs sized alone, 17 pass their gate; 3 of 3 checks pass
Stage 4, stack and commit: $92,513.32 a month once stacked ($96,568.34 if counted alone); 2 purchase requests: 21 units of BR-LARGE, 7 units of VX-FLASH; 5 of 5 checks pass
Stage 5, report: 14 recommended ($66,628 do now, $25,886 in pilots), 6 deferred, 12 rejected; 3 decision memos; commentary approved; 2 of 2 checks pass

16 of 16 data checks pass. Wrote everything to output/2027-01
Drafts only: nothing was sent or bought, and no route, prompt, cache, batch job or quota was changed.
```

and then the 22 checks, ending with `22 of 22 checks pass`.

To have Claude draft the decision briefs and the commentary yourself:

```bash
claude
> /recommend 2027-01        # output/2027-01/briefs/ and output/2027-01/vp_commentary_draft.md

python3 -m ai_savings_optimizer check-briefs output/2027-01
python3 -m ai_savings_optimizer check-vp-note output/2027-01/vp_commentary_draft.md
# read the commentary, add your name after "Approved by:", then
python3 -m ai_savings_optimizer 2027-01 --commentary output/2027-01/vp_commentary_draft.md

# Run the tests
python3 -m unittest discover tests -v
```

---

## What the outputs look like

Each run writes one folder, `output/<month>/`. A full set from the sample run is in [`examples/sample-run/2027-01/`](examples/sample-run/2027-01/).

| File | What it holds |
|---|---|
| `baseline.csv` | The clean window by skill and model: requests, tokens, window cost and plan-month cost |
| `profile.csv` | Per skill: tokens per request, cached share, static prefix and what is cached today, quality bar, latency class, traffic pattern |
| `pool_hours.csv` | Every model pool, every hour of the window: load in input-token equivalents and the units that hour would need |
| `levers_standalone.csv` | Every lever on every skill, each alone on the baseline, with its gate, quality margin and reason |
| `waterfall.csv` | The savings walk: the baseline, then the cost after each lever in order |
| `commitments.csv` | Each pool: pay-as-you-go cost, best unit count and saving on both terms, utilization against break-even, the 20%-lower-volume result and what the monthly-average shortcut would buy |
| `register.csv` | Every opportunity screened: rank, verdict, stacked and standalone saving, quality margin, engineering days, payback, approver and reason |
| `vp_figures.csv`, `vp_note.md` | The VP note's figures, and the one-page note with approved commentary only |
| `memos/NN-*.md` | A decision memo for each pilot: the A/B plan, or the drafted purchase request |
| `tieout.md` / `.csv` | The agent's 16 data checks with PASS or FAIL |

The recommendations on the sample:

| Rank | Lever | Target | Verdict | Saving a month | Payback (months) | Why |
|---:|---|---|---|---:|---:|---|
| 1 | Trim | answer-gen | Do now | $15,164 | 0.3 | Retrieve 6 passages instead of 8; 96.2% vs a 95% bar |
| 2 | Routing | reply-draft | Pilot | $12,952 | 1.2 | Simple requests to BR-SMALL; clears the bar by 0.8 points, so A/B on 10% first |
| 3 | Routing | call-notes | Do now | $10,810 | 0.7 | Simple and medium calls to AZ-MINI |
| 4 | Caching | answer-gen | Do now | $10,782 | 0.3 | Caches 51% of its achievable static prefix |
| 5 | Routing | call-summary | Do now | $10,680 | 1.1 | Simple requests to VX-FLASH |
| 6 | Commitment | BR-LARGE | Pilot | $10,283 | 0.2 | 21 units on the monthly term, 77% used against a 70% break-even |
| 7 | Trim | reply-draft | Do now | $8,304 | 0.4 | Last 6 ticket messages only; $10,168 alone, less after routing |
| 8 | Batch | test-gen | Do now | $3,204 | 1.3 | Nightly suite fits a 24-hour turnaround |
| 9 | Commitment | VX-FLASH | Pilot | $2,651 | 0.8 | 7 units, 74% used; triage runs around the clock |
| 10 | Trim | code-review-bot | Do now | $2,501 | 1.6 | Diff and touched files only |
| 11 | Caching | case-summary | Do now | $1,938 | 1.0 | Caches 47% of its achievable static prefix |
| 12 | Batch | embed-index | Do now | $1,406 | 2.1 | Nightly re-index |
| 13 | Batch | eval-runs | Do now | $1,077 | 1.9 | Offline evaluation |
| 14 | Trim | case-summary | Do now | $763 | 2.6 | Drop auto-replies and signatures |

Deferred (6) and rejected (12) are in the register with their reasons: the 8 planted traps, 3 skills already at their cache ceiling, call-notes batch (notes are due within 30 minutes), the call-notes trim and caching that stacking shrank below $1,000, the small BR-SMALL commitment, and small caching items that pay back too slowly.

---

## How it works

1. **Baseline.** Load the gateway's hourly log for a clean four-week window (Oct 26 to Nov 22, 2026), check it against the daily log, price it at contract rates, and scale every skill by one factor so the window costs exactly the January control figure.
2. **Workload profile.** Per skill: token mix, the static prompt prefix against what is cached today, latency class and quality bar. Per model pool: the load in every hour, in input-token equivalents, and the units each hour would need.
3. **Levers.** Size routing, trimming, caching and batch for every skill, each alone, with the gate result and the quality margin.
4. **Stack and commit.** Apply the passing levers in a fixed order, each on what the ones before it left, then size provisioned throughput on the load that is left, for both terms, with the 20%-lower-volume check and the monthly-average comparison.
5. **Recommend and report.** Rank the register, attach the approver and payback, write a decision memo for each pilot and the VP note. `/recommend` has Claude draft the briefs and the commentary; the checkers fail any figure that isn't in the memo or the note.

| Lever | How it's sized | Gate |
|---|---|---|
| 1. Routing | The difficulty buckets that clear the bar move to a cheaper model at the same provider, with their token factors; every request then pays for a small router call | Each bucket's eval pass rate against the skill owner's bar |
| 2. Context trim | Tokens removed per request x requests x input rate, never from the cacheable prefix | The pass rate after the trim against the bar |
| 3. Prompt caching | With λ requests a minute per prefix variant and a cache that lives TTL minutes, the hit rate is 1 - e^(-λ x TTL); the saving nets off cache-write premiums | Already caching 95% of what it could: at the ceiling |
| 4. Batch | The skill's cost x the 50% batch discount; batch work leaves the commitment pools | The skill's latency need against the 24-hour turnaround |
| 5. Provisioned throughput | Each hour, N units serve up to their capacity after the hour's burst factor and the rest spills to pay-as-you-go; every N from the provider minimum up, both terms | Cheapest N that still saves at 20% lower volume; none saves: reject |

| Verdict | Rule (thresholds in [`config.py`](ai_savings_optimizer/config.py)) |
|---|---|
| Reject | Fails its gate |
| Defer | Passes, but saves under $500 a month ($2,000 for a purchase) or pays back its engineering cost in more than 3 months at $1,000 a day |
| Pilot | A purchase, or a quality margin under 1 point over the bar |
| Do now | Everything else |

| Step | Python | Claude Code | Person |
|---|---|---|---|
| Baseline, profile, levers, stack, commitments | All of it, on thresholds a person signed off | | Fixes a failed check |
| Quality bars and eval results | Reads them | | Each skill's owner |
| Register and memos | All of it | | |
| Decision briefs | Checks every figure | Drafts one per memo | Each approver decides |
| Routing and trim changes | | | Skill owner + quality sign-off, A/B first for pilots |
| Caching and batch changes | | | Skill owner |
| Provisioned-throughput purchase | Drafts the request | | Finance + provider management |
| VP note | Every figure | Drafts the commentary | Signs it off |

See [HUMAN_IN_THE_LOOP.md](HUMAN_IN_THE_LOOP.md) for every gate and what the agent never does on its own.

---

## Tests

62 tests with Python's built-in `unittest`, run with `python3 -m unittest discover tests -v`, one file per stage:

1. **Baseline:** the January baseline to the cent, one scale factor, pricing with the batch discount and extras, a changed hourly row caught, and another month refused until config changes.
2. **Profile:** one row per skill with the planted cache gap, latency classes, every pool and hour, token equivalents that price back to the cost, batch work leaving the pool, burst weighting, and an unknown skill or pricier model caught.
3. **Levers:** each lever on hand-made numbers: routing with its router overhead (and a router that costs more than it saves), a model that misses the bar, trimming that leaves the cached prefix alone, the caching hit rate from the formula, the cache ceiling, prefix variants, the batch latency gate; and on the sample, the 36 pairs and the traps that fail their gates.
4. **Stack and commit:** every decision rule, a lever that saves less after another, stacking that shrinks call-notes into defers, a unit count that is cheapest at plan but dropped because it loses money at 80%, business-hours load that fools the monthly average, the sample traps refused, and the register, waterfall and commitments identical to the answer keys.
5. **Report:** every VP figure equals its answer key, the note says the agent buys nothing and lists all 18 left-out items, the purchase memo is a draft request for people to decide, the brief and commentary checkers fail a made-up figure or a missing sign-off line, all 22 scope checks match the answer key check by check, and the saved sample run matches a fresh one.

Plus checks that the package never reads an answer key or the truth file, never imports `tools/`, makes no network calls, writes only inside its output folder, and escapes every CSV cell that could run as a formula.

---

## The demo data

Every figure is synthetic. Quillon handles about 250,000 customer tickets a day with seven teams running 12 AI skills through an internal LLM gateway. Model names are tiers (BR-LARGE, AZ-MINI, VX-FLASH and so on), not real products, and the rate card, cache rules and provisioned-throughput prices are illustrative, not any provider's prices.

Four files come over unchanged from ai-spend-anomaly-agent (the gateway log, rate card, skills and ticket volume). Nine new ones carry what savings analysis needs: the hourly log for the window, the control figure, skill policies, routing and trim evals, cache and batch options, the commitment price sheet and engineering effort. 26 answers are planted in `truth_opportunities.csv`: 11 do now, 3 pilots, 4 defers and 8 traps. The agent never reads it; only the tests and `tools/score_run.py` do. See [`data/README.md`](data/README.md) for every file. `tools/make_sample_data.py` builds the data and `tools/reference_calc.py` writes the answer keys, independently of the agent.

---

## Client docs

The [`client docs/`](client%20docs/) folder holds six pieces for taking the agent to a client: an executive memo to the CFO, a controls and risk memo, a 9-slide board presentation, a 2-page AI savings dashboard, an 11-slide pitch deck with a 4-week pilot, and an overview with instructions for the FinOps analyst. Every figure comes from a fresh run on the sample data, checked against the answer keys.

---

## Limits of version 1

- One plan month at a time, against one control figure; no seasonality.
- Routing stays inside a provider; moving a skill to another provider's model is left out on purpose.
- The quality bars and eval pass rates are inputs; the agent doesn't run evals.
- Commitment prices are flat per unit-hour; no tiered discounts or reserved-capacity marketplaces.
- No dashboard yet; a Markdown VP note only.

---

## License

[MIT](LICENSE). Synthetic data only: don't commit real billing data, see [SECURITY.md](SECURITY.md).
