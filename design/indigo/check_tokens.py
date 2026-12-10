# =============================================================================
# Project     : Password Studio
# File        : check_tokens.py
# Description : Define the Indigo contrast checks.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Define the Indigo contrast checks."""

# (foreground, background, minimum ratio)
PAIRS = [
    ("text", "surface", 4.5),
    ("text", "surface-2", 4.5),
    ("text", "bg", 4.5),
    ("text-muted", "surface", 4.5),
    ("text-muted", "surface-2", 4.5),
    ("primary-text", "primary", 4.5),
    ("primary-text", "primary-hover", 4.5),
    ("primary-text", "primary-active", 4.5),
    ("text", "surface-hover", 4.5),
    ("text-muted", "surface-hover", 4.5),
    ("text-muted", "bg", 4.5),
    ("text-muted", "primary-soft", 4.5),
    ("error", "surface-hover", 4.5),
    ("error-hover", "error-soft", 4.5),
    ("error-hover", "surface", 4.5),
    ("primary", "primary-soft", 4.5),
    ("success", "success-soft", 4.5),
    ("warning", "warning-soft", 4.5),
    ("error", "surface", 4.5),
    ("error", "error-soft", 4.5),
    ("primary", "surface", 3.0),
    ("focus-ring", "surface", 3.0),
    ("border-strong", "surface", 3.0),
    ("border-strong", "surface-2", 3.0),
    ("border-strong", "surface-hover", 3.0),
    ("primary", "surface-2", 3.0),
    # The focus ring is drawn focus-offset px outside the control, so it sits on
    # the card surface. These two pairs are where it lands in practice.
    ("focus-ring", "surface-2", 3.0),
    ("focus-ring", "surface-hover", 3.0),
]


def luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def ratio(fg, bg):
    hi, lo = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
