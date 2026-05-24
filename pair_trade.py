import env

import plotly.express as px
import plotly.graph_objects as go

import pandas as pd
from alpaca.data.historical import CryptoHistoricalDataClient, StockHistoricalDataClient
from alpaca.data.requests import CryptoBarsRequest, StockBarsRequest
from alpaca.data.timeframe import TimeFrame

# Our API keys for Alpaca
API_KEY = env.PAPER_API_KEY_ID
API_SECRET = env.PAPER_API_SECRET_KEY


crypto_client = CryptoHistoricalDataClient(api_key=API_KEY, secret_key=API_SECRET)
stock_client = StockHistoricalDataClient(api_key=API_KEY, secret_key=API_SECRET)


def run_pair_trade_analysis():
  # Retrieve historical minute data for Bitcoin between August 1st 2021 and November 1st 2021
  btc_request = CryptoBarsRequest(
    symbol_or_symbols="BTC/USD",
    timeframe=TimeFrame.Minute,
    start="2021-08-01",
    end="2021-11-01",
  )
  btc = crypto_client.get_crypto_bars(btc_request).df.reset_index()

  # Filter result by exchange when exchange details are available.
  if "exchange" in btc.columns:
    btc = btc[btc["exchange"] == "CBSE"]

  # Retrieve historical minute data for Coinbase stock between August 1st 2021 and November 1st 2021
  coin_request = StockBarsRequest(
    symbol_or_symbols="COIN",
    timeframe=TimeFrame.Minute,
    start="2021-08-01",
    end="2021-11-01",
  )
  coin = stock_client.get_stock_bars(coin_request).df.reset_index()

  btc.sort_values("timestamp", inplace=True)
  coin.sort_values("timestamp", inplace=True)
  btc.set_index("timestamp", inplace=True)
  coin.set_index("timestamp", inplace=True)

  # Align both series by timestamp to keep pair calculations consistent.
  aligned = pd.DataFrame()
  aligned["btc_close"] = btc["close"]
  aligned["coin_close"] = coin["close"]
  aligned.dropna(inplace=True)

  # Minutely return is the percent change of minute price.
  aligned["BTC_minutely_return"] = aligned["btc_close"].pct_change()
  aligned["COIN_minutely_return"] = aligned["coin_close"].pct_change()

  print(f"\n{'-' * 10}\n{aligned['BTC_minutely_return']}\n{'-' * 10}\n")

  # Cumulative return is the product of each minutely return.
  aligned["BTC_return"] = aligned["BTC_minutely_return"].add(1).cumprod().sub(1)
  aligned["COIN_return"] = aligned["COIN_minutely_return"].add(1).cumprod().sub(1)

  # Calculating the spread which is the difference of returns.
  data = pd.DataFrame(index=aligned.index)
  data["spread"] = aligned["BTC_return"] - aligned["COIN_return"]

  # Calculating standard deviation of spread values.
  historical_spread_std = data["spread"].std()

  # Defining new column for the standard deviation.
  data["spread_std"] = historical_spread_std

  # Defining new columns for positive and negative multiples of the standard deviation.
  data["spread_upper_std"] = 1 * data["spread_std"]
  data["spread_lower_std"] = -1 * data["spread_std"]

  # Plotting 1 multiplied with positive and negative STD in cyan.
  stdfig1 = px.line(
    data * 1,
    y=["spread_upper_std", "spread_lower_std"],
    color_discrete_sequence=["cyan"],
    render_mode="svg",
  )

  # Plotting 2 multiplied with positive and negative STD in gray.
  stdfig2 = px.line(
    data * 2,
    y=["spread_upper_std", "spread_lower_std"],
    color_discrete_sequence=["gray"],
    render_mode="svg",
  )

  # Plotting 3 multiplied with positive and negative STD in red.
  stdfig3 = px.line(
    data * 3,
    y=["spread_upper_std", "spread_lower_std"],
    color_discrete_sequence=["red"],
    render_mode="svg",
  )

  fig1 = px.line(data, y="spread", color_discrete_sequence=["green"], render_mode="svg")
  fig2 = px.line(aligned, y="BTC_return", color_discrete_sequence=["red"])
  fig3 = px.line(aligned, y="COIN_return", color_discrete_sequence=["blue"])
  main_fig = go.Figure(data=fig1.data + fig2.data + fig3.data + stdfig1.data + stdfig2.data + stdfig3.data)

  # Configuring the x-axis to hide weekends.
  main_fig.show()


if __name__ == "__main__":
  run_pair_trade_analysis()
