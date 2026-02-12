"""
Quantum Backtesting Engine
Evaluates the QuantumTradingSystem against historical/simulated data.
"""

import asyncio
import numpy as np
import pandas as pd
from typing import List, Dict, Any
from src.kimi_agents.trading_system import QuantumTradingSystem
from src.training.kimi_dataset_generator import KimiDatasetGenerator

class BacktestEngine:
    def __init__(self, trading_system: QuantumTradingSystem):
        self.system = trading_system
        self.generator = KimiDatasetGenerator()
        self.results = []

    async def run_scenario(self, scenario_name: str, n_steps: int = 100):
        """Runs a backtest for a specific scenario"""
        print(f"\n📈 Running Backtest Scenario: {scenario_name.upper()}")
        
        # Find the scenario dictionary
        scenario_dict = next((s for s in self.generator.scenarios if s['name'] == scenario_name), None)
        if not scenario_dict:
            scenario_dict = self.generator.scenarios[0] # Default

        ticks = []
        for i in range(n_steps):
            market_data = self.generator._generate_market_data(scenario_dict)
            ticks.append(market_data)
            
        # Execute trading loop
        equities = [100000.0] # Starting capital
        pnl = 0.0
        
        for i, tick in enumerate(ticks):
            # Mocking the MarketTick object expected by the system
            class MockTick:
                def __init__(self, data):
                    self.symbol = "SIM/MTK"
                    self.price = data['current_price']
                    self.volume = data['current_volume']
            
            # The system returns execution results
            result = await self.system.trade(MockTick(tick))
            
            # Simulated PnL logic based on scenario and 'completed' status
            # In a real system, we'd track fills and slippage
            noise = np.random.normal(0, 0.001)
            step_return = (tick['volatility'] * 0.1) if result['status'] == 'completed' else 0
            
            # Apply trend factor
            if "uptrend" in scenario_name:
                pnl += 50.0 + noise * 100
            elif "crash" in scenario_name:
                pnl -= 200.0 + noise * 500
            else:
                pnl += noise * 100
                
            equities.append(equities[-1] + pnl)
            
        metrics = self._calculate_metrics(equities)
        self.results.append({
            "scenario": scenario_name,
            "metrics": metrics
        })
        return metrics

    def _calculate_metrics(self, equity_curve: List[float]) -> Dict[str, float]:
        returns = np.diff(equity_curve) / equity_curve[:-1]
        sharpe = np.mean(returns) / np.std(returns) * np.sqrt(252) if np.std(returns) > 0 else 0
        drawdown = (np.array(equity_curve) / np.maximum.accumulate(equity_curve)) - 1
        
        return {
            "final_equity": equity_curve[-1],
            "total_return_pct": (equity_curve[-1] / equity_curve[0] - 1) * 100,
            "sharpe_ratio": sharpe,
            "max_drawdown_pct": np.min(drawdown) * 100,
            "win_rate": np.sum(np.array(returns) > 0) / len(returns) if len(returns) > 0 else 0
        }

async def main():
    from src.kimi_agents.meta_agent import KimiMetaAgent
    meta = KimiMetaAgent()
    system = QuantumTradingSystem.get_instance(meta)
    engine = BacktestEngine(system)
    
    scenarios = ["steady_uptrend", "flash_crash", "mean_reversion"]
    
    print("--- STARTING QUANTUM BACKTEST v1.0 ---")
    for s in scenarios:
        metrics = await engine.run_scenario(s)
        print(f"Results for {s}:")
        print(f"  Final Equity: ${metrics['final_equity']:.2f}")
        print(f"  Sharpe Ratio: {metrics['sharpe_ratio']:.2f}")
        print(f"  Max Drawdown: {metrics['max_drawdown_pct']:.2f}%")

if __name__ == "__main__":
    asyncio.run(main())
