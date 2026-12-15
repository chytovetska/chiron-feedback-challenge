# Architecture v3

## 1. Схема

```mermaid
flowchart TD
  T[task] --> SS[Struct script] --> S[Struct: 16 секцій]
  FR[feedback raw] --> R[Router AI]
  T --> R
  R -- approve / decline --> CL[закрити кейс: статус + цитата]
  R -- unclear / unable to trace --> W[Writer AI]
  R -- requests_changes --> OF[Org. feedback: скелет result JSON, id + teacher_stance + фідбек таску]
  S --> E[Extractor AI]
  OF --> E
  E --> A[Analysis: запити #1..n]
  CP[Chiron Principles] --> P[Pillar identifier AI]
  S --> P
  P --> M[Pillar map: принцип → секції]
  A --> RF[Referee AI]
  S --> RF
  OF --> RF
  M --> RF
  RF --> I[#1 #2 … #n]
  T --> J[Indep. principle jury AI]
  J --> D[Dedup code]
  I --> D
  D --> W
  CL --> W
  OF --> W
  W --> O[results/id.json]
  subgraph Eval
    L[ручна розмітка 25 кейсів] --> C[порівняння code] --> EL[errors log]
    BL[baseline.py] --> C
  end
  O --> C
```

Паралельно: Pillar identifier і Jury стартують одразу після Struct.
Кожен крок пише `runs/<id>/<step>.json`.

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

### Extractor (AI)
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
- In: 1 item з Analysis, org. feedback (поле `feedback`), секції struct, pillar map.
- Out: `{n, decision: revise|refuse|clarify, principles: [], reason, evidence: {teacher_quote, proposal_quote}}`
- Prompt: revise = зміна не ламає принцип. refuse = зміна ламає принцип з map (назви його, процитуй секцію). clarify = неможливо зрозуміти, що змінити. Причина: 1 речення. Цитати лише дослівні. Підказка Extractor не є істиною, перевір по `feedback`.
- Адресат (code): revise → Chiron, refuse/clarify → викладач.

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
- Out: заповнює в org. feedback `to_chiron: text|null`, `to_teacher: text` → `results/<id>.json`.
- Prompt: to_chiron: список правок revise, без пояснень. to_teacher: завжди, ≤3 речення: що прийнято, від чого відмова і чому (принцип), питання для clarify. Змішані рішення = обидва блоки. approve/decline: лише короткий звіт викладачу. Мова відповіді викладачу = мова фідбеку. Нових рішень не приймай.

## 3. Вихід

`results/<id>.json`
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
`results/summary.csv`: id, teacher_stance, n_items, revise, refuse, clarify.

## 4. Eval
- `labels.json`: ручні рішення по 25 кейсах (на основі Extractor output).
- `eval.py`: порівнює decision по items → `errors.md`.
- `baseline.py`: один виклик (task + feedback + CHIRON) для порівняння.
