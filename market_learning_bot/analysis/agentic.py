import os
import json
import requests
import time
from typing import List, Dict

class AgenticThinker:
    """
    Evolved Reasoning Engine for 'How, Why, What' analysis.
    Utilizes free-LLM intelligence to synthesize technical data.
    """
    
    def __init__(self):
        # Use environment variable for security
        self.api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.models = [
            "google/gemma-3-27b-it:free",
            "meta-llama/llama-3.3-70b-instruct:free",
            "mistralai/mistral-small-3.1-24b-instruct:free"
        ]

    def _call_llm(self, prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "http://localhost:8000",
            "Content-Type": "application/json"
        }
        for model in self.models:
            try:
                data = {"model": model, "messages": [{"role": "user", "content": prompt}]}
                response = requests.post(self.base_url, headers=headers, json=data, timeout=30)
                if response.status_code == 200:
                    return response.json()['choices'][0]['message']['content']
            except:
                continue
        return "Reasoning service temporarily unavailable. Falling back to rule-based logic."

    def generate_reasoning(self, asset_data: Dict, technical_data: Dict, advanced_data: Dict, macro_data: Dict, calibration: float) -> Dict:
        """
        Generates institutional 'Global Macro' reasoning.
        """
        prompt = f"""
        Analyze this institutional dataset for {asset_data.get('symbol')}:
        
        [ASSET METRICS]
        - Price: {technical_data.get('price')}
        - RSI: {technical_data.get('rsi')}
        - Hurst: {advanced_data.get('hurst')} (Regime: {'Trending' if advanced_data.get('hurst', 0.5) > 0.5 else 'Mean-Reverting'})
        - VaR (95%): {advanced_data.get('var')}
        - Sharpe: {advanced_data.get('sharpe')}
        
        [GLOBAL MACRO CONTEXT]
        - TNX (10Y Yield): {macro_data.get('TNX', {}).get('sentiment')}
        - VIX (Volatility): {macro_data.get('VIX', {}).get('sentiment')}
        - DXY (US Dollar): {macro_data.get('DXY', {}).get('sentiment')}
        
        [BOT PERFORMANCE STATS]
        - Model Calibration (Win Rate): {calibration:.1%}

        Provide a structured 'Institutional Global Analyst' report in this format:
        HOW: (Technical methodology used)
        WHY: (Macro-economic and cross-asset logic behind the current structure)
        WHAT: (Strategic actionable synthesis and risk management)
        
        Tone: Professional, institutional, skeptical.
        """
        
        raw_response = self._call_llm(prompt)
        
        # If LLM failed, use the rule-based fallback
        if "Falling back" in raw_response:
            return self._generate_fallback_reasoning(technical_data, advanced_data)

        # Robust stateful parser for multi-line sections
        reasoning = {"how": "", "why": "", "what": "", "raw": raw_response}
        current_section = None
        
        sections = raw_response.split('\n')
        for line in sections:
            clean = line.replace('*', '').strip().upper()
            if clean.startswith('HOW:'):
                current_section = 'how'
                reasoning['how'] = line.split(':', 1)[1].strip().replace('*', '')
            elif clean.startswith('WHY:'):
                current_section = 'why'
                reasoning['why'] = line.split(':', 1)[1].strip().replace('*', '')
            elif clean.startswith('WHAT:'):
                current_section = 'what'
                reasoning['what'] = line.split(':', 1)[1].strip().replace('*', '')
            elif current_section and line.strip():
                # Append to current section if it's not a new header
                reasoning[current_section] += " " + line.strip().replace('*', '')
        
        # Final cleanup of N/A or empty
        for key in ["how", "why", "what"]:
            if not reasoning[key]: reasoning[key] = "Analysis in progress..."
            
        return reasoning

    def _generate_fallback_reasoning(self, tech: Dict, adv: Dict) -> Dict:
        """Rule-based reasoning fallback."""
        rsi = tech.get('rsi', 50)
        hurst = adv.get('hurst', 0.5)
        var = adv.get('var', 0)
        
        regime = "trending" if hurst > 0.5 else "mean-reverting"
        momentum = "oversold" if rsi < 30 else ("overbought" if rsi > 70 else "neutral")
        
        return {
            "how": "Multi-Factor Quant Analysis: Integrating Hurst Exponents for regime detection and rolling RSI for momentum exhaustion.",
            "why": f"Market is currently in a {regime} regime with {momentum} momentum. The 95% Value at Risk (VaR) is {var:.2%}, indicating the statistical downside limit.",
            "what": f"Strategy: {'Accumulate' if momentum == 'oversold' else ('Reduce' if momentum == 'overbought' else 'Hold')} within the {regime} structure. Priority is risk containment based on the {var:.2%} daily limit.",
            "raw": "Fallback Logic (Rule-Based Reasoning active due to service congestion)."
        }

    def generate_thoughts(self, asset_data: Dict, technical_data: Dict, correlation_data: Dict = None) -> List[str]:
        """Provides backward compatibility for thought lists."""
        thoughts = [
            f"Agent: Analyzing {asset_data.get('symbol')} environment.",
            f"Agent: Scanning Technicals (RSI: {technical_data.get('rsi', 'N/A')})."
        ]
        if correlation_data:
            thoughts.append(f"Agent: Correlation with {correlation_data.get('symbol2')} is {correlation_data.get('correlation', 0):.2f}.")
        return thoughts
