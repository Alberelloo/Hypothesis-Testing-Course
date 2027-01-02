# PF-4-5 — отчёт кодера: student-тексты П4 без цифр вне кода (P4-01 v1.1)

Ветка **PF-4-5**, worktree `.course-tools/work/pf45`, от main `e77ab80e` (P4-01 v1.1). Не push.
Исправление падения CI: `site/build_versions.py::_check_v4_practice` — p4 student cell-000
(`# Практика П4…`): цифра вне кода.

## Изменено

- `practice-kit/skeletons/p4-sequential/text/I.md` — H1 → «# Практика: последовательное тестирование —
  план взглядов, границы и честная остановка» (без «П4»).
- `practice-kit/skeletons/p4-sequential/text/DATA.md` — «те же, что в двух предыдущих практиках» вместо
  «в П2 и П3»; строка `sessions.csv` — флаги `order`/`payment_error` как `(`0` — нет, `1` — да)` в коде.
- `practice-kit/skeletons/p4-sequential/text/CRIT.md` — последняя строка без «§7»: «Стоп-фразы и
  «незначимо = безопасно» снижают оценку объяснения; числа в текстах — только из реестра сборки.»
- `tests/p4_02_baseline.py` — `CANONICAL_TEACHER_NB_SHA256` → `0456b00f…b207e1c`,
  `CANONICAL_STUDENT_NB_SHA256` → `575f971e…362c473`; numbers/truth/seed не менялись.
- `tests/test_PF_common.py` — `student_sha` P4 в `Expect` → `575f971e…362c473`.
- `practice-kit/reviews/p4-sequential-ecom@1.json` — `notebook_sha256` → `0456b00f…b207e1c`,
  в `reviewer` дописано «PF-4-5: student-тексты P4-01 v1.1 — без цифр вне кода».
- `reports/coder-PF-4-5.md` — этот отчёт.
- Итого 4 строки в `text/*` (3 файла), без иных правок текстов/кода/кита.

## Пересобранный канон 7300

`practice_kit build --case p4-sequential-ecom --out .course-tools/work/pf-4-2/w1 --reviewer "…"` → OK;
70 ячеек (44 markdown + 26 code), 188 чисел, сид 7300, все checks (L1, D1, A1, K1, K2) `ok: true`.

| артефакт | sha256 | сравнение |
|---|---|---|
| teacher `practice.ipynb` | `0456b00f3fad1335ccb8aa59771ee5c13dd1b23320722209336406a55b207e1c` | новый (совпал с ориентиром GLM) |
| student `student/practice.ipynb` | `575f971ed477c39fe1cb90b4798f9cf9640e6650b70b423b401967d56362c473` | новый (совпал с ориентиром GLM) |
| `numbers.json` | `e33eeb9af667284adb7f99cac162cd22116a2a6ebe5e7c7973a4492f03f0da52` | не изменился |
| `data/truth.json` | `7064dacf2b132caff9bad740eab9c4bc6afae853662edfa7fd57f310fde1f634` | не изменился |

## Проверки

- `site/build_versions.py::_check_v4_practice('p4', …)` на раскладке пересобранного w1 → **OK**
  (student 8 ячеек, markdown-ячейки без цифр вне кода, teacher/openers согласованы, банк билетов на месте).
- `pytest tests/test_P4_case.py tests/test_P4_teacher.py tests/test_P4_stats.py -q` → **32 passed** (57.05s).
- `pytest tests/test_PF_common.py -q -k p4-sequential` → **10 passed, 30 deselected** (18.16s).
- `pytest tests/test_P1_05_kit.py::test_i11_p2_p7_build_matches_review_sha -q` → **6 passed** (38.75s).
- `python site/build_site.py` → rc 0.
- Полный `pytest tests -q -x` и полный `build_versions.py` (со сборкой всех практик) не гонялись;
  проверен именно `_check_v4_practice` на раскладке P4.

## Отклонения

Нет: 4 строки применены дословно по P4-01 v1.1 (`e77ab80e`), sha teacher/student совпали с ориентирами
GLM; numbers/truth не изменились; других правок вне scope нет.
