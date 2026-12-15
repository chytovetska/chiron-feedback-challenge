"""Jury (extra): independent explicit principle violations in the task. Never sees feedback,
never changes Referee decisions."""
from src.agents.common import load_prompt
from src.llm import call_llm
from src.principles import principles_legend
from src.schemas import JuryOut
from src.sections import SECTION_KEYS, format_struct
from src.store import TASK_DIR
from src.text import is_verbatim

PROMPT = load_prompt("jury").replace("{principles}", principles_legend())
CHIRON = (TASK_DIR / "CHIRON.md").read_text(encoding="utf-8")


def run_jury(task_md: str, struct: dict[str, str]) -> JuryOut:
    user = (
        f"<chiron_principles>\n{CHIRON}\n</chiron_principles>\n\n"
        f"<proposal>\n{format_struct(struct)}\n</proposal>"
    )

    def check(o: JuryOut) -> str | None:
        errs = []
        for i, n in enumerate(o.notes):
            if n.section not in SECTION_KEYS:
                errs.append(f"notes[{i}]: unknown section key {n.section!r}")
            if not is_verbatim(n.proposal_quote, task_md):
                errs.append(f"notes[{i}]: proposal_quote is not verbatim from the proposal: {n.proposal_quote[:80]!r}")
        return "; ".join(errs) or None

    return call_llm("jury", PROMPT, user, JuryOut, check)
