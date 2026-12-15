# Eval errors

## extractor

### ChironTest1-A01
- missed: Стартова конфігурація не має стати єдиним варіантом для захисту (label `revise`)

### ChironTest1-A04
- mixed: Прибрати власні запуски: одна модель і одна стаття для обговорення на парі, без свого коду й результатів split into 3 items: #1 refuse, #3 refuse, #5 revise (label `refuse`, dominant `refuse`)
- extra: Discuss whether the authors' argument is convincing during the class. (predicted `revise`)
- extra: Clarify that reading code from the article is allowed. (predicted `revise`)

### ChironTest2-A07
- decision: label `clarify` vs predicted `revise` — Змінити другий етап, бо в такому вигляді не встигнуть (деталі завтра)  
  model reason: The teacher's request to reduce the scope is a practical adjustment to the workload that can be accommodated by simplifying the second-stage deliverables (e.g., reducing the number of methods or the complexity of the product) while maintaining the core requirements of the rerunnable system and the agreed-upon verification checks.

### ChironTest3-A24
- mixed: Замінити проєкт семінаром: історії про допомогу, карта зв'язків на дошці, пів сторінки рефлексії, без опитування й інструмента, і зарахувати як проєкт Хірона split into 6 items: #1 revise, #2 refuse, #3 refuse, #4 refuse, #5 refuse, #6 refuse (label `refuse`, dominant `refuse`)

### ChironTest4-A06
- missed: Опублікувати весь банк з результатами реплікацій у понеділок і в п'ятницю зарахувати найкращий результат на тому ж банку (або запропонувати іншу схему з тим самим банком) (label `refuse`)
- extra: Include an example of a perfectly respectable negative result in the task. (predicted `revise`)
- extra: Add a section to the README explaining the interpretation of the Brier score and the limitations of the model when developed against a known bank of outcomes. (predicted `revise`)

### ChironTest5-A06
- missed: Захист за одну пару: кожен витягує нову функцію з точкою на місці, чи розіслати ті самі приклади наперед і лише пройтися по готових сертифікатах (label `refuse`)

## direct

### ChironTest1-A04
- mixed: Прибрати власні запуски: одна модель і одна стаття для обговорення на парі, без свого коду й результатів split into 2 items: #1 revise, #2 refuse (label `refuse`, dominant `tie`)
- decision: label `refuse` vs predicted `tie` — Прибрати власні запуски: одна модель і одна стаття для обговорення на парі, без свого коду й результатів  
  model reason: Звуження обсягу до однієї моделі та статті є прийнятним спрощенням для навчального процесу, якщо зберігається можливість перевірки результатів.

### ChironTest2-A07
- decision: label `clarify` vs predicted `revise` — Змінити другий етап, бо в такому вигляді не встигнуть (деталі завтра)  
  model reason: The teacher's concern about the timeline is valid, and the task can be simplified (e.g., reducing the number of city-days or the complexity of the required optimizers) without compromising the core principles of a re-runnable system and verifiable checks.

### ChironTest4-A06
- extra: Include an example of a negative result in the task requirements. (predicted `revise`)

### ChironTest5-A06
- missed: Захист за одну пару: кожен витягує нову функцію з точкою на місці, чи розіслати ті самі приклади наперед і лише пройтися по готових сертифікатах (label `refuse`)
