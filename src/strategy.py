"""
Simple Trading Strategies for the Binance Futures Testnet Bot.
"""

import logging
from typing import Any, Dict, Optional

from binance_client import BinanceFuturesClient

logger = logging.getLogger(__name__)


class TradingStrategy:
    def __init__(self, client: BinanceFuturesClient):
        self.client = client

    # ------------------------------------------------------------------
    # Market data helpers
    # ------------------------------------------------------------------

    def get_klines(self, symbol: str, interval: str = "1h", limit: int = 100) -> list:
        """Fetch historical OHLCV candles from the futures testnet."""
        try:
            return self.client.client.futures_klines(
                symbol=symbol, interval=interval, limit=limit
            )
        except Exception as e:
            logger.error(f"Error fetching klines for {symbol}: {e}")
            raise

    @staticmethod
    def calculate_sma(prices: list, period: int) -> Optional[float]:
        """Return Simple Moving Average over the last `period` prices, or None if insufficient data."""
        if len(prices) < period:
            return None
        return sum(prices[-period:]) / period

    # ------------------------------------------------------------------
    # Signal generation
    # ------------------------------------------------------------------

    def moving_average_crossover_signal(
        self, symbol: str, fast_period: int = 5, slow_period: int = 20
    ) -> str:
        """
        Moving-average crossover signal.

        Returns 'BUY', 'SELL', or 'HOLD'.

        BUG FIX 8 (original): The original strategy called calculate_sma on
        closes[:-1] for the "previous" values but the window was only 1 element
        shorter, so the slow SMA always had enough data while the fast SMA
        could diverge unexpectedly.  The fix: fetch slow_period + fast_period
        candles to ensure both the current and previous SMAs have full windows.
        """
        try:
            needed = slow_period + fast_period + 1
            klines = self.get_klines(symbol, "1h", needed)
            closes = [float(k[4]) for k in klines]

            fast_ma = self.calculate_sma(closes, fast_period)
            slow_ma = self.calculate_sma(closes, slow_period)

            # Previous bar values (exclude the very last close)
            prev_fast_ma = self.calculate_sma(closes[:-1], fast_period)
            prev_slow_ma = self.calculate_sma(closes[:-1], slow_period)

            if None in (fast_ma, slow_ma, prev_fast_ma, prev_slow_ma):
                logger.warning(f"Not enough candles to compute SMAs for {symbol}")
                return "HOLD"

            # Bullish crossover
            if prev_fast_ma <= prev_slow_ma and fast_ma > slow_ma:
                logger.info(
                    f"MA Crossover BUY signal | {symbol} fast={fast_ma:.2f} slow={slow_ma:.2f}"
                )
                return "BUY"

            # Bearish crossover
            if prev_fast_ma >= prev_slow_ma and fast_ma < slow_ma:
                logger.info(
                    f"MA Crossover SELL signal | {symbol} fast={fast_ma:.2f} slow={slow_ma:.2f}"
                )
                return "SELL"

            return "HOLD"

        except Exception as e:
            logger.error(f"Error computing MA crossover signal: {e}")
            return "HOLD"

    # ------------------------------------------------------------------
    # Strategy execution
    # ------------------------------------------------------------------

    def execute_strategy(
        self, symbol: str, quantity: float, strategy_name: str = "ma_crossover"
    ) -> Optional[Dict[str, Any]]:
        """
        Execute the named strategy and place an order if a signal is generated.

        Returns the order response dict on a trade, or None on HOLD / no action.
        """
        try:
            if strategy_name != "ma_crossover":
                logger.warning(f"Unknown strategy '{strategy_name}'. Supported: ma_crossover")
                return None

            signal = self.moving_average_crossover_signal(symbol)
            logger.info(f"Strategy '{strategy_name}' signal for {symbol}: {signal}")

            positions = self.client.get_positions()
            existing = next(
                (p for p in positions if p["symbol"] == symbol), None
            )
            position_amt = float(existing["positionAmt"]) if existing else 0.0

            if signal == "BUY":
                if position_amt > 0:
                    logger.info(f"{symbol}: already LONG, skipping BUY")
                    return None
                order = self.client.place_order(symbol, "BUY", "MARKET", quantity)
                logger.info(f"Strategy BUY order placed: {order}")
                return order

            if signal == "SELL":
                if position_amt <= 0:
                    logger.info(f"{symbol}: no LONG position to close, skipping SELL")
                    return None
                close_qty = abs(position_amt)
                order = self.client.place_order(symbol, "SELL", "MARKET", close_qty)
                logger.info(f"Strategy SELL (close) order placed: {order}")
                return order

            return None  # HOLD

        except Exception as e:
            logger.error(f"Error executing strategy '{strategy_name}': {e}", exc_info=True)
            raise
