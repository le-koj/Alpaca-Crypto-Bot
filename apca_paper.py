import random
import time

import env
from alpaca.common.exceptions import APIError
from alpaca.data.historical import CryptoHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, TimeInForce
from alpaca.trading.requests import LimitOrderRequest, MarketOrderRequest, StopLimitOrderRequest

API_KEY = env.PAPER_API_KEY_ID
API_SECRET = env.PAPER_API_SECRET_KEY
RAW_BASE_URL = str(env.PAPER_API_ENDPOINT).rstrip("/")
BASE_URL = RAW_BASE_URL[:-3] if RAW_BASE_URL.endswith("/v2") else RAW_BASE_URL

PAPER_TRADING = "paper-api" in BASE_URL

trading_client = TradingClient(
  api_key=API_KEY,
  secret_key=API_SECRET,
  paper=PAPER_TRADING,
  url_override=BASE_URL,
)
crypto_data_client = CryptoHistoricalDataClient(api_key=API_KEY, secret_key=API_SECRET)


def _is_crypto_symbol(symbol: str) -> bool:
  symbol = str(symbol).upper()
  return "/" in symbol or symbol.endswith("USD")


def _to_crypto_pair(symbol: str) -> str:
  symbol = str(symbol).upper().strip()
  if "/" in symbol:
    return symbol
  if symbol.endswith("USD") and len(symbol) > 3:
    return f"{symbol[:-3]}/USD"
  return symbol


def _to_legacy_crypto_symbol(symbol: str) -> str:
  return str(symbol).upper().replace("/", "")


def _normalize_trade_symbol(symbol: str) -> str:
  return _to_crypto_pair(symbol) if _is_crypto_symbol(symbol) else str(symbol).upper().strip()


def _parse_order_side(side: str) -> OrderSide:
  side_value = str(side).lower().strip()
  if side_value == "buy":
    return OrderSide.BUY
  if side_value == "sell":
    return OrderSide.SELL
  raise ValueError(f"Unsupported side '{side}'. Use 'buy' or 'sell'.")


def _parse_time_in_force(time_in_force: str, symbol: str) -> TimeInForce:
  tif = str(time_in_force).lower().strip()

  # Alpaca crypto orders use gtc/ioc. If legacy code passes day, upgrade it.
  if _is_crypto_symbol(symbol) and tif == "day":
    tif = "gtc"

  mapping = {
    "day": TimeInForce.DAY,
    "gtc": TimeInForce.GTC,
    "ioc": TimeInForce.IOC,
    "fok": TimeInForce.FOK,
    "opg": TimeInForce.OPG,
    "cls": TimeInForce.CLS,
  }

  if tif not in mapping:
    raise ValueError(f"Unsupported time_in_force '{time_in_force}'.")

  return mapping[tif]


def verify_paper_credentials():
  """Fail fast with a clear message if credentials or endpoint are invalid."""
  try:
    account = trading_client.get_account()
    print(f"\nConnected to paper account: {account.account_number}\n")
    return account
  except APIError as err:
    message = str(err).lower()

    if "not found" in message or RAW_BASE_URL.endswith("/v2"):
      raise RuntimeError(
        "Alpaca endpoint is misconfigured. "
        "Set PAPER_API_ENDPOINT in env.py to https://paper-api.alpaca.markets "
        "(no /v2 suffix)."
      ) from err

    if "unauthorized" in message:
      raise RuntimeError(
        "Alpaca authentication failed (unauthorized). "
        "Check PAPER_API_KEY_ID and PAPER_API_SECRET_KEY in env.py and confirm "
        "PAPER_API_ENDPOINT is 'https://paper-api.alpaca.markets'."
      ) from err

    raise RuntimeError(f"Alpaca API error during credential check: {err}") from err


def get_bars(ticker: str, start_time: str = "2022-04-01", end_time: str = None, min: int = None, hours: int = None):
  """Fetch historical crypto bars as a pandas DataFrame."""
  if min:
    timeframe = TimeFrame(min, TimeFrameUnit.Minute)
  elif hours:
    timeframe = TimeFrame(hours, TimeFrameUnit.Hour)
  else:
    timeframe = TimeFrame(30, TimeFrameUnit.Minute)

  request = CryptoBarsRequest(
    symbol_or_symbols=_to_crypto_pair(ticker),
    timeframe=timeframe,
    start=start_time,
    end=end_time,
  )

  bars = crypto_data_client.get_crypto_bars(request).df.reset_index()
  return bars


def get_bars_by_exchange(ticker: str, exchange: str):
  """Filter crypto bar data by exchange when exchange data is available."""
  bars = get_bars(ticker)

  if "exchange" in bars.columns:
    filtered_bars = bars[bars.exchange == exchange]
  else:
    filtered_bars = bars

  print(f"\n---------\nFiltered Bars:\n{filtered_bars}\n--------------\n")
  return filtered_bars


