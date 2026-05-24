from pprint import pprint

from alpaca.data.live import CryptoDataStream
import env

SYMBOL = "BTC/USD"

crypto_stream = CryptoDataStream(env.PAPER_API_KEY_ID, env.PAPER_API_SECRET_KEY)


async def on_trade(trade):
  """Print BTC/USD trade updates from Alpaca's crypto stream."""
  pprint(trade)


if __name__ == "__main__":
  crypto_stream.subscribe_trades(on_trade, SYMBOL)
  crypto_stream.run()
