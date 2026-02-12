#!/usr/bin/env python3
"""
NexusTrade - AI Trading Agent Swarm
====================================

Entry point for the trading system using multiple AI agents
with weighted consensus voting.

Usage:
    python main.py                    # Paper trading (default)
    python main.py --live             # Live trading (requires LIVE_MODE=true)  
    python main.py --health-check     # Check API connectivity
    python main.py --backtest         # Run backtest on sample data
"""

import os
import sys
import asyncio
import signal
from datetime import datetime
from typing import Optional

import click
import structlog
import yaml
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.dev.ConsoleRenderer(colors=True),
    ],
    wrapper_class=structlog.stdlib.BoundLogger,
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(),
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()


def load_config() -> dict:
    """Load configuration from YAML files."""
    config_dir = os.path.join(os.path.dirname(__file__), 'config')
    
    # Load settings
    settings_path = os.path.join(config_dir, 'settings.yaml')
    with open(settings_path, 'r') as f:
        settings = yaml.safe_load(f)
    
    # Load agent configs
    agents_path = os.path.join(config_dir, 'agents.yaml')
    with open(agents_path, 'r') as f:
        agents = yaml.safe_load(f)
    
    return {**settings, 'agents': agents}


async def create_swarm(config: dict):
    """Create and initialize the agent swarm."""
    from agents import (
        TechnicalAnalystAgent,
        SentimentOracleAgent,
        RiskGuardianAgent,
        ExecutionOptimizerAgent,
    )
    from core import SwarmOrchestrator, RiskManager, TradeExecutor
    from core.swarm_orchestrator import SwarmConfig
    from data import MarketDataProvider, Database
    
    agents_config = config['agents']
    
    # Initialize agents
    ta_agent = TechnicalAnalystAgent(
        system_prompt=agents_config['technical_analyst']['system_prompt'],
        weight=agents_config['technical_analyst']['weight'],
    )
    
    so_agent = SentimentOracleAgent(
        system_prompt=agents_config['sentiment_oracle']['system_prompt'],
        weight=agents_config['sentiment_oracle']['weight'],
    )
    
    rg_agent = RiskGuardianAgent(
        system_prompt=agents_config['risk_guardian']['system_prompt'],
        weight=agents_config['risk_guardian']['weight'],
        max_risk_per_trade=config['risk']['max_risk_per_trade'],
        max_leverage=config['risk']['max_leverage'],
        max_portfolio_heat=config['risk']['max_portfolio_heat'],
        max_daily_trades=config['risk']['max_daily_trades'],
        min_atr=config['risk']['min_atr_threshold'],
    )
    
    eo_agent = ExecutionOptimizerAgent(
        system_prompt=agents_config['execution_optimizer']['system_prompt'],
        weight=agents_config['execution_optimizer']['weight'],
    )
    
    # Create swarm orchestrator
    swarm_config = SwarmConfig(
        consensus_threshold=config['consensus']['threshold'],
        weights=config['consensus']['weights'],
    )
    
    orchestrator = SwarmOrchestrator(
        technical_agent=ta_agent,
        sentiment_agent=so_agent,
        risk_agent=rg_agent,
        execution_agent=eo_agent,
        config=swarm_config,
    )
    
    # Initialize market data
    market_data = MarketDataProvider(
        exchange_id=config['exchange']['name'],
        symbol=config['exchange']['symbol'],
        testnet=config['exchange'].get('testnet', True),
    )
    await market_data.initialize()
    
    # Initialize executor
    risk_manager = RiskManager()
    executor = TradeExecutor(
        symbol=config['exchange']['symbol'],
        risk_manager=risk_manager,
        paper_balance=config['trading']['paper_balance'],
    )
    await executor.initialize()
    
    # Initialize database
    database = Database(config['database']['path'])
    await database.initialize()
    
    return {
        'orchestrator': orchestrator,
        'market_data': market_data,
        'executor': executor,
        'database': database,
        'risk_manager': risk_manager,
    }


