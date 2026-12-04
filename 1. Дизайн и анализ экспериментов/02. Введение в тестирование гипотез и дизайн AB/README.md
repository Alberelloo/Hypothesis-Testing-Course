# 02. Введение в тестирование гипотез и дизайн A/B

> **Курс:** Дизайн и анализ экспериментов · **Мини-блок:** Основы A/B · **Время:** 3 ч · **Статус:** ✅ готово

## Обзор
Лекция посвящена ключевым элементам дизайна экспериментов: от RCT и пайплайна проверки гипотез до выбора статистических критериев под различные типы метрик. Отдельное внимание уделено ошибкам 1 и 2 рода, определению MDE и типовым проблемам практических запусков.
Практическая часть вынесена в занятия П1 (доверительные интервалы для разных типов метрик) и П2 (полный A/B-тест на z-критерии).

## Цели занятия
- Объяснять, почему рандомизация даёт причинный вывод, где у A/B-теста пределы, и описывать полный пайплайн A/B-теста.
- Разобраться в классификации тестов и метрик, а также в критериях, используемых для сравнения групп.
- Осознать основные риски (peeking, SRM, нарушения независимости) и способы контроля корректности.

## Две пары
- **Пара 1:** Идеальное тестирование; Пайплайн тестирования гипотез; Виды тестов; Цель тестирования; Направленность альтернативной гипотезы; Стратегия проведения; Формализация A/B тестирования; Типы метрик; Матрица ошибок (Confusion matrix), ошибки 1 и 2 рода; MDE & sample size calculation; Статистические критерии; Параметрические тесты
- **Пара 2:** Непараметрические тесты; Функция: сравнение двух групп по своему логу; Проверка корректности критерия; Основные проблемы тестов; Проблема подглядывания (peeking problem); Несоблюдение требований RCT; Итоги; Проверьте себя; Задание

