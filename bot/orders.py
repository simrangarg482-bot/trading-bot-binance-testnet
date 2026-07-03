"""
Order placement orchestration: ties together validation, the API client,
and human-readable output formatting.
"""

import logging
from typing import Optional

from .client import BinanceFuturesTestnetClient, OrderExecutionError
from .validators import OrderRequest, ValidationError, build_order_request


def format_request_summary(order: OrderRequest) -> str:
    lines = [
        "Order Request Summary",
        "----------------------",
        f"Symbol:      {order.symbol}",
        f"Side:        {order.side}",
        f"Type:        {order.order_type}",
        f"Quantity:    {order.quantity}",
    ]
    if order.price is not None:
        lines.append(f"Price:       {order.price}")
        lines.append(f"TimeInForce: {order.time_in_force}")
    if order.stop_price is not None:
        lines.append(f"Stop Price:  {order.stop_price}")
    return "\n".join(lines)


def format_response_summary(response: dict) -> str:
    order_id = response.get("orderId", "N/A")
    status = response.get("status", "N/A")
    executed_qty = response.get("executedQty", "N/A")
    avg_price = response.get("avgPrice", response.get("price", "N/A"))

    lines = [
        "Order Response",
        "---------------",
        f"Order ID:      {order_id}",
        f"Status:        {status}",
        f"Executed Qty:  {executed_qty}",
        f"Avg Price:     {avg_price}",
    ]
    return "\n".join(lines)


def place_validated_order(
    client: BinanceFuturesTestnetClient,
    logger: logging.Logger,
    symbol: str,
    side: str,
    order_type: str,
    quantity,
    price=None,
    stop_price=None,
    time_in_force: str = "GTC",
) -> Optional[dict]:
    """Validate CLI input, place the order, and print a formatted result.

    Returns the raw Binance response dict on success, or None on failure
    (the error is logged and printed; the function does not raise so the
    CLI can control the process exit code).
    """
    try:
        order = build_order_request(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            time_in_force=time_in_force,
        )
    except ValidationError as exc:
        logger.error(f"Validation failed: {exc}")
        print(f"\n[FAILED] Invalid input: {exc}\n")
        return None

    print("\n" + format_request_summary(order) + "\n")
    logger.info(f"Validated order request: {order}")

    try:
        response = client.place_order(
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
            stop_price=order.stop_price,
            time_in_force=order.time_in_force,
        )
    except OrderExecutionError as exc:
        logger.error(f"Order execution failed: {exc}")
        print(f"[FAILED] Could not place order: {exc}\n")
        return None

    print(format_response_summary(response))
    print("\n[SUCCESS] Order placed successfully.\n")
    return response
