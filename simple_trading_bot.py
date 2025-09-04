from alpaca_trade_api import REST, TimeFrame
import time

# add risk management, stop loss logic, email alerts and support for multiple symbols


API_KEY = ""
API_SECRET = ""
BASE_URL = "https://paper-api.alpaca.markets"

api = REST(API_KEY, API_SECRET, BASE_URL)

#account = api.get_account()
#print(account.status)

# risk management parameters
RISK_PER_TRADE = 0.01  # 1% of account balance per trade
STOP_LOSS_PCT = 0.02  # 2% stop loss

def get_account_equity():
    """fetch current account equity"""
    account = api.get_account()
    return float(account.equity)

def calculate_position_size(symbol, entry_price):
    """
    calculate position size based on risk and stop loss.
    - Risk = % of equity
    - Stop Loss = STOP_LOSS_PCT below entry price
    """

    equity = get_account_equity()
    risk_amount = equity * RISK_PER_TRADE # max $ to lose if stop loss hits

    stop_loss_price = entry_price * (1 - STOP_LOSS_PCT)
    risk_per_share = entry_price - stop_loss_price

    if risk_per_share <= 0:
        return 0
    
    position_size = int(risk_amount / risk_per_share) # round down to whole units
    return max(position_size, 1)

def get_position_qty(symbol):
    """Return current position quantity for symbol (positive=long, negative=short)."""
    try:
        position = api.get_position(symbol)
        return float(position.qty)
    except:
        return 0.0 # no position

def simple_moving_average_strategy(df):
    df["sma_fast"] = df['close'].rolling(window=5).mean()
    df["sma_slow"] = df['close'].rolling(window=20).mean()

    if df["sma_fast"].iloc[-1] > df["sma_slow"].iloc[-1]:
        return "buy"
    elif df["sma_fast"].iloc[-1] < df["sma_slow"].iloc[-1]:
        return "sell"
    else:
        return "hold"

def place_order(signal, symbol):
    latest_price = api.get_latest_trade(symbol).price
    qty = calculate_position_size(symbol, latest_price)

    if qty == 0:
        print(f"Position size for {symbol} is 0, skipping order.")
        return
    
    current_position = get_position_qty(symbol)

    if signal == "buy" and current_position <= 0:
        api.submit_order(
            symbol=symbol, 
            qty=qty, 
            side="buy", 
            type="market", 
            time_in_force="gtc"
        )
        print(f"Buy {qty} {symbol} at {latest_price}")

    elif signal == "sell":
        api.submit_order(
            symbol=symbol, 
            qty=qty, 
            side="sell", 
            type="market", 
            time_in_force="gtc"
        )
        print(f"Sell {qty} {symbol} at {latest_price}")
    
    else:
        print(f"Skipped {symbol} — already holding {current_position}")

tickers_to_monitor = ["BTC", "ETH", "AAPL", "TSLA"]

while True:
    for ticker in tickers_to_monitor:
        bars = api.get_bars(ticker, TimeFrame.Minute, limit=100).df
        signal = simple_moving_average_strategy(bars)
        print(f"Signal for {ticker} = {signal}")
        place_order(signal, ticker)
    time.sleep(60)
