# P1-06 — кодер A (волна 1a): ноутбуки лекций 01–06

2026-12-30 · HEAD `e5446387` · база — снимок `reports-local/p1-06/base/` · **не закоммичено** (по указанию lead).
Файлы волны: `1. Дизайн и анализ экспериментов/01…06/lecture.ipynb`, их `assets/`, `data/` (л01), VIS-тесты этих лекций.

## Итоги по лекциям

| Лекция | Ячеек до → после | `only` удалено (факт / §2.1) | `slideshow` снято | Правлено ячеек | cv.color | archetypes | demo | assets удалено | Время исполнения, с |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| 01 | 95 → 72 | 23 / 23 ✓ | 22 | 10 | 8 | 0 | 2 | 5 | 155.0 |
| 02 | 173 → 128 | 45 / 45 ✓ | 19 | 15 | 13 | 2 | 0 | 10 | 332.5 |
| 03 | 96 → 71 | 25 / 25 ✓ | 21 | 0 | 0 | 0 | 0 | 0 | 21.5 |
| 04 | 107 → 85 | 22 / 22 ✓ | 13 | 6 | 3 | 3 | 0 | 5 | 405.9 |
| 05 | 103 → 82 | 21 / 21 ✓ | 19 | 1 | 1 | 0 | 0 | 0 | 281.7 |
| 06 | 111 → 86 | 25 / 25 ✓ | 18 | 1 | 0 | 1 | 0 | 2 | 45.8 |
| **Σ** | **685 → 524** | **161 / 161** | **112** | **33** | **25** | **6** | **2** | **22** | **1242.4** |

Исполнение — финальные прогоны (inline backend), `tests/exec_helpers.execute_notebook`, cwd = папка лекции, cell_timeout 900 с, total_timeout 3600 с. 03 — без правок, но исполнена для проверки (текст/stream совпали).

## Стоп-проверка §2.1

| Лекция | `only` ожидалось (§2.1) | факт до правки | итог |
|---|---:|---:|---|
| 01 | 23 | 23 | совпало, стоп не сработал |
| 02 | 45 | 45 | совпало, стоп не сработал |
| 03 | 25 | 25 | совпало, стоп не сработал |
| 04 | 22 | 22 | совпало, стоп не сработал |
| 05 | 21 | 21 | совпало, стоп не сработал |
| 06 | 25 | 25 | совпало, стоп не сработал |

Сумма `only` = 161 (23+45+25+22+21+25). Дополнительно сверены счётчики `slideshow` до правки (45/64/46/35/40/43) и число ячеек (95/173/96/107/103/111) с §2.1 — совпали. После правки ни у одной ячейки нет ключа `metadata.slideshow`; ни в одной ячейке нет `course_viz`/`cv.` в source.

## Изменённые ячейки (33; индексы — как в HEAD/pre-p1-06)

sha256 — от канонического текста source (список строк склеен через `""`).

