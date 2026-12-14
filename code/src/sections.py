"""Struct script: split a Chiron proposal into its 16 fixed sections (no LLM).

Each section starts at a line beginning with a known bold heading, e.g.
`**The question.**` or the quoted block `> **DATA**`. The section text is the
verbatim text after the heading up to the next known heading. Header
(`# title` + course line) goes into `title` and `course`, outside the 16.
"""
import re

# heading as written in the proposal -> key (order = order in proposals)
HEADINGS: dict[str, str] = {
    "The question.": "question",
    "The outcome and its test.": "outcome_and_test",
    "DATA": "data",
    "Grade weight.": "grade_weight",
    "Dates.": "dates",
    "Weekly log.": "weekly_log",
    "The system.": "system",
    "The agents and prompts.": "agents_and_prompts",
    "The eval set.": "eval_set",
    "The held-out check.": "held_out_check",
    "The gap.": "gap",
    "The hand-in.": "hand_in",
    "The rails.": "rails",
    "The build.": "build",
    "The check.": "check",
    "Rubric (graded on the log).": "rubric",
}
SECTION_KEYS = list(HEADINGS.values())

_HEADING_RE = re.compile(
    r"^(?:> )?\*\*(" + "|".join(re.escape(h) for h in HEADINGS) + r")\*\*[ \t]*",
    re.M,
)


def split_task(md: str) -> dict[str, str]:
    """Return {title, course, <16 section keys>}. Missing sections -> ''."""
    out = {"title": "", "course": ""}
    out.update({k: "" for k in SECTION_KEYS})

    matches = list(_HEADING_RE.finditer(md))
    header = md[: matches[0].start()] if matches else md
    lines = [l.strip() for l in header.splitlines() if l.strip()]
    for l in lines:
        if l.startswith("# ") and not out["title"]:
            out["title"] = l[2:].strip()
        elif not out["course"]:
            out["course"] = l

    for m, nxt in zip(matches, matches[1:] + [None]):
        key = HEADINGS[m.group(1)]
        text = md[m.end() : nxt.start() if nxt else len(md)].strip()
        # quoted DATA block: drop the bare '>' left right after the heading
        if key == "data":
            text = re.sub(r"^>\s*\n", "", text)
        out[key] = (out[key] + "\n\n" + text).strip() if out[key] else text
    return out


def format_struct(s: dict[str, str], hints: set[str] | frozenset = frozenset()) -> str:
    """Struct as tagged text for prompts; sections in `hints` get hint="true"."""
    parts = [f"<title>{s['title']}</title>", f"<course>{s['course']}</course>"]
    for k in SECTION_KEYS:
        h = ' hint="true"' if k in hints else ""
        parts.append(f'<section key="{k}"{h}>\n{s[k]}\n</section>')
    return "\n".join(parts)
