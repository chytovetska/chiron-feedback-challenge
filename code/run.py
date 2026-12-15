"""CLI: process one (task, feedback) pair or all 25 cases.

  python run.py --task path/task.md --feedback path/feedback.txt [--id CASE] [--mode extractor|direct]
  python run.py --all [--mode extractor|direct]
  python run.py --cases ChironTest2-A07 ChironTest3     # some cases from task/cases/index.json: ids or course prefixes (task/cases/index.json)

Without --id the feedback file is treated as being about this one task (the Router does not cut it).
Results: results/<mode>/<id>.json + summary.csv; steps: runs/<mode>/<id>/<step>.json.
"""
import argparse
import traceback
from pathlib import Path

from src.llm import load_config
from src.pipeline import process
from src.store import REPO_DIR, TASK_DIR, load_case, load_index, step_path, write_summary


def resolve(p: str) -> Path:
    path = Path(p)
    if path.exists():
        return path
    return REPO_DIR / p if (REPO_DIR / p).exists() else TASK_DIR / p  # relative to the repo root or task/


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Chiron feedback processor")
    p.add_argument("--task", help="path to task (proposal) .md")
    p.add_argument("--feedback", help="path to teacher feedback .txt")
    p.add_argument("--id", help="case id; with --task/--feedback lets the Router cut a shared letter")
    p.add_argument("--mode", choices=["extractor", "direct"], help="overrides config.yaml mode")
    p.add_argument("--all", action="store_true", help="run all cases from task/cases/index.json")
    p.add_argument("--cases", nargs="+", metavar="ID",
                   help="run these cases from task/cases/index.json: full ids (ChironTest2-A07) or prefixes (ChironTest3)")
    p.add_argument("--out", help="folder name for runs/ and results/ (default: the mode), e.g. direct_sonnet_ref")
    p.add_argument("--config", help="config file in code/ (default config.yaml), e.g. config_sonnet_ref.yaml")
    p.add_argument("--jury", action="store_true", help="turn on the jury agent (off by default, see eval/jury.md)")
    p.add_argument("--fresh", default="", help="comma-separated steps to recompute despite the cache, e.g. router,referee,writer")
    args = p.parse_args()
    if not (args.all or args.cases) and not (args.task and args.feedback):
        p.error("one of --all, --cases, or both --task and --feedback is required")
    return args


def show(r) -> None:
    print(f"\n== {r.id}: {r.teacher_stance}, {len(r.items)} items "
          f"({', '.join(f'#{i.n} {i.decision}' for i in r.items) or '-'})")
    if r.to_chiron:
        print(f"-> Chiron:\n{r.to_chiron}")
    print(f"-> Teacher: {r.to_teacher}")


def main() -> None:
    args = parse_args()
    if args.jury:
        import os
        os.environ["JURY"] = "on"
    if args.config:
        import os
        os.environ["CHIRON_CONFIG"] = args.config
        load_config.cache_clear()
    mode = args.mode or load_config()["mode"]
    out = args.out or mode
    fresh = frozenset(s.strip() for s in args.fresh.split(",") if s.strip())
    if args.all or args.cases:
        ids = [c["id"] for c in load_index()]
        if args.cases:
            def hit(i: str, w: str) -> bool:  # full id, or course prefix
                return i == w or i.startswith(w + "-")
            unknown = [w for w in args.cases if not any(hit(i, w) for i in ids)]
            if unknown:
                raise SystemExit(f"unknown case id(s): {unknown}; see task/cases/index.json")
            ids = [i for i in ids if any(hit(i, w) for w in args.cases)]
        failed = []
        for cid in ids:
            try:
                case = load_case(cid)
                r = process(cid, case["task"], case["feedback"], mode, cut=True, fresh=fresh, out=out)
                show(r) if len(ids) == 1 else print(f"{cid}: {r.teacher_stance}, {len(r.items)} items")
            except Exception as e:  # one case must not stop --all
                failed.append(cid)
                err = step_path(out, cid, "error").with_suffix(".txt")
                err.parent.mkdir(parents=True, exist_ok=True)
                err.write_text(traceback.format_exc(), encoding="utf-8")
                print(f"{cid}: FAILED {type(e).__name__}: {str(e)[:150]}")
        print(f"\nsummary: {write_summary(out)}; failed: {failed or 'none'}")
    else:
        task_p, fb_p = resolve(args.task), resolve(args.feedback)
        cid = args.id or f"new-{task_p.parent.name}-{task_p.stem}"
        r = process(cid, task_p.read_text(encoding="utf-8"), fb_p.read_text(encoding="utf-8"), mode, cut=bool(args.id), fresh=fresh, out=out)
        write_summary(out)
        show(r)


if __name__ == "__main__":
    main()
