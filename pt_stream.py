from collections import deque
import datetime
from statistics import pstdev
import threading

from alpaca.common.exceptions import APIError
from alpaca.data.live import CryptoDataStream, StockDataStream
from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, TimeInForce
from alpaca.trading.requests import MarketOrderRequest
import env

CRYPTO_SYMBOL = "BTC/USD"
EQUITY_SYMBOL = "COIN"

# Trading client used for position checks and order submission.
alpaca_trade = TradingClient(
  api_key=env.PAPER_API_KEY_ID,
  secret_key=env.PAPER_API_SECRET_KEY,
  paper=True,
)

# Separate websocket clients for crypto + equities.
crypto_stream = CryptoDataStream(env.PAPER_API_KEY_ID, env.PAPER_API_SECRET_KEY)
stock_stream = StockDataStream(env.PAPER_API_KEY_ID, env.PAPER_API_SECRET_KEY)

# Rolling spread state used to estimate dynamic entry/exit levels.
spreads = deque(maxlen=300)
minimum_spread_samples = 30

# Timestamp-keyed bar cache for synchronization.
data_lock = threading.Lock()
bar_data = {}


def _minute_key(timestamp) -> datetime.datetime:
  """Normalize incoming bar timestamps to a UTC minute key."""
  if isinstance(timestamp, (int, float)):
    dt = datetime.datetime.fromtimestamp(timestamp / 1_000_000_000, tz=datetime.timezone.utc)
  else:
    dt = timestamp

  if dt.tzinfo is None:
    dt = dt.replace(tzinfo=datetime.timezone.utc)

  return dt.replace(second=0, microsecond=0)


# handler for receiving bar data for Bitcoin
async def on_crypto_bar(bar):
  if hasattr(bar, "exchange") and str(bar.exchange) != "CBSE":
    return
  synch_datafeed(bar)


# handler for receiving bar data for Coinbase stock
async def on_equity_bar(bar):
  synch_datafeed(bar)


def synch_datafeed(bar):
  symbol = str(bar.symbol).upper()
  if symbol == "BTCUSD":
    symbol = CRYPTO_SYMBOL

  time_key = _minute_key(bar.timestamp)

  with data_lock:
    if time_key not in bar_data:
      bar_data[time_key] = {symbol: bar}
      return

    bar_data[time_key][symbol] = bar
    timeslice = bar_data[time_key]

    if CRYPTO_SYMBOL not in timeslice or EQUITY_SYMBOL not in timeslice:
      return

    synced_slice = dict(timeslice)
    del bar_data[time_key]

  on_synch_data(synced_slice)


def on_synch_data(data):
  btc_data = data[CRYPTO_SYMBOL]
  coin_data = data[EQUITY_SYMBOL]

  btc_close = float(btc_data.close)
  coin_close = float(coin_data.close)

  spread = btc_close - coin_close
  spreads.append(spread)

  if len(spreads) < minimum_spread_samples:
    print(
      f"collecting spread samples: {len(spreads)}/{minimum_spread_samples} "
      f"(spread={spread:.4f})"
    )
    return

  spread_std = pstdev(spreads)
  if spread_std <= 0:
    print("spread std is zero, skipping trade decision")
    return

  entry_level = -1 * spread_std
  loss_exit_level = -3 * spread_std

  place_trades(spread, entry_level, loss_exit_level)


def place_trades(spread, entry_level, loss_exit_level):
  # there is an active position if there is at least 1 position
  active_position = len(alpaca_trade.get_all_positions()) != 0

  if spread < entry_level and not active_position:
    # retrieve buying power from account details
    buying_power = float(alpaca_trade.get_account().buying_power)

    # the buying power allocated to each asset will be half of the total
    btc_notional_size = buying_power / 2
    coin_notional_size = buying_power / 2

    # place long order on BTC/USD
    btc_order = MarketOrderRequest(
      symbol=CRYPTO_SYMBOL,
      notional=btc_notional_size,
      side=OrderSide.BUY,
      time_in_force=TimeInForce.GTC,
    )
    alpaca_trade.submit_order(order_data=btc_order)

    # place short order for COIN
    coin_order = MarketOrderRequest(
      symbol=EQUITY_SYMBOL,
      notional=coin_notional_size,
      side=OrderSide.SELL,
      time_in_force=TimeInForce.DAY,
    )
    alpaca_trade.submit_order(order_data=coin_order)

    print(
      f"entered pair position: long {CRYPTO_SYMBOL} / short {EQUITY_SYMBOL} "
      f"(spread={spread:.4f}, entry={entry_level:.4f})"
    )

  elif spread < loss_exit_level and active_position:
    # liquidate if loss exit level is breached
    alpaca_trade.close_all_positions(cancel_orders=True)
    print(
      f"loss exit triggered: spread={spread:.4f}, "
      f"loss_exit={loss_exit_level:.4f}"
    )

  elif spread > 0 and active_position:
    # liquidate if 0 spread is crossed with an active position
    alpaca_trade.close_all_positions(cancel_orders=True)
    print(f"spread crossed zero, closed all positions (spread={spread:.4f})")


def run_stream(stream_client, subscribe_fn, symbol):
  subscribe_fn(symbol)
  stream_client.run()


def start_streams():
  def subscribe_crypto(symbol):
    crypto_stream.subscribe_bars(on_crypto_bar, symbol)

  def subscribe_stock(symbol):
    stock_stream.subscribe_bars(on_equity_bar, symbol)

  threads = [
    threading.Thread(target=run_stream, args=(crypto_stream, subscribe_crypto, CRYPTO_SYMBOL), daemon=True),
    threading.Thread(target=run_stream, args=(stock_stream, subscribe_stock, EQUITY_SYMBOL), daemon=True),
  ]

  for thread in threads:
    thread.start()

  for thread in threads:
    thread.join()


if __name__ == "__main__":
  try:
    start_streams()
  except APIError as err:
    print(f"stream/trading API error: {err}")
