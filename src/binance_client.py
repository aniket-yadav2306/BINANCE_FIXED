"""
Binance Futures Testnet API Client
Handles all interactions with Binance Futures Testnet API.
"""

import logging
import os
import time
from typing import Dict, Any, Optional
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException
import requests

logger = logging.getLogger(__name__)

# Testnet base URL — kept here for documentation; python-binance sets it via testnet=True
FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"

# Minimum notional value enforced by the testnet exchange (in USDT)
MIN_NOTIONAL_USDT = 100


class BinanceFuturesClient:
    def __init__(self, api_key: str, api_secret: str):
        self.api_key = api_key
        self.api_secret = api_secret

        # BUG FIX 1: python-binance's testnet=True only targets the SPOT testnet
        # (testnet.binance.vision). For FUTURES testnet we must override the
        # futures base URL explicitly after construction.
        self.client = Client(
            api_key=api_key,
            api_secret=api_secret,
        )
        # Override futures endpoints to point at the futures testnet
        self.client.FUTURES_URL = "https://testnet.binancefuture.com/fapi"
        self.client.FUTURES_DATA_URL = "https://testnet.binancefuture.com/futures/data"
        self.client.FUTURES_COIN_URL = "https://testnet.binancefuture.com/dapi"

        # BUG FIX 2: Timestamp sync must run AFTER the correct URL is set,
        # and must use futures_time(), not get_server_time() (which hits SPOT).
        self._sync_time()

        logger.info("Binance Futures Testnet client initialized")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sync_time(self) -> None:
        """Synchronise local clock with the exchange server clock."""
        try:
            server_time = self.client.futures_time()["serverTime"]
            local_time = int(time.time() * 1000)
            self.client.timestamp_offset = server_time - local_time
            logger.info(f"Timestamp offset set to {self.client.timestamp_offset} ms")
        except Exception as e:
            logger.warning(f"Could not sync timestamp: {e}")

    # ------------------------------------------------------------------
    # Order placement
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Place a MARKET or LIMIT order on Binance Futures Testnet.

        Args:
            symbol:     Trading pair (e.g., 'BTCUSDT')
            side:       'BUY' or 'SELL'
            order_type: 'MARKET' or 'LIMIT'
            quantity:   Order quantity (in base asset units)
            price:      Limit price — required for LIMIT orders, ignored for MARKET

        Returns:
            Raw order-response dict from the exchange

        Raises:
            ValueError:               on invalid argument combinations
            BinanceAPIException:      on exchange-side errors
            BinanceRequestException:  on malformed requests
            requests.RequestException: on network failures
        """
        try:
            logger.info(
                f"Placing {order_type} {side} order | "
                f"symbol={symbol} qty={quantity} price={price}"
            )

            order_params: Dict[str, Any] = {
                "symbol": symbol,
                "side": side,
                "type": order_type,
                "quantity": quantity,
            }

            if order_type == "LIMIT":
                if price is None:
                    raise ValueError("Price is required for LIMIT orders")
                order_params["price"] = price
                order_params["timeInForce"] = "GTC"  # Good Till Cancelled

            response = self.client.futures_create_order(**order_params)
            logger.info(f"Order placed successfully: {response}")
            return response

        except BinanceAPIException as e:
            logger.error(f"Binance API error [{e.status_code}] code={e.code}: {e.message}")
            raise
        except BinanceRequestException as e:
            logger.error(f"Binance request error: {e}")
            raise
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error: {e}")
            raise
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error placing order: {e}", exc_info=True)
            raise

    def place_stop_loss_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
        reduce_only: bool = True,
    ) -> Dict[str, Any]:
        """
        Place a STOP_MARKET stop-loss order.

        Convention:
          - LONG position -> side='SELL', stop_price below entry
          - SHORT position -> side='BUY',  stop_price above entry
        """
        try:
            logger.info(
                f"Placing STOP_MARKET {side} | symbol={symbol} qty={quantity} stop={stop_price}"
            )
            order_params: Dict[str, Any] = {
                "symbol": symbol,
                "side": side,
                "type": "STOP_MARKET",
                "quantity": quantity,
                "stopPrice": stop_price,
                # BUG FIX 4: reduceOnly must be a Python bool, not the string
                # 'true'/'false'. The old code used str(reduce_only).lower()
                # which sent the literal string "true" / "false" and was
                # rejected by the exchange with a parameter-type error.
                "reduceOnly": reduce_only,
            }
            response = self.client.futures_create_order(**order_params)
            logger.info(f"Stop-loss order placed: {response}")
            return response
        except Exception as e:
            logger.error(f"Error placing stop-loss order: {e}")
            raise

    def place_take_profit_order(
        self,
        symbol: str,
        side: str,
        quantity: float,
        stop_price: float,
        reduce_only: bool = True,
    ) -> Dict[str, Any]:
        """
        Place a TAKE_PROFIT_MARKET take-profit order.

        Convention:
          - LONG position -> side='SELL', stop_price above entry
          - SHORT position -> side='BUY',  stop_price below entry
        """
        try:
            logger.info(
                f"Placing TAKE_PROFIT_MARKET {side} | symbol={symbol} qty={quantity} stop={stop_price}"
            )
            order_params: Dict[str, Any] = {
                "symbol": symbol,
                "side": side,
                "type": "TAKE_PROFIT_MARKET",
                "quantity": quantity,
                "stopPrice": stop_price,
                "reduceOnly": reduce_only,  # BUG FIX 4 (same)
            }
            response = self.client.futures_create_order(**order_params)
            logger.info(f"Take-profit order placed: {response}")
            return response
        except Exception as e:
            logger.error(f"Error placing take-profit order: {e}")
            raise

    # ------------------------------------------------------------------
    # Account / order queries
    # ------------------------------------------------------------------

    def get_account_info(self) -> Dict[str, Any]:
        """Return raw futures account data."""
        try:
            return self.client.futures_account()
        except Exception as e:
            logger.error(f"Error getting account info: {e}")
            raise

    def get_order_status(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Fetch a single order by its exchange order-ID."""
        try:
            return self.client.futures_get_order(symbol=symbol, orderId=order_id)
        except Exception as e:
            logger.error(f"Error getting order status: {e}")
            raise

    def get_open_orders(self, symbol: Optional[str] = None) -> list:
        """Return all open orders, optionally filtered by symbol."""
        try:
            # BUG FIX 5: passing symbol=None as a keyword arg caused a TypeError
            # in some python-binance versions. Guard it explicitly.
            if symbol:
                return self.client.futures_get_open_orders(symbol=symbol)
            return self.client.futures_get_open_orders()
        except Exception as e:
            logger.error(f"Error getting open orders: {e}")
            raise

    def get_positions(self) -> list:
        """Return positions with non-zero positionAmt."""
        try:
            account_info = self.client.futures_account()
            positions = account_info.get("positions", [])
            return [p for p in positions if float(p.get("positionAmt", 0)) != 0]
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            raise

    def cancel_order(self, symbol: str, order_id: int) -> Dict[str, Any]:
        """Cancel a specific order by ID."""
        try:
            response = self.client.futures_cancel_order(symbol=symbol, orderId=order_id)
            logger.info(f"Order {order_id} for {symbol} cancelled: {response}")
            return response
        except Exception as e:
            logger.error(f"Error cancelling order {order_id}: {e}")
            raise
