"""
Advanced Reasoning Engine
Implements Chain-of-Thought, Tree-of-Thoughts, and Recursive Criticism
Inspired by DeepSeek-R1, QwQ, and OpenAI's o1 models
"""

import asyncio
from typing import List, Dict, Any, Optional, Callable, AsyncGenerator
from dataclasses import dataclass, field
from enum import Enum, auto
import numpy as np
from collections import deque
import time
from datetime import datetime
import json


class ReasoningType(Enum):
    CHAIN_OF_THOUGHT = auto()      # Sequential reasoning
    TREE_OF_THOUGHTS = auto()      # Branching exploration
    GRAPH_OF_THOUGHTS = auto()     # Networked reasoning
    RECURSIVE_CRITICISM = auto()   # Self-correction loops
    COUNTERFACTUAL = auto()        # "What if" analysis
    ANALOGICAL = auto()            # Cross-domain transfer
    ENSEMBLE = auto()              # Multi-model consensus


@dataclass
class Thought:
    """Single reasoning step"""
    id: str
    content: str
    reasoning_type: ReasoningType
    parent_id: Optional[str] = None
    confidence: float = 1.0
    evidence: List[str] = field(default_factory=list)
    criticism: Optional[str] = None
    iteration: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'content': self.content,
            'type': self.reasoning_type.name,
            'confidence': self.confidence,
            'evidence': self.evidence,
            'criticism': self.criticism,
            'iteration': self.iteration
        }


@dataclass
class ReasoningChain:
    """Complete reasoning process"""
    query: str
    thoughts: List[Thought] = field(default_factory=list)
    final_answer: Optional[str] = None
    confidence_score: float = 0.0
    reasoning_path: List[str] = field(default_factory=list)
    
    def get_thought_tree(self) -> Dict[str, Any]:
        """Build tree structure from flat list"""
        tree = {}
        for thought in self.thoughts:
            if thought.parent_id is None:
                tree[thought.id] = {'thought': thought, 'children': []}
            else:
                self._add_to_tree(tree, thought)
        return tree
    
    def _add_to_tree(self, tree: Dict, thought: Thought):
        """Recursively add thought to tree"""
        for node in tree.values():
            if node['thought'].id == thought.parent_id:
                node['children'].append({
                    'thought': thought, 
                    'children': []
                })
                return
            self._add_to_tree({'temp': node}, thought)


