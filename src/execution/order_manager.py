"""
Production Order Management System (OMS)
Tracks open orders, portfolio balance, and enforces risk limits.
"""

import asyncio
import time
from typing import Dict, Any, List
from src.market.ccxt_adapter import CCXTAdapter

class OrderManager:
    def __init__(self, adapter: CCXTAdapter):
        self.adapter = adapter
        self.open_orders = {}
        self.portfolio = {'USDT': 100000.0} # Starting base
        self.performance_log = []
        
        # Risk Limits
        self.max_position_size = 0.1 # 10% of portfolio
        self.max_drawdown = 0.05     # 5% hard stop
        self.starting_balance = 100000.0

    async def submit_trade(self, signal: Dict[str, Any]):
        """
        Process a trading signal from the AI core.
        Enforces risk limits before submitting to exchange.
        """
        symbol = signal.get('symbol', 'BTC/USDT')
        side = signal.get('direction').lower() # 'long' -> 'buy', 'short' -> 'sell'
        confidence = signal.get('confidence', 0)
        price = signal.get('entry_price')
        
        # 1. Risk Check: Position Sizing
        usdt_balance = self.portfolio.get('USDT', 0)
        if direction := 'buy' if side == 'long' else 'sell' if side == 'short' else None:
            
            # Dynamic position sizing based on confidence
            trade_amount_usdt = usdt_balance * self.max_position_size * confidence
            amount = trade_amount_usdt / price if price else 0
            
            if amount <= 0:
                print(f"⚠️ Invalid trade amount: {amount}")
                return
                
            # 2. Risk Check: Global Drawdown
            current_drawdown = (self.starting_balance - self.get_total_equity()) / self.starting_balance
            if current_drawdown > self.max_drawdown:
                print("🛑 CRITICAL: Max Drawdown Hit. Kill Switch Active.")
                return {'status': 'kill_switch_active'}

            print(f"📡 OMS: Submitting {direction.upper()} order for {amount:.4f} {symbol}")
            
            # 3. Submit to Adapter or Local Sim
            if self.adapter:
                order_result = await self.adapter.create_order(symbol, 'market', direction, amount)
                order_id = order_result.get('id', str(time.time()))
                status = order_result.get('status', 'submitted')
            else:
                # Standalone simulation mode
                order_id = f"LOCAL-SIM-{int(time.time())}"
                order_result = {'status': 'completed', 'id': order_id, 'simulated': True}
                status = 'completed'
            
            # 4. Track Order
            self.open_orders[order_id] = {
                'symbol': symbol,
                'amount': amount,
                'side': direction,
                'status': status,
                'timestamp': time.time()
            }
            
            return order_result

    def get_total_equity(self):
        """Calculates current total equity in USDT"""
        # Simplification: assuming no open positions for balance calculation
        return self.portfolio.get('USDT', 0)

    async def update_balances(self):
        """Syncs with real exchange balance"""
        if self.adapter.api_key:
            try:
                balances = await self.adapter.exchange.fetch_balance()
                self.portfolio = {k: v['total'] for k, v in balances.items() if v['total'] > 0}
            except Exception as e:
                print(f"Error syncing balances: {e}")

async def test_oms():
    print("🧪 Testing Order Management System...")
    adapter = CCXTAdapter('binance')
    oms = OrderManager(adapter)
    
    # Mock AI Signal
    signal = {
        'symbol': 'BTC/USDT',
        'direction': 'LONG',
        'confidence': 0.85,
        'entry_price': 95000.0
    }
    
    result = await oms.submit_trade(signal)
    print(f"OMS Result: {result.get('status')}")
    
    await adapter.close()

if __name__ == "__main__":
    asyncio.run(test_oms())
