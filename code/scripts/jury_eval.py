"""Does the jury point at the cases where the pipeline went wrong?

flagged case  = jury returned >= 1 note (runs/<mode>/<id>/jury.json, before dedup)
flagged_kept  = >= 1 note left after dedup against referee items (results/<mode>/<id>.json jury_notes)
error case    = case listed under the mode in eval/errors.md (any stance/decision/missed/extra/mixed error)
precision = |flagged & error| / |flagged|, recall = |flagged & error| / |error|

Usage (from code/): python scripts/jury_eval.py direct direct_sonnet_ref  -> eval/jury.md
"""
import json
import re
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]


def error_cases(mode: str) -> set[str]:
    cur, out = None, set()
    for line in (CODE / "eval/errors.md").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"^## (\S+)\s*$", line):
            cur = m[1]
        elif (m := re.match(r"^### (\S+)", line)) and cur == mode:
            out.add(m[1])
    return out


def row(mode: str) -> tuple[dict, list[str]]:
    ids = sorted(p.stem for p in (CODE / "results" / mode).glob("ChironTest*.json"))
    raw = {i: json.loads((CODE / "runs" / mode / i / "jury.json").read_text())["notes"] for i in ids}
    kept = {i: json.loads((CODE / "results" / mode / f"{i}.json").read_text()).get("jury_notes") or [] for i in ids}
    err = error_cases(mode) & set(ids)

    def pr(flag: set[str]) -> tuple[str, str]:
        tp = len(flag & err)
        p = f"{tp}/{len(flag)} = {tp / len(flag):.2f}" if flag else "n/a"
        r = f"{tp}/{len(err)} = {tp / len(err):.2f}" if err else "n/a"
        return p, r

    f_raw = {i for i in ids if raw[i]}
    f_kept = {i for i in ids if kept[i]}
    p1, r1 = pr(f_raw)
    p2, r2 = pr(f_kept)
    stats = dict(mode=mode, cases=len(ids), notes=sum(map(len, raw.values())), flagged=len(f_raw),
                 flagged_kept=len(f_kept), errors=len(err), p_raw=p1, r_raw=r1, p_kept=p2, r_kept=r2)
    detail = [f"- {i}: jury {len(raw[i])} note(s), {len(kept[i])} after dedup; eval error: {'yes' if i in err else 'no'}"
              for i in ids if raw[i] or i in err]
    return stats, detail


def main(modes: list[str]) -> None:
    lines = ["# Jury vs eval errors", "",
             "Flagged = jury returned at least one note (raw) / at least one note left after dedup against referee items (kept).",
             "Error case = case listed in `eval/errors.md` for that mode. The jury never sees the feedback, so this measures",
             "whether its independent principle check points at the cases where the pipeline later disagrees with the labels.", "",
             "| run | cases | jury notes | flagged (raw) | flagged (kept) | eval error cases | precision raw | recall raw | precision kept | recall kept |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    details = []
    for m in modes:
        s, d = row(m)
        lines.append(f"| {m} | {s['cases']} | {s['notes']} | {s['flagged']} | {s['flagged_kept']} | {s['errors']} | "
                     f"{s['p_raw']} | {s['r_raw']} | {s['p_kept']} | {s['r_kept']} |")
        details += ["", f"## {m}", *d]
    text = "\n".join(lines + details) + "\n"
    (CODE / "eval/jury.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:] or ["direct", "direct_sonnet_ref"])
