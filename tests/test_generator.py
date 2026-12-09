# =============================================================================
# Project     : Password Studio
# File        : test_generator.py
# Description : Tests password generation, character options, and strength.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Test password generation, character options, and strength."""

from secrets import choice
from string import ascii_lowercase, ascii_uppercase, digits, punctuation

import pytest

from password_studio import generator
from password_studio.generator import (
    MAX_LENGTH,
    MIN_LENGTH,
    generate_password,
    strength_bits,
)


@pytest.mark.parametrize("length", [MIN_LENGTH, 16, 32, MAX_LENGTH])
def test_password_has_exact_length(length):
    assert len(generate_password(length)) == length


@pytest.mark.parametrize(
    "charset", [ascii_lowercase, ascii_uppercase, digits, punctuation]
)
def test_password_contains_every_character_type(charset):
    for _ in range(50):
        assert any(char in charset for char in generate_password(MIN_LENGTH))


@pytest.mark.parametrize("length", [-1, 0, 2, MIN_LENGTH - 1, MAX_LENGTH + 1])
def test_invalid_length_raises(length):
    with pytest.raises(ValueError, match="between"):
        generate_password(length)


def test_passwords_are_random():
    unique_count = len({generate_password(16) for _ in range(20)})
    assert unique_count == 20


def test_default_symbols_use_exactly_the_shell_safe_set(monkeypatch):
    pools = []

    def record_pool(pool):
        pools.append(pool)
        return choice(pool)

    monkeypatch.setattr(generator, "choice", record_pool)
    generate_password(MIN_LENGTH)

    expected_groups = [ascii_lowercase, ascii_uppercase, digits, "-_.+:="]
    assert pools[:4] == expected_groups
    assert pools[4:] == ["".join(expected_groups)] * (MIN_LENGTH - 4)


@pytest.mark.parametrize(
    ("symbols", "shell_safe", "expected_symbols"),
    [(False, True, ""), (False, False, ""), (True, False, punctuation)],
)
def test_symbol_options(symbols, shell_safe, expected_symbols):
    value = generate_password(32, symbols=symbols, shell_safe=shell_safe)
    has_symbol = any(char in punctuation for char in value)
    stays_in_alphabet = all(
        char in ascii_lowercase + ascii_uppercase + digits + expected_symbols
        for char in value
    )
    assert has_symbol is bool(expected_symbols)
    assert stays_in_alphabet


@pytest.mark.parametrize("symbols", [True, False])
def test_ambiguous_characters_are_removed_from_every_draw(monkeypatch, symbols):
    pools = []

    def record_pool(pool):
        pools.append(pool)
        return choice(pool)

    monkeypatch.setattr(generator, "choice", record_pool)
    generate_password(MIN_LENGTH, symbols=symbols, avoid_ambiguous=True)

    assert pools
    assert all(char not in pool for pool in pools for char in "0O1lI|")


def test_avoid_ambiguous_removes_pipe_with_full_symbols(monkeypatch):
    def prefer_pipe(pool):
        return "|" if "|" in pool else pool[0]

    monkeypatch.setattr(generator, "choice", prefer_pipe)
    value = generate_password(MIN_LENGTH, shell_safe=False, avoid_ambiguous=True)

    has_pipe = "|" in value
    assert not has_pipe


def test_generator_and_estimate_do_not_write_output(capsys):
    generate_password(16)
    strength_bits(16)
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("length", "expected"),
    [
        (8, 46.371867),
        (10, 58.961830),
        (12, 71.203870),
        (16, 95.772009),
        (20, 120.246707),
    ],
)
def test_strength_bits_with_default_options(length, expected):
    assert strength_bits(length) == pytest.approx(expected, abs=1e-6, rel=0)


@pytest.mark.parametrize(
    ("symbols", "shell_safe", "avoid_ambiguous", "expected"),
    [
        (False, True, False, 94.612786),
        (False, False, False, 94.612786),
        (True, False, False, 103.792559),
        (True, True, True, 93.955826),
        (True, False, True, 102.110880),
        (False, True, True, 92.541816),
        (False, False, True, 92.541816),
    ],
)
def test_strength_bits_uses_the_selected_alphabet(
    symbols, shell_safe, avoid_ambiguous, expected
):
    result = strength_bits(16, symbols, shell_safe, avoid_ambiguous)
    assert result == pytest.approx(expected, abs=1e-6, rel=0)


@pytest.mark.parametrize("function", [generate_password, strength_bits])
@pytest.mark.parametrize("length", [True, 8.0, "8", None])
def test_non_integer_lengths_raise(function, length):
    with pytest.raises(TypeError, match="integer"):
        function(length)


@pytest.mark.parametrize("length", [MIN_LENGTH - 1, MAX_LENGTH + 1])
def test_strength_bits_rejects_out_of_range_lengths(length):
    with pytest.raises(ValueError, match="between"):
        strength_bits(length)
