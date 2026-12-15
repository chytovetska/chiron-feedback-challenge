# Roadmap

Час: Київ. Специфікація: `architecture_v4.md` (додавай до кожного промпту).
- **Пн 14.12, 12:45–15:30**: будуємо блоки 0–10 по черзі.
- **Пн 15:30–вечір**: прогін 25 кейсів, розмітка, eval.
- **Вт 15.12 до 18:00**: дебаг за `errors.md`. **18:00 = freeze фіч.**
- **Вт 18:00–23:59**: README, AI логи, відео, свіжий clone, push.

Правило для кожного блоку: коміт після «Перевірка ок». Блок не пройшов за 20 хв → спрощуй, не застрягай.

---

## 0. Скелет + LLM (~20 хв)
```
Прочитай architecture_v4.md (розділ 5), INSTRUCTIONS.md, CHIRON.md, cases/index.json.
Створи скелет Python-проєкту:
- requirements.txt (litellm, pyyaml, python-dotenv, pydantic)
- .env.example (ANTHROPIC_API_KEY / OPENAI_API_KEY / GOOGLE_API_KEY), .gitignore з .env
- config.yaml: provider, mode (extractor|direct), temperature 0, мапа provider→{light,strong}, мапа agent→tier (з розділу 5)
- src/llm.py: call_llm(agent: str, system: str, user: str, schema: type[BaseModel]) -> BaseModel. Модель за config. JSON-вихід, валідація pydantic, 1 ретрай з текстом помилки при невалідному JSON.
- src/io.py: load_case(id) з cases/index.json; save_step(mode, id, step, obj) -> runs/<mode>/<id>/<step>.json
- run.py: argparse --task, --feedback, --id, --mode, --all. Поки лише друкує аргументи.
Перевірка: python -c що викликає call_llm("router", ...) з тривіальною схемою {ok: bool} і друкує результат.
```
**Перевірка ок:** валідний JSON від anthropic.

## 1. Struct (~15 хв, код)
```
Створи src/struct.py: split_task(md: str) -> dict[str, str].
Proposal має фіксовані секції, позначені жирними заголовками на початку абзацу (**The question.**, **The outcome and its test.**, блок > **DATA**, **Grade weight.**, ... **The rails.** тощо) + заголовок # і рядок курсу.
Спершу пройдись по всіх 25 cases/*/A*.md і виведи список унікальних заголовків і їх кількість, щоб знайти 16 фіксованих. Ключі = нормалізовані назви (snake_case). Текст секції дослівний.
Перевірка: скрипт по 25 тасках друкує id, кількість секцій, порожні/відсутні секції. Має бути 16 у кожному. Якщо ні, покажи мені розбіжності.
```
**Перевірка ок:** 25×16, без порожніх.

## 2. Baseline (~15 хв)
```
Створи baseline.py: один виклик strong-моделі на кейс.
Вхід: task raw, feedback raw (повний файл), case id, CHIRON.md.
Промпт: якщо фідбек спільний для кількох тасків, працюй лише з частиною про цей id; визнач teacher_stance; розбий на запити; по кожному decision revise|refuse|clarify з reason і дослівними цитатами; напиши to_chiron і to_teacher.
Вихід: схема results з розділу 3 architecture_v4.md (pydantic). Зберігай results/baseline/<id>.json + results/baseline/summary.csv.
Флаги: --id X (один кейс), --all.
Перевірка: запусти на ChironTest1-A04 і ChironTest1-A02 (спільний лист), покажи обидва JSON.
```
**Перевірка ок:** A02 бере лише свою частину листа. Після цього запусти `--all` у фоні.

## 3. Router (~15 хв)
```
Створи src/agents/router.py за architecture_v4.md (Router). Модель light.
Вхід: feedback raw, task struct (лише title + the question), case id або None.
Вихід (pydantic OrgFeedback): id, teacher_stance (approve|decline|requests_changes|unclear), feedback (дослівна вирізка), teacher_quote, items=[], to_chiron=None, to_teacher=None, jury_notes=[].
Якщо id=None: фідбек = один таск, не ріж, лише stance.
Код-перевірка: feedback має бути підрядком feedback raw (після нормалізації пробілів), інакше ретрай.
save_step(mode, id, "router", ...).
Перевірка: ChironTest1-A01, A02, A03 (спільний лист) + ChironTest4-A0x зі спільного memo. Покажи вирізки поруч.
```
**Перевірка ок:** вирізки не перетинаються, кожна про свій таск.

## 4. Extractor (~15 хв)
```
Створи src/agents/extractor.py за architecture_v4.md. Модель light.
Вхід: OrgFeedback.feedback, struct (назви секцій + текст).
Вихід: {items: [{n, request, teacher_quote, sections: [ключі struct]}]}.
Код-перевірка: teacher_quote підрядок feedback; sections ⊂ ключів struct.
save_step(mode, id, "extractor", ...).
Додай scripts/dump_extractor.py: по всіх кейсах друкує id, stance, items (n, request, sections) у labels_draft.md, щоб я розмічав.
Перевірка: 2 кейси, покажи items.
```
**Перевірка ок:** один item = одна зміна, без дублів.

