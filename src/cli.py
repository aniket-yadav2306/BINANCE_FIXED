"""
CLI Interface for Binance Futures Testnet Trading Bot.
Entry point: python main.py <command> [options]
"""

import logging
import os
import sys
from typing import Optional

import typer
from dotenv import load_dotenv

# BUG FIX 6: The original code used bare imports like `from binance_client import ...`
# which only works when the CWD is src/. Using a relative-style import or adding
# the src directory to sys.path makes the CLI runnable from the project root too.
sys.path.insert(0, os.path.dirname(__file__))

from binance_client import BinanceFuturesClient
from logging_config import setup_logging
from strategy import TradingStrategy
from validators import validate_all, validate_side, validate_quantity

# ------------------------------------------------------------------
# Bootstrap
# ------------------------------------------------------------------

# Load .env from the project root (one level up from src/)
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(_PROJECT_ROOT, ".env"))

setup_logging()
logger = logging.getLogger(__name__)

app = typer.Typer(
    name="trading-bot",
    help="Binance Futures Testnet Trading Bot",
    no_args_is_help=True,
)

# ------------------------------------------------------------------
# Shared helpers
# ------------------------------------------------------------------


def get_client() -> BinanceFuturesClient:
    """Initialise and return a Binance Futures client from env vars."""
    api_key = os.getenv("BINANCE_API_KEY")
    api_secret = os.getenv("BINANCE_API_SECRET")

    if not api_key or not api_secret:
        typer.echo(
            "Error: BINANCE_API_KEY and BINANCE_API_SECRET must be set in the .env file.",
            err=True,
        )
        raise typer.Exit(code=1)

    return BinanceFuturesClient(api_key, api_secret)


def _print_order_request(symbol, side, order_type, quantity, price):
    typer.echo("\n--- Order Request Summary ---")
    typer.echo(f"  Symbol   : {symbol}")
    typer.echo(f"  Side     : {side}")
    typer.echo(f"  Type     : {order_type}")
    typer.echo(f"  Quantity : {quantity}")
    if price is not None:
        typer.echo(f"  Price    : {price}")
    typer.echo("-----------------------------\n")


def _print_order_response(response: dict):
    typer.echo("--- Order Response ---")
    typer.echo(f"  Order ID      : {response.get('orderId')}")
    typer.echo(f"  Status        : {response.get('status')}")
    typer.echo(f"  Executed Qty  : {response.get('executedQty', 'N/A')}")
    avg = response.get("avgPrice", "N/A")
    typer.echo(f"  Average Price : {avg}")
    typer.echo("  [SUCCESS] Order placed successfully!")
    typer.echo("----------------------\n")


# ------------------------------------------------------------------
# Commands
# ------------------------------------------------------------------


