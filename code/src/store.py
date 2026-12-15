"""Case loading and per-step run artifacts."""
import csv
import json
from pathlib import Path
from typing import Callable

from pydantic import BaseModel

CODE_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = CODE_DIR.parent
TASK_DIR = REPO_DIR / "task"            # the assignment: CHIRON.md, INSTRUCTIONS.md, cases/
CASES_INDEX = TASK_DIR / "cases" / "index.json"  # paths inside are relative to TASK_DIR


def out_root() -> Path:
    """Where runs/, results/, cache/ live. Mock provider writes to _mock/ so fixture
    answers never mix with (or get cached as) real model output."""
    from src.llm import load_config

    return CODE_DIR / "_mock" if load_config()["provider"] == "mock" else CODE_DIR


def load_index() -> list[dict]:
    return json.loads(CASES_INDEX.read_text(encoding="utf-8"))


def load_case(case_id: str) -> dict:
    """Return {id, task, feedback} with file contents loaded."""
    for c in load_index():
        if c["id"] == case_id:
            return {
                "id": c["id"],
                "task": (TASK_DIR / c["assignment"]).read_text(encoding="utf-8"),
                "feedback": (TASK_DIR / c["feedback"]).read_text(encoding="utf-8"),
            }
    raise KeyError(f"case not found: {case_id}")


def step_path(mode: str, case_id: str, step: str) -> Path:
    return out_root() / "runs" / mode / case_id / f"{step}.json"


def save_step(mode: str, case_id: str, step: str, obj) -> Path:
    """Write runs/<mode>/<id>/<step>.json."""
    if isinstance(obj, BaseModel):
        obj = obj.model_dump()
    path = step_path(mode, case_id, step)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def cached_step(mode: str, case_id: str, step: str, fn: Callable, schema: type[BaseModel] | None = None,
                fresh: bool = False):
    """Resume support: if runs/<mode>/<id>/<step>.json exists, load it (validated
    into `schema` if given) and skip `fn`; otherwise run `fn()`, save, return it.
    fresh=True ignores (and overwrites) the cached file, e.g. after a prompt change."""
    path = step_path(mode, case_id, step)
    if path.exists() and not fresh:
        data = json.loads(path.read_text(encoding="utf-8"))
        return schema.model_validate(data) if schema else data
    obj = fn()
    save_step(mode, case_id, step, obj)
    return obj


def results_dir(mode: str) -> Path:
    return out_root() / "results" / mode


def save_result(mode: str, result: BaseModel) -> Path:
    d = results_dir(mode)
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{result.id}.json"
    p.write_text(json.dumps(result.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def write_summary(mode: str) -> Path:
    """results/<mode>/summary.csv: id, teacher_stance, n_items, revise, refuse, clarify."""
    d = results_dir(mode)
    rows = []
    for p in sorted(d.glob("*.json")):
        r = json.loads(p.read_text(encoding="utf-8"))
        dec = [it["decision"] for it in r.get("items", [])]
        rows.append([r["id"], r["teacher_stance"], len(dec),
                     dec.count("revise"), dec.count("refuse"), dec.count("clarify")])
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "teacher_stance", "n_items", "revise", "refuse", "clarify"])
        w.writerows(rows)
    return d / "summary.csv"