| Лек | Индекс | id (label) | Тип | Что сделано | sha256 до → после |
|---|---:|---|---|---|---|
| 01 | 10 | `sMhHp7OSHyG4` | code | cv.color ×3 → hex (h0, h1, target); снят sys.path-хак и `import course_viz as cv` | `d5d669244ac613115cdf3a0112097428d662fb2d9e4f2bdf93de652961e66a8f` → `f7bff494ab9c45dd41368d567e44486945813314cc03b7c54b0b89ed1f95fd8d` |
| 01 | 37 | `JTHQL7SAxONi` | code | cv.color ×3 → hex (h0, h1, target); снят sys.path-хак и `import course_viz as cv` | `241932768f6b9b00d77dec4cbeb9acd1fd2dac99ba42d2cec66187a8f57135af` → `1d4b6b69092274ee7f452e2594ad131cadff8041c18af63ff941cad2d48731a0` |
| 01 | 43 | `rWVQEMQKDMKY` | code | cv.color ×14 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv` | `8f8472a2f6218a5558ab81e0be5ee7cd49dfbd4663431e2b5cc25f220ef0141b` → `5dc6c902f1bf0bb1062499a80ec931d7e9bc0d099ad09c10143a53053c701ab9` |
| 01 | 48 | `1sHUYctqGG6B` | code | cv.color ×7 → hex (h0, h1, target); снят sys.path-хак и `import course_viz as cv` | `5868fa4d19676c92a2ba4fe8e6105c71a8077af05f431969ce284db89980022c` → `b4669408ee63dabfc4186190dcb826fc5d718f40aa32c9fdd342c160f76fffa1` |
| 01 | 53 | `weAzxvhS7ymZ` | code | cv.color ×10 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv` | `56fc456022a4b1112d082502b2c11a5c0e89b98bd8cf5a5d117769775ab86363` → `f49445da82ad23809c6cdf42576380a6d64e0ec23ef5928e1729a0ff336aab87` |
| 01 | 61 | `M39Ha70c7zkY` | code | cv.color ×8 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv` | `e72e0ffbe8583efbb9cdde47ab5a10d75141902cc02616d69857533c0461c5c7` → `32af36620caebb47ee9f71cb84c5624c14082f742c24d8a7510b5d83cba82fde` |
| 01 | 65 | `l01-01-cluster-code` | code | cv.color ×6 → hex (h0, h1, neutral); снят sys.path-хак и `import course_viz as cv` | `2328f8f0f158e34a555e8a5391688107cabb9eac396c0935456de61ff4f31a86` → `f7a6727529c68332995f0d0298369f55b7e7da163573f063d19996fa5bdf5fc1` |
| 01 | 70 | `l01-01-block-code` | code | cv.color ×6 → hex (h0, h1, neutral); снят sys.path-хак и `import course_viz as cv` | `877c6530ea97fc5846b1eb5b410cb7feb6cd2e1c7262d4eb0d0407ab1f8cfc6f` → `1db1a27b24514ee89ce35ea1d3b3e06b4e711e137667d55dd7ac84500ecbdc9a` |
| 01 | 87 | `l01-01-demo-data` | markdown | markdown: `demo/wb_new_year_express_daily.csv` → `data/wb_new_year_express_daily.csv` | `31f947458e37122877a0081b5cc87c7c13c01dac8378957b5c3e7a382684f103` → `0c26f64919809798500575ea9e3727a625906128bc3d36d72ca25f4b3445bd1a` |
| 01 | 88 | `l01-01-demo-load` | code | `Path('demo') / 'wb_new_year_express_daily.csv'` → `Path('data') / …` | `75dc45c5004468f65d0716406c2a57900e4ad87d94ea0fb18b8eb5f0d0eaf4bb` → `15d23c2120536f206d767d07722dd90ff8621ad3cb9b4ade1b5960548c3daa59` |
| 02 | 34 | `c15` | code | cv.color ×4 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv` | `8316342424ddfce1f3d86f692ec1d5768ce3300cc328368cff914be422325fc4` → `be5fa875cdec72f626d97deb9f34347df85b9fb80606d509273551c86830de1c` |
| 02 | 40 | `c18` | code | cv.color ×2 → hex (h1); снят sys.path-хак и `import course_viz as cv` | `0b1dc0cb5a4b96881d1dc2c9127244e2f0df80ac25466a9d8a2622d62c7d3191` → `6520892170eba8139314317c21617c8ab1033ef1717694dcf633eb38aaf99b74` |
| 02 | 60 | `6Ef-yx3Tjbls` | code | cv.color ×12 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv` | `21c7e84eb6ffe14887b628f22839f00220fe9be4de98f6186fffa540757af921` → `bd29ee3e40d94076eb6ae97b7471cdd86c46addb63c5e63c9707111492e41635` |
| 02 | 68 | `c34` | code | `cv.archetypes.two_bells` → matplotlib (two_bells (explore_power)); интерактив сохранён | `64ffebdafe5d8ba8672a7bc498dc654d628429cf9507b6ddaea21cef994cd8fc` → `a4dc4e8819289fb4745ad35dc94031c12d71d4f63666d7889f2f2e93aa946b6f` |
| 02 | 76 | `c40` | code | `cv.archetypes.power_curve` → matplotlib (power_curve (conversion_sample_size)); интерактив сохранён | `b54d1062629a4ceaaf7dfd80044d3b017ccb70de41f66dfe4c7087f206edb72a` → `8552e552f6d750fcb30dcf3b9398b69241965c1633924f0e83e84b6857c18800` |
| 02 | 91 | `uDE0R3oOeeMP` | code | cv.color ×2 → hex (h0, h1); снят sys.path-хак и `import course_viz as cv` | `343efa3979d3fbba6ded1e00dd641c68edaef746bf1b3dbf9891cf3b02cfd134` → `fe68d783c6933dd126a7b1a19391def2221c929c85ec2efd594ec6b92cae760d` |
| 02 | 100 | `iGIwYXzdEJtL` | code | cv.color ×3 → hex (h0, h1, target); снят sys.path-хак и `import course_viz as cv` | `b574e1271bb48eeb393f0bfb1aca72b1c00d881f0d811eb519d2b90d52e66a8b` → `0ffd79435335263d777b768bf7c170fb835e2924d1187bbeef231f97b6366204` |
| 02 | 111 | `JNAjYPDtFpqr` | code | cv.color ×6 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv`; `0.9 * plt.rcParams['legend.fontsize']` → `0.9 * plt.rcParams['font.size']` | `c5936eaeb74f0f3b972416f01460e700edc0a83fec0e346d77176c932859727c` → `7992d7c2f204d496f1b634a895a6380fb1748b5c46baf67eb3cd16faff03ab2c` |
| 02 | 120 | `wSztvHafQ2z0` | code | cv.color ×4 → hex (h0, h1); снят sys.path-хак и `import course_viz as cv` | `a8495f4b3f8299b3a00ad6e11e4be67628c30bc22b907d5169548a7618d3c34d` → `6eaa5b6b73cf9c4f12e7639052d142fe9dff37bf4bb4513c29bb99392c02479c` |
| 02 | 123 | `c76` | code | cv.color ×4 → hex (h0, h1); снят sys.path-хак и `import course_viz as cv` | `76b32841d0d8a746edd5f4b6c725e859063b3394a5fc804adfccb5078313a296` → `e6ec636498e7d8281343af2d386bf4f9dd5f4adb14c32596fda22853fd529f90` |
| 02 | 129 | `Cqjv9hNrZXpa` | code | cv.color ×6 → hex (h0, h1); снят sys.path-хак и `import course_viz as cv` | `b51056df504e2e6de465fd52f193e21b998de683e678a86e1bfae1c73905f714` → `a22b3d609b5feca8ed81babb8ce05c7d8413faf931d54b4abb39b5d47c7bb422` |
| 02 | 135 | `b14-plot` | code | cv.color ×2 → hex (h0, neutral); снят sys.path-хак и `import course_viz as cv` | `7fe1aa5b1a264e2162b7fe8409efd6a21b9874a024854c497ca938aba040697c` → `affcda5bc98da9000e439c1338197914d79350bbdc3ae3a7e9af1eff6b04105d` |
| 02 | 141 | `ccHNAKI-eeR2` | code | cv.color ×2 → hex (h0, h1); снят sys.path-хак и `import course_viz as cv` | `723d027e5b7f46dcd308c3774a58b86a306f1ab1abd0b0fe85b83c809f74b02c` → `0a690681ca1d4b41ff8db3ab6d3d7ab9c40de2b2ba22691473e30b3736c40338` |
| 02 | 149 | `l02-peeking-pvalue` | code | cv.color ×2 → hex (h0, h1); снят sys.path-хак и `import course_viz as cv` | `1d0d939c6230f89c429015a594ef1885c69a041324939dc26ca56650cab57dd1` → `442eff1f190d223f89b69b147be2ec12375bf1e4c14dd46e99edc6012db14ab3` |
| 02 | 153 | `c100` | code | cv.color ×1 → hex (h1); снят sys.path-хак и `import course_viz as cv` | `4b5ccdeab6f8672aa53926170a2b85235c3823918e869f4c8e0319320591456e` → `72adecfe09fd0847cf806f00ee6d853e60297878821d8307d8480baf73e8c2ff` |
| 04 | 2 | `#2` | code | cv.color ×9 → hex (h0, h1, neutral, target); снят sys.path-хак и `import course_viz as cv` | `64690de376ae47928f5ea40884be3ca585f56caa321e629bd07d9e0eba974d26` → `52f46d57e22116a6422d5db59ce885bf493684985147fd181b2d9a125fa7a78b` |
| 04 | 8 | `#8` | code | cv.color ×1 → hex (neutral) (импорта в ячейке нет: `cv` шёл из [2]) | `b0baf2783b5c8460c5c4e47b700f01d21b45c42fc667b7e3a009516bf0b3d3b4` → `0da1ff6c6cce1ac1af8f2e4e862d13fe3f04d74357488e562a17eb130e282073` |
| 04 | 13 | `fY53dN_K1Mh5` | code | cv.color ×2 → hex (neutral) (импорта в ячейке нет: `cv` шёл из [2]) | `201eca834a85a1ff59189b024b98bf5941c9c1460dbeaa202b28b451ee806739` → `a776579c95bc474c28da1ba0d23160eacfd8a43cc4338ff938e5fde253ea5cd1` |
| 04 | 18 | `#18` | code | `cv.archetypes.aa_barometer` → matplotlib (aa_barometer (fwer_fdr_demo)); интерактив сохранён | `6803cf26bf24b19f2e7ea95f137e6d0620fab5a133a6a407c08389dba1c230fc` → `fc0848d557e82f4587c80459bd94d1589b29e4b99183c3581e29212a50c69a44` |
| 04 | 42 | `#42` | code | `cv.archetypes.aa_barometer` → matplotlib (aa_barometer (plot_thresholds)); интерактив сохранён | `ed92cbdeb648716bd77b8592e0c59afe4948073bd599f8214b4f251a78c875ed` → `45405d0d9c272612ae54c52dc15d9b13c503a7ec05d208019a173be55e55c413` |
| 04 | 88 | `#88` | code | `cv.archetypes.power_curve` → matplotlib (power_curve (allocation_demo)); интерактив сохранён | `e731d5b730d5755825fb48624d5397075396ebe558dda589651e4a743204049b` → `6021ed69998d16eb47d757f7e3fef21bf83de123b5c7c32a3bbb98b59c98eb0c` |
| 05 | 79 | `b14-plot` | code | cv.color ×2 → hex (h0, neutral); снят sys.path-хак и `import course_viz as cv` | `d40a460e85be25d1b649ae56c31a049a9b7e288049250eb126f83e549b93a177` → `d0945426c212718dda72c4aa1d5c503b5fd22c13efbe9eef72ff1ae7f1d71bc1` |
| 06 | 90 | `l06-design-plane` | code | `cv.archetypes.design_plane` → matplotlib (design_plane (l06-design-plane)); без interact (как в базе) | `11cd953ddb972ce1969d8c3d2a397017d102dde127f43da232fcf9c3fb09b87f` → `59a2c9dd3048bccb8be591e443690dbc56e3165b5218e83eb4779e00f8ce5ac5` |

