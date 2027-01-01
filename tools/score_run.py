"""Score a run of the agent against the planted answers: the 22 checks of the scope.

    python3 tools/score_run.py output/2027-01

The agent never reads the truth file or the answer keys. This script does, after the run:
  - 16 checks come from the agent's own data checks (output/<month>/tieout.csv): each must pass
    and show the same figure as data/answer_key_tieouts.csv
  - 1 check reads the run's commitments.csv for the planted commitment trap: a pool the
    monthly-average shortcut would buy, where hour by hour no unit count saves money
  - 5 checks compare the run's register.csv with data/truth_opportunities.csv: every planted
    do-now, pilot, defer and trap got its verdict, and nothing unplanted was recommended
Standard library only.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
LABEL = {"do": "recommended now", "pilot": "recommended as a pilot", "defer": "deferred (passes, too small once stacked)",
         "reject": "rejected (traps)"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def money(x):
    return f"{x:,.2f}"


def trap_pool_check(run_dir, truth):
    """(got, ok) for the planted commitment trap the shortcut would buy (truth X4)."""
    x4 = next(t for t in truth if t["id"] == "X4")
    row = next(r for r in read(run_dir / "commitments.csv") if r["pool"] == x4["target"])
    naive, best = float(row["naive_saving_usd"]), int(row["best_units_monthly"])
    return f"naive {money(naive)}, best {best}", naive > 0 and best == 0


def verdict_checks(run_dir, truth):
    """The five checks against the planted verdicts, in answer-key order: [(got, note)]."""
    register = {(r["lever"], r["target"]): r for r in read(run_dir / "register.csv")}
    out = []
    for cat in ("do", "pilot", "defer", "reject"):
        want = [t for t in truth if t["expected"] == cat]
        got = [t for t in want if register.get((t["lever"], t["target"]), {}).get("recommendation") == cat]
        wrong = [f"{t['id']} got {register.get((t['lever'], t['target']), {}).get('recommendation', 'missing')}"
                 for t in want if t not in got]
        out.append((str(len(got)), "; ".join(wrong)))
    planted = {(t["lever"], t["target"]) for t in truth}
    extra = [r for r in register.values() if r["recommendation"] in ("do", "pilot")
             and (r["lever"], r["target"]) not in planted]
    out.append((str(len(extra)), ", ".join(f"{r['lever']} {r['target']}" for r in extra)))
    return out


def score(run_dir):
    """[{check, expected, got, pass, note}] for all 22 checks, in the answer key's order."""
    run_dir = Path(run_dir)
    key = read(DATA / "answer_key_tieouts.csv")
    own = {r["check"]: r for r in read(run_dir / "tieout.csv")}
    truth = read(DATA / "truth_opportunities.csv")
    verdicts = iter(verdict_checks(run_dir, truth))
    rows = []
    for k in key:
        name = k["check"]
        if name.startswith("Stage 4: the monthly-average method"):
            got, ok = trap_pool_check(run_dir, truth)
            note = ""
        elif name.startswith("Stage 5: planted") or name.startswith("Stage 5: nothing recommended"):
            got, note = next(verdicts)
            ok = got == k["expected"]
        elif name in own:
            mine = own[name]
            got, note = mine["got"], mine["note"]
            ok = mine["pass"] == "yes" and got == k["got"]     # passes, and with the answer key's figure
        else:
            got, note, ok = "missing", "the run has no such check", False
        rows.append({"check": name, "expected": k["expected"], "got": got, "pass": "yes" if ok else "NO", "note": note})
    return rows


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 1
    rows = score(argv[0])
    for r in rows:
        print(f"{'PASS' if r['pass'] == 'yes' else 'FAIL'}  {r['check']}: expected {r['expected']}, got {r['got']}"
              + (f" ({r['note']})" if r["note"] else ""))
    passed = sum(r["pass"] == "yes" for r in rows)
    print(f"\n{passed} of {len(rows)} checks pass")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
