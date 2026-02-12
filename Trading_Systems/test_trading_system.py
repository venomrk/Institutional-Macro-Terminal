"""
Integration Test Script
Simulates a live market feed for the Quantum Trading System
"""

import asyncio
from dataclasses import dataclass
from src.kimi_agents.meta_agent import KimiMetaAgent
from src.kimi_agents.trading_system import QuantumTradingSystem

@dataclass
class MarketTick:
    symbol: str
    price: float
    volume: float

async def test_live_trading():
    """Run a simulated trading session"""
    print("🚀 Initializing Kimi Meta-Agent & Integration Test...")
    
    # Setup the meta-agent (the construction logic)
    meta = KimiMetaAgent()
    
    # Initialize the trading system
    system = QuantumTradingSystem.get_instance(meta)
    
    # Mock some market data ticks
    ticks = [
        MarketTick(symbol="BTC/USDT", price=95000.50, volume=1.2),
        MarketTick(symbol="ETH/USDT", price=2500.75, volume=15.0),
        MarketTick(symbol="GOLD/XAU", price=2050.20, volume=100.0)
    ]
    
    print("\nStarting live trading test loop...\n")
    
    for tick in ticks:
        result = await system.trade(tick)
        print(f"✅ Trade Result for {tick.symbol}: {result['status']}")
        print(f"   Throughput: {result.get('throughput')}")
        print(f"   Latency: {result.get('target_latency')}")

    print("\n✨ Integration Test Complete!")

if __name__ == "__main__":
    asyncio.run(test_live_trading())
