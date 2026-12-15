# Architecture v5

Актуальна архітектура (15.12.2026). Попередні версії: `old/architecture_v3.md`, `old/architecture_v4.md`.

Зміни від v4:
- Основний режим **direct**: один Referee бачить увесь фідбек таску. Extractor вимкнено, бо дробив одне прохання на кілька items. Код лишився (`--mode extractor`).
- Stance `unclear` прибрано. Незрозумілий намір дає `requests_changes` + один clarify item.
- Код вирішує без LLM: порожній фідбек, мітку таску в спільному листі, адресата.
- Quote check не просто позначає помилку: якщо перевірка не пройшла, модель отримує 1 retry з текстом помилки, а якщо й він не пройшов, кейс падає.
- Ліміти довжини перевіряє код, теж з 1 retry.
- Jury вимкнено за замовчуванням (`eval/jury.md`).
- Усі агенти за замовчуванням на `claude-haiku-5-5`.

## 1. Схема

```mermaid
flowchart TD
  IN[/task + feedback + case id/] --> E{feedback порожній?}
  E -- так --> EF[code: requests_changes + 1 clarify, без LLM] --> O
  E -- ні --> SS[Struct, code: 16 секцій]
  IN --> LB[find_label, code: як мітка таску записана в листі]
  SS --> R[Router AI]
  LB --> R
  SS --> P[Pillar AI: принцип → секції, кеш на таск]
  SS -.-> J[Jury AI: вимкнено]
  R --> QR[code: фрагменти й цитата дослівні]
  QR -- approve / decline --> W
  QR -- requests_changes --> RF[Referee AI, direct: items revise / refuse / clarify]
  P --> RF
  RF --> QC[code: цитати дослівні, refuse має принцип і цитату секції, ключі принципів і секцій, request ≤15 слів, reason = 1 речення]
  QC --> AD[code: адресат, нумерація]
  AD --> W[Writer AI]
  J -.-> D[Dedup code] -.-> W
  W --> WC[code: to_teacher ≤3 речення, to_chiron ≤5 рядків, без revise → to_chiron = null]
  WC --> O[/results/mode/id.json/]
```

- Pillar (і Jury, якщо увімкнений) стартують паралельно з Router.
- Кожен крок пише `runs/<mode>/<id>/<step>.json` і читається з диска при повторному запуску; `--fresh <steps>` перераховує.

## 2. Блоки

### Empty feedback (code)
- Порожній або пробільний фідбек → `requests_changes`, один clarify item («що зробити з цим завданням?») і `to_teacher`. Жодного виклику моделі.

### Struct (code)
- Розбиває proposal на 16 фіксованих секцій за жирними заголовками (`src/sections.py`). У всіх 25 задачах рівно 16 секцій.

### Label finder (code)
- `find_label(feedback, case_id)` (`src/text.py`): знаходить, як мітка таску (A02) записана в листі: кириличні двійники (А02), пробіл, без нуля. Результат іде в Router як `<task_label_in_feedback>`.

### Router (AI)
- Мета: вирізати фідбек свого таску зі спільного листа, визначити позицію викладача.
- Out: `teacher_stance: approve | decline | requests_changes`, `fragments` (дослівні шматки: пункт таску + загальні зауваження), `teacher_quote`.
- Check (code): кожен фрагмент і цитата дослівні. Якщо лист нічого не каже про таск: `fragments = []` + `requests_changes`.
- Без `--id` (нова пара) Router не ріже: весь фідбек = цей таск.

### Pillar (AI)
- Мапа 5 принципів Chiron (`src/principles.py`: open_question, rerunnable_system, agreed_check, own_ai_work, learning_from_variety) на секції таску, з дослівною цитатою. Кеш на таск: `cache/pillar/<id>.json`.

### Referee (AI, direct)
- In: фідбек таску (від Router), усі секції struct, pillar map. Один виклик на кейс (`prompts/referee_direct.md`).
- Спершу ділить фідбек на запити (одне прохання = один item), потім рішення по кожному:
  - `revise`: зміна не ламає принцип;
  - `refuse`: ламає принцип, тож треба назвати принцип і процитувати секцію;
  - `clarify`: невпевнений, або рішення залежить від інформації, якої немає в тексті. Одне коротке питання, правку не вигадувати.
- Поле `request` пишеться мовою фідбеку.
- Checks (code, 1 retry з текстом помилки): цитати дослівні; refuse має `principles` і `proposal_quote`; ключі принципів і секцій валідні; `request` ≤ 15 слів; `reason` = 1 речення.
- Адресат (code): revise → chiron, refuse/clarify → teacher.

