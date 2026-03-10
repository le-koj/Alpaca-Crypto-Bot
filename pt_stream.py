from alpaca_trade_api import Stream
import env
import asyncio
import datetime

# instance of data streaming API
alpaca_stream = Stream(env.PAPER_API_KEY_ID, env.PAPER_API_SECRET_KEY)


# handler for receiving bar data for Bitcoin
async def on_crypto_bar(bar):
    bar = bar
    if bar.exchange != 'CBSE':
        return
    # bar data passed to intermediary function
    synch_datafeed(bar)
   
# handler for receiving bar data for Coinbase stock
async def on_equity_bar(bar):
    # bar data passed to intermediary function
    synch_datafeed(bar)

 # Define dictionary to organize our data
data = {}
 
def synch_datafeed(bar):
   # convert bar timestamp to human readable form
   time = datetime.date.fromtimestamp(bar.timestamp / 1000000000)
   symbol = bar.symbol
 
   # If we’ve never seen this timestamp before
   if time not in data:
       # Store bar data in a dictionary keyed by symbol and wait for data from the other symbol
       data[time] = {symbol:bar}
       return
    
   # If we’ve reached this point, then we have data for both symbols for the current timestamp
   data[time][symbol] = bar
   
   # retrieve dictionary containing bar data from a single timestamp
   timeslice = data[time]
  	
   # pass that data into our next function for processing
   on_synch_data(timeslice)
   #print(timeslice)

def on_synch_data(data):
   # access bar data
   btc_data = data["BTCUSD"]
   coin_data = data["COIN"]
   
   # save reference of close data for each bar
   btc_close = btc_data.close
   coin_close = coin_data.close
	
   # calculate spread 
   spread = btc_close - coin_close
 
   # we will use the historical STD
   spread_std = historical_spread_std
   # calculate entry and exit levels for standard deviation
   entry_level = -1 * spread_std
   loss_exit_level = -3 * spread_std
   
   # pass spread and level data to next part for placing trades
   place_trades(spread, enty_level, loss_exit_level)

def place_trades(spread, entry_level, loss_exit_level):
 
	# there is an active position if there is at least 1 position
    active_position = len(alpaca_trade.list_positions()) != 0    
 
    if spread < entry_level and not active_position:
        # retrieve buying power from account details
        buying_power = alpaca_trade.get_account().buying_power
        # the buying power allocated to each asset will be half of the total
        btc_notional_size = buying_power // 2
        coin_notional_size = buying_power // 2
            
        # place long order on BTCUSD
        alpaca_trade.submit_order(symbol="BTCUSD", notional=btc_notional_size, type='market', side='buy', time_in_force='day')
    
        # Place short order for COIN
        alpaca_trade.submit_order(symbol="COIN", notional=coin_notional_size, type='market', side='sell', time_in_force='day')
    
    elif spread < loss_exit_level and active_position:
        # liquidate if loss exit level is breached
        alpaca_trade.close_all_positions()
    
    elif spread > 0 and active_position:
        # liquidate if 0 spread is crossed with an active position
        alpaca_trade.close_all_positions()


# subscribe to coinbase stock data and assign handler
#alpaca_stream.subscribe_bars(on_equity_bar, "COIN")


# subscribe to Bitcoin data and assign handler
alpaca_stream.subscribe_crypto_bars(on_crypto_bar, "BTCUSD")


# start streaming of data
alpaca_stream.run()