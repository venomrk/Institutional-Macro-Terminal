"""
Database Module for NexusTrade

SQLite database for trade logging, agent votes, and analytics.
"""

import os
import json
from typing import List, Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass, asdict

import aiosqlite
import structlog

logger = structlog.get_logger()

# Default database path
DEFAULT_DB_PATH = "data/nexus_trade.db"


@dataclass
class TradeLog:
    """Trade log entry."""
    id: Optional[int] = None
    timestamp: str = ""
    symbol: str = ""
    direction: str = ""  # BUY or SELL
    entry_price: float = 0.0
    exit_price: Optional[float] = None
    size: float = 0.0
    leverage: float = 1.0
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    consensus_score: float = 0.0
    risk_approved: bool = False
    status: str = "open"  # open, closed, cancelled
    pnl: Optional[float] = None
    pnl_percent: Optional[float] = None
    notes: str = ""


@dataclass
class AgentVote:
    """Agent vote record."""
    id: Optional[int] = None
    trade_id: int = 0
    timestamp: str = ""
    agent_name: str = ""
    signal: str = ""  # BUY, SELL, HOLD, approved, rejected
    confidence: float = 0.0
    weight: float = 0.0
    weighted_score: float = 0.0
    raw_response: str = ""  # JSON string
    latency_ms: float = 0.0


@dataclass
class EquitySnapshot:
    """Equity curve data point."""
    id: Optional[int] = None
    timestamp: str = ""
    balance: float = 0.0
    equity: float = 0.0
    unrealized_pnl: float = 0.0
    open_positions: int = 0


