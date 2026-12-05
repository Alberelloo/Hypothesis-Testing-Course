# 05. Методы ускорения A/B тестов

> **Курс:** Дизайн и анализ экспериментов · **Мини-блок:** Основы A/B · **Время:** 3 ч · **Статус:** ✅ готово

## Обзор
Ускорение экспериментов строится вокруг снижения дисперсии метрик. Урок охватывает предпосылки к ускорению, практические техники (от очистки выбросов и стратификации до CUPED, CUPAC и MLRATE) и типичные ошибки их применения. Процесс и инфраструктура экспериментов — в плейбуке занятия 17, позже в курсе.

## Цели занятия
- Понять, почему стандартные A/B тесты могут быть слишком долгими и какие предпосылки позволяют ускорить измерения.
- Научиться применять методы снижения дисперсии: очистку выбросов, стратификацию, VWE, CUPED и его расширения.
- Понять, зачем нужны бакетизация и линеаризация и почему сами по себе они дисперсию эффекта не снижают.
- Уметь проверять, что метод не ломает тест и не занижает эффект.

## Две пары
- **Пара 1:** Зачем ускорять A/B-тесты; Что можно изменить в дизайне теста; Методы уменьшения дисперсии; Очистка данных от выбросов; Стратификация; Бакетизация; Линеаризация; Variance-Weighted Estimator
- **Пара 2:** CUPED; Функция: CUPED на своём логе; Predictive CUPED; CUPAC; MLRATE; Сравнение методов с ML; Какой метод выбрать; Заключение

## Материалы
- [Лекция](lecture.ipynb)

## Источники
### Основные источники
1. [Очистка выбросов](https://habr.com/ru/companies/avito/articles/571094/#:~:text=%D0%9C%D0%B5%D1%82%D0%BE%D0%B4%D1%8B%20%D0%B1%D0%BE%D1%80%D1%8C%D0%B1%D1%8B%20%D1%81%20%D0%B2%D1%8B%D0%B1%D1%80%D0%BE%D1%81%D0%B0%D0%BC%D0%B8%20%D0%B2%20%D0%B4%D0%B0%D0%BD%D0%BD%D1%8B%D1%85)
2. [Бакетизация](https://habr.com/ru/articles/815331/)
3. [Стратификация](https://habr.com/ru/companies/X5Tech/articles/596279/)
4. [Линеаризация (оригинальная статья)](https://www.researchgate.net/publication/322969314_Consistent_Transformation_of_Ratio_Metrics_for_Efficient_Online_Controlled_Experiments)
5. [Линеаризация: пример #1](https://habr.com/ru/articles/918880/)
6. [Линеаризация: пример #2](https://habr.com/ru/companies/kuper/articles/768826/)
7. [Variance-Weighted Estimator (оригинальная статья)](https://dl.acm.org/doi/10.1145/3391403.3399542)
8. [Variance-Weighted Estimator: пример использования](https://www.youtube.com/watch?v=jZNXthVqbrc)
9. [CUPED полный разбор](https://habr.com/ru/companies/X5Tech/articles/780270/)
10. [ML-методы для ускорения тестов](https://habr.com/ru/companies/avito/articles/590105/)
11. [Как улучшить тесты. Часть 1](https://habr.com/ru/companies/avito/articles/571094/)
12. [Как улучшить тесты. Часть 2](https://habr.com/ru/companies/avito/articles/571096/)
13. [Методы ускорения тестов от expf](https://www.youtube.com/watch?v=DtDGYUW0oGY)
14. [Ускорение A/B тестов — Валерий Бабушкин](https://www.youtube.com/watch?v=Izy7iclvxHM)
15. [Ускорение A/B тестов линейными методами](https://www.youtube.com/watch?v=jPysoXa3udU&t=6s)
16. [Обзор методов снижения дисперсии](https://www.youtube.com/watch?v=4_J5pvdG35U&t=409s)
17. [Кейс предиктивного CUPED](https://www.youtube.com/watch?v=2ZhSNahXCl8)
18. [Variance reduction tricks](https://medium.com/data-science/online-experiments-tricks-variance-reduction-291b6032dcd7)

### Дополнительные материалы
1. [CUPED (оригинальная статья)](https://doi.org/10.1145/2433396.2433413)
2. [CUPAC (DoorDash)](https://careersatdoordash.com/blog/improving-experimental-power-through-control-using-predictions-as-covariate-cupac/)
3. [MLRATE (оригинальная статья)](https://arxiv.org/abs/2106.07263)
