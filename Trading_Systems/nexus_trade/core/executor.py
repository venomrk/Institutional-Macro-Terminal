"""
Trade Executor for NexusTrade

Handles order placement, paper trading simulation, and live execution.
"""

import asyncio
from typing import Optional, Dict, List, Literal
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import os

import structlog
import ccxt.async_support as ccxt

from core.swarm_orchestrator import ConsensusResult
from core.risk_manager import RiskManager, Position

logger = structlog.get_logger()


class OrderType(Enum):
    """Order types."""
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    TAKE_PROFIT = "take_profit"


class OrderStatus(Enum):
    """Order statuses."""
    PENDING = "pending"
    FILLED = "filled"
    PARTIAL = "partial"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Order:
    """Order data structure."""
    id: str
    symbol: str
    side: Literal["buy", "sell"]
    order_type: OrderType
    size: float
    price: Optional[float]
    status: OrderStatus = OrderStatus.PENDING
    filled_size: float = 0.0
    filled_price: float = 0.0
    timestamp: datetime = field(default_factory=datetime.utcnow)
    exchange_order_id: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type.value,
            "size": self.size,
            "price": self.price,
            "status": self.status.value,
            "filled_size": self.filled_size,
            "filled_price": self.filled_price,
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class PaperAccount:
    """Paper trading account state."""
    balance: float = 10000.0
    initial_balance: float = 10000.0
    positions: Dict[str, Position] = field(default_factory=dict)
    orders: List[Order] = field(default_factory=list)
    trade_history: List[dict] = field(default_factory=list)
    
    @property
    def equity(self) -> float:
        unrealized = sum(p.unrealized_pnl for p in self.positions.values())
        return self.balance + unrealized
    
    @property
    def pnl_percent(self) -> float:
        return ((self.equity - self.initial_balance) / self.initial_balance) * 100


