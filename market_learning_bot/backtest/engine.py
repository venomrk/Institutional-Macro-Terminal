import pandas as pd
import numpy as np

class BacktestEngine:
    """Simulates trading based on signals."""
    
    def __init__(self, initial_capital: float = 10000.0):
        self.initial_capital = initial_capital

    def run(self, df: pd.DataFrame, signals: pd.Series) -> pd.DataFrame:
        """
        Runs backtest. Signals: 1 (Long), -1 (Short), 0 (Neutral).
        Returns results dataframe with equity and drawdowns.
        """
        if df.empty or signals.empty:
            return pd.DataFrame()

        results = df.copy()
        results['signal'] = signals
        
        # Simple backtest logic:
        # Calculate daily returns
        results['returns'] = results['close'].pct_change()
        
        # Strategy returns: shift signal by 1 because we enter at the NEXT candle's open
        # (Assuming we calculate signal at close and execute at next open)
        results['strat_returns'] = results['signal'].shift(1) * results['returns']
        
        # Calculate equity curve
        results['equity'] = (1 + results['strat_returns'].fillna(0)).cumprod() * self.initial_capital
        
        # Calculate Drawdown
        results['peak'] = results['equity'].cummax()
        results['drawdown'] = (results['equity'] - results['peak']) / results['peak']
        
        return results

if __name__ == "__main__":
    # Test
    dates = pd.date_range(start='2023-01-01', periods=100)
    prices = pd.Series(np.random.normal(100, 2, size=100).cumsum())
    df = pd.DataFrame({'close': prices}, index=dates)
    
    # Dummy signals
    signals = pd.Series(np.random.choice([1, -1, 0], size=100), index=dates)
    
    engine = BacktestEngine()
    res = engine.run(df, signals)
    print(res[['close', 'signal', 'equity', 'drawdown']].tail())
