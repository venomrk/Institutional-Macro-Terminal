import pandas as pd
import yfinance as yf
from brain import ThinkingAgent
from datetime import datetime, timedelta

# SETUP
SYMBOL = "BTC-USD" # Yahoo Finance Ticker
CANDLES = 1000
START_BALANCE = 10000

def run_backtest():
    print(f"Initializing Simulation for {SYMBOL}...")
    
    # FETCH DATA (YFinance)
    print(f"Fetching data from Yahoo Finance...")
    try:
        df_full = yf.download(SYMBOL, period="1mo", interval="15m", progress=False)
        if df_full.empty:
            print("No data received.")
            return
    except Exception as e:
        print(f"Data fetch error: {e}")
        return

    # Flatten MultiIndex columns if present (yfinance update)
    if isinstance(df_full.columns, pd.MultiIndex):
        df_full.columns = df_full.columns.get_level_values(0)

    # Rename columns to match brain.py expectations (lowercase)
    df_full.rename(columns={'Close': 'close', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Volume': 'volume'}, inplace=True)
    df_full.dropna(inplace=True)
    
    agent = ThinkingAgent()
    
    balance = START_BALANCE
    position = None 
    entry_price = 0.0
    
    wins = 0
    losses = 0
    trades = []
    
    print(f"\n--- SIMULATING TRADES ---")
    
    # Iterate through data
    # Need enough data for indicators (200 candles)
    for i in range(201, len(df_full)):
        # Create a "view" of the data up to point i
        current_data = df_full.iloc[i-201:i+1].copy()
        price = current_data.iloc[-1]['close']
        time_str = current_data.index[-1]
        
        # Analyze
        analysis = agent.analyze(SYMBOL, current_data)
        signal = analysis['signal']
        
        # LOGIC
        pnl = 0
        
        # Exits
        if position == "LONG":
            if signal == "SELL":
                pnl = price - entry_price
                balance += pnl
                if pnl > 0: wins += 1 
                else: losses += 1
                trades.append(f"{time_str}: CLOSE LONG @ {price:.2f} | PnL: {pnl:.2f}")
                position = None
                
        elif position == "SHORT":
            if signal == "BUY":
                pnl = entry_price - price
                balance += pnl
                if pnl > 0: wins += 1 
                else: losses += 1
                trades.append(f"{time_str}: CLOSE SHORT @ {price:.2f} | PnL: {pnl:.2f}")
                position = None
                
        # Entries
        if position is None:
            if signal == "BUY":
                position = "LONG"
                entry_price = price
                trades.append(f"{time_str}: OPEN LONG @ {price:.2f}")
            elif signal == "SELL":
                position = "SHORT"
                entry_price = price
                trades.append(f"{time_str}: OPEN SHORT @ {price:.2f}")

    print("\n--- RECENT TRADES ---")
    for t in trades[-5:]: 
        print(t)
        
    print(f"\n--- PERFORMANCE SUMMARY ---")
    print(f"Total Trades: {wins + losses}")
    print(f"Wins: {wins}")
    print(f"Losses: {losses}")
    print(f"Final Balance: ${balance:.2f}")
    if losses > 0:
        print(f"Win Rate: {(wins/(wins+losses))*100:.1f}%")

if __name__ == "__main__":
    run_backtest()
