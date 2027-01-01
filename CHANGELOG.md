# Changelog

All notable changes to ai-savings-optimizer-agent are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project
aims to use [Semantic Versioning](https://semver.org/spec/v2.0.0.html). No version has been
tagged yet; 0.1.0 below is the proposed first release.

## [Unreleased]

### Added

- **Client docs:** `client docs/` with an executive memo, a controls and risk memo, a board
  presentation, an AI savings dashboard, a client pitch deck and an overview with instructions,
  every figure from a fresh run of the sample.
- **Narrated video:** `media/AI Savings Optimizer Agent Step-by-Step Video.mp4`, a 2 min 25 s
  walk-through of a January plan on mock-up screens of the sample, linked from the README.

## [0.1.0] - 2027-01-01

### Added

- **Sample data:** Quillon Software, Inc. (fictional), the same company as ai-spend-anomaly-agent:
  its gateway log, rate card, skills and ticket volume, plus an hourly log for the clean window
  (Oct 26 to Nov 22, 2026), the January control figure, skill policies, routing and trim evals,
  cache and batch options, a provisioned-throughput price sheet and engineering effort, with 26
  planted answers, the answer keys, and the scripts that build them in `tools/`.
- **Stage 1, baseline:** `baseline.py`, the window priced at contract rates and scaled to the
  January control figure, and 4 data checks.
- **Stage 2, workload profile:** `profile.py`, per-skill profile and hourly pool loads in
  input-token equivalents, and 2 data checks.
- **Stage 3, levers:** `levers.py`, routing, context trimming, prompt caching and batch, each sized
  alone with its gate and quality margin, and 3 data checks.
- **Stage 4, stack and commit:** `stack.py` with the verdict rules and the stacked savings walk, and
  `commit.py`, provisioned throughput sized hour by hour on both terms with the 20%-lower-volume
  check and the monthly-average comparison, and 5 data checks.
- **Stage 5, recommend and report:** `register.py` and `report.py` with the ranked register, a
  decision memo per pilot (the purchase requests included), the VP note, the `/recommend` command,
  the `check-briefs` and `check-vp-note` subcommands, and 2 data checks.
- `tools/score_run.py`, which scores a run against the planted answers (22 checks), and a reviewed
  sample run in `examples/sample-run/`.
- README, CLAUDE.md, HUMAN_IN_THE_LOOP.md, SECURITY.md and 62 tests.