@app.command()
def place_order(
    symbol: str = typer.Option(..., help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., help="Order side: BUY or SELL"),
    order_type: str = typer.Option(..., "--order-type", help="Order type: MARKET or LIMIT"),
    quantity: float = typer.Option(..., help="Order quantity (base asset)"),
    price: Optional[float] = typer.Option(None, help="Limit price (required for LIMIT orders)"),
):
    """Place a MARKET or LIMIT order on Binance Futures Testnet."""
    # BUG FIX 7: validation is now centralised; errors surface as clean messages
    try:
        params = validate_all(symbol, side, order_type, quantity, price)
    except ValueError as exc:
        typer.echo(f"Validation error: {exc}", err=True)
        raise typer.Exit(code=1)

    _print_order_request(**params)

    try:
        client = get_client()
        response = client.place_order(**params)
        _print_order_response(response)
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"place_order failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def account_info():
    """Display futures account balances."""
    try:
        client = get_client()
        info = client.get_account_info()
        typer.echo("\n--- Account Information ---")
        typer.echo(f"  Total Wallet Balance : {info.get('totalWalletBalance')} USDT")
        typer.echo(f"  Available Balance    : {info.get('availableBalance')} USDT")
        typer.echo(f"  Total Unrealized PnL : {info.get('totalUnrealizedProfit')} USDT")
        typer.echo("---------------------------\n")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"account_info failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def order_status(
    symbol: str = typer.Argument(..., help="Trading pair, e.g. BTCUSDT"),
    order_id: int = typer.Argument(..., help="Exchange order ID"),
):
    """Get the status of a specific order."""
    try:
        client = get_client()
        status = client.get_order_status(symbol.upper(), order_id)
        typer.echo(f"\n--- Order {order_id} ({symbol.upper()}) ---")
        typer.echo(f"  Status       : {status.get('status')}")
        typer.echo(f"  Side         : {status.get('side')}")
        typer.echo(f"  Type         : {status.get('type')}")
        typer.echo(f"  Orig Qty     : {status.get('origQty')}")
        typer.echo(f"  Executed Qty : {status.get('executedQty')}")
        typer.echo(f"  Avg Price    : {status.get('avgPrice')}")
        typer.echo("---------------------------\n")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"order_status failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def open_orders(
    symbol: Optional[str] = typer.Argument(None, help="Filter by symbol (optional)"),
):
    """List all open orders."""
    try:
        client = get_client()
        sym = symbol.upper() if symbol else None
        orders = client.get_open_orders(sym)
        if not orders:
            typer.echo("No open orders found.")
            return
        typer.echo(f"\nOpen Orders ({len(orders)} total):")
        for o in orders:
            typer.echo(
                f"  [{o['orderId']}] {o['symbol']} {o['side']} {o['type']} "
                f"qty={o['origQty']} price={o['price']}"
            )
        typer.echo()
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"open_orders failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def positions():
    """Show current open positions with unrealised PnL."""
    try:
        client = get_client()
        pos_list = client.get_positions()
        if not pos_list:
            typer.echo("No open positions.")
            return
        typer.echo(f"\nOpen Positions ({len(pos_list)} total):")
        for p in pos_list:
            sym = p["symbol"]
            amt = float(p["positionAmt"])
            entry = float(p["entryPrice"])
            pnl = float(p["unrealizedProfit"])
            typer.echo(
                f"  {sym:12} | amt={amt:+.4f} | entry={entry:.2f} | PnL={pnl:+.4f} USDT"
            )
        typer.echo()
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"positions failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def cancel_order(
    symbol: str = typer.Argument(..., help="Trading pair, e.g. BTCUSDT"),
    order_id: int = typer.Argument(..., help="Exchange order ID to cancel"),
):
    """Cancel an open order by ID."""
    try:
        client = get_client()
        client.cancel_order(symbol.upper(), order_id)
        typer.echo(f"Order {order_id} for {symbol.upper()} cancelled successfully.")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"cancel_order failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def panic():
    """
    Emergency stop: cancel all open orders then close all positions with MARKET orders.
    """
    typer.confirm("This will cancel ALL open orders and close ALL positions. Continue?", abort=True)
    try:
        client = get_client()

        orders = client.get_open_orders()
        if orders:
            typer.echo(f"Cancelling {len(orders)} open order(s)...")
            for o in orders:
                client.cancel_order(o["symbol"], o["orderId"])
                typer.echo(f"  Cancelled {o['orderId']} ({o['symbol']})")
        else:
            typer.echo("No open orders to cancel.")

        pos_list = client.get_positions()
        if pos_list:
            typer.echo(f"Closing {len(pos_list)} position(s)...")
            for p in pos_list:
                amt = float(p["positionAmt"])
                if amt == 0:
                    continue
                sym = p["symbol"]
                close_side = "SELL" if amt > 0 else "BUY"
                close_qty = abs(amt)
                resp = client.place_order(sym, close_side, "MARKET", close_qty)
                typer.echo(f"  Closed {sym}: {close_side} {close_qty} -> orderId={resp.get('orderId')}")
        else:
            typer.echo("No open positions to close.")

        typer.echo("\n[DONE] Panic stop complete.")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"panic failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def stop_loss(
    symbol: str = typer.Option(..., help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., help="SELL for long positions, BUY for short positions"),
    quantity: float = typer.Option(..., help="Order quantity"),
    stop_price: float = typer.Option(..., help="Stop-loss trigger price"),
):
    """Place a STOP_MARKET stop-loss order."""
    try:
        s = validate_side(side)
        q = validate_quantity(quantity)
    except ValueError as exc:
        typer.echo(f"Validation error: {exc}", err=True)
        raise typer.Exit(code=1)

    try:
        client = get_client()
        resp = client.place_stop_loss_order(symbol.upper(), s, q, stop_price)
        typer.echo(f"Stop-loss placed | orderId={resp.get('orderId')} status={resp.get('status')}")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"stop_loss failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def take_profit(
    symbol: str = typer.Option(..., help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., help="SELL for long positions, BUY for short positions"),
    quantity: float = typer.Option(..., help="Order quantity"),
    stop_price: float = typer.Option(..., help="Take-profit trigger price"),
):
    """Place a TAKE_PROFIT_MARKET take-profit order."""
    try:
        s = validate_side(side)
        q = validate_quantity(quantity)
    except ValueError as exc:
        typer.echo(f"Validation error: {exc}", err=True)
        raise typer.Exit(code=1)

    try:
        client = get_client()
        resp = client.place_take_profit_order(symbol.upper(), s, q, stop_price)
        typer.echo(f"Take-profit placed | orderId={resp.get('orderId')} status={resp.get('status')}")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"take_profit failed: {exc}")
        raise typer.Exit(code=1)


@app.command()
def run_strategy(
    symbol: str = typer.Option(..., help="Trading pair, e.g. BTCUSDT"),
    quantity: float = typer.Option(..., help="Order quantity for strategy trades"),
    strategy: str = typer.Option("ma_crossover", help="Strategy to run: ma_crossover"),
):
    """Run an automated trading strategy."""
    try:
        client = get_client()
        bot = TradingStrategy(client)
        typer.echo(f"Running '{strategy}' strategy on {symbol.upper()}...")
        result = bot.execute_strategy(symbol.upper(), quantity, strategy)
        if result:
            typer.echo(f"Strategy executed! orderId={result.get('orderId')}")
        else:
            typer.echo("Strategy signal: HOLD — no trade placed.")
    except Exception as exc:
        typer.echo(f"[FAILED] {exc}", err=True)
        logger.error(f"run_strategy failed: {exc}")
        raise typer.Exit(code=1)
