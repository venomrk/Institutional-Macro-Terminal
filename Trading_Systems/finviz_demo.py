from finvizfinance.quote import finvizfinance
import pandas as pd
from rich.console import Console
from rich.table import Table

console = Console()

def get_detailed_stock_data(ticker):
    console.print(f"[bold blue]Fetching institutional data for {ticker}...[/bold blue]")
    try:
        stock = finvizfinance(ticker)
        stock_info = stock.ticker_full_info()
        fundament = stock_info.get('fundament', {})
        
        table = Table(title=f"Institutional Terminal: {ticker}", show_header=True, header_style="bold magenta")
        table.add_column("Metric", style="dim")
        table.add_column("Value", justify="right")
        
        important_metrics = ['Price', 'Change', 'Market Cap', 'P/E', 'Forward P/E', 'PEG', 'Dividend %', 'Quick Ratio', 'Current Ratio', 'Debt/Eq', 'RSI (14)', 'Target Price']
        
        for metric in important_metrics:
            val = fundament.get(metric, "N/A")
            color = "green" if "%" in val and not val.startswith("-") else "white"
            if val.startswith("-"): color = "red"
            table.add_row(metric, f"[{color}]{val}[/{color}]")
            
        console.print(table)
        
    except Exception as e:
        console.print(f"[bold red]System Error fetching {ticker}:[/bold red] {e}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        # Run for specific tickers provided in CLI
        for ticker in sys.argv[1:]:
            get_detailed_stock_data(ticker.upper())
    else:
        # Default view
        for ticker in ["AAPL", "TSLA", "NVDA", "BTC/USD"]:
            get_detailed_stock_data(ticker)
