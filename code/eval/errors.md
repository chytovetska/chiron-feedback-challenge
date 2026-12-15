# Eval errors

## direct

### ChironTest1-A04
- extra: Дозволити студентам читати код зі статті як довідковий матеріал. (predicted `revise`)

### ChironTest3-A22
- extra: Уточнити, чи бал має ґрунтуватися на пройдених перевірках (повторне обчислення, back-cast, refusal), а не на переконливості розповіді студента. (predicted `clarify`)

### ChironTest4-A06
- extra: Use the published bank for development and fitting only, and state in the README and held-out check that the final score comes from the 8 instructor-chosen held-out studies, with a plain account of what a good score on the public bank can and cannot support. (predicted `revise`)

### ChironTest5-A04
- decision: label `clarify` vs predicted `revise` — Дозволити всім студентам письмове пояснення на захисті: нова послідовність і запуск класифікатора лишаються наживо  
  model reason: The written format changes only how the live defence is recorded, while the on-site new sequence, the student's own run of the classifier and the held-out check stay in place, so the principles hold.

### ChironTest5-A06
- mixed: Запропонувати формат захисту, який вміщується в одну пару на всіх split into 2 items: #2 refuse, #3 clarify (label `clarify`, dominant `tie`)
- decision: label `clarify` vs predicted `tie` — Запропонувати формат захисту, який вміщується в одну пару на всіх  
  model reason: Pre-circulating the examples and only walking through prepared certificates removes the in-room check on a new map that the defence depends on, which is the agreed test of whether the student can produce the certificate themselves.

## baseline

### ChironTest1-A04
- mixed: Замінити проєкт обговоренням однієї моделі та однієї статті, без власних запусків, коду й результатів студента split into 2 items: #1 revise, #2 refuse (label `refuse`, dominant `tie`)
- decision: label `refuse` vs predicted `tie` — Замінити проєкт обговоренням однієї моделі та однієї статті, без власних запусків, коду й результатів студента  
  model reason: Звуження моделі та даних є допустимим спрощенням, якщо студент зберігає власну систему, попередню реєстрацію та перевірку на нових парах.

### ChironTest3-A22
- missed: Показати на прикладі однієї країни, за що ставиться бал зараз: яку хвилю ховають, що записують до її відкриття і що потім порівнюють (label `revise`)
- extra: Уточнити, чи вчитель хоче змінити текст завдання, чи лише отримати пояснення back-cast і критеріїв оцінювання. (predicted `clarify`)

### ChironTest3-A24
- decision: label `refuse` vs predicted `clarify` — Замінити проєкт семінаром з особистими історіями, спільною картою на дошці та пів сторінкою рефлексії і зарахувати це як виконаний проєкт Хірона  
  model reason: Незрозуміло, чи це заміна ChironTest3-A24, чи окреме завдання, а сама семінарна версія не містить перевірки на нових прикладах і не описує видимої роботи студента з ШІ, тож її не можна позначити як виконаний проєкт Хірона без уточнення.

### ChironTest4-A06
- missed: Загальна нотатка: показати приклад гідного негативного результату, за який можна дати повний бал (label `revise`)

### ChironTest4-A07
- missed: Показати розміри груп у валідаційній половині поруч з інтервалами (label `revise`)

### ChironTest5-A03
- missed: Повернути завдання, бо воно не перевіряє того, що викладачка хотіла в цій темі (label `clarify`)
- extra: Уточнити, який навчальний результат цієї теми викладачка хотіла перевіряти (відгук лише каже, що завдання не збігається з цим). (predicted `clarify`)

### ChironTest5-A04
- decision: label `clarify` vs predicted `revise` — Дозволити всім студентам письмове пояснення на захисті: нова послідовність і запуск класифікатора лишаються наживо  
  model reason: Письмова відповідь змінює лише спосіб пояснення, а перевірка на новій послідовності, запуск класифікатора і самостійне пояснення студента лишаються, тож зміна не порушує принципів.

### ChironTest5-A06
- decision: label `revise` vs predicted `clarify` — Показати на початку умови приклад першого рядка сертифіката на одній простій функції: точка, радіус, умови однозначності  
  model reason: Приклад сертифіката не змінює перевірку, але зарезервований worked example у правилах не можна показувати студентам, тож неясно, чи можна взяти іншу просту функцію.

## Помилки агента (процес розробки)

### Process errors: spotted by human

| # | Що | Як виправили |
|---|---|---|
| H2 | Extractor дробить одне прохання на кілька items (T3-A24: 6, T1-A04: 5) | Extractor вимкнено, основний режим direct + правило «одне прохання = один item» |
| H4 | stance unclear дублює clarify, eval рахує 2 хибні помилки | unclear прибрано, лишився лише clarify item |

### Process errors: spotted by AI

| # | Що | Як виправили |
|---|---|---|
| A3 | Моделі можуть вигадувати цитати | Quote check кодом (quote_ok) |
| A4 | Агент ніколи не обирає clarify (T2-A07) | Правило clarify. На Sonnet/Haiku T2-A07 → clarify |
| A5 | Extractor узяв загальну нотатку T4 за головне прохання (T4-A06) | Знято разом з Extractor |
| A13 | Поле request англійською | Правило мови в промпті (частково: T4-A06) |
| A14 | Порожній фідбек → падіння Router (T6-A05) | Код: requests_changes + clarify без LLM |
| A15 | Кирилична «А» в ID спільного листа | Нормалізація ID кодом |
