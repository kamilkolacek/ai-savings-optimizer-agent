"""ai-savings-optimizer-agent: find, size and rank the savings in a company's AI spend.

Stages:
  1. baseline.py   the clean window's workload by hour, scaled to the month's run rate
  2. profile.py    token mix, caching, latency and quality per skill; hourly load per model pool
  3. levers.py     routing, context trimming, prompt caching and batch, each sized alone
  4. stack.py      the levers stacked in order, then commit.py sizes provisioned throughput
  5. register.py   the ranked register; report.py the decision memos and the VP note
"""
