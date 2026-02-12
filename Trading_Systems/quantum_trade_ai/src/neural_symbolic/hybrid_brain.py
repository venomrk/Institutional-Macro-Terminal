"""
Neural-Symbolic Hybrid Architecture
Combines deep learning with symbolic reasoning for explainable AI trading
"""

import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    # Mock classes for environments without PyTorch
    class nn:
        class Module:
            pass


class SymbolicRuleEngine:
    """
    Encodes expert trading knowledge as symbolic rules.
    Provides interpretable reasoning alongside neural networks.
    """
    
    def __init__(self):
        self.rules: List[Dict] = []
        self.facts: Dict[str, Any] = {}
        self._load_trading_knowledge()
    
    def _load_trading_knowledge(self):
        """Load expert trading rules"""
        self.rules = [
            {
                'name': 'volume_confirms_breakout',
                'if': lambda f: f.get('price', 0) > f.get('resistance', float('inf')) and f.get('volume', 0) > f.get('avg_volume', 1) * 2,
                'then': 'breakout_confirmed',
                'confidence': 0.85,
                'action': 'long'
            },
            {
                'name': 'divergence_warning',
                'if': lambda f: f.get('price', 0) > f.get('price_10bars_ago', 0) and f.get('rsi', 50) < f.get('rsi_10bars_ago', 50),
                'then': 'bearish_divergence',
                'confidence': 0.75,
                'action': 'prepare_short'
            },
            {
                'name': 'support_hold',
                'if': lambda f: abs(f.get('price', 0) - f.get('support', 0)) / max(f.get('price', 1), 1) < 0.005 and f.get('wick_low', 0) > f.get('support', 0),
                'then': 'support_respected',
                'confidence': 0.80,
                'action': 'long'
            },
            {
                'name': 'liquidation_cascade',
                'if': lambda f: f.get('liquidations_1m', 0) > f.get('avg_liquidations', 1) * 5 and f.get('funding_rate', 0) > 0.01,
                'then': 'short_squeeze_potential',
                'confidence': 0.70,
                'action': 'long_aggressive'
            },
            {
                'name': 'smart_money_divergence',
                'if': lambda f: f.get('delta', 0) < 0 and f.get('price', 0) > f.get('vwap', 0),
                'then': 'absorption_selling',
                'confidence': 0.78,
                'action': 'short'
            },
            {
                'name': 'trend_continuation',
                'if': lambda f: f.get('ema_20', 0) > f.get('ema_50', 0) and f.get('price', 0) > f.get('ema_20', 0),
                'then': 'uptrend_continuation',
                'confidence': 0.72,
                'action': 'long'
            },
            {
                'name': 'mean_reversion',
                'if': lambda f: abs(f.get('price', 0) - f.get('vwap', 0)) / max(f.get('vwap', 1), 1) > 0.02,
                'then': 'mean_reversion_opportunity',
                'confidence': 0.68,
                'action': 'fade'
            }
        ]
    
    def evaluate(self, facts: Dict[str, Any]) -> List[Dict]:
        """Evaluate all rules against current facts"""
        triggered = []
        
        for rule in self.rules:
            try:
                if rule['if'](facts):
                    triggered.append({
                        'rule_name': rule['name'],
                        'conclusion': rule['then'],
                        'confidence': rule['confidence'],
                        'suggested_action': rule['action'],
                        'explanation': self._generate_explanation(rule, facts)
                    })
            except (KeyError, TypeError, ZeroDivisionError):
                # Missing facts for this rule or division error
                continue
        
        return triggered
    
    def _generate_explanation(self, rule: Dict, facts: Dict) -> str:
        """Generate human-readable explanation"""
        return f"Rule '{rule['name']}' triggered -> {rule['then']}"
    
    def add_rule(self, name: str, condition: callable, conclusion: str, 
                 confidence: float, action: str):
        """Add a new rule dynamically"""
        self.rules.append({
            'name': name,
            'if': condition,
            'then': conclusion,
            'confidence': confidence,
            'action': action
        })


