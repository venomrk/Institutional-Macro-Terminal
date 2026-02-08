import sys
import os

# Add the parent directory to sys.path to allow imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from market_learning_bot.brain import MarketBrain
from rich.console import Console
from rich.prompt import Prompt

console = Console()
brain = MarketBrain()

def main():
    console.print("[bold green]Welcome to the Stock & Crypto Learning Bot![/bold green]")
    console.print("I can analyze market data and teach you about current trends.")
    console.print("Type 'exit' to quit.\n")

    while True:
        symbol = Prompt.ask("\n[bold cyan]Enter Symbol (e.g., TSLA, ETH/USDT)[/bold cyan]")
        
        if symbol.lower() in ['exit', 'quit', 'q']:
            console.print("[bold green]Goodbye![/bold green]")
            break
            
        if not symbol:
            continue
            
        symbol = symbol.upper().strip()
        
        # Action Menu
        console.print(f"\n[bold yellow]Select Action for {symbol}:[/bold yellow]")
        console.print("1. Standard Analysis (RSI, MACD)")
        console.print("2. Quant Deep Dive (Volatility, Z-Score, Beta)")
        console.print("3. Backtest Mean Reversion Strategy")
        console.print("4. [bold green]AI Pattern Prediction (Future Move)[/bold green]")
        console.print("5. [bold medium_purple3]Multi-Asset Research (e.g. BTC vs Gold)[/bold medium_purple3]")
        
        choice = Prompt.ask("Choice", choices=["1", "2", "3", "4", "5"])
        
        try:
            if choice == "1":
                brain.analyze_asset(symbol)
            elif choice == "2":
                brain.run_deep_dive(symbol)
            elif choice == "3":
                brain.run_backtest(symbol)
            elif choice == "4":
                brain.run_prediction(symbol)
            elif choice == "5":
                symbol2 = Prompt.ask("Compare with which asset? (default is Gold: GC=F)", default="GC=F")
                brain.run_multi_asset_analysis(symbol, symbol2)
        except Exception as e:
            console.print(f"[bold red]Error during action:[/bold red] {e}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[bold green]Goodbye![/bold green]")
