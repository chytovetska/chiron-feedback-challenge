# Jury vs eval errors

Flagged = jury returned at least one note (raw) / at least one note left after dedup against referee items (kept).
Error case = case listed in `eval/errors.md` for that mode. The jury never sees the feedback, so this measures
whether its independent principle check points at the cases where the pipeline later disagrees with the labels.

| run | cases | jury notes | flagged (raw) | flagged (kept) | eval error cases | precision raw | recall raw | precision kept | recall kept |
|---|---|---|---|---|---|---|---|---|---|
| direct | 25 | 12 | 9 | 7 | 5 | 2/9 = 0.22 | 2/5 = 0.40 | 1/7 = 0.14 | 1/5 = 0.20 |
| direct_sonnet_ref | 25 | 2 | 2 | 2 | 2 | 0/2 = 0.00 | 0/2 = 0.00 | 0/2 = 0.00 | 0/2 = 0.00 |

## direct
- ChironTest1-A01: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest1-A04: jury 0 note(s), 0 after dedup; eval error: yes
- ChironTest1-A06: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest3-A22: jury 3 note(s), 2 after dedup; eval error: yes
- ChironTest3-A25: jury 2 note(s), 2 after dedup; eval error: no
- ChironTest3-A26: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest4-A02: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest4-A06: jury 1 note(s), 0 after dedup; eval error: yes
- ChironTest5-A02: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest5-A04: jury 0 note(s), 0 after dedup; eval error: yes
- ChironTest5-A05: jury 1 note(s), 0 after dedup; eval error: no
- ChironTest5-A06: jury 0 note(s), 0 after dedup; eval error: yes

## direct_sonnet_ref
- ChironTest3-A22: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest4-A06: jury 1 note(s), 1 after dedup; eval error: no
- ChironTest5-A04: jury 0 note(s), 0 after dedup; eval error: yes
- ChironTest5-A06: jury 0 note(s), 0 after dedup; eval error: yes