Итого правлено 33 ячейки: 25 cv.color (121 вызов `cv.color(...)` → hex), 6 переносов `cv.archetypes` на matplotlib, 1 markdown + 1 code в л01 (`demo/`→`data/`). Плюс в л02 [111] (cv.color-ячейка) одна строка: `0.9 * plt.rcParams['legend.fontsize']` → `0.9 * plt.rcParams['font.size']` (после снятия cv-стиля `legend.fontsize` = `'medium'` — строка, умножение падало с TypeError).

### Перенос 6 ячеек `cv.archetypes` на matplotlib

| Лек | Индекс | id | Было | Стало |
|---|---:|---|---|---|
| 02 | 68 | `c34` | `cv.archetypes.two_bells` | inline matplotlib: те же данные/порядок RNG, подписи и заголовок-вывод по-русски, легенда снаружи, штамп допущения, `plt.show()`; интерактив сохранён |
| 02 | 76 | `c40` | `cv.archetypes.power_curve` | inline matplotlib: те же данные/порядок RNG, подписи и заголовок-вывод по-русски, легенда снаружи, штамп допущения, `plt.show()`; интерактив сохранён |
| 04 | 18 | `#18` | `cv.archetypes.aa_barometer` | inline matplotlib: те же данные/порядок RNG, подписи и заголовок-вывод по-русски, легенда снаружи, штамп допущения, `plt.show()`; интерактив сохранён |
| 04 | 42 | `#42` | `cv.archetypes.aa_barometer` | inline matplotlib: те же данные/порядок RNG, подписи и заголовок-вывод по-русски, легенда снаружи, штамп допущения, `plt.show()`; интерактив сохранён |
| 04 | 88 | `#88` | `cv.archetypes.power_curve` | inline matplotlib: те же данные/порядок RNG, подписи и заголовок-вывод по-русски, легенда снаружи, штамп допущения, `plt.show()`; интерактив сохранён |
| 06 | 90 | `l06-design-plane` | `cv.archetypes.design_plane` | inline matplotlib: те же данные/порядок RNG, подписи и заголовок-вывод по-русски, легенда снаружи, штамп допущения, `plt.show()`; без interact (как в базе) |

