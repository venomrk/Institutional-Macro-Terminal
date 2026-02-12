# NexusTrade - AI Trading Agent Swarm

A production-ready Python trading system using multiple AI agents (swarm intelligence) to make trading decisions on BTCUSD with Moonshot AI's Kimi API.

## 🚀 Features

- **4 Specialized AI Agents** with weighted consensus voting:
  - **Technical Analyst (35%)**: EMA crossovers, RSI, volume analysis
  - **Sentiment Oracle (25%)**: Funding rates, OI, Fear & Greed
  - **Risk Guardian (25%)**: Position sizing, Kelly Criterion, VETO power
  - **Execution Optimizer (15%)**: Entry timing, slippage prediction

- **Hardcoded Risk Rules** that override AI decisions:
  - Max 2% risk per trade
  - Max 6% portfolio heat (auto-close)
  - Max 3 trades per day
  - ATR volatility filter
  - Max 5x leverage

- **Paper & Live Trading** via CCXT (Binance Futures)
- **SQLite Analytics** with trade logging and performance metrics
- **Walk-Forward Backtesting** framework

## 📁 Project Structure

```
nexus_trade/
├── config/
│   ├── settings.yaml         # API keys, risk params
│   └── agents.yaml           # Agent personalities & prompts
├── core/
│   ├── swarm_orchestrator.py # Main swarm controller
│   ├── risk_manager.py       # Hard risk limits
│   └── executor.py           # Trade execution
├── agents/
│   ├── base_agent.py         # Abstract base class
│   ├── market_analyst.py     # Technical analysis
│   ├── sentiment_analyzer.py # Sentiment analysis
│   ├── risk_agent.py         # Risk assessment
│   └── execution_agent.py    # Entry optimization
├── data/
│   ├── market_data.py        # CCXT integration
│   └── database.py           # SQLite logging
├── tests/
│   └── backtest.py           # Walk-forward testing
├── main.py                   # Entry point
└── requirements.txt
```

## 🛠️ Installation

```bash
# Clone or navigate to the project
cd nexus_trade

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env
# Edit .env with your KIMI_API_KEY
```

## ⚙️ Configuration

1. **Get Kimi API Key** from [Moonshot AI](https://api.moonshot.cn)
2. **Create `.env` file**:
   ```
   KIMI_API_KEY=your_api_key_here
   ```

3. **Edit `config/settings.yaml`** for risk parameters:
   ```yaml
   risk:
     max_risk_per_trade: 0.02   # 2%
     max_portfolio_heat: 0.06   # 6%
     max_daily_trades: 3
     max_leverage: 5
   ```

## 🚀 Usage

### Paper Trading (Default)
```bash
python main.py
```

### Health Check
```bash
python main.py --health-check
```

### Backtest
```bash
python main.py --backtest
```

### Live Trading ⚠️
```bash
# Only after 100+ paper trades with >60% win rate!
set LIVE_MODE=true
python main.py --live
```

## 🧠 Consensus Mechanism

Trades execute when:
1. **Consensus Score > 0.75** (weighted agent votes)
2. **Risk Guardian approves** (no VETO)
3. **Execution Optimizer** doesn't abort

```
Weighted Voting:
├── Technical Analyst:    35%
├── Sentiment Oracle:     25%
├── Risk Guardian:        25% (VETO power)
└── Execution Optimizer:  15%
```

## 📊 Risk Rules (Hardcoded)

| Rule | Limit | Action |
|------|-------|--------|
| Per-Trade Risk | 2% | Reject trade |
| Portfolio Heat | 6% | Close all positions |
| Daily Trades | 3 | Block new trades |
| Volatility | ATR < 50 | Skip trade |
| Leverage | 5x max | Cap leverage |

## 🔒 Safety Features

- Paper trading by default
- Live mode requires explicit `LIVE_MODE=true`
- Risk Guardian has VETO power
- Hardcoded limits cannot be overridden by AI
- Daily trade limits prevent overtrading

## 📈 Analytics

SQLite database tracks:
- Trade history with entry/exit
- Agent votes per trade
- Consensus scores
- Win rate per agent
- Equity curve

## ⚠️ Disclaimer

**This software is for educational purposes only.** 

Trading cryptocurrencies involves substantial risk of loss. Past performance does not guarantee future results. Never trade with money you cannot afford to lose.

## 📄 License

MIT License - See LICENSE file for details.
