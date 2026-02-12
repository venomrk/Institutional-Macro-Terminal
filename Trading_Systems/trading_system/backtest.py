import pandas as pd
import yfinance as yf
from brain import ThinkingAgent
from datetime import datetime, timedelta

# SETUP
SYMBOL = "BTC-USD" # Yahoo Finance Ticker
CANDLES = 1000 # Days or hours? yf limitation. We'll use 7d 15m
START_BALANCE = 10000

def run_backtest():
    print("Initializing Backtest with Yahoo Finance Data...")
    
    # Fetch data
    print(f"Fetching last 30 days of data for {SYMBOL}...")
    df_full = yf.download(SYMBOL, period="30d", interval="60m", progress=False)
    
    if df_full.empty:
        print("Failed to get data.")
        return

    # Flatten MultiIndex if present (yfinance update)
    if isinstance(df_full.columns, pd.MultiIndex):
        df_full.columns = df_full.columns.get_level_values(0)
    
    # Reset index to make 'Date'/'Datetime' a column
    df_full.reset_index(inplace=True)
    
    # Rename columns to match brain expectation (lowercase)
    # yfinance uses 'Date' or 'Datetime' depending on interval
    df_full = df_full.rename(columns={"Date": "time", "Datetime": "time", "Close": "close", "High": "high", "Low": "low", "Open": "open", "Volume": "volume"})
    
    agent = ThinkingAgent()
    
    balance = START_BALANCE
    position = None # "LONG" or "SHORT"
    entry_price = 0.0
    
    wins = 0
    losses = 0
    trades = []
    
    print(f"\n--- STARTING SIMULATION ({df_full.iloc[0]['time']} to {df_full.iloc[-1]['time']}) ---")
    
    # Iterate through data, simulating "Live" feed
    # Need enough data for indicators (200 candles)
    for i in range(201, len(df_full)):
        # Create a "view" of the data up to point i
        current_data = df_full.iloc[i-201:i+1].copy()
        current_candle = df_full.iloc[i]
        price = current_candle['close']
        time_str = current_candle['time']
        
        # Analyze
        analysis = agent.analyze(SYMBOL, current_data)
        signal = analysis['signal']
        
        # Exits
        if position == "LONG":
            # Check TP/SL
            # TP = Entry + 1000, SL = Entry - 500
            if current_candle['high'] >= entry_price + 2000:
                pnl = 2000
                balance += pnl
                wins += 1
                trades.append(f"{time_str}: TP CLOSE LONG at {entry_price + 2000:.2f} | PnL: {pnl:.2f}")
                position = None
            elif current_candle['low'] <= entry_price - 1000:
                pnl = -1000
                balance += pnl
                losses += 1
                trades.append(f"{time_str}: SL CLOSE LONG at {entry_price - 1000:.2f} | PnL: {pnl:.2f}")
                position = None
            elif signal == "SELL":
                pnl = price - entry_price
                balance += pnl
                if pnl > 0: wins += 1 
                else: losses += 1
                trades.append(f"{time_str}: SIGNAL CLOSE LONG at {price:.2f} | PnL: {pnl:.2f}")
                position = None
                
        elif position == "SHORT":
             # TP = Entry - 2000, SL = Entry + 1000
            if current_candle['low'] <= entry_price - 2000:
                pnl = 2000
                balance += pnl
                wins += 1
                trades.append(f"{time_str}: TP CLOSE SHORT at {entry_price - 2000:.2f} | PnL: {pnl:.2f}")
                position = None
            elif current_candle['high'] >= entry_price + 1000:
                pnl = -1000
                balance += pnl
                losses += 1
                trades.append(f"{time_str}: SL CLOSE SHORT at {entry_price + 1000:.2f} | PnL: {pnl:.2f}")
                position = None
            elif signal == "BUY":
                pnl = entry_price - price
                balance += pnl
                if pnl > 0: wins += 1 
                else: losses += 1
                trades.append(f"{time_str}: SIGNAL CLOSE SHORT at {price:.2f} | PnL: {pnl:.2f}")
                position = None
                
        # Entries
        if position is None:
            if signal == "BUY":
                position = "LONG"
                entry_price = price
                trades.append(f"{time_str}: OPEN LONG at {price:.2f}")
            elif signal == "SELL":
                position = "SHORT"
                entry_price = price
                trades.append(f"{time_str}: OPEN SHORT at {price:.2f}")

    print("\n--- RESULTS ---")
    for t in trades[-10:]: # Show last 10 trades
        print(t)
        
    print(f"\nTotal Trades: {wins + losses}")
    print(f"Wins: {wins}")
    print(f"Losses: {losses}")
    print(f"Final Balance: ${balance:.2f} (Start: ${START_BALANCE})")
    
    print(f"Final Balance: ${balance:.2f} (Start: ${START_BALANCE})")

if __name__ == "__main__":
    run_backtest()