Цвета — литеральные hex из `design/tokens.json`: h0 `#4C72B0`, h1 `#C44E52`, target `#55A868`, neutral `#7F7F7F`. Стиль — matplotlib по умолчанию (без `course_viz.setup`).

## Удалённые `only`-ячейки (161)

- **01** (23): `vis26-01-boot-idea`, `vis26-01-fig-resample`, `vis26-01-ecdf`, `vis26-01-naive`, `vis26-01-bn`, `vis26-01-ci-types`, `vis26-01-fig-ci`, `vis26-01-ci-coverage`, `vis26-01-naive-breaks`, `vis26-01-tboot`, `vis26-01-fig-tboot`, `vis26-01-double`, `vis26-01-paired`, `vis26-01-wild`, `vis26-01-cov-reg`, `vis26-01-poisson`, `l01-01-cluster-thesis`, `l01-01-block-thesis`, `vis26-01-ab`, `vis26-01-ab-results`, `vis26-01-aa`, `vis26-01-which`, `vis26-01-conclusion`
- **02** (45): `vis30-02-t-c0`, `vis30-02-t-pCN3YAobmTzY`, `vis25-02-fig-ab`, `vis25-02-intro`, `vis25-02-fig-universes`, `vis25-02-ideal`, `vis25-02-evidence`, `vis25-02-fig-pyramid`, `vis25-02-fig-randomization`, `vis30-02-t-uXne4pn7mQgA-2`, `vis25-02-fig-why-random`, `vis30-02-t-uXne4pn7mQgA-3`, `vis30-02-t-rSIMbd32tDQs`, `vis30-02-t-TuElxZDcuxFN`, `vis30-02-t-R-nEelZILGkU`, `vis25-02-goals`, `vis30-02-t-Yu17ZIC7SgiU`, `vis25-02-sides`, `vis30-02-t-mrFtwesiSkdM`, `vis25-02-designs`, `vis30-02-t-yrhf9Bwpp1ul`, `vis30-02-t-vis20-02-formalization-plan`, `vis30-02-t-C7EexPnndybG`, `vis30-02-t-vis20-02-metrics-plan`, `vis30-02-t-q6VH4dXpdLVi`, `vis25-02-errors`, `vis30-02-t-uTzY45NLdXCm`, `vis25-02-mde`, `vis25-02-sample-size`, `vis30-02-t-H3bKpU2gdh2H`, `vis30-02-t-ZM2mdk8vdkwn`, `vis25-02-fig-criterion`, `vis25-02-ztest`, `vis25-02-ttest`, `vis25-02-chi2`, `vis25-02-mw`, `vis25-02-bootstrap`, `vis30-02-t-UgEBVPWRdk0F`, `vis30-02-t-4qCsn_nmdoaq`, `vis30-02-t-mSGKrYOpd3Qx`, `vis30-02-t-0TbNDT6sd4LV`, `vis30-02-t-c102`, `vis25-02-homogeneity`, `vis25-02-randomization-violations`, `vis30-02-t-c110`
- **03** (25): `vis26-03-roles`, `vis26-03-goodhart`, `vis26-03-goodhart-rule`, `vis26-03-oec`, `vis26-03-oec-lesson`, `vis26-03-proxy`, `vis26-03-proxy-rules`, `vis26-03-horizon`, `vis26-03-horizon-fixes`, `vis26-03-metric-srm`, `vis26-03-metric-srm-checks`, `vis26-03-ratio`, `vis26-03-telemetry`, `vis26-03-trigger`, `vis26-03-trigger-rule`, `vis26-03-simpson`, `vis26-03-simpson-rules`, `vis26-03-segments`, `vis26-03-segments-multiplicity`, `vis26-03-segments-post`, `vis26-03-funnel`, `vis26-03-funnel-rules`, `vis26-03-twyman`, `vis26-03-checklist`, `vis26-03-takeaways`
- **04** (22): `vis26-04-task`, `vis26-04-multiple`, `vis26-04-formal`, `vis26-04-consequences`, `vis26-04-methods`, `vis26-04-fwer`, `vis26-04-fdr`, `vis26-04-check`, `vis26-04-adjusted`, `vis26-04-choose`, `vis26-04-sim`, `vis26-04-design`, `vis26-04-setup`, `vis26-04-setup-errors`, `vis26-04-sample-size`, `vis26-04-allocation`, `vis26-04-metrics`, `vis26-04-guardrail`, `vis26-04-guardrail-power`, `vis26-04-iut`, `vis26-04-spotify-full`, `vis26-04-conclusion`
- **05** (21): `vis26-05-why`, `vis26-05-design`, `vis26-05-outliers`, `vis26-05-outliers-results`, `vis26-05-strat`, `vis26-05-strat-results`, `vis26-05-buckets`, `vis26-05-lin`, `vis26-05-lin-results`, `vis26-05-vwe`, `vis26-05-vwe-results`, `vis26-05-cuped`, `vis26-05-cuped-rho2`, `vis26-05-cuped-covariate`, `vis26-05-cuped-log`, `vis26-05-pcuped`, `vis26-05-cupac`, `vis26-05-mlrate`, `vis26-05-ml-compare`, `vis26-05-ml-results`, `vis26-05-conclusion`
- **06** (25): `vis26-06-part1`, `vis26-06-weeks`, `vis26-06-users`, `vis26-06-ratio`, `vis26-06-cuped`, `vis26-06-duration`, `vis26-06-part2`, `vis26-06-success`, `vis26-06-costs`, `vis26-06-params`, `vis26-06-prior`, `vis26-06-prior-scenarios`, `vis26-06-risk`, `vis26-06-breakeven`, `vis26-06-risk-adjusted`, `vis26-06-rr-results`, `vis26-06-search`, `vis26-06-limits`, `vis26-06-limits-short`, `vis26-06-limits-long`, `vis26-06-conclusion`, `vis26-06-design-plane`, `vis26-06-alpha-half`, `vis26-06-provocation`, `vis26-06-asymmetry`

