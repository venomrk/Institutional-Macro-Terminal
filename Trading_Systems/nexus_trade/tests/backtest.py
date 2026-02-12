"""
Backtesting Module for NexusTrade

Walk-forward testing framework for evaluating trading strategies.
"""

import asyncio
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import json

import structlog
import pandas as pd
import numpy as np

logger = structlog.get_logger()


@dataclass
class BacktestTrade:
    """Trade executed during backtest."""
    entry_time: datetime
    exit_time: Optional[datetime] = None
    direction: str = ""  # BUY or SELL
    entry_price: float = 0.0
    exit_price: float = 0.0
    size: float = 0.0
    pnl: float = 0.0
    pnl_percent: float = 0.0
    consensus_score: float = 0.0


@dataclass
class BacktestResult:
    """Results from a backtest run."""
    start_date: str
    end_date: str
    initial_balance: float
    final_balance: float
    total_return: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    profit_factor: float
    max_drawdown: float
    sharpe_ratio: float
    trades: List[BacktestTrade] = field(default_factory=list)
    equity_curve: List[Dict] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        return {
            "period": f"{self.start_date} to {self.end_date}",
            "initial_balance": self.initial_balance,
            "final_balance": self.final_balance,
            "total_return": f"{self.total_return:.2f}%",
            "total_trades": self.total_trades,
            "winning_trades": self.winning_trades,
            "losing_trades": self.losing_trades,
            "win_rate": f"{self.win_rate*100:.2f}%",
            "profit_factor": f"{self.profit_factor:.2f}",
            "max_drawdown": f"{self.max_drawdown:.2f}%",
            "sharpe_ratio": f"{self.sharpe_ratio:.2f}",
        }


