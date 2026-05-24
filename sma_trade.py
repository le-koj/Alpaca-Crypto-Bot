import apca_paper as apca
from datetime import datetime, timedelta
import math, time
from typing import Type

SYMBOL = 'BTCUSD'
SMA_FAST = 50
SMA_SLOW = 200
QTY_PER_TRADE = 1

def get_pause():
  now = datetime.now()
  print(f'\nnow: {now}\n')
  next_min = now.replace(second=0, microsecond=0) + timedelta(minutes=5)
  print(f'\nnext minute: {next_min}\n')
  pause = math.ceil((next_min - now).seconds)
  print(f"\nsleep for {pause}\n")
  return pause 

# return a series with the moving average
def get_sma(series: Type['Series'], period: int) -> Type['Series']:
  """
    Returns the calculated SMAs based on the given period.

    Args:
        series (Type['Series']): A pandas Series object to be manupilated
        period (list): A list of the SMA periods to be calculated.
    Returns:
        Type['Series]: returns a pandas Series object containing the calculated SMA
    """
  return series.rolling(period).mean()

# check whether w should buy (fast ma > slow ma)
def get_signal(fast, slow):
  fast_latest = fast.iloc[-1]
  slow_latest = slow.iloc[-1]
  print(f"\nFast {fast_latest} \nSlow: {slow_latest}")
  return fast_latest > slow_latest

# Get up-to-date 1 minute data from alpaca and add the moving averages
def get_sma_bars(ticker: str, exchange: str = 'CBSE') -> Type['DataFrame']:
  bars = apca.get_bars_by_exchange(ticker=ticker, exchange=exchange)
  bars[f'sma_fast'] = get_sma(bars.close, SMA_FAST)
  bars[f'sma_slow'] = get_sma(bars.close, SMA_SLOW)
  #print(f'\n-------------\nBars:\n{bars}\n------------\n')
  return bars

# Get up-to-date 1 minute data from alpaca and add the moving averages
def calculate_sma_bars(ticker_bars: Type['DataFrame'], periods: list) -> Type['DataFrame']:
  """
    Returns a pandas DataFrame object containing the market data 
    along with the calculated SMA for the given ticker.

    Args:
        ticker_bar (Type['DataFrame']): A DataFrame object containing the ticker's market data.
        period (list): A list of the SMA periods to be calculated.
    Returns:
        Type['DataFrame]: returns a ticker market data DataFrame object.
  """
  for period in periods:
    ticker_bars[f'SMA-{period}'] = get_sma(ticker_bars.close, period=period)
  #print(f'\n-------------\nBars:\n{bars}\n------------\n')
  return ticker_bars

def triple_sma_trade(ticker_bars: Type['DataFrame'], periods: list) -> bool:
  """
    Returns a trade decision

    Args:
        ticker_bar (Type['DataFrame']): A DataFrame object containing the ticker's market data.
        period (list): A list of the SMA periods to be calculated.
    Returns:
        bool: returns true or false decision to buy
  """
  print("\n----------\nCalculating Triple SMA Trade Decision\n-------------\n")
  return (
    ticker_bars[f'SMA-{periods[0]}'].iloc[-1]
    > ticker_bars[f'SMA-{periods[1]}'].iloc[-1]
    > ticker_bars[f'SMA-{periods[2]}'].iloc[-1]
  )

def sma_trade(ticker: str, trade_decision: bool):
  while True:
    # get triple sma bars

    # check positions
    position = apca.get_all_positions(filter=ticker)
    print(f"\nPosition: {position} \nShould Buy: {trade_decision}")

    # make decison to buy or sell based on provided information
    apca.make_trade_decision(ticker=ticker, position=position, decision=trade_decision)

    time.sleep(get_pause())
    print("*"*40)

def execute_triple_sma_trade(ticker: str, periods: list):
  while True:
    # get triple sma bars
    bars = apca.get_bars_by_exchange(ticker=ticker, exchange='CBSE')
    sma_bars = calculate_sma_bars(bars, periods=periods)
    print(f'\n-------------\nBars:\n{sma_bars}\n------------\n')
    decision = triple_sma_trade(sma_bars, periods=periods)
    
    # check positions
    position = apca.get_all_positions(filter=ticker)
    print(f"\nPosition: {position} \nShould Buy: {decision}")

    # make decison to buy or sell based on provided information
    apca.make_trade_decision(ticker=ticker, position=position, decision=decision)

    time.sleep(get_pause())
    print("*"*20)


if __name__ == "__main__":
  apca.verify_paper_credentials()
  #get_pause()
  #get_sma_bars(ticker='BTCUSD')
  #bars = apca.get_bars_by_exchange(ticker='BTCUSD', exchange='CBSE')
  #sma_bars = calculate_sma_bars(bars, [10, 20, 50])
  #print(f'\n-------------\nBars:\n{sma_bars}\n------------\n')
  #print(f'\n------------\nTrade Decision: {triple_sma_trade(sma_bars, [10, 20, 50])}\n-----------------\n')
  #decision = triple_sma_trade(sma_bars, [10, 20, 50])
  execute_triple_sma_trade(ticker='BTCUSD', periods=[10, 20, 50])
  #get_pause()
