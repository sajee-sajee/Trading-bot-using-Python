from bot.client import BinanceFuturesClient
from bot import validators

def place_order(
    client: BinanceFuturesClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float = None,
    stop_price: float = None
) -> dict:
    """
    Validates arguments and places an order on the Binance Futures Testnet.
    Returns the parsed order response from the API.
    """
    # Validate and normalize parameters
    symbol = validators.validate_symbol(symbol)
    side = validators.validate_side(side)
    order_type = validators.validate_order_type(order_type)
    quantity = validators.validate_quantity(quantity)
    
    # Validation based on order type
    if order_type == "LIMIT":
        price = validators.validate_price(price, is_required=True)
    else:
        # For non-limit orders, validate but don't require price (or ignore it)
        price = validators.validate_price(price, is_required=False)

    if order_type == "STOP_MARKET":
        stop_price = validators.validate_stop_price(stop_price, is_required=True)
    else:
        stop_price = validators.validate_stop_price(stop_price, is_required=False)

    # Build base payload
    payload = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity
    }

    # Add specific order type parameters
    if order_type == "LIMIT":
        payload["price"] = price
        payload["timeInForce"] = "GTC"  # Good Till Cancel is standard default
        
    elif order_type == "STOP_MARKET":
        payload["stopPrice"] = stop_price
        
    # Execute the request (must be SIGNED)
    response = client.request("POST", "/fapi/v1/order", params=payload, signed=True)
    return response

def format_order_summary(response: dict) -> dict:
    """
    Extracts key fields from the Binance order response for summary printing.
    """
    # Extract common fields with fallbacks
    order_id = response.get("orderId")
    status = response.get("status")
    executed_qty = response.get("executedQty", "0.0")
    
    # Binance Futures API response usually returns avgPrice, or it might be computed from cumQuote / executedQty
    avg_price = response.get("avgPrice")
    if not avg_price or float(avg_price) == 0:
        cum_qty = float(response.get("executedQty", 0))
        cum_quote = float(response.get("cumQuote", 0))
        if cum_qty > 0:
            avg_price = str(round(cum_quote / cum_qty, 5))
        else:
            avg_price = "0.0"

    orig_qty = response.get("origQty")
    price = response.get("price")
    side = response.get("side")
    order_type = response.get("type")
    
    return {
        "orderId": order_id,
        "status": status,
        "side": side,
        "type": order_type,
        "origQty": orig_qty,
        "executedQty": executed_qty,
        "price": price,
        "avgPrice": avg_price
    }