class Backtester:
    """
    Walk-forward backtesting engine.
    
    Features:
    - Historical data replay
    - Simulated AI agent decisions (using cached responses or rules)
    - Performance metrics calculation
    - Equity curve generation
    """
    
    def __init__(
        self,
        initial_balance: float = 10000.0,
        max_risk_per_trade: float = 0.02,
        consensus_threshold: float = 0.75,
    ):
        self.initial_balance = initial_balance
        self.max_risk_per_trade = max_risk_per_trade
        self.consensus_threshold = consensus_threshold
        self._logger = logger.bind(component="Backtester")
    
    async def run(
        self,
        historical_data: pd.DataFrame,
        signal_generator: Optional[callable] = None,
    ) -> BacktestResult:
        """
        Run backtest on historical data.
        
        Args:
            historical_data: DataFrame with OHLCV + signals
                Required columns: timestamp, open, high, low, close, volume
                Optional columns: signal (-1, 0, 1), confidence
            signal_generator: Optional async function to generate signals
                If None, uses 'signal' column from data
                
        Returns:
            BacktestResult with performance metrics
        """
        self._logger.info(
            "starting_backtest",
            rows=len(historical_data),
            start=historical_data['timestamp'].iloc[0],
            end=historical_data['timestamp'].iloc[-1],
        )
        
        # Initialize state
        balance = self.initial_balance
        position = None
        trades: List[BacktestTrade] = []
        equity_curve: List[Dict] = []
        
        # Iterate through data
        for i, row in historical_data.iterrows():
            current_time = row['timestamp']
            current_price = row['close']
            
            # Get signal
            if signal_generator:
                signal, confidence = await signal_generator(historical_data.iloc[:i+1])
            else:
                signal = row.get('signal', 0)
                confidence = row.get('confidence', 0.5)
            
            # Update position value
            if position:
                if position['direction'] == 'BUY':
                    unrealized = (current_price - position['entry_price']) * position['size']
                else:
                    unrealized = (position['entry_price'] - current_price) * position['size']
                
                # Check for stop loss or take profit
                should_close = False
                if position['stop_loss']:
                    if position['direction'] == 'BUY' and current_price <= position['stop_loss']:
                        should_close = True
                    elif position['direction'] == 'SELL' and current_price >= position['stop_loss']:
                        should_close = True
                
                if should_close or (signal != 0 and signal != position['signal']):
                    # Close position
                    trade = self._close_position(position, current_price, current_time)
                    trades.append(trade)
                    balance += trade.pnl
                    position = None
            
            # Open new position
            if position is None and signal != 0 and confidence >= 0.5:
                position = self._open_position(
                    direction='BUY' if signal > 0 else 'SELL',
                    entry_price=current_price,
                    entry_time=current_time,
                    balance=balance,
                    confidence=confidence,
                )
            
            # Record equity
            equity = balance
            if position:
                if position['direction'] == 'BUY':
                    equity += (current_price - position['entry_price']) * position['size']
                else:
                    equity += (position['entry_price'] - current_price) * position['size']
            
            equity_curve.append({
                'timestamp': str(current_time),
                'balance': balance,
                'equity': equity,
            })
        
        # Close any remaining position
        if position:
            final_price = historical_data['close'].iloc[-1]
            final_time = historical_data['timestamp'].iloc[-1]
            trade = self._close_position(position, final_price, final_time)
            trades.append(trade)
            balance += trade.pnl
        
        # Calculate metrics
        result = self._calculate_metrics(
            trades=trades,
            equity_curve=equity_curve,
            initial_balance=self.initial_balance,
            final_balance=balance,
            start_date=str(historical_data['timestamp'].iloc[0]),
            end_date=str(historical_data['timestamp'].iloc[-1]),
        )
        
        self._logger.info(
            "backtest_complete",
            total_return=result.total_return,
            win_rate=result.win_rate,
            trades=result.total_trades,
        )
        
        return result
    
    def _open_position(
        self,
        direction: str,
        entry_price: float,
        entry_time: datetime,
        balance: float,
        confidence: float,
    ) -> dict:
        """Open a new position."""
        # Calculate position size based on risk
        risk_amount = balance * self.max_risk_per_trade
        stop_distance = entry_price * 0.02  # 2% stop loss
        size = risk_amount / stop_distance
        
        stop_loss = (
            entry_price * 0.98 if direction == 'BUY'
            else entry_price * 1.02
        )
        
        return {
            'direction': direction,
            'signal': 1 if direction == 'BUY' else -1,
            'entry_price': entry_price,
            'entry_time': entry_time,
            'size': size,
            'stop_loss': stop_loss,
            'confidence': confidence,
        }
    
    def _close_position(
        self,
        position: dict,
        exit_price: float,
        exit_time: datetime,
    ) -> BacktestTrade:
        """Close a position and return trade record."""
        if position['direction'] == 'BUY':
            pnl = (exit_price - position['entry_price']) * position['size']
        else:
            pnl = (position['entry_price'] - exit_price) * position['size']
        
        pnl_percent = (pnl / (position['entry_price'] * position['size'])) * 100
        
        return BacktestTrade(
            entry_time=position['entry_time'],
            exit_time=exit_time,
            direction=position['direction'],
            entry_price=position['entry_price'],
            exit_price=exit_price,
            size=position['size'],
            pnl=pnl,
            pnl_percent=pnl_percent,
            consensus_score=position.get('confidence', 0),
        )
    
    def _calculate_metrics(
        self,
        trades: List[BacktestTrade],
        equity_curve: List[Dict],
        initial_balance: float,
        final_balance: float,
        start_date: str,
        end_date: str,
    ) -> BacktestResult:
        """Calculate performance metrics from trade results."""
        if not trades:
            return BacktestResult(
                start_date=start_date,
                end_date=end_date,
                initial_balance=initial_balance,
                final_balance=final_balance,
                total_return=0.0,
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0.0,
                profit_factor=0.0,
                max_drawdown=0.0,
                sharpe_ratio=0.0,
                trades=[],
                equity_curve=equity_curve,
            )
        
        # Count wins/losses
        winning = [t for t in trades if t.pnl > 0]
        losing = [t for t in trades if t.pnl < 0]
        
        total_wins = sum(t.pnl for t in winning)
        total_losses = abs(sum(t.pnl for t in losing))
        
        win_rate = len(winning) / len(trades) if trades else 0
        profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
        
        # Calculate max drawdown
        equity_values = [e['equity'] for e in equity_curve]
        max_drawdown = self._calculate_max_drawdown(equity_values)
        
        # Calculate Sharpe ratio (simplified)
        returns = []
        for i in range(1, len(equity_values)):
            r = (equity_values[i] - equity_values[i-1]) / equity_values[i-1]
            returns.append(r)
        
        if returns:
            avg_return = np.mean(returns)
            std_return = np.std(returns)
            sharpe = (avg_return / std_return) * np.sqrt(252) if std_return > 0 else 0
        else:
            sharpe = 0
        
        total_return = ((final_balance - initial_balance) / initial_balance) * 100
        
        return BacktestResult(
            start_date=start_date,
            end_date=end_date,
            initial_balance=initial_balance,
            final_balance=final_balance,
            total_return=total_return,
            total_trades=len(trades),
            winning_trades=len(winning),
            losing_trades=len(losing),
            win_rate=win_rate,
            profit_factor=profit_factor,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe,
            trades=trades,
            equity_curve=equity_curve,
        )
    
    def _calculate_max_drawdown(self, equity: List[float]) -> float:
        """Calculate maximum drawdown percentage."""
        if not equity:
            return 0.0
        
        peak = equity[0]
        max_dd = 0.0
        
        for value in equity:
            if value > peak:
                peak = value
            
            drawdown = (peak - value) / peak * 100
            if drawdown > max_dd:
                max_dd = drawdown
        
        return max_dd
    
    def generate_report(self, result: BacktestResult) -> str:
        """Generate a text report from backtest results."""
        lines = [
            "=" * 60,
            "NEXUSTRADE BACKTEST REPORT",
            "=" * 60,
            f"Period: {result.start_date} to {result.end_date}",
            "",
            "PERFORMANCE SUMMARY",
            "-" * 40,
            f"Initial Balance:  ${result.initial_balance:,.2f}",
            f"Final Balance:    ${result.final_balance:,.2f}",
            f"Total Return:     {result.total_return:+.2f}%",
            "",
            "TRADE STATISTICS",
            "-" * 40,
            f"Total Trades:     {result.total_trades}",
            f"Winning Trades:   {result.winning_trades}",
            f"Losing Trades:    {result.losing_trades}",
            f"Win Rate:         {result.win_rate*100:.2f}%",
            f"Profit Factor:    {result.profit_factor:.2f}",
            "",
            "RISK METRICS",
            "-" * 40,
            f"Max Drawdown:     {result.max_drawdown:.2f}%",
            f"Sharpe Ratio:     {result.sharpe_ratio:.2f}",
            "",
            "=" * 60,
        ]
        
        return "\n".join(lines)


