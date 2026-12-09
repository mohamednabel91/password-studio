# =============================================================================
# Project     : Password Studio
# File        : main.py
# Description : Calculates and prints an example order total in Kuwaiti dinars.
# Author      : Mohamed Nabel
# GitHub      : https://github.com/mohamednabel91
# Copyright   : (c) 2026 Mohamed Nabel
# =============================================================================

"""Calculates and prints an example order total in Kuwaiti dinars."""


def calculate_total(price: float, quantity: int) -> float:
    """Calculate the total price of items."""
    if price < 0 or quantity < 0:
        raise ValueError("Price and quantity must be non-negative.")

    return price * quantity


def main() -> None:
    total = calculate_total(2.500, 10)
    print(f"Total: {total:.3f} KWD")


if __name__ == "__main__":
    main()