## Удалённые assets и `demo/` → `data/`

- **01**: `l01_bootstrap-dark.gif`, `l01_bootstrap-dark.png`, `l01_bootstrap-light.gif`, `l01_bootstrap-light.png`, `l01_bootstrap.png`
- **02**: `l02_peeking-dark.gif`, `l02_peeking-dark.png`, `l02_peeking-light.gif`, `l02_peeking-light.png`, `l02_peeking.png`, `l02_power_n-dark.gif`, `l02_power_n-dark.png`, `l02_power_n-light.gif`, `l02_power_n-light.png`, `l02_power_n.png`
- **04**: `l04_bh-dark.gif`, `l04_bh-dark.png`, `l04_bh-light.gif`, `l04_bh-light.png`, `l04_bh.png`
- **06**: `l06_rollout-dark.gif`, `l06_rollout-light.gif`

Оставлены встроенные изображения-содержание:
- **01**: `l01_bootstrap.gif`
- **02**: `l02_evidence_pyramid.png`, `l02_peeking.gif`, `l02_power_n.gif`, `l02_pregnancy_test.jpeg`
- **04**: `l04_bh.gif`
- **05**: `l05_cupac.webp`, `l05_mlrate.png`, `l05_poststrat.webp`, `l05_stratified.webp`
- **06**: `l06_rollout.gif`

