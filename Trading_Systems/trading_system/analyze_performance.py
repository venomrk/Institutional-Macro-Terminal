"""
Performance Analyzer - Reviews trade journal and provides insights
"""
import sys
sys.path.append(r"c:\Users\raksh\Desktop\english\trading_system")
from trade_journal import TradeJournal
from adaptive_ai import AdaptiveAI

def analyze_performance():
    print("=== TRADE PERFORMANCE ANALYZER ===\n")
    
    journal = TradeJournal()
    learner = AdaptiveAI(journal)
    
    if not journal.trades:
        print("No trades in journal yet. Start trading to collect data!")
        return
    
    # Recent Performance
    perf = journal.get_recent_performance(50)
    print(f"📊 Last {perf['total']} Trades:")
    print(f"   Wins: {perf['wins']}")
    print(f"   Losses: {perf['losses']}")
    print(f"   Win Rate: {perf['win_rate']*100:.1f}%\n")
    
    # Adaptive Insights
    print(learner.get_insights())
    
    # Loss Analysis
    print("\n--- DETAILED LOSS ANALYSIS ---")
    print(journal.analyze_losses())
    
    # Last 10 Trades
    print("\n--- LAST 10 TRADES ---")
    for trade in journal.trades[-10:]:
        outcome = trade.get("exit_data", {}).get("outcome", "OPEN")
        pnl = trade.get("exit_data", {}).get("pnl", 0)
        conf = trade.get("ai_confidence", 0)
        print(f"{trade['timestamp'][:19]} | {trade['signal']} @ {trade['price']:.0f} | Conf: {conf}% | {outcome} ({'+' if pnl > 0 else ''}{pnl:.0f})")

if __name__ == "__main__":
    analyze_performance()