### Writer (AI)
- Лише пише тексти, нових рішень не приймає.
- `to_chiron` (англ.): лише якщо є revise, ≤ 5 однорядкових пунктів: що змінити, де, умова викладача, що зберегти.
- `to_teacher` (мовою фідбеку, ≤ 3 речення): що прийнято, від чого відмова і чому (принцип простими словами, альтернатива), питання для clarify; approve/decline: коротке підтвердження.
- Без привітань, подяк, повтору запиту, обіцянок без рішення. Ліміти перевіряє код (1 retry).

### Jury (AI, вимкнено)
- Незалежно шукав явні порушення принципів у таску, не бачачи фідбеку. Dedup (code) прибирав збіги з items за (section, principle).
- Вимкнено: precision 0.22 / recall 0.40 (Haiku), 0/2 (Sonnet) проти помилок eval; усі помилки пайплайна стосуються наміру викладача, якого jury не бачить. Вмикається `run.py --jury`.

## 3. Вихід

`results/<mode>/<id>.json`:
```json
{
  "id": "", "teacher_stance": "approve|decline|requests_changes",
  "items": [{"n": 1, "request": "", "sections": [], "principles": [],
             "decision": "revise|refuse|clarify", "addressee": "chiron|teacher",
             "reason": "", "evidence": {"teacher_quote": "", "proposal_quote": ""}}],
  "to_chiron": null, "to_teacher": "", "jury_notes": [],
  "feedback": "", "teacher_quote": ""
}
```
`results/<mode>/summary.csv`: id, teacher_stance, n_items, revise, refuse, clarify.

## 4. Eval

- `labels.json`: 25 кейсів, 23 items. Чернетку зробив Claude Opus 5.5, людина вибірково перевірила (`eval/labels_review.md`).
- `baseline.py`: один виклик (task + повний фідбек + CHIRON.md) → `results/baseline*/`.
- `eval.py`: матчинг many-to-one, тобто label item може покриватися кількома predicted items; матчить LLM-matcher, кеш у `eval/matching_m2o/`. Метрики: stance acc, decision acc, matched, mixed, split, missed, extra → `eval/eval_summary.csv`, `eval/errors.md`.
- Синтетичний сліпий тест: `eval/cases_synthetic/` + `eval/gold_synthetic.json`, 5 нових пар.
- Допоміжне: `scripts/usage.py` (токени і $), `scripts/jury_eval.py`, `scripts/latency.py`.

Результати (деталі в README):

| прогін | stance | decision | missed | extra | $ |
|---|---|---|---|---|---|
| direct, Haiku | 1.00 | 0.913 | 0 | 3 | 0.18 (+ baseline Haiku) |
| direct, Sonnet Referee + Jury | 1.00 | 0.913 | 0 | 0 | 0.96 |
| baseline, Haiku | 1.00 | 0.789 | 4 | 2 | — |
| baseline, Sonnet | 1.00 | 0.952 | 2 | 1 | 0.75 |

## 5. Моделі та запуск

- Python, LiteLLM, `call_llm(agent, system, user, schema, check)` в одному місці (`src/llm.py`):
  - JSON-схема в system prompt і pydantic-валідація;
  - 1 retry з помилкою при невалідному JSON або коли code check не пройшов;
  - backoff 5/15/45 с на 429/5xx/timeout, timeout 120 с;
  - `max_tokens` на агента (writer 1500, referee 3500, бо рахує й thinking);
  - токени і секунди кожного виклику пишуться в `usage.jsonl`.
- `config.yaml`: `provider: anthropic | openai | google | mock`, рівні light/strong на провайдера, агент → рівень, `mode`, `jury`. Ключі в `.env`: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GOOGLE_API_KEY`.
- За замовчуванням усе на `claude-haiku-5-5`. Опція `--config config_sonnet_ref.yaml`: Referee (і Jury) на `claude-sonnet-5-5`.
- `provider: mock` (або `LLM_PROVIDER=mock`): відповіді з `fixtures/`, без API, вихід у `_mock/`.
- CLI:
  - `run.py --task t.md --feedback f.txt [--id X]`: нова пара;
  - `run.py --cases ID|ChironTestN ...`: один кейс або набір із `task/cases/index.json`;
  - `run.py --all`: усі 25 кейсів;
  - решта прапорців: `--mode`, `--config`, `--out`, `--fresh`, `--jury`.
- Тести: `python -m unittest discover tests`, без API.