## 5. Pillar identifier (~15 хв)
```
Створи src/agents/pillar.py за architecture_v4.md. Модель light.
Вхід: CHIRON.md (принципи), struct.
Вихід: {map: [{principle, sections: [], proposal_quote}]}. sections може бути [].
Кеш: cache/pillar/<id>.json, при наявності не викликати LLM.
Код-перевірка: proposal_quote підрядок таску.
Перевірка: 1 таск, покажи мапу. Другий запуск без виклику LLM.
```
**Перевірка ок:** кожен принцип має секції або явне [].

## 6. Referee (~25 хв)
```
Створи src/agents/referee.py за architecture_v4.md. Модель strong, temperature 0.
Два режими (config.mode):
- extractor: один виклик на item. Вхід: item, OrgFeedback.feedback, УСІ секції struct (секції з item позначені як [HINT]), pillar map.
- direct: один виклик на кейс. Вхід: OrgFeedback.feedback, усі секції, pillar map. Сам ділить фідбек на items (одна зміна = один item, без перетинів), потім рішення.
Вихід item: {n, request, sections, principles, decision: revise|refuse|clarify, reason (1 речення), evidence: {teacher_quote, proposal_quote}}.
Addressee кодом: revise→chiron, refuse/clarify→teacher.
Код-перевірка: обидві цитати дослівні підрядки джерел; при провалі 1 ретрай.
save_step(mode, id, "referee", ...).
Перевірка: той самий кейс в обох режимах, покажи items поруч.
```
**Перевірка ок:** обидва режими дають валідні items з реальними цитатами.

## 7. Writer (~15 хв)
```
Створи src/agents/writer.py за architecture_v4.md. Модель light.
Вхід: OrgFeedback (id, teacher_stance), items з addressee, jury_notes.
Вихід: to_chiron (str|None), to_teacher (str, завжди, ≤3 речення).
Гілки: approve/decline → лише to_teacher; unclear → to_teacher = коротке уточнювальне питання; requests_changes → to_chiron = список revise; to_teacher = що прийнято / від чого відмова з принципом / питання по clarify.
Мова to_teacher = мова фідбеку. Нових рішень не приймати.
Перевірка: кейс зі змішаними рішеннями + кейс approve.
```
**Перевірка ок:** тексти короткі, без нових рішень.

## 8. Pipeline (~15 хв)
```
Збери run.py за схемою architecture_v4.md:
struct → router → (approve/decline/unclear → writer) | (requests_changes → [extractor, якщо mode=extractor] → referee) ; pillar паралельно; writer → results/<mode>/<id>.json + results/<mode>/summary.csv.
Режими: --task + --feedback [--id] (нова пара) або --all (25 кейсів з index.json). --mode перекриває config.
Помилка одного кейсу не валить --all: лог в runs/<mode>/<id>/error.txt.
Перевірка: python run.py --task cases/ChironTest2/A07.md --feedback cases/ChironTest2/A07.feedback.txt, потім --all --mode extractor.
```
**Перевірка ок:** 25 результатів (або список помилок).

## 9. Eval (~15 хв)
```
Створи eval.py.
Вхід: labels.json (формат: {id: {teacher_stance, items: [{request, decision}]}}), results/{extractor,direct,baseline}/.
Матчинг items: LLM light-модель зіставляє label items з predicted items (або по request-схожості), збережи матчинг.
Метрики по режиму: stance accuracy, decision accuracy на зматчених, missed items, extra items.
Вихід: eval_summary.csv (mode, метрики), errors.md (по режиму: id, label vs predicted, request, reason моделі).
Перевірка: зроби фейковий labels.json на 2 кейси й прогони.
```
**Перевірка ок:** таблиця і errors.md читаються.

## 10. Jury + Dedup (~15 хв, extra)
```
Створи src/agents/jury.py (strong) і src/dedup.py за architecture_v4.md.
Jury: вхід task struct + CHIRON, вихід [{section, principle, issue, proposal_quote}], лише явні порушення. Не бачить фідбек.
Dedup (код): прибрати записи jury, що збігаються з referee items по (section, principle) → jury_notes.
Запуск паралельно з router; флаг jury: on|off у config.
Перевірка: 1 кейс, покажи jury, items і jury_notes.
```
**Перевірка ок:** у jury_notes нема дублів items.

---

## Тест (Пн після 15:30)
1. `python run.py --all --mode extractor`, `--mode direct`, baseline вже є.
2. Ти: розмітка `labels.json` з `labels_draft.md`.
3. `python eval.py` → дивимось errors.md.

## Дебаг (Вт до 18:00)
Промпт для кожного раунду:
```
Ось errors.md. Згрупуй помилки за причиною (router cut / items split / decision / quote). Для найбільшої групи запропонуй мінімальну зміну промпту або коду. Не міняй схеми. Після зміни прожени лише кейси з цієї групи, потім eval.
```

## Здача (Вт 18:00–23:59)
- README: запуск на новій парі, ключі, чому така архітектура, eval по режимах, failure modes, що агент свідомо відмовляє.
- `ai_logs/`: експорт чатів.
- Відео ≤2 хв → Google Drive, доступ домену KSE.
- Свіжий clone → install → run на новій парі. Push до 23:00.
