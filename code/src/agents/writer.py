"""Writer: texts for Chiron and the teacher from already-made decisions."""
import json

from src.agents.common import load_prompt
from src.llm import call_llm
from src.schemas import Item, JuryNote, OrgFeedback, WriterOut
from src.text import bullet_lines, sentence_count

PROMPT = load_prompt("writer")


def run_writer(org: OrgFeedback, items: list[Item], jury_notes: list[JuryNote]) -> WriterOut:
    grouped = {
        "chiron (revise)": [i.model_dump(exclude={"addressee"}) for i in items if i.addressee == "chiron"],
        "teacher (refuse / clarify)": [i.model_dump(exclude={"addressee"}) for i in items if i.addressee == "teacher"],
    }
    user = (
        f"<teacher_stance>{org.teacher_stance}</teacher_stance>\n\n"
        f"<feedback>\n{org.feedback}\n</feedback>\n\n"
        f"<items>\n{json.dumps(grouped, ensure_ascii=False, indent=1)}\n</items>\n\n"
        f"<jury_notes>\n{json.dumps([n.model_dump() for n in jury_notes], ensure_ascii=False, indent=1)}\n</jury_notes>"
    )
    has_revise = any(i.decision == "revise" for i in items)

    def check(o: WriterOut) -> str | None:
        errs = []
        if not o.to_teacher.strip():
            errs.append("to_teacher is empty")
        elif sentence_count(o.to_teacher) > 3:
            errs.append(f"to_teacher has {sentence_count(o.to_teacher)} sentences; at most 3")
        if has_revise and not (o.to_chiron or "").strip():
            errs.append("there are revise items but to_chiron is empty")
        if has_revise and o.to_chiron and len(bullet_lines(o.to_chiron)) > 5:
            errs.append(f"to_chiron has {len(bullet_lines(o.to_chiron))} lines; at most 5 bullets, one line each")
        return "; ".join(errs) or None

    out = call_llm("writer", PROMPT, user, WriterOut, check)
    if not has_revise:  # code enforces: no revise -> nothing for Chiron
        out.to_chiron = None
    return out