async def trading_loop(components: dict, config: dict):
    """Main trading loop."""
    orchestrator = components['orchestrator']
    market_data = components['market_data']
    executor = components['executor']
    database = components['database']
    
    refresh_interval = config['data']['refresh_interval']
    
    logger.info(
        "starting_trading_loop",
        mode="live" if executor.live_mode else "paper",
        interval=refresh_interval,
    )
    
    iteration = 0
    running = True
    
    def signal_handler(sig, frame):
        nonlocal running
        logger.info("shutdown_signal_received")
        running = False
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        while running:
            iteration += 1
            start_time = datetime.utcnow()
            
            logger.info("iteration_start", iteration=iteration)
            
            try:
                # Build market context
                market_context = await market_data.build_market_context()
                
                # Add account info for risk agent
                summary = executor.get_account_summary()
                market_context.update({
                    'account_balance': summary['balance'],
                    'current_positions': list(executor.paper_account.positions.values()),
                    'unrealized_pnl': sum(
                        p.unrealized_pnl 
                        for p in executor.paper_account.positions.values()
                    ),
                    'daily_trade_count': components['risk_manager'].get_daily_trade_count(),
                    'historical_win_rate': 0.5,  # TODO: Calculate from database
                    'avg_win_ratio': 1.5,
                    'avg_loss_ratio': 1.0,
                })
                
                # Get swarm consensus
                consensus = await orchestrator.evaluate_market(market_context)
                
                # Execute trade if approved
                if consensus.should_execute:
                    current_price = market_context['current_price']
                    order = await executor.execute_trade(consensus, current_price)
                    
                    if order:
                        # Log to database
                        from data import TradeLog, AgentVote
                        
                        trade_log = TradeLog(
                            symbol=config['exchange']['symbol'],
                            direction=consensus.consensus_direction,
                            entry_price=order.filled_price,
                            size=order.size,
                            leverage=consensus.risk_assessment.leverage if consensus.risk_assessment else 1.0,
                            stop_loss=consensus.risk_assessment.stop_loss if consensus.risk_assessment else None,
                            consensus_score=consensus.consensus_score,
                            risk_approved=consensus.risk_approved,
                        )
                        trade_id = await database.log_trade(trade_log)
                        
                        # Log agent votes
                        for agent_name, score in consensus.weighted_scores.items():
                            vote = AgentVote(
                                trade_id=trade_id,
                                agent_name=agent_name,
                                signal=consensus.consensus_direction,
                                confidence=abs(consensus.raw_scores.get(agent_name, 0)),
                                weight=config['consensus']['weights'].get(agent_name, 0),
                                weighted_score=score,
                                latency_ms=consensus.agent_latencies.get(agent_name, 0),
                            )
                            await database.log_agent_vote(vote)
                        
                        logger.info(
                            "trade_executed",
                            trade_id=trade_id,
                            direction=consensus.consensus_direction,
                            price=order.filled_price,
                        )
                else:
                    logger.info(
                        "no_trade",
                        reason=consensus.rejection_reason,
                        score=consensus.consensus_score,
                    )
                
                # Update paper positions with current price
                executor.update_paper_positions(market_context['current_price'])
                
                # Log equity snapshot
                from data import EquitySnapshot
                snapshot = EquitySnapshot(
                    balance=executor.paper_account.balance,
                    equity=executor.paper_account.equity,
                    unrealized_pnl=sum(
                        p.unrealized_pnl 
                        for p in executor.paper_account.positions.values()
                    ),
                    open_positions=len(executor.paper_account.positions),
                )
                await database.log_equity(snapshot)
                
                # Print status
                elapsed = (datetime.utcnow() - start_time).total_seconds()
                logger.info(
                    "iteration_complete",
                    iteration=iteration,
                    elapsed_seconds=elapsed,
                    balance=executor.paper_account.balance,
                    equity=executor.paper_account.equity,
                    pnl_percent=executor.paper_account.pnl_percent,
                )
                
            except Exception as e:
                logger.error("iteration_error", error=str(e), iteration=iteration)
            
            # Wait for next iteration
            if running:
                await asyncio.sleep(refresh_interval)
    
    finally:
        logger.info("trading_loop_stopped")
        await market_data.close()
        await executor.close()


async def health_check(config: dict):
    """Check connectivity to all services."""
    logger.info("running_health_check")
    
    components = await create_swarm(config)
    orchestrator = components['orchestrator']
    
    results = await orchestrator.health_check()
    
    all_healthy = all(results.values())
    
    for agent, healthy in results.items():
        status = "✓ OK" if healthy else "✗ FAILED"
        logger.info(f"  {agent}: {status}")
    
    # Clean up
    await components['market_data'].close()
    await components['executor'].close()
    
    return all_healthy


async def run_backtest():
    """Run backtest on sample data."""
    from tests.backtest import run_sample_backtest
    
    logger.info("running_backtest")
    result = await run_sample_backtest()
    
    return result


@click.command()
@click.option('--live', is_flag=True, help='Enable live trading mode')
@click.option('--health-check', 'health', is_flag=True, help='Run health check only')
@click.option('--backtest', is_flag=True, help='Run backtest on sample data')
@click.option('--config', 'config_path', default=None, help='Path to config file')
def main(live: bool, health: bool, backtest: bool, config_path: Optional[str]):
    """NexusTrade - AI Trading Agent Swarm"""
    
    # Set live mode
    if live:
        os.environ['LIVE_MODE'] = 'true'
        logger.warning("LIVE TRADING MODE ENABLED", mode="LIVE")
    
    # Load configuration
    try:
        config = load_config()
    except FileNotFoundError as e:
        logger.error("config_not_found", error=str(e))
        sys.exit(1)
    
    # Run selected mode
    if health:
        healthy = asyncio.run(health_check(config))
        sys.exit(0 if healthy else 1)
    
    elif backtest:
        asyncio.run(run_backtest())
        sys.exit(0)
    
    else:
        # Main trading loop
        async def run():
            components = await create_swarm(config)
            await trading_loop(components, config)
        
        try:
            asyncio.run(run())
        except KeyboardInterrupt:
            logger.info("shutdown_complete")


if __name__ == "__main__":
    main()
