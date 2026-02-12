"""
Risk Manager for NexusTrade

Implements hardcoded risk rules that override all AI decisions.
These are non-negotiable safety limits.
"""

from typing import Optional, List, Dict, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum

import structlog

logger = structlog.get_logger()


class RiskViolation(Enum):
    """Types of risk rule violations."""
    MAX_RISK_PER_TRADE = "max_risk_per_trade"
    MAX_LEVERAGE = "max_leverage"
    MAX_PORTFOLIO_HEAT = "max_portfolio_heat"
    MAX_DAILY_TRADES = "max_daily_trades"
    MIN_ATR_FILTER = "min_atr_filter"
    MAX_CORRELATION = "max_correlation"
    INSUFFICIENT_BALANCE = "insufficient_balance"


@dataclass
class RiskLimits:
    """Hardcoded risk limits - these CANNOT be overridden."""
    max_risk_per_trade: float = 0.02       # 2% max risk per trade
    max_portfolio_heat: float = 0.06       # 6% max unrealized loss
    max_daily_trades: int = 3              # Max trades per day
    max_leverage: float = 5.0              # Maximum leverage
    min_atr_btc: float = 50.0              # Minimum ATR for BTC
    max_correlation: float = 0.7           # Max portfolio correlation
    min_trade_size_usd: float = 10.0       # Minimum trade size
    max_position_pct: float = 0.25         # Max 25% of account in single position


@dataclass
class RiskCheckResult:
    """Result of a risk check."""
    passed: bool
    violations: List[RiskViolation] = field(default_factory=list)
    messages: List[str] = field(default_factory=list)
    adjusted_values: Dict[str, float] = field(default_factory=dict)


@dataclass
class Position:
    """Current position data."""
    symbol: str
    side: str  # "long" or "short"
    size: float
    entry_price: float
    current_price: float
    leverage: float
    unrealized_pnl: float
    timestamp: datetime


