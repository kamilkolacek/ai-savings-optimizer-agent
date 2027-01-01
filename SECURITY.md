# Security Policy

ai-savings-optimizer-agent is an open-source demo with synthetic data. It reads an LLM gateway log,
rate cards and provisioned-throughput price sheets, and drafts a savings register, decision memos and
a VP note for people to review.
It runs on your own computer and never connects to a cloud provider, a billing API or any other system.

## Supported versions

There are no numbered releases yet. Only the latest code on the `main` branch is supported, and
security fixes go there.

| Version | Supported |
|---|---|
| `main` (latest) | Yes |
| Older commits | No |

## Reporting a vulnerability

Please report security problems privately, not in a public issue:

1. Go to the repo's **Security** tab on GitHub.
2. Click **Report a vulnerability**.
3. Describe the problem, the steps to reproduce it, and what an attacker could do with it.
   Use synthetic data in your report, never a real bill.

Please don't share the details publicly until a fix is out.

## What to expect after a report

- **Acknowledgment** within 7 days.
- **First assessment** within 14 days: whether it's confirmed, how serious it is, and the plan.
- **Fix** on `main` as soon as practical, with credit to you in the advisory if you'd like it.
- If the report isn't accepted, you'll get a short explanation.

This is a personal open-source project maintained in spare time, so these are targets rather
than guarantees.

## How the agent handles data

| What | How |
|---|---|
| Where it runs | Locally, on your computer. The Python code makes no network calls and needs no API key or cloud credentials. |
| What it reads | The input files in `data/`: the gateway log (daily and hourly), the rate card and its cache and batch options, skills and their policies, routing and trim evals, the commitment price sheet, engineering effort and the baseline control figure. |
| What it writes | Files in `output/` (or the folder you choose). Nothing else. |
| Cloud providers and purchasing | Never connected, never written to. The agent changes no setting and buys nothing; people decide every change and purchase. |
| What Claude Code sees | When you run `/recommend`, Claude Code reads the register, the memos and the VP note. That means spend figures, rates, team and skill names are sent to Anthropic's model as part of your Claude Code session, under your Claude account's terms. The Python run (`python3 -m ai_savings_optimizer ...`) sends nothing anywhere. |

## Keep real data and secrets out of the repo

- **This repo is public.** Don't commit real gateway logs, contract rates, commitment prices, eval results, or any
  file from `output/`. `output/` is in `.gitignore`, but check `git status` before every commit.
- Contract rates are usually confidential under your provider agreements. Keep real ones in a
  private copy of the repo, and check that company policy allows them to be processed by an AI
  service before running the slash commands on them.
- Never commit secrets: cloud keys, billing API tokens, passwords or `.env` files. The agent
  doesn't need any.
- If you commit something sensitive by mistake, deleting it in a new commit is not enough,
  because it stays in the history. Remove it from the history and rotate any exposed secret.

## Known limitations

- **Spreadsheet formulas in text: handled.** Every CSV the agent writes escapes a text cell that
  starts with `=`, `+`, `-`, `@`, a Unicode minus sign, a tab or a carriage return by adding a
  leading apostrophe, so Excel or Google Sheets shows it as text instead of running it. Numbers
  are left alone.
- **Instructions hidden in data.** A note or recipe text in a data file could contain text that
  tries to steer Claude. The slash command treats data as evidence only, the checkers fail any
  figure that isn't in the memo or note, and a person approves every draft.
- **Sign-off records a name, but doesn't verify it.** The `Approved by:` line is typed, not checked
  against a login. For audit evidence, keep the output folder access-controlled and keep your own
  sign-off.
- **Demo-shaped inputs.** The readers follow the column layout of the sample files. Map your own
  gateway log, rate cards and price sheets to them, and check the totals against a bill, before
  running on real data.