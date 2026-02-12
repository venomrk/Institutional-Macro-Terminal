"""
LEARNING BACKTEST - Runs the strategy and learns from every trade
"""
import pandas as pd
import yfinance as yf
import sys
sys.path.append(r"c:\Users\raksh\Desktop\english\trading_system")
from brain import ThinkingAgent
from trade_journal import TradeJournal

# Config
SYMBOL = "BTC-USD"
START_BALANCE = 10000
TP_POINTS = 600   # Smaller TP for higher hit rate
SL_POINTS = 300   # Tight SL, 2:1 reward ratio

def run_learning_backtest():
    print("=== LEARNING BACKTEST ===")
    print("The AI will learn from EVERY trade and adapt.\n")
    
    # Fetch data
    df_full = yf.download(SYMBOL, period="60d", interval="1h", progress=False)
    if df_full.empty:
        print("Failed to get data.")
        return
    
    if isinstance(df_full.columns, pd.MultiIndex):
        df_full.columns = df_full.columns.get_level_values(0)
    
    df_full.reset_index(inplace=True)
    df_full = df_full.rename(columns={
        "Date": "time", "Datetime": "time",
        "Close": "close", "High": "high",
        "Low": "low", "Open": "open", "Volume": "volume"
    })
    
    print(f"Data: {len(df_full)} candles")
    print(f"Range: {df_full['time'].iloc[0]} to {df_full['time'].iloc[-1]}\n")
    
    # Initialize Agent (has journal inside)
    agent = ThinkingAgent()
    journal = agent.journal
    
    balance = START_BALANCE
    position = None
    entry_price = 0.0
    trade_id = None
    wins = 0
    losses = 0
    
    print("--- STARTING SIMULATION WITH LEARNING ---\n")
    
    for i in range(50, len(df_full)):
        current_data = df_full.iloc[i-50:i+1].copy()
        current_candle = df_full.iloc[i]
        price = current_candle['close']
        time_str = str(current_candle['time'])
        
        # Analyze
        analysis = agent.analyze(SYMBOL, current_data, scalping=True)
        signal = analysis['signal']
        thoughts = analysis['thoughts']
        
        # Extract AI confidence from thoughts
        ai_conf = 50
        if "Confidence:" in thoughts:
            try:
                ai_conf = int(thoughts.split("Confidence:")[1].split("%")[0].strip())
            except:
                pass
        
        # Exit Management
        if position == "LONG":
            if current_candle['high'] >= entry_price + TP_POINTS:
                pnl = TP_POINTS
                balance += pnl
                wins += 1
                journal.log_exit(trade_id, entry_price + TP_POINTS, "TP", pnl)
                print(f"✅ TP LONG | +${pnl}")
                position = None
            elif current_candle['low'] <= entry_price - SL_POINTS:
                pnl = -SL_POINTS
                balance += pnl
                losses += 1
                journal.log_exit(trade_id, entry_price - SL_POINTS, "SL", pnl)
                print(f"❌ SL LONG | -${abs(pnl)}")
                position = None
        
        elif position == "SHORT":
            if current_candle['low'] <= entry_price - TP_POINTS:
                pnl = TP_POINTS
                balance += pnl
                wins += 1
                journal.log_exit(trade_id, entry_price - TP_POINTS, "TP", pnl)
                print(f"✅ TP SHORT | +${pnl}")
                position = None
            elif current_candle['high'] >= entry_price + SL_POINTS:
                pnl = -SL_POINTS
                balance += pnl
                losses += 1
                journal.log_exit(trade_id, entry_price + SL_POINTS, "SL", pnl)
                print(f"❌ SL SHORT | -${abs(pnl)}")
                position = None
        
        # Entry
        if position is None and signal in ["BUY", "SELL"]:
            position = "LONG" if signal == "BUY" else "SHORT"
            entry_price = price
            
            # Log entry with full context
            market_context = {
                "price": price,
                "volume": current_candle['volume'],
                "recent_high": df_full['high'].iloc[i-20:i].max(),
                "recent_low": df_full['low'].iloc[i-20:i].min(),
            }
            trade_id = journal.log_entry(
                symbol=SYMBOL,
                signal=signal,
                price=price,
                reason=thoughts[:200],
                ai_confidence=ai_conf,
                market_context=market_context
            )
            print(f"📈 OPEN {position} @ {price:.0f} | AI Conf: {ai_conf}%")
    
    # Final Results
    print("\n=== FINAL RESULTS ===")
    print(f"Total Trades: {wins + losses}")
    print(f"Wins: {wins} | Losses: {losses}")
    win_rate = (wins / (wins + losses) * 100) if (wins + losses) > 0 else 0
    print(f"Win Rate: {win_rate:.1f}%")
    print(f"Final Balance: ${balance:.2f}")
    print(f"Net Profit: ${balance - START_BALANCE:.2f}")
    
    # Learning Insights
    print("\n=== LEARNING INSIGHTS ===")
    perf = journal.get_recent_performance(50)
    print(f"Journal has {perf['total']} trades logged")
    print(journal.analyze_losses())
    
    # Adaptive threshold
    from adaptive_ai import AdaptiveAI
    learner = AdaptiveAI(journal)
    threshold, reason = learner.get_adaptive_threshold()
    print(f"\n🎯 Recommended AI Threshold: {threshold}% ({reason})")

if __name__ == "__main__":
    run_learning_backtest()
