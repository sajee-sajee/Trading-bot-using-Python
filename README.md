# Binance Futures Testnet Trading Bot

A lightweight, robust, and clean Python command-line utility for interacting with the **Binance Futures Testnet (USDT-M)**. This bot allows users to place and verify **MARKET**, **LIMIT**, and **STOP_MARKET** orders, featuring robust validation, detailed logging, and a dual interactive/non-interactive interface.

---

## Features
- **Centralized Logging**: Outputs to both standard console and `trading_bot.log` with details on requests, query strings, body payloads, and raw API responses.
- **HMAC-SHA256 Request Signing**: Implements the signature scheme required by Binance's API security.
- **Robust Parameter Validation**: Client-side validation of symbols, sides, order types, quantity bounds, price constraints, and stop prices before sending requests.
- **Interactive Wizard**: A step-by-step CLI setup that guides the user through parameter entry.
- **Non-Interactive Mode**: Command-line arguments for scripts and automation.

---

## Directory Structure

```text
.
├── bot/
│   ├── __init__.py          # Bot package initialization
│   ├── client.py            # API request client with HMAC-SHA256 signing
│   ├── logging_config.py    # Log configurations (console + file)
│   ├── orders.py            # Order mapping, validation, execution, and summarization
│   └── validators.py        # Parameter validation (types, values, syntax)
├── cli.py                   # Main entry point (interactive & non-interactive CLI)
├── requirements.txt         # Project package dependencies
├── .env.example             # Template environment variables
└── README.md                # This setup guide
```

---

## Setup Instructions

### 1. Prerequisites
- Python 3.8 or higher.
- A Binance account and Futures Testnet API Keys. You can generate them at [Binance Futures Testnet](https://testnet.binancefuture.com).

### 2. Install Dependencies
Create a virtual environment, activate it, and install requirements:

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Variables Configuration
Copy `.env.example` to `.env` and fill in your Testnet credentials:

```bash
cp .env.example .env
```

Open `.env` and enter your credentials:
```env
BINANCE_API_KEY=your_binance_testnet_api_key
BINANCE_API_SECRET=your_binance_testnet_api_secret
```

---

## Usage Guide

### Test Connection
To check if the Binance Futures Testnet server is reachable:
```bash
python cli.py --test-connection
```

### 1. Interactive Mode
Run the script without arguments to start the interactive wizard:
```bash
python cli.py
```
The wizard will guide you through entering the symbol, side, order type, quantity, and limit/stop prices, validation-checking each input in real time.

### 2. Non-Interactive CLI Mode
Execute orders directly via command-line options:

#### Market BUY Order
```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

#### Limit SELL Order
```bash
python cli.py --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.05 --price 2000
```

#### Stop Market SELL Order
```bash
python cli.py --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 50000
```

---

## Logging
Logs are printed to the console and appended to `trading_bot.log`. A typical log flow includes:
1. HTTP method, target URL, and request details.
2. HTTP response status and parsed JSON payload.
3. Errors or tracebacks for API rejections/network failures.
