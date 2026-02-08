import pandas as pd
import numpy as np

class TechnicalAnalyzer:
    """Adds technical indicators to the dataframe using pure pandas."""
    
    def add_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Adds RSI, MACD, SMA, and Bollinger Bands.
        Expects a DataFrame with a 'close' column.
        """
        if df.empty or 'close' not in df.columns:
            return df
        
        close = df['close']
        
        # --- SMA ---
        df['SMA_50'] = close.rolling(window=50).mean()
        df['SMA_200'] = close.rolling(window=200).mean()
        
        # --- RSI (14) ---
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        # use exponential moving average for RSI typically, but simple is okay for now
        # Better RSI calculation:
        gain = delta.clip(lower=0)
        loss = -1 * delta.clip(upper=0)
        ma_gain = gain.ewm(com=13, adjust=False).mean()
        ma_loss = loss.ewm(com=13, adjust=False).mean()
        rs = ma_gain / ma_loss
        df['RSI_14'] = 100 - (100 / (1 + rs))
        
        # --- MACD (12, 26, 9) ---
        exp1 = close.ewm(span=12, adjust=False).mean()
        exp2 = close.ewm(span=26, adjust=False).mean()
        df['MACD'] = exp1 - exp2
        df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
        df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
        
        # --- Bollinger Bands (20, 2) ---
        df['BB_Middle'] = close.rolling(window=20).mean()
        df['BB_Std'] = close.rolling(window=20).std()
        df['BB_Upper'] = df['BB_Middle'] + (2 * df['BB_Std'])
        df['BB_Lower'] = df['BB_Middle'] - (2 * df['BB_Std'])
        
        return df

    def get_latest_metrics(self, df: pd.DataFrame) -> dict:
        """Returns the latest indicator values as a dictionary."""
        if df.empty:
            return {}
        
        latest = df.iloc[-1]
        
        def val(key):
            v = latest.get(key)
            return float(v) if pd.notnull(v) else None

        return {
            'price': val('close'),
            'rsi': val('RSI_14'),
            'macd': val('MACD'),
            'macd_signal': val('MACD_Signal'),
            'macd_hist': val('MACD_Hist'),
            'sma_50': val('SMA_50'),
            'sma_200': val('SMA_200'),
            'bb_upper': val('BB_Upper'),
            'bb_lower': val('BB_Lower')
        }

if __name__ == "__main__":
    # Test
    dates = pd.date_range(start='2023-01-01', periods=100)
    prices = pd.Series(np.random.normal(100, 2, size=100).cumsum())
    df = pd.DataFrame({'close': prices}, index=dates)
    
    analyzer = TechnicalAnalyzer()
    df = analyzer.add_indicators(df)
    print(df.tail())
    print(analyzer.get_latest_metrics(df))
