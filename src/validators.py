"""
Input validation helpers for the Binance trading bot CLI.
All functions raise ValueError with a human-readable message on bad input.
"""

from typing import Optional

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}

# Binance Futures minimum notional (qty * price >= 100 USDT for most pairs)
MIN_NOTIONAL_USDT = 100.0


def validate_side(side: str) -> str:
    """Normalise and validate order side."""
    upper = side.upper()
    if upper not in VALID_SIDES:
        raise ValueError(f"Side must be one of {sorted(VALID_SIDES)}, got '{side}'")
    return upper


def validate_order_type(order_type: str) -> str:
    """Normalise and validate order type."""
    upper = order_type.upper()
    if upper not in VALID_ORDER_TYPES:
        raise ValueError(f"Order type must be one of {sorted(VALID_ORDER_TYPES)}, got '{order_type}'")
    return upper


def validate_quantity(quantity: float) -> float:
    """Validate that quantity is a positive number."""
    if quantity <= 0:
        raise ValueError(f"Quantity must be positive, got {quantity}")
    return quantity


def validate_price(price: Optional[float], order_type: str) -> Optional[float]:
    """
    Validate price field.
    - LIMIT orders: price must be a positive number
    - MARKET orders: price must be None (or is silently ignored)
    """
    if order_type.upper() == "LIMIT":
        if price is None:
            raise ValueError("Price is required for LIMIT orders (--price)")
        if price <= 0:
            raise ValueError(f"Price must be positive, got {price}")
    return price


def validate_symbol(symbol: str) -> str:
    """Basic symbol sanity check — non-empty, uppercase, no spaces."""
    s = symbol.strip().upper()
    if not s:
        raise ValueError("Symbol must not be empty")
    if " " in s:
        raise ValueError(f"Symbol must not contain spaces, got '{symbol}'")
    return s


def validate_all(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float],
) -> dict:
    """
    Run all validators and return a dict of normalised values.
    Raises ValueError on the first problem found.
    """
    return {
        "symbol": validate_symbol(symbol),
        "side": validate_side(side),
        "order_type": validate_order_type(order_type),
        "quantity": validate_quantity(quantity),
        "price": validate_price(price, order_type),
    }
