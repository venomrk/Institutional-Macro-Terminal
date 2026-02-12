"""
Swarm Orchestrator for NexusTrade

Coordinates all AI agents, collects votes, calculates consensus,
and triggers trades based on weighted voting.
"""

import asyncio
from typing import Dict, List, Optional, Tuple, Literal
from datetime import datetime
from dataclasses import dataclass, field

import structlog
from pydantic import BaseModel

from agents.base_agent import AgentResponse
from agents.market_analyst import TechnicalAnalystAgent, TechnicalAnalysisResponse
from agents.sentiment_analyzer import SentimentOracleAgent, SentimentAnalysisResponse
from agents.risk_agent import RiskGuardianAgent, RiskGuardianResponse
from agents.execution_agent import ExecutionOptimizerAgent, ExecutionOptimizerResponse

logger = structlog.get_logger()


class ConsensusResult(BaseModel):
    """Result of the swarm consensus voting."""
    timestamp: datetime = datetime.utcnow()
    
    # Individual agent responses
    technical_analysis: Optional[TechnicalAnalysisResponse] = None
    sentiment_analysis: Optional[SentimentAnalysisResponse] = None
    risk_assessment: Optional[RiskGuardianResponse] = None
    execution_plan: Optional[ExecutionOptimizerResponse] = None
    
    # Consensus metrics
    raw_scores: Dict[str, float] = {}
    weighted_scores: Dict[str, float] = {}
    consensus_score: float = 0.0
    consensus_direction: Literal["BUY", "SELL", "HOLD"] = "HOLD"
    
    # Trade decision
    risk_approved: bool = False
    should_execute: bool = False
    rejection_reason: Optional[str] = None
    
    # Performance metrics
    total_latency_ms: float = 0.0
    agent_latencies: Dict[str, float] = {}
    
    class Config:
        arbitrary_types_allowed = True


@dataclass
class SwarmConfig:
    """Configuration for the swarm orchestrator."""
    consensus_threshold: float = 0.75
    weights: Dict[str, float] = field(default_factory=lambda: {
        "technical_analyst": 0.35,
        "sentiment_oracle": 0.25,
        "risk_guardian": 0.25,
        "execution_optimizer": 0.15,
    })
    parallel_execution: bool = True
    timeout_seconds: int = 60


