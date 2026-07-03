"""
Thin wrapper around the Binance Futures Testnet REST API.

Isolating all network/API concerns here keeps orders.py and cli.py free
of any Binance-specific details, so the underlying library (or a plain
`requests`-based implementation) can be swapped out without touching the
rest of the application.
"""

import logging
from typing import Optional

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from requests.exceptions import RequestException

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class TradingBotError(Exception):
    """Base exception for all bot-raised (non-Binance) errors."""


class OrderExecutionError(TradingBotError):
    """Raised when an order could not be placed for any reason."""


class BinanceFuturesTestnetClient:
    """Wraps python-binance's Client, pinned to the Futures Testnet."""

    def __init__(self, api_key: str, api_secret: str, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger("trading_bot")

        if not api_key or not api_secret:
            raise TradingBotError(
                "Missing API credentials. Set BINANCE_TESTNET_API_KEY and "
                "BINANCE_TESTNET_API_SECRET (e.g. in a .env file)."
            )

        try:
            self.client = Client(api_key, api_secret, testnet=True)
            # python-binance's `testnet=True` covers spot; explicitly pin
            # the futures endpoints to the testnet host as well so we
            # never accidentally hit mainnet futures.
            self.client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
        except Exception as exc:  # noqa: BLE001 - surfaced as a bot error
            self.logger.error(f"Failed to initialize Binance client: {exc}")
            raise TradingBotError(f"Could not initialize Binance client: {exc}") from exc

    def get_symbol_price(self, symbol: str) -> float:
        """Fetch the latest mark price for a symbol (used for sanity checks)."""
        try:
            self.logger.debug(f"Fetching mark price for {symbol}")
            ticker = self.client.futures_symbol_ticker(symbol=symbol)
            price = float(ticker["price"])
            self.logger.debug(f"Mark price for {symbol}: {price}")
            return price
        except (BinanceAPIException, RequestException) as exc:
            self.logger.warning(f"Could not fetch price for {symbol}: {exc}")
            raise OrderExecutionError(f"Could not fetch market price for {symbol}: {exc}") from exc

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """Place an order on Binance Futures Testnet and return the raw response.

        Raises OrderExecutionError on any API, order-validation, or network
        failure. All requests/responses are logged for auditing.
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price

        self.logger.info(f"Placing order -> request params: {params}")

        try:
            response = self.client.futures_create_order(**params)
            self.logger.info(f"Order placed successfully -> response: {response}")
            return response
        except BinanceAPIException as exc:
            self.logger.error(f"Binance API error while placing order: {exc}")
            raise OrderExecutionError(f"Binance API error: {exc.message} (code {exc.code})") from exc
        except BinanceOrderException as exc:
            self.logger.error(f"Binance order error while placing order: {exc}")
            raise OrderExecutionError(f"Binance order error: {exc}") from exc
        except RequestException as exc:
            self.logger.error(f"Network error while placing order: {exc}")
            raise OrderExecutionError(f"Network error contacting Binance Testnet: {exc}") from exc
        except Exception as exc:  # noqa: BLE001 - last-resort safety net
            self.logger.exception("Unexpected error while placing order")
            raise OrderExecutionError(f"Unexpected error: {exc}") from exc

    def get_order_status(self, symbol: str, order_id: int) -> dict:
        """Fetch the current status of a previously placed order."""
        try:
            self.logger.debug(f"Fetching status for order {order_id} ({symbol})")
            response = self.client.futures_get_order(symbol=symbol, orderId=order_id)
            self.logger.debug(f"Order status response: {response}")
            return response
        except (BinanceAPIException, RequestException) as exc:
            self.logger.error(f"Error fetching order status: {exc}")
            raise OrderExecutionError(f"Could not fetch order status: {exc}") from exc
