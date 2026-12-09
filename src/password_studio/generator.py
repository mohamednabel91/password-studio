# =============================================================================
# Project     : Password Studio
# File        : generator.py
# Description : Generates passwords and estimates their guessing resistance.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Generate passwords and estimate their guessing resistance."""

from math import log2, perm, prod
from secrets import SystemRandom, choice
from string import ascii_lowercase, ascii_uppercase, digits, punctuation

MIN_LENGTH = 8
MAX_LENGTH = 64
SHELL_SAFE_SYMBOLS = "-_.+:="
AMBIGUOUS_CHARACTERS = "0O1lI|"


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
