"""
Risk Guardian Agent for NexusTrade

Responsible for position sizing, leverage limits, and trade approval.
Has VETO power - can reject trades even with consensus.
"""

from typing import Optional, List
from pydantic import BaseModel, Field

from .base_agent import BaseAgent, AgentResponse


class RiskGuardianResponse(AgentResponse):
    """Response model for Risk Guardian agent."""
    approved: bool = False
    veto_reason: Optional[str] = None
    position_size: float = 0.0
    position_size_usd: float = 0.0
    leverage: float = Field(ge=1.0, le=5.0, default=1.0)
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    risk_reward_ratio: float = 0.0
    risk_amount_usd: float = 0.0
    risk_percentage: float = Field(ge=0.0, le=1.0, default=0.0)
    warnings: List[str] = Field(default_factory=list)


class RiskGuardianAgent(BaseAgent):
    """
    Risk Guardian Agent (Weight: 0.25, VETO Power)
    
    Enforces:
    - Max 2% risk per trade
    - Max 5x leverage
    - Portfolio heat < 6%
    - ATR filter (min 50 for BTC)
    - Max 3 trades per day
    
    Uses Kelly Criterion for position sizing optimization.
    """
    
    def __init__(
        self,
        system_prompt: str,
        weight: float = 0.25,
        max_risk_per_trade: float = 0.02,
        max_leverage: float = 5.0,
        max_portfolio_heat: float = 0.06,
        max_daily_trades: int = 3,
        min_atr: float = 50.0,
        **kwargs
    ):
        super().__init__(
            name="Risk Guardian",
            weight=weight,
            system_prompt=system_prompt,
            **kwargs
        )
        self.max_risk_per_trade = max_risk_per_trade
        self.max_leverage = max_leverage
        self.max_portfolio_heat = max_portfolio_heat
        self.max_daily_trades = max_daily_trades
        self.min_atr = min_atr
        self.has_veto = True
    
    def _build_user_prompt(self, market_context: dict) -> str:
        """
        Build prompt with risk parameters.
        
        Expected market_context keys:
        - account_balance: Current account balance in USD
        - current_positions: List of open positions
        - unrealized_pnl: Current unrealized P&L
        - proposed_trade: Dict with direction, entry_price, etc.
        - atr: Current ATR(14) value
        - daily_trade_count: Trades executed today
        - current_price: Current BTC price
        - historical_win_rate: Win rate for Kelly calculation
        """
        prompt_parts = [
            "Evaluate the following trade for risk approval.",
            "",
            "=== ACCOUNT STATUS ===",
        ]
        
        # Account info
        balance = market_context.get("account_balance", 10000)
        prompt_parts.append(f"Account Balance: ${balance:,.2f}")
        
        unrealized = market_context.get("unrealized_pnl", 0)
        heat_pct = (abs(unrealized) / balance * 100) if balance > 0 else 0
        prompt_parts.append(f"Unrealized P&L: ${unrealized:,.2f} ({heat_pct:.2f}% heat)")
        
        # Current positions
        positions = market_context.get("current_positions", [])
        prompt_parts.append(f"Open Positions: {len(positions)}")
        for pos in positions:
            prompt_parts.append(
                f"  - {pos.get('symbol')}: {pos.get('size')} @ {pos.get('entry_price')} "
                f"(PnL: ${pos.get('unrealized_pnl', 0):.2f})"
            )
        
        # Daily trade count
        daily_trades = market_context.get("daily_trade_count", 0)
        prompt_parts.append(f"Trades Today: {daily_trades}/{self.max_daily_trades}")
        
        prompt_parts.append("")
        prompt_parts.append("=== PROPOSED TRADE ===")
        
        # Proposed trade details
        trade = market_context.get("proposed_trade", {})
        prompt_parts.append(f"Direction: {trade.get('direction', 'N/A')}")
        prompt_parts.append(f"Symbol: {trade.get('symbol', 'BTC/USDT')}")
        prompt_parts.append(f"Entry Price: ${trade.get('entry_price', 'N/A')}")
        prompt_parts.append(f"Proposed Size: {trade.get('proposed_size', 'N/A')}")
        prompt_parts.append(f"Proposed Leverage: {trade.get('proposed_leverage', 'N/A')}x")
        prompt_parts.append(f"Technical Confidence: {trade.get('confidence', 'N/A')}")
        
        prompt_parts.append("")
        prompt_parts.append("=== RISK PARAMETERS ===")
        
        # ATR for volatility
        atr = market_context.get("atr")
        if atr is not None:
            atr_status = "PASS" if atr >= self.min_atr else "FAIL (too low)"
            prompt_parts.append(f"ATR(14): {atr:.2f} - {atr_status}")
        
        # Risk limits
        prompt_parts.append(f"Max Risk Per Trade: {self.max_risk_per_trade * 100}%")
        prompt_parts.append(f"Max Leverage: {self.max_leverage}x")
        prompt_parts.append(f"Max Portfolio Heat: {self.max_portfolio_heat * 100}%")
        
        # Historical performance for Kelly
        win_rate = market_context.get("historical_win_rate", 0.5)
        avg_win = market_context.get("avg_win_ratio", 1.5)
        avg_loss = market_context.get("avg_loss_ratio", 1.0)
        prompt_parts.append("")
        prompt_parts.append("=== KELLY CRITERION DATA ===")
        prompt_parts.append(f"Historical Win Rate: {win_rate * 100:.1f}%")
        prompt_parts.append(f"Avg Win/Loss Ratio: {avg_win / avg_loss:.2f}")
        
        prompt_parts.append("")
        prompt_parts.append(
            "Calculate optimal position size, leverage, and stop loss. "
            "APPROVE only if all risk rules pass. Use VETO if any rule is violated."
        )
        
        return "\n".join(prompt_parts)
    
    def _parse_response(self, response: dict) -> RiskGuardianResponse:
        """Parse and validate risk assessment response."""
        try:
            return RiskGuardianResponse(
                agent_name=self.name,
                approved=bool(response.get("approved", False)),
                veto_reason=response.get("veto_reason"),
                position_size=float(response.get("position_size", 0.0)),
                position_size_usd=float(response.get("position_size_usd", 0.0)),
                leverage=min(float(response.get("leverage", 1.0)), self.max_leverage),
                stop_loss=response.get("stop_loss"),
                take_profit=response.get("take_profit"),
                risk_reward_ratio=float(response.get("risk_reward_ratio", 0.0)),
                risk_amount_usd=float(response.get("risk_amount_usd", 0.0)),
                risk_percentage=float(response.get("risk_percentage", 0.0)),
                warnings=response.get("warnings", []),
            )
        except Exception as e:
            self._logger.error("response_parse_error", error=str(e), response=response)
            return RiskGuardianResponse(
                agent_name=self.name,
                approved=False,
                veto_reason=f"Parse error: {e}",
                error=str(e),
            )
    
    def validate_hardcoded_rules(
        self,
        response: RiskGuardianResponse,
        market_context: dict
    ) -> RiskGuardianResponse:
        """
        Apply hardcoded risk rules that override AI decisions.
        
        These rules CANNOT be overridden:
        1. Max 2% risk per trade
        2. Max 5x leverage
        3. Max 6% portfolio heat
        4. Max 3 trades per day
        5. ATR minimum filter
        """
        violations = []
        
        # Rule 1: Max risk per trade
        if response.risk_percentage > self.max_risk_per_trade:
            violations.append(
                f"Risk {response.risk_percentage*100:.2f}% exceeds max {self.max_risk_per_trade*100}%"
            )
        
        # Rule 2: Max leverage
        if response.leverage > self.max_leverage:
            response.leverage = self.max_leverage
            violations.append(f"Leverage capped at {self.max_leverage}x")
        
        # Rule 3: Portfolio heat
        balance = market_context.get("account_balance", 10000)
        unrealized = market_context.get("unrealized_pnl", 0)
        current_heat = abs(unrealized) / balance if balance > 0 else 0
        if current_heat > self.max_portfolio_heat:
            violations.append(
                f"Portfolio heat {current_heat*100:.2f}% exceeds max {self.max_portfolio_heat*100}%"
            )
        
        # Rule 4: Daily trade limit
        daily_trades = market_context.get("daily_trade_count", 0)
        if daily_trades >= self.max_daily_trades:
            violations.append(f"Daily trade limit reached ({daily_trades}/{self.max_daily_trades})")
        
        # Rule 5: ATR filter
        atr = market_context.get("atr", 0)
        if atr < self.min_atr:
            violations.append(f"ATR {atr:.2f} below minimum {self.min_atr}")
        
        # If any violations, veto the trade
        if violations:
            response.approved = False
            response.veto_reason = " | ".join(violations)
            response.warnings.extend(violations)
        
        return response
    
    def get_signal_value(self, response: RiskGuardianResponse) -> float:
        """
        Risk Guardian signal is binary approval.
        
        Returns:
            1.0 if approved, -1.0 if vetoed (blocks trade)
        """
        return 1.0 if response.approved else -1.0