## Материалы
- [Лекция](lecture.ipynb)
- [Практика П1](https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/1.%20%D0%94%D0%B8%D0%B7%D0%B0%D0%B9%D0%BD%20%D0%B8%20%D0%B0%D0%BD%D0%B0%D0%BB%D0%B8%D0%B7%20%D1%8D%D0%BA%D1%81%D0%BF%D0%B5%D1%80%D0%B8%D0%BC%D0%B5%D0%BD%D1%82%D0%BE%D0%B2/%D0%9F1.%20%D0%A6%D0%9F%D0%A2.%20%D0%94%D0%B5%D0%BB%D1%8C%D1%82%D0%B0%20%D0%BC%D0%B5%D1%82%D0%BE%D0%B4.%20%D0%9F%D0%BE%D1%81%D1%82%D1%80%D0%BE%D0%B5%D0%BD%D0%B8%D0%B5%20%D0%BE%D1%86%D0%B5%D0%BD%D0%BE%D0%BA%20%D0%B8%20%D0%B4%D0%BE%D0%B2%D0%B5%D1%80%D0%B8%D1%82%D0%B5%D0%BB%D1%8C%D0%BD%D1%8B%D1%85%20%D0%B8%D0%BD%D1%82%D0%B5%D1%80%D0%B2%D0%B0%D0%BB%D0%BE%D0%B2)
- [Практика П2](https://github.com/Alberelloo/Hypothesis-Testing-Course/tree/main/1.%20%D0%94%D0%B8%D0%B7%D0%B0%D0%B9%D0%BD%20%D0%B8%20%D0%B0%D0%BD%D0%B0%D0%BB%D0%B8%D0%B7%20%D1%8D%D0%BA%D1%81%D0%BF%D0%B5%D1%80%D0%B8%D0%BC%D0%B5%D0%BD%D1%82%D0%BE%D0%B2/%D0%9F2.%20%D0%A2%D0%B5%D1%81%D1%82%D0%B8%D1%80%D0%BE%D0%B2%D0%B0%D0%BD%D0%B8%D0%B5%20%D0%BD%D0%BE%D0%B2%D0%BE%D0%B9%20%D1%81%D1%82%D1%80%D0%B0%D0%BD%D0%B8%D1%86%D1%8B%20%D1%87%D0%B5%D0%BA%D0%B0%D1%83%D1%82%D0%B0.%20AB%20%D1%82%D0%B5%D1%81%D1%82%20%D0%BD%D0%B0%20z%20%D1%82%D0%B5%D1%81%D1%82%D0%B5)

## Источники
### Основные источники
1. [Уровень доказательности экспериментов](https://en.wikipedia.org/wiki/Hierarchy_of_evidence)
2. [Рандомизированные Контролируемые Испытания (RCT)](https://en.wikipedia.org/wiki/Randomized_controlled_trial)
3. [Superiority vs Non-inferiority Tests](https://blog.analytics-toolkit.com/2017/case-non-inferiority-designs-ab-testing/)
4. [Типы тестов для two-sample test](https://www.ncss.com/wp-content/themes/ncss/pdf/Procedures/NCSS/Two_Proportions-Non-Inferiority,_Superiority,_Equivalence,_and_Two-Sided_Tests_vs_a_Margin.pdf)
5. [Общий флоу проведения A/B тестов](http://www.machinelearning.ru/wiki/index.php?title=Проверка_статистических_гипотез)
6. [Прокси метрики](https://www.youtube.com/watch?v=fSRKOr3L6AI)
7. [Типы тестов + типы метрик по целям](https://arxiv.org/pdf/2402.11609)
8. [Метрики отношений и дельта метод](https://habr.com/ru/companies/X5Tech/articles/740476/)
9. [Матрица ошибок](https://en.wikipedia.org/wiki/Confusion_matrix#cite_ref-22)
10. [Ошибки 1 и 2 рода](https://ru.wikipedia.org/wiki/Ошибки_првого_и_второго_рода)
11. [Power Analysis](https://chabefer.github.io/STCI/Power.html#basics-of-traditional-power-analysis-using-test-statistics)
12. [Определение размера выборки на исторических данных](https://habr.com/ru/companies/lamoda/articles/707816/)
13. [Определение размера выборки для ratio метрик](https://medium.com/expedia-group-tech/how-to-size-for-online-experiments-with-ratio-metrics-3d57362f1967)
14. [Сборник статистических критериев #1](https://www.statskingdom.com/index.html)
15. [Сборник статистических критериев #2](https://www.biostathandbook.com/testchoice.html)
16. [z-test](https://bytepawn.com/ab-testing-and-the-ztest.html#ab-testing-and-the-ztest)
17. [Центральная Предельная Теорема](https://ru.wikipedia.org/wiki/Центральная_предельная_теорема)
18. [t-test #1](https://habr.com/ru/companies/X5Tech/articles/807001/)
19. [t-test #2](https://bytepawn.com/ab-testing-and-the-ttest.html#ab-testing-and-the-ttest)
20. [Welch test](https://habr.com/ru/companies/X5Tech/articles/896182/)
21. [$U$-test (Mann–Whitney)](https://habr.com/ru/companies/avito/articles/709596/)
22. [χ²-test #1](https://habr.com/ru/companies/mygames/articles/677074/)
23. [χ²-test #2](https://bytepawn.com/ab-testing-and-the-chi-squared-test.html#ab-testing-and-the-chi-squared-test)
24. [Bootstrap](https://habr.com/ru/companies/X5Tech/articles/679842/)
25. [Проверка валидности критерия](https://habr.com/ru/companies/X5Tech/articles/706388/)
26. [A/A/B тесты](https://koch-kir.medium.com/%D0%BD%D0%B5-%D1%81%D1%82%D0%BE%D0%B8%D1%82-%D0%BF%D1%80%D0%BE%D0%B2%D0%BE%D0%B4%D0%B8%D1%82%D1%8C-%D0%B0-%D0%B0-%D0%B2-%D1%82%D0%B5%D1%81%D1%82-936e9e7a3b96)
27. [Интенсив ШАД по A/B тестам](https://github.com/dakhakimova/YSDA_ABweek/tree/main)

### Дополнительные материалы
1. [A/B тесты для продактов](https://www.youtube.com/live/gMx-juYkNCw)
2. [Статистическая значимость](https://en.wikipedia.org/wiki/Statistical_significance)
3. [Новые подходы к вычислению размера выборки](https://arxiv.org/pdf/2305.16459)
4. [z статистика в Python](https://habr.com/ru/articles/557424/)
5. [t статистика в Python](https://habr.com/ru/articles/559062/)
