from typing import Any, Dict, Optional

from .client import BinanceClient
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def _build_payload(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> Dict[str, Any]:
    """Build the raw params dict for the Binance /fapi/v1/order endpoint."""
    payload: Dict[str, Any] = {
        "symbol": symbol,
        "side": side,
        "type": order_type,
        "quantity": quantity,
    }

    if order_type == "LIMIT":
        payload["price"] = price
        payload["timeInForce"] = "GTC"  # Good Till Cancelled

    if order_type == "STOP_MARKET":
        payload["stopPrice"] = price

    return payload


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: Optional[float] = None,
) -> Dict[str, Any]:
    payload = _build_payload(symbol, side, order_type, quantity, price)

    logger.info(
        "Placing %s %s order | symbol=%s qty=%s%s",
        side,
        order_type,
        symbol,
        quantity,
        f" price={price}" if price else "",
    )

    response = client.place_order(payload)

    logger.info(
        "Order placed successfully | orderId=%s status=%s executedQty=%s avgPrice=%s",
        response.get("orderId"),
        response.get("status"),
        response.get("executedQty"),
        response.get("avgPrice"),
    )

    return response
