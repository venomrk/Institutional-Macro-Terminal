"""
Technical Analyst Agent for NexusTrade

Analyzes price action, EMA crossovers, RSI, and Volume Profile
to generate trading signals with multi-timeframe confluence.
"""

import json
from typing import Optional, List, Literal
from pydantic import BaseModel, Field

from .base_agent import BaseAgent, AgentResponse


class TimeframeConfluence(BaseModel):
    """Trend direction for each timeframe."""
    tf_15m: Literal["bullish", "bearish", "neutral"] = Field(alias="15m")
    tf_1h: Literal["bullish", "bearish", "neutral"] = Field(alias="1h")
    tf_4h: Literal["bullish", "bearish", "neutral"] = Field(alias="4h")
    
    class Config:
        populate_by_name = True


class KeyLevels(BaseModel):
    """Support and resistance levels."""
    support: float
    resistance: float


class TechnicalAnalysisResponse(AgentResponse):
    """Response model for Technical Analyst agent."""
    signal: Literal["BUY", "SELL", "HOLD"] = "HOLD"
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    reason: str = ""
    key_levels: Optional[KeyLevels] = None
    trend_strength: Literal["weak", "medium", "strong"] = "weak"
    timeframe_confluence: Optional[TimeframeConfluence] = None


class TechnicalAnalystAgent(BaseAgent):
    """
    Technical Analyst Agent (Weight: 0.35)
    
    Analyzes:
    - Price action and candlestick patterns
    - EMA crossovers (8/21 and 50/200)
    - RSI divergence and levels
    - Volume profile and confirmation
    
    Requires multi-timeframe confluence (15m, 1H, 4H) for strong signals.
    """
    
    def __init__(
        self,
        system_prompt: str,
        weight: float = 0.35,
        **kwargs
    ):
        super().__init__(
            name="Technical Analyst",
            weight=weight,
            system_prompt=system_prompt,
            **kwargs
        )
    
    def _build_user_prompt(self, market_context: dict) -> str:
        """
        Build prompt with OHLCV data and technical indicators.
        
        Expected market_context keys:
        - ohlcv_15m: List of [timestamp, open, high, low, close, volume]
        - ohlcv_1h: List of [timestamp, open, high, low, close, volume]
        - ohlcv_4h: List of [timestamp, open, high, low, close, volume]
        - indicators: Dict with EMA, RSI, ATR values
        - current_price: Current BTC price
        """
        # Format OHLCV data for each timeframe
        prompt_parts = [
            "Analyze the following Bitcoin market data and provide a trading signal.",
            "",
            f"Current Price: ${market_context.get('current_price', 'N/A')}",
            f"Symbol: {market_context.get('symbol', 'BTC/USDT')}",
            "",
        ]
        
        # Add OHLCV for each timeframe
        for tf in ["15m", "1h", "4h"]:
            ohlcv_key = f"ohlcv_{tf}"
            if ohlcv_key in market_context:
                ohlcv = market_context[ohlcv_key]
                # Get last 20 candles summary
                recent = ohlcv[-20:] if len(ohlcv) > 20 else ohlcv
                prompt_parts.append(f"=== {tf.upper()} TIMEFRAME ===")
                prompt_parts.append(f"Last {len(recent)} candles (newest first):")
                
                for candle in reversed(recent[-5:]):  # Last 5 candles detailed
                    ts, o, h, l, c, v = candle
                    change = ((c - o) / o * 100) if o > 0 else 0
                    prompt_parts.append(
                        f"  O:{o:.2f} H:{h:.2f} L:{l:.2f} C:{c:.2f} V:{v:.0f} ({change:+.2f}%)"
                    )
                prompt_parts.append("")
        
        # Add technical indicators
        if "indicators" in market_context:
            ind = market_context["indicators"]
            prompt_parts.append("=== TECHNICAL INDICATORS ===")
            
            if "ema" in ind:
                ema = ind["ema"]
                prompt_parts.append(f"EMA 8: {ema.get('ema_8', 'N/A')}")
                prompt_parts.append(f"EMA 21: {ema.get('ema_21', 'N/A')}")
                prompt_parts.append(f"EMA 50: {ema.get('ema_50', 'N/A')}")
                prompt_parts.append(f"EMA 200: {ema.get('ema_200', 'N/A')}")
            
            if "rsi" in ind:
                prompt_parts.append(f"RSI (14): {ind['rsi']}")
            
            if "atr" in ind:
                prompt_parts.append(f"ATR (14): {ind['atr']}")
            
            if "volume_profile" in ind:
                vp = ind["volume_profile"]
                prompt_parts.append(f"Volume SMA: {vp.get('sma', 'N/A')}")
                prompt_parts.append(f"Volume Ratio: {vp.get('ratio', 'N/A')}")
            
            prompt_parts.append("")
        
        # Add recent price action summary
        if "price_action" in market_context:
            pa = market_context["price_action"]
            prompt_parts.append("=== PRICE ACTION ===")
            prompt_parts.append(f"24h High: {pa.get('high_24h', 'N/A')}")
            prompt_parts.append(f"24h Low: {pa.get('low_24h', 'N/A')}")
            prompt_parts.append(f"24h Change: {pa.get('change_24h', 'N/A')}%")
            prompt_parts.append("")
        
        prompt_parts.append(
            "Based on this data, provide your trading signal with confidence level."
        )
        
        return "\n".join(prompt_parts)
    
    def _parse_response(self, response: dict) -> TechnicalAnalysisResponse:
        """Parse and validate technical analysis response."""
        try:
            # Handle timeframe confluence if present
            tf_confluence = None
            if "timeframe_confluence" in response:
                tf_data = response["timeframe_confluence"]
                tf_confluence = TimeframeConfluence(
                    **{
                        "15m": tf_data.get("15m", "neutral"),
                        "1h": tf_data.get("1h", "neutral"),
                        "4h": tf_data.get("4h", "neutral"),
                    }
                )
            
            # Handle key levels if present
            key_levels = None
            if "key_levels" in response and response["key_levels"]:
                key_levels = KeyLevels(**response["key_levels"])
            
            return TechnicalAnalysisResponse(
                agent_name=self.name,
                signal=response.get("signal", "HOLD").upper(),
                confidence=float(response.get("confidence", 0.0)),
                reason=response.get("reason", ""),
                key_levels=key_levels,
                trend_strength=response.get("trend_strength", "weak"),
                timeframe_confluence=tf_confluence,
            )
        except Exception as e:
            self._logger.error("response_parse_error", error=str(e), response=response)
            return TechnicalAnalysisResponse(
                agent_name=self.name,
                signal="HOLD",
                confidence=0.0,
                reason=f"Parse error: {e}",
                error=str(e),
            )
    
    def get_signal_value(self, response: TechnicalAnalysisResponse) -> float:
        """
        Convert signal to numeric value for consensus calculation.
        
        Returns:
            1.0 for BUY, -1.0 for SELL, 0.0 for HOLD
            Weighted by confidence
        """
        signal_map = {"BUY": 1.0, "SELL": -1.0, "HOLD": 0.0}
        base_value = signal_map.get(response.signal, 0.0)
        return base_value * response.confidence
