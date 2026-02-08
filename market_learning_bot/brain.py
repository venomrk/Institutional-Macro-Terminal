from .data.fetchers import StockFetcher, CryptoFetcher
from .analysis.technical import TechnicalAnalyzer
from .analysis.sentiment import SentimentAnalyzer
from .analysis.advanced import AdvancedAnalyzer
from .analysis.predictive import PatternLearner
from .analysis.correlation import CorrelationAnalyzer
from .analysis.agentic import AgenticThinker
from .analysis.visualizer import Visualizer
from .backtest.engine import BacktestEngine
from .backtest.metrics import calculate_metrics
from .strategies.mean_reversion import MeanReversionStrategy
from .analysis.experience import ExperienceBuffer
from .analysis.macro import MacroEngine
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

class MarketBrain:
    def __init__(self):
        self.stock_fetcher = StockFetcher()
        self.crypto_fetcher = CryptoFetcher()
        self.technical_analyzer = TechnicalAnalyzer()
        self.sentiment_analyzer = SentimentAnalyzer()
        self.advanced_analyzer = AdvancedAnalyzer()
        self.backtest_engine = BacktestEngine()
        self.pattern_learner = PatternLearner()
        self.correlation_analyzer = CorrelationAnalyzer()
        self.agentic_thinker = AgenticThinker()
        self.visualizer = Visualizer()
        self.macro_engine = MacroEngine()
        self.experience_buffer = ExperienceBuffer()

    def analyze_asset(self, symbol: str, asset_type: str = 'auto'):
        """
        Analyze an asset and print a report.
        asset_type: 'stock', 'crypto', or 'auto'
        """
        console.print(f"[bold blue]Analyzing {symbol}...[/bold blue]")
        
        # 1. Determine Fetcher
        fetcher = None
        if asset_type == 'auto':
            if '/' in symbol or symbol.endswith('USDT'):
                asset_type = 'crypto'
                fetcher = self.crypto_fetcher
            else:
                asset_type = 'stock'
                fetcher = self.stock_fetcher
        elif asset_type == 'crypto':
            fetcher = self.crypto_fetcher
        else:
            fetcher = self.stock_fetcher
            
        # 2. Fetch Data
        try:
            current_price = fetcher.get_current_price(symbol)
            if current_price is None:
                console.print(f"[bold red]Error:[/bold red] Could not fetch price for {symbol}")
                return

            console.print(f"Current Price: [green]${current_price:,.2f}[/green]")
            
            history_df = fetcher.get_historical_data(symbol)
            if history_df.empty:
                console.print(f"[bold red]Error:[/bold red] Could not fetch history for {symbol}")
                return
            
        except Exception as e:
            console.print(f"[bold red]Exception during data fetch:[/bold red] {e}")
            return

        # 3. Technical Analysis
        analyzed_df = self.technical_analyzer.add_indicators(history_df)
        metrics = self.technical_analyzer.get_latest_metrics(analyzed_df)
        
        # 4. Sentiment Analysis
        sentiment = self.sentiment_analyzer.analyze_symbol(symbol)
        
        # 5. Generate Visual Map
        report_path = self.visualizer.plot_price_with_signals(analyzed_df, symbol)
        console.print(f"[bold green]✔ Visual report saved to:[/bold green] {report_path}")

        # 6. Generate Text Report
        self._print_report(symbol, current_price, metrics, sentiment)

    def _print_report(self, symbol, price, metrics, sentiment):
        console.print("\n[bold underline]Market Intelligence Report[/bold underline]")
        
        # summary table
        table = Table(title=f"Analysis for {symbol}")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        table.add_column("Signal", style="yellow")
        
        # helper for signal color
        def get_rsi_signal(rsi):
            if rsi > 70: return "[red]Overbought[/red]"
            if rsi < 30: return "[green]Oversold[/green]"
            return "Neutral"
            
        def get_macd_signal(macd, signal):
            if macd > signal: return "[green]Bullish[/green]"
            return "[red]Bearish[/red]"

        # Rows
        if metrics.get('rsi'):
            rsi_val = metrics['rsi']
            table.add_row("RSI (14)", f"{rsi_val:.2f}", get_rsi_signal(rsi_val))
            
        if metrics.get('macd') and metrics.get('macd_signal'):
            macd_val = metrics['macd']
            signal_val = metrics['macd_signal']
            table.add_row("MACD", f"{macd_val:.2f}", get_macd_signal(macd_val, signal_val))
            
        if metrics.get('sma_50') and metrics.get('sma_200'):
            sma50 = metrics['sma_50']
            sma200 = metrics['sma_200']
            trend = "[green]Uptrend[/green]" if sma50 > sma200 else "[red]Downtrend[/red]"
            table.add_row("Trend (SMA 50/200)", f"{sma50:.2f} / {sma200:.2f}", trend)

        console.print(table)
        
        # Sentiment Section
        console.print(f"\n[bold]Sentiment Analysis:[/bold] {sentiment['label']}")
        console.print(f"[italic]{sentiment['summary']}[/italic]")
        
        # Educational Insight (The "Learning" Part)
        console.print("\n[bold yellow]Did you know?[/bold yellow]")
        if metrics.get('rsi') and metrics['rsi'] > 70:
            console.print("RSI above 70 often indicates an asset is overbought and might be due for a meaningful correction.")
        elif metrics.get('rsi') and metrics['rsi'] < 30:
            console.print("RSI below 30 often indicates an asset is oversold and might be due for a rally.")
        elif metrics.get('sma_50') and metrics.get('sma_200') and metrics['sma_50'] > metrics['sma_200']:
             console.print("When the 50-day SMA is above the 200-day SMA, it's often called a 'Golden Cross', a bullish long-term signal.")
        else:
             console.print("Technical analysis uses past price data to forecast future price movements based on patterns and trends.")

    def run_deep_dive(self, symbol: str, asset_type: str = 'auto'):
        """Professional Quant Analysis with Advanced Metrics."""
        console.print(f"[bold gold1]🚀 Starting Professional Deep Dive for {symbol}...[/bold gold1]")
        
        # Re-using internal fetch logic for simplicity here, but in real case would be more robust
        fetcher = self.crypto_fetcher if asset_type == 'crypto' or '/' in symbol else self.stock_fetcher
        df = fetcher.get_historical_data(symbol)
        
        if df.empty:
            console.print("[red]Could not fetch history for deep dive.[/red]")
            return

        vol = self.advanced_analyzer.calculate_volatility(df)
        zscore = self.advanced_analyzer.calculate_zscore(df)
        
        # Market Beta (Comparison to Benchmark)
        benchmark_symbol = "BTC/USDT" if asset_type == 'crypto' else "SPY"
        benchmark_df = fetcher.get_historical_data(benchmark_symbol)
        beta = self.advanced_analyzer.calculate_beta(df, benchmark_df)

        console.print(Panel.fit(
            f"[bold cyan]Volatility (Annualized):[/bold cyan] {vol:.2%}\n"
            f"[bold cyan]Price Z-Score (vs 20D MA):[/bold cyan] {zscore:.2f}\n"
            f"[bold cyan]Beta (vs {benchmark_symbol}):[/bold cyan] {beta:.2f}",
            title=f"Advanced Quant Metrics: {symbol}"
        ))

    def run_backtest(self, symbol: str, strategy_name: str = 'mean_reversion'):
        """Simulate a strategy on historical data."""
        console.print(f"[bold magenta]⚡ Running Backtest: {strategy_name} on {symbol}...[/bold magenta]")
        
        fetcher = self.crypto_fetcher if '/' in symbol else self.stock_fetcher
        df = fetcher.get_historical_data(symbol, period='1y') # Need more data for backtest
        
        if df.empty:
            console.print("[red]Could not fetch history for backtest.[/red]")
            return

        # Initialize Strategy
        if strategy_name == 'mean_reversion':
            strategy = MeanReversionStrategy()
        else:
            console.print(f"[red]Strategy {strategy_name} not implemented.[/red]")
            return

        signals = strategy.generate_signals(df)
        results = self.backtest_engine.run(df, signals)
        metrics = calculate_metrics(results)

        # Print Backtest Results
        table = Table(title=f"Performance Report: {strategy_name}")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("Total Return", f"{metrics['total_return']:.2%}")
        table.add_row("Sharpe Ratio", f"{metrics['sharpe_ratio']:.2f}")
        table.add_row("Max Drawdown", f"{metrics['max_drawdown']:.2%}")
        table.add_row("Win Rate", f"{metrics['win_rate']:.2%}")
        table.add_row("Number of Trades", str(metrics['num_trades']))
        
        console.print(table)

    def run_prediction(self, symbol: str):
        """Analyze past data to predict future patterns."""
        console.print(f"[bold spring_green3]🔮 Analyzing historical patterns for {symbol}...[/bold spring_green3]")
        
        fetcher = self.crypto_fetcher if '/' in symbol else self.stock_fetcher
        df = fetcher.get_historical_data(symbol, period='2y') # Need lots of data for ML
        
        if df.empty or len(df) < 60:
            console.print("[red]Not enough historical data for predictive learning (Need ~60 days).[/red]")
            return

        prediction = self.pattern_learner.predict_next(df)
        
        if 'error' in prediction:
            console.print(f"[red]Prediction Error:[/red] {prediction['error']}")
            return

        # Visual Report
        prob = prediction['probability']
        pattern = prediction['pattern']
        confidence = prediction['confidence']
        
        color = "green" if prob > 0.5 else "red"
        
        console.print(Panel.fit(
            f"[bold {color}]Next Move Sentiment:[/bold {color}] {pattern}\n"
            f"[bold]Bullish Probability:[/bold] {prob:.1%}\n"
            f"[bold]Model Confidence:[/bold] {confidence:.1%}",
            title=f"Pattern Learner AI: {symbol}"
        ))
        
        console.print("\n[italic yellow]Note: This is a statistical prediction based on historical technical patterns. Markets are unpredictable and past performance does not guarantee future results.[/italic yellow]")

    def run_multi_asset_analysis(self, symbol1: str, symbol2: str = "GC=F"):
        """Research connection between two assets with agentic reasoning."""
        console.print(f"[bold medium_purple3]🌐 Researching Connection: {symbol1} vs. {symbol2}...[/bold medium_purple3]")
        
        # 1. Fetch Data
        f1 = self.crypto_fetcher if '/' in symbol1 or symbol1.endswith('USDT') else self.stock_fetcher
        f2 = self.crypto_fetcher if '/' in symbol2 or symbol2.endswith('USDT') else self.stock_fetcher
        
        df1 = f1.get_historical_data(symbol1, period='1y')
        df2 = f2.get_historical_data(symbol2, period='1y')
        
        if df1.empty or df2.empty:
            console.print("[red]Could not fetch history for one or both assets.[/red]")
            return

        # 2. Tech Analysis for Asset 1
        df1_indicators = self.technical_analyzer.add_indicators(df1.copy())
        metrics1 = self.technical_analyzer.get_latest_metrics(df1_indicators)
        
        # 3. Correlation
        corr_series = self.correlation_analyzer.calculate_correlation(df1, df2)
        latest_corr = corr_series.iloc[-1] if not corr_series.empty else None
        logic = self.correlation_analyzer.interpret_logic(latest_corr)
        
        # 4. Agentic Reasoning
        thoughts = self.agentic_thinker.generate_thoughts(
            asset_data={'symbol': symbol1, 'price': metrics1.get('price')},
            technical_data=metrics1,
            correlation_data={'symbol2': symbol2, 'correlation': latest_corr, 'logic': logic}
        )
        
        # 5. Visual Report
        report_path = self.visualizer.plot_correlation(corr_series, symbol1, symbol2)
        console.print(f"[bold green]✔ Correlation chart saved to:[/bold green] {report_path}")

        console.print("\n[bold cyan]Agent Thought Process:[/bold cyan]")
        for thought in thoughts:
             console.print(f" > [italic]{thought}[/italic]")
             
        console.print(Panel.fit(
            f"[bold]Pairing:[/bold] {symbol1} / {symbol2}\n"
            f"[bold]Correlation (30D):[/bold] {latest_corr:.2f}\n"
            f"[bold]Logic:[/bold] {logic}",
            title="Multi-Asset Correlation Analysis"
        ))

    # --- UI HELPER METHODS FOR STREAMLIT ---
    
    def get_ui_analysis(self, symbol: str):
        """Returns data for UI analysis."""
        fetcher = self.crypto_fetcher if '/' in symbol or symbol.endswith('USDT') else self.stock_fetcher
        history = fetcher.get_historical_data(symbol)
        if history.empty: return None, None, None
        
        analyzed_df = self.technical_analyzer.add_indicators(history)
        metrics = self.technical_analyzer.get_latest_metrics(analyzed_df)
        sentiment = self.sentiment_analyzer.analyze_symbol(symbol)
        fig = self.visualizer.create_interactive_price_chart(analyzed_df, symbol)
        
        # RECORD PREDICTION for later learning
        prediction = self.pattern_learner.predict_next(history)
        self.experience_buffer.record_prediction(symbol, prediction, metrics.get('price', 0))
        
        return metrics, sentiment, fig

    def get_ui_backtest(self, symbol: str, strategy_name: str):
        """Returns metrics for UI backtesting."""
        fetcher = self.crypto_fetcher if '/' in symbol else self.stock_fetcher
        df = fetcher.get_historical_data(symbol, period='1y')
        if df.empty: return None
        
        strategy = MeanReversionStrategy() # Default for now
        signals = strategy.generate_signals(df)
        results = self.backtest_engine.run(df, signals)
        metrics = calculate_metrics(results)
        return metrics

    def get_ui_prediction(self, symbol: str):
        """Returns AI prediction for UI."""
        fetcher = self.crypto_fetcher if '/' in symbol else self.stock_fetcher
        df = fetcher.get_historical_data(symbol, period='2y')
        if df.empty or len(df) < 60: return {"error": "Insufficient data"}
        
        return self.pattern_learner.predict_next(df)

    def get_ui_multi_asset(self, symbol1: str, symbol2: str):
        """Returns correlation data and fig for UI."""
        f1 = self.crypto_fetcher if '/' in symbol1 or symbol1.endswith('USDT') else self.stock_fetcher
        f2 = self.crypto_fetcher if '/' in symbol2 or symbol2.endswith('USDT') else self.stock_fetcher
        
        df1 = f1.get_historical_data(symbol1, period='1y')
        df2 = f2.get_historical_data(symbol2, period='1y')
        
        if df1.empty or df2.empty: return None, None, None
        
        corr_series = self.correlation_analyzer.calculate_correlation(df1, df2)
        latest_corr = corr_series.iloc[-1] if not corr_series.empty else 0
        logic = self.correlation_analyzer.interpret_logic(latest_corr)
        fig = self.visualizer.create_interactive_correlation_chart(corr_series, symbol1, symbol2)
        
        # Agent thoughts
        df1_ind = self.technical_analyzer.add_indicators(df1.copy())
        metrics1 = self.technical_analyzer.get_latest_metrics(df1_ind)
        thoughts = self.agentic_thinker.generate_thoughts(
            asset_data={'symbol': symbol1, 'price': metrics1.get('price')},
            technical_data=metrics1,
            correlation_data={'symbol2': symbol2, 'correlation': latest_corr, 'logic': logic}
        )
        
        return latest_corr, logic, fig, thoughts

    def get_ui_reasoning(self, symbol: str):
        """Returns structured 'How, Why, What' reasoning for the UI."""
        fetcher = self.crypto_fetcher if '/' in symbol or symbol.endswith('USDT') else self.stock_fetcher
        df = fetcher.get_historical_data(symbol)
        if df.empty: return None
        
        # 1. Advanced Metrics
        hurst = self.advanced_analyzer.calculate_hurst(df)
        var_95 = self.advanced_analyzer.calculate_var(df)
        cvar = self.advanced_analyzer.calculate_cvar(df)
        sharpe = self.advanced_analyzer.calculate_sharpe(df)
        calmar = self.advanced_analyzer.calculate_calmar(df)
        
        # 2. Macro & Calibration
        macro = self.macro_engine.get_macro_state()
        calibration = self.experience_buffer.get_calibration_score()
        
        # 3. Latest Technicals
        df_ind = self.technical_analyzer.add_indicators(df.copy())
        metrics = self.technical_analyzer.get_latest_metrics(df_ind)
        
        # 4. Agent Reasoning (Now Global Macro Mode)
        reasoning = self.agentic_thinker.generate_reasoning(
            asset_data={'symbol': symbol},
            technical_data=metrics,
            advanced_data={'hurst': hurst, 'var': var_95, 'sharpe': sharpe},
            macro_data=macro,
            calibration=calibration
        )
        
        return {
            "metrics": {
                "Hurst": hurst, 
                "VaR (95%)": var_95, 
                "CVaR": cvar,
                "Sharpe": sharpe,
                "Calmar": calmar
            },
            "macro": macro,
            "calibration": calibration,
            "reasoning": reasoning
        }

