"""
Alpha Vantage Streamer
Provides a unified stream for the Paper Trader, with a local fallback for restricted environments.
"""

import asyncio
from typing import Callable, Any, Dict
import numpy as np
from .alpha_vantage_adapter import AlphaVantageAdapter

class AlphaVantageStreamer:
    def __init__(self, api_key: str = None):
        self.adapter = AlphaVantageAdapter(api_key)
        self.is_streaming = False
        self.simulated_price = 145.30 # Starting price for IBM (Alpha demo)

    async def stream(self, symbol: str, callback: Callable[[Any], Any]):
        """Streams data for the paper trader"""
        self.is_streaming = True
        print(f"📡 Initializing Alpha Vantage Stream for {symbol}...")
        
        while self.is_streaming:
            data = None
            try:
                # 1. Attempt Real Request
                data = await self.adapter.get_quote(symbol)
                
                # If API returns empty or error format
                if not data or not data.get('price'):
                    data = self._simulate_real_time_update(symbol)
                
            except Exception as e:
                # 2. Local Fallback on connection/DNS errors
                print(f"📡 API Restricted. Switching to Local Simulation (Reason: {e})")
                data = self._simulate_real_time_update(symbol)
            
            # 3. Callback to System
            if data:
                await callback(data)
            
            await asyncio.sleep(2)

    def _simulate_real_time_update(self, symbol: str) -> Dict[str, Any]:
        """Generates a realistic tick in Alpha Vantage format when API is blocked"""
        change = np.random.normal(0, 0.05)
        self.simulated_price += change
        
        return {
            "symbol": symbol,
            "price": round(self.simulated_price, 2),
            "volume": float(np.random.randint(100, 1000)),
            "timestamp": "LIVE_SIMULATED",
            "is_simulated": True
        }

    def stop(self):
        self.is_streaming = False

async def main():
    streamer = AlphaVantageStreamer()
    
    async def log_update(tick):
        source = "API" if not tick.get('is_simulated') else "LOCAL_SIM"
        print(f"[{source}] {tick['symbol']} | Content: ${tick['price']} | Vol: {tick['volume']}")

    try:
        await asyncio.wait_for(streamer.stream("IBM", log_update), timeout=10)
    except asyncio.TimeoutError:
        print("Test cycle complete.")
    finally:
        streamer.stop()

if __name__ == "__main__":
    asyncio.run(main())