async def run_sample_backtest():
    """Run a sample backtest with synthetic data."""
    import random
    
    # Generate synthetic OHLCV data
    dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='1H')
    
    price = 20000.0
    data = []
    
    for date in dates:
        change = random.gauss(0, 0.002)
        price *= (1 + change)
        
        high = price * (1 + abs(random.gauss(0, 0.001)))
        low = price * (1 - abs(random.gauss(0, 0.001)))
        open_price = price * (1 + random.gauss(0, 0.0005))
        volume = random.uniform(100, 1000)
        
        # Simple signal based on price vs moving average
        signal = 0
        confidence = random.uniform(0.4, 0.9)
        
        data.append({
            'timestamp': date,
            'open': open_price,
            'high': high,
            'low': low,
            'close': price,
            'volume': volume,
            'signal': signal,
            'confidence': confidence,
        })
    
    df = pd.DataFrame(data)
    
    # Add simple trend signal
    df['ma_20'] = df['close'].rolling(20).mean()
    df['signal'] = np.where(
        df['close'] > df['ma_20'], 1,
        np.where(df['close'] < df['ma_20'], -1, 0)
    )
    df = df.dropna()
    
    # Run backtest
    backtester = Backtester(initial_balance=10000.0)
    result = await backtester.run(df)
    
    print(backtester.generate_report(result))
    return result


if __name__ == "__main__":
    asyncio.run(run_sample_backtest())
