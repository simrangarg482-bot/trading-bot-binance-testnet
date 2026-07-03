"""Unit tests for bot.validators — run with: pytest"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from bot.validators import build_order_request, ValidationError


def test_valid_market_order():
    order = build_order_request("btcusdt", "buy", "market", "0.01")
    assert order.symbol == "BTCUSDT"
    assert order.side == "BUY"
    assert order.order_type == "MARKET"
    assert order.quantity == 0.01
    assert order.price is None


def test_valid_limit_order():
    order = build_order_request("ETHUSDT", "SELL", "LIMIT", "1.5", price="3000")
    assert order.order_type == "LIMIT"
    assert order.price == 3000.0
    assert order.time_in_force == "GTC"


def test_limit_order_missing_price_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "LIMIT", "0.01")


def test_market_order_with_price_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "0.01", price="1000")


def test_invalid_side_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "HOLD", "MARKET", "0.01")


def test_invalid_symbol_raises():
    with pytest.raises(ValidationError):
        build_order_request("btc-usdt", "BUY", "MARKET", "0.01")


def test_negative_quantity_raises():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "BUY", "MARKET", "-1")


def test_stop_market_requires_stop_price():
    with pytest.raises(ValidationError):
        build_order_request("BTCUSDT", "SELL", "STOP_MARKET", "0.01")

    order = build_order_request("BTCUSDT", "SELL", "STOP_MARKET", "0.01", stop_price="60000")
    assert order.stop_price == 60000.0
