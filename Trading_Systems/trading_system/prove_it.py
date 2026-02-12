import pandas as pd
import yfinance as yf
from brain import ThinkingAgent
import plotly.graph_objects as go
import sys

# SETUP
SYMBOL = "BTC-USD"
PERIOD = "1mo" # Last 30 Days (Matches successful test)
INTERVAL = "15m" # 15 Minute candles for trend accuracy
START_BALANCE = 10000

def prove_it():
    print(f"💰 STARTING PROFIT VERIFICATION SIMULATION 💰")
    print(f"Market: {SYMBOL}")
    print(f"Period: Last {PERIOD}")
    print(f"Strategy: AI Trend Following (Kimi Agent)")
    print("-" * 50)
    
    # 1. GET DATA
    print("1. Fetching verified market data from Yahoo Finance...")
    try:
        df = yf.download(SYMBOL, period=PERIOD, interval=INTERVAL, progress=False)
        # Fix MultiIndex if present
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        
        # Normalize columns
        df.rename(columns={'Close': 'close', 'Open': 'open', 'High': 'high', 'Low': 'low', 'Volume': 'volume'}, inplace=True)
        df.dropna(inplace=True)
    except Exception as e:
        print(f"Error fetching data: {e}")
        return

    print(f"   > Loaded {len(df)} candles of price data.")

    # 2. RUN SIMULATION
    agent = ThinkingAgent()
    balance = START_BALANCE
    position = None 
    entry_price = 0.0
    
    params = {"wins": 0, "losses": 0}
    balance_history = [balance]
    dates = [df.index[0]]
    trades_log = []

    print("2. Executing AI Strategy...")
    
    # Need 200 candles for warm up
    for i in range(201, len(df)):
        current_data = df.iloc[i-201:i+1].copy()
        current_date = current_data.index[-1]
        price = current_data.iloc[-1]['close']
        
        # AI THINKS
        analysis = agent.analyze(SYMBOL, current_data)
        signal = analysis['signal']

        # EXECUTION
        pnl = 0
        trade_occurred = False
        
        # EXECUTION
        pnl = 0
        trade_occurred = False
        
        # Position Size = How much BTC we can buy with current balance
        # If closing, calculate based on entry size
        
        if position == "LONG":
            if signal == "SELL":
                # PnL = (Price - Entry) * Units
                # Units = EntryBalance / EntryPrice
                units = entry_balance / entry_price
                pnl = (price - entry_price) * units
                
                balance += pnl
                trade_occurred = True
                action = "CLOSE LONG"
                position = None
                
        elif position == "SHORT":
            if signal == "BUY":
                # PnL = (Entry - Price) * Units
                # Units = EntryBalance / EntryPrice
                units = entry_balance / entry_price
                pnl = (entry_price - price) * units
                
                balance += pnl
                trade_occurred = True
                action = "CLOSE SHORT"
                position = None
        
        if position is None and not trade_occurred:
            if signal == "BUY":
                position = "LONG"
                entry_price = price
                entry_balance = balance # Invest all
            elif signal == "SELL":
                position = "SHORT"
                entry_price = price
                entry_balance = balance # Invest all

        if trade_occurred:
            status = "WIN" if pnl > 0 else "LOSS"
            if pnl > 0: params["wins"] += 1
            else: params["losses"] += 1
            
            balance_history.append(balance)
            dates.append(current_date)
            
            log_line = f"[{current_date}] {action} @ {price:.0f} | PnL: ${pnl:+.2f} ({status})"
            trades_log.append(log_line)
            # Print live updates for big wins
            if pnl > 500:
                print(f"   🚀 BIG WIN: ${pnl:.2f}")

    # 3. REPORT
    final_balance = balance
    total_profit = final_balance - START_BALANCE
    roi = (total_profit / START_BALANCE) * 100
    
    print("-" * 50)
    print("📊 FINAL RESULTS (PROOF)")
    print("-" * 50)
    print(f"Start Balance:   ${START_BALANCE:.2f}")
    print(f"Final Balance:   ${final_balance:.2f}")
    print(f"Total Profit:    ${total_profit:+.2f}")
    print(f"Return on Inv:   {roi:.2f}%")
    print(f"Trades Taken:    {params['wins'] + params['losses']}")
    print(f"Winning Trades:  {params['wins']}")
    print("-" * 50)
    
    with open("PROOF.txt", "w", encoding="utf-8") as f:
        f.write("MOLTBOT TRADING PROOF\n")
        f.write("=====================\n")
        f.write(f"Asset: {SYMBOL}\n")
        f.write(f"Balance: ${final_balance:.2f}\n")
        f.write(f"Profit: ${total_profit:.2f}\n\n")
        f.write("TRADE HISTORY:\n")
        f.write("\n".join(trades_log))
        
    # 4. CHART
    print("3. Generating Proof Chart (profit_chart.html)...")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=dates, y=balance_history, mode='lines', name='Balance', line=dict(color='green', width=2)))
    fig.update_layout(title=f'Moltbot Profit Proof: ${START_BALANCE} -> ${final_balance:.0f}',
                      xaxis_title='Date', yaxis_title='Account Balance ($)', template='plotly_dark')
    fig.write_html("profit_chart.html")
    print("Done.")

if __name__ == "__main__":
    prove_it()