л01: `git mv demo/{wb_new_year_express_daily.csv,generate_wb_new_year_express.py} data/`; `demo/` удалён. Правки путей: code 88 (`Path('data') / …`, метка `l01-01-demo-load`), markdown 87 (`l01-01-demo-data`). Сверх брифа — поправлены ставшие битыми упоминания `demo/` в README л01 (ссылка на CSV → `data/…`) и в докстринге генератора (2 строки) — иначе после переноса это битые ссылки/пути. Вывод ячейки 88 перегенерирован.

## Удалённые тесты

- `tests/test_VIS25.py` — колода 02 (слайды/vis-слой).
- `tests/test_VIS26.py` — мастер-покрытие колод 01–17 (слайды).
- `tests/test_VIS26_01.py`, `test_VIS26_03.py`, `test_VIS26_04.py`, `test_VIS26_05.py`, `test_VIS26_06.py` — колоды 01,03,04,05,06.
- `tests/test_VIS30.py` — slides-only слой 02 / «чтение = база»; по указанию lead удалён (защищал только колоду/слайды; внутри есть строки про чтение других лекций 16/04/05/06/01/03/07 — отмечено, файл всё равно удалён).

`test_VIS26_02.py` не существует (л02 покрывал `test_VIS25.py`). Классификация: все эти файлы защищают только удаляемый презентационный слой (колоды, vis-ячейки, slideshow-метки) — ни один не защищает чтение/содержание, адаптировать нечего. Сторож `tests/test_AI_core_untouched.py` **не трогал** — целиком кодер F (Q9).

