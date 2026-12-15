"""Eval: compare results/{extractor,direct,baseline}/ with labels.json.

labels.json: {id: {teacher_stance, items: [{request, decision}]}}
Item matching: --match llm (matcher agent, light model; default) or fuzzy (text similarity).
Many-to-one: one label item may match several predicted items (the system split one request
into parts); each predicted item matches at most one label. A label is scored by the dominant
(majority) decision of its group; a group with conflicting decisions is reported as `mixed`
(a revise fragment inside a refuse still leaks into the letters).
Matching is saved to eval/matching_m2o/<mode>/<id>.json.
Outputs: eval/eval_summary.csv (per mode) and eval/errors.md (per mode, per case).
"""
import argparse
import csv
import json
from collections import Counter
from difflib import SequenceMatcher

from src.agents.common import load_prompt
from src.llm import call_llm
from src.schemas import MatchOut
from src.store import out_root, results_dir

MODES = ["extractor", "direct", "direct_sonnet_ref", "baseline", "baseline_sonnet"]


def match_llm(label: list[dict], pred: list[dict]) -> list[tuple[int, int]]:
    if not label or not pred:
        return []
    fmt = lambda xs: "\n".join(f"{i}. {x['request']}" for i, x in enumerate(xs, 1))  # noqa: E731
    user = f"<label>\n{fmt(label)}\n</label>\n\n<predicted>\n{fmt(pred)}\n</predicted>"

    def check(o: MatchOut) -> str | None:
        ls, ps = [p.label_n for p in o.pairs], [p.pred_n for p in o.pairs]
        if any(not 1 <= n <= len(label) for n in ls) or any(not 1 <= n <= len(pred) for n in ps):
            return f"indices out of range (label 1..{len(label)}, predicted 1..{len(pred)})"
        if len(set(ps)) != len(ps):
            return "a predicted item is used more than once"
        return None

    return [(p.label_n - 1, p.pred_n - 1) for p in call_llm("matcher", load_prompt("matcher"), user, MatchOut, check).pairs]


def match_fuzzy(label: list[dict], pred: list[dict], threshold: float = 0.3) -> list[tuple[int, int]]:
    cand = sorted(((SequenceMatcher(None, l["request"].lower(), p["request"].lower()).ratio(), i, j)
                   for i, l in enumerate(label) for j, p in enumerate(pred)), reverse=True)
    used_p, pairs = set(), []
    for s, i, j in cand:  # each predicted item goes to its most similar label
        if s >= threshold and j not in used_p:
            used_p.add(j), pairs.append((i, j))
    return pairs


def dominant(decisions: list[str]) -> str:
    """Majority decision of a group; a tie between the top decisions -> 'tie'."""
    top = Counter(decisions).most_common()
    return "tie" if len(top) > 1 and top[0][1] == top[1][1] else top[0][0]


def legacy_stance(res: dict) -> dict:
    """Old results may carry the removed stance "unclear". Count it as
    requests_changes with one clarify item, the way the pipeline answers such feedback now."""
    if res.get("teacher_stance") == "unclear":
        res = {**res, "teacher_stance": "requests_changes"}
        if not res.get("items"):
            q = res.get("to_teacher") or "Clarify what the teacher wants."
            res["items"] = [{"n": 1, "request": q, "decision": "clarify", "reason": "legacy stance: intent not clear"}]
    return res


def evaluate(labels: dict, how: str) -> None:
    edir = out_root() / "eval"
    rows, md = [], ["# Eval errors\n"]
    for mode in MODES:
        rdir = results_dir(mode)
        if not rdir.exists():
            continue
        st_ok = n_cases = matched = dec_ok = missed = extra = no_result = mixed = split = 0
        md.append(f"## {mode}\n")
        for cid, lab in labels.items():
            rp = rdir / f"{cid}.json"
            if not rp.exists():
                no_result += 1
                md.append(f"### {cid}\n- no result\n")
                continue
            res = json.loads(rp.read_text(encoding="utf-8"))
            res = legacy_stance(res)
            n_cases += 1
            errs = []
            if res["teacher_stance"] == lab["teacher_stance"]:
                st_ok += 1
            else:
                errs.append(f"- stance: label `{lab['teacher_stance']}` vs predicted `{res['teacher_stance']}`")
            L, P = lab.get("items", []), res.get("items", [])
            mp = edir / "matching_m2o" / mode / f"{cid}.json"
            # cache is valid only for the same label and predicted requests (labels get edited)
            key = {"label": [x["request"] for x in L], "pred": [x["request"] for x in P]}
            cached = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else None
            if isinstance(cached, dict) and {k: cached.get(k) for k in key} == key:
                pairs = [tuple(x) for x in cached["pairs"]]
            else:
                pairs = match_llm(L, P) if how == "llm" else match_fuzzy(L, P)
                mp.parent.mkdir(parents=True, exist_ok=True)
                mp.write_text(json.dumps({**key, "pairs": pairs}, ensure_ascii=False, indent=1), encoding="utf-8")
            groups: dict[int, list[int]] = {}
            for i, j in pairs:
                groups.setdefault(i, []).append(j)
            for i, js in sorted(groups.items()):
                matched += 1
                split += len(js) - 1
                decs = [P[j]["decision"] for j in js]
                dom = dominant(decs)
                if len(set(decs)) > 1:
                    mixed += 1
                    errs.append(f"- mixed: {L[i]['request']} split into {len(js)} items: "
                                + ", ".join(f"#{P[j].get('n', j + 1)} {P[j]['decision']}" for j in js)
                                + f" (label `{L[i]['decision']}`, dominant `{dom}`)")
                if dom == L[i]["decision"]:
                    dec_ok += 1
                else:
                    reasons = " | ".join(P[j].get("reason", "") for j in js if P[j]["decision"] != L[i]["decision"])
                    errs.append(f"- decision: label `{L[i]['decision']}` vs predicted `{dom}` — "
                                f"{L[i]['request']}  \n  model reason: {reasons}")
            mi = [L[i] for i in range(len(L)) if i not in {a for a, _ in pairs}]
            ex = [P[j] for j in range(len(P)) if j not in {b for _, b in pairs}]
            missed += len(mi)
            extra += len(ex)
            errs += [f"- missed: {x['request']} (label `{x['decision']}`)" for x in mi]
            errs += [f"- extra: {x['request']} (predicted `{x['decision']}`)" for x in ex]
            if errs:
                md.append(f"### {cid}\n" + "\n".join(errs) + "\n")
        rows.append({
            "mode": mode, "cases": n_cases, "no_result": no_result,
            "stance_acc": round(st_ok / n_cases, 3) if n_cases else "",
            "decision_acc": round(dec_ok / matched, 3) if matched else "",
            "matched": matched, "mixed_groups": mixed, "split_items": split,
            "missed_items": missed, "extra_items": extra,
        })
    edir.mkdir(parents=True, exist_ok=True)
    with open(edir / "eval_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["mode"])
        w.writeheader()
        w.writerows(rows)
    (edir / "errors.md").write_text("\n".join(md), encoding="utf-8")
    print(f"wrote {edir / 'eval_summary.csv'} and {edir / 'errors.md'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--labels", default="labels.json")
    p.add_argument("--match", choices=["llm", "fuzzy"], default="llm")
    a = p.parse_args()
    evaluate(json.loads(open(a.labels, encoding="utf-8").read()), a.match)
