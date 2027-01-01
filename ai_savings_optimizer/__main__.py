"""Command line.

The plan for one month:
    python3 -m ai_savings_optimizer 2027-01
    python3 -m ai_savings_optimizer 2027-01 --commentary examples/sample-run/vp_commentary.md

After /recommend in Claude Code has drafted the decision briefs and the VP commentary:
    python3 -m ai_savings_optimizer check-briefs output/2027-01
    python3 -m ai_savings_optimizer check-vp-note output/2027-01/vp_commentary_draft.md

Files written to output/<month>/: baseline.csv, profile.csv, pool_hours.csv, levers_standalone.csv,
waterfall.csv, commitments.csv, register.csv, vp_figures.csv, memos/, vp_note.md and tieout.md (and
.csv). The agent writes nowhere else, sends nothing, changes no setting and buys nothing.
"""
import argparse
import csv
import sys
from pathlib import Path

from . import config as C
from .baseline import BASELINE_COLUMNS, Baseline, baseline_rows
from .commit import COMMITMENT_COLUMNS, commitment_rows
from .data import DATA_DIR, Inputs, month_name
from .levers import STANDALONE_COLUMNS, standalone, standalone_rows
from .profile import POOL_HOUR_COLUMNS, PROFILE_COLUMNS, pool_hour_rows, profile_rows
from .register import REGISTER_COLUMNS, rank, register_rows
from .report import check_brief, check_commentary, memo_markdown, memo_name, vp_figures, vp_note_markdown
from .safe_csv import safe_row
from .stack import WATERFALL_COLUMNS, stack, waterfall_rows
from .tieout import (CHECK_COLUMNS, Checks, stage1_checks, stage2_checks, stage3_checks, stage4_checks,
                     stage5_checks, tieout_markdown)

OUTPUT_DIR = Path("output")
COMMENTARY_HEADING = "## Commentary"


def write_csv(path, rows, columns=None):
    columns = columns or (list(rows[0]) if rows else [])
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(safe_row(r) for r in rows)


