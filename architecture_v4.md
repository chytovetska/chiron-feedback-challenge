# Architecture v4

Зміна від v3: два режими (`mode: extractor | direct` у `config.yaml`), порівняння в Eval. Referee завжди бачить усі секції struct.

## 1. Схема

```mermaid
flowchart TD
  T[task] --> SS[Struct script] --> S[Struct: 16 секцій]
  FR[feedback raw] --> R[Router AI]
  T --> R
  R -- approve / decline --> CL[закрити кейс: статус + цитата]
  R -- unclear / unable to trace --> W[Writer AI]
  R -- requests_changes --> OF[Org. feedback: скелет result JSON, id + teacher_stance + фідбек таску]
  OF --> MD{mode}
  MD -- extractor --> E[Extractor AI]
  S --> E
  E --> A[Analysis: запити #1..n]
  A --> RF
  MD -- direct --> RF
  CP[Chiron Principles] --> P[Pillar identifier AI]
  S --> P
  P --> M[Pillar map: принцип → секції]
  S --> RF[Referee AI]
  OF --> RF
  M --> RF
  RF --> I[#1 #2 … #n]
  T --> J[Indep. principle jury AI]
  J --> D[Dedup code]
  I --> D
  D --> W
  CL --> W
  OF --> W
  W --> O[results/mode/id.json]
  subgraph Eval
    L[ручна розмітка 25 кейсів] --> C[порівняння code] --> EL[errors log]
    BL[results/baseline] --> C
  end
  O --> C
```

Паралельно: Pillar identifier і Jury стартують одразу після Struct.
Кожен крок пише `runs/<mode>/<id>/<step>.json`.

## 2. Блоки

### Struct script (code)
- Мета: розбити proposal на 16 фіксованих секцій.
- In: task raw.
- Out: `{sections: {<name>: text}}`

### Router (AI)
- Мета: вирізати фідбек свого таску, визначити позицію викладача.
- In: feedback raw, task, case id.
- Out = **Org. feedback**: скелет `results/<id>.json` із заповненими `id`, `teacher_stance` + вирізаний фідбек цього таску. Решта полів порожні.
  `{id, teacher_stance: approve|decline|requests_changes|unclear, feedback: text, teacher_quote, items: [], to_chiron: null, to_teacher: null, jury_notes: []}`
- Prompt: Якщо лист спільний (T1 A01–A03, T4 A02–A07), поверни лише частину для цього id, дослівно. Класифікуй позицію. Будь-яке прохання поруч зі згодою = requests_changes. Не можеш привʼязати фідбек до таску = unclear. Не оцінюй, не перефразовуй.

### Extractor (AI, лише mode=extractor)
- Мета: розбити фідбек на окремі запити.
- In: org. feedback (поле `feedback`), struct.
- Out: `{items: [{n, request, teacher_quote, sections: []}]}`
- Prompt: Один запит = одна зміна. Запити не перетинаються. Кожен привʼяжи до секцій. Цитата дослівна. Нічого не вирішуй, не додавай свого.
- Зберігається для ручної розмітки.

### Pillar identifier (AI)
- Мета: мапа принципів Chiron на секції таску.
- In: CHIRON principles, struct.
- Out: `{map: [{principle, sections: [], proposal_quote}]}`
- Prompt: Для кожного принципу знайди секції, які його реалізують (може бути кілька або жодної). Лише цитати з таску. Кеш на таск.

### Referee (AI, temperature 0)
- Мета: рішення по кожному запиту.
- In (extractor): 1 item з Analysis, org. feedback (`feedback`), усі секції struct (секції з item позначені), pillar map. Один виклик на item.
- In (direct): org. feedback (`feedback`), усі секції struct, pillar map. Один виклик на кейс; Referee сам ділить фідбек на items.
- Out: `{n, request, sections: [], decision: revise|refuse|clarify, principles: [], reason, evidence: {teacher_quote, proposal_quote}}`
- Prompt: revise = зміна не ламає принцип. refuse = зміна ламає принцип з map (назви його, процитуй секцію). clarify = неможливо зрозуміти, що змінити. Причина: 1 речення. Цитати лише дослівні. Позначені секції = підказка, не фільтр; перевір по `feedback` і всьому struct. Direct: спершу розбий фідбек на запити, що не перетинаються (одна зміна = один запит), потім рішення по кожному.
- Адресат (code): revise → Chiron, refuse/clarify → викладач.

