"""
demo_mock_run.py

This script is NOT part of the deliverable — it exists only so you can see
the exact log format the bot produces, without needing live API keys or
network access. It monkey-patches BinanceFuturesTestnetClient.place_order
with a fake response shaped like a real Binance Futures order response.

Run it with: python demo_mock_run.py
Then inspect logs/trading_bot.log.

To generate the REAL log files required for submission, run cli.py against
your own Binance Futures Testnet API key/secret (see README.md).
"""

from unittest.mock import patch

from bot.client import BinanceFuturesTestnetClient
from bot.logging_config import setup_logger
from bot.orders import place_validated_order

FAKE_MARKET_RESPONSE = {
    "orderId": 5001234567,
    "symbol": "BTCUSDT",
    "status": "FILLED",
    "clientOrderId": "demo-market-001",
    "price": "0",
    "avgPrice": "65210.50",
    "origQty": "0.01",
    "executedQty": "0.01",
    "cumQuote": "652.1050",
    "timeInForce": "GTC",
    "type": "MARKET",
    "side": "BUY",
}

FAKE_LIMIT_RESPONSE = {
    "orderId": 5001234599,
    "symbol": "ETHUSDT",
    "status": "NEW",
    "clientOrderId": "demo-limit-001",
    "price": "3000.00",
    "avgPrice": "0.00",
    "origQty": "1.5",
    "executedQty": "0",
    "cumQuote": "0",
    "timeInForce": "GTC",
    "type": "LIMIT",
    "side": "SELL",
}


def main():
    logger = setup_logger()

    with patch.object(BinanceFuturesTestnetClient, "__init__", lambda self, *a, **k: setattr(self, "logger", logger) or setattr(self, "client", None)):
        client = BinanceFuturesTestnetClient("demo", "demo")

        with patch.object(BinanceFuturesTestnetClient, "place_order", return_value=FAKE_MARKET_RESPONSE):
            print("=== Simulated MARKET order ===")
            place_validated_order(
                client, logger, symbol="BTCUSDT", side="BUY",
                order_type="MARKET", quantity="0.01",
            )

        with patch.object(BinanceFuturesTestnetClient, "place_order", return_value=FAKE_LIMIT_RESPONSE):
            print("=== Simulated LIMIT order ===")
            place_validated_order(
                client, logger, symbol="ETHUSDT", side="SELL",
                order_type="LIMIT", quantity="1.5", price="3000",
            )


if __name__ == "__main__":
    main()
