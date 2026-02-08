import yfinance as yf
import ccxt
import pandas as pd
from typing import Optional, Dict, Any

class StockFetcher:
    """Fetches stock data using yfinance."""
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get the current price for a stock symbol."""
        try:
            ticker = yf.Ticker(symbol)
            # fast_info is often faster/more reliable for current price
            return ticker.fast_info.last_price
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None

    def get_historical_data(self, symbol: str, period: str = "1mo", interval: str = "1d") -> pd.DataFrame:
        """Get historical OHLCV data."""
        try:
            ticker = yf.Ticker(symbol)
            history = ticker.history(period=period, interval=interval)
            # Normalize column names to lowercase
            history.columns = [c.lower() for c in history.columns]
            return history
        except Exception as e:
            print(f"Error fetching history for {symbol}: {e}")
            return pd.DataFrame()

class CryptoFetcher:
    """Fetches crypto data using ccxt."""
    
    def __init__(self, exchange_id: str = 'binance'):
        self.exchange = getattr(ccxt, exchange_id)()
    
    def get_current_price(self, symbol: str) -> Optional[float]:
        """Get current price for a crypto symbol (e.g., 'BTC/USDT')."""
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return ticker['last']
        except Exception as e:
            print(f"Error fetching price for {symbol}: {e}")
            return None

    def get_historical_data(self, symbol: str, timeframe: str = '1d', limit: int = 30, period: str = None, interval: str = None) -> pd.DataFrame:
        """Get historical OHLCV data. Maps 'period' to 'limit' if provided for compatibility."""
        try:
            # Simple mapping for backtest compatibility
            if period == '1y':
                limit = 365
            if interval:
                timeframe = interval
                
            ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            return df
        except Exception as e:
            print(f"Error fetching history for {symbol}: {e}")
            return pd.DataFrame()

if __name__ == "__main__":
    # verification
    sf = StockFetcher()
    print(f"AAPL Price: {sf.get_current_price('AAPL')}")
    
    cf = CryptoFetcher()
    print(f"BTC/USDT Price: {cf.get_current_price('BTC/USDT')}")
