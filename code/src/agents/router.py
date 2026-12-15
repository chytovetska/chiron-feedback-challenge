"""Router: cut this task's part of the feedback, classify the teacher's stance."""
from src.agents.common import load_prompt
from src.llm import call_llm
from src.schemas import OrgFeedback, RouterOut
from src.text import find_label, is_verbatim

PROMPT = load_prompt("router")


def run_router(feedback_raw: str, struct: dict[str, str], case_id: str, cut: bool) -> OrgFeedback:
    """cut=False (new pair without --id): the whole file is this task's feedback, only stance."""
    label = find_label(feedback_raw, case_id) if cut else None
    user = (
        f"<case_id>{case_id}</case_id>\n<cut>{'yes' if cut else 'no'}</cut>\n"
        f"<task_label_in_feedback>{label or 'not found'}</task_label_in_feedback>\n"
        f"<task_title>{struct['title']}</task_title>\n"
        f"<task_question>{struct['question']}</task_question>\n\n"
        f"<feedback>\n{feedback_raw}\n</feedback>"
    )

    def check(o: RouterOut) -> str | None:
        errs = []
        if cut and not o.fragments and o.teacher_stance != "requests_changes":
            errs.append("fragments is empty: if nothing can be tied to this task, the stance must be requests_changes")
        for i, f in enumerate(o.fragments if cut else []):
            if not is_verbatim(f, feedback_raw):
                errs.append(f"fragments[{i}] is not a verbatim substring of the feedback: {f[:80]!r}")
        if not is_verbatim(o.teacher_quote, feedback_raw):
            errs.append(f"teacher_quote is not a verbatim substring of the feedback: {o.teacher_quote[:80]!r}")
        return "; ".join(errs) or None

    out = call_llm("router", PROMPT, user, RouterOut, check)
    feedback = "\n\n".join(out.fragments) if cut else feedback_raw
    return OrgFeedback(
        id=case_id, teacher_stance=out.teacher_stance,
        feedback=feedback or feedback_raw, teacher_quote=out.teacher_quote,
    )
