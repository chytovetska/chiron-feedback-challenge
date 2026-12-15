"""Pillar identifier: map Chiron principles -> proposal sections. Cached per task."""
import hashlib
import json

from src.agents.common import load_prompt
from src.llm import call_llm
from src.principles import PRINCIPLES, principles_legend
from src.schemas import PillarMap
from src.sections import SECTION_KEYS, format_struct
from src.store import TASK_DIR, out_root
from src.text import is_verbatim

PROMPT = load_prompt("pillar")
CHIRON = (TASK_DIR / "CHIRON.md").read_text(encoding="utf-8")


def cache_path(task_md: str, task_key: str | None):
    key = task_key or "sha1-" + hashlib.sha1(task_md.encode()).hexdigest()[:12]
    return out_root() / "cache" / "pillar" / f"{key}.json"


def run_pillar(task_md: str, struct: dict[str, str], task_key: str | None = None, fresh: bool = False) -> PillarMap:
    """task_key: case id for the cache file name; None (new pair) -> hash of the task text.
    fresh=True recomputes and overwrites the cached map."""
    path = cache_path(task_md, task_key)
    if path.exists() and not fresh:
        return PillarMap.model_validate_json(path.read_text(encoding="utf-8"))

    user = (
        f"<chiron_principles>\n{CHIRON}\n</chiron_principles>\n\n"
        f"<principle_keys>\n{principles_legend()}\n</principle_keys>\n\n"
        f"<proposal>\n{format_struct(struct)}\n</proposal>"
    )

    def check(o: PillarMap) -> str | None:
        errs = []
        got = [e.principle for e in o.map]
        missing = [k for k in PRINCIPLES if k not in got]
        dup = {k for k in got if got.count(k) > 1}
        if missing:
            errs.append(f"missing principles: {missing}")
        if dup:
            errs.append(f"principles listed more than once: {sorted(dup)}")
        for e in o.map:
            bad = [s for s in e.sections if s not in SECTION_KEYS]
            if bad:
                errs.append(f"{e.principle}: unknown section keys {bad}")
            if e.sections and not is_verbatim(e.proposal_quote, task_md):
                errs.append(f"{e.principle}: proposal_quote is not verbatim from the proposal: {e.proposal_quote[:80]!r}")
        return "; ".join(errs) or None

    out = call_llm("pillar", PROMPT, user, PillarMap, check)
    for e in out.map:
        if not e.sections:
            e.proposal_quote = ""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    return out
