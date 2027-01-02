# -*- coding: utf-8 -*-
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_L02_02e import check_01, check_02, check_03, check_04, check_05

def test_l02_01d_01_targets(): check_01()
def test_l02_01d_02_structure(): check_02()
def test_l02_01d_03_registries(): check_03()
def test_l02_01d_04_headless(built_site): check_04(built_site)
def test_l02_01d_05_boundaries(): check_05()

def test_l02_01d_06_numcheck_actual(): check_03()