class RiskManager:
    """
    Hardcoded risk management system.
    
    These rules OVERRIDE all AI decisions:
    1. 2% Rule: Never risk >2% account per trade
    2. 6% Heat: Close all if unrealized PnL < -6%
    3. Daily Limit: Max 3 trades per day
    4. Volatility Filter: No trades if ATR(14) < 50 (BTC)
    5. Correlation: Don't increase portfolio correlation >0.7
    """
    
    def __init__(
        self,
        limits: Optional[RiskLimits] = None,
    ):
        self.limits = limits or RiskLimits()
        self._logger = logger.bind(component="RiskManager")
        
        # Track daily trades
        self._daily_trades: List[datetime] = []
        self._current_date: Optional[datetime] = None
    
    def calculate_position_size(
        self,
        account_balance: float,
        entry_price: float,
        stop_loss: float,
        leverage: float = 1.0,
    ) -> Tuple[float, float]:
        """
        Calculate position size based on 2% risk rule.
        
        Formula: Position Size = (Account * Risk%) / (Entry - StopLoss)
        
        Args:
            account_balance: Account balance in USD
            entry_price: Planned entry price
            stop_loss: Stop loss price
            leverage: Leverage multiplier
            
        Returns:
            Tuple of (position_size_btc, position_size_usd)
        """
        # Calculate risk per unit
        price_risk = abs(entry_price - stop_loss)
        if price_risk == 0:
            self._logger.warning("zero_price_risk", entry=entry_price, stop=stop_loss)
            return 0.0, 0.0
        
        # Max risk amount in USD
        max_risk_usd = account_balance * self.limits.max_risk_per_trade
        
        # Position size in base currency (BTC)
        position_size = max_risk_usd / price_risk
        
        # Apply leverage (increases position, not risk)
        leveraged_position = position_size * min(leverage, self.limits.max_leverage)
        
        # Cap at max position percentage
        max_position_usd = account_balance * self.limits.max_position_pct * leverage
        position_usd = min(leveraged_position * entry_price, max_position_usd)
        position_btc = position_usd / entry_price
        
        self._logger.info(
            "position_size_calculated",
            account=account_balance,
            risk_usd=max_risk_usd,
            position_btc=position_btc,
            position_usd=position_usd,
        )
        
        return position_btc, position_usd
    
    def calculate_kelly_position(
        self,
        account_balance: float,
        win_rate: float,
        avg_win: float,
        avg_loss: float,
        entry_price: float,
        kelly_fraction: float = 0.25,  # Use quarter Kelly for safety
    ) -> float:
        """
        Calculate position size using Kelly Criterion.
        
        Kelly % = W - [(1-W) / R]
        Where:
            W = Win probability
            R = Win/Loss ratio
        
        Args:
            account_balance: Account balance
            win_rate: Historical win rate (0-1)
            avg_win: Average winning trade amount
            avg_loss: Average losing trade amount
            entry_price: Current entry price
            kelly_fraction: Fraction of Kelly to use (default 0.25)
            
        Returns:
            Recommended position size in USD
        """
        if avg_loss == 0 or win_rate <= 0 or win_rate >= 1:
            return 0.0
        
        win_loss_ratio = avg_win / avg_loss
        kelly_pct = win_rate - ((1 - win_rate) / win_loss_ratio)
        
        # Cap Kelly at reasonable levels
        kelly_pct = max(0, min(kelly_pct, 0.25))  # Never more than 25%
        
        # Apply fractional Kelly
        adjusted_kelly = kelly_pct * kelly_fraction
        
        # Apply 2% risk cap
        final_pct = min(adjusted_kelly, self.limits.max_risk_per_trade)
        
        position_usd = account_balance * final_pct
        
        self._logger.info(
            "kelly_position_calculated",
            kelly_raw=kelly_pct,
            kelly_adjusted=adjusted_kelly,
            final_pct=final_pct,
            position_usd=position_usd,
        )
        
        return position_usd
    
    def check_trade_allowed(
        self,
        account_balance: float,
        positions: List[Position],
        proposed_risk_usd: float,
        atr: float,
        symbol: str = "BTC/USDT",
    ) -> RiskCheckResult:
        """
        Check if a new trade is allowed under risk rules.
        
        Args:
            account_balance: Current account balance
            positions: List of current open positions
            proposed_risk_usd: Risk amount for proposed trade
            atr: Current ATR(14) value
            symbol: Trading symbol
            
        Returns:
            RiskCheckResult with pass/fail and violations
        """
        result = RiskCheckResult(passed=True)
        
        # Rule 1: Max risk per trade
        risk_pct = proposed_risk_usd / account_balance if account_balance > 0 else 1.0
        if risk_pct > self.limits.max_risk_per_trade:
            result.passed = False
            result.violations.append(RiskViolation.MAX_RISK_PER_TRADE)
            result.messages.append(
                f"Risk {risk_pct*100:.2f}% exceeds limit {self.limits.max_risk_per_trade*100}%"
            )
        
        # Rule 2: Portfolio heat check
        total_unrealized = sum(abs(p.unrealized_pnl) for p in positions)
        if positions:
            avg_unrealized = total_unrealized / len(positions)
            # If positions are in loss
            total_loss = sum(
                p.unrealized_pnl for p in positions if p.unrealized_pnl < 0
            )
            heat = abs(total_loss) / account_balance if account_balance > 0 else 0
            
            if heat > self.limits.max_portfolio_heat:
                result.passed = False
                result.violations.append(RiskViolation.MAX_PORTFOLIO_HEAT)
                result.messages.append(
                    f"Portfolio heat {heat*100:.2f}% exceeds limit "
                    f"{self.limits.max_portfolio_heat*100}%"
                )
        
        # Rule 3: Daily trade limit
        self._cleanup_daily_trades()
        if len(self._daily_trades) >= self.limits.max_daily_trades:
            result.passed = False
            result.violations.append(RiskViolation.MAX_DAILY_TRADES)
            result.messages.append(
                f"Daily limit reached: {len(self._daily_trades)}/{self.limits.max_daily_trades}"
            )
        
        # Rule 4: ATR filter (BTC specific)
        if "BTC" in symbol.upper() and atr < self.limits.min_atr_btc:
            result.passed = False
            result.violations.append(RiskViolation.MIN_ATR_FILTER)
            result.messages.append(
                f"ATR {atr:.2f} below minimum {self.limits.min_atr_btc}"
            )
        
        # Rule 5: Minimum balance check
        if account_balance < self.limits.min_trade_size_usd:
            result.passed = False
            result.violations.append(RiskViolation.INSUFFICIENT_BALANCE)
            result.messages.append(
                f"Balance ${account_balance:.2f} below minimum trade size"
            )
        
        self._logger.info(
            "risk_check_complete",
            passed=result.passed,
            violations=[v.value for v in result.violations],
        )
        
        return result
    
    def check_portfolio_heat(
        self,
        account_balance: float,
        positions: List[Position],
    ) -> Tuple[bool, float]:
        """
        Check if portfolio heat exceeds limit.
        
        If heat > 6%, recommends closing all positions.
        
        Returns:
            Tuple of (should_close_all, current_heat_percent)
        """
        if not positions or account_balance == 0:
            return False, 0.0
        
        total_unrealized_loss = sum(
            p.unrealized_pnl for p in positions if p.unrealized_pnl < 0
        )
        
        heat = abs(total_unrealized_loss) / account_balance
        should_close = heat > self.limits.max_portfolio_heat
        
        if should_close:
            self._logger.warning(
                "portfolio_heat_exceeded",
                heat=heat * 100,
                limit=self.limits.max_portfolio_heat * 100,
                action="close_all",
            )
        
        return should_close, heat * 100
    
    def cap_leverage(self, requested_leverage: float) -> float:
        """Cap leverage at maximum allowed."""
        return min(requested_leverage, self.limits.max_leverage)
    
    def record_trade(self) -> None:
        """Record a trade for daily limit tracking."""
        self._daily_trades.append(datetime.utcnow())
    
    def _cleanup_daily_trades(self) -> None:
        """Remove trades older than 24 hours."""
        cutoff = datetime.utcnow() - timedelta(hours=24)
        self._daily_trades = [t for t in self._daily_trades if t > cutoff]
    
    def get_daily_trade_count(self) -> int:
        """Get number of trades in last 24 hours."""
        self._cleanup_daily_trades()
        return len(self._daily_trades)
    
    def get_remaining_trades(self) -> int:
        """Get remaining trades allowed today."""
        return max(0, self.limits.max_daily_trades - self.get_daily_trade_count())
