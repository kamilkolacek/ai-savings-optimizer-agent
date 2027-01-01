# Sample data: Quillon Software, Inc. (fictional)

Every figure here is synthetic. Quillon is a made-up AI customer-service SaaS company that handles about 250,000
customer tickets a day. Seven teams run 12 AI skills on three clouds (Bedrock, Azure OpenAI, Vertex AI style
billing), all through an internal LLM gateway. Model names are tiers (BR-LARGE, AZ-MINI, VX-FLASH and so on), not
real products, and the rates, cache rules and provisioned-throughput prices are illustrative, not any provider's.
It is the same company as [ai-spend-anomaly-agent](https://github.com/kamilkolacek/ai-spend-anomaly-agent); the
agent plans January 2027.

Rebuild with `python3 tools/make_sample_data.py <path to ai-spend-anomaly-agent/data>` (it copies the four reused
files from there; the default is a sibling clone), then `python3 tools/reference_calc.py` for the answer keys.
Both are seeded and standard library only, and rebuild the same files every time.

## Inputs (what the agent reads)
| File | What it is |
|---|---|
| gateway_usage_daily.csv | Reused: LLM gateway log by day, team, skill, env and model, Sep 1 to Dec 31, 2026 (1,464 rows) |
| rate_card.csv | Reused: contract rates per 1M input, cached input and output tokens |
| skills.csv | Reused: team, skill, cloud, model, env, owner and approved models |
| business_volume.csv | Reused: customer tickets handled per day |
| gateway_usage_hourly.csv | The clean window (Oct 26 to Nov 22, 2026) by hour, skill and model: 8,064 rows that add back to the daily log exactly |
| baseline_control.csv | $429,759.94, ai-spend-anomaly-agent's January forecast once its running incidents are fixed, and the window dates |
| skill_policies.csv | Per skill: quality bar, current pass rate, latency need in minutes, static prompt prefix tokens, prefix variants, burst factor and traffic pattern |
| routing_evals.csv | Per skill with a cheaper same-provider model: simple, medium and hard buckets with request share, token factors and the cheaper model's pass rate, and the router call's tokens |
| context_trim_evals.csv | One trim recipe per skill: input tokens removed per request and the pass rate after |
| rate_card_options.csv | Cache-write multiplier, cache TTL, batch discount and batch turnaround per model |
| commitment_price_sheet.csv | Provisioned-throughput units per model: capacity a minute, minimum units, monthly and 1-year price per unit-hour |
| lever_effort.csv | Engineering days to put each lever in place |

## Truth file (never read by the agent, only by tests)
truth_opportunities.csv holds the 26 planted answers: 11 do now, 3 pilots, 4 defers and 8 traps, each with why.

## Answer keys (what the tests compare against)
answer_key_tieouts.csv (22 checks, all pass), answer_key_opportunities.csv (the register), answer_key_waterfall.csv,
answer_key_commitments.csv and answer_key_vp_summary.csv.

`python3 tools/score_run.py output/2027-01` scores a run of the agent against these files and the truth file.
