"""Extractor (mode=extractor): split the task's feedback into non-overlapping requests."""
from src.agents.common import load_prompt
from src.llm import call_llm
from src.schemas import ExtractorOut
from src.sections import SECTION_KEYS, format_struct
from src.text import is_verbatim

PROMPT = load_prompt("extractor")


def run_extractor(feedback: str, struct: dict[str, str]) -> ExtractorOut:
    user = f"<feedback>\n{feedback}\n</feedback>\n\n<proposal>\n{format_struct(struct)}\n</proposal>"

    def check(o: ExtractorOut) -> str | None:
        errs = []
        for it in o.items:
            if not is_verbatim(it.teacher_quote, feedback):
                errs.append(f"item {it.n}: teacher_quote is not verbatim from the feedback: {it.teacher_quote[:80]!r}")
            bad = [s for s in it.sections if s not in SECTION_KEYS]
            if bad:
                errs.append(f"item {it.n}: unknown section keys {bad}; allowed: {SECTION_KEYS}")
        return "; ".join(errs) or None

    out = call_llm("extractor", PROMPT, user, ExtractorOut, check)
    for i, it in enumerate(out.items, 1):
        it.n = i
    return out
