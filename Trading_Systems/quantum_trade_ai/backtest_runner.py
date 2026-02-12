"""
Backtest Runner v3.0
Tests QuantumTradingMaster v3.0 across multiple market scenarios.
Reports: PnL, Win Rate, Sharpe Ratio, Max Drawdown, Avg Win/Loss.
"""

import asyncio
import sys
import os
import json
from datetime import datetime
import numpy as np

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.quantum_engine.master_engine import QuantumTradingMaster
from src.market.universal_adapter import AssetClass


def generate_market_data(scenario: str, n_bars: int = 1000, start_price: float = 100.0):
    """Generate synthetic tick data for different market scenarios."""
    prices = []
    volumes = []
    price = start_price

    if scenario == "bull":
        # Strong uptrend with pullbacks
        for i in range(n_bars):
            trend = 0.08
            vol = 0.15
            # Add some pullbacks every ~100 bars
            if 80 < (i % 150) < 100:
                trend = -0.04
            change = np.random.normal(trend, vol)
            price = max(price + change, 1.0)
            prices.append(price)
            # Volume spike on trend moves
            base_vol = np.random.lognormal(0, 0.3) * 2.0
            if abs(change) > 0.3:
                base_vol *= 2.5  # Volume confirms big moves
            volumes.append(base_vol)

    elif scenario == "bear":
        # Downtrend
        for i in range(n_bars):
            trend = -0.06
            vol = 0.15
            if 80 < (i % 150) < 100:
                trend = 0.03  # Relief rallies
            change = np.random.normal(trend, vol)
            price = max(price + change, 1.0)
            prices.append(price)
            base_vol = np.random.lognormal(0, 0.3) * 2.0
            if abs(change) > 0.3:
                base_vol *= 2.5
            volumes.append(base_vol)

    elif scenario == "sideways":
        # Range-bound / choppy
        mean_price = start_price
        for i in range(n_bars):
            # Mean reversion around start price
            reversion = (mean_price - price) * 0.02
            change = np.random.normal(reversion, 0.2)
            price = max(price + change, 1.0)
            prices.append(price)
            volumes.append(np.random.lognormal(0, 0.3) * 1.5)

    else:
        raise ValueError(f"Unknown scenario: {scenario}")

    # Build ticks
    ticks = []
    start_time = datetime.now().timestamp() * 1000
    for i in range(len(prices)):
        ticks.append({
            'T': start_time + (i * 60000),
            'p': prices[i],
            'q': volumes[i],
            'm': np.random.choice([True, False]),
            'b': prices[i] - 0.01,
            'a': prices[i] + 0.01
        })

    return ticks, prices


def calculate_metrics(trades, initial_capital, final_equity, equity_curve):
    """Calculate performance metrics."""
    metrics = {}

    metrics['total_trades'] = len(trades)
    metrics['initial_capital'] = initial_capital
    metrics['final_equity'] = final_equity
    metrics['total_pnl'] = final_equity - initial_capital
    metrics['total_return_pct'] = ((final_equity - initial_capital) / initial_capital) * 100

    if not trades:
        metrics['win_rate'] = 0
        metrics['avg_win'] = 0
        metrics['avg_loss'] = 0
        metrics['sharpe_ratio'] = 0
        metrics['max_drawdown_pct'] = 0
        metrics['profit_factor'] = 0
        return metrics

    # Compute PnL per round-trip trade
    pnls = []
    for t in trades:
        pnls.append(t.get('pnl', 0))

    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]

    metrics['wins'] = len(wins)
    metrics['losses'] = len(losses)
    metrics['win_rate'] = len(wins) / len(pnls) * 100 if pnls else 0
    metrics['avg_win'] = np.mean(wins) if wins else 0
    metrics['avg_loss'] = np.mean(losses) if losses else 0
    metrics['profit_factor'] = abs(sum(wins) / sum(losses)) if losses else float('inf')

    # Sharpe Ratio (annualized, assuming 1-min bars)
    if len(equity_curve) > 1:
        returns = np.diff(equity_curve) / equity_curve[:-1]
        returns = returns[np.isfinite(returns)]
        if len(returns) > 0 and np.std(returns) > 0:
            # Annualize: sqrt(525600) for minute bars
            metrics['sharpe_ratio'] = (np.mean(returns) / np.std(returns)) * np.sqrt(525600)
        else:
            metrics['sharpe_ratio'] = 0
    else:
        metrics['sharpe_ratio'] = 0

    # Max Drawdown
    peak = equity_curve[0]
    max_dd = 0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd = (peak - eq) / peak
        if dd > max_dd:
            max_dd = dd
    metrics['max_drawdown_pct'] = max_dd * 100

    return metrics


