"""
WebSocket Streamer for Real-Time L2 Market Data
Uses CCXT Pro (or standard CCXT async) to stream live prices.
"""

import ccxt.async_support as ccxt
import asyncio
from typing import Callable, Any

class WebSocketStreamer:
    def __init__(self, exchange_id: str = 'binance'):
        self.exchange_id = exchange_id
        exchange_class = getattr(ccxt, exchange_id)
        self.exchange = exchange_class({
            'enableRateLimit': True,
        })
        self.is_streaming = False

    async def stream_ticker(self, symbol: str, callback: Callable[[Any], Any]):
        """
        Simulated WebSocket stream using polling (for standard CCXT compatibility)
        In a real CCXT Pro setup, this would use self.exchange.watch_ticker(symbol)
        """
        self.is_streaming = True
        print(f"📡 Starting Live Stream for {symbol} on {self.exchange_id}...")
        
        while self.is_streaming:
            try:
                ticker = await self.exchange.fetch_ticker(symbol)
                # Pass data to the callback (AI System)
                await callback(ticker)
                
                # High-frequency polling (simulating WS)
                await asyncio.sleep(1) 
            except Exception as e:
                print(f"Streaming error: {e}")
                await asyncio.sleep(5)

    def stop(self):
        self.is_streaming = False

async def example_callback(ticker):
    print(f"🔥 Live Update | {ticker['symbol']} price: ${ticker['last']}")

async def main():
    streamer = WebSocketStreamer('binance')
    try:
        # Run for 10 seconds as a test
        await asyncio.wait_for(streamer.stream_ticker('BTC/USDT', example_callback), timeout=10)
    except asyncio.TimeoutError:
        print("Stopping stream test...")
    finally:
        streamer.stop()
        await streamer.exchange.close()

if __name__ == "__main__":
    asyncio.run(main())