class TradeExecutor:
    """
    Trade execution engine supporting paper and live trading.
    
    Features:
    - Paper trading simulation (default)
    - Live trading with CCXT (requires LIVE_MODE=true)
    - Order management (market, limit, stop loss)
    - Position tracking
    - Latency logging
    """
    
    def __init__(
        self,
        symbol: str = "BTC/USDT",
        risk_manager: Optional[RiskManager] = None,
        paper_balance: float = 10000.0,
        exchange_config: Optional[dict] = None,
    ):
        self.symbol = symbol
        self.risk_manager = risk_manager or RiskManager()
        self._logger = logger.bind(component="TradeExecutor")
        
        # Trading mode
        self.live_mode = os.getenv("LIVE_MODE", "false").lower() == "true"
        
        # Paper trading account
        self.paper_account = PaperAccount(
            balance=paper_balance,
            initial_balance=paper_balance,
        )
        
        # Exchange connection (for live trading)
        self._exchange: Optional[ccxt.binance] = None
        self._exchange_config = exchange_config or {}
        
        # Order counter
        self._order_counter = 0
        
        if self.live_mode:
            self._logger.warning("LIVE_TRADING_ENABLED", mode="LIVE")
        else:
            self._logger.info("paper_trading_mode", balance=paper_balance)
    
    async def initialize(self) -> None:
        """Initialize exchange connection if in live mode."""
        if self.live_mode:
            api_key = os.getenv("BINANCE_API_KEY")
            api_secret = os.getenv("BINANCE_SECRET")
            
            if not api_key or not api_secret:
                raise ValueError(
                    "BINANCE_API_KEY and BINANCE_SECRET required for live trading"
                )
            
            self._exchange = ccxt.binance({
                "apiKey": api_key,
                "secret": api_secret,
                "options": {"defaultType": "future"},
                **self._exchange_config,
            })
            
            # Test connection
            await self._exchange.load_markets()
            self._logger.info("exchange_connected", exchange="binance")
    
    async def close(self) -> None:
        """Close exchange connection."""
        if self._exchange:
            await self._exchange.close()
    
    def _generate_order_id(self) -> str:
        """Generate unique order ID."""
        self._order_counter += 1
        return f"NXT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{self._order_counter:04d}"
    
    async def execute_trade(
        self,
        consensus: ConsensusResult,
        current_price: float,
    ) -> Optional[Order]:
        """
        Execute trade based on consensus result.
        
        Args:
            consensus: Swarm consensus result
            current_price: Current market price
            
        Returns:
            Order object if executed, None if rejected
        """
        if not consensus.should_execute:
            self._logger.info(
                "trade_not_executed",
                reason=consensus.rejection_reason,
            )
            return None
        
        # Determine order parameters
        side = "buy" if consensus.consensus_direction == "BUY" else "sell"
        
        # Get position size from risk assessment
        if consensus.risk_assessment:
            size = consensus.risk_assessment.position_size
            leverage = consensus.risk_assessment.leverage
        else:
            # Fallback to minimum size
            size = 0.001  # Minimum BTC size
            leverage = 1.0
        
        # Get order type from execution plan
        if consensus.execution_plan:
            order_type = OrderType.MARKET if consensus.execution_plan.entry_type == "market" else OrderType.LIMIT
            limit_price = consensus.execution_plan.limit_price
        else:
            order_type = OrderType.MARKET
            limit_price = None
        
        # Execute based on mode
        if self.live_mode:
            order = await self._execute_live(side, size, order_type, limit_price, leverage)
        else:
            order = await self._execute_paper(side, size, order_type, current_price, leverage)
        
        # Record trade with risk manager
        if order and order.status == OrderStatus.FILLED:
            self.risk_manager.record_trade()
        
        return order
    
    async def _execute_paper(
        self,
        side: str,
        size: float,
        order_type: OrderType,
        current_price: float,
        leverage: float,
    ) -> Order:
        """Execute paper trade."""
        order_id = self._generate_order_id()
        
        # Simulate fill
        fill_price = current_price
        if order_type == OrderType.MARKET:
            # Add simulated slippage (0.05%)
            slippage = 0.0005 if side == "buy" else -0.0005
            fill_price = current_price * (1 + slippage)
        
        order = Order(
            id=order_id,
            symbol=self.symbol,
            side=side,
            order_type=order_type,
            size=size,
            price=fill_price,
            status=OrderStatus.FILLED,
            filled_size=size,
            filled_price=fill_price,
        )
        
        # Update paper account
        position_value = size * fill_price
        margin_required = position_value / leverage
        
        if margin_required > self.paper_account.balance:
            order.status = OrderStatus.REJECTED
            self._logger.warning(
                "insufficient_margin",
                required=margin_required,
                available=self.paper_account.balance,
            )
            return order
        
        # Create or update position
        position_key = f"{self.symbol}_{side}"
        
        if position_key in self.paper_account.positions:
            # Average into existing position
            existing = self.paper_account.positions[position_key]
            new_size = existing.size + size
            new_entry = (
                (existing.entry_price * existing.size + fill_price * size) / new_size
            )
            existing.size = new_size
            existing.entry_price = new_entry
        else:
            # New position
            self.paper_account.positions[position_key] = Position(
                symbol=self.symbol,
                side="long" if side == "buy" else "short",
                size=size,
                entry_price=fill_price,
                current_price=fill_price,
                leverage=leverage,
                unrealized_pnl=0.0,
                timestamp=datetime.utcnow(),
            )
        
        # Deduct margin
        self.paper_account.balance -= margin_required
        self.paper_account.orders.append(order)
        
        # Log trade
        self.paper_account.trade_history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "order_id": order_id,
            "side": side,
            "size": size,
            "price": fill_price,
            "type": "paper",
        })
        
        self._logger.info(
            "paper_trade_executed",
            order_id=order_id,
            side=side,
            size=size,
            price=fill_price,
            new_balance=self.paper_account.balance,
        )
        
        return order
    
    async def _execute_live(
        self,
        side: str,
        size: float,
        order_type: OrderType,
        limit_price: Optional[float],
        leverage: float,
    ) -> Order:
        """Execute live trade on exchange."""
        if not self._exchange:
            raise RuntimeError("Exchange not initialized. Call initialize() first.")
        
        order_id = self._generate_order_id()
        start_time = datetime.utcnow()
        
        try:
            # Set leverage
            await self._exchange.set_leverage(int(leverage), self.symbol)
            
            # Create order params
            params = {}
            
            if order_type == OrderType.MARKET:
                exchange_order = await self._exchange.create_order(
                    symbol=self.symbol,
                    type="market",
                    side=side,
                    amount=size,
                    params=params,
                )
            else:
                if not limit_price:
                    raise ValueError("Limit price required for limit orders")
                exchange_order = await self._exchange.create_order(
                    symbol=self.symbol,
                    type="limit",
                    side=side,
                    amount=size,
                    price=limit_price,
                    params=params,
                )
            
            latency_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            order = Order(
                id=order_id,
                symbol=self.symbol,
                side=side,
                order_type=order_type,
                size=size,
                price=limit_price,
                status=OrderStatus.FILLED if exchange_order["status"] == "closed" else OrderStatus.PENDING,
                filled_size=exchange_order.get("filled", 0),
                filled_price=exchange_order.get("average", 0),
                exchange_order_id=exchange_order["id"],
            )
            
            self._logger.info(
                "live_trade_executed",
                order_id=order_id,
                exchange_order_id=exchange_order["id"],
                side=side,
                size=size,
                status=order.status.value,
                latency_ms=latency_ms,
            )
            
            return order
            
        except Exception as e:
            self._logger.error("live_trade_failed", error=str(e))
            return Order(
                id=order_id,
                symbol=self.symbol,
                side=side,
                order_type=order_type,
                size=size,
                price=limit_price,
                status=OrderStatus.REJECTED,
            )
    
    async def close_position(
        self,
        position_key: str,
        current_price: float,
    ) -> Optional[Order]:
        """Close an open position."""
        if self.live_mode:
            # Live position closing
            position = await self._get_live_position()
            if not position:
                return None
            
            side = "sell" if position["side"] == "long" else "buy"
            return await self._execute_live(
                side=side,
                size=abs(position["contracts"]),
                order_type=OrderType.MARKET,
                limit_price=None,
                leverage=1.0,
            )
        else:
            # Paper position closing
            if position_key not in self.paper_account.positions:
                return None
            
            position = self.paper_account.positions[position_key]
            side = "sell" if position.side == "long" else "buy"
            
            order = await self._execute_paper(
                side=side,
                size=position.size,
                order_type=OrderType.MARKET,
                current_price=current_price,
                leverage=1.0,
            )
            
            # Calculate PnL and update balance
            if position.side == "long":
                pnl = (current_price - position.entry_price) * position.size
            else:
                pnl = (position.entry_price - current_price) * position.size
            
            # Return margin + PnL
            margin = (position.size * position.entry_price) / position.leverage
            self.paper_account.balance += margin + pnl
            
            # Remove position
            del self.paper_account.positions[position_key]
            
            self._logger.info(
                "position_closed",
                position=position_key,
                pnl=pnl,
                new_balance=self.paper_account.balance,
            )
            
            return order
    
    async def _get_live_position(self) -> Optional[dict]:
        """Get current live position."""
        if not self._exchange:
            return None
        
        positions = await self._exchange.fetch_positions([self.symbol])
        for pos in positions:
            if pos["contracts"] != 0:
                return pos
        return None
    
    def update_paper_positions(self, current_price: float) -> None:
        """Update paper position mark prices and unrealized PnL."""
        for key, position in self.paper_account.positions.items():
            position.current_price = current_price
            
            if position.side == "long":
                position.unrealized_pnl = (
                    (current_price - position.entry_price) * position.size
                )
            else:
                position.unrealized_pnl = (
                    (position.entry_price - current_price) * position.size
                )
    
    def get_account_summary(self) -> dict:
        """Get current account summary."""
        return {
            "mode": "live" if self.live_mode else "paper",
            "balance": self.paper_account.balance,
            "equity": self.paper_account.equity,
            "pnl_percent": self.paper_account.pnl_percent,
            "open_positions": len(self.paper_account.positions),
            "total_trades": len(self.paper_account.trade_history),
        }