if TORCH_AVAILABLE:
    class NeuralPerceptionModule(nn.Module):
        """
        Deep learning module for pattern recognition.
        Processes raw market data into high-level features.
        """
        
        def __init__(self, input_dim: int = 64, hidden_dim: int = 256):
            super().__init__()
            
            # Temporal convolution for local patterns
            self.temporal_conv = nn.Sequential(
                nn.Conv1d(input_dim, 128, kernel_size=3, padding=1),
                nn.ReLU(),
                nn.BatchNorm1d(128),
                nn.Conv1d(128, hidden_dim, kernel_size=5, padding=2),
                nn.ReLU(),
                nn.BatchNorm1d(hidden_dim)
            )
            
            # Attention for important time steps
            self.attention = nn.MultiheadAttention(hidden_dim, num_heads=8)
            
            # Feature extraction
            self.feature_extractor = nn.Sequential(
                nn.Linear(hidden_dim, 512),
                nn.ReLU(),
                nn.Dropout(0.2),
                nn.Linear(512, 256),
                nn.ReLU()
            )
            
            # Output heads
            self.direction_head = nn.Linear(256, 3)  # Up, Down, Neutral
            self.confidence_head = nn.Linear(256, 1)
            self.regime_head = nn.Linear(256, 10)  # Market regimes
            
        def forward(self, x: 'torch.Tensor') -> Dict[str, 'torch.Tensor']:
            # x: (batch, seq_len, features)
            x = x.permute(0, 2, 1)  # (batch, features, seq_len)
            
            # Temporal convolution
            conv_out = self.temporal_conv(x)
            conv_out = conv_out.permute(2, 0, 1)  # (seq_len, batch, features)
            
            # Self-attention
            attn_out, _ = self.attention(conv_out, conv_out, conv_out)
            attn_out = attn_out.mean(dim=0)  # Pool over time
            
            # Feature extraction
            features = self.feature_extractor(attn_out)
            
            return {
                'direction_logits': self.direction_head(features),
                'confidence': torch.sigmoid(self.confidence_head(features)),
                'regime_logits': self.regime_head(features),
                'embedding': features
            }
else:
    class NeuralPerceptionModule:
        """Fallback when PyTorch is not available"""
        def __init__(self, input_dim: int = 64, hidden_dim: int = 256):
            self.input_dim = input_dim
            self.hidden_dim = hidden_dim
        
        def __call__(self, x: np.ndarray) -> Dict[str, np.ndarray]:
            batch_size = x.shape[0] if len(x.shape) > 2 else 1
            return {
                'direction_logits': np.random.randn(batch_size, 3),
                'confidence': np.random.uniform(0.5, 0.9, (batch_size, 1)),
                'regime_logits': np.random.randn(batch_size, 10),
                'embedding': np.random.randn(batch_size, 256)
            }


