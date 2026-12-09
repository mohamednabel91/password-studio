# =============================================================================
# Project     : Password Studio
# File        : test_main.py
# Description : Tests total price calculation, invalid inputs, and the output of the example program.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Tests total price calculation, invalid inputs, and the output of the example program."""

import runpy

import pytest

from src.main import calculate_total, main


def test_normal_calculation():
    assert calculate_total(2.5, 10) == 25.0


def test_zero_quantity():
    assert calculate_total(2.5, 0) == 0.0


def test_zero_price():
    assert calculate_total(0.0, 10) == 0.0


def test_single_item():
    assert calculate_total(5.0, 1) == 5.0


def test_negative_price():
    with pytest.raises(ValueError):
        calculate_total(-5.0, 10)


def test_negative_quantity():
    with pytest.raises(ValueError):
        calculate_total(5.0, -1)


def test_main(capsys):
    main()

    captured = capsys.readouterr()
    assert captured.out == "Total: 25.000 KWD\n"


def test_module_execution(capsys):
    runpy.run_path("src/main.py", run_name="__main__")

    captured = capsys.readouterr()
    assert captured.out == "Total: 25.000 KWD\n"