def shown(path):
    try:
        return str(Path(path).resolve().relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def note_without_commentary(note_text):
    """The VP note's figures: everything above the commentary section."""
    return note_text.split(COMMENTARY_HEADING)[0]


def run(month, out_root=OUTPUT_DIR, commentary_path=None, data_dir=DATA_DIR, quiet=False):
    """The whole run. Returns (exit code, dict of results for the tests)."""
    say = (lambda *a: None) if quiet else print
    if month != C.PLAN_MONTH:
        say(f"The baseline control figure in data/baseline_control.csv is for {C.PLAN_MONTH}; "
            f"set PLAN_MONTH in config.py to plan another month.")
        return 1, {}
    inputs = Inputs(data_dir)
    out = Path(out_root) / month
    (out / "memos").mkdir(parents=True, exist_ok=True)
    checks = Checks()

    # ---- stage 1: baseline
    base = Baseline(inputs, month)
    write_csv(out / "baseline.csv", baseline_rows(base), BASELINE_COLUMNS)
    stage1_checks(checks, base)
    p, t = checks.count(1)
    say(f"Stage 1, baseline: {len(inputs.hourly):,} hourly rows, {month_name(month)} baseline "
        f"${base.month_cost(base.segs()):,.0f} (window cost x {base.to_month:.4f}); {p} of {t} checks pass")

    # ---- stage 2: workload profile
    prof = profile_rows(base)
    write_csv(out / "profile.csv", prof, PROFILE_COLUMNS)
    hours = pool_hour_rows(base, base.segs())
    write_csv(out / "pool_hours.csv", hours, POOL_HOUR_COLUMNS)
    stage2_checks(checks, base)
    p, t = checks.count(2)
    say(f"Stage 2, profile: {len(prof)} skills, {len(inputs.commit_sheet)} model pools hour by hour; "
        f"{p} of {t} checks pass")

    # ---- stage 3: levers, each alone
    alone = standalone(base)
    write_csv(out / "levers_standalone.csv", standalone_rows(alone), STANDALONE_COLUMNS)
    opps, waterfall, pools, _segs = stack(base, alone)
    stage3_checks(checks, base, opps)
    p, t = checks.count(3)
    passing = sum(1 for _s, info in alone.values() if info["passing"])
    say(f"Stage 3, levers: {len(alone)} lever and skill pairs sized alone, {passing} pass their gate; "
        f"{p} of {t} checks pass")

    # ---- stage 4: stack and commit
    rank(opps)
    figures, raw = vp_figures(base, opps)
    write_csv(out / "waterfall.csv", waterfall_rows(waterfall), WATERFALL_COLUMNS)
    write_csv(out / "commitments.csv", commitment_rows(pools), COMMITMENT_COLUMNS)
    stage4_checks(checks, raw, opps, pools)
    p, t = checks.count(4)
    buys = [o for o in opps if o["lever"] == "commitment" and o["rec"] == "pilot"]
    say(f"Stage 4, stack and commit: ${raw['total']:,.2f} a month once stacked (${raw['standalone']:,.2f} if "
        f"counted alone); {len(buys)} purchase requests: "
        + ", ".join(f"{o['pool']['best_n']} units of {o['target'].split('/')[1]}" for o in buys)
        + f"; {p} of {t} checks pass")

    # ---- stage 5: register, memos and the VP note
    write_csv(out / "register.csv", register_rows(opps), REGISTER_COLUMNS)
    write_csv(out / "vp_figures.csv", [{"figure": k, "value": v} for k, v in figures], ["figure", "value"])
    for old in (out / "memos").glob("*.md"):
        old.unlink()
    memos = {}
    for o in sorted([o for o in opps if o["rec"] == "pilot"], key=lambda o: o["rank"]):
        memos[memo_name(o)] = memo_markdown(base, o)
        (out / "memos" / memo_name(o)).write_text(memos[memo_name(o)], encoding="utf-8")
    stage5_checks(checks, opps, raw)
    note = vp_note_markdown(base, raw, opps, waterfall, pools)
    commentary, status = None, "waiting for review"
    if commentary_path:
        text = Path(commentary_path).read_text(encoding="utf-8")
        problems = check_commentary(text, note_without_commentary(note))
        if problems:
            status = "left out: " + "; ".join(problems)
        else:
            commentary, status = text, "approved"
    note = vp_note_markdown(base, raw, opps, waterfall, pools, commentary)
    (out / "vp_note.md").write_text(note, encoding="utf-8")
    p, t = checks.count(5)
    say(f"Stage 5, report: {raw['recommended']} recommended (${raw['do_now']:,.0f} do now, ${raw['pilots']:,.0f} "
        f"in pilots), {raw['deferred']} deferred, {raw['rejected']} rejected; {len(memos)} decision memos; "
        f"commentary {status}; {p} of {t} checks pass")

    write_csv(out / "tieout.csv", checks.rows, CHECK_COLUMNS)
    (out / "tieout.md").write_text(tieout_markdown(checks, month), encoding="utf-8")
    passed, total = checks.count()
    say("")
    say(f"{passed} of {total} data checks pass. Wrote everything to {shown(out)}")
    say("Drafts only: nothing was sent or bought, and no route, prompt, cache, batch job or quota was changed.")
    return (0 if passed == total else 2), {
        "out": out, "inputs": inputs, "base": base, "standalone": alone, "opps": opps, "waterfall": waterfall,
        "pools": pools, "figures": figures, "raw": raw, "memos": memos, "checks": checks, "note": note,
        "commentary_status": status}


def check_briefs(run_dir, briefs_dir=None):
    """Check every decision brief in <run>/briefs against its memo. Returns the exit code."""
    run_dir = Path(run_dir)
    briefs_dir = Path(briefs_dir) if briefs_dir else run_dir / "briefs"
    memos = sorted((run_dir / "memos").glob("*.md"))
    failed = 0
    for memo in memos:
        brief = briefs_dir / memo.name
        if not brief.exists():
            print(f"{memo.stem}: no brief yet")
            failed += 1
            continue
        problems = check_brief(brief.read_text(encoding="utf-8"), memo.read_text(encoding="utf-8"))
        print(f"{memo.stem}: " + ("ok" if not problems else "; ".join(problems)))
        failed += bool(problems)
    print(f"{len(memos) - failed} of {len(memos)} briefs pass")
    return 0 if failed == 0 else 1


def check_vp_note(commentary_path, run_dir=None):
    commentary_path = Path(commentary_path)
    run_dir = Path(run_dir) if run_dir else commentary_path.parent
    note = (run_dir / "vp_note.md").read_text(encoding="utf-8")
    problems = check_commentary(commentary_path.read_text(encoding="utf-8"), note_without_commentary(note))
    for p in problems:
        print(p)
    print("Commentary passes." if not problems else f"{len(problems)} problem(s).")
    return 0 if not problems else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "check-briefs":
        ap = argparse.ArgumentParser(prog="python3 -m ai_savings_optimizer check-briefs")
        ap.add_argument("run_dir")
        ap.add_argument("--briefs", help="folder of brief drafts (default: <run_dir>/briefs)")
        a = ap.parse_args(argv[1:])
        return check_briefs(a.run_dir, a.briefs)
    if argv and argv[0] == "check-vp-note":
        ap = argparse.ArgumentParser(prog="python3 -m ai_savings_optimizer check-vp-note")
        ap.add_argument("commentary")
        ap.add_argument("--run", help="the run folder with vp_note.md (default: the commentary's folder)")
        a = ap.parse_args(argv[1:])
        return check_vp_note(a.commentary, a.run)
    ap = argparse.ArgumentParser(prog="python3 -m ai_savings_optimizer",
                                 description="Find, size and rank AI spend savings for one month.")
    ap.add_argument("month", help="the month to plan, e.g. 2027-01")
    ap.add_argument("--out", default=str(OUTPUT_DIR), help="output folder (default: output)")
    ap.add_argument("--commentary", help="Claude's VP commentary, checked and signed off")
    a = ap.parse_args(argv)
    code, _ = run(a.month, Path(a.out), a.commentary)
    return code


if __name__ == "__main__":
    sys.exit(main())
