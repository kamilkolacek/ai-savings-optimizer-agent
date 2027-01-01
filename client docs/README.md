# Client docs

Six pieces for taking the AI savings optimizer agent to a client, a CFO, a FinOps lead or a board. Each comes as a PDF to send; the memos and the guide also have a Markdown copy that reads on GitHub, and the two decks come as editable PowerPoint in Arial.

| # | Document | For | Files |
| --- | --- | --- | --- |
| 1 | Executive memo | A CFO, copied to the CTO and Head of FinOps: the January savings plan, where it comes from, the top recommendations, savings by team, what the plan leaves out and the decisions needed | [Markdown](01-executive-memo.md) · [PDF](01-executive-memo.pdf) |
| 2 | Controls and risk memo | The CFO, Head of FinOps, Controller, procurement, cloud platform lead and internal audit: where the agent sits in the planning cycle, control matrix, segregation of duties, how a purchase is framed, data handling, audit trail, accuracy, AI risks, gaps to close before a pilot | [Markdown](02-controls-and-risk-memo.md) · [PDF](02-controls-and-risk-memo.pdf) |
| 3 | Board presentation, 9 slides | A board: summary, the savings walk, the recommendations, savings by team, purchases to decide, what the plan leaves out, checks and accuracy, decisions | [PowerPoint](03-board-presentation.pptx) · [PDF](03-board-presentation.pdf) |
| 4 | AI savings dashboard, 2 pages | A one-glance view: headline figures, the savings walk, the 14 recommendations, commitments sized hour by hour, the ranked register, savings by team, what was rejected and the checks | [PDF](04-ai-savings-dashboard.pdf) |
| 5 | Client pitch deck, 11 slides | A first meeting with a prospective client: the problem, what the agent does, sample results, accuracy, controls, gaps fixed first, a 4-week pilot and pass marks | [PowerPoint](05-client-pitch-deck.pptx) · [PDF](05-client-pitch-deck.pdf) |
| 6 | Overview and instructions | The FinOps analyst who runs it each plan: inputs, commands, outputs, thresholds, how to review and limits | [Markdown](06-overview-and-instructions.md) · [PDF](06-overview-and-instructions.pdf) |

Documents 1, 3 and 4 are written as if for the fictional Quillon Software, Inc., planning January 2027. Every figure comes from a fresh run of the agent's own code on its own synthetic data, with the approved sample commentary:

```bash
python3 -m ai_savings_optimizer 2027-01 --commentary examples/sample-run/vp_commentary.md
python3 tools/score_run.py output/2027-01
```

That run matches the saved sample in [`examples/sample-run/2027-01/`](../examples/sample-run/2027-01/) file for file (the saved sample also holds Claude's briefs, which the Python run doesn't write). Before any figure went into a document, the register, the savings walk, the commitments and every VP figure were checked against the answer keys in [`data/`](../data/), and all matched. Accuracy figures (11 of 11 do-now, 3 of 3 pilots, 4 of 4 defers, 8 of 8 traps, none recommended that wasn't planted) come from `tools/score_run.py`, which scores the run against the truth file the agent never reads.

## Notes on the figures

- **No differences found.** Every figure in the main README, `vp_note.md` and the sample outputs that these documents use matches the fresh run.
- **Derived figures.** A few figures are simple arithmetic on the run's outputs, not printed by the agent: each lever's step in the savings walk, the baseline and savings by team (from `baseline.csv` and `register.csv` with the team in `data/skills.csv`), each team's share, and the payback of the whole plan (the $67,000 one-time cost over the monthly saving, about 0.7 months).
- **Commitments.** The BR-LARGE and VX-FLASH purchases appear everywhere as drafted requests for finance and provider management, on the monthly term. The 1-year term is shown beside them and never counted, as in the agent's own outputs.
- **Sample drafts.** The saved decision briefs and VP commentary were written in a Claude Code session that had seen the scope, as the main README says, and the commentary's sign-off is synthetic. These documents present them as what good output looks like, not as a measured hit rate. Every figure in the plan comes from Python alone.
- **Planted sample.** The sample's answers were planted, and the thresholds were set with that sample in view. The controls memo and both decks say so beside the accuracy figures, and say that every saving is an estimate until measured after the change.

## Checks run

- Tests: 62 of 62 pass with `python3 -m unittest discover tests`.
- Data checks 16 of 16 in the run; `tools/score_run.py` 22 of 22.
- The saved briefs pass `check-briefs` (3 of 3) and the saved commentary passes `check-vp-note`.
- The Claude Code step (`/recommend`) was not rerun; the documents use the saved, approved sample.
- The decks were checked as rendered by LibreOffice, not in PowerPoint.

Names, dates and targets in [brackets] in the controls memo, the board deck's decision dates and the pitch deck are placeholders to fill in per client.

Nothing here is investment, procurement or accounting advice. The company, its teams, models, contract rates and figures are made up; model names are tiers, not real products, and no firm has reviewed or endorsed these documents.
