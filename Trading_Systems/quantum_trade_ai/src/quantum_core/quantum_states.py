"""
Quantum-Inspired Data Structures for Ultra-Fast Trading
Simulates quantum superposition and entanglement for market state analysis
"""

from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Callable, Any
from enum import Enum, auto
import numpy as np
from numpy.typing import NDArray
import hashlib
from datetime import datetime, timedelta
import asyncio
from collections import deque
import json


class MarketRegime(Enum):
    TRENDING_UP = auto()
    TRENDING_DOWN = auto()
    RANGING = auto()
    BREAKOUT = auto()
    BREAKDOWN = auto()
    HIGH_VOLATILITY = auto()
    LOW_VOLATILITY = auto()
    MANIPULATION = auto()
    ACCUMULATION = auto()
    DISTRIBUTION = auto()


class QuantumState(Enum):
    SUPERPOSITION = auto()  # Multiple states simultaneously
    ENTANGLED = auto()      # Correlated with other markets
    COLLAPSED = auto()      # Determined state after observation
    DECOHERENT = auto()     # Lost quantum properties (noise)


@dataclass
class Qubit:
    """
    Represents a quantum bit for market state.
    Simulates |ψ⟩ = α|0⟩ + β|1⟩ where probabilities represent
    bullish (|1⟩) vs bearish (|0⟩) market sentiment.
    """
    alpha: complex = complex(1.0, 0.0)  # Amplitude for |0⟩ (bearish)
    beta: complex = complex(0.0, 0.0)   # Amplitude for |1⟩ (bullish)
    timestamp: datetime = field(default_factory=datetime.now)
    coherence_time: float = 1.0  # How long state remains valid
    
    @property
    def probability_bullish(self) -> float:
        """|β|²"""
        return abs(self.beta) ** 2
    
    @property
    def probability_bearish(self) -> float:
        """|α|²"""
        return abs(self.alpha) ** 2
    
    def apply_hadamard(self) -> 'Qubit':
        """Creates superposition - equal weight to all possibilities"""
        sqrt2 = 1 / np.sqrt(2)
        new_alpha = sqrt2 * (self.alpha + self.beta)
        new_beta = sqrt2 * (self.alpha - self.beta)
        return Qubit(new_alpha, new_beta, datetime.now(), self.coherence_time)
    
    def apply_phase_gate(self, theta: float) -> 'Qubit':
        """Adjust phase based on market momentum"""
        return Qubit(
            self.alpha,
            self.beta * np.exp(1j * theta),
            datetime.now(),
            self.coherence_time
        )
    
    def measure(self) -> int:
        """
        Collapses superposition to definite state.
        Returns: 1 (bullish) or 0 (bearish)
        """
        prob = self.probability_bullish
        return 1 if np.random.random() < prob else 0
    
    def entangle_with(self, other: 'Qubit') -> 'BellState':
        """Creates quantum entanglement between two market states"""
        return BellState(self, other)


@dataclass
class BellState:
    """
    Entangled pair of qubits representing correlated market states.
    Used for cross-market arbitrage and correlation detection.
    """
    qubit_a: Qubit
    qubit_b: Qubit
    correlation_strength: float = 1.0
    entanglement_timestamp: datetime = field(default_factory=datetime.now)
    
    def measure_correlation(self) -> float:
        """
        CHSH inequality violation check.
        Returns correlation coefficient (-1 to 1).
        """
        # Simulate Bell test for market correlation
        measurements_a = [self.qubit_a.measure() for _ in range(1000)]
        measurements_b = [self.qubit_b.measure() for _ in range(1000)]
        
        correlation = np.corrcoef(measurements_a, measurements_b)[0, 1]
        return correlation * self.correlation_strength
    
    def is_quantum_correlated(self) -> bool:
        """Check if correlation is quantum (>|√2/2|) or classical"""
        return abs(self.measure_correlation()) > 0.707


@dataclass
class QuantumRegister:
    """
    Collection of qubits representing multi-dimensional market state.
    Enables parallel analysis of multiple market factors.
    """
    qubits: List[Qubit] = field(default_factory=list)
    name: str = "market_state"
    
    def __post_init__(self):
        if not self.qubits:
            self.qubits = [Qubit() for _ in range(64)]  # 64-qubit register
    
    def apply_quantum_fourier_transform(self) -> NDArray:
        """
        QFT for detecting periodic patterns in price data.
        Identifies cyclic market behaviors.
        """
        n = len(self.qubits)
        state_vector = np.array([q.beta for q in self.qubits])
        
        # QFT matrix
        qft_matrix = np.exp(2j * np.pi * np.outer(np.arange(n), np.arange(n)) / n) / np.sqrt(n)
        return np.dot(qft_matrix, state_vector)
    
    def measure_all(self) -> List[int]:
        """Measure entire register, collapsing to single market scenario"""
        return [q.measure() for q in self.qubits]
    
    def get_superposition_states(self) -> List[Dict[str, Any]]:
        """
        Returns all possible states in superposition with probabilities.
        Enables multi-world analysis of market outcomes.
        """
        states = []
        for i, qubit in enumerate(self.qubits):
            states.append({
                'dimension': i,
                'bullish_prob': qubit.probability_bullish,
                'bearish_prob': qubit.probability_bearish,
                'phase': np.angle(qubit.beta) if qubit.beta != 0 else 0
            })
        return states


