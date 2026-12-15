"""Baseline: one strong-model call per case (task + full feedback + CHIRON.md)."""
import argparse

from src.llm import call_llm
from src.schemas import Result, set_addressees
from src.store import CODE_DIR, REPO_DIR, cached_step, load_case, load_index, save_result, write_summary

PROMPT = (CODE_DIR / "prompts" / "baseline.md").read_text(encoding="utf-8")
CHIRON = (REPO_DIR / "CHIRON.md").read_text(encoding="utf-8")
MODE = "baseline"


def run_case(case_id: str, fresh: bool = False) -> Result:
    case = load_case(case_id)
    user = (
        f"<chiron_principles>\n{CHIRON}\n</chiron_principles>\n\n"
        f"<case_id>{case_id}</case_id>\n\n"
        f"<proposal>\n{case['task']}\n</proposal>\n\n"
        f"<feedback>\n{case['feedback']}\n</feedback>"
    )
    res = cached_step(MODE, case_id, "baseline", lambda: call_llm("baseline", PROMPT, user, Result), Result,
                      fresh=fresh)
    res.id = case_id
    set_addressees(res.items)
    save_result(MODE, res)
    return res


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--id", nargs="+", help="case id(s)")
    g.add_argument("--all", action="store_true")
    p.add_argument("--fresh", action="store_true", help="recompute despite the cached answer")
    args = p.parse_args()
    ids = [c["id"] for c in load_index()] if args.all else args.id
    for i in ids:
        try:
            r = run_case(i, args.fresh)
            print(f"{i}: {r.teacher_stance}, {len(r.items)} items")
        except Exception as e:  # keep going; cache lets a re-run resume
            print(f"{i}: FAILED {type(e).__name__}: {str(e)[:200]}")
    write_summary(MODE)
