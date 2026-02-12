"""
Sentiment Oracle Agent for NexusTrade

Analyzes market sentiment through funding rates, open interest,
long/short ratios, and Fear & Greed Index to identify crowd psychology.
"""

from typing import Optional, List, Literal
from pydantic import BaseModel, Field

from .base_agent import BaseAgent, AgentResponse


class SentimentAnalysisResponse(AgentResponse):
    """Response model for Sentiment Oracle agent."""
    bias: Literal["bullish", "bearish", "neutral"] = "neutral"
    intensity: float = Field(ge=0.0, le=1.0, default=0.0)
    contrarian_flag: bool = False
    contrarian_direction: Optional[Literal["long", "short"]] = None
    warning_signs: List[str] = Field(default_factory=list)
    market_phase: Literal[
        "accumulation", "markup", "distribution", "markdown", "uncertain"
    ] = "uncertain"


class SentimentOracleAgent(BaseAgent):
    """
    Sentiment Oracle Agent (Weight: 0.25)
    
    Analyzes:
    - Funding rates (annualized %)
    - Open Interest changes (24h %)
    - Long/Short ratio
    - Fear & Greed Index
    
    Key signals:
    - Extreme funding (>0.1% or <-0.1%) = Contrarian signal
    - High OI + Rising funding = Potential top
    - Extreme fear = Potential buy zone
    - Extreme greed = Potential sell zone
    """
    
    def __init__(
        self,
        system_prompt: str,
        weight: float = 0.25,
        **kwargs
    ):
        super().__init__(
            name="Sentiment Oracle",
            weight=weight,
            system_prompt=system_prompt,
            **kwargs
        )
    
    def _build_user_prompt(self, market_context: dict) -> str:
        """
        Build prompt with sentiment data.
        
        Expected market_context keys:
        - funding_rate: Current funding rate (annualized %)
        - open_interest: Current OI in USD
        - oi_change_24h: OI change percentage
        - long_short_ratio: Ratio of longs to shorts
        - fear_greed_index: 0-100 value
        - social_sentiment: Optional social media sentiment
        """
        prompt_parts = [
            "Analyze the following Bitcoin market sentiment data.",
            "",
            "=== DERIVATIVES DATA ===",
        ]
        
        # Funding rate
        funding = market_context.get("funding_rate")
        if funding is not None:
            funding_status = "neutral"
            if funding > 0.05:
                funding_status = "bullish crowd (longs paying shorts)"
            elif funding > 0.1:
                funding_status = "EXTREME bullish (potential reversal)"
            elif funding < -0.05:
                funding_status = "bearish crowd (shorts paying longs)"
            elif funding < -0.1:
                funding_status = "EXTREME bearish (potential reversal)"
            
            prompt_parts.append(f"Funding Rate (Annualized): {funding:.4f}% - {funding_status}")
        
        # Open Interest
        oi = market_context.get("open_interest")
        oi_change = market_context.get("oi_change_24h")
        if oi is not None:
            prompt_parts.append(f"Open Interest: ${oi:,.0f}")
        if oi_change is not None:
            oi_direction = "increasing" if oi_change > 0 else "decreasing"
            prompt_parts.append(f"OI Change (24h): {oi_change:+.2f}% ({oi_direction})")
        
        # Long/Short Ratio
        ls_ratio = market_context.get("long_short_ratio")
        if ls_ratio is not None:
            bias = "more longs" if ls_ratio > 1 else "more shorts" if ls_ratio < 1 else "balanced"
            prompt_parts.append(f"Long/Short Ratio: {ls_ratio:.2f} ({bias})")
        
        prompt_parts.append("")
        prompt_parts.append("=== SENTIMENT INDICES ===")
        
        # Fear & Greed Index
        fg_index = market_context.get("fear_greed_index")
        if fg_index is not None:
            if fg_index <= 25:
                fg_status = "Extreme Fear"
            elif fg_index <= 45:
                fg_status = "Fear"
            elif fg_index <= 55:
                fg_status = "Neutral"
            elif fg_index <= 75:
                fg_status = "Greed"
            else:
                fg_status = "Extreme Greed"
            prompt_parts.append(f"Fear & Greed Index: {fg_index} ({fg_status})")
        
        # Social sentiment (if available)
        social = market_context.get("social_sentiment")
        if social:
            prompt_parts.append(f"Social Sentiment Score: {social.get('score', 'N/A')}")
            prompt_parts.append(f"Social Volume: {social.get('volume', 'N/A')}")
        
        # Price context
        prompt_parts.append("")
        prompt_parts.append("=== PRICE CONTEXT ===")
        prompt_parts.append(f"Current Price: ${market_context.get('current_price', 'N/A')}")
        prompt_parts.append(f"24h Change: {market_context.get('price_change_24h', 'N/A')}%")
        
        prompt_parts.append("")
        prompt_parts.append(
            "Based on this sentiment data, identify market bias, "
            "potential contrarian signals, and warning signs."
        )
        
        return "\n".join(prompt_parts)
    
    def _parse_response(self, response: dict) -> SentimentAnalysisResponse:
        """Parse and validate sentiment analysis response."""
        try:
            return SentimentAnalysisResponse(
                agent_name=self.name,
                bias=response.get("bias", "neutral").lower(),
                intensity=float(response.get("intensity", 0.0)),
                contrarian_flag=bool(response.get("contrarian_flag", False)),
                contrarian_direction=response.get("contrarian_direction"),
                warning_signs=response.get("warning_signs", []),
                market_phase=response.get("market_phase", "uncertain"),
            )
        except Exception as e:
            self._logger.error("response_parse_error", error=str(e), response=response)
            return SentimentAnalysisResponse(
                agent_name=self.name,
                bias="neutral",
                intensity=0.0,
                error=str(e),
            )
    
    def get_signal_value(self, response: SentimentAnalysisResponse) -> float:
        """
        Convert sentiment to numeric value for consensus.
        
        Returns:
            1.0 for bullish, -1.0 for bearish, 0.0 for neutral
            Modified by contrarian flag and intensity
        """
        bias_map = {"bullish": 1.0, "bearish": -1.0, "neutral": 0.0}
        base_value = bias_map.get(response.bias, 0.0)
        
        # Apply intensity
        weighted_value = base_value * response.intensity
        
        # If contrarian flag, suggest opposite direction
        if response.contrarian_flag and response.contrarian_direction:
            if response.contrarian_direction == "long":
                # Contrarian long = bearish crowd = consider buying
                return abs(weighted_value)
            elif response.contrarian_direction == "short":
                # Contrarian short = bullish crowd = consider selling
                return -abs(weighted_value)
        
        return weighted_value
