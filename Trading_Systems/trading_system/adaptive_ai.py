import pandas as pd

class AdaptiveAI:
    """
    Learns from past performance to adjust confidence thresholds.
    """
    def __init__(self, journal):
        self.journal = journal
        self.min_confidence = 50
        self.max_confidence = 85
        self.target_win_rate = 0.60  # Target 60% win rate
    
    def get_adaptive_threshold(self):
        """
        Adjusts confidence threshold based on recent performance.
        - If win rate < target: RAISE threshold (be more selective)
        - If win rate > target: LOWER threshold (trade more)
        """
        perf = self.journal.get_recent_performance(n=20)
        
        if perf["total"] < 5:
            # Not enough data, use default
            return 60, "Default (insufficient data)"
        
        win_rate = perf["win_rate"]
        
        if win_rate < 0.30:
            # Losing badly - be more selective but don't freeze
            threshold = 75
            reason = f"Selective mode at {threshold}% (Win rate {win_rate*100:.1f}%)"
        elif win_rate < self.target_win_rate:
            # Below target - moderate filter
            threshold = 70
            reason = f"Moderate filter at {threshold}% (Win rate {win_rate*100:.1f}%)"
        else:
            # Above target - can be more aggressive
            threshold = 55
            reason = f"Aggressive at {threshold}% (Win rate {win_rate*100:.1f}% is good)"
        
        return threshold, reason
    
    def get_insights(self):
        """Generate learning insights from trade history."""
        insights = []
        perf = self.journal.get_recent_performance(20)
        
        insights.append(f"📊 Last 20 Trades: {perf['wins']}W / {perf['losses']}L ({perf['win_rate']*100:.1f}%)")
        
        threshold, reason = self.get_adaptive_threshold()
        insights.append(f"🎯 AI Threshold: {threshold}% ({reason})")
        
        loss_patterns = self.journal.analyze_losses()
        if loss_patterns:
            insights.append(f"🔍 Loss Analysis:\n{loss_patterns}")
        
        return "\n".join(insights)
