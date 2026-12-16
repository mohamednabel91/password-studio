# =============================================================================
# Project     : Password Studio
# File        : test_generator.py
# Description : Tests password generation, character options, and strength.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Test password generation, character options, and strength."""

import re
import secrets
from importlib.resources import files
from secrets import choice
from string import ascii_lowercase, ascii_uppercase, digits, punctuation

import pytest

from password_studio import generator
from password_studio.generator import (
    DEFAULT_WORDS,
    MAX_LENGTH,
    MAX_WORDS,
    MIN_LENGTH,
    MIN_WORDS,
    SEPARATORS,
    WORDLIST_RESOURCE,
    generate_passphrase,
    generate_password,
    passphrase_bits,
    strength_bits,
    wordlist,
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


# ----- passphrases -------------------------------------------------------


def test_wordlist_has_7776_unique_lowercase_entries():
    words = wordlist()
    assert len(words) == 7776
    assert len(set(words)) == 7776
    assert all(re.fullmatch(r"[a-z-]+", word) for word in words)


def test_wordlist_loads_once_through_importlib_resources():
    resource = files("password_studio").joinpath(WORDLIST_RESOURCE)
    assert resource.is_file()
    assert tuple(resource.read_text("ascii").split()) == wordlist()
    assert wordlist() is wordlist()


def test_passphrase_words_are_picked_with_secrets(monkeypatch):
    assert generator.choice is secrets.choice
    assert generator.randbelow is secrets.randbelow
    monkeypatch.setattr(generator, "choice", lambda _pool: "river")
    assert generate_passphrase() == "river-river-river-river-river"


@pytest.mark.parametrize("words", range(MIN_WORDS, MAX_WORDS + 1))
def test_passphrase_has_the_requested_word_count(words):
    assert len(generate_passphrase(words, separator=" ").split(" ")) == words


def test_passphrase_default_is_five_words():
    assert DEFAULT_WORDS == 5
    assert len(generate_passphrase(separator=" ").split(" ")) == 5


@pytest.mark.parametrize("separator", SEPARATORS)
def test_passphrase_uses_the_separator(monkeypatch, separator):
    assert SEPARATORS == ("-", ".", "_", " ")
    monkeypatch.setattr(generator, "choice", lambda _pool: "orbit")
    assert generate_passphrase(4, separator) == separator.join(["orbit"] * 4)


def test_every_passphrase_word_comes_from_the_list():
    known = set(wordlist())
    for _ in range(200):
        assert set(generate_passphrase(MAX_WORDS, separator=" ").split(" ")) <= known


def test_capitalize_upper_cases_the_first_letter_of_every_word(monkeypatch):
    picks = iter(["t-shirt", "river", "candle", "orbit"])
    monkeypatch.setattr(generator, "choice", lambda _pool: next(picks))
    assert generate_passphrase(4, capitalize=True) == "T-shirt-River-Candle-Orbit"


def test_add_number_appends_separator_and_number_below_100(monkeypatch):
    limits = []
    monkeypatch.setattr(generator, "choice", lambda _pool: "quiet")
    monkeypatch.setattr(
        generator, "randbelow", lambda limit: limits.append(limit) or 57
    )
    assert generate_passphrase(4, ".", add_number=True) == "quiet.quiet.quiet.quiet.57"
    assert limits == [100]


def test_add_number_is_a_real_number_from_0_to_99():
    for _ in range(200):
        *words, number = generate_passphrase(4, " ", add_number=True).split(" ")
        assert len(words) == 4
        assert number.isdigit()
        assert 0 <= int(number) <= 99
        assert number == str(int(number))


@pytest.mark.parametrize("words", [True, 5.0, "5", None])
def test_non_integer_word_counts_raise(words):
    with pytest.raises(TypeError, match="integer"):
        generate_passphrase(words)
    with pytest.raises(TypeError, match="integer"):
        passphrase_bits(words)


@pytest.mark.parametrize("words", [-1, 0, MIN_WORDS - 1, MAX_WORDS + 1])
def test_out_of_range_word_counts_raise(words):
    with pytest.raises(ValueError, match="between 4 and 10"):
        generate_passphrase(words)
    with pytest.raises(ValueError, match="between 4 and 10"):
        passphrase_bits(words)


@pytest.mark.parametrize(
    ("separator", "error"),
    [
        ("", ValueError),
        (",", ValueError),
        ("--", ValueError),
        ("\t", ValueError),
        (None, TypeError),
        (1, TypeError),
    ],
)
def test_invalid_separators_raise(separator, error):
    with pytest.raises(error, match="Separator"):
        generate_passphrase(separator=separator)


@pytest.mark.parametrize(
    ("words", "add_number", "expected"),
    [(5, False, 64.6), (5, True, 71.3), (4, False, 51.7), (10, True, 135.9)],
)
def test_passphrase_bits(words, add_number, expected):
    assert passphrase_bits(words, add_number) == pytest.approx(expected, abs=0.05)
