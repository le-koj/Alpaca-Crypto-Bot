import apca_paper as apca
import sma_trade as SMA

EXCHANGE = 'CBSE'

# Create list on tickers to test sma_trade
ticker_list = ['DOGEUSD', 'BTCUSD', 'ETHUSD', 'LTCUSD', 'SHIBUSD', 'AAVEUSD', 'GRTUSD']

# loop through ticker list and get thier sma bars, store in a dictionary
def get_sma_dictionary(ticker_list):
    # initiate dictionary
    sma_dictionary = {}
    
    # loop through tickers and store respective sma
    for ticker in ticker_list:
        ticker_sma = SMA.get_sma_bars(ticker=ticker, exchange=EXCHANGE)
        if ticker_sma.empty:
            pass
        else:
            sma_dictionary[ticker] = ticker_sma
            #print(f"\n..........\n{sma_dictionary}\n.............\n")
    return sma_dictionary

# create a should buy list from the sma dictionary
def should_buy_list(sma_dictionary):
    buy_list = []
    
    for key, value in sma_dictionary.items():
        should_buy = SMA.get_signal(value.sma_fast, value.sma_slow)
        if should_buy:
            buy_list.append(key)
        else:
            print(f"\n----\nNo Buy for {key}\n-----\n")

    return buy_list


if __name__ == "__main__":
   sma_dict = get_sma_dictionary(ticker_list=ticker_list)
   should_buy_list(sma_dictionary=sma_dict)
