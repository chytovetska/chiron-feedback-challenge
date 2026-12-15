# Chiron feedback agent

A teacher reads a task proposal written by Chiron and sends feedback. This system takes **one proposal + one feedback text**. It decides what happens to each request and writes the text for whoever acts next. The original assignment is in [task/README_KSE.md](task/README_KSE.md) and [task/INSTRUCTIONS.md](task/INSTRUCTIONS.md).

**Video (≤ 2 min):** https://drive.google.com/drive/folders/1sFSB3MbNp-SqSpOA9Tamu-TFP3IKmALk?usp=sharing

## What it does

- **Teacher stance**, one per case: `approve` (nothing to change), `decline` (the teacher will not take the task), or `requests_changes`.
- **Decision per request**, one per teacher request:
  - `revise`: goes to Chiron.
  - `refuse`: the change would break a Chiron principle, so the teacher gets the reason and, where possible, an alternative.
  - `clarify`: the teacher gets one short question.
- **Texts:**
  - `to_chiron`: bullets for revise items, in English.
  - `to_teacher`: at most 3 sentences, in the language of the feedback.
  - `approve` and `decline` close the case with a short confirmation and no Chiron text.
- **Evidence:** every item carries verbatim quotes from the feedback and from the proposal, so you can see which words drove the decision.

```mermaid
flowchart LR
  IN[/proposal + feedback/] --> E{empty feedback?}
  E -- yes --> C0[requests_changes + 1 clarify]:::code
  E -- no --> S[split proposal into 16 sections]:::code
  S --> R[Router: cut this task's part of a shared letter, teacher stance]:::ai
  S --> P[Pillar: where each principle lives in the proposal]:::ai
  S -.-> J[Jury: disabled]:::off
  L[find task label, e.g. Cyrillic А02]:::code --> R
  R -- requests_changes --> F[Referee: items revise / refuse / clarify]:::ai
  P --> F
  R -- approve / decline --> W
  F --> Q[checks: quotes verbatim, length, principle keys, addressee]:::code
  J -.-> D[dedup jury vs items]:::off
  Q --> W[Writer: to_chiron, to_teacher]:::ai
  D -.-> W
  W --> WC[checks: ≤3 sentences, ≤5 bullets, no Chiron text without revise]:::code
  WC --> OUT[/results/&lt;mode&gt;/&lt;id&gt;.json/]
  classDef ai fill:#dbe7ff,stroke:#3b5bb5,color:#0b1f4d
  classDef code fill:#dff0d8,stroke:#3d7d2f,color:#12320b
  classDef off fill:#ececec,stroke:#777,stroke-dasharray:4 3,color:#444
```

Blue boxes are LLM calls, green boxes are code, and dashed grey boxes are disabled by default. When a code check fails, the model gets one retry with the error text; if that also fails, the case fails visibly instead of returning unchecked output.

## Quickstart

**You need:** Python 3.10+ (tested on 3.15) and an Anthropic API key. Default models are `claude-haiku-5-5`: one case costs under $0.01 and takes 10–25 s. Without a key you can still run everything in mock mode (canned answers).

**1. Install** (macOS / Linux):

```bash
git clone https://github.com/chytovetska/chiron-feedback-challenge.git
cd chiron-feedback-challenge/code          # all commands below run from code/
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env                       # then put your key after ANTHROPIC_API_KEY= (no quotes)
```

On Windows use `.venv\Scripts\python` instead of `.venv/bin/python`.

**2. Check without a key** (no API calls):

```bash
.venv/bin/python -m unittest discover tests            # 14 tests
LLM_PROVIDER=mock .venv/bin/python run.py --cases ChironTest2-A07
```

**3. Run with the model.** The repo already contains the results of all runs in `results/direct/` etc. Add `--out check` to write your run to `results/check/` instead of overwriting them.

