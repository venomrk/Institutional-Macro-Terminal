"""
Execution Optimizer Agent for NexusTrade

Determines optimal entry/exit timing, order types, and slippage management.
"""

from typing import Optional, Literal
from pydantic import BaseModel, Field

from .base_agent import BaseAgent, AgentResponse


class PriceLimits(BaseModel):
    """Price limits for trade execution."""
    max_entry: Optional[float] = None
    min_entry: Optional[float] = None


class OptimalEntryZone(BaseModel):
    """Optimal price zone for entry."""
    low: float
    high: float


class ExecutionOptimizerResponse(AgentResponse):
    """Response model for Execution Optimizer agent."""
    entry_type: Literal["market", "limit"] = "limit"
    urgency: Literal["immediate", "patient", "abort"] = "patient"
    limit_price: Optional[float] = None
    price_limits: Optional[PriceLimits] = None
    expected_slippage_bps: float = 0.0
    optimal_entry_zone: Optional[OptimalEntryZone] = None
    execution_notes: str = ""
    session_analysis: Literal["asia", "europe", "us", "overlap"] = "overlap"


class ExecutionOptimizerAgent(BaseAgent):
    """
    Execution Optimizer Agent (Weight: 0.15)
    
    Analyzes:
    - Order book depth and spread
    - Liquidity zones
    - Slippage prediction
    - Trading session timing
    
    Determines:
    - Market vs limit orders
    - Entry urgency
    - Optimal price ranges
    """
    
    def __init__(
        self,
        system_prompt: str,
        weight: float = 0.15,
        **kwargs
    ):
        super().__init__(
            name="Execution Optimizer",
            weight=weight,
            system_prompt=system_prompt,
            **kwargs
        )
    
    def _build_user_prompt(self, market_context: dict) -> str:
        """
        Build prompt with execution context.
        
        Expected market_context keys:
        - current_price: Current BTC price
        - bid_ask_spread: Current spread in basis points
        - order_book: Dict with bids/asks depth
        - liquidity_zones: Key price levels with high liquidity
        - proposed_trade: Direction and size
        - current_hour_utc: For session analysis
        - recent_volatility: Short-term vol measure
        """
        prompt_parts = [
            "Determine optimal execution strategy for the following trade.",
            "",
            "=== MARKET MICROSTRUCTURE ===",
        ]
        
        # Current price and spread
        price = market_context.get("current_price")
        spread = market_context.get("bid_ask_spread", 0)
        if price:
            prompt_parts.append(f"Current Price: ${price:,.2f}")
        prompt_parts.append(f"Bid/Ask Spread: {spread:.2f} bps")
        
        # Order book depth
        order_book = market_context.get("order_book", {})
        if order_book:
            prompt_parts.append("")
            prompt_parts.append("Order Book Depth (Top 5 levels):")
            
            bids = order_book.get("bids", [])[:5]
            asks = order_book.get("asks", [])[:5]
            
            prompt_parts.append("  BIDS:")
            for price_level, size in bids:
                prompt_parts.append(f"    ${price_level:,.2f}: {size:.4f} BTC")
            
            prompt_parts.append("  ASKS:")
            for price_level, size in asks:
                prompt_parts.append(f"    ${price_level:,.2f}: {size:.4f} BTC")
        
        # Liquidity zones
        liq_zones = market_context.get("liquidity_zones", [])
        if liq_zones:
            prompt_parts.append("")
            prompt_parts.append("High Liquidity Zones:")
            for zone in liq_zones[:5]:
                prompt_parts.append(f"  ${zone['price']:,.2f} - Volume: {zone['volume']}")
        
        prompt_parts.append("")
        prompt_parts.append("=== PROPOSED TRADE ===")
        
        trade = market_context.get("proposed_trade", {})
        prompt_parts.append(f"Direction: {trade.get('direction', 'N/A')}")
        prompt_parts.append(f"Size: {trade.get('size', 'N/A')} BTC")
        prompt_parts.append(f"Size USD: ${trade.get('size_usd', 'N/A'):,.2f}")
        
        prompt_parts.append("")
        prompt_parts.append("=== TIMING ANALYSIS ===")
        
        # Trading session
        hour = market_context.get("current_hour_utc", 12)
        session = self._determine_session(hour)
        prompt_parts.append(f"Current Session: {session}")
        prompt_parts.append(f"UTC Hour: {hour}")
        
        # Recent volatility
        volatility = market_context.get("recent_volatility")
        if volatility:
            prompt_parts.append(f"Recent Volatility (1h): {volatility:.2f}%")
        
        # Momentum
        momentum = market_context.get("short_term_momentum")
        if momentum:
            direction = "upward" if momentum > 0 else "downward"
            prompt_parts.append(f"Short-term Momentum: {direction} ({momentum:+.2f}%)")
        
        prompt_parts.append("")
        prompt_parts.append(
            "Recommend order type (market/limit), urgency level, "
            "and optimal entry zone with slippage estimate."
        )
        
        return "\n".join(prompt_parts)
    
    def _determine_session(self, hour_utc: int) -> str:
        """Determine trading session based on UTC hour."""
        # Asia: 00:00 - 08:00 UTC
        # Europe: 07:00 - 16:00 UTC
        # US: 13:00 - 22:00 UTC
        
        if 0 <= hour_utc < 7:
            return "asia"
        elif 7 <= hour_utc < 13:
            return "europe"
        elif 13 <= hour_utc < 16:
            return "overlap"  # Europe + US
        elif 16 <= hour_utc < 22:
            return "us"
        else:
            return "asia"  # Late night US / Early Asia
    
    def _parse_response(self, response: dict) -> ExecutionOptimizerResponse:
        """Parse and validate execution analysis response."""
        try:
            # Parse price limits
            price_limits = None
            if "price_limits" in response and response["price_limits"]:
                price_limits = PriceLimits(**response["price_limits"])
            
            # Parse optimal entry zone
            entry_zone = None
            if "optimal_entry_zone" in response and response["optimal_entry_zone"]:
                entry_zone = OptimalEntryZone(**response["optimal_entry_zone"])
            
            return ExecutionOptimizerResponse(
                agent_name=self.name,
                entry_type=response.get("entry_type", "limit").lower(),
                urgency=response.get("urgency", "patient").lower(),
                limit_price=response.get("limit_price"),
                price_limits=price_limits,
                expected_slippage_bps=float(response.get("expected_slippage_bps", 0.0)),
                optimal_entry_zone=entry_zone,
                execution_notes=response.get("execution_notes", ""),
                session_analysis=response.get("session_analysis", "overlap").lower(),
            )
        except Exception as e:
            self._logger.error("response_parse_error", error=str(e), response=response)
            return ExecutionOptimizerResponse(
                agent_name=self.name,
                entry_type="limit",
                urgency="patient",
                error=str(e),
            )
    
    def get_signal_value(self, response: ExecutionOptimizerResponse) -> float:
        """
        Execution signal affects urgency.
        
        Returns:
            1.0 for immediate, 0.5 for patient, 0.0 for abort
        """
        urgency_map = {"immediate": 1.0, "patient": 0.5, "abort": 0.0}
        return urgency_map.get(response.urgency, 0.5)
    
    def should_abort(self, response: ExecutionOptimizerResponse) -> bool:
        """Check if execution recommends aborting the trade."""
        return response.urgency == "abort"
