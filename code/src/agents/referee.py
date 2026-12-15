"""Referee: decision revise|refuse|clarify per request (extractor mode: per item; direct: per case)."""
import json

from src.agents.common import load_prompt
from src.llm import call_llm
from src.principles import PRINCIPLES, principles_legend
from src.schemas import ExtItem, Item, PillarMap, RefereeDirect
from src.sections import SECTION_KEYS, format_struct
from src.text import is_verbatim, sentence_count, word_count

BASE = load_prompt("referee").replace("{principles}", principles_legend())
PROMPT_ITEM = BASE + "\n\n" + load_prompt("referee_item")
PROMPT_DIRECT = BASE + "\n\n" + load_prompt("referee_direct")


def _item_errors(it: Item, feedback: str, task_md: str) -> list[str]:
    errs = []
    if not is_verbatim(it.evidence.teacher_quote, feedback):
        errs.append(f"item {it.n}: evidence.teacher_quote is not verbatim from the feedback: {it.evidence.teacher_quote[:80]!r}")
    pq = it.evidence.proposal_quote
    if pq and not is_verbatim(pq, task_md):
        errs.append(f"item {it.n}: evidence.proposal_quote is not verbatim from the proposal: {pq[:80]!r}")
    if it.decision == "refuse" and (not pq or not it.principles):
        errs.append(f"item {it.n}: refuse needs principles and a proposal_quote of the broken section")
    bad_p = [p for p in it.principles if p not in PRINCIPLES]
    if bad_p:
        errs.append(f"item {it.n}: unknown principle keys {bad_p}; allowed: {list(PRINCIPLES)}")
    if word_count(it.request) > 15:
        errs.append(f"item {it.n}: request has {word_count(it.request)} words; at most 15")
    if sentence_count(it.reason) > 1:
        errs.append(f"item {it.n}: reason has {sentence_count(it.reason)} sentences; exactly one")
    bad_s = [s for s in it.sections if s not in SECTION_KEYS]
    if bad_s:
        errs.append(f"item {it.n}: unknown section keys {bad_s}")
    return errs


def _context(feedback: str, struct: dict[str, str], pillar: PillarMap, hints=frozenset()) -> str:
    return (
        f"<feedback>\n{feedback}\n</feedback>\n\n"
        f"<proposal>\n{format_struct(struct, hints)}\n</proposal>\n\n"
        f"<pillar_map>\n{json.dumps(pillar.model_dump()['map'], ensure_ascii=False, indent=1)}\n</pillar_map>"
    )


def referee_item(item: ExtItem, feedback: str, struct: dict[str, str], pillar: PillarMap, task_md: str) -> Item:
    user = f"<item>\n{item.model_dump_json()}\n</item>\n\n" + _context(feedback, struct, pillar, set(item.sections))

    def check(o: Item) -> str | None:
        return "; ".join(_item_errors(o, feedback, task_md)) or None

    out = call_llm("referee", PROMPT_ITEM, user, Item, check)
    out.n = item.n
    return out


def referee_direct(feedback: str, struct: dict[str, str], pillar: PillarMap, task_md: str) -> list[Item]:
    def check(o: RefereeDirect) -> str | None:
        return "; ".join(e for it in o.items for e in _item_errors(it, feedback, task_md)) or None

    return call_llm("referee", PROMPT_DIRECT, _context(feedback, struct, pillar), RefereeDirect, check).items
