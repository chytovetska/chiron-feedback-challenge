"""Text normalization for verbatim-quote checks."""
import re

_TRANS = str.maketrans({
    "’": "'", "‘": "'", "ʼ": "'", "`": "'",
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "–": "-", "—": "-", "‑": "-", " ": " ",
})


# Cyrillic letters that look like Latin ones (teachers type "А02" with a Cyrillic А)
_HOMO = str.maketrans("АВСЕНКМОРТХавсенкмортх", "ABCEHKMOPTXabcehkmoptx")


def norm(s: str) -> str:
    """Lenient form for substring checks: drops markdown quote prefixes and bold/italic
    markers, unifies quotes/dashes, collapses whitespace, casefolds."""
    s = re.sub(r"(?m)^\s*>\s?", "", s)
    s = s.replace("**", "").replace("*", "").replace("…", "...")
    s = s.translate(_TRANS).translate(_HOMO)
    return re.sub(r"\s+", " ", s).strip().casefold()


def is_verbatim(quote: str, source: str) -> bool:
    """True if `quote` (non-empty) occurs in `source` after normalization."""
    q = norm(quote)
    return bool(q) and q in norm(source)


def word_count(s: str) -> int:
    return len(s.split())


def bullet_lines(s: str) -> list[str]:
    return [l for l in s.splitlines() if l.strip()]


def norm_label(s: str) -> str:
    """Task label in one form: Cyrillic look-alikes -> Latin, upper case, no spaces,
    no leading zeros: "а 02", "А2", "a02", "A02" -> "A2"."""
    s = re.sub(r"\s+", "", s.translate(_HOMO)).upper()
    m = re.fullmatch(r"([A-Z]+)0*(\d+)", s)
    return f"{m[1]}{m[2]}" if m else s


# a label in the text: upper-case letter (+ optional space) or lower-case letter, then 1-3 digits;
# lower case only without a space, so the conjunction "а 2 тижні" is not read as A2
_LABEL_RE = re.compile(r"(?<!\w)(?:[A-ZА-ЯІЇЄ]\s?|[a-zа-яіїє])\d{1,3}(?!\d)")


def find_label(feedback: str, case_id: str) -> str | None:
    """How this case's task label is actually written in the feedback (e.g. "А02" with a
    Cyrillic А for case ChironTest6-A02), or None if the feedback has no such label."""
    want = norm_label(case_id.rsplit("-", 1)[-1])
    for m in _LABEL_RE.finditer(feedback):
        if norm_label(m.group()) == want:
            return m.group()
    return None


def sentence_count(s: str) -> int:
    return len(re.findall(r"[.!?]+(?=\s|$)", s.strip())) or (1 if s.strip() else 0)