async def run_scenario(scenario: str, engine: QuantumTradingMaster, capital: float = 100000.0):
    """Run a single backtest scenario."""
    print(f"\n{'='*60}")
    print(f"📊 Scenario: {scenario.upper()} MARKET")
    print(f"{'='*60}")

    ticks, prices = generate_market_data(scenario, n_bars=1000, start_price=100.0)
    print(f"  Generated {len(ticks)} ticks | Start: ${prices[0]:.2f} → End: ${prices[-1]:.2f}")

    portfolio = {
        'capital': capital,
        'positions': 0.0,
        'avg_entry': 0.0,
        'trades': [],       # Completed round-trip trades
        'open_trade': None,  # Currently open trade
    }

    equity_curve = [capital]

    for i, tick in enumerate(ticks):
        decision = await engine.process_tick(tick, "TEST-USDT", AssetClass.CRYPTO_SPOT)

        if decision and decision.action != "HOLD" and decision.size > 0:

            if decision.action == "BUY":
                if portfolio['positions'] < 0:
                    # Close short first
                    close_pnl = (portfolio['avg_entry'] - tick['p']) * abs(portfolio['positions'])
                    portfolio['capital'] += close_pnl + abs(portfolio['positions']) * portfolio['avg_entry']
                    portfolio['trades'].append({
                        'type': 'SHORT_CLOSE', 'pnl': close_pnl,
                        'entry': portfolio['avg_entry'], 'exit': tick['p'],
                        'size': abs(portfolio['positions']), 'bar': i
                    })
                    if close_pnl > 0:
                        print(f"  ✅ [CLOSE SHORT] bar {i} @ ${tick['p']:.2f} | PnL: ${close_pnl:+.2f}")
                    else:
                        print(f"  ❌ [CLOSE SHORT] bar {i} @ ${tick['p']:.2f} | PnL: ${close_pnl:+.2f}")
                    portfolio['positions'] = 0
                    portfolio['avg_entry'] = 0

                if portfolio['positions'] == 0:
                    # Open long
                    cost = decision.size * tick['p']
                    if cost <= portfolio['capital']:
                        portfolio['positions'] = decision.size
                        portfolio['avg_entry'] = tick['p']
                        portfolio['capital'] -= cost
                        print(f"  🟢 [BUY] bar {i} @ ${tick['p']:.2f} | Size: {decision.size:.4f} | Conf: {decision.confidence:.2f}")

            elif decision.action == "SELL":
                if portfolio['positions'] > 0:
                    # Close long first
                    close_pnl = (tick['p'] - portfolio['avg_entry']) * portfolio['positions']
                    portfolio['capital'] += portfolio['positions'] * tick['p']
                    portfolio['trades'].append({
                        'type': 'LONG_CLOSE', 'pnl': close_pnl,
                        'entry': portfolio['avg_entry'], 'exit': tick['p'],
                        'size': portfolio['positions'], 'bar': i
                    })
                    if close_pnl > 0:
                        print(f"  ✅ [CLOSE LONG] bar {i} @ ${tick['p']:.2f} | PnL: ${close_pnl:+.2f}")
                    else:
                        print(f"  ❌ [CLOSE LONG] bar {i} @ ${tick['p']:.2f} | PnL: ${close_pnl:+.2f}")
                    portfolio['positions'] = 0
                    portfolio['avg_entry'] = 0

                if portfolio['positions'] == 0:
                    # Open short (collateralized)
                    collateral = decision.size * tick['p']
                    if collateral <= portfolio['capital']:
                        portfolio['positions'] = -decision.size
                        portfolio['avg_entry'] = tick['p']
                        portfolio['capital'] -= collateral
                        print(f"  🔴 [SELL SHORT] bar {i} @ ${tick['p']:.2f} | Size: {decision.size:.4f} | Conf: {decision.confidence:.2f}")

        # Mark to market
        if portfolio['positions'] > 0:
            mtm = portfolio['capital'] + portfolio['positions'] * tick['p']
        elif portfolio['positions'] < 0:
            mtm = portfolio['capital'] + abs(portfolio['positions']) * (2 * portfolio['avg_entry'] - tick['p'])
        else:
            mtm = portfolio['capital']

        equity_curve.append(mtm)

    # Final liquidation
    if portfolio['positions'] > 0:
        final_pnl = (ticks[-1]['p'] - portfolio['avg_entry']) * portfolio['positions']
        portfolio['capital'] += portfolio['positions'] * ticks[-1]['p']
        portfolio['trades'].append({
            'type': 'FINAL_CLOSE_LONG', 'pnl': final_pnl,
            'entry': portfolio['avg_entry'], 'exit': ticks[-1]['p'],
            'size': portfolio['positions'], 'bar': len(ticks) - 1
        })
        portfolio['positions'] = 0
    elif portfolio['positions'] < 0:
        final_pnl = (portfolio['avg_entry'] - ticks[-1]['p']) * abs(portfolio['positions'])
        portfolio['capital'] += abs(portfolio['positions']) * portfolio['avg_entry'] + final_pnl
        portfolio['trades'].append({
            'type': 'FINAL_CLOSE_SHORT', 'pnl': final_pnl,
            'entry': portfolio['avg_entry'], 'exit': ticks[-1]['p'],
            'size': abs(portfolio['positions']), 'bar': len(ticks) - 1
        })
        portfolio['positions'] = 0

    final_equity = portfolio['capital']
    metrics = calculate_metrics(portfolio['trades'], capital, final_equity, equity_curve)

    # Print results
    print(f"\n{'─'*40}")
    print(f"  {'Metric':<25} {'Value':>15}")
    print(f"  {'─'*40}")
    pnl_emoji = "🟢" if metrics['total_pnl'] >= 0 else "🔴"
    print(f"  {pnl_emoji} {'Total PnL':<23} ${metrics['total_pnl']:>+14,.2f}")
    print(f"  {'Return':<25} {metrics['total_return_pct']:>+14.2f}%")
    print(f"  {'Total Trades':<25} {metrics['total_trades']:>15}")
    print(f"  {'Wins / Losses':<25} {metrics.get('wins',0):>7} / {metrics.get('losses',0):>6}")
    print(f"  {'Win Rate':<25} {metrics['win_rate']:>14.1f}%")
    print(f"  {'Profit Factor':<25} {metrics['profit_factor']:>15.2f}")
    print(f"  {'Sharpe Ratio':<25} {metrics['sharpe_ratio']:>15.2f}")
    print(f"  {'Max Drawdown':<25} {metrics['max_drawdown_pct']:>14.2f}%")

    return metrics


