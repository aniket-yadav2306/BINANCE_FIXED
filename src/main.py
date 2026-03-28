#!/usr/bin/env python3
"""
Binance Futures Testnet Trading Bot
Main entry point. Run from the project root:

    python src/main.py --help
    python src/main.py place-order --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.002
"""

from cli import app

if __name__ == "__main__":
    app()
