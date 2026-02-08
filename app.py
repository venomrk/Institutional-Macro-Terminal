import streamlit as st
import pandas as pd
from dotenv import load_dotenv
load_dotenv()
from market_learning_bot.brain import MarketBrain

# Page Config
st.set_page_config(page_title="Visual Quant Terminal", layout="wide", page_icon="📈")

# Sidebar
st.sidebar.title("🔍 Institutional Terminal")
st.sidebar.markdown("### Bot v8: Global Macro Intelligence")

symbol = st.sidebar.text_input("Enter Symbol (e.g. AAPL, BTC/USDT)", value="AAPL")
mode = st.sidebar.selectbox("Analysis Mode", 
    ["Technical Analysis", "Advanced Quant", "AI Pattern Prediction", "Multi-Asset Research"])

# Initialize Brain
# @st.cache_resource
def get_brain():
    return MarketBrain()

brain = get_brain()

# --- Macro Context Sidebar ---
st.sidebar.markdown("---")
st.sidebar.subheader("🌍 Global Macro Context")
macro_state = brain.macro_engine.get_macro_state()
for k, v in macro_state.items():
    if v.get('value') is not None:
        color = "green" if v.get('change_pct', 0) > 0 else "red"
        st.sidebar.write(f"**{k}**: {v['value']:.2f} (:{color}[{v['change_pct']:.2%}])")
        st.sidebar.caption(v['sentiment'])
    else:
        st.sidebar.error(f"**{k}**: Data Unavailable")
        st.sidebar.caption(f"Error: {v.get('error', 'Unknown')}")

# --- Main Interface ---
st.title(f"📊 Institutional Terminal: {symbol}")

if mode == "Technical Analysis":
    col1, col2 = st.columns([3, 1])
    
    metrics, sentiment, fig = brain.get_ui_analysis(symbol)
    
    if fig:
        with col1:
            st.plotly_chart(fig, width='stretch')
        
        with col2:
            st.subheader("Market Intelligence")
            st.metric("Current Price", f"${metrics.get('price', 0):,.2f}")
            st.metric("RSI (14)", f"{metrics.get('rsi', 0):.2f}")
            
            st.markdown(f"**Sentiment**: {sentiment['label']}")
            st.info(sentiment['summary'])
            
            st.subheader("Agent Insights")
            st.write("Cross-referencing price action with Global Macro factors for institutional validation.")

        # --- Deep Reasoning Section ---
        st.markdown("---")
        st.subheader("🤖 Institutional Global Analyst (How / Why / What)")
        
        reasoning_data = brain.get_ui_reasoning(symbol)
        if reasoning_data:
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.info(f"**HOW (Methodology)**\n\n{reasoning_data['reasoning'].get('how', 'Processing...')}")
            with col_b:
                st.success(f"**WHY (Logic)**\n\n{reasoning_data['reasoning'].get('why', 'Analyzing...')}")
            with col_c:
                st.warning(f"**WHAT (Strategic)**\n\n{reasoning_data['reasoning'].get('what', 'Deciding...')}")
            
            # Show Advanced Metrics in specialized columns
            st.markdown("### Professional Risk & Calibration")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Sharpe Ratio", f"{reasoning_data['metrics']['Sharpe']:.2f}")
            m2.metric("Calmar Ratio", f"{reasoning_data['metrics']['Calmar']:.2f}")
            m3.metric("VaR (95%)", f"{reasoning_data['metrics']['VaR (95%)']:.2%}")
            m4.metric("Model Calibration", f"{reasoning_data['calibration']:.1%}")
            
            with st.expander("View Extended Tail Risk (CVaR)"):
                st.write(f"**Conditional VaR (Expected Shortfall)**: {reasoning_data['metrics']['CVaR']:.2%}")
                st.caption("CVaR estimates the average loss in the extreme bottom 5th percentile of the distribution.")
        else:
            st.error("Could not generate deep reasoning for this asset.")

elif mode == "Advanced Quant":
    st.subheader("Institutional Risk Metrics")
    # This mode usually shows backtest or volatility
    metrics, sentiment, fig = brain.get_ui_analysis(symbol) # Get basic data for volatility
    st.plotly_chart(fig, use_container_width=True)
    
    # Placeholder for more complex analytics in UI
    st.warning("Evolving this view to include rolling Volatility and Beta charts...")

elif mode == "AI Pattern Prediction":
    st.subheader("🤖 AI Pattern Recognition (PatternLearner)")
    
    prediction = brain.get_ui_prediction(symbol)
    
    if "error" in prediction:
        st.error(prediction['error'])
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Bullish Probability", f"{prediction['probability']:.1%}")
        col2.metric("Model Confidence", f"{prediction['confidence']:.1%}")
        col3.metric("Pattern Status", prediction['pattern'])
        
        st.markdown(f"**AI Reasoning**: The Random Forest model has identified a `{prediction['pattern']}` pattern based on the last 2 years of historical configuration.")
        st.caption("Note: This is a statistical prediction and does not guarantee future results.")

elif mode == "Multi-Asset Research":
    st.subheader("🌐 Cross-Asset Correlation Terminal")
    
    symbol2 = st.sidebar.text_input("Compare with:", value="GC=F")
    
    latest_corr, logic, fig, thoughts = brain.get_ui_multi_asset(symbol, symbol2)
    
    if fig:
        col1, col2 = st.columns([2, 1])
        with col1:
            st.plotly_chart(fig, use_container_width=True)
            
        with col2:
            st.subheader("Correlation Insights")
            st.metric(f"30D Corr ({symbol} vs {symbol2})", f"{latest_corr:.2f}")
            st.success(logic)
            
            st.subheader("Agent Thought Process")
            for t in thoughts:
                st.markdown(f"> *{t}*")
    else:
        st.error("Could not generate correlation data.")

st.sidebar.markdown("---")
st.sidebar.info("Developed by Antigravity Quant Team")
