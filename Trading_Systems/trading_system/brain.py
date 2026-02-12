import pandas as pd
import sys
sys.path.append(r"c:\Users\raksh\Desktop\english\skills master\AI_Enhanced_Strategy")
sys.path.append(r"c:\Users\raksh\Desktop\english\trading_system")
from ai_logic import AISupervisor
from trade_journal import TradeJournal

class ThinkingAgent:
    def __init__(self):
        self.name = "Kimi"
        self.journal = TradeJournal()
        self.supervisor = AISupervisor(journal=self.journal)

    def calculate_rsi(self, series, period=14):
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    def analyze(self, symbol, df, scalping=False):
        """
        Analyzes the dataframe and returns a signal using SMC Logic + AI Verification.
        """
        if df is None or len(df) < 25:
            return {"signal": "NEUTRAL", "reason": "No Data"}

        # --- SMC LOGIC (Ported from Skill) ---
        last_row = df.iloc[-1]
        c2 = df.iloc[-2] # The potential displacement candle
        
        signal = "NEUTRAL"
        thoughts = []
        thoughts.append(f"Analyzing {symbol} [SMC SNIPER]...")
        
        # 1. Calc Average Body (for Displacement check)
        body_size = abs(c2['close'] - c2['open'])
        avg_body = (abs(df['close'] - df['open']).rolling(20).mean()).iloc[-2]
        is_displacement = body_size > (1.5 * avg_body)

        if is_displacement:
            thoughts.append(f"Displacement Candle Detected! ({body_size:.2f} > {avg_body:.2f})")
            
            # 2. Check for Liquidity Sweeps
            recent_low = df['low'].iloc[-15:-3].min()
            recent_high = df['high'].iloc[-15:-3].max()
            
            # BULLISH
            if c2['close'] > c2['open']:
                swept_low = df['low'].iloc[-2] < recent_low or df['low'].iloc[-3] < recent_low
                if swept_low:
                     signal = "BUY"
                     thoughts.append("🔥 BULLISH SWEEP: Liquidity grab + Displacement Up.")
            
            # BEARISH
            elif c2['close'] < c2['open']:
                swept_high = df['high'].iloc[-2] > recent_high or df['high'].iloc[-3] > recent_high
                if swept_high:
                     signal = "SELL"
                     thoughts.append("🔥 BEARISH SWEEP: Liquidity grab + Displacement Down.")
        else:
             # Fallback for Demo: If pure RSI extreme (Scalping only)
             if scalping:
                 df['RSI'] = self.calculate_rsi(df['close'], 14)
                 rsi = df['RSI'].iloc[-1]
                 if rsi < 20: 
                     signal = "BUY"
                     thoughts.append("Extreme Oversold (RSI < 20). Scalp Buy.")
                 elif rsi > 80:
                     signal = "SELL"
                     thoughts.append("Extreme Overbought (RSI > 80). Scalp Sell.")

        # --- AI SUPERVISOR LAYER ---
        if signal != "NEUTRAL":
            decision, confidence, ai_log = self.supervisor.verify_signal(signal, symbol, df, thoughts)
            thoughts.append(ai_log)
            
            if decision == "REJECTED":
                signal = "NEUTRAL"
                thoughts.append("❌ SIGNAL BLOCKED BY AI SUPERVISOR.")
            else:
                thoughts.append(f"✅ SIGNAL VERIFIED (Confidence {confidence}%)")

        return {
            "signal": signal,
            "thoughts": "\n".join(thoughts),
            "data": last_row
        }
