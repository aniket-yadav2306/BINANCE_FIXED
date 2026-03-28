"""
Streamlit UI for Binance Trading Bot
Provides a web-based interface for placing orders.
"""

import streamlit as st
import os
from dotenv import load_dotenv
from strategy import TradingStrategy
from binance_client import BinanceFuturesClient

# Load environment variables
load_dotenv()

st.title("Binance Futures Testnet Trading Bot")

# Sidebar for API status
st.sidebar.header("API Status")
api_key = os.getenv('BINANCE_API_KEY')
api_secret = os.getenv('BINANCE_API_SECRET')

if api_key and api_secret:
    st.sidebar.success("API keys loaded")
    try:
        client = BinanceFuturesClient(api_key, api_secret)
        st.sidebar.success("Client initialized")
    except Exception as e:
        st.sidebar.error(f"Client initialization failed: {e}")
        st.stop()
else:
    st.sidebar.error("API keys not found in .env file")
    st.stop()

# Main interface
st.header("Place Order")

col1, col2 = st.columns(2)

with col1:
    symbol = st.selectbox("Symbol", ["BTCUSDT", "ETHUSDT"], index=0)
    side = st.selectbox("Side", ["BUY", "SELL"], index=0)

with col2:
    order_type = st.selectbox("Order Type", ["MARKET", "LIMIT"], index=0)
    quantity = st.number_input("Quantity", min_value=0.001, value=0.002, step=0.001)

price = None
if order_type == "LIMIT":
    price = st.number_input("Price", min_value=0.01, value=65000.0, step=100.0)

if st.button("Place Order", type="primary"):
    try:
        with st.spinner("Placing order..."):
            response = client.place_order(symbol, side, order_type, quantity, price)

        st.success("Order placed successfully!")

        # Display order summary
        st.subheader("Order Summary")
        st.write(f"**Symbol:** {symbol}")
        st.write(f"**Side:** {side}")
        st.write(f"**Type:** {order_type}")
        st.write(f"**Quantity:** {quantity}")
        if price:
            st.write(f"**Price:** {price}")

        st.subheader("Order Response")
        st.json({
            "Order ID": response.get('orderId'),
            "Status": response.get('status'),
            "Executed Quantity": response.get('executedQty', 'N/A'),
            "Average Price": response.get('avgPrice', 'N/A')
        })

    except Exception as e:
        st.error(f"Error placing order: {str(e)}")

# Account info section
st.header("Account Information")
if st.button("Get Account Info"):
    try:
        info = client.get_account_info()
        st.write(f"**Total Wallet Balance:** {info.get('totalWalletBalance')} USDT")
        st.write(f"**Available Balance:** {info.get('availableBalance')} USDT")
    except Exception as e:
        st.error(f"Error getting account info: {str(e)}")

# Positions section
st.header("Current Positions")
if st.button("Refresh Positions"):
    try:
        positions = client.get_positions()
        if positions:
            for pos in positions:
                st.write(f"**{pos['symbol']}**: {pos['positionAmt']} @ {pos['entryPrice']} | PnL: {pos['unrealizedProfit']}")
        else:
            st.info("No open positions")
    except Exception as e:
        st.error(f"Error getting positions: {str(e)}")

# Open Orders section
st.header("Open Orders")
if st.button("Refresh Orders"):
    try:
        orders = client.get_open_orders()
        if orders:
            for order in orders:
                st.write(f"**{order['symbol']} {order['side']} {order['type']}**: ID {order['orderId']} | Qty: {order['origQty']} | Price: {order['price']}")
        else:
            st.info("No open orders")
    except Exception as e:
        st.error(f"Error getting orders: {str(e)}")

# Strategy section
st.header("Automated Strategy")
strategy_symbol = st.selectbox("Strategy Symbol", ["BTCUSDT", "ETHUSDT"], key="strategy_symbol")
strategy_qty = st.number_input("Strategy Quantity", min_value=0.001, value=0.002, key="strategy_qty")

if st.button("Run MA Crossover Strategy"):
    try:
        strategy_bot = TradingStrategy(client)
        with st.spinner("Analyzing market and executing strategy..."):
            result = strategy_bot.execute_strategy(strategy_symbol, strategy_qty, 'ma_crossover')

        if result:
            st.success(f"Strategy executed! Order ID: {result.get('orderId')}")
            st.json(result)
        else:
            st.info("Strategy: HOLD - No action taken")
    except Exception as e:
        st.error(f"Strategy error: {str(e)}")

# Risk Management section
st.header("Risk Management")
col1, col2 = st.columns(2)

with col1:
    st.subheader("Stop Loss")
    sl_symbol = st.selectbox("Symbol", ["BTCUSDT", "ETHUSDT"], key="sl_symbol")
    sl_side = st.selectbox("Side", ["SELL", "BUY"], key="sl_side")
    sl_qty = st.number_input("Quantity", min_value=0.001, value=0.002, key="sl_qty")
    sl_price = st.number_input("Stop Price", min_value=0.01, value=60000.0, key="sl_price")

    if st.button("Place Stop Loss"):
        try:
            response = client.place_stop_loss_order(sl_symbol, sl_side, sl_qty, sl_price)
            st.success(f"Stop Loss placed! Order ID: {response.get('orderId')}")
        except Exception as e:
            st.error(f"Error: {str(e)}")

with col2:
    st.subheader("Take Profit")
    tp_symbol = st.selectbox("Symbol", ["BTCUSDT", "ETHUSDT"], key="tp_symbol")
    tp_side = st.selectbox("Side", ["SELL", "BUY"], key="tp_side")
    tp_qty = st.number_input("Quantity", min_value=0.001, value=0.002, key="tp_qty")
    tp_price = st.number_input("Stop Price", min_value=0.01, value=70000.0, key="tp_price")

    if st.button("Place Take Profit"):
        try:
            response = client.place_take_profit_order(tp_symbol, tp_side, tp_qty, tp_price)
            st.success(f"Take Profit placed! Order ID: {response.get('orderId')}")
        except Exception as e:
            st.error(f"Error: {str(e)}")

# Footer
st.markdown("---")
st.caption("Binance Futures Testnet - Enhanced Trading Bot")