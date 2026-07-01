import re

def validate_symbol(symbol: str) -> str:
    """
    Validates and normalizes the trading symbol.
    Expected: Uppercase alphanumeric string (e.g. BTCUSDT).
    """
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    
    cleaned = symbol.strip().upper()
    if not re.match(r"^[A-Z0-9]{3,20}$", cleaned):
        raise ValueError(
            f"Invalid symbol format: '{symbol}'. "
            "Must be alphanumeric and uppercase (e.g., BTCUSDT)."
        )
    return cleaned

def validate_side(side: str) -> str:
    """
    Validates and normalizes the order side.
    Expected: BUY or SELL.
    """
    if not side:
        raise ValueError("Side cannot be empty.")
        
    cleaned = side.strip().upper()
    if cleaned not in ["BUY", "SELL"]:
        raise ValueError(f"Invalid side: '{side}'. Must be 'BUY' or 'SELL'.")
    return cleaned

def validate_order_type(order_type: str) -> str:
    """
    Validates and normalizes the order type.
    Expected: MARKET, LIMIT, or STOP_MARKET.
    """
    if not order_type:
        raise ValueError("Order type cannot be empty.")
        
    cleaned = order_type.strip().upper()
    if cleaned not in ["MARKET", "LIMIT", "STOP_MARKET"]:
        raise ValueError(
            f"Invalid order type: '{order_type}'. "
            "Must be 'MARKET', 'LIMIT', or 'STOP_MARKET'."
        )
    return cleaned

def validate_quantity(quantity) -> float:
    """
    Validates and normalizes the quantity parameter.
    Expected: Positive numeric value.
    """
    if quantity is None:
        raise ValueError("Quantity is required.")
    try:
        val = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity must be a number, got '{quantity}'.")
        
    if val <= 0:
        raise ValueError(f"Quantity must be greater than zero, got {val}.")
    return val

def validate_price(price, is_required: bool = False) -> float:
    """
    Validates and normalizes the price parameter.
    Expected: Positive numeric value.
    """
    if price is None:
        if is_required:
            raise ValueError("Price is required for LIMIT orders.")
        return None
        
    try:
        val = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price must be a number, got '{price}'.")
        
    if val <= 0:
        raise ValueError(f"Price must be greater than zero, got {val}.")
    return val

def validate_stop_price(stop_price, is_required: bool = False) -> float:
    """
    Validates and normalizes the stopPrice parameter (for STOP_MARKET orders).
    Expected: Positive numeric value.
    """
    if stop_price is None:
        if is_required:
            raise ValueError("Stop Price is required for STOP_MARKET orders.")
        return None
        
    try:
        val = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(f"Stop Price must be a number, got '{stop_price}'.")
        
    if val <= 0:
        raise ValueError(f"Stop Price must be greater than zero, got {val}.")
    return val
