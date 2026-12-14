"""Text normalization for verbatim-quote checks."""
import re

_TRANS = str.maketrans({
    "’": "'", "‘": "'", "ʼ": "'", "`": "'",
    "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "–": "-", "—": "-", "‑": "-", " ": " ",
})


def norm(s: str) -> str:
    """Lenient form for substring checks: drops markdown quote prefixes and bold/italic
    markers, unifies quotes/dashes, collapses whitespace, casefolds."""
    s = re.sub(r"(?m)^\s*>\s?", "", s)
    s = s.replace("**", "").replace("*", "").replace("…", "...")
    s = s.translate(_TRANS)
    return re.sub(r"\s+", " ", s).strip().casefold()


def is_verbatim(quote: str, source: str) -> bool:
    """True if `quote` (non-empty) occurs in `source` after normalization."""
    q = norm(quote)
    return bool(q) and q in norm(source)


def sentence_count(s: str) -> int:
    return len(re.findall(r"[.!?]+(?=\s|$)", s.strip())) or (1 if s.strip() else 0)
