import pandas as pd
import numpy as np

def calculate_metrics(results: pd.DataFrame) -> dict:
    """Calculates performance metrics from backtest results."""
    if results.empty:
        return {}
        
    equity = results['equity']
    returns = results['strat_returns'].dropna()
    
    total_return = (equity.iloc[-1] / equity.iloc[0]) - 1
    
    # Annualized Sharpe (Assuming daily data, 252 days)
    # Risk-free rate assumed 0 for simplicity
    sharpe = 0
    if returns.std() != 0:
        sharpe = np.sqrt(252) * returns.mean() / returns.std()
        
    max_dd = results['drawdown'].min()
    
    # Win Rate (positive returns vs non-zero returns)
    trades = returns[returns != 0]
    win_rate = (trades > 0).mean() if not trades.empty else 0
    
    return {
        'total_return': total_return,
        'sharpe_ratio': sharpe,
        'max_drawdown': max_dd,
        'win_rate': win_rate,
        'num_trades': len(trades)
    }
