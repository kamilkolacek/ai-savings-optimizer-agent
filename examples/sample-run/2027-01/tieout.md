# Data checks, plan for 2027-01

16 of 16 pass.

| Stage | Check | Expected | Got | Pass | Note |
|---:|---|---|---|---|---|
| 1 | Stage 1: hourly log adds to the daily gateway log, every day, skill and token type | 0 | 0 | yes | rows that differ |
| 1 | Stage 1: baseline window has 4 full weeks of hourly rows | 8,064 | 8,064 | yes | 28 days x 24 hours x 12 skills |
| 1 | Stage 1: cached input never exceeds input | 0 | 0 | yes |  |
| 1 | Stage 1: January baseline = anomaly agent's January-if-fixed forecast | 429759.94 | 429759.94 | yes | volume scale 1.0980 on the Oct 26-Nov 22 window |
| 2 | Stage 2: every skill has a policy row; every eval names a known skill and a cheaper same-provider model | 0 unknown, all cheaper | 0 unknown, all cheaper | yes |  |
| 2 | Stage 2: pool loads at rate-card weights, priced at the input rate, add back to the baseline | 429,759.94 | 429,759.94 | yes | input-token-equivalents: cached and output tokens weighted by their price ratio to input |
| 3 | Stage 3: no passing lever raises cost after its overheads (router calls, cache writes) | 0 | 0 | yes |  |
| 3 | Stage 3: nothing recommended misses its quality bar | 0 | 0 | yes |  |
| 3 | Stage 3: nothing moved to batch needs results faster than the batch turnaround | 0 | 0 | yes |  |
| 4 | Stage 4: the recommendations' stacked savings add to baseline minus optimized cost | 92,513.32 | 92,513.32 | yes |  |
| 4 | Stage 4: standalone savings overstate the stack (overlap is shown, never double counted) | standalone > stacked | 96,568.34 > 92,513.32 | yes | overlap 4,055.02 |
| 4 | Stage 4: every unit count respects the provider minimum | yes | yes | yes |  |
| 4 | Stage 4: every commitment's utilization clears its break-even | yes | yes | yes |  |
| 4 | Stage 4: every commitment still saves with volume 20% below plan | yes | yes | yes |  |
| 5 | Stage 5: the register is ranked by stacked monthly saving | yes | yes | yes |  |
| 5 | Stage 5: VP note total = sum of the ranked register | 92,513.32 | 92,513.32 | yes |  |
