"""
Quantum Ultra-Flash Trading Master Engine v3.0
Technical-indicator-driven decisions with quantum branding.
Replaces pseudo-quantum logic with proven EMA/RSI/ATR strategies.
"""

import asyncio
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import numpy as np
import yaml
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from quantum_core.quantum_states import (
    QuantumMarketState, QuantumRegister, Qubit, QuantumTrade, BellState
)
from reasoning.thinking_engine import DeepThinkingEngine, ReasoningType
from market.universal_adapter import (
    MarketDataNormalizer, UniversalTick, CrossMarketAnalyzer, AssetClass
)
from neural_symbolic.hybrid_brain import HybridTradingBrain
from indicators.indicator_engine import TechnicalIndicatorEngine, IndicatorSnapshot


@dataclass
class TradingDecision:
    """Final trading output"""
    timestamp: datetime
    symbol: str
    action: str  # BUY, SELL, HOLD
    direction: int  # 1, -1, 0
    confidence: float
    size: float
    entry_price: float
    stop_loss: float
    take_profit: float
    reasoning: str
    quantum_state_signature: str
    risk_score: float
    expected_value: float


class QuantumTradingMaster:
    """
    Master trading engine v3.0.
    Uses proven technical indicators (EMA, RSI, ATR, Volume) for decisions.
    Quantum states preserved as metadata/branding only.
    """

    def __init__(self, config_path: str = None):
        # Load config
        if config_path and os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            # Default configuration
            self.config = {
                'reasoning_engine': {
                    'max_iterations': 5,
                    'thinking_time': 30,
                    'parallel_branches': 8
                },
                'system': {
                    'name': 'QuantumTrade-AI',
                    'version': '3.0.0'
                },
                'strategy': {
                    'ema_fast': 9,
                    'ema_slow': 21,
                    'rsi_period': 14,
                    'rsi_overbought': 70,
                    'rsi_oversold': 30,
                    'atr_period': 14,
                    'atr_stop_multiplier': 2.0,
                    'volume_threshold': 1.2,
                    'volume_avg_period': 20,
                    'bollinger_period': 20,
                    'confidence_threshold': 0.6,
                },
                'risk': {
                    'capital': 100000,
                    'max_risk_per_trade': 0.02,
                    'kelly_fraction': 0.25,
                    'max_position_pct': 0.10,
                    'max_drawdown_pct': 0.20,
                }
            }

        # Strategy config shorthand
        self.strat = self.config.get('strategy', self.config.get('strategy', {}))
        self.risk_cfg = self.config.get('risk', {})

        # Initialize components
        self.indicators = TechnicalIndicatorEngine()
        self.quantum_states: Dict[str, QuantumMarketState] = {}
        self.reasoning_engine = DeepThinkingEngine(
            max_iterations=self.config['reasoning_engine'].get('max_iterations', 5),
            thinking_time_limit=self.config['reasoning_engine'].get('thinking_time', 30),
            parallel_branches=self.config['reasoning_engine'].get('parallel_branches', 8)
        )
        self.normalizer = MarketDataNormalizer()
        self.cross_market = CrossMarketAnalyzer()
        self.hybrid_brain = HybridTradingBrain()

        # Performance tracking
        self.decision_history: List[TradingDecision] = []
        self.latency_stats: List[float] = []

        # Price & volume history per symbol
        self.price_history: Dict[str, List[float]] = {}
        self.volume_history: Dict[str, List[float]] = {}

        # Active trailing stops: symbol -> {'direction': 1/-1, 'stop_price': float, 'peak': float}
        self.trailing_stops: Dict[str, Dict] = {}

        # History length to keep
        self._max_history = 200

    async def process_tick(self,
                           raw_tick: Dict,
                           symbol: str,
                           asset_class: AssetClass) -> Optional[TradingDecision]:
        """
        Main entry point: Process single tick and generate trading decision.
        v3.0: Uses technical indicators instead of quantum state collapse.
        """
        start_time = datetime.now()

        # Step 1: Normalize
        tick = self.normalizer.normalize(raw_tick, symbol, asset_class)

        # Step 2: Update price/volume history
        if symbol not in self.price_history:
            self.price_history[symbol] = []
            self.volume_history[symbol] = []

        self.price_history[symbol].append(tick.price)
        self.volume_history[symbol].append(tick.size)

        if len(self.price_history[symbol]) > self._max_history:
            self.price_history[symbol] = self.price_history[symbol][-self._max_history:]
            self.volume_history[symbol] = self.volume_history[symbol][-self._max_history:]

        # Step 3: Update quantum state (for branding/metadata only)
        self._update_quantum_state_metadata(tick, symbol)

        # Step 4: Compute technical indicators
        indicators = self.indicators.compute_all(
            self.price_history[symbol],
            self.volume_history[symbol],
            self.strat
        )

        # Step 5: Generate decision from indicators
        decision = self._indicator_decision(tick, symbol, indicators)

        # Step 6: Check hybrid brain confirmation (symbolic rules)
        decision = self._apply_hybrid_confirmation(decision, tick, symbol, indicators)

        # Step 7: Risk management and position sizing
        decision = self._apply_risk_management(decision, symbol, indicators)

        # Step 8: Update trailing stop
        self._update_trailing_stop(decision, symbol, indicators)

        # Record latency
        latency = (datetime.now() - start_time).total_seconds() * 1000
        self.latency_stats.append(latency)

        if decision and decision.action != "HOLD":
            self.decision_history.append(decision)

        return decision

    def _update_quantum_state_metadata(self, tick: UniversalTick, symbol: str):
        """Update quantum state for branding/display purposes only."""
        if symbol not in self.quantum_states:
            self.quantum_states[symbol] = QuantumMarketState(
                timestamp=tick.timestamp,
                asset_id=symbol,
                price_register=QuantumRegister(qubits=[Qubit() for _ in range(8)], name="price"),
                volume_register=QuantumRegister(qubits=[Qubit() for _ in range(4)], name="volume"),
                momentum_register=QuantumRegister(qubits=[Qubit() for _ in range(4)], name="momentum"),
                sentiment_register=QuantumRegister(qubits=[Qubit() for _ in range(2)], name="sentiment")
            )

        state = self.quantum_states[symbol]
        dt = tick.timestamp - state.timestamp
        state.evolve(dt)

    def _indicator_decision(self, tick: UniversalTick, symbol: str,
                             ind: IndicatorSnapshot) -> TradingDecision:
        """
        Core decision logic based on technical indicators.

        Strategy:
        - Primary: EMA(fast) vs EMA(slow) crossover for direction
        - Filter: RSI not in overbought/oversold zone
        - Confirmation: Volume above threshold
        - Trend: EMA alignment for trend direction
        """
        prices = self.price_history[symbol]
        rsi_ob = self.strat.get('rsi_overbought', 70)
        rsi_os = self.strat.get('rsi_oversold', 30)
        vol_thresh = self.strat.get('volume_threshold', 1.2)
        conf_thresh = self.strat.get('confidence_threshold', 0.6)
        atr_mult = self.strat.get('atr_stop_multiplier', 2.0)

        direction = 0
        confidence = 0.0
        reasons = []

        # Need minimum history for valid signals
        min_bars = self.strat.get('ema_slow', 21) + 5
        if len(prices) < min_bars:
            return self._hold_decision(tick, symbol, "Insufficient data for indicators")

        # === PRIMARY SIGNAL: EMA Crossover ===
        if ind.ema_crossover == 1:
            direction = 1
            confidence += 0.40
            reasons.append(f"EMA Bullish Cross (fast={ind.ema_fast:.2f} > slow={ind.ema_slow:.2f})")
        elif ind.ema_crossover == -1:
            direction = -1
            confidence += 0.40
            reasons.append(f"EMA Bearish Cross (fast={ind.ema_fast:.2f} < slow={ind.ema_slow:.2f})")
        else:
            # No crossover — check for trend continuation / pullback entries
            if ind.trend_direction == 1 and tick.price > ind.ema_slow:
                # Strong uptrend continuation
                direction = 1
                # Higher confidence if price pulled back toward fast EMA (good entry)
                dist_to_ema = (tick.price - ind.ema_fast) / tick.price
                if dist_to_ema < 0.003:
                    # Price near fast EMA = pullback entry (best)
                    confidence += 0.35
                    reasons.append(f"Pullback to EMA entry (dist={dist_to_ema:.4f})")
                elif dist_to_ema < 0.01:
                    confidence += 0.25
                    reasons.append(f"Trend continuation near EMA (trend=UP)")
                else:
                    confidence += 0.15
                    reasons.append(f"Uptrend continuation (price extended above EMA)")

            elif ind.trend_direction == -1 and tick.price < ind.ema_slow:
                # Strong downtrend continuation
                direction = -1
                dist_to_ema = (ind.ema_fast - tick.price) / tick.price
                if dist_to_ema < 0.003:
                    confidence += 0.35
                    reasons.append(f"Pullback to EMA entry (dist={dist_to_ema:.4f})")
                elif dist_to_ema < 0.01:
                    confidence += 0.25
                    reasons.append(f"Trend continuation near EMA (trend=DOWN)")
                else:
                    confidence += 0.15
                    reasons.append(f"Downtrend continuation (price extended below EMA)")
            else:
                return self._hold_decision(tick, symbol, "No directional signal")

        # === FILTER: RSI ===
        if direction == 1 and ind.rsi > rsi_ob:
            reasons.append(f"RSI FILTER: Overbought ({ind.rsi:.1f} > {rsi_ob}), reducing confidence")
            confidence *= 0.3
        elif direction == -1 and ind.rsi < rsi_os:
            reasons.append(f"RSI FILTER: Oversold ({ind.rsi:.1f} < {rsi_os}), reducing confidence")
            confidence *= 0.3
        elif direction == 1 and ind.rsi < 45:
            confidence += 0.15
            reasons.append(f"RSI confirms room to run ({ind.rsi:.1f})")
        elif direction == -1 and ind.rsi > 55:
            confidence += 0.15
            reasons.append(f"RSI confirms downside room ({ind.rsi:.1f})")

        # === CONFIRMATION: Volume ===
        if ind.volume_ratio >= vol_thresh:
            confidence += 0.20
            reasons.append(f"Volume confirms ({ind.volume_ratio:.2f}x avg)")
        else:
            confidence *= 0.7
            reasons.append(f"Low volume ({ind.volume_ratio:.2f}x), weakening signal")

        # === CONFIRMATION: Price vs VWAP ===
        if (direction == 1 and tick.price > ind.vwap) or \
           (direction == -1 and tick.price < ind.vwap):
            confidence += 0.10
            reasons.append(f"VWAP alignment (price {'above' if direction == 1 else 'below'} VWAP={ind.vwap:.2f})")

        # === BOLLINGER BAND CHECK ===
        if direction == 1 and tick.price > ind.bollinger_upper:
            confidence *= 0.5
            reasons.append("CAUTION: Price above upper Bollinger Band")
        elif direction == -1 and tick.price < ind.bollinger_lower:
            confidence *= 0.5
            reasons.append("CAUTION: Price below lower Bollinger Band")

        # Clamp confidence
        confidence = max(0.0, min(confidence, 0.95))

        # Confidence gate
        if confidence < conf_thresh:
            return self._hold_decision(tick, symbol,
                f"Confidence too low ({confidence:.2f} < {conf_thresh}). Signals: {'; '.join(reasons)}")

        # Calculate stop and target using ATR
        atr = ind.atr if ind.atr > 0 else abs(tick.price * 0.002)
        stop_dist = atr * atr_mult
        target_dist = atr * atr_mult * 2  # 2:1 Reward/Risk

        entry = tick.price
        if direction == 1:
            stop = entry - stop_dist
            target = entry + target_dist
        else:
            stop = entry + stop_dist
            target = entry - target_dist

        # Quantum signature (branding)
        q_state = self.quantum_states.get(symbol)
        q_sig = q_state.coherence_remaining if q_state else 0.0

        return TradingDecision(
            timestamp=datetime.now(),
            symbol=symbol,
            action="BUY" if direction == 1 else "SELL",
            direction=direction,
            confidence=confidence,
            size=0,  # Will be set by risk management
            entry_price=entry,
            stop_loss=stop,
            take_profit=target,
            reasoning=" | ".join(reasons),
            quantum_state_signature=f"QSig-{q_sig:.4f}",
            risk_score=1 - confidence,
            expected_value=0  # Will be calculated in risk management
        )

    def _hold_decision(self, tick: UniversalTick, symbol: str, reason: str) -> TradingDecision:
        """Generate a HOLD decision."""
        q_state = self.quantum_states.get(symbol)
        q_sig = q_state.coherence_remaining if q_state else 0.0

        return TradingDecision(
            timestamp=datetime.now(),
            symbol=symbol,
            action="HOLD",
            direction=0,
            confidence=0.0,
            size=0,
            entry_price=tick.price,
            stop_loss=0,
            take_profit=0,
            reasoning=reason,
            quantum_state_signature=f"QSig-{q_sig:.4f}",
            risk_score=0,
            expected_value=0
        )

    def _apply_hybrid_confirmation(self, decision: TradingDecision,
                                    tick: UniversalTick, symbol: str,
                                    ind: IndicatorSnapshot) -> TradingDecision:
        """Use the HybridTradingBrain's SymbolicRuleEngine for additional confirmation."""
        if decision.action == "HOLD":
            return decision

        prices = self.price_history[symbol]

        # Build facts for the symbolic engine
        facts = {
            'price': tick.price,
            'ema_20': ind.ema_slow,
            'ema_50': ind.ema_slow,  # approximate
            'rsi': ind.rsi,
            'volume': tick.size,
            'avg_volume': tick.size / ind.volume_ratio if ind.volume_ratio > 0 else tick.size,
            'vwap': ind.vwap,
            'delta': tick.price - ind.ema_fast,
            'price_10bars_ago': prices[-10] if len(prices) >= 10 else prices[0],
            'rsi_10bars_ago': self.indicators.rsi(prices[:-10], self.strat.get('rsi_period', 14)) if len(prices) > 25 else ind.rsi,
        }

        # Evaluate symbolic rules
        triggered = self.hybrid_brain.symbolic.evaluate(facts)

        if triggered:
            # Check agreement
            bullish_rules = sum(1 for r in triggered if 'long' in r['suggested_action'])
            bearish_rules = sum(1 for r in triggered if 'short' in r['suggested_action'] or 'fade' in r['suggested_action'])

            if decision.direction == 1 and bullish_rules > bearish_rules:
                decision.confidence = min(decision.confidence * 1.15, 0.95)
                decision.reasoning += f" | Symbolic confirms: {bullish_rules} bullish rules"
            elif decision.direction == -1 and bearish_rules > bullish_rules:
                decision.confidence = min(decision.confidence * 1.15, 0.95)
                decision.reasoning += f" | Symbolic confirms: {bearish_rules} bearish rules"
            elif (decision.direction == 1 and bearish_rules > bullish_rules) or \
                 (decision.direction == -1 and bullish_rules > bearish_rules):
                decision.confidence *= 0.7
                decision.reasoning += f" | Symbolic WARNS: opposing rules triggered ({bullish_rules}B/{bearish_rules}S)"

        return decision

    def _apply_risk_management(self,
                                decision: TradingDecision,
                                symbol: str,
                                ind: IndicatorSnapshot) -> TradingDecision:
        """Apply position sizing using Quarter-Kelly Criterion."""

        capital = self.risk_cfg.get('capital', 100000)
        max_risk = self.risk_cfg.get('max_risk_per_trade', 0.02)
        kelly_frac = self.risk_cfg.get('kelly_fraction', 0.25)
        max_pos_pct = self.risk_cfg.get('max_position_pct', 0.10)

        if decision.direction == 0 or decision.action == "HOLD":
            decision.size = 0
            return decision

        # Calculate position size using Kelly Criterion
        win_prob = decision.confidence
        loss_prob = 1 - win_prob

        avg_win = abs(decision.take_profit - decision.entry_price)
        avg_loss = abs(decision.stop_loss - decision.entry_price)

        if avg_loss == 0:
            decision.size = 0
            return decision

        # Kelly fraction: f* = (bp - q) / b where b = avg_win/avg_loss
        b = avg_win / avg_loss if avg_loss > 0 else 1
        kelly = (b * win_prob - loss_prob) / b if b > 0 else 0

        # Quarter Kelly for safety
        risk_fraction = max(0, min(kelly * kelly_frac, max_risk))

        # Position size: risk_amount / distance_to_stop
        risk_amount = capital * risk_fraction
        position_size = risk_amount / avg_loss if avg_loss > 0 else 0

        # Cap at max position % of capital
        max_position_value = capital * max_pos_pct
        max_position_units = max_position_value / decision.entry_price if decision.entry_price > 0 else 0
        position_size = min(position_size, max_position_units)

        decision.size = position_size

        # Update expected value
        decision.expected_value = (
            win_prob * avg_win * decision.size -
            loss_prob * avg_loss * decision.size
        )

        return decision

    def _update_trailing_stop(self, decision: TradingDecision,
                               symbol: str, ind: IndicatorSnapshot):
        """Update ATR-based trailing stop for open positions."""
        atr = ind.atr if ind.atr > 0 else 0.0
        atr_mult = self.strat.get('atr_stop_multiplier', 2.0)

        if decision.action in ("BUY", "SELL") and decision.size > 0:
            self.trailing_stops[symbol] = {
                'direction': decision.direction,
                'stop_price': decision.stop_loss,
                'peak': decision.entry_price,
                'atr': atr,
                'atr_mult': atr_mult
            }
        elif symbol in self.trailing_stops:
            ts = self.trailing_stops[symbol]
            price = decision.entry_price

            if ts['direction'] == 1:
                # Long: move stop up as price rises
                if price > ts['peak']:
                    ts['peak'] = price
                    ts['stop_price'] = price - atr * atr_mult
            elif ts['direction'] == -1:
                # Short: move stop down as price falls
                if price < ts['peak']:
                    ts['peak'] = price
                    ts['stop_price'] = price + atr * atr_mult

    def _should_deep_reason(self, symbol: str) -> bool:
        """Determine if situation warrants deep reasoning."""
        # Deep reason when signal strength is ambiguous
        prices = self.price_history.get(symbol, [])
        if len(prices) < 30:
            return False
        # Trigger on rapid price changes (>2 ATR in last 5 bars)
        if len(prices) >= 5:
            recent_move = abs(prices[-1] - prices[-5])
            atr = self.indicators.atr_from_prices(prices)
            return recent_move > 2 * atr
        return False

    def _get_trend(self, symbol: str) -> str:
        """Determine current trend using EMA alignment."""
        prices = self.price_history.get(symbol, [])
        if len(prices) < self.strat.get('ema_slow', 21):
            return "unknown"

        fast = self.indicators.ema(prices, self.strat.get('ema_fast', 9))
        slow = self.indicators.ema(prices, self.strat.get('ema_slow', 21))

        if fast > slow * 1.005:
            return "strong_up"
        elif fast < slow * 0.995:
            return "strong_down"
        else:
            return "sideways"

    def get_performance_stats(self) -> Dict[str, Any]:
        """Get system performance statistics."""
        if not self.latency_stats:
            return {}

        latencies = np.array(self.latency_stats)

        # Calculate trade stats
        buys = [d for d in self.decision_history if d.action == "BUY"]
        sells = [d for d in self.decision_history if d.action == "SELL"]

        return {
            'avg_latency_ms': float(np.mean(latencies)),
            'p99_latency_ms': float(np.percentile(latencies, 99)),
            'max_latency_ms': float(np.max(latencies)),
            'total_decisions': len(self.decision_history),
            'buy_signals': len(buys),
            'sell_signals': len(sells),
            'quantum_states_active': len(self.quantum_states),
            'avg_confidence': float(np.mean([d.confidence for d in self.decision_history])) if self.decision_history else 0,
            'avg_expected_value': float(np.mean([d.expected_value for d in self.decision_history])) if self.decision_history else 0,
        }