class Database:
    """
    SQLite database for trade analytics.
    
    Tracks:
    - Trade history
    - Agent votes per trade
    - Performance metrics
    - Equity curve
    """
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv("DB_PATH", DEFAULT_DB_PATH)
        self._logger = logger.bind(component="Database")
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path) or ".", exist_ok=True)
    
    async def initialize(self) -> None:
        """Create database tables if they don't exist."""
        async with aiosqlite.connect(self.db_path) as db:
            # Trades table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    exit_price REAL,
                    size REAL NOT NULL,
                    leverage REAL DEFAULT 1.0,
                    stop_loss REAL,
                    take_profit REAL,
                    consensus_score REAL NOT NULL,
                    risk_approved INTEGER NOT NULL,
                    status TEXT DEFAULT 'open',
                    pnl REAL,
                    pnl_percent REAL,
                    notes TEXT
                )
            """)
            
            # Agent votes table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS agent_votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id INTEGER NOT NULL,
                    timestamp TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    signal TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    weight REAL NOT NULL,
                    weighted_score REAL NOT NULL,
                    raw_response TEXT,
                    latency_ms REAL,
                    FOREIGN KEY (trade_id) REFERENCES trades(id)
                )
            """)
            
            # Equity curve table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS equity_curve (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    balance REAL NOT NULL,
                    equity REAL NOT NULL,
                    unrealized_pnl REAL,
                    open_positions INTEGER
                )
            """)
            
            # Performance metrics table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    metadata TEXT
                )
            """)
            
            await db.commit()
            self._logger.info("database_initialized", path=self.db_path)
    
    async def log_trade(self, trade: TradeLog) -> int:
        """
        Insert a new trade log.
        
        Returns:
            Trade ID
        """
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO trades (
                    timestamp, symbol, direction, entry_price, exit_price,
                    size, leverage, stop_loss, take_profit, consensus_score,
                    risk_approved, status, pnl, pnl_percent, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                trade.timestamp or datetime.utcnow().isoformat(),
                trade.symbol,
                trade.direction,
                trade.entry_price,
                trade.exit_price,
                trade.size,
                trade.leverage,
                trade.stop_loss,
                trade.take_profit,
                trade.consensus_score,
                int(trade.risk_approved),
                trade.status,
                trade.pnl,
                trade.pnl_percent,
                trade.notes,
            ))
            await db.commit()
            trade_id = cursor.lastrowid
            
            self._logger.info(
                "trade_logged",
                trade_id=trade_id,
                direction=trade.direction,
                symbol=trade.symbol,
            )
            return trade_id
    
    async def update_trade(self, trade_id: int, **updates) -> None:
        """Update an existing trade."""
        if not updates:
            return
        
        set_clause = ", ".join(f"{k} = ?" for k in updates.keys())
        values = list(updates.values()) + [trade_id]
        
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                f"UPDATE trades SET {set_clause} WHERE id = ?",
                values
            )
            await db.commit()
    
    async def log_agent_vote(self, vote: AgentVote) -> int:
        """Insert agent vote record."""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("""
                INSERT INTO agent_votes (
                    trade_id, timestamp, agent_name, signal, confidence,
                    weight, weighted_score, raw_response, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                vote.trade_id,
                vote.timestamp or datetime.utcnow().isoformat(),
                vote.agent_name,
                vote.signal,
                vote.confidence,
                vote.weight,
                vote.weighted_score,
                vote.raw_response,
                vote.latency_ms,
            ))
            await db.commit()
            return cursor.lastrowid
    
    async def log_equity(self, snapshot: EquitySnapshot) -> None:
        """Log equity curve snapshot."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                INSERT INTO equity_curve (
                    timestamp, balance, equity, unrealized_pnl, open_positions
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                snapshot.timestamp or datetime.utcnow().isoformat(),
                snapshot.balance,
                snapshot.equity,
                snapshot.unrealized_pnl,
                snapshot.open_positions,
            ))
            await db.commit()
    
    async def get_trade_history(
        self,
        limit: int = 100,
        status: Optional[str] = None,
    ) -> List[TradeLog]:
        """Get recent trade history."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            query = "SELECT * FROM trades"
            params = []
            
            if status:
                query += " WHERE status = ?"
                params.append(status)
            
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            
            return [
                TradeLog(
                    id=row["id"],
                    timestamp=row["timestamp"],
                    symbol=row["symbol"],
                    direction=row["direction"],
                    entry_price=row["entry_price"],
                    exit_price=row["exit_price"],
                    size=row["size"],
                    leverage=row["leverage"],
                    stop_loss=row["stop_loss"],
                    take_profit=row["take_profit"],
                    consensus_score=row["consensus_score"],
                    risk_approved=bool(row["risk_approved"]),
                    status=row["status"],
                    pnl=row["pnl"],
                    pnl_percent=row["pnl_percent"],
                    notes=row["notes"],
                )
                for row in rows
            ]
    
    async def get_agent_votes_for_trade(self, trade_id: int) -> List[AgentVote]:
        """Get all agent votes for a specific trade."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM agent_votes WHERE trade_id = ?",
                (trade_id,)
            )
            rows = await cursor.fetchall()
            
            return [
                AgentVote(
                    id=row["id"],
                    trade_id=row["trade_id"],
                    timestamp=row["timestamp"],
                    agent_name=row["agent_name"],
                    signal=row["signal"],
                    confidence=row["confidence"],
                    weight=row["weight"],
                    weighted_score=row["weighted_score"],
                    raw_response=row["raw_response"],
                    latency_ms=row["latency_ms"],
                )
                for row in rows
            ]
    
    async def get_performance_stats(self) -> Dict[str, Any]:
        """Calculate overall performance statistics."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            # Total trades
            cursor = await db.execute("SELECT COUNT(*) as count FROM trades")
            total = (await cursor.fetchone())["count"]
            
            # Closed trades with PnL
            cursor = await db.execute("""
                SELECT 
                    COUNT(*) as count,
                    SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as wins,
                    SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losses,
                    SUM(pnl) as total_pnl,
                    AVG(pnl) as avg_pnl,
                    AVG(CASE WHEN pnl > 0 THEN pnl ELSE NULL END) as avg_win,
                    AVG(CASE WHEN pnl < 0 THEN pnl ELSE NULL END) as avg_loss
                FROM trades WHERE status = 'closed'
            """)
            row = await cursor.fetchone()
            
            closed_count = row["count"] or 0
            wins = row["wins"] or 0
            losses = row["losses"] or 0
            
            win_rate = wins / closed_count if closed_count > 0 else 0
            avg_win = abs(row["avg_win"] or 0)
            avg_loss = abs(row["avg_loss"] or 1)
            profit_factor = (wins * avg_win) / (losses * avg_loss) if losses > 0 and avg_loss > 0 else 0
            
            return {
                "total_trades": total,
                "closed_trades": closed_count,
                "wins": wins,
                "losses": losses,
                "win_rate": win_rate,
                "total_pnl": row["total_pnl"] or 0,
                "avg_pnl": row["avg_pnl"] or 0,
                "avg_win": avg_win,
                "avg_loss": avg_loss,
                "profit_factor": profit_factor,
            }
    
    async def get_agent_performance(self) -> Dict[str, Dict]:
        """Get performance statistics per agent."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            
            cursor = await db.execute("""
                SELECT 
                    av.agent_name,
                    COUNT(*) as total_votes,
                    AVG(av.latency_ms) as avg_latency,
                    AVG(av.confidence) as avg_confidence
                FROM agent_votes av
                GROUP BY av.agent_name
            """)
            rows = await cursor.fetchall()
            
            return {
                row["agent_name"]: {
                    "total_votes": row["total_votes"],
                    "avg_latency_ms": row["avg_latency"],
                    "avg_confidence": row["avg_confidence"],
                }
                for row in rows
            }
    
    async def get_equity_curve(
        self,
        limit: int = 1000,
    ) -> List[EquitySnapshot]:
        """Get equity curve data."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM equity_curve ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
            rows = await cursor.fetchall()
            
            return [
                EquitySnapshot(
                    id=row["id"],
                    timestamp=row["timestamp"],
                    balance=row["balance"],
                    equity=row["equity"],
                    unrealized_pnl=row["unrealized_pnl"],
                    open_positions=row["open_positions"],
                )
                for row in reversed(rows)  # Chronological order
            ]
