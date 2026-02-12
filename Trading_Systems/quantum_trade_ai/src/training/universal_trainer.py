"""
Universal Training Data Generator
Creates comprehensive training datasets for any market, any timeframe
"""

import json
import numpy as np
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
import asyncio
import os


class UniversalTrainingGenerator:
    """
    Generates massive, diverse training datasets covering:
    - All market regimes
    - All asset classes  
    - Multiple timeframes
    - Various reasoning patterns
    """
    
    def __init__(self):
        self.scenarios: List[Dict] = []
        self._build_scenario_library()
        
    def _build_scenario_library(self):
        """Build library of market scenarios"""
        self.scenarios = [
            # Trending scenarios
            {'name': 'strong_uptrend', 'trend': 0.001, 'volatility': 0.01, 'volume': 2.0},
            {'name': 'strong_downtrend', 'trend': -0.001, 'volatility': 0.01, 'volume': 2.0},
            {'name': 'weak_uptrend', 'trend': 0.0003, 'volatility': 0.005, 'volume': 1.0},
            {'name': 'weak_downtrend', 'trend': -0.0003, 'volatility': 0.005, 'volume': 1.0},
            
            # Ranging scenarios
            {'name': 'tight_range', 'trend': 0, 'volatility': 0.003, 'volume': 0.8},
            {'name': 'wide_range', 'trend': 0, 'volatility': 0.02, 'volume': 1.2},
            {'name': 'accumulation', 'trend': 0, 'volatility': 0.008, 'volume': 1.5, 'pattern': 'wyckoff_ac'},
            {'name': 'distribution', 'trend': 0, 'volatility': 0.008, 'volume': 1.5, 'pattern': 'wyckoff_dist'},
            
            # Volatile scenarios
            {'name': 'high_volatility_breakout', 'trend': 0.002, 'volatility': 0.05, 'volume': 5.0},
            {'name': 'flash_crash', 'trend': -0.01, 'volatility': 0.1, 'volume': 10.0, 'liquidity': 0.1},
            {'name': 'short_squeeze', 'trend': 0.005, 'volatility': 0.08, 'volume': 8.0, 'funding': 0.01},
            {'name': 'long_squeeze', 'trend': -0.005, 'volatility': 0.08, 'volume': 8.0, 'funding': -0.01},
            
            # Manipulation scenarios
            {'name': 'stop_hunt', 'trend': 0, 'volatility': 0.015, 'volume': 3.0, 'pattern': 'liquidity_grab'},
            {'name': 'spoofing', 'trend': 0, 'volatility': 0.01, 'volume': 4.0, 'order_book': 'fake_walls'},
            {'name': 'wash_trading', 'trend': 0.0001, 'volatility': 0.002, 'volume': 0.5, 'pattern': 'circular'},
            {'name': 'pump_and_dump', 'trend': 0.003, 'volatility': 0.04, 'volume': 15.0, 'pattern': 'pump'},
            
            # Cross-market scenarios
            {'name': 'correlation_breakdown', 'trend': 0.001, 'volatility': 0.02, 'correlation': -0.8},
            {'name': 'contango_flip', 'trend': -0.0005, 'volatility': 0.015, 'futures': 'backwardation'},
            {'name': 'funding_arb', 'trend': 0, 'volatility': 0.005, 'funding': 0.02},
            
            # News/Event scenarios
            {'name': 'scheduled_event', 'trend': 0.0015, 'volatility': 0.03, 'volume': 6.0, 'event': 'fomc'},
            {'name': 'black_swan', 'trend': -0.02, 'volatility': 0.15, 'volume': 20.0, 'event': 'unexpected'},
        ]
    
    def generate_complete_dataset(self,
                                  n_examples: int = 100000,
                                  output_file: str = "universal_trading_data.jsonl") -> str:
        """
        Generate comprehensive training dataset.
        """
        examples = []
        
        print(f"🔄 Generating {n_examples:,} training examples...")
        print("=" * 60)
        
        for i in range(n_examples):
            # Select random scenario
            scenario = self.scenarios[i % len(self.scenarios)]
            
            # Generate market data
            market_data = self._generate_market_data(scenario)
            
            # Generate reasoning chains
            reasoning = self._generate_reasoning_chain(scenario, market_data)
            
            # Generate quantum state description
            quantum_desc = self._generate_quantum_description(market_data)
            
            # Create training example
            example = self._build_training_example(
                scenario, market_data, reasoning, quantum_desc, i
            )
            
            examples.append(example)
            
            if (i + 1) % 10000 == 0:
                print(f"  ✓ Generated {i + 1:,} examples...")
        
        # Save to file
        with open(output_file, 'w', encoding='utf-8') as f:
            for ex in examples:
                f.write(json.dumps(ex, ensure_ascii=False) + '\n')
        
        print("=" * 60)
        print(f"✅ Dataset saved to: {output_file}")
        print(f"📊 Total examples: {len(examples):,}")
        print(f"📁 File size: {os.path.getsize(output_file) / 1024 / 1024:.2f} MB")
        
        return output_file
    
    def _generate_market_data(self, scenario: Dict) -> Dict:
        """Generate realistic market data for scenario"""
        n_bars = 100
        
        # Price generation with trend and noise
        returns = np.random.normal(
            scenario.get('trend', 0),
            scenario.get('volatility', 0.01),
            n_bars
        )
        
        # Add volume spikes
        volumes = np.random.lognormal(0, 0.5, n_bars) * scenario.get('volume', 1.0)
        
        # Calculate indicators
        price = 100 * np.exp(np.cumsum(returns))
        
        # Order flow
        bid_ask_ratios = np.random.normal(1.0, 0.2, n_bars)
        deltas = np.cumsum(np.random.normal(0, volumes.std(), n_bars))
        
        # Technical indicators
        ema_20 = np.convolve(price, np.ones(20)/20, mode='valid')[-1] if len(price) >= 20 else price[-1]
        ema_50 = np.convolve(price, np.ones(50)/50, mode='valid')[-1] if len(price) >= 50 else price[-1]
        
        return {
            'prices': price.tolist(),
            'returns': returns.tolist(),
            'volumes': volumes.tolist(),
            'bid_ask_ratios': bid_ask_ratios.tolist(),
            'cumulative_delta': float(deltas[-1]),
            'volatility': float(np.std(returns) * np.sqrt(252)),
            'trend_strength': float(np.abs(np.mean(returns)) / np.std(returns)) if np.std(returns) > 0 else 0,
            'current_price': float(price[-1]),
            'current_volume': float(volumes[-1]),
            'vwap': float(np.average(price[-20:], weights=volumes[-20:])),
            'ema_20': float(ema_20),
            'ema_50': float(ema_50),
            'rsi': float(50 + (np.mean(returns[-14:]) / np.std(returns[-14:])) * 10) if np.std(returns[-14:]) > 0 else 50,
            'atr': float(np.mean(np.abs(np.diff(price[-15:])))) if len(price) > 15 else float(price[-1] * 0.01)
        }
    
    def _generate_reasoning_chain(self, 
                                   scenario: Dict,
                                   market_data: Dict) -> List[Dict]:
        """Generate diverse reasoning patterns"""
        chain = []
        
        # Observation step
        chain.append({
            'step': 1,
            'type': 'observation',
            'content': f"Observing {scenario['name'].replace('_', ' ')} pattern. "
                      f"Price at ${market_data['current_price']:.2f}, "
                      f"volume {market_data['current_volume']:.1f}x normal. "
                      f"Volatility: {market_data['volatility']:.1%}"
        })
        
        # Analysis step
        if scenario.get('trend', 0) > 0.0005:
            chain.append({
                'step': 2,
                'type': 'trend_analysis',
                'content': f"Strong uptrend detected. Trend strength: {market_data['trend_strength']:.2f}. "
                          f"EMA20 ({market_data['ema_20']:.2f}) > EMA50 ({market_data['ema_50']:.2f}). "
                          f"Look for pullback entries or breakout continuation."
            })
        elif scenario.get('trend', 0) < -0.0005:
            chain.append({
                'step': 2,
                'type': 'trend_analysis',
                'content': f"Strong downtrend detected. Trend strength: {market_data['trend_strength']:.2f}. "
                          f"EMA20 ({market_data['ema_20']:.2f}) < EMA50 ({market_data['ema_50']:.2f}). "
                          f"Consider shorting rallies or breakdown plays."
            })
        else:
            chain.append({
                'step': 2,
                'type': 'range_analysis',
                'content': f"Price action shows consolidation. RSI at {market_data['rsi']:.1f}. "
                          f"Looking for breakout confirmation or mean reversion opportunities."
            })
        
        # Volume/Flow analysis
        if market_data['current_volume'] > 2.0:
            chain.append({
                'step': 3,
                'type': 'flow_analysis',
                'content': f"Volume spike detected ({market_data['current_volume']:.1f}x average). "
                          f"Cumulative delta: {market_data['cumulative_delta']:,.0f}. "
                          f"Institutional participation likely. Watch for continuation."
            })
        else:
            chain.append({
                'step': 3,
                'type': 'flow_analysis',
                'content': f"Low volume environment ({market_data['current_volume']:.1f}x). "
                          f"Cumulative delta: {market_data['cumulative_delta']:,.0f}. "
                          f"Retail-driven, possible chop. Exercise caution and reduce size."
            })
        
        # Quantum analysis
        coherence = np.random.uniform(0.7, 0.99)
        chain.append({
            'step': 4,
            'type': 'quantum_analysis',
            'content': f"Quantum state coherence: {coherence:.2f}. "
                      f"Superposition bias: {'bullish' if market_data['cumulative_delta'] > 0 else 'bearish'}. "
                      f"Wave function collapse indicates imminent decision point. "
                      f"Entanglement strength with correlated assets: {np.random.uniform(0.5, 0.9):.2f}."
        })
        
        # Counterfactual
        chain.append({
            'step': 5,
            'type': 'counterfactual',
            'content': f"What if this is a trap? "
                      f"Alternative scenario: Smart money absorbing "
                      f"{'longs' if market_data['cumulative_delta'] > 0 else 'shorts'} "
                      f"before reversal. Risk mitigation: Use tight stops and scale in. "
                      f"Worst case drawdown: {market_data['atr'] * 2:.2f} ({market_data['atr'] * 2 / market_data['current_price'] * 100:.1f}%)."
        })
        
        # Risk assessment
        chain.append({
            'step': 6,
            'type': 'risk_assessment',
            'content': f"ATR-based stop: ${market_data['current_price'] - market_data['atr'] * 2:.2f} for longs. "
                      f"Position sizing: {'Full' if market_data['trend_strength'] > 1 else 'Half'} size recommended. "
                      f"Max risk: 2% of portfolio. R:R target minimum 1:2."
        })
        
        # Decision
        direction = 'LONG' if market_data['cumulative_delta'] > 0 and market_data['trend_strength'] > 0.3 else \
                   'SHORT' if market_data['cumulative_delta'] < 0 and market_data['trend_strength'] > 0.3 else \
                   'NEUTRAL'
        
        confidence = min(abs(market_data['cumulative_delta']) / 100000 + market_data['trend_strength'] * 0.3, 0.95)
        
        chain.append({
            'step': 7,
            'type': 'decision',
            'content': f"DECISION: {direction} with {confidence:.1%} confidence. "
                      f"Entry: ${market_data['current_price']:.2f}, "
                      f"Stop: ${market_data['current_price'] * (0.98 if direction == 'LONG' else 1.02):.2f}, "
                      f"Target: ${market_data['current_price'] * (1.04 if direction == 'LONG' else 0.96):.2f}",
            'direction': direction,
            'confidence': confidence
        })
        
        return chain
    
    def _generate_quantum_description(self, market_data: Dict) -> str:
        """Generate quantum physics-inspired market description"""
        coherence = np.random.uniform(0.7, 0.99)
        entanglement = np.random.uniform(0.5, 0.95)
        
        descriptions = [
            f"Market wave function shows {coherence:.1%} coherence. ",
            f"Price eigenstate: ${market_data['current_price']:.2f} with "
            f"±{market_data['volatility']:.1%} uncertainty (Heisenberg bound). ",
            f"Volume amplitude: {market_data['current_volume']:.2f} units (normalized). ",
            f"Order flow entanglement strength: {entanglement:.2f} with correlated assets. ",
            f"Quantum tunneling probability through resistance: "
            f"{np.random.uniform(0.1, 0.9):.1%}. ",
            f"Decoherence time remaining: {np.random.uniform(0.5, 5.0):.2f}s before state collapse. ",
            f"Bell state correlation: {np.random.uniform(-1, 1):.2f} (BTC/ETH pair). "
        ]
        
        return " ".join(descriptions)
    
    def _build_training_example(self,
                                 scenario: Dict,
                                 market_data: Dict,
                                 reasoning: List[Dict],
                                 quantum_desc: str,
                                 idx: int) -> Dict:
        """Build final training example"""
        
        decision_step = [r for r in reasoning if r['type'] == 'decision'][0]
        
        system_prompt = """You are QuantumTrade-AI, an advanced trading system that combines quantum computing principles, deep reasoning, and market microstructure analysis.

You analyze markets using:
1. Quantum superposition - considering multiple scenarios simultaneously
2. Entanglement - detecting cross-market correlations  
3. Wave function collapse - making decisive predictions
4. Deep recursive reasoning - thinking step-by-step like DeepSeek-R1
5. Neural-symbolic integration - combining pattern recognition with rule-based logic

Provide predictions with confidence levels, risk management, and quantum-inspired reasoning. Always show your thinking process before arriving at conclusions."""

        user_prompt = f"""MARKET SCENARIO: {scenario['name'].replace('_', ' ').title()}
ASSET: Multi-asset universal
TIMEFRAME: 1-minute bars

Market State:
- Price: ${market_data['current_price']:.2f}
- Volume: {market_data['current_volume']:.2f}x average
- Volatility (annualized): {market_data['volatility']:.1%}
- Trend Strength: {market_data['trend_strength']:.2f}
- Cumulative Delta: {market_data['cumulative_delta']:,.0f}
- RSI: {market_data['rsi']:.1f}
- EMA20: ${market_data['ema_20']:.2f}
- EMA50: ${market_data['ema_50']:.2f}
- ATR: ${market_data['atr']:.2f}

Quantum State:
{quantum_desc}

Analyze this market and provide your prediction with full reasoning."""

        # Build reasoning trace
        reasoning_trace = "\n\n".join([
            f"Step {r['step']} [{r['type'].upper()}]: {r['content']}"
            for r in reasoning
        ])
        
        # Calculate entry/stop/target
        entry = market_data['current_price']
        if decision_step['direction'] == 'LONG':
            stop = entry * 0.98
            target = entry * 1.04
        elif decision_step['direction'] == 'SHORT':
            stop = entry * 1.02
            target = entry * 0.96
        else:
            stop = entry
            target = entry
        
        assistant_response = f"""<thinking>
{reasoning_trace}
</thinking>

FINAL PREDICTION:

Direction: {decision_step['direction']}
Confidence: {decision_step['confidence']:.1%}

Quantum State Signature: {hash(str(market_data['current_price'])) % 10000:04X}
Coherence Level: {np.random.uniform(0.85, 0.99):.2%}

Entry: ${entry:.2f}
Stop Loss: ${stop:.2f} ({abs(entry - stop) / entry * 100:.1f}%)
Take Profit: ${target:.2f} ({abs(target - entry) / entry * 100:.1f}%)
Risk/Reward: 1:2

Position Sizing: {'Full' if decision_step['confidence'] > 0.8 else 'Half' if decision_step['confidence'] > 0.6 else 'Quarter'} size
Reason: {'High confidence setup with trend alignment' if decision_step['confidence'] > 0.8 else 'Moderate uncertainty requires caution' if decision_step['confidence'] > 0.6 else 'Low conviction, minimal exposure'}

Key Risk: {scenario.get('pattern', 'Trend reversal') if 'pattern' in scenario else 'Unexpected volatility expansion'}
Alternative Scenario: {"Mean reversion to VWAP" if market_data['current_price'] > market_data['vwap'] * 1.02 else "Momentum acceleration through key level"}

Recommended Actions:
1. Place limit order at ${entry:.2f}
2. Set stop loss at ${stop:.2f}
3. Target first TP at ${target:.2f}
4. Monitor volume for confirmation
5. Watch correlated assets for divergence signals"""

        return {
            "instruction": system_prompt,
            "input": user_prompt,
            "output": assistant_response,
            "metadata": {
                "scenario": scenario['name'],
                "example_id": idx,
                "market_regime": self._classify_regime(scenario),
                "direction": decision_step['direction'],
                "confidence": decision_step['confidence'],
                "reasoning_steps": len(reasoning),
                "timestamp": datetime.now().isoformat()
            }
        }
    
    def _classify_regime(self, scenario: Dict) -> str:
        """Classify market regime"""
        if abs(scenario.get('trend', 0)) > 0.0005:
            return 'trending'
        elif scenario.get('volatility', 0) > 0.03:
            return 'volatile'
        elif 'pattern' in scenario:
            return 'structural'
        else:
            return 'ranging'


# Generate the dataset
if __name__ == "__main__":
    generator = UniversalTrainingGenerator()
    
    print("\n" + "=" * 60)
    print("🧠 QuantumTrade-AI Training Data Generator")
    print("=" * 60)
    
    # Generate dataset
    output = generator.generate_complete_dataset(
        n_examples=100000,  # Full dataset as requested
        output_file="quantum_trading_universal_100k.jsonl"
    )
    
    print("\n✅ Dataset generation complete!")
    print(f"📁 File: {output}")
    print("💡 Ready for fine-tuning with LLaMA-Factory, Axolotl, or Unsloth")
    print("\nTo generate full 100K dataset, change n_examples=100000")