# Usage example
async def main():
    config_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    config_path = os.path.join(config_dir, "config", "quantum_trading_config.yaml")

    engine = QuantumTradingMaster(config_path if os.path.exists(config_path) else None)

    print(f"🚀 QuantumTrade-AI v{engine.config.get('system', {}).get('version', '3.0.0')} initialized")
    print("=" * 60)

    # Simulate tick processing with trending data
    base_price = 100.0
    sample_ticks = []
    for i in range(50):
        price = base_price + i * 0.5 + np.random.normal(0, 0.1)
        sample_ticks.append({
            'T': int(datetime.now().timestamp() * 1000) + i * 60000,
            'p': price,
            'q': np.random.lognormal(0, 0.5),
            'm': True,
            'b': price - 0.01,
            'a': price + 0.01
        })

    print("\n📊 Processing market ticks...")

    for i, tick in enumerate(sample_ticks):
        decision = await engine.process_tick(
            tick,
            "BTC-USDT",
            AssetClass.CRYPTO_SPOT
        )

        if decision and decision.action != "HOLD":
            print(f"\nTick {i+1}: Price ${tick['p']:,.2f}")
            print(f"  Decision: {decision.action} {decision.symbol}")
            print(f"  Confidence: {decision.confidence:.2%}")
            print(f"  Size: {decision.size:.4f}")
            print(f"  Stop: ${decision.stop_loss:,.2f} | Target: ${decision.take_profit:,.2f}")
            print(f"  Reasoning: {decision.reasoning[:120]}...")

    print("\n" + "=" * 60)
    print("📈 Performance Stats:")
    stats = engine.get_performance_stats()
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(main())
