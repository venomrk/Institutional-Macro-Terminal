import sys
import os
# Add root to path
sys.path.append(os.getcwd())

from market_learning_bot.brain import MarketBrain

brain = MarketBrain()
symbol = "BTC/USDT"
print(f"Testing Deep Reasoning for {symbol}...")
data = brain.get_ui_reasoning(symbol)

if data:
    print("\n[RAW RESPONSE]:\n", data['reasoning'].get('raw', 'Fallback active'))
    print("\n[HOW]:", data['reasoning'].get('how'))
    print("\n[WHY]:", data['reasoning'].get('why'))
    print("\n[WHAT]:", data['reasoning'].get('what'))
    print("\n[METRICS]:", data['metrics'])
    print("\n[MACRO]:", data['macro'])
    print("\n[CALIBRATION]:", data['calibration'])
else:
    print("Failed to get reasoning.")
