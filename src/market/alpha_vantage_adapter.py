"""
Alpha Vantage Adapter for Paper Trading
Provides real-time stock and crypto data via Alpha Vantage API.
"""

import aiohttp
import asyncio
import os
from typing import Dict, Any

class AlphaVantageAdapter:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("ALPHA_VANTAGE_API_KEY", "demo")
        self.base_url = "https://www.alphavantage.co/query"

    async def get_quote(self, symbol: str) -> Dict[str, Any]:
        """Fetch real-time quote for a symbol (Stocks or Crypto)"""
        params = {
            "function": "GLOBAL_QUOTE",
            "symbol": symbol,
            "apikey": self.api_key
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    quote = data.get("Global Quote", {})
                    if not quote:
                        # Try crypto if global quote fails
                        return await self.get_crypto_quote(symbol)
                        
                    return {
                        "symbol": symbol,
                        "price": float(quote.get("05. price", 0)),
                        "volume": float(quote.get("06. volume", 0)),
                        "timestamp": quote.get("07. latest trading day")
                    }
                return {}

    async def get_crypto_quote(self, symbol: str) -> Dict[str, Any]:
        """Specific handler for crypto symbols (e.g., BTCUSD)"""
        params = {
            "function": "CRYPTO_INTRADAY",
            "symbol": symbol.replace("/", ""),
            "market": "USD",
            "interval": "1min",
            "apikey": self.api_key
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    time_series = data.get("Time Series Crypto (1min)", {})
                    if not time_series:
                        print(f"Alpha Vantage Error: {data}")
                        return {}
                    
                    # Get latest bar
                    latest_time = sorted(time_series.keys())[-1]
                    latest_bar = time_series[latest_time]
                    
                    return {
                        "symbol": symbol,
                        "price": float(latest_bar.get("4. close", 0)),
                        "volume": float(latest_bar.get("5. volume", 0)),
                        "timestamp": latest_time
                    }
                return {}

async def test_alpha():
    print("🧪 Testing Alpha Vantage Adapter...")
    adapter = AlphaVantageAdapter() # Uses demo key
    data = await adapter.get_quote("IBM") # IBM is the standard demo symbol
    print(f"IBM Data: {data}")

if __name__ == "__main__":
    asyncio.run(test_alpha())