```bash
# one case from task/cases/index.json (prints the decision and both texts)
.venv/bin/python run.py --cases ChironTest2-A07 --out check
# a set of cases: full ids and/or course prefixes (ChironTest3 = all its cases)
.venv/bin/python run.py --cases ChironTest1-A01 ChironTest3 --out check
# all 25 cases
.venv/bin/python run.py --all --out check
# a new pair of texts (your own files); --id only if the feedback covers several tasks
.venv/bin/python run.py --task ../task/cases/ChironTest3/A24.md --feedback ../task/cases/ChironTest3/A24.feedback.txt --out check
# the single-prompt baseline
.venv/bin/python baseline.py --id ChironTest2-A07 --out baseline_check
```

**Troubleshooting:**
- `AuthenticationError: Missing Anthropic API Key`: the key is not in `code/.env` (the file is `.env`, not `.env.example`).
- `No such file or directory: .venv/bin/python`: run the commands from `code/`.
- A second run of the same command returns instantly: every step is cached in `runs/<out>/`. Add `--fresh router,pillar,referee,writer` to call the model again.

`--id` ends with the task label (for example `A07`). With `--id`, the Router cuts that task's part out of a letter that covers several tasks; general remarks in the letter are kept.

Example (`ChironTest2-A07`: "I'm not happy with stage 2, I'll write details tomorrow"):

```
== ChironTest2-A07: requests_changes, 1 items (#1 clarify)
-> Teacher: Поки не можу прийняти зміни до другого етапу, бо з відгуку не видно, що саме треба змінити. Уточніть, будь ласка, що саме змінити в другому етапі: дедлайн, обсяг робіт чи вимоги ...
```

The full result goes to `results/<out>/<id>.json` (default `results/direct/`): stance, items with decision, reason, principles, sections and quotes, plus `to_chiron` and `to_teacher` (and jury notes when the jury is on). Every step is also saved to `runs/<out>/<id>/<step>.json` (local, not committed) and reused as a cache.

## Config