def create_market_order(
  ticker: str,
  qty: float,
  side: str,
  type: str = "market",
  time_in_force: str = "day",
  limit_price: str = None,
  stop_price: str = None,
  client_order_id: str = None,
  extended_hours: bool = None,
  order_class: str = None,
  take_profit: dict = None,
  stop_loss: dict = None,
  trail_price: str = None,
  trail_percent: str = None,
  notional: float = None,
):
  """Submit an order through alpaca-py while preserving the original helper signature."""
  del extended_hours, order_class, take_profit, stop_loss, trail_price, trail_percent

  symbol = _normalize_trade_symbol(ticker)
  order_side = _parse_order_side(side)
  tif = _parse_time_in_force(time_in_force, symbol)

  if qty is None and notional is None:
    raise ValueError("Either qty or notional must be provided.")

  order_type = str(type).lower().strip()

  if order_type == "market":
    request = MarketOrderRequest(
      symbol=symbol,
      qty=None if notional is not None else qty,
      notional=notional,
      side=order_side,
      time_in_force=tif,
      client_order_id=client_order_id,
    )
  elif order_type == "limit":
    if limit_price is None:
      raise ValueError("limit_price is required for limit orders.")
    request = LimitOrderRequest(
      symbol=symbol,
      qty=None if notional is not None else qty,
      notional=notional,
      side=order_side,
      time_in_force=tif,
      client_order_id=client_order_id,
      limit_price=float(limit_price),
    )
  elif order_type in {"stop_limit", "stop-limit"}:
    if limit_price is None or stop_price is None:
      raise ValueError("limit_price and stop_price are required for stop_limit orders.")
    request = StopLimitOrderRequest(
      symbol=symbol,
      qty=None if notional is not None else qty,
      notional=notional,
      side=order_side,
      time_in_force=tif,
      client_order_id=client_order_id,
      limit_price=float(limit_price),
      stop_price=float(stop_price),
    )
  else:
    raise ValueError(
      "Unsupported order type in helper. Use 'market', 'limit', or 'stop_limit'."
    )

  order = trading_client.submit_order(order_data=request)
  print(f"\n------------\nYour Order Details:\n{order}\n----------------\n")
  return order


def get_crypto_position(ticker: str):
  """Get current position on a ticker. Prints friendly output if no position exists."""
  symbols_to_try = []
  symbols_to_try.append(_to_legacy_crypto_symbol(ticker))
  symbols_to_try.append(_to_crypto_pair(ticker))

  for symbol in dict.fromkeys(symbols_to_try):
    try:
      position = trading_client.get_open_position(symbol)
      print(position)
      return position
    except APIError:
      continue

  print(f"\n------\nposition does not exist\n-----\n")


def get_all_positions(filter: str = None):
  positions = trading_client.get_all_positions()

  if filter:
    filter_symbol = _to_legacy_crypto_symbol(filter)
    position_qty = 0
    for position in positions:
      position_symbol = _to_legacy_crypto_symbol(position.symbol)
      if position_symbol == filter_symbol:
        position_qty = float(position.qty)
        break

    print(f"\n-----\n{filter}: {position_qty}\n-----\n")
    return position_qty

  print(positions)
  return positions


def make_trade_decision(ticker: str, position: float, decision: bool, qty: float = 1):
  # CHECK IF WE SHOULD BUY
  if (position == 0) and (decision is True):
    # we buy one crypto
    print("\n-----------\nThe gods have spoken")
    print(f"Symbol: {ticker}  \nSide: BUY  \nQuantity: {qty}\n--------------\n")

    # submit market order
    create_market_order(ticker, qty=qty, side="buy")
  # CHECK IS WE SHOULD SELL
  elif (position > 0) and (decision is False):
    # we sell one cryto
    print("\n-----------\nThe gods have spoken")
    print(f"Symbol: {ticker} \nSide: SELL \nQuantity: {qty}\n--------------\n")

    # submit market order
    create_market_order(ticker, qty=qty, side="sell")


def coin_flip_trade(ticker: str):
  SYMBOL: str = ticker

  while True:
    # get current position
    position = get_all_positions(SYMBOL)

    # randomly check if buy or sell
    gods_say_buy = random.choice([True, False])
    print(f"\nHolding: {SYMBOL} = {position} \nGods: {gods_say_buy}")

    # make decision to buy or sell based on information provided.
    # make_trade_decision(ticker=SYMBOL, position=position, decision=gods_say_buy)

    print("\n-------\nLets wait for the gods to manifest again\n-----\n")
    print("*" * 20)
    time.sleep(10)


def process_crypto_iter(iterable):
  """Process iterable results from a stream or historical fetch."""
  for item in iterable:
    print(f"\n-----\n{item}\n-----\n")


if __name__ == "__main__":
  verify_paper_credentials()
  # get_bars_by_exchange("BTCUSD", "CBSE")
  # create_market_order("BTCUSD", qty=1, side="sell")
  # get_crypto_position("BTCUSD")
  # get_all_positions()
  coin_flip_trade("BTCUSD")
  print("-----\ndone\n-----")
