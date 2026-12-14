"""Run split_task over all cases and report section counts / gaps."""
from src.store import REPO_DIR, load_index
from src.sections import SECTION_KEYS, split_task

seen, bad = set(), 0
for c in load_index():
    if c["assignment"] in seen:
        continue
    seen.add(c["assignment"])
    s = split_task((REPO_DIR / c["assignment"]).read_text(encoding="utf-8"))
    empty = [k for k in SECTION_KEYS if not s[k]]
    n = len(SECTION_KEYS) - len(empty)
    hdr = "ok" if s["title"] and s["course"] else "MISSING HEADER"
    flag = "" if n == 16 and hdr == "ok" else "  <-- !!"
    bad += bool(flag)
    print(f"{c['id']:<18} sections={n:>2} header={hdr} empty={empty or '-'}{flag}")
print(f"\n{len(seen)} tasks, {bad} with problems")
