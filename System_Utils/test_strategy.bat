@echo off
echo Running Strategy Backtest on Bitcoin (Last 30 Days)...
echo This will simulate the Kimi Agent logic on historical data to prove performance.
cd trading_system
python -u backtest.py
pause
