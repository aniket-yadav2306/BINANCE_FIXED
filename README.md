# Binance Futures Testnet Trading Bot

A Python CLI application for placing and managing orders on **Binance Futures Testnet (USDT-M)**.

---

## Features

| Category | Details |
|---|---|
| **Order types** | MARKET, LIMIT, STOP_MARKET (stop-loss), TAKE_PROFIT_MARKET |
| **Sides** | BUY, SELL |
| **CLI** | Typer-based, with input validation and clear error messages |
| **Web UI** | Optional Streamlit dashboard (`src/ui.py`) |
| **Strategy** | Moving-Average Crossover (5-period / 20-period SMA) |
| **Logging** | Rotating file handler → `logs/trading_bot.log` + console |
| **Safety** | `panic` command cancels all orders and closes all positions |

---

## Project Structure

```
Binance/
├── src/
│   ├── main.py           # Entry point
│   ├── cli.py            # Typer CLI commands
│   ├── binance_client.py # Binance Futures API wrapper
│   ├── validators.py     # Input validation helpers
│   ├── logging_config.py # Centralised logging setup
│   ├── strategy.py       # MA Crossover strategy
│   └── ui.py             # Optional Streamlit web UI
├── logs/
│   └── trading_bot.log
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Register for Binance Futures Testnet

1. Go to <https://testnet.binancefuture.com/>
2. Create (or log into) your testnet account
3. Navigate to **API Management** → **Create API Key**
4. Copy the **API Key** and **Secret Key**

### 2. Clone / download this project

```bash
git clone <your-repo-url>
cd Binance
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API credentials

```bash
cp .env.example .env
# Open .env and fill in your testnet credentials:
#   BINANCE_API_KEY=<your_key>
#   BINANCE_API_SECRET=<your_secret>
```

---

## How to Run

All commands are run from the **project root** (not from `src/`):

```bash
python src/main.py --help
```

### Place Orders

**Market BUY:**
```bash
python src/main.py place-order --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.002
```

**Limit SELL:**
```bash
python src/main.py place-order --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.002 --price 65000
```

### Account & Positions

```bash
python src/main.py account-info
python src/main.py positions
python src/main.py open-orders           # all symbols
python src/main.py open-orders BTCUSDT   # filtered
```

### Order Management

```bash
python src/main.py order-status BTCUSDT 13001844568
python src/main.py cancel-order BTCUSDT 13001844954
```

### Risk Management

```bash
# Stop-loss (SELL to protect a LONG)
python src/main.py stop-loss --symbol BTCUSDT --side SELL --quantity 0.002 --stop-price 60000

# Take-profit (SELL a LONG at target)
python src/main.py take-profit --symbol BTCUSDT --side SELL --quantity 0.002 --stop-price 70000

# Emergency: cancel all orders + close all positions
python src/main.py panic
```

### Automated Strategy

```bash
python src/main.py run-strategy --symbol BTCUSDT --quantity 0.002
```

### Optional Web UI

```bash
streamlit run src/ui.py
# Open http://localhost:8501 in your browser
```

---

## Assumptions

- Python 3.8+ is required.
- Testnet API credentials are used — **no real funds are at risk**.
- Minimum order notional: **100 USDT** (Binance enforces this; qty × price ≥ 100).
- LIMIT prices must be within the exchange's allowed range (~±10% of mark price on testnet).
- The bot operates in **one-way (BOTH-side) position mode** (the testnet default).

---

## Logging

Logs are written to `logs/trading_bot.log` (rotating, max 5 MB × 3 backups) and to the console.

Each log line includes a timestamp, log level, module name, and message.

---

## Dependencies

| Package | Purpose |
|---|---|
| `python-binance` | Binance REST/WebSocket client |
| `typer` | CLI framework |
| `requests` | HTTP library |
| `python-dotenv` | `.env` file loading |
| `streamlit` | Optional web UI |

---

## Disclaimer

This project is for **educational and testing purposes only**.  
Always use the testnet — never connect real API credentials.
