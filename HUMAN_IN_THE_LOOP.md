# Human in the loop

ai-savings-optimizer-agent reads, calculates and drafts. People decide every change and every
purchase, and the agent writes only to its own output folder. This page says who decides what, how
a FinOps analyst works each plan, and what the agent never does on its own.

## Who decides what

| Decision | Who | How |
|---|---|---|
| Price the baseline, profile the workload, size every lever, stack them, size the commitments, write the register, the memos and the VP figures | Python | `ai_savings_optimizer/`, the same answer to the cent every time |
| Set the thresholds: savings floors, payback limit, quality margin, loaded day rate, the 20% downside | **A FinOps analyst** | Reviews and signs off `ai_savings_optimizer/config.py`. The agent never tunes its own thresholds |
| Set the quality bars and run the evals | **Each skill's owner** | The bars and pass rates are inputs in `data/`; the agent reads them and shows the margin |
| Make a routing or trim change | **Skill owner + quality sign-off** | Reads the register row, or the memo for a pilot. A pilot runs as an A/B test on 10% of traffic for 14 days first |
| Make a caching or batch change | **Skill owner** | Reads the register row with the hit rate or the latency case |
| Buy provisioned throughput | **Finance + provider management** | Reads the drafted purchase request: units, term, monthly cost, utilization, break-even, the 20%-lower-volume result, and the 1-year term beside it. The default is the monthly term |
| Draft the decision briefs and the VP commentary | Claude Code | `/recommend`, writing `output/<month>/briefs/` and `vp_commentary_draft.md` |
| Sign off the VP commentary | **The FinOps analyst** | Reads the draft against the note's figures, adds a name after `Approved by:` and reruns with `--commentary` |

## The gates, in order

1. **Data checks.** The run prints 16 checks: the hourly log against the daily log, the baseline
   against the control figure, pool loads priced back to the baseline, no passing lever raising cost,
   nothing recommended below its quality bar or faster than batch allows, the stacked savings against
   the savings walk, every commitment above its minimum and its break-even and still saving at 20%
   lower volume, the register's ranking, and the VP total against the register. A FAIL in
   `tieout.md` means a person looks before trusting the rest.
2. **Thresholds.** Every verdict reads `config.py` only. Changing a threshold is a reviewed change
   to that file, and the tests show what moved.
3. **Pilots.** A routing or trim change that clears its bar by under a point, and every purchase,
   is a pilot: it gets a decision memo and waits for its approver.
4. **Briefs.** `check-briefs` fails a brief that quotes a figure its memo doesn't have, has no
   `Decision by:` line, or drafts a purchase without saying nothing has been bought.
5. **Commentary.** `check-vp-note` fails any figure that isn't in the note. The note shows the
   commentary only when it passes and carries an `Approved by:` name; until then it says the
   commentary is waiting for review.

## How an analyst works a plan

1. Run `python3 -m ai_savings_optimizer <month>` and read `tieout.md`. Every check should pass.
2. Read `register.csv` and the memos in `memos/`. Check the quality bars and eval results with
   each skill's owner.
3. Run `/recommend <month>` in Claude Code, then `python3 -m ai_savings_optimizer check-briefs output/<month>`.
   Send each approved brief to its approver through your normal channel, yourself.
4. Run `python3 -m ai_savings_optimizer check-vp-note output/<month>/vp_commentary_draft.md`. Read
   the commentary against the figures, add your name after `Approved by:`, and rerun with
   `--commentary output/<month>/vp_commentary_draft.md`.
5. Share `vp_note.md` only after that.

## What the agent never does

- Change a route, prompt, cache setting, batch job, quota, rate limit or any provider setting.
- Buy, reserve, renew or sign anything, including provisioned throughput on any term.
- Send, post or file anything: no briefs, emails, Slack messages or purchase orders.
- Tune its own thresholds, or mark a pilot approved.
- Put a figure in a brief or the VP note that Python didn't calculate.
- Read the truth file or answer keys, which exist only to score it.

## The sample review

The briefs in `examples/sample-run/2027-01/briefs/` and the commentary in
`examples/sample-run/vp_commentary.md` were drafted by Claude and pass both checkers. The
`Approved by:` line there is a synthetic sign-off for the demo, not a real person's approval, and
the `Decision by:` lines are left blank for the approvers.
