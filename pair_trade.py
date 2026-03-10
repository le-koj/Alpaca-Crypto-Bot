# Alpaca for data
import alpaca_trade_api as tradeapi
from alpaca_trade_api.rest import TimeFrame
import env 

import plotly.graph_objects as go
import plotly.express as px

import pandas as pd

# Our API keys for Alpaca
API_KEY = env.PAPER_API_KEY_ID
API_SECRET = env.PAPER_API_SECRET_KEY
API_VERSION = 'v2'

# Setup instance of alpaca api
alpaca = tradeapi.REST(API_KEY, API_SECRET, api_version=API_VERSION, base_url=env.PAPER_API_ENDPOINT)

# With the historical data, let’s compute the minutely return of each asset 
# and then their cumulative returns.

# Retrieve historical minute data for Bitcoin between August 1st 2021 and November 1st 2021
btc = alpaca.get_crypto_bars("BTCUSD", TimeFrame.Minute, "2021-08-01", "2021-11-01").df
# filter result by exchange
btc = btc[btc['exchange'] == 'CBSE']

# Retrieve historical minute data for COINBASE between August 1st 2021 and November 1st 2021
coin = alpaca.get_bars("COIN", TimeFrame.Minute, "2021-08-01","2021-11-01").df

# minutely return is the percent change of minute price
btc['BTC_minutely_return'] = btc['close'].pct_change()
coin['COIN_minutely_return'] = coin['close'].pct_change()

print(f"\n{'-'*10}\n{btc['BTC_minutely_return']}\n{'-'*10}\n")

# cumulative return is the product of each minutely return
# (1 + return_1) * (1 + return_2) * …
btc['BTC_return'] = btc['BTC_minutely_return'].add(1).cumprod().sub(1)
coin['COIN_return'] = coin['COIN_minutely_return'].add(1).cumprod().sub(1)

# calculating the spread which is the difference of returns
data = pd.DataFrame()
data['spread'] = btc['BTC_return'] - coin['COIN_return']

# calculating standard deviation of spread values
historical_spread_std = data['spread'].std()

# defining new column for the standard deviation 
data['spread_std'] = historical_spread_std

# defining new columns for positive and negative multiple of the standard deviation, 
# we will use these columns for charting
data['spread_upper_std'] = 1 * data['spread_std']
data['spread_lower_std'] = -1 * data['spread_std']

# Plotting 1 multiplied with positive and negative STD in cyan
stdfig1 = px.line(data * 1, y=['spread_upper_std', 'spread_lower_std'], color_discrete_sequence=['cyan'], render_mode='svg')

# Plotting 2 multiplied with positive and negative STD in gray
stdfig2 = px.line(data * 2, y=['spread_upper_std', 'spread_lower_std'], color_discrete_sequence=['gray'], render_mode='svg')

# Plotting 3 multiplied with positive and negative STD in red
stdfig3 = px.line(data * 3, y=['spread_upper_std', 'spread_lower_std'], color_discrete_sequence=['red'], render_mode='svg')

fig1 = px.line(data, y='spread',  color_discrete_sequence=['green'], render_mode='svg')
fig2 = px.line(btc, y='BTC_return', color_discrete_sequence=['red'])
fig3 = px.line(coin, y='COIN_return', color_discrete_sequence=['blue'])
main_fig = go.Figure(data=fig1.data + fig2.data + fig3.data + stdfig1.data + stdfig2.data + stdfig3.data)

# Configuring the x-axis to hide weekends. We will be doing this often going forward.

main_fig.show()