class SwarmOrchestrator:
    """
    Main controller for the AI trading agent swarm.
    
    Coordinates 4 specialized agents:
    1. Technical Analyst (35% weight) - Price action analysis
    2. Sentiment Oracle (25% weight) - Market sentiment
    3. Risk Guardian (25% weight, VETO) - Position sizing & approval
    4. Execution Optimizer (15% weight) - Entry timing
    
    Trade executes when:
    - Consensus score > 0.75
    - Risk Guardian approves (no VETO)
    - Execution Optimizer doesn't abort
    """
    
    def __init__(
        self,
        technical_agent: TechnicalAnalystAgent,
        sentiment_agent: SentimentOracleAgent,
        risk_agent: RiskGuardianAgent,
        execution_agent: ExecutionOptimizerAgent,
        config: Optional[SwarmConfig] = None,
    ):
        self.agents = {
            "technical_analyst": technical_agent,
            "sentiment_oracle": sentiment_agent,
            "risk_guardian": risk_agent,
            "execution_optimizer": execution_agent,
        }
        self.config = config or SwarmConfig()
        self._logger = logger.bind(component="SwarmOrchestrator")
    
    async def gather_votes(
        self,
        market_context: dict
    ) -> Dict[str, AgentResponse]:
        """
        Execute all agents in parallel and collect their responses.
        
        Args:
            market_context: Dictionary with market data for all agents
            
        Returns:
            Dict mapping agent names to their responses
        """
        self._logger.info("gathering_agent_votes", agents=list(self.agents.keys()))
        
        if self.config.parallel_execution:
            # Run all agents concurrently
            tasks = {
                name: agent.analyze(market_context)
                for name, agent in self.agents.items()
            }
            
            results = await asyncio.gather(
                *tasks.values(),
                return_exceptions=True
            )
            
            responses = {}
            for name, result in zip(tasks.keys(), results):
                if isinstance(result, Exception):
                    self._logger.error(
                        "agent_failed",
                        agent=name,
                        error=str(result)
                    )
                    responses[name] = AgentResponse(
                        agent_name=name,
                        error=str(result)
                    )
                else:
                    responses[name] = result
        else:
            # Sequential execution (for debugging)
            responses = {}
            for name, agent in self.agents.items():
                try:
                    responses[name] = await agent.analyze(market_context)
                except Exception as e:
                    self._logger.error("agent_failed", agent=name, error=str(e))
                    responses[name] = AgentResponse(agent_name=name, error=str(e))
        
        return responses
    
    def calculate_consensus(
        self,
        responses: Dict[str, AgentResponse]
    ) -> ConsensusResult:
        """
        Calculate weighted consensus from agent responses.
        
        The consensus score determines if a trade should execute:
        - Score > 0.75 + Risk approval = Execute
        - Score > 0.75 but Risk VETO = Block
        - Score < 0.75 = No trade
        
        Args:
            responses: Dict of agent responses from gather_votes()
            
        Returns:
            ConsensusResult with voting details and trade decision
        """
        result = ConsensusResult(timestamp=datetime.utcnow())
        
        # Store individual responses
        result.technical_analysis = responses.get("technical_analyst")
        result.sentiment_analysis = responses.get("sentiment_oracle")
        result.risk_assessment = responses.get("risk_guardian")
        result.execution_plan = responses.get("execution_optimizer")
        
        # Calculate raw scores from each agent
        raw_scores = {}
        
        # Technical Analyst score
        if result.technical_analysis and not result.technical_analysis.error:
            ta = result.technical_analysis
            signal_map = {"BUY": 1.0, "SELL": -1.0, "HOLD": 0.0}
            raw_scores["technical_analyst"] = (
                signal_map.get(ta.signal, 0.0) * ta.confidence
            )
        else:
            raw_scores["technical_analyst"] = 0.0
        
        # Sentiment Oracle score
        if result.sentiment_analysis and not result.sentiment_analysis.error:
            so = result.sentiment_analysis
            bias_map = {"bullish": 1.0, "bearish": -1.0, "neutral": 0.0}
            base = bias_map.get(so.bias, 0.0) * so.intensity
            
            # Flip if contrarian
            if so.contrarian_flag:
                if so.contrarian_direction == "long":
                    base = abs(base)
                elif so.contrarian_direction == "short":
                    base = -abs(base)
            
            raw_scores["sentiment_oracle"] = base
        else:
            raw_scores["sentiment_oracle"] = 0.0
        
        # Risk Guardian score (binary but affects approval)
        if result.risk_assessment and not result.risk_assessment.error:
            rg = result.risk_assessment
            raw_scores["risk_guardian"] = 1.0 if rg.approved else -1.0
            result.risk_approved = rg.approved
        else:
            raw_scores["risk_guardian"] = -1.0
            result.risk_approved = False
        
        # Execution Optimizer score
        if result.execution_plan and not result.execution_plan.error:
            eo = result.execution_plan
            urgency_map = {"immediate": 1.0, "patient": 0.5, "abort": 0.0}
            raw_scores["execution_optimizer"] = urgency_map.get(eo.urgency, 0.5)
        else:
            raw_scores["execution_optimizer"] = 0.5
        
        result.raw_scores = raw_scores
        
        # Calculate weighted scores
        weighted_scores = {}
        for agent, score in raw_scores.items():
            weight = self.config.weights.get(agent, 0.0)
            weighted_scores[agent] = score * weight
        
        result.weighted_scores = weighted_scores
        
        # Calculate overall consensus (excluding risk guardian for direction)
        direction_agents = ["technical_analyst", "sentiment_oracle"]
        direction_score = sum(
            weighted_scores[a] 
            for a in direction_agents 
            if a in weighted_scores
        ) / sum(self.config.weights[a] for a in direction_agents)
        
        # Determine direction
        if direction_score > 0.3:
            result.consensus_direction = "BUY"
        elif direction_score < -0.3:
            result.consensus_direction = "SELL"
        else:
            result.consensus_direction = "HOLD"
        
        # Overall consensus score (absolute value for strength)
        result.consensus_score = abs(direction_score)
        
        # Track latencies
        total_latency = 0.0
        for name, response in responses.items():
            if hasattr(response, 'latency_ms'):
                result.agent_latencies[name] = response.latency_ms
                total_latency = max(total_latency, response.latency_ms)  # Parallel = max
        result.total_latency_ms = total_latency
        
        # Final trade decision
        self._evaluate_trade_decision(result)
        
        return result
    
    def _evaluate_trade_decision(self, result: ConsensusResult) -> None:
        """
        Determine if trade should execute based on consensus and risk.
        
        Trade triggers when:
        1. Consensus score > threshold (0.75)
        2. Direction is BUY or SELL (not HOLD)
        3. Risk Guardian approved
        4. Execution Optimizer didn't abort
        """
        rejection_reasons = []
        
        # Check consensus threshold
        if result.consensus_score < self.config.consensus_threshold:
            rejection_reasons.append(
                f"Consensus {result.consensus_score:.2f} below threshold "
                f"{self.config.consensus_threshold}"
            )
        
        # Check direction
        if result.consensus_direction == "HOLD":
            rejection_reasons.append("Consensus direction is HOLD")
        
        # Check risk approval (VETO power)
        if not result.risk_approved:
            veto_reason = "Risk approval failed"
            if result.risk_assessment and result.risk_assessment.veto_reason:
                veto_reason = f"Risk VETO: {result.risk_assessment.veto_reason}"
            rejection_reasons.append(veto_reason)
        
        # Check execution abort
        if result.execution_plan and result.execution_plan.urgency == "abort":
            rejection_reasons.append(
                f"Execution abort: {result.execution_plan.execution_notes}"
            )
        
        # Set final decision
        if rejection_reasons:
            result.should_execute = False
            result.rejection_reason = " | ".join(rejection_reasons)
            self._logger.info(
                "trade_rejected",
                reason=result.rejection_reason,
                consensus_score=result.consensus_score,
            )
        else:
            result.should_execute = True
            self._logger.info(
                "trade_approved",
                direction=result.consensus_direction,
                consensus_score=result.consensus_score,
            )
    
    async def evaluate_market(
        self,
        market_context: dict
    ) -> ConsensusResult:
        """
        Full pipeline: gather votes and calculate consensus.
        
        This is the main entry point for swarm evaluation.
        
        Args:
            market_context: Complete market data dictionary
            
        Returns:
            ConsensusResult with trade decision
        """
        start = datetime.utcnow()
        
        self._logger.info("starting_swarm_evaluation")
        
        # Gather all agent votes
        responses = await self.gather_votes(market_context)
        
        # Apply hardcoded risk rules
        if "risk_guardian" in responses and isinstance(
            responses["risk_guardian"], RiskGuardianResponse
        ):
            risk_agent = self.agents["risk_guardian"]
            responses["risk_guardian"] = risk_agent.validate_hardcoded_rules(
                responses["risk_guardian"],
                market_context
            )
        
        # Calculate consensus
        result = self.calculate_consensus(responses)
        
        elapsed = (datetime.utcnow() - start).total_seconds() * 1000
        self._logger.info(
            "swarm_evaluation_complete",
            should_execute=result.should_execute,
            direction=result.consensus_direction,
            consensus_score=result.consensus_score,
            total_latency_ms=elapsed,
        )
        
        return result
    
    async def health_check(self) -> Dict[str, bool]:
        """Check health of all agents."""
        results = {}
        for name, agent in self.agents.items():
            try:
                results[name] = await agent.health_check()
            except Exception:
                results[name] = False
        return results
