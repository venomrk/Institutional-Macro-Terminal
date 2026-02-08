import pandas as pd
import numpy as np

class CorrelationAnalyzer:
    """Analyzes connections between different assets (e.g., Gold and BTC)."""
    
    def calculate_correlation(self, df1: pd.DataFrame, df2: pd.DataFrame, window: int = 30) -> pd.Series:
        """Calculates rolling correlation between two assets' returns."""
        if df1.empty or df2.empty:
            return pd.Series()
            
        # Normalize timezones to naive UTC to avoid join errors
        if df1.index.tz is not None:
            df1.index = df1.index.tz_localize(None)
        if df2.index.tz is not None:
            df2.index = df2.index.tz_localize(None)
            
        common_idx = df1.index.intersection(df2.index)
        ret1 = df1.loc[common_idx, 'close'].pct_change().dropna()
        ret2 = df2.loc[common_idx, 'close'].pct_change().dropna()
        
        return ret1.rolling(window=window).corr(ret2)

    def interpret_logic(self, correlation: float) -> str:
        """Provides a qualitative explanation of the connection."""
        if pd.isna(correlation):
            return "Insufficient data for correlation analysis."
            
        if correlation > 0.7:
            return "Strong Positive: These assets move in lockstep. Possible shared macro-environment."
        elif correlation > 0.3:
            return "Weak Positive: Some similarities, but they often diverge."
        elif correlation < -0.7:
            return "Strong Negative (Hedge): One rises while the other falls. Classic safe-haven behavior."
        elif correlation < -0.3:
            return "Weak Negative: Potential diversification benefit, but not a perfect hedge."
        else:
            return "Decoupled: These assets appear to move independently with no significant connection."

if __name__ == "__main__":
    # Test
    dates = pd.date_range(start='2023-01-01', periods=100)
    p1 = pd.Series(np.random.normal(100, 2, size=100).cumsum())
    p2 = pd.Series(np.random.normal(100, 2, size=100).cumsum())
    
    df1 = pd.DataFrame({'close': p1}, index=dates)
    df2 = pd.DataFrame({'close': p2}, index=dates)
    
    ca = CorrelationAnalyzer()
    corr = ca.calculate_correlation(df1, df2).iloc[-1]
    print(f"Correlation: {corr:.2f}")
    print(ca.interpret_logic(corr))
