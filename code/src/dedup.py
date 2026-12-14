"""Dedup (code): drop jury notes already covered by referee items, by (section, principle)."""
from src.schemas import Item, JuryNote


def dedup(jury: list[JuryNote], items: list[Item]) -> list[JuryNote]:
    covered = {(s, p) for it in items for s in it.sections for p in it.principles}
    seen, out = set(), []
    for n in jury:
        key = (n.section, n.principle)
        if key in covered or key in seen:
            continue
        seen.add(key)
        out.append(n)
    return out
