from abc import ABC, abstractmethod
import pandas as pd

class BaseStrategy(ABC):
    """Abstract base class for trading strategies."""
    
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        """
        Returns a series of signals: 1 (Long), -1 (Short), 0 (Neutral).
        """
        pass

class MeanReversionStrategy(BaseStrategy):
    """
    Strategy: Buy when price is significantly below its mean (Z-Score < -2)
    Sell when price is significantly above its mean (Z-Score > 2)
    """
    
    def __init__(self, window: int = 20, entry_z: float = 2.0):
        self.window = window
        self.entry_z = entry_z

    def generate_signals(self, df: pd.DataFrame) -> pd.Series:
        if df.empty or 'close' not in df.columns:
            return pd.Series()
            
        ma = df['close'].rolling(window=self.window).mean()
        std = df['close'].rolling(window=self.window).std()
        zscore = (df['close'] - ma) / std
        
        signals = pd.Series(0, index=df.index)
        signals[zscore < -self.entry_z] = 1   # Oversold -> Buy
        signals[zscore > self.entry_z] = -1   # Overbought -> Sell
        
        return signals