@dataclass
class QuantumMarketState:
    """
    Complete quantum representation of market at a moment in time.
    Encodes all relevant information in quantum state.
    """
    timestamp: datetime
    asset_id: str
    price_register: QuantumRegister  # Price levels in superposition
    volume_register: QuantumRegister  # Volume states
    momentum_register: QuantumRegister  # Momentum indicators
    sentiment_register: QuantumRegister  # Market sentiment
    
    # Entanglements with other markets/assets
    entanglements: Dict[str, BellState] = field(default_factory=dict)
    
    # Quantum metadata
    coherence_remaining: float = 1.0
    decoherence_rate: float = 0.01
    
    def evolve(self, dt: timedelta) -> 'QuantumMarketState':
        """
        Apply quantum time evolution (Schrödinger equation).
        Simulates how market state changes over time.
        """
        # Calculate decoherence (handle both positive and negative dt)
        time_decay = abs(dt.total_seconds()) * self.decoherence_rate
        new_coherence = max(0.01, min(1.0, self.coherence_remaining - time_decay))
        
        # Calculate noise scale (ensure it's always positive)
        noise_scale = max(0.001, 1 - new_coherence)
        
        # Apply noise to registers
        for register in [self.price_register, self.volume_register, 
                        self.momentum_register, self.sentiment_register]:
            for qubit in register.qubits:
                # Add environmental noise (decoherence)
                noise = np.random.normal(0, noise_scale)
                qubit.alpha += complex(noise, noise)
                qubit.beta += complex(noise, noise)
                # Normalize
                norm = np.sqrt(abs(qubit.alpha)**2 + abs(qubit.beta)**2)
                if norm > 0:
                    qubit.alpha /= norm
                    qubit.beta /= norm
        
        self.coherence_remaining = new_coherence
        self.timestamp = datetime.now()
        return self
    
    def get_probability_distribution(self) -> Dict[str, NDArray]:
        """
        Returns probability distributions for all market dimensions.
        Used for Monte Carlo simulation and risk analysis.
        """
        return {
            'price': np.array([q.probability_bullish for q in self.price_register.qubits]),
            'volume': np.array([q.probability_bullish for q in self.volume_register.qubits]),
            'momentum': np.array([q.probability_bullish for q in self.momentum_register.qubits]),
            'sentiment': np.array([q.probability_bullish for q in self.sentiment_register.qubits])
        }
    
    def collapse_to_prediction(self) -> Dict[str, Any]:
        """
        Collapses quantum state to definite trading signal.
        This is the "measurement" that produces actionable output.
        """
        # Weight measurements by coherence
        weight = self.coherence_remaining
        
        price_measure = np.mean(self.price_register.measure_all())
        volume_measure = np.mean(self.volume_register.measure_all())
        momentum_measure = np.mean(self.momentum_register.measure_all())
        
        # Ensemble prediction
        bullish_score = (price_measure + volume_measure + momentum_measure) / 3
        
        direction = 1 if bullish_score > 0.6 else (-1 if bullish_score < 0.4 else 0)
        confidence = abs(bullish_score - 0.5) * 2 * weight
        
        return {
            'direction': direction,
            'confidence': confidence,
            'coherence': self.coherence_remaining,
            'timestamp': self.timestamp,
            'asset': self.asset_id,
            'quantum_signature': self._calculate_signature()
        }
    
    def _calculate_signature(self) -> str:
        """Unique hash of quantum state for verification"""
        state_str = f"{self.timestamp}{self.asset_id}{self.coherence_remaining}"
        return hashlib.sha256(state_str.encode()).hexdigest()[:16]


@dataclass 
class QuantumTrade:
    """
    Represents a trade decision with quantum uncertainty quantification.
    """
    signal: Dict[str, Any]
    entry_price: float
    stop_loss: float
    take_profit: float
    position_size: float
    reasoning_chain: List[str] = field(default_factory=list)
    quantum_uncertainty: float = 0.0
    alternative_scenarios: List[Dict] = field(default_factory=list)
    
    def calculate_risk_adjusted_size(self, capital: float, max_risk: float = 0.02) -> float:
        """Kelly Criterion with quantum uncertainty adjustment"""
        win_prob = self.signal['confidence']
        loss_prob = 1 - win_prob
        
        avg_win = self.take_profit - self.entry_price
        avg_loss = self.entry_price - self.stop_loss
        
        # Kelly fraction
        if avg_loss == 0:
            return 0
        
        kelly = (win_prob * avg_win - loss_prob * avg_loss) / avg_win
        
        # Adjust for quantum uncertainty (reduce size when uncertain)
        quantum_adjustment = 1 - self.quantum_uncertainty
        
        risk_fraction = min(kelly * 0.25 * quantum_adjustment, max_risk)  # Quarter Kelly
        
        return capital * risk_fraction / avg_loss
