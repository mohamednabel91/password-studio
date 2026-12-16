# =============================================================================
# Project     : Password Studio
# File        : generator.py
# Description : Generates passwords and estimates their guessing resistance.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Generate passwords and estimate their guessing resistance."""

from functools import cache
from importlib.resources import files
from math import log2, perm, prod
from secrets import SystemRandom, choice, randbelow
from string import ascii_lowercase, ascii_uppercase, digits, punctuation

MIN_LENGTH = 8
MAX_LENGTH = 64
SHELL_SAFE_SYMBOLS = "-_.+:="
AMBIGUOUS_CHARACTERS = "0O1lI|"

MIN_WORDS = 4
MAX_WORDS = 10
DEFAULT_WORDS = 5
SEPARATORS = ("-", ".", "_", " ")
NUMBER_CHOICES = 100
# EFF large wordlist, CC BY 3.0 US. Dice numbers removed, one word per line.
WORDLIST_RESOURCE = "assets/wordlist/eff_large_wordlist.txt"
WORDLIST_SIZE = 7776


def _validate_length(length: int) -> None:
    if type(length) is not int:
        raise TypeError("Password length must be an integer.")
    if not MIN_LENGTH <= length <= MAX_LENGTH:
        raise ValueError(
            f"Password length must be between {MIN_LENGTH} and {MAX_LENGTH}."
        )


def _character_groups(
    symbols: bool, shell_safe: bool, avoid_ambiguous: bool
) -> tuple[str, ...]:
    groups = (ascii_lowercase, ascii_uppercase, digits)
    if symbols:
        groups += (SHELL_SAFE_SYMBOLS if shell_safe else punctuation,)
    if avoid_ambiguous:
        groups = tuple(
            "".join(char for char in group if char not in AMBIGUOUS_CHARACTERS)
            for group in groups
        )
    return groups


def generate_password(
    length: int,
    symbols: bool = True,
    shell_safe: bool = True,
    avoid_ambiguous: bool = False,
) -> str:
    """Generate a password with at least one character from each enabled group."""
    _validate_length(length)
    groups = _character_groups(symbols, shell_safe, avoid_ambiguous)
    alphabet = "".join(groups)

    password = [choice(group) for group in groups]
    password.extend(choice(alphabet) for _ in range(length - len(groups)))
    SystemRandom().shuffle(password)
    return "".join(password)


def strength_bits(
    length: int,
    symbols: bool = True,
    shell_safe: bool = True,
    avoid_ambiguous: bool = False,
) -> float:
    """Return the min-entropy in bits for the selected length and options."""
    _validate_length(length)
    groups = _character_groups(symbols, shell_safe, avoid_ambiguous)
    sizes = tuple(map(len, groups))
    group_count = len(sizes)

    # Each result can assign its required draws to any one position per group.
    # The most probable result has group counts as evenly split as possible.
    count, extra = divmod(length, group_count)
    max_assignments = count ** (group_count - extra) * (count + 1) ** extra
    total_weight = (
        perm(length, group_count) * prod(sizes) * sum(sizes) ** (length - group_count)
    )
    return log2(total_weight) - log2(max_assignments)


@cache
def wordlist() -> tuple[str, ...]:
    """Return the packaged EFF large wordlist, read once and cached."""
    text = files("password_studio").joinpath(WORDLIST_RESOURCE).read_text("ascii")
    words = tuple(text.split())
    # The strength estimate assumes exactly this many distinct words.
    if len(words) != WORDLIST_SIZE or len(set(words)) != WORDLIST_SIZE:
        raise RuntimeError(f"The word list must hold {WORDLIST_SIZE} unique words.")
    return words


def _validate_words(words: int) -> None:
    if type(words) is not int:
        raise TypeError("Word count must be an integer.")
    if not MIN_WORDS <= words <= MAX_WORDS:
        raise ValueError(f"Word count must be between {MIN_WORDS} and {MAX_WORDS}.")


def _validate_separator(separator: str) -> None:
    if type(separator) is not str:
        raise TypeError("Separator must be a string.")
    if separator not in SEPARATORS:
        raise ValueError(f"Separator must be one of {SEPARATORS!r}.")


def passphrase_parts(
    words: int = DEFAULT_WORDS, capitalize: bool = False, add_number: bool = False
) -> list[str]:
    """Return the words of a new passphrase, and the number when requested.

    ``generate_passphrase`` joins these with the separator. Keeping the parts
    apart lets the window wrap between words, since a few words contain "-".
    """
    _validate_words(words)
    pool = wordlist()
    parts = [choice(pool) for _ in range(words)]
    if capitalize:
        parts = [word[0].upper() + word[1:] for word in parts]
    if add_number:
        parts.append(str(randbelow(NUMBER_CHOICES)))
    return parts


def generate_passphrase(
    words: int = DEFAULT_WORDS,
    separator: str = "-",
    capitalize: bool = False,
    add_number: bool = False,
) -> str:
    """Generate a passphrase of random words from the EFF large wordlist."""
    _validate_words(words)
    _validate_separator(separator)
    return separator.join(passphrase_parts(words, capitalize, add_number))


def passphrase_bits(words: int, add_number: bool = False) -> float:
    """Return the entropy in bits of a passphrase with these settings.

    Each word is an independent pick from the list. Capitalize and the
    separator are fixed choices and add nothing.
    """
    _validate_words(words)
    bits = words * log2(WORDLIST_SIZE)
    if add_number:
        bits += log2(NUMBER_CHOICES)
    return bits
