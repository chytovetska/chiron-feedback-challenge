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

## direct_sonnet_ref

### ChironTest5-A04
- decision: label `clarify` vs predicted `revise` — Дозволити всім студентам письмове пояснення на захисті: нова послідовність і запуск класифікатора лишаються наживо  
  model reason: Письмове пояснення замість усного зберігає живий запуск класифікатора на непобаченій послідовності та власне пояснення студента, тож змінюється лише формат відповіді.

### ChironTest5-A06
- decision: label `clarify` vs predicted `revise` — Запропонувати формат захисту, який вміщується в одну пару на всіх  
  model reason: Живий захист на новій функції без ШІ можна стиснути за часом (проста функція при n=2, одна зміна точки чи стратегії), бо код уже перевіряє TA на шести прихованих картах, а роздавати приклади наперед і лише переглядати готові сертифікати не можна, бо зникне доказ власної роботи.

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

## baseline_sonnet

### ChironTest3-A22
- extra: Show exactly what the teacher awards points for when a student arrives with a 2036 forecast and a plausible interpretation. (predicted `revise`)

### ChironTest4-A06
- missed: Загальна нотатка: показати приклад гідного негативного результату, за який можна дати повний бал (label `revise`)

### ChironTest5-A04
- decision: label `clarify` vs predicted `revise` — Дозволити всім студентам письмове пояснення на захисті: нова послідовність і запуск класифікатора лишаються наживо  
  model reason: Письмове пояснення на новій послідовності зберігає перевірку на нових прикладах, самостійне рішення студента і живий запуск, тож змінюється лише форма пояснення.

### ChironTest5-A06
- missed: Показати на початку умови приклад першого рядка сертифіката на одній простій функції: точка, радіус, умови однозначності (label `revise`)
