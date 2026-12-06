# 09. Последовательное тестирование (Sequential Testing)

> **Курс:** Дизайн и анализ экспериментов · **Мини-блок:** Альтернативные дизайны · **Время:** 1.5 ч · **Статус:** ✅ готово

## Обзор
Последовательное тестирование позволяет останавливать эксперименты в любой момент без роста уровня ложных срабатываний. Урок объясняет проблему подглядывания, знакомит с классическими и современными методами (SPRT, mSPRT, AVI, GST) и сравнивает их с фиксированным горизонтом.

## Цели занятия
- Разобраться, почему peeking ломает фиксированные тесты и как последовательные процедуры решают эту проблему.
- Научиться отличать и применять основные алгоритмы последовательного тестирования.
- Сравнивать sequential-подходы между собой и со стандартными fixed-horizon A/B тестами.

## Материалы
- [Лекция](lecture.ipynb)

## Источники
### Основные источники
1. [Sequential Probability Ratio Test (лекция)](https://nowak.ece.wisc.edu/ece830/ece830_fall11_lecture9.pdf)
2. [Sequential Probability Ratio Test (реализация)](https://towardsdatascience.com/experiments-peeking-and-optimal-stopping-954506cec665/)
3. [mSPRT в Райффайзенбанке](https://www.youtube.com/watch?v=B5CfU2jV-nY&t=483s)
4. [особенности применения mSPRT](https://habr.com/ru/articles/991582/)
5. [mSPRT: практическое объяснение](https://websitelytics.top/blog/post/msprt/)
6. [Always Valid Inference (статья)](https://arxiv.org/pdf/1512.04922)
7. [Always Valid Inference (презентация)](https://simons.berkeley.edu/sites/default/files/docs/5572/simonsrj.pdf)
8. [Group Sequential Testing: объяснение](https://habr.com/ru/companies/tbank/articles/876984/)
9. [Group Sequential Testing: реализация](https://matteocourthoud.github.io/post/group_sequential_testing/)
10. [Сравнение последовательных методов](https://engineering.atspotify.com/2023/03/choosing-sequential-testing-framework-comparisons-and-discussions)

### Дополнительные материалы
1. [Fixed-Power Design от Spotify](https://arxiv.org/abs/2405.03487)
2. [YEAST от Zalando](https://arxiv.org/pdf/2406.16523v1)
3. [Corrected-alpha Approach](https://arxiv.org/pdf/1905.10493)
4. [Sequential Analysis: Hypothesis Testing and Changepoint Detection](https://www.amazon.com/Sequential-Analysis-Hypothesis-Changepoint-Probability/dp/1439838208)
5. [Sequential Experimentation in Clinical Trials](https://www.amazon.com/Sequential-Experimentation-Clinical-Trials-Statistics/dp/1461461138)
6. [Wallis A. The Statistical Research Group, 1942–1945](https://doi.org/10.1080/01621459.1980.10477469)
7. [Howard S. et al. Time-uniform, nonparametric, nonasymptotic confidence sequences](https://arxiv.org/abs/1810.08240)
8. Jennison C., Turnbull B. W. Group Sequential Methods with Applications to Clinical Trials. Chapman & Hall/CRC, 2000 (гл. 8 — оценивание после остановки, гл. 9 — повторные доверительные интервалы)
