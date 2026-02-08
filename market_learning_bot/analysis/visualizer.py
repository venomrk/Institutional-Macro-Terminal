import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os

class Visualizer:
    """Generates charts and visual reports for market data."""
    
    def __init__(self, output_dir: str = "reports"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
            
    def plot_price_with_signals(self, df: pd.DataFrame, symbol: str):
        """Generates a price chart with RSI and MACD."""
        plt.figure(figsize=(12, 8))
        
        # Price Plot
        ax1 = plt.subplot(2, 1, 1)
        plt.plot(df.index, df['close'], label='Close Price', color='cyan')
        if 'BB_Upper' in df.columns:
            plt.fill_between(df.index, df['BB_Lower'], df['BB_Upper'], color='gray', alpha=0.2, label='BB')
        plt.title(f"{symbol} Price Action & Technicals")
        plt.legend()
        
        # RSI Plot
        plt.subplot(2, 1, 2, sharex=ax1)
        plt.plot(df.index, df['RSI_14'], color='purple', label='RSI')
        plt.axhline(70, color='red', linestyle='--')
        plt.axhline(30, color='green', linestyle='--')
        plt.ylim(0, 100)
        plt.legend()
        
        filename = f"{symbol.replace('/', '_')}_analysis.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.tight_layout()
        plt.savefig(filepath)
        plt.close()
        return filepath

    def plot_correlation(self, corr_series: pd.Series, symbol1: str, symbol2: str):
        """Generates a correlation trend chart."""
        plt.figure(figsize=(10, 5))
        sns.set_style("darkgrid")
        plt.plot(corr_series.index, corr_series, color='orange', linewidth=2)
        plt.axhline(0, color='black', linestyle='-')
        plt.fill_between(corr_series.index, 0, corr_series, where=(corr_series > 0), color='green', alpha=0.3)
        plt.fill_between(corr_series.index, 0, corr_series, where=(corr_series < 0), color='red', alpha=0.3)
        
        plt.title(f"30-Day Rolling Correlation: {symbol1} vs {symbol2}")
        plt.ylim(-1, 1)
        
        filename = f"corr_{symbol1.replace('/', '_')}_{symbol2.replace('/', '_')}.png"
        filepath = os.path.join(self.output_dir, filename)
        plt.savefig(filepath)
        plt.close()
        return filepath

    def create_interactive_price_chart(self, df: pd.DataFrame, symbol: str):
        """Creates an interactive Plotly candlestick chart with indicators."""
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                           vertical_spacing=0.1, subplot_titles=(f'{symbol} Price', 'RSI'),
                           row_width=[0.3, 0.7])

        # Candlestick
        fig.add_trace(go.Candlestick(x=df.index,
                        open=df['open'], high=df['high'],
                        low=df['low'], close=df['close'], name='market'),
                        row=1, col=1)

        # Technical Overlays
        if 'BB_Upper' in df.columns:
            fig.add_trace(go.Scatter(x=df.index, y=df['BB_Upper'], line=dict(color='rgba(173, 216, 230, 0.2)'), name='BB Upper'), row=1, col=1)
            fig.add_trace(go.Scatter(x=df.index, y=df['BB_Lower'], line=dict(color='rgba(173, 216, 230, 0.2)'), fill='tonexty', name='BB Lower'), row=1, col=1)

        if 'sma_50' in df.columns:
            fig.add_trace(go.Scatter(x=df.index, y=df['sma_50'], line=dict(color='orange', width=1), name='SMA 50'), row=1, col=1)
        
        # RSI
        fig.add_trace(go.Scatter(x=df.index, y=df['RSI_14'], line=dict(color='purple', width=1.5), name='RSI'), row=2, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

        fig.update_layout(height=800, title_text=f"Interactive Analysis: {symbol}", template="plotly_dark", showlegend=False)
        fig.update_xaxes(rangeslider_visible=False)
        
        return fig

    def create_interactive_correlation_chart(self, corr_series: pd.Series, symbol1: str, symbol2: str):
        """Creates an interactive Plotly correlation chart."""
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=corr_series.index, y=corr_series, 
                                mode='lines', line=dict(color='orange', width=2),
                                fill='tozeroy', name='Correlation'))
        
        fig.update_layout(title=f"30-Day Rolling Correlation: {symbol1} vs {symbol2}",
                          yaxis_title="Correlation coefficient",
                          template="plotly_dark",
                          height=400)
        fig.add_hline(y=0, line_color="white")
        
        return fig
