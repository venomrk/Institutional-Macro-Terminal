import json
import os
from datetime import datetime

class TradeJournal:
    """
    Records every trade decision with full context for learning.
    """
    def __init__(self, journal_path="trade_journal.json"):
        self.journal_path = journal_path
        self.trades = self._load()
    
    def _load(self):
        if os.path.exists(self.journal_path):
            with open(self.journal_path, 'r') as f:
                return json.load(f)
        return []
    
    def _save(self):
        with open(self.journal_path, 'w') as f:
            json.dump(self.trades, f, indent=2, default=str)
    
    def log_entry(self, symbol, signal, price, reason, ai_confidence, market_context):
        """Log a trade entry."""
        entry = {
            "id": len(self.trades) + 1,
            "timestamp": datetime.now().isoformat(),
            "type": "ENTRY",
            "symbol": symbol,
            "signal": signal,
            "price": price,
            "reason": reason,
            "ai_confidence": ai_confidence,
            "market_context": market_context,
            "exit_data": None
        }
        self.trades.append(entry)
        self._save()
        return entry["id"]
    
    def log_exit(self, trade_id, exit_price, exit_reason, pnl):
        """Log a trade exit."""
        for trade in self.trades:
            if trade["id"] == trade_id:
                trade["exit_data"] = {
                    "timestamp": datetime.now().isoformat(),
                    "exit_price": exit_price,
                    "exit_reason": exit_reason,
                    "pnl": pnl,
                    "outcome": "WIN" if pnl > 0 else "LOSS"
                }
                self._save()
                break
    
    def get_recent_performance(self, n=20):
        """Get win rate of last N closed trades."""
        closed = [t for t in self.trades if t.get("exit_data")][-n:]
        if not closed:
            return {"win_rate": 0.5, "total": 0}
        wins = sum(1 for t in closed if t["exit_data"]["pnl"] > 0)
        return {
            "win_rate": wins / len(closed),
            "total": len(closed),
            "wins": wins,
            "losses": len(closed) - wins
        }
    
    def analyze_losses(self):
        """Find patterns in losing trades."""
        losses = [t for t in self.trades if t.get("exit_data") and t["exit_data"]["pnl"] < 0]
        if not losses:
            return "No losses to analyze."
        
        # Pattern detection
        low_confidence_losses = sum(1 for t in losses if t["ai_confidence"] < 70)
        counter_trend_losses = sum(1 for t in losses if "Counter-Trend" in t.get("reason", ""))
        
        insights = []
        if low_confidence_losses / len(losses) > 0.5:
            insights.append(f"⚠️ {low_confidence_losses}/{len(losses)} losses had AI confidence < 70%. Raise threshold.")
        if counter_trend_losses / len(losses) > 0.3:
            insights.append(f"⚠️ {counter_trend_losses}/{len(losses)} losses were counter-trend. Avoid fading trend.")
        
        return "\n".join(insights) if insights else "No clear pattern found."