## Исполнение и сверка с бейслайном

- Окружение: `.venv-tests` (Python 3.13.3, numpy 2.5.5, pandas 3.1.1, scipy 1.18.1, matplotlib 3.10.9, nbclient 0.11.0).
- Все 6 ноутбуков исполнены после правок сверху вниз без ошибок (error-выводов 0).
- Финальные прогоны — backend inline (`MPLBACKEND` не задан), чтобы получить PNG: с Agg л02/05 теряли image/png. Промежуточные Agg-прогоны л02 (341.3 с) и л05 (325.7 с) отброшены; времена в таблице — финальные inline-прогоны.
- Выводы и `execution_count` **неправленых** code-ячеек побайтно равны базе (применены только к правленым ячейкам). Свежий прогон неправленых ячеек дал тот же text/stream, кроме: 05[31] — тайминговый бенчмарк (время зависит от машины); 06[60],[84] — interact-ячейки: свежий прогон эмитит widget-display, в базе outputs пустые. Эти три сохранённых вывода оставлены как в базе.
- Все правленые code-ячейки: text/stream совпал с базой (stderr-tqdm свежего прогона не сохранялся — в корпусе stderr нет, ENV-06), кроме 02[76]: в text/plain фигуры `Figure size 2000x600` → `2150x600` (шрифт легенды после снятия cv-стиля другой).
- PNG перегенерированы только в правленых code-ячейках: 24 ячейки (01 ×8, 02 ×12, 04 ×2, 05 ×1, 06 ×1). `image/png` в выводе: 01 8/10 правленых, 02 12/15, 04 2/6, 05 1/1, 06 1/1. У interact-ячеек (л02 c34/c40, л04 18/42/88) сохранённый вывод — widget-view + stdout без image/png (так было и на базе); по решению lead (2026-12-30) поведение оставлено как в базе; I11 будет смягчён для interact-ячеек.
- numcheck: у всех сохранившихся markdown-ячеек множество `unconfirmed(…, ("id","pct"))` не изменилось (сравнение до/после по sha текста); единственная новая markdown-ячейка — `l01-01-demo-data` (замена пути) с тем же множеством {120, 14, 84}, что и до правки.
- Порядок RNG не менялся: переносы рисуют готовыми массивами, `cv.color`/`plt` RNG не потребляют; неправленые выводы совпали.

