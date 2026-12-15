"""Pipeline (architecture_v4.md, section 1):
struct -> router -> approve/decline -> writer
                  -> requests_changes -> [extractor] -> referee -> writer
pillar and jury start in parallel with the router. Every step: runs/<mode>/<id>/<step>.json
(existing step files are reused, so a failed run resumes where it stopped)."""
from concurrent.futures import ThreadPoolExecutor

from src.agents.extractor import run_extractor
from src.agents.jury import run_jury
from src.agents.pillar import run_pillar
from src.agents.referee import referee_direct, referee_item
from src.agents.router import run_router
from src.agents.writer import run_writer
from src.dedup import dedup
from src.llm import load_config
from src.schemas import Evidence, ExtractorOut, Item, JuryOut, OrgFeedback, PillarMap, RefereeDirect, WriterOut, set_addressees
from src.sections import split_task
from src.store import cached_step, save_result, save_step


EMPTY_REQUEST = "Фідбек порожній: що викладач хоче зробити з цим завданням?"
EMPTY_TO_TEACHER = ("Відгук надійшов порожнім. Що зробити з цим завданням: взяти як є, "
                    "змінити (що саме) чи не брати?")


def empty_feedback_result(case_id: str) -> OrgFeedback:
    """Empty or whitespace-only feedback: requests_changes + one clarify item, decided by code."""
    org = OrgFeedback(id=case_id, teacher_stance="requests_changes", feedback="", teacher_quote="")
    org.items = set_addressees([Item(
        n=1, decision="clarify", request=EMPTY_REQUEST,
        reason="The feedback file is empty, so there is nothing to decide on.",
        evidence=Evidence(teacher_quote="", proposal_quote=""))])
    org.to_chiron, org.to_teacher = None, EMPTY_TO_TEACHER
    return org


def process(case_id: str, task_md: str, feedback_raw: str, mode: str, cut: bool,
            fresh: frozenset[str] = frozenset(), out: str | None = None) -> OrgFeedback:
    """fresh: step names to recompute despite the cache (referee also covers referee_<n>).
    out: folder name for runs/ and results/ (default: mode), e.g. direct_sonnet_ref."""
    logic_mode, mode = mode, out or mode
    def step(name, fn, schema=None):
        return cached_step(mode, case_id, name, fn, schema, fresh=name.split("_")[0] in fresh)
    struct = split_task(task_md)
    save_step(mode, case_id, "struct", struct)
    if not feedback_raw.strip():  # no model calls at all (no pillar/jury either)
        org = empty_feedback_result(case_id)
        save_step(mode, case_id, "router", org)
        save_result(mode, org)
        return org
    jury_on = str(load_config().get("jury", "on")).lower() in ("on", "true")

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_pillar = pool.submit(step, "pillar", lambda: run_pillar(task_md, struct, case_id if cut else None, fresh="pillar" in fresh), PillarMap)
        f_jury = pool.submit(step, "jury", lambda: run_jury(task_md, struct), JuryOut) if jury_on else None
        org = step("router", lambda: run_router(feedback_raw, struct, case_id, cut), OrgFeedback)

        items: list[Item] = []
        if org.teacher_stance == "requests_changes":
            pillar = f_pillar.result()
            if logic_mode == "extractor":
                ext = step("extractor", lambda: run_extractor(org.feedback, struct), ExtractorOut)
                for it in ext.items:
                    items.append(step(f"referee_{it.n}",
                                      lambda it=it: referee_item(it, org.feedback, struct, pillar, task_md), Item))
            else:
                items = step("referee",
                             lambda: RefereeDirect(items=referee_direct(org.feedback, struct, pillar, task_md)),
                             RefereeDirect).items
            set_addressees(items)
            save_step(mode, case_id, "referee_all", RefereeDirect(items=items))
        jury = f_jury.result().notes if f_jury else []

    org.items = items
    org.jury_notes = dedup(jury, items)
    w = step("writer", lambda: run_writer(org, items, org.jury_notes), WriterOut)
    org.to_chiron, org.to_teacher = w.to_chiron, w.to_teacher
    save_result(mode, org)
    return org
