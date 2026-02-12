"""
CCXT Adapter for Real-Market Connectivity
Handles authentication, market data streaming, and order execution.
"""

import ccxt.async_support as ccxt
import asyncio
import os
from typing import Dict, Any, List

class CCXTAdapter:
    def __init__(self, exchange_id: str = 'binance', config: Dict = None):
        """
        Initialize the exchange adapter.
        Uses environment variables for API keys.
        """
        self.exchange_id = exchange_id
        self.config = config or {}
        
        # Load credentials from environment
        self.api_key = os.getenv(f"{exchange_id.upper()}_API_KEY")
        self.secret = os.getenv(f"{exchange_id.upper()}_SECRET")
        
        # Initialize exchange
        exchange_class = getattr(ccxt, exchange_id)
        self.exchange = exchange_class({
            'apiKey': self.api_key,
            'secret': self.secret,
            'enableRateLimit': True,
            'options': {'defaultType': 'spot'}
        })
        
    async def get_ticker(self, symbol: str) -> Dict[str, Any]:
        """Fetch real-time ticker data"""
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            return {
                'symbol': symbol,
                'price': ticker['last'],
                'volume': ticker['baseVolume'],
                'timestamp': ticker['timestamp']
            }
        except Exception as e:
            print(f"Error fetching ticker: {e}")
            return {}

    async def create_order(self, symbol: str, type: str, side: str, amount: float, price: float = None) -> Dict[str, Any]:
        """Place an order on the exchange"""
        if not self.api_key:
            print("⚠️ API Key not found. Simulated execution only.")
            return {'status': 'simulated', 'id': 'MOCK-123'}

        try:
            order = await self.exchange.create_order(symbol, type, side, amount, price)
            return order
        except Exception as e:
            print(f"Error creating order: {e}")
            return {'error': str(e)}

    async def close(self):
        """Properly close the exchange session"""
        await self.exchange.close()

async def test_adapter():
    # Note: This will use public API as no keys are provided
    print(f"🧪 Testing CCXT Adapter for 'binance'...")
    adapter = CCXTAdapter('binance')
    
    ticker = await adapter.get_ticker('BTC/USDT')
    print(f"Current BTC/USDT Price: ${ticker.get('price')}")
    
    await adapter.close()

if __name__ == "__main__":
    # To run this, CCXT must be installed: pip install ccxt
    asyncio.run(test_adapter())