## Артефакты в рабочем каталоге

`.course-tools/work/p106/p106-coder-a/`: `before/*.ipynb` (снимок до), `after/*.executed.json` (свежие прогоны), `edit_report.json`, `registry.json` (полный реестр сохранённых ячеек: label, index_after, edited, sha256 source до/после, removed_only_ids по лекциям — сырьё для I3/I4), `edit_summary.txt`, логи исполнения `exec-*.log`.

## Отклонения от брифа / решения

1. **cv.color в л04 — 25 ячеек, не 23.** Кроме перечисленной в брифе ячейки [2], `cv.color('neutral')` встречается ещё в [8] и [13] (у них нет своего импорта: `cv` приходил из [2]). Заменил и там на `"#7F7F7F"` — иначе после снятия импорта из [2] был бы NameError. Вызовов cv.color: 57 (01) + 50 (02) + 12 (04) + 2 (05) = 121.
2. **л02 [111] `fontsize=0.9 * plt.rcParams['legend.fontsize']`** после снятия cv-сетапа падал (строка 'medium'): заменил на `plt.rcParams['font.size']`.
3. **README л01 и докстринг генератора** — поправлены 3 упоминания `demo/` → `data/` (сверх буквы брифа; иначе битые ссылки). Это затронет записи сторожа ENV-60 (README 01) — F учтёт при новой базе.
4. **`test_VIS30.py`** удалён по отдельному указанию lead.
5. **Сторож** не трогал (по указанию lead — целиком F).

## Замечания для F / тестера

- I11: interact-ячейки л02 [68],[76] и л04 [18],[42],[88] не имеют сохранённого image/png (widget-view+stdout) — как и на базе.
- I5: 05[31] (тайминги) и 06[60],[84] (widget-display в свежем прогоне) — неправленые ячейки, сохранённые выводы оставлены как в базе; при сравнении свежих прогонов их надо исключить/нормализовать.
- Остальные (не-VIS) тесты л01–06, завязанные на старое состояние (например `test_L01_01.py` — ждёт `demo/…csv` в README; `test_ENV13.py` — пары тем), мною не правились (вне брифа) — их надо адаптировать/удалить в волнах 2–4.

