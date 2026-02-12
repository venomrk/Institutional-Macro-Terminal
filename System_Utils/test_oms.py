"""
OMS Root Test Script
Verifies OrderManager functionality from the root directory.
"""

import asyncio
from src.market.ccxt_adapter import CCXTAdapter
from src.execution.order_manager import OrderManager

async def test_oms_live():
    print("🚀 Running OMS Root Integration Test...")
    
    # Initialize components
    adapter = CCXTAdapter('binance')
    oms = OrderManager(adapter)
    
    # Simulated AI Signal for a real-market scenario
    signal = {
        'symbol': 'BTC/USDT',
        'direction': 'LONG',
        'confidence': 0.92,
        'entry_price': 98000.0,
        'reason': 'Quantum coherence break detected'
    }
    
    print(f"\nProcessing signal: {signal['reason']}")
    result = await oms.submit_trade(signal)
    
    print(f"\n✅ OMS Submission Status: {result.get('status')}")
    print(f"   Order ID: {result.get('id')}")
    
    await adapter.close()
    print("\n✨ Test Complete.")

if __name__ == "__main__":
    asyncio.run(test_oms_live())
