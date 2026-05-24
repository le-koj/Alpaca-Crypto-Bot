# Alpaca Trading Experiments

Python scripts for experimenting with Alpaca paper trading, crypto market data, simple moving-average strategies, streaming data, and pair-trading analysis.

This repository is a learning and prototyping workspace. Some scripts can submit orders through Alpaca, so review the code and confirm your account endpoint before running anything that trades.

## Setup

Create and activate a local virtual environment:

```bash
python -m venv env
source env/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

The scripts expect an ignored `env.py` file in the repository root with Alpaca paper-trading credentials:

```python
PAPER_API_KEY_ID = "your_api_key"
PAPER_API_SECRET_KEY = "your_api_secret"
PAPER_API_ENDPOINT = "https://paper-api.alpaca.markets"
```

Keep credentials out of Git. `env.py` and `.env` are intentionally ignored.

## SDK Notes

This project now uses `alpaca-py` (the current Alpaca Python SDK) instead of legacy `alpaca-trade-api`.

Crypto symbol helpers accept legacy symbols like `BTCUSD` and convert them internally to the `alpaca-py` format (`BTC/USD`) for market-data and order requests.

## Scripts

| File | Purpose |
| --- | --- |
| `apca_paper.py` | Alpaca helper functions built on `alpaca-py` for account access, crypto bars, positions, and order submission. |
| `sma_trade.py` | Triple-SMA crypto trading loop for `BTCUSD`. This can submit orders when trade conditions are met. |
| `sma_trade_list.py` | Scans a list of crypto tickers and reports SMA buy signals. |
| `alpaca_stream.py` | `alpaca-py` crypto trade stream example for `BTC/USD`. |
| `pt_stream.py` | Experimental `alpaca-py` pair-trade stream synchronization and execution example. |
| `pair_trade.py` | Historical BTC/COIN spread analysis with Plotly charts. |
| `ccxt_demo.py` | Alpaca CCXT demo using the configured paper credentials. |
| `testbed/` | Scratch examples for async queues, requests, URL lists, and CSV analysis. |

## Common Commands

Run the SMA trading loop:

```bash
python sma_trade.py
```

Scan the configured crypto ticker list:

```bash
python sma_trade_list.py
```

Stream BTC/USD crypto trades:

```bash
python alpaca_stream.py
```

Run the pair-trading analysis chart:

```bash
python pair_trade.py
```

## Safety Notes

- Use an Alpaca paper-trading account while experimenting.
- Check hardcoded symbols, quantities, exchanges, and time windows before running a script.
- `sma_trade.py` calls order helpers and may place trades.
- `pt_stream.py` is experimental and not production-ready.
- There is no automated test suite yet.

## Git-Ignored Local Files

Local environments, credentials, Python caches, macOS metadata, and devcontainer backups are ignored by `.gitignore`.
