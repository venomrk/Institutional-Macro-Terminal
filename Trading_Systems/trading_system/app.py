import streamlit as st
import pandas as pd
import time
import MetaTrader5 as mt5
from mt5_bridge import MT5Bridge
from brain import ThinkingAgent

st.set_page_config(page_title="Kimi Trading Agent", layout="wide")

# Initialize Session State
if 'bridge' not in st.session_state:
    st.session_state.bridge = MT5Bridge()

if 'agent' not in st.session_state:
    st.session_state.agent = ThinkingAgent()
elif not hasattr(st.session_state.agent, 'supervisor'):
    st.session_state.agent = ThinkingAgent()

if 'trading_active' not in st.session_state:
    st.session_state.trading_active = False

# Sidebar
st.sidebar.title("Configuration")

# Connection Status
status = st.session_state.bridge.get_status()
if status["status"] == "CONNECTED":
    st.sidebar.success(f"Connected: {status['server']}")
    st.sidebar.caption(f"Account: {status['account']}")
    st.sidebar.caption(f"Balance: ${status['balance']:.2f}")
    if status['algo_trading_allowed']:
        st.sidebar.success("✅ Algo Trading Allowed")
    else:
        st.sidebar.error("❌ Algo Trading DISABLED in MT5")
else:
    st.sidebar.error(f"Disconnected: {status.get('error', 'Unknown')}")

symbols = st.sidebar.multiselect("Symbols", ["BTCUSD", "XAUUSD", "EURUSD"], default=["BTCUSD", "XAUUSD"])
lot_size = st.sidebar.number_input("Lot Size", value=0.01, step=0.01)
stop_loss_pips = st.sidebar.number_input("Stop Loss (Points)", value=300)
take_profit_pips = st.sidebar.number_input("Take Profit (Points)", value=600)
scalper_mode = st.sidebar.checkbox("🚀 Scalper Mode (M1 Timeframe)", value=False)
st.sidebar.caption("High frequency trading for quick results.")

st.sidebar.markdown("---")
st.sidebar.subheader("Debug / Manual")
test_symbol = st.sidebar.text_input("Test Symbol", value="BTCUSD")
if st.sidebar.button("Force BUY 0.01"):
    res = st.session_state.bridge.place_order(test_symbol, "BUY", 0.01, sl=0, tp=0)
    if res:
        st.toast(f"Force Buy Sent: {res.retcode}")
    else:
        st.error("Force Buy Failed! Check terminal logs.")


# Main UI
st.title("🤖 Kimi 2.5 High-Frequency Agent")
st.caption("Powered by: SMC, Sniper Logic, Anthropic Reasoning")

col1, col2 = st.columns(2)

with col1:
    if st.button("Start Trading", type="primary"):
        st.session_state.trading_active = True
    
with col2:
    if st.button("Stop Trading"):
        st.session_state.trading_active = False

status_placeholder = st.empty()

if st.session_state.trading_active:
    status_placeholder.success("Trading is ACTIVE")
else:
    status_placeholder.warning("Trading is STOPPED")

# Dashboard
col_log, col_charts = st.columns([1, 2])

with col_log:
    st.subheader("Agent Thoughts")
    log_area = st.empty()

with col_charts:
    st.subheader("Live Data")
    chart_area = st.empty()

# Main Loop (Simulated for Streamlit)
if st.session_state.trading_active:
    bridge = st.session_state.bridge
    agent = st.session_state.agent
    
    logs = []
    
    for symbol in symbols:
        # 1. Get Data
        timeframe = mt5.TIMEFRAME_M1 if scalper_mode else mt5.TIMEFRAME_M15
        df = bridge.get_market_data(symbol, timeframe=timeframe, n=200)

        
        if df is not None:
            # 2. Analyze
            try:
                analysis = agent.analyze(symbol, df, scalping=scalper_mode)
                signal = analysis['signal']
                thoughts = analysis['thoughts']
            except Exception as e:
                logs.append(f"⚠️ **Error**: {e}")
                continue
            
            logs.append(f"### {symbol}")
            logs.append(f"**Signal**: {signal}")
            logs.append(f"_{thoughts}_")
            
            # Check if symbol exists in Market Watch
            info = mt5.symbol_info(symbol)
            if info is None:
                 logs.append(f"⚠️ **WARNING**: Symbol '{symbol}' not found in MT5! Check your spelling.")
            elif not info.visible:
                 logs.append(f"⚠️ **WARNING**: Symbol '{symbol}' is not visible in Market Watch. Trying to select...")
                 mt5.symbol_select(symbol, True)
            
            logs.append("---")
            
            # 3. Execute (Simple Logic)
            if signal == "BUY":
                # Check if we already have a position to avoid spamming
                positions = bridge.get_positions()
                has_pos = any(p.symbol == symbol for p in positions)
                
                if not has_pos:
                    # Calculate SL/TP
                    price = df.iloc[-1]['close']
                    # Note: Point handling varies by broker, assume standard points
                    point = mt5.symbol_info(symbol).point
                    point = mt5.symbol_info(symbol).point
                    sl = price - (stop_loss_pips * point)
                    tp = price + (take_profit_pips * point)
                    
                    st.toast(f"Executing BUY on {symbol}!")
                    res = bridge.place_order(symbol, "BUY", lot_size, sl=sl, tp=tp)
                    if res is None:
                        logs.append(f"❌ **Trade Failed**: Could not send order for {symbol}.")
                    elif res.retcode != mt5.TRADE_RETCODE_DONE:
                        logs.append(f"❌ **Trade Error**: MT5 Retcode {res.retcode} - {res.comment}")
                    else:
                        # Log to journal for learning
                        agent.journal.log_entry(symbol, "BUY", price, thoughts[:100], 70, {"sl": sl, "tp": tp})
                        logs.append(f"✅ **TRADE LOGGED** for learning!")

            
            elif signal == "SELL":
                positions = bridge.get_positions()
                has_pos = any(p.symbol == symbol for p in positions)
                
                if not has_pos:
                    price = df.iloc[-1]['close']
                    point = mt5.symbol_info(symbol).point
                    sl = price + (stop_loss_pips * point)
                    tp = price - (take_profit_pips * point)

                    st.toast(f"Executing SELL on {symbol}!")
                    res = bridge.place_order(symbol, "SELL", lot_size, sl=sl, tp=tp)
                    if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                        agent.journal.log_entry(symbol, "SELL", price, thoughts[:100], 70, {"sl": sl, "tp": tp})
                        logs.append(f"✅ **TRADE LOGGED** for learning!")

    log_area.markdown("\n".join(logs))
    
    # Simple Chart for the first symbol
    if len(symbols) > 0:
        df_chart = bridge.get_market_data(symbols[0], n=100)
        if df_chart is not None:
            st.line_chart(df_chart.set_index('time')['close'])

            st.line_chart(df_chart.set_index('time')['close'])

    time.sleep(1) # High Frequency Mode (1s)
    st.rerun()