### Quote check (code)
- Мета: не пустити вигадані цитати далі.
- Де: після Referee (і після baseline).
- Перевірка: `teacher_quote` є підрядком `feedback`, `proposal_quote` є підрядком task; обидва тексти й цитату спершу нормалізуємо (пробіли/переноси → один пробіл).
- Не пройшла → `quote_ok: false` в item + запис в `errors.md`. Рішення не змінює.

### Jury (AI, extra)
- Мета: незалежно знайти явні порушення принципів у всьому таску.
- In: task, CHIRON principles.
- Out: `[{section, principle, issue, proposal_quote}]`
- Prompt: Лише явні порушення з цитатою. Не бачиш фідбек. Сумнівне не пиши.
- Ніколи не змінює рішення Referee.

### Dedup (code)
- Мета: прибрати повтори Jury.
- In: jury, referee items.
- Out: `jury_notes` = jury мінус збіги з items по (section, principle).

### Writer (AI)
- Мета: лише написати тексти.
- In: org. feedback (id, teacher_stance), items, згруповані за адресатом; jury_notes.
- Out: заповнює в org. feedback `to_chiron: text|null`, `to_teacher: text` → `results/<mode>/<id>.json`.
- Prompt: to_chiron: список правок revise, без пояснень. to_teacher: завжди, ≤3 речення: що прийнято, від чого відмова і чому (принцип), питання для clarify. Змішані рішення = обидва блоки. approve/decline: лише короткий звіт викладачу. Мова відповіді викладачу = мова фідбеку. Нових рішень не приймай.

## 3. Вихід

`results/<mode>/<id>.json` (mode: extractor | direct | baseline)
```json
{
  "id": "",
  "teacher_stance": "",
  "items": [{"n": 1, "request": "", "sections": [], "principles": [],
             "decision": "revise|refuse|clarify", "addressee": "chiron|teacher",
             "reason": "", "evidence": {"teacher_quote": "", "proposal_quote": ""}}],
  "to_chiron": null,
  "to_teacher": "",
  "jury_notes": []
}
```
`results/<mode>/summary.csv`: id, teacher_stance, n_items, revise, refuse, clarify.

## 4. Eval
- `labels.json`: ручні рішення по 25 кейсах (на основі Extractor output).
- `baseline.py`: один виклик (task + feedback + CHIRON) → `results/baseline/`.
- `eval.py`: для кожного з 3 режимів порівнює з labels: teacher_stance, кількість items, decision по items → `errors.md` (по режимах) + `eval_summary.csv` (mode, accuracy, miss/extra items).

## 5. Моделі та запуск
- Python. LLM через LiteLLM (provider-agnostic), `call_llm(agent, messages, schema)` в одному місці.
- `.env`: один ключ обраного провайдера. `config.yaml`: `provider: anthropic|openai|gemini`, `mode`, `temperature: 0`.
- Два рівні моделей на провайдера:

| provider | light | strong |
|---|---|---|
| anthropic (default) | claude-haiku-5-5 | claude-sonnet-5-5 |
| openai | gpt-6-luna* | gpt-6.3-astra* |
| gemini | gemini-3.8-flash | gemini-4-hydrogen |

\* ID перевірити перед запуском.

- Gemini free tier: `gemini-4-hydrogen` часто перевантажений (503 на всі retry, до ~9 хв на кейс). Для розробки тимчасово `gemini-3.8-flash` на strong; фінальний прогін на Anthropic, коли будуть API-кредити.

- Агент → рівень: Router light, Extractor light, Pillar light (кеш на таск), Referee strong, Jury strong, Writer light (strong, якщо eval покаже слабкі тексти).
- CLI: `python run.py --task new.md --feedback new.txt [--id X] [--mode extractor|direct]`. Без `--id` фідбек = один таск, Router не ріже.
- Batch: `python run.py --all` → 25 кейсів з `cases/index.json`.
