"""
Production Paper Trader
Ties together the Live Stream, AI Quantum Core, and Order Manager.
"""

import asyncio
from src.market.alpha_vantage_streamer import AlphaVantageStreamer
from src.market.alpha_vantage_adapter import AlphaVantageAdapter
from src.execution.order_manager import OrderManager
from src.kimi_agents.trading_system import QuantumTradingSystem
from src.kimi_agents.meta_agent import KimiMetaAgent

from agentlightning import LightningStoreClient, OtelTracer, emit_reward

class PaperTrader:
    def __init__(self, symbol: str):
        self.symbol = symbol
        self.meta = KimiMetaAgent()
        self.quantum_ai = QuantumTradingSystem.get_instance(self.meta)
        
        # Alpha Vantage Infrastructure
        self.adapter = AlphaVantageAdapter()
        self.oms = OrderManager(None) # OrderManager no longer needs CCXT for local paper trading
        self.streamer = AlphaVantageStreamer()
        
        # Agent-Lightning Hub
        try:
            self.store = LightningStoreClient("http://localhost:45993")
            self.tracer = OtelTracer()
            print("Successfully connected to Lightning Store at http://localhost:45993")
        except Exception as e:
            print(f"Failed to connect to Lightning Store: {e}. Running without optimization.")
            self.store = None
            self.tracer = None

    async def on_market_update(self, tick):
        """Callback for live market data from Alpha Vantage"""
        print(f"\n[ALPHA-LIVE] Received update for {tick['symbol']}")
        
        # 1. Prepare data for AI
        class LiveTick:
            def __init__(self, t):
                self.symbol = t['symbol']
                self.price = t['price']
                self.volume = t['volume']
        
        # 2. Run Quantum AI Inference with Trace Context
        if self.store and self.tracer:
            # Start a rollout for this update
            rollout = await self.store.start_rollout(input={"symbol": self.symbol, "tick": tick})
            async with self.tracer.trace_context(
                f"trade-{self.symbol}", 
                store=self.store, 
                rollout_id=rollout.rollout_id, 
                attempt_id=rollout.attempt.attempt_id
            ):
                with self.tracer.start_as_current_span("ai-inference"):
                    execution_plan = await self.quantum_ai.trade(LiveTick(tick))
                
                # 3. If AI decides to trade, submit to OMS (Simulated) and emit reward
                if execution_plan.get('status') == 'completed':
                    signal = {
                        'symbol': self.symbol,
                        'direction': 'LONG',
                        'confidence': 0.85,
                        'entry_price': tick['price']
                    }
                    await self.oms.submit_trade(signal)
                    # Emit a positive reward for completed execution plan
                    emit_reward(1.0, attributes={"event": "trade_completed"})
                else:
                    # Optional: emit neutral or negative reward if trade didn't trigger
                    emit_reward(0.0, attributes={"event": "no_trade"})
        else:
            # Fallback if Agent-Lightning is not available
            execution_plan = await self.quantum_ai.trade(LiveTick(tick))
            if execution_plan.get('status') == 'completed':
                signal = {
                    'symbol': self.symbol,
                    'direction': 'LONG',
                    'confidence': 0.85,
                    'entry_price': tick['price']
                }
                await self.oms.submit_trade(signal)

    async def start(self):
        print(f"🚀 Launching Production Paper Trader for {self.symbol}...")
        try:
            await self.streamer.stream(self.symbol, self.on_market_update)
        except KeyboardInterrupt:
            print("Shutting down...")
        finally:
            self.streamer.stop()

if __name__ == "__main__":
    trader = PaperTrader('BTC/USDT')
    asyncio.run(trader.start())
