"""Свидетели AI-05b (DL-35): ревизия проверки конфигурации ppa_errors — реестр расширяем, PPA-01…20 заморожены."""
import re

import test_AI_05 as T

TEXT = T.TOML.read_text(encoding="utf-8")
NEW24 = '\n# PPA-24: предпилотное допущение — тест\n[ppa_24]\nvalue = 1\nunit = "min"\n'


def test_real_config_ok():
    assert T.ppa_errors(TEXT) == []


def test_ppa07_value_edit_fails():
    bad = TEXT.replace("[ppa_07]\nvalue = 365", "[ppa_07]\nvalue = 366")
    assert bad != TEXT
    assert any("ppa_07" in e for e in T.ppa_errors(bad))


def test_frozen_section_removal_fails():
    bad = re.sub(r"# PPA-19:.*?\n\n", "", TEXT, flags=re.S)
    assert any("ppa_19" in e for e in T.ppa_errors(bad))


def test_numbering_gap_fails():
    bad = TEXT + NEW24.replace("24", "25")
    assert T.ppa_errors(bad)


def test_section_without_marker_fails():
    bad = TEXT + NEW24.replace("# PPA-24: предпилотное допущение — тест\n", "")
    assert any("маркера" in e for e in T.ppa_errors(bad))


def test_section_without_unit_fails():
    bad = TEXT + NEW24.replace('unit = "min"\n', "")
    assert any("unit/task" in e for e in T.ppa_errors(bad))


def test_correct_ppa24_passes():
    assert T.ppa_errors(TEXT + NEW24) == []


def test_new_values_pinned():
    bad = TEXT.replace("value = 14\n", "value = 15\n")
    assert any("ppa_22" in e for e in T.ppa_errors(bad))