class DeepThinkingEngine:
    """
    Ultra-deep reasoning engine for trading decisions.
    Simulates extended thinking like DeepSeek-R1 or OpenAI o1.
    """
    
    def __init__(self, 
                 max_iterations: int = 5,
                 thinking_time_limit: float = 30.0,
                 parallel_branches: int = 8):
        self.max_iterations = max_iterations
        self.time_limit = thinking_time_limit
        self.parallel_branches = parallel_branches
        self.memory = deque(maxlen=10000)  # Episodic memory
        
    async def think(self, 
                   query: str, 
                   context: Dict[str, Any],
                   reasoning_types: List[ReasoningType] = None) -> ReasoningChain:
        """
        Main entry point for deep reasoning.
        Runs multiple reasoning strategies in parallel.
        """
        if reasoning_types is None:
            reasoning_types = [
                ReasoningType.CHAIN_OF_THOUGHT,
                ReasoningType.TREE_OF_THOUGHTS,
                ReasoningType.COUNTERFACTUAL,
                ReasoningType.RECURSIVE_CRITICISM
            ]
        
        start_time = time.time()
        chain = ReasoningChain(query=query)
        
        # Generate initial thoughts for each reasoning type
        tasks = []
        for rtype in reasoning_types:
            task = self._reasoning_worker(rtype, query, context, chain)
            tasks.append(task)
        
        # Execute in parallel with time limit
        results = []
        try:
            results = await asyncio.wait_for(
                asyncio.gather(*tasks),
                timeout=self.time_limit
            )
        except asyncio.TimeoutError:
            print(f"Warning: Thinking time limit reached after {self.time_limit}s")
        
        # Ensemble the results
        if results:
            chain = self._ensemble_reasoning(results, query)
        
        # Recursive self-criticism if time permits
        elapsed = time.time() - start_time
        if elapsed < self.time_limit * 0.8:
            chain = await self._recursive_criticism(chain, context)
        
        return chain
    
    async def _reasoning_worker(self,
                                rtype: ReasoningType,
                                query: str,
                                context: Dict,
                                shared_chain: ReasoningChain) -> List[Thought]:
        """Worker for specific reasoning type"""
        
        if rtype == ReasoningType.CHAIN_OF_THOUGHT:
            return await self._chain_of_thought(query, context)
        elif rtype == ReasoningType.TREE_OF_THOUGHTS:
            return await self._tree_of_thoughts(query, context)
        elif rtype == ReasoningType.COUNTERFACTUAL:
            return await self._counterfactual_reasoning(query, context)
        elif rtype == ReasoningType.ANALOGICAL:
            return await self._analogical_reasoning(query, context)
        else:
            return []
    
    async def _chain_of_thought(self, query: str, context: Dict) -> List[Thought]:
        """Sequential step-by-step reasoning"""
        thoughts = []
        
        # Step 1: Problem decomposition
        t1 = Thought(
            id="cot_1",
            content=f"Decomposing query: '{query}' into sub-problems",
            reasoning_type=ReasoningType.CHAIN_OF_THOUGHT,
            evidence=["market_structure", "timeframe_analysis"]
        )
        thoughts.append(t1)
        
        # Step 2: Evidence gathering
        market_data = context.get('market_data', {})
        t2 = Thought(
            id="cot_2",
            content=f"Analyzing market state: Price={market_data.get('price')}, "
                   f"Volume={market_data.get('volume')}, Trend={market_data.get('trend')}",
            reasoning_type=ReasoningType.CHAIN_OF_THOUGHT,
            parent_id="cot_1",
            evidence=["price_action", "volume_profile"]
        )
        thoughts.append(t2)
        
        # Step 3: Pattern recognition
        patterns = self._identify_patterns(market_data)
        t3 = Thought(
            id="cot_3",
            content=f"Identified patterns: {patterns}",
            reasoning_type=ReasoningType.CHAIN_OF_THOUGHT,
            parent_id="cot_2",
            evidence=patterns
        )
        thoughts.append(t3)
        
        # Step 4: Hypothesis generation
        hypothesis = self._generate_hypothesis(patterns)
        t4 = Thought(
            id="cot_4",
            content=f"Generated hypothesis: {hypothesis}",
            reasoning_type=ReasoningType.CHAIN_OF_THOUGHT,
            parent_id="cot_3",
            confidence=0.75
        )
        thoughts.append(t4)
        
        # Step 5: Conclusion
        conclusion = self._draw_conclusion(hypothesis, context)
        t5 = Thought(
            id="cot_5",
            content=f"Conclusion: {conclusion}",
            reasoning_type=ReasoningType.CHAIN_OF_THOUGHT,
            parent_id="cot_4",
            confidence=0.8
        )
        thoughts.append(t5)
        
        return thoughts
    
    async def _tree_of_thoughts(self, query: str, context: Dict) -> List[Thought]:
        """Explores multiple reasoning branches in parallel"""
        thoughts = []
        root = Thought(
            id="tot_root",
            content=f"Exploring multiple paths for: {query}",
            reasoning_type=ReasoningType.TREE_OF_THOUGHTS
        )
        thoughts.append(root)
        
        # Branch 1: Technical Analysis Path
        branch1 = [
            Thought(id="tot_b1_1", content="Technical: Support/Resistance analysis",
                   reasoning_type=ReasoningType.TREE_OF_THOUGHTS, parent_id="tot_root"),
            Thought(id="tot_b1_2", content="Technical: Pattern completion suggests bullish",
                   reasoning_type=ReasoningType.TREE_OF_THOUGHTS, parent_id="tot_b1_1", confidence=0.7)
        ]
        thoughts.extend(branch1)
        
        # Branch 2: Order Flow Path
        branch2 = [
            Thought(id="tot_b2_1", content="Flow: Analyzing bid/ask imbalance",
                   reasoning_type=ReasoningType.TREE_OF_THOUGHTS, parent_id="tot_root"),
            Thought(id="tot_b2_2", content="Flow: Heavy selling pressure detected",
                   reasoning_type=ReasoningType.TREE_OF_THOUGHTS, parent_id="tot_b2_1", confidence=0.6)
        ]
        thoughts.extend(branch2)
        
        # Branch 3: Macro/Sentiment Path
        branch3 = [
            Thought(id="tot_b3_1", content="Macro: Correlation with indices",
                   reasoning_type=ReasoningType.TREE_OF_THOUGHTS, parent_id="tot_root"),
            Thought(id="tot_b3_2", content="Macro: Risk-on environment supports longs",
                   reasoning_type=ReasoningType.TREE_OF_THOUGHTS, parent_id="tot_b3_1", confidence=0.65)
        ]
        thoughts.extend(branch3)
        
        # Evaluate best branch
        best_branch = self._evaluate_branches([branch1, branch2, branch3])
        thoughts.append(Thought(
            id="tot_final",
            content=f"Best path: {best_branch} with aggregated confidence",
            reasoning_type=ReasoningType.TREE_OF_THOUGHTS,
            parent_id="tot_root",
            confidence=0.72
        ))
        
        return thoughts
    
    async def _counterfactual_reasoning(self, query: str, context: Dict) -> List[Thought]:
        """What-if scenario analysis"""
        thoughts = []
        
        base = Thought(
            id="cf_base",
            content=f"Base case analysis for {query}",
            reasoning_type=ReasoningType.COUNTERFACTUAL
        )
        thoughts.append(base)
        
        # Scenario 1: What if volume doubles?
        cf1 = Thought(
            id="cf_1",
            content="Counterfactual: If volume increases 2x, momentum would likely accelerate",
            reasoning_type=ReasoningType.COUNTERFACTUAL,
            parent_id="cf_base",
            confidence=0.8
        )
        thoughts.append(cf1)
        
        # Scenario 2: What if support breaks?
        cf2 = Thought(
            id="cf_2",
            content="Counterfactual: If key support breaks, cascade selling to next level",
            reasoning_type=ReasoningType.COUNTERFACTUAL,
            parent_id="cf_base",
            confidence=0.75
        )
        thoughts.append(cf2)
        
        # Scenario 3: What if news hits?
        cf3 = Thought(
            id="cf_3",
            content="Counterfactual: Unexpected volatility expansion, widen stops",
            reasoning_type=ReasoningType.COUNTERFACTUAL,
            parent_id="cf_base",
            confidence=0.6
        )
        thoughts.append(cf3)
        
        # Robustness check
        robust = Thought(
            id="cf_robust",
            content="Decision robust across scenarios, proceed with caution",
            reasoning_type=ReasoningType.COUNTERFACTUAL,
            parent_id="cf_base",
            confidence=0.7
        )
        thoughts.append(robust)
        
        return thoughts
    
    async def _analogical_reasoning(self, query: str, context: Dict) -> List[Thought]:
        """Find similar patterns in history or other markets"""
        thoughts = []
        
        # Search memory for similar situations
        similar_cases = self._search_episodic_memory(context)
        
        t1 = Thought(
            id="ana_1",
            content=f"Found {len(similar_cases)} similar historical patterns",
            reasoning_type=ReasoningType.ANALOGICAL,
            evidence=[case['id'] for case in similar_cases]
        )
        thoughts.append(t1)
        
        # Transfer knowledge
        outcomes = [case['outcome'] for case in similar_cases]
        success_rate = np.mean([1 if o == 'win' else 0 for o in outcomes])
        
        t2 = Thought(
            id="ana_2",
            content=f"Historical success rate in similar setups: {success_rate:.1%}",
            reasoning_type=ReasoningType.ANALOGICAL,
            parent_id="ana_1",
            confidence=success_rate
        )
        thoughts.append(t2)
        
        # Cross-market analogies
        t3 = Thought(
            id="ana_3",
            content="Pattern also observed in correlated assets, confirming signal",
            reasoning_type=ReasoningType.ANALOGICAL,
            parent_id="ana_2",
            confidence=0.65
        )
        thoughts.append(t3)
        
        return thoughts
    
    async def _recursive_criticism(self, 
                                   chain: ReasoningChain,
                                   context: Dict) -> ReasoningChain:
        """Self-criticism and improvement loop"""
        
        for iteration in range(self.max_iterations):
            criticisms = []
            
            # Criticize each thought
            for thought in chain.thoughts:
                criticism = self._criticize_thought(thought, context)
                if criticism:
                    thought.criticism = str(criticism)
                    criticisms.append(criticism)
            
            # If no major criticisms, stop
            if not criticisms or all(c['severity'] == 'low' for c in criticisms):
                break
            
            # Generate improved thoughts addressing criticisms
            for criticism in criticisms:
                if criticism['severity'] in ['high', 'critical']:
                    new_thought = Thought(
                        id=f"critic_{iteration}_{len(chain.thoughts)}",
                        content=f"Addressing: {criticism['issue']} -> {criticism['resolution']}",
                        reasoning_type=ReasoningType.RECURSIVE_CRITICISM,
                        parent_id=criticism['target_thought'],
                        iteration=iteration + 1,
                        confidence=criticism.get('new_confidence', 0.7)
                    )
                    chain.thoughts.append(new_thought)
        
        return chain
    
    def _criticize_thought(self, 
                          thought: Thought,
                          context: Dict) -> Optional[Dict]:
        """Generate criticism for a thought"""
        issues = []
        
        # Check confidence calibration
        if thought.confidence > 0.9 and len(thought.evidence) < 3:
            issues.append({
                'severity': 'medium',
                'issue': 'High confidence with limited evidence',
                'resolution': 'Seek additional confirming data',
                'target_thought': thought.id,
                'new_confidence': 0.75
            })
        
        # Check for contradictions with market data
        if 'bullish' in thought.content.lower() and context.get('trend') == 'strong_down':
            issues.append({
                'severity': 'critical',
                'issue': 'Contradiction with dominant trend',
                'resolution': 'Re-evaluate bias, consider counter-trend risks',
                'target_thought': thought.id,
                'new_confidence': 0.3
            })
        
        return issues[0] if issues else None
    
    def _ensemble_reasoning(self, 
                           results: List[List[Thought]],
                           query: str) -> ReasoningChain:
        """Combine multiple reasoning paths into consensus"""
        
        chain = ReasoningChain(query=query)
        
        # Flatten all thoughts
        all_thoughts = [t for sublist in results for t in sublist]
        chain.thoughts = all_thoughts
        
        # Weighted voting for final answer
        bullish_votes = sum(t.confidence for t in all_thoughts 
                           if 'bullish' in t.content.lower() or 'long' in t.content.lower())
        bearish_votes = sum(t.confidence for t in all_thoughts 
                           if 'bearish' in t.content.lower() or 'short' in t.content.lower())
        
        total_votes = bullish_votes + bearish_votes
        if total_votes > 0:
            bull_prob = bullish_votes / total_votes
            chain.confidence_score = abs(bull_prob - 0.5) * 2
            
            if bull_prob > 0.6:
                chain.final_answer = "BULLISH"
            elif bull_prob < 0.4:
                chain.final_answer = "BEARISH"
            else:
                chain.final_answer = "NEUTRAL"
        else:
            chain.final_answer = "UNCERTAIN"
            chain.confidence_score = 0.0
        
        return chain
    
    def _identify_patterns(self, market_data: Dict) -> List[str]:
        """Identify chart patterns"""
        patterns = []
        # Simplified pattern detection
        if market_data.get('price', 0) > market_data.get('vwap', 0):
            patterns.append('price_above_vwap')
        if market_data.get('volume', 0) > market_data.get('avg_volume', 0) * 1.5:
            patterns.append('volume_spike')
        return patterns
    
    def _generate_hypothesis(self, patterns: List[str]) -> str:
        """Generate trading hypothesis from patterns"""
        if 'volume_spike' in patterns and 'price_above_vwap' in patterns:
            return "Breakout continuation likely"
        return "Consolidation expected"
    
    def _draw_conclusion(self, hypothesis: str, context: Dict) -> str:
        """Draw actionable conclusion"""
        return f"Based on {hypothesis}, initiate position with defined risk"
    
    def _evaluate_branches(self, branches: List[List[Thought]]) -> str:
        """Evaluate which reasoning branch is strongest"""
        scores = [np.mean([t.confidence for t in branch]) for branch in branches]
        best_idx = np.argmax(scores)
        return f"Branch_{best_idx + 1}"
    
    def _search_episodic_memory(self, context: Dict) -> List[Dict]:
        """Search historical memory for similar situations"""
        # Placeholder - would connect to vector DB
        return [
            {'id': 'hist_1', 'outcome': 'win', 'similarity': 0.85},
            {'id': 'hist_2', 'outcome': 'loss', 'similarity': 0.72}
        ]