`code/config.yaml`:
- `provider`: anthropic, openai or google (Google AI, Gemini models) via LiteLLM, or mock.
- `models.light` / `models.strong` and a model tier per agent.
- `mode`: `direct` (main) or `extractor` (old, kept for comparison).
- `jury`: off by default (see [Jury](#jury)); `run.py --jury` turns it on.
- `max_tokens` per agent.

`baseline.py` is a single-prompt baseline: one LLM call per case. `CHIRON_CONFIG=<file>` or `--config <file>` picks another config, for example `config_sonnet_ref.yaml`, and `--out <name>` writes to a separate results folder.

Default: all Haiku (`claude-haiku-5-5`), jury off. Option: `--config config_sonnet_ref.yaml` (Sonnet referee) gives cleaner item lists (0 vs 3 extra) at ~5× cost, same decision accuracy (21/23). Single Sonnet call (baseline) reaches 20/23 but misses 2 items.

## Rationale

- **Direct, not extractor.** The first design split the feedback into requests and judged each one separately. It cut single requests into pieces: T3-A24 gave 6 items, T1-A04 gave 5, and the pieces got contradicting decisions. Now one Referee call sees the whole (cut) feedback and applies "one request = one item".
- **Clarify when unsure.** If the decision depends on information that is not in the text, the agent asks one question instead of inventing an edit. An unclear stance is not a separate value: it is `requests_changes` + one clarify item.
- **Code checks instead of trust:**
  - every quote must be verbatim, after normalizing quotes, dashes, Markdown and Cyrillic look-alikes;
  - a refuse needs a principle and a quote of the broken section;
  - length limits (request ≤ 15 words, reason = 1 sentence, `to_teacher` ≤ 3 sentences, `to_chiron` ≤ 5 one-line bullets);
  - no Chiron text without a revise item.
- **Decided by code, no LLM:**
  - empty or whitespace-only feedback gives `requests_changes` + clarify;
  - the task label is found by code even when written with a Cyrillic "А" or a space;
  - addressees: revise goes to Chiron, everything else to the teacher.
- **Cheap model by default.** Haiku with these checks reaches the numbers below for about $0.18 for all 25 cases (direct + baseline).

## Results

Labels: `code/labels.json`, 25 cases, 23 items: 15 revise, 4 refuse, 4 clarify; stances: 19 requests_changes, 4 decline, 2 approve. Evaluation: `python eval.py --labels labels.json`. Items are matched many-to-one, so one label item can be covered by several predicted items. In the tables, `missed` means a label item with no match, and `extra` means a predicted item with no label.

| run | stance acc | decision acc | matched | split | missed | extra | cost |
|---|---|---|---|---|---|---|---|
| direct, Haiku | 1.00 | 0.913 | 23/23 | 5 | 0 | 3 | $0.18 (direct + baseline) |
| direct, Sonnet on Referee + Jury | 1.00 | 0.913 | 23/23 | 3 | 0 | 0 | $0.96 |
| baseline (1 prompt), Haiku | 1.00 | 0.789 | 19/23 | 6 | 4 | 2 | included above |
| baseline (1 prompt), Sonnet | 1.00 | 0.952 | 21/23 | 4 | 2 | 1 | $0.75 |

Both direct runs make the same 2 decision errors: T5-A04 and T5-A06, where the label is clarify and the agent chose revise. With Sonnet on Referee and Jury there are no extra items and fewer splits, but decision accuracy is the same, at 5x the cost of the Haiku direct + baseline runs together. The Sonnet run uses the current code (Router fixes and length limits): its requests average 12.5 words (max 15), against 22.2 (max 45) in the Haiku run.

`decision acc` is computed on matched items only. On all 23 label items, correct decisions are: direct Haiku 21, direct Sonnet-ref 21, baseline Sonnet 20, baseline Haiku 15. The single-prompt baseline on Sonnet decides well on what it finds, but it misses 2 label items (the T4-A06 general note and the T5-A06 certificate example), while both direct runs match all 23. The main configuration stays direct on Haiku: same correct decisions as direct with Sonnet, at about 1/5 of the cost.

**Synthetic blind test** (`code/eval/cases_synthetic`, gold in `code/eval/gold_synthetic.json`): 5 new pairs, written after the system was built and run without code changes.

- Stance 4/5 at first. The empty feedback in T6-A05 crashed the Router.
- After the two code fixes (empty feedback, label normalization): stance **5/5**, decisions **9/9**.
- Cost: $0.023, and the rerun of T6-A05 cost $0 (no model calls).

## Jury

Disabled by default, see `code/eval/jury.md`.

**What it did.** The Jury read only the proposal and the principles, never the feedback, and reported explicit principle violations. Its notes went to the Writer as optional context, minus the notes a Referee item already covered. They never decided anything.

**Why it is off.** `code/eval/jury.md` checks whether a jury flag predicts the cases where eval found an error:

| run | jury notes | cases flagged | eval error cases | precision | recall |
|---|---|---|---|---|---|
| direct, Haiku jury | 12 | 9 / 25 | 5 | 2/9 = 0.22 | 2/5 = 0.40 |
| direct, Sonnet jury | 2 | 2 / 25 | 2 | 0/2 = 0.00 | 0/2 = 0.00 |

The jury gave no signal: every pipeline error is about reading the teacher's intent (revise vs clarify), which the jury never sees. It also cost about half of the Sonnet run ($0.46 of $0.96) and added noise to the Writer's input. The code stays; `run.py --jury` turns it on.

## Latency

Seconds per case, average / max, from the step files' write times in `runs/` (`code/scripts/latency.py`; newer runs also log `seconds` per call in `usage.jsonl`). Router, Pillar and Jury run in parallel, so `total` is less than the sum.

| run | router | pillar | jury | referee | writer | baseline call | total |
|---|---|---|---|---|---|---|---|
| direct, Haiku | 4 / 7 | 7 / 9 | 10 / 15 | 7 / 13 | 3 / 6 | – | 16 / 25 |
| direct, Sonnet Referee + Jury | 5 / 23 | cached | 6 / 10 | 13 / 132 | 3 / 7 | – | 19 / 162 |
| baseline, Haiku | – | – | – | – | – | 8 / 15 | 8 / 15 |
| baseline, Sonnet | – | – | – | – | – | 10 / 20 | 10 / 20 |

- The Referee runs only for `requests_changes` (19 of 25 cases).
- The 132 s maximum is one Sonnet Referee call that needed a retry.
- With the jury off (the default now), a direct case no longer waits for the jury, the slowest parallel step on Haiku.
- Baseline rows skip the first case of each run, which has no start mark (n = 24).

## What the agent refuses

The agent refuses a teacher's request when it would remove what makes the task a Chiron task (see [task/CHIRON.md](task/CHIRON.md)):
- the open question;
- a system that another person can re-run;
- the agreed check on new data;
- the student's own work with AI;
- learning from variety.

Examples:
- T3-A24 replaces the data system with a seminar of stories, so there is nothing to re-run or recompute.
- A defence format that pre-circulates the examples removes the live check on a new case.

The refusal says which principle breaks and, where possible, suggests an acceptable version. The teacher's own `decline` (not taking the task) is a different thing: the case is closed with a confirmation.

## Failure modes

These are known errors from the eval (`code/eval/errors.md`):
- **Extra items.** The Referee sometimes turns a remark into an extra request (T1-A04 "read the paper's code", T4-A06 general note about the bank).
- **Under-asking (T5-A04, T5-A06 #2).** When key info is missing (does written defence replace the live check? how many students?), the model fills the gap with an assumption and picks revise instead of clarify. Both models, both runs. Fix: explicit check "does the decision depend on an assumption?" + few-shot clarify examples.
- **The matcher in eval is itself an LLM.** It can mis-match; one known case is T5-A03 in baseline.
- **Model variance.** Claude 5.5 runs at temperature 1, so a rerun can change a borderline decision.
- **Language.** The request field is sometimes in English instead of the feedback's language (T4-A06).
- **Edge inputs.** Empty feedback and Cyrillic look-alike letters in task IDs broke the Router; both are now fixed in code.
- **Hallucinated quotes.** Models sometimes return quotes that are not in the text; the code quote check catches them and triggers a retry.
- **Stance boundary.** Decline vs clarify is ambiguous when the teacher's refusal is conditional (T5-A03).

## Limitations

- **Labels.** The labels were drafted by Claude Opus 5.5 and reviewed by a human only selectively (`code/eval/labels_review.md`), so they are not an independent gold standard.
- **Haiku run predates the last fixes.** The main Haiku run on the 25 cases was made before the Router fixes (label normalization, empty feedback) and before the output length limits. Only the synthetic T6-A05 and the Sonnet reference run use the current code.
- **Small sample.** 25 + 5 cases is enough to see failure types, not for stable percentages: one item is about 4 points of decision accuracy.
- **No live dialogue.** The teacher's answer to a clarify question is not handled; the system only produces the question.
- **Verbosity.** Even with code-enforced length limits (to_teacher ≤ 3 sentences, to_chiron ≤ 5 lines), outputs are still wordier than I want: polite filler, restating the request. Not fixed due to time. Next step: a stricter Writer prompt with 1–2 target examples of the ideal terse reply, and a word budget (e.g. to_teacher ≤ 40 words) checked by code.

## Repo map

```
code/
  run.py, baseline.py, eval.py      entry points
  config.yaml, config_sonnet_ref.yaml
  prompts/                          one prompt per agent
  src/pipeline.py                   orchestration; src/agents/*.py: one module per agent + its code checks
  src/text.py                       quote normalization, label finding, length helpers
  src/llm.py                        call_llm: provider-agnostic, JSON schema, retry, usage log
  labels.json                       labels for the 25 cases
  eval/                             eval_summary.csv, errors.md, process_errors.md, jury.md, synthetic cases + gold
  results/<mode>/                   final outputs: direct, direct_sonnet_ref, baseline, baseline_sonnet, synthetic
  results/gemini_comparison/        early Gemini outputs on ChironTest1-A02, kept for comparison
  scripts/                          usage.py (tokens and $), jury_eval.py, latency.py
  tests/                            unittest, no API calls
  runs/<mode>/<id>/                 every step's output (local cache, not committed)
task/                               the original assignment: README_KSE.md, INSTRUCTIONS.md, CHIRON.md, cases/ (+ lecture notes)
architecture_v5.md                  current architecture
dev_log.md                          engineering log + process errors (spotted by human / by AI)
ai_logs/                            exports of the AI conversations used during development (see ai_logs/README.md)
old/                                superseded material: architecture v3/v4, early Gemini flash-lite test run, mock labels
```
