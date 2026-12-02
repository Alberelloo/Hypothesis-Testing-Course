# 16. Мета-анализ A/B тестов

> **Курс:** Дизайн и анализ экспериментов · **Мини-блок:** Культура тестирования · **Время:** 1.5 ч · **Статус:** ✅ готово

## Обзор
Мета-анализ объединяет результаты многих экспериментов. Занятие разбирает модели фиксированных и случайных эффектов, синтез значимостей, мета-регрессию и графики, а затем строит мета-анализ корпуса A/B-тестов компании: оценка межтестового разброса τ², интервал предсказания и эмпирико-байесовский приор для нового теста.

## Цели занятия
- Объяснять, что оценивают модели фиксированных и случайных эффектов и когда первая даёт слишком узкие интервалы.
- Оценивать τ² по корпусу A/B-тестов (DerSimonian — Laird, Пауле — Мандель) и строить интервал предсказания для нового теста.
- Строить эмпирико-байесовский приор и сжатые оценки эффектов и называть условия, при которых корпус годится как приор.

## Материалы
- [Лекция](lecture.ipynb)
- [Пример разбора мета-анализа (PDF)](meta_analysis_example.pdf)

## Источники
### Основные источники
1. [Конспект курса по мета-анализу](http://www.stat-help.com/meta.pdf)
2. [Что такое мета-анализ](https://en.wikipedia.org/wiki/Meta-analysis)
3. [Синтез значимостей в мета-анализах](https://habr.com/ru/companies/X5Tech/articles/862202/)
4. [Регрессионный мета-анализ](https://en.wikipedia.org/wiki/Meta-regression)
5. [Weighted z-score в eBay](https://innovation.ebayinc.com/stories/increase-a-b-testing-power-by-combining-experiments/)
6. [Forest plot](https://en.wikipedia.org/wiki/Forest_plot)
7. [Funnel plot](https://www.researchgate.net/publication/24096583_Funnel_Plots_in_Meta-analysis)
8. [Мета-анализ в Python](https://bmcmedresmethodol.biomedcentral.com/articles/10.1186/s12874-022-01673-y)

### Дополнительные материалы
1. [Курс по мета-анализу](https://www.coursera.org/learn/systematic-review)
2. [Учебник по мета-анализу](https://link.springer.com/book/10.1007/978-981-15-5032-4)
3. [Оценка общего эффекта от экспериментов от Airbnb](https://dl.acm.org/doi/epdf/10.1145/3219819.3219905)
2. [Goeman, Rosenblatt, Nichols (2019): The harmonic mean p-value](https://pmc.ncbi.nlm.nih.gov/articles/PMC6876242)
3. [Vovk, Wang (2020): Combining p-values via averaging](https://arxiv.org/abs/1212.4966)
5. [Whitlock (2005): the weighted Z-method](https://scilit.com/publications/ab05b8b6dc9402262c9851a832654a7f)