async def run_backtest():
    print("🚀 QuantumTrade-AI v3.0 — Multi-Scenario Backtest")
    print("=" * 60)

    # Load config
    config_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(config_dir, "config", "quantum_trading_config.yaml")

    capital = 100000.0

    results = {}
    for scenario in ["bull", "bear", "sideways"]:
        # Fresh engine per scenario (clean state)
        engine = QuantumTradingMaster(config_path if os.path.exists(config_path) else None)
        metrics = await run_scenario(scenario, engine, capital)
        results[scenario] = metrics

    # Summary
    print(f"\n\n{'='*60}")
    print(f"📋 SUMMARY — All Scenarios")
    print(f"{'='*60}")
    print(f"  {'Scenario':<12} {'PnL':>12} {'Return':>8} {'Win%':>7} {'Trades':>7} {'Sharpe':>8} {'MaxDD':>8}")
    print(f"  {'─'*62}")
    for s, m in results.items():
        emoji = "🟢" if m['total_pnl'] >= 0 else "🔴"
        print(f"  {emoji} {s:<10} ${m['total_pnl']:>+10,.0f} {m['total_return_pct']:>+7.1f}% {m['win_rate']:>6.1f}% {m['total_trades']:>7} {m['sharpe_ratio']:>8.2f} {m['max_drawdown_pct']:>7.1f}%")

    # Engine stats from last run
    print(f"\n🧠 Engine Stats (last scenario):")
    stats = engine.get_performance_stats()
    for k, v in stats.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")
        else:
            print(f"  {k}: {v}")


if __name__ == "__main__":
    asyncio.run(run_backtest())
