# Process errors: agent

Помилки самого агента (моделей і пайплайна), знайдені під час розробки. Решта помилок процесу: `dev_log.md`. `eval/errors.md` генерує `eval.py` (перезаписується).

## Process errors: spotted by human

| # | Що | Як виправили |
|---|---|---|
| H2 | Extractor дробить одне прохання на кілька items (T3-A24: 6, T1-A04: 5) | Extractor вимкнено, основний режим direct + правило «одне прохання = один item» |
| H4 | stance unclear дублює clarify, eval рахує 2 хибні помилки | unclear прибрано, лишився лише clarify item |

## Process errors: spotted by AI

| # | Що | Як виправили |
|---|---|---|
| A3 | Моделі можуть вигадувати цитати | Quote check кодом: `is_verbatim` (`src/text.py`) для цитат Router, Referee, Pillar, Jury; невдача → 1 ретрай з текстом помилки, далі помилка кейсу |
| A4 | Агент ніколи не обирає clarify (T2-A07) | Правило clarify. На Sonnet/Haiku T2-A07 → clarify |
| A5 | Extractor узяв загальну нотатку T4 за головне прохання (T4-A06) | Знято разом з Extractor |
| A13 | Поле request англійською | Правило мови в промпті (частково: T4-A06) |
| A14 | Порожній фідбек → падіння Router (T6-A05) | Код: requests_changes + clarify без LLM |
| A15 | Кирилична «А» в ID спільного листа | Нормалізація ID кодом |
