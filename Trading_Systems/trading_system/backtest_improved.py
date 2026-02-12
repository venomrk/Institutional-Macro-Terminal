import pandas as pd
import yfinance as yf
from brain import ThinkingAgent

# IMPROVED BACKTEST - Uses Scalping Mode for more signals
SYMBOL = "BTC-USD"
START_BALANCE = 10000
TP_POINTS = 1500  # Reduced TP for faster exits
SL_POINTS = 800   # Tighter SL

def run_backtest():
    print("=== IMPROVED BACKTEST (SMC + AI + Scalping Fallback) ===")
    print(f"Symbol: {SYMBOL}")
    print(f"TP: {TP_POINTS} | SL: {SL_POINTS}")
    
    # Fetch 30 days, 1-hour data
    df_full = yf.download(SYMBOL, period="30d", interval="1h", progress=False)
    
    if df_full.empty:
        print("Failed to get data.")
        return
    
    # Handle MultiIndex
    if isinstance(df_full.columns, pd.MultiIndex):
        df_full.columns = df_full.columns.get_level_values(0)
    
    df_full.reset_index(inplace=True)
    df_full = df_full.rename(columns={
        "Date": "time", "Datetime": "time", 
        "Close": "close", "High": "high", 
        "Low": "low", "Open": "open", "Volume": "volume"
    })
    
    agent = ThinkingAgent()
    balance = START_BALANCE
    position = None
    entry_price = 0.0
    wins = 0
    losses = 0
    trades = []
    
    print(f"\nData: {df_full.iloc[0]['time']} to {df_full.iloc[-1]['time']}")
    print(f"Total Candles: {len(df_full)}\n")
    
    # Backtest Loop (need 25+ candles for SMC)
    for i in range(30, len(df_full)):
        current_data = df_full.iloc[i-30:i+1].copy()
        current_candle = df_full.iloc[i]
        price = current_candle['close']
        time_str = str(current_candle['time'])
        
        # Analyze with SCALPING=True for more aggressive signals
        analysis = agent.analyze(SYMBOL, current_data, scalping=True)
        signal = analysis['signal']
        
        # Manage Exits
        if position == "LONG":
            if current_candle['high'] >= entry_price + TP_POINTS:
                pnl = TP_POINTS
                balance += pnl
                wins += 1
                trades.append(f"{time_str}: ✅ TP LONG | +${pnl:.0f}")
                position = None
            elif current_candle['low'] <= entry_price - SL_POINTS:
                pnl = -SL_POINTS
                balance += pnl
                losses += 1
                trades.append(f"{time_str}: ❌ SL LONG | -${abs(pnl):.0f}")
                position = None
            elif signal == "SELL":
                pnl = price - entry_price
                balance += pnl
                if pnl > 0: wins += 1
                else: losses += 1
                trades.append(f"{time_str}: EXIT LONG | {'+' if pnl > 0 else ''}{pnl:.0f}")
                position = None
        
        elif position == "SHORT":
            if current_candle['low'] <= entry_price - TP_POINTS:
                pnl = TP_POINTS
                balance += pnl
                wins += 1
                trades.append(f"{time_str}: ✅ TP SHORT | +${pnl:.0f}")
                position = None
            elif current_candle['high'] >= entry_price + SL_POINTS:
                pnl = -SL_POINTS
                balance += pnl
                losses += 1
                trades.append(f"{time_str}: ❌ SL SHORT | -${abs(pnl):.0f}")
                position = None
            elif signal == "BUY":
                pnl = entry_price - price
                balance += pnl
                if pnl > 0: wins += 1
                else: losses += 1
                trades.append(f"{time_str}: EXIT SHORT | {'+' if pnl > 0 else ''}{pnl:.0f}")
                position = None
        
        # Open New Position
        if position is None:
            if signal == "BUY":
                position = "LONG"
                entry_price = price
                trades.append(f"{time_str}: 📈 OPEN LONG @ {price:.0f}")
            elif signal == "SELL":
                position = "SHORT"
                entry_price = price
                trades.append(f"{time_str}: 📉 OPEN SHORT @ {price:.0f}")
    
    # Close any open position at end
    if position:
        final_price = df_full.iloc[-1]['close']
        pnl = (final_price - entry_price) if position == "LONG" else (entry_price - final_price)
        balance += pnl
        if pnl > 0: wins += 1
        else: losses += 1
        trades.append(f"FINAL CLOSE: {pnl:.0f}")
    
    # Results
    print("\n=== TRADE LOG (Last 15) ===")
    for t in trades[-15:]:
        print(t)
    
    total_trades = wins + losses
    win_rate = (wins / total_trades * 100) if total_trades > 0 else 0
    profit = balance - START_BALANCE
    roi = (profit / START_BALANCE * 100)
    
    print("\n=== FINAL RESULTS ===")
    print(f"Total Trades: {total_trades}")
    print(f"Wins: {wins} | Losses: {losses}")
    print(f"Win Rate: {win_rate:.1f}%")
    print(f"Starting Balance: ${START_BALANCE}")
    print(f"Final Balance: ${balance:.2f}")
    print(f"Net Profit: ${profit:.2f} ({'+' if profit > 0 else ''}{roi:.1f}%)")

if __name__ == "__main__":
    run_backtest()
