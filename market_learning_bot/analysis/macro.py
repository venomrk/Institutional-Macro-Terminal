import pandas as pd
import yfinance as yf
from typing import Dict

class MacroEngine:
    """
    Institutional Macro Context Engine.
    Tracks Global Macro factors to explain asset movement.
    """
    MACRO_SYMBOLS = {
        'TNX': '^TNX',   # 10Y Treasury Yield
        'VIX': '^VIX',   # Fear Index
        'DXY': 'DX-Y.NYB' # US Dollar Index
    }

    def get_macro_state(self) -> Dict:
        """Fetches the latest state of global macro benchmarks."""
        state = {}
        for key, symbol in self.MACRO_SYMBOLS.items():
            try:
                ticker = yf.Ticker(symbol)
                hist = ticker.history(period='5d')
                if not hist.empty:
                    latest = hist['Close'].iloc[-1]
                    prev = hist['Close'].iloc[-2]
                    change = (latest - prev) / prev
                    state[key] = {
                        'value': latest,
                        'change_pct': change,
                        'sentiment': self._interpret_macro(key, latest, change)
                    }
            except Exception as e:
                state[key] = {'value': None, 'error': str(e)}
        return state

    def _interpret_macro(self, key: str, value: float, change: float) -> str:
        """Institutional interpretation of macro data."""
        if key == 'VIX':
            if value > 25: return "High Fear / Risk-Off"
            if value < 15: return "Low Fear / Compacency Potential"
            return "Neutral Risk Environment"
        
        if key == 'TNX':
            if change > 0.02: return "Yield Spike / Pressure on Equities"
            if change < -0.02: return "Yield Compression / Flight to Safety"
            return "Stable Rate Environment"
            
        if key == 'DXY':
            if change > 0.01: return "Dollar Strength / Headwind for Risk Assets"
            if change < -0.01: return "Dollar Weakness / Tailbrand for Equities/Crypto"
            return "Stable Currency Environment"
            
        return "N/A"
