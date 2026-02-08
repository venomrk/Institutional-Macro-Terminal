import pandas as pd
import numpy as np
from scipy.stats import norm

class AdvancedAnalyzer:
    """Provides professional-grade quant metrics."""

    def calculate_volatility(self, df: pd.DataFrame, window: int = 21) -> float:
        """Calculates annualized realized volatility."""
        if df.empty or 'close' not in df.columns:
            return 0.0
        
        # Log returns
        returns = np.log(df['close'] / df['close'].shift(1))
        # Annualized standard deviation of log returns
        # 252 trading days in a year
        vol = returns.rolling(window=window).std() * np.sqrt(252)
        return vol.iloc[-1] if not vol.empty else 0.0

    def calculate_zscore(self, df: pd.DataFrame, window: int = 20) -> float:
        """Calculates price Z-score relative to its moving average."""
        if df.empty or 'close' not in df.columns:
            return 0.0
        
        ma = df['close'].rolling(window=window).mean()
        std = df['close'].rolling(window=window).std()
        
        zscore = (df['close'] - ma) / std
        return zscore.iloc[-1] if not zscore.empty else 0.0

    def calculate_beta(self, asset_df: pd.DataFrame, market_df: pd.DataFrame, window: int = 60) -> float:
        """
        Calculates Beta of the asset relative to the market.
        Market defaults to SPY for stocks or BTC for crypto in logic.
        """
        if asset_df.empty or market_df.empty:
            return 1.0 # Default to neutral
            
        common_idx = asset_df.index.intersection(market_df.index)
        asset_ret = asset_df.loc[common_idx, 'close'].pct_change().dropna()
        market_ret = market_df.loc[common_idx, 'close'].pct_change().dropna()
        
        if len(asset_ret) < 2:
            return 1.0
            
        # Variance of market returns
        market_var = market_ret.rolling(window=window).var()
        # Covariance of asset and market
        covariance = asset_ret.rolling(window=window).cov(market_ret)
        
        beta = covariance / market_var
        return beta.iloc[-1] if not beta.empty else 1.0

    def calculate_hurst(self, df: pd.DataFrame, lags: int = 20) -> float:
        """
        Calculates Hurst Exponent to determine market regime:
        H < 0.5: Mean Reverting
        H = 0.5: Random Walk
        H > 0.5: Trending / Persistent
        """
        if len(df) < lags * 2: return 0.5
        
        lags_range = range(2, lags)
        tau = [np.sqrt(np.std(np.subtract(df['close'].values[lag:], df['close'].values[:-lag]))) for lag in lags_range]
        
        # Linear regression on log-log scale
        poly = np.polyfit(np.log(lags_range), np.log(tau), 1)
        return poly[0] * 2.0

    def calculate_var(self, df: pd.DataFrame, confidence: float = 0.95) -> float:
        """Calculates historical Value at Risk (VaR)."""
        if df.empty: return 0.0
        returns = df['close'].pct_change().dropna()
        if returns.empty: return 0.0
        
        return np.percentile(returns, (1 - confidence) * 100)

    def calculate_cvar(self, df: pd.DataFrame, confidence: float = 0.95) -> float:
        """Calculates Conditional Value at Risk (Expected Shortfall)."""
        if df.empty: return 0.0
        returns = df['close'].pct_change().dropna()
        if returns.empty: return 0.0
        
        var = self.calculate_var(df, confidence)
        tail_returns = returns[returns <= var]
        return tail_returns.mean() if not tail_returns.empty else var

    def calculate_sharpe(self, df: pd.DataFrame, risk_free_rate: float = 0.04) -> float:
        """Calculates annualized Sharpe Ratio."""
        if df.empty: return 0.0
        returns = df['close'].pct_change().dropna()
        if len(returns) < 2: return 0.0
        
        excess_returns = returns - (risk_free_rate / 252)
        return np.sqrt(252) * excess_returns.mean() / returns.std()

    def calculate_calmar(self, df: pd.DataFrame) -> float:
        """Calculates Calmar Ratio (Annual Return / Max Drawdown)."""
        if df.empty: return 0.0
        
        # Total Return (approximate)
        total_ret = (df['close'].iloc[-1] / df['close'].iloc[0]) - 1
        
        # Max Drawdown
        cum_max = df['close'].cummax()
        drawdown = (df['close'] - cum_max) / cum_max
        max_dd = abs(drawdown.min())
        
        if max_dd == 0: return 0.0
        return total_ret / max_dd

if __name__ == "__main__":
    # Test logic
    dates = pd.date_range(start='2023-01-01', periods=100)
    prices = pd.Series(np.random.normal(100, 2, size=100).cumsum())
    market_prices = pd.Series(np.random.normal(100, 1.5, size=100).cumsum())
    
    df = pd.DataFrame({'close': prices}, index=dates)
    m_df = pd.DataFrame({'close': market_prices}, index=dates)
    
    aa = AdvancedAnalyzer()
    print(f"Volatility: {aa.calculate_volatility(df):.2%}")
    print(f"Z-Score: {aa.calculate_zscore(df):.2f}")
    print(f"Beta: {aa.calculate_beta(df, m_df):.2f}")
