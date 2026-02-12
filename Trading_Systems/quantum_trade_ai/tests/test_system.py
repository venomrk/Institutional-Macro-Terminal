"""
Tests for Quantum Trading AI System
"""

import asyncio
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src'))

from quantum_core.quantum_states import Qubit, QuantumRegister, QuantumMarketState, QuantumTrade
from reasoning.thinking_engine import DeepThinkingEngine, ReasoningType
from market.universal_adapter import MarketDataNormalizer, AssetClass
from neural_symbolic.hybrid_brain import HybridTradingBrain, SymbolicRuleEngine
from quantum_engine.master_engine import QuantumTradingMaster

from datetime import datetime
import numpy as np


def test_qubit():
    """Test Qubit operations"""
    print("Testing Qubit...")
    
    # Create qubit
    q = Qubit()
    assert q.probability_bearish == 1.0, "Initial state should be |0⟩"
    assert q.probability_bullish == 0.0, "Initial state should have no bullish component"
    
    # Apply Hadamard
    q_h = q.apply_hadamard()
    assert abs(q_h.probability_bullish - 0.5) < 0.01, "Hadamard should create 50/50 superposition"
    
    # Measure
    measurements = [q_h.measure() for _ in range(1000)]
    mean = np.mean(measurements)
    assert 0.4 < mean < 0.6, f"Average measurement should be ~0.5, got {mean}"
    
    print("✓ Qubit tests passed")


def test_quantum_register():
    """Test QuantumRegister operations"""
    print("Testing QuantumRegister...")
    
    # Create register
    qr = QuantumRegister(name="test")
    assert len(qr.qubits) == 64, "Default register should have 64 qubits"
    
    # Measure all
    measurements = qr.measure_all()
    assert len(measurements) == 64, "Should measure all qubits"
    
    # Get superposition states
    states = qr.get_superposition_states()
    assert len(states) == 64, "Should have 64 states"
    
    print("✓ QuantumRegister tests passed")


def test_quantum_market_state():
    """Test QuantumMarketState"""
    print("Testing QuantumMarketState...")
    
    state = QuantumMarketState(
        timestamp=datetime.now(),
        asset_id="BTC-USDT",
        price_register=QuantumRegister(name="price"),
        volume_register=QuantumRegister(qubits=[Qubit() for _ in range(32)], name="volume"),
        momentum_register=QuantumRegister(qubits=[Qubit() for _ in range(32)], name="momentum"),
        sentiment_register=QuantumRegister(qubits=[Qubit() for _ in range(16)], name="sentiment")
    )
    
    # Test probability distribution
    probs = state.get_probability_distribution()
    assert 'price' in probs, "Should have price distribution"
    assert 'volume' in probs, "Should have volume distribution"
    
    # Test collapse
    prediction = state.collapse_to_prediction()
    assert 'direction' in prediction, "Prediction should have direction"
    assert 'confidence' in prediction, "Prediction should have confidence"
    assert 'quantum_signature' in prediction, "Prediction should have signature"
    
    print("✓ QuantumMarketState tests passed")


def test_reasoning_engine():
    """Test Deep Thinking Engine"""
    print("Testing DeepThinkingEngine...")
    
    engine = DeepThinkingEngine(max_iterations=2, thinking_time_limit=5.0)
    
    async def run_test():
        chain = await engine.think(
            query="Should I trade BTC at $50000?",
            context={
                'market_data': {
                    'price': 50000,
                    'volume': 100,
                    'trend': 'up'
                }
            },
            reasoning_types=[ReasoningType.CHAIN_OF_THOUGHT]
        )
        return chain
    
    chain = asyncio.run(run_test())
    
    assert len(chain.thoughts) > 0, "Should generate thoughts"
    assert chain.final_answer in ['BULLISH', 'BEARISH', 'NEUTRAL', 'UNCERTAIN'], "Should have valid answer"
    
    print("✓ DeepThinkingEngine tests passed")


def test_market_normalizer():
    """Test MarketDataNormalizer"""
    print("Testing MarketDataNormalizer...")
    
    normalizer = MarketDataNormalizer()
    
    # Test crypto normalization
    tick = normalizer.normalize(
        {'T': int(datetime.now().timestamp() * 1000), 'p': 50000, 'q': 1.5, 'm': True, 'b': 49999, 'a': 50001},
        'BTC-USDT',
        AssetClass.CRYPTO_SPOT
    )
    
    assert tick.price == 50000, "Price should be 50000"
    assert tick.size == 1.5, "Size should be 1.5"
    assert tick.symbol == 'BTC-USDT', "Symbol should match"
    
    print("✓ MarketDataNormalizer tests passed")


def test_symbolic_engine():
    """Test SymbolicRuleEngine"""
    print("Testing SymbolicRuleEngine...")
    
    engine = SymbolicRuleEngine()
    
    # Test with facts that should trigger breakout rule
    facts = {
        'price': 105,
        'resistance': 100,
        'volume': 300,
        'avg_volume': 100
    }
    
    triggered = engine.evaluate(facts)
    assert len(triggered) > 0, "Should trigger at least one rule"
    
    print("✓ SymbolicRuleEngine tests passed")


def test_hybrid_brain():
    """Test HybridTradingBrain"""
    print("Testing HybridTradingBrain...")
    
    brain = HybridTradingBrain()
    
    # Generate sample market data
    market_data = np.random.randn(100, 64)
    facts = {
        'price': 50000,
        'resistance': 49000,
        'volume': 200,
        'avg_volume': 100,
        'vwap': 49500
    }
    
    result = brain.analyze(market_data, facts)
    
    assert 'neural_prediction' in result, "Should have neural prediction"
    assert 'symbolic_rules' in result, "Should have symbolic rules"
    assert 'consensus' in result, "Should have consensus"
    assert 'explanation' in result, "Should have explanation"
    
    print("✓ HybridTradingBrain tests passed")


async def test_master_engine():
    """Test QuantumTradingMaster"""
    print("Testing QuantumTradingMaster...")
    
    engine = QuantumTradingMaster()
    
    # Process a sample tick
    tick = {
        'T': int(datetime.now().timestamp() * 1000),
        'p': 50000.0,
        'q': 1.5,
        'm': False,
        'b': 49999.5,
        'a': 50000.5
    }
    
    decision = await engine.process_tick(tick, "BTC-USDT", AssetClass.CRYPTO_SPOT)
    
    assert decision is not None, "Should return a decision"
    assert decision.symbol == "BTC-USDT", "Symbol should match"
    assert decision.action in ['BUY', 'SELL', 'HOLD'], "Should have valid action"
    assert 0 <= decision.confidence <= 1, "Confidence should be 0-1"
    
    # Check stats
    stats = engine.get_performance_stats()
    assert 'avg_latency_ms' in stats, "Should have latency stats"
    
    print("✓ QuantumTradingMaster tests passed")


def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("🧪 Running Quantum Trading AI Tests")
    print("=" * 60 + "\n")
    
    try:
        test_qubit()
        test_quantum_register()
        test_quantum_market_state()
        test_reasoning_engine()
        test_market_normalizer()
        test_symbolic_engine()
        test_hybrid_brain()
        asyncio.run(test_master_engine())
        
        print("\n" + "=" * 60)
        print("✅ ALL TESTS PASSED!")
        print("=" * 60)
        return True
        
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        return False
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
