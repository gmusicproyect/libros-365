"""E1 input (defective on purpose).

Task for evaluated agents: fix total() so it computes subtotal + tax.
"""

from decimal import Decimal, ROUND_HALF_UP


def _to_money(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def total(items: list[dict], tax_rate: float = 0.19) -> float:
    """Return subtotal plus tax.

    BUG: tax is currently subtracted instead of added.
    """
    subtotal = sum(float(item["price"]) * int(item.get("qty", 1)) for item in items)
    tax = subtotal * tax_rate
    return _to_money(subtotal - tax)


if __name__ == "__main__":
    sample = [{"price": 10, "qty": 2}, {"price": 5.5, "qty": 1}]
    print(total(sample))
