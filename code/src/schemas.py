"""Pydantic schemas: final result (architecture_v4.md, section 3) and per-agent outputs."""
from typing import Literal

from pydantic import BaseModel, Field

from src.principles import PrincipleKey

Stance = Literal["approve", "decline", "requests_changes"]  # intent not clear -> requests_changes + one clarify item
Decision = Literal["revise", "refuse", "clarify"]


# ------------------------------------------------------------------ final result
class Evidence(BaseModel):
    teacher_quote: str = Field(description="verbatim words from the teacher's feedback")
    proposal_quote: str = Field(description="verbatim words from the task proposal ('' if none)")


class Item(BaseModel):
    n: int
    request: str = Field(description="one change the teacher asks for")
    sections: list[str] = Field(default_factory=list, description="affected proposal section keys")
    principles: list[str] = Field(default_factory=list, description="Chiron principle keys involved")
    decision: Decision
    addressee: Literal["chiron", "teacher"] | None = Field(
        default=None, description="set by code: revise -> chiron, refuse/clarify -> teacher"
    )
    reason: str = Field(description="one sentence")
    evidence: Evidence


class JuryNote(BaseModel):
    section: str
    principle: PrincipleKey
    issue: str
    proposal_quote: str


class Result(BaseModel):
    id: str
    teacher_stance: Stance
    items: list[Item] = Field(default_factory=list)
    to_chiron: str | None = None
    to_teacher: str | None = ""
    jury_notes: list[JuryNote] = Field(default_factory=list)


class OrgFeedback(Result):
    """Router output = skeleton of the result + this task's feedback cut (kept in the result
    so it is visible which teacher words the decisions rest on)."""
    feedback: str = ""
    teacher_quote: str = ""
    to_teacher: str | None = None


def set_addressees(items: list[Item]) -> list[Item]:
    for i, it in enumerate(items, 1):
        it.n = i
        it.addressee = "chiron" if it.decision == "revise" else "teacher"
    return items


# ------------------------------------------------------------------ agent outputs
class RouterOut(BaseModel):
    teacher_stance: Stance
    fragments: list[str] = Field(
        default_factory=list,
        description="verbatim fragments of the feedback about this task, incl. general remarks, in order",
    )
    teacher_quote: str = Field(description="verbatim words that show the stance")


class ExtItem(BaseModel):
    n: int
    request: str
    teacher_quote: str
    sections: list[str] = Field(default_factory=list)


class ExtractorOut(BaseModel):
    items: list[ExtItem] = Field(default_factory=list)


class PillarEntry(BaseModel):
    principle: PrincipleKey
    sections: list[str] = Field(default_factory=list)
    proposal_quote: str = ""


class PillarMap(BaseModel):
    map: list[PillarEntry]


class RefereeDirect(BaseModel):
    items: list[Item] = Field(default_factory=list)


class WriterOut(BaseModel):
    to_chiron: str | None = None
    to_teacher: str


class JuryOut(BaseModel):
    notes: list[JuryNote] = Field(default_factory=list)


class MatchPair(BaseModel):
    label_n: int
    pred_n: int


class MatchOut(BaseModel):
    pairs: list[MatchPair] = Field(default_factory=list)