class HybridTradingBrain:
    """
    Combines neural perception with symbolic reasoning.
    Neural network handles pattern recognition,
    Symbolic system provides explainable decisions.
    """
    
    def __init__(self):
        self.neural = NeuralPerceptionModule()
        self.symbolic = SymbolicRuleEngine()
        self.confidence_threshold = 0.7
        
    def analyze(self, 
                market_data: np.ndarray,
                facts: Dict[str, Any]) -> Dict[str, Any]:
        """
        Hybrid analysis combining neural and symbolic approaches.
        """
        # Neural processing
        if TORCH_AVAILABLE:
            import torch
            with torch.no_grad():
                tensor_data = torch.FloatTensor(market_data).unsqueeze(0)
                neural_output = self.neural(tensor_data)
            
            neural_direction = torch.argmax(neural_output['direction_logits'], dim=1).item()
            neural_conf = neural_output['confidence'].item()
            regime = torch.argmax(neural_output['regime_logits'], dim=1).item()
        else:
            neural_output = self.neural(market_data)
            neural_direction = np.argmax(neural_output['direction_logits'][0])
            neural_conf = neural_output['confidence'][0][0]
            regime = np.argmax(neural_output['regime_logits'][0])
        
        # Symbolic processing
        symbolic_results = self.symbolic.evaluate(facts)
        
        # Consensus mechanism
        final_decision = self._reach_consensus(
            neural_direction, neural_conf, regime,
            symbolic_results
        )
        
        return {
            'neural_prediction': {
                'direction': neural_direction,
                'confidence': neural_conf,
                'regime': regime
            },
            'symbolic_rules': symbolic_results,
            'consensus': final_decision,
            'explanation': self._generate_full_explanation(
                neural_output, symbolic_results, final_decision
            )
        }
    
    def _reach_consensus(self,
                        neural_dir: int,
                        neural_conf: float,
                        regime: int,
                        symbolic_results: List[Dict]) -> Dict:
        """Combine neural and symbolic outputs"""
        
        if neural_conf < 0.6 and not symbolic_results:
            return {
                'direction': 0,  # Neutral
                'confidence': 0.5,
                'reason': 'Low confidence from both systems',
                'neural_contribution': 0.5,
                'symbolic_contribution': 0.5,
                'agreement': False
            }
        
        # Count symbolic votes
        bullish_votes = sum(1 for r in symbolic_results 
                           if 'long' in r['suggested_action'])
        bearish_votes = sum(1 for r in symbolic_results 
                           if 'short' in r['suggested_action'])
        
        symbolic_dir = 1 if bullish_votes > bearish_votes else \
                      (-1 if bearish_votes > bullish_votes else 0)
        
        # Convert neural direction (0,1,2) to (-1,0,1)
        neural_dir_normalized = neural_dir - 1
        
        # Weighted combination
        neural_weight = neural_conf
        symbolic_weight = min(len(symbolic_results) * 0.2, 0.8)
        
        # Normalize weights
        total_weight = neural_weight + symbolic_weight
        if total_weight == 0:
            total_weight = 1
        nw = neural_weight / total_weight
        sw = symbolic_weight / total_weight
        
        # Direction consensus
        combined_score = (neural_dir_normalized * nw) + (symbolic_dir * sw)
        
        if abs(combined_score) > 0.3:
            final_dir = 1 if combined_score > 0 else -1
        else:
            final_dir = 0
        
        # Confidence based on agreement
        if neural_dir_normalized == symbolic_dir and symbolic_dir != 0:
            final_conf = min((neural_conf + 0.8) / 2, 0.95)
        else:
            final_conf = max(neural_conf * 0.5, 0.5)
        
        return {
            'direction': final_dir,
            'confidence': final_conf,
            'neural_contribution': nw,
            'symbolic_contribution': sw,
            'agreement': neural_dir_normalized == symbolic_dir
        }
    
    def _generate_full_explanation(self,
                                  neural_out: Dict,
                                  symbolic: List[Dict],
                                  consensus: Dict) -> str:
        """Generate comprehensive explanation"""
        parts = []
        
        if TORCH_AVAILABLE:
            import torch
            conf_val = neural_out['confidence'].item() if hasattr(neural_out['confidence'], 'item') else neural_out['confidence']
        else:
            conf_val = neural_out['confidence'][0][0]
        
        parts.append(f"Neural network detected pattern with {conf_val:.1%} confidence")
        
        if symbolic:
            parts.append(f"Symbolic system triggered {len(symbolic)} rules:")
            for rule in symbolic[:3]:
                parts.append(f"  - {rule['rule_name']}: {rule['explanation']}")
        
        parts.append(f"Consensus reached: {'AGREEMENT' if consensus['agreement'] else 'DISAGREEMENT'}")
        parts.append(f"Final direction: {'UP' if consensus['direction'] == 1 else ('DOWN' if consensus['direction'] == -1 else 'NEUTRAL')}")
        
        return "\n".join(parts)
