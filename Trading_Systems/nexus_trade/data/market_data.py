"""
Market Data Provider for NexusTrade

Fetches OHLCV, order book, funding rates, and sentiment data
using CCXT for exchange integration.
"""

import asyncio
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

import structlog
import ccxt.async_support as ccxt
import pandas as pd
import numpy as np

logger = structlog.get_logger()


@dataclass
class Indicators:
    """Technical indicators calculated from OHLCV."""
    ema_8: float
    ema_21: float
    ema_50: float
    ema_200: float
    rsi: float
    atr: float
    volume_sma: float
    volume_ratio: float


@dataclass
class SentimentData:
    """Market sentiment data."""
    funding_rate: float
    open_interest: float
    oi_change_24h: float
    long_short_ratio: float
    fear_greed_index: int


class MarketDataProvider:
    """
    Market data provider using CCXT.
    
    Provides:
    - OHLCV data for multiple timeframes
    - Technical indicator calculations
    - Order book depth
    - Funding rates and sentiment data
    """
    
    def __init__(
        self,
        exchange_id: str = "binance",
        symbol: str = "BTC/USDT",
        testnet: bool = True,
    ):
        self.exchange_id = exchange_id
        self.symbol = symbol
        self.testnet = testnet
        self._exchange: Optional[ccxt.Exchange] = None
        self._logger = logger.bind(component="MarketDataProvider")
    
    async def initialize(self) -> None:
        """Initialize exchange connection."""
        exchange_class = getattr(ccxt, self.exchange_id)
        
        config = {
            "options": {"defaultType": "future"},
            "enableRateLimit": True,
        }
        
        if self.testnet:
            config["options"]["testnet"] = True
        
        self._exchange = exchange_class(config)
        await self._exchange.load_markets()
        
        self._logger.info(
            "exchange_initialized",
            exchange=self.exchange_id,
            testnet=self.testnet,
        )
    
    async def close(self) -> None:
        """Close exchange connection."""
        if self._exchange:
            await self._exchange.close()
    
    async def get_ohlcv(
        self,
        timeframe: str = "15m",
        limit: int = 100,
    ) -> List[List]:
        """
        Fetch OHLCV candles.
        
        Args:
            timeframe: Candle timeframe (1m, 5m, 15m, 1h, 4h, 1d)
            limit: Number of candles to fetch
            
        Returns:
            List of [timestamp, open, high, low, close, volume]
        """
        if not self._exchange:
            raise RuntimeError("Exchange not initialized")
        
        try:
            ohlcv = await self._exchange.fetch_ohlcv(
                self.symbol,
                timeframe=timeframe,
                limit=limit,
            )
            return ohlcv
        except Exception as e:
            self._logger.error("ohlcv_fetch_failed", error=str(e), timeframe=timeframe)
            return []
    
    async def get_multi_timeframe_ohlcv(
        self,
        timeframes: List[str] = ["15m", "1h", "4h"],
        limit: int = 100,
    ) -> Dict[str, List[List]]:
        """
        Fetch OHLCV for multiple timeframes concurrently.
        
        Args:
            timeframes: List of timeframes
            limit: Candles per timeframe
            
        Returns:
            Dict mapping timeframe to OHLCV data
        """
        tasks = {tf: self.get_ohlcv(tf, limit) for tf in timeframes}
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        
        data = {}
        for tf, result in zip(tasks.keys(), results):
            if isinstance(result, Exception):
                self._logger.error("timeframe_fetch_failed", timeframe=tf, error=str(result))
                data[tf] = []
            else:
                data[tf] = result
        
        return data
    
    async def get_current_price(self) -> float:
        """Get current ticker price."""
        if not self._exchange:
            raise RuntimeError("Exchange not initialized")
        
        ticker = await self._exchange.fetch_ticker(self.symbol)
        return ticker["last"]
    
    async def get_order_book(self, depth: int = 20) -> Dict:
        """
        Fetch order book.
        
        Returns:
            Dict with 'bids' and 'asks' as [[price, size], ...]
        """
        if not self._exchange:
            raise RuntimeError("Exchange not initialized")
        
        try:
            book = await self._exchange.fetch_order_book(self.symbol, limit=depth)
            return {
                "bids": book["bids"][:depth],
                "asks": book["asks"][:depth],
                "timestamp": book.get("timestamp"),
            }
        except Exception as e:
            self._logger.error("orderbook_fetch_failed", error=str(e))
            return {"bids": [], "asks": []}
    
    def calculate_bid_ask_spread(self, order_book: Dict) -> float:
        """Calculate bid-ask spread in basis points."""
        if not order_book["bids"] or not order_book["asks"]:
            return 0.0
        
        best_bid = order_book["bids"][0][0]
        best_ask = order_book["asks"][0][0]
        mid_price = (best_bid + best_ask) / 2
        
        spread_bps = ((best_ask - best_bid) / mid_price) * 10000
        return spread_bps
    
    def calculate_indicators(self, ohlcv: List[List]) -> Optional[Indicators]:
        """
        Calculate technical indicators from OHLCV data.
        
        Args:
            ohlcv: OHLCV data as list of [ts, o, h, l, c, v]
            
        Returns:
            Indicators dataclass with calculated values
        """
        if len(ohlcv) < 200:
            self._logger.warning("insufficient_data", candles=len(ohlcv), required=200)
        
        if len(ohlcv) < 14:
            return None
        
        try:
            # Convert to arrays
            closes = np.array([c[4] for c in ohlcv])
            highs = np.array([c[2] for c in ohlcv])
            lows = np.array([c[3] for c in ohlcv])
            volumes = np.array([c[5] for c in ohlcv])
            
            # EMAs
            ema_8 = self._ema(closes, 8)
            ema_21 = self._ema(closes, 21)
            ema_50 = self._ema(closes, 50) if len(closes) >= 50 else ema_21
            ema_200 = self._ema(closes, 200) if len(closes) >= 200 else ema_50
            
            # RSI
            rsi = self._rsi(closes, 14)
            
            # ATR
            atr = self._atr(highs, lows, closes, 14)
            
            # Volume
            volume_sma = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
            volume_ratio = volumes[-1] / volume_sma if volume_sma > 0 else 1.0
            
            return Indicators(
                ema_8=float(ema_8),
                ema_21=float(ema_21),
                ema_50=float(ema_50),
                ema_200=float(ema_200),
                rsi=float(rsi),
                atr=float(atr),
                volume_sma=float(volume_sma),
                volume_ratio=float(volume_ratio),
            )
        except Exception as e:
            self._logger.error("indicator_calc_failed", error=str(e))
            return None
    
    def _ema(self, data: np.ndarray, period: int) -> float:
        """Calculate EMA."""
        if len(data) < period:
            return float(data[-1]) if len(data) > 0 else 0.0
        
        weights = np.exp(np.linspace(-1., 0., period))
        weights /= weights.sum()
        ema = np.convolve(data, weights, mode='valid')[-1]
        return float(ema)
    
    def _rsi(self, closes: np.ndarray, period: int = 14) -> float:
        """Calculate RSI."""
        if len(closes) < period + 1:
            return 50.0
        
        deltas = np.diff(closes)
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.mean(gains[-period:])
        avg_loss = np.mean(losses[-period:])
        
        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return float(rsi)
    
    def _atr(
        self,
        highs: np.ndarray,
        lows: np.ndarray,
        closes: np.ndarray,
        period: int = 14,
    ) -> float:
        """Calculate ATR."""
        if len(closes) < period + 1:
            return float(highs[-1] - lows[-1]) if len(highs) > 0 else 0.0
        
        tr_list = []
        for i in range(1, len(closes)):
            high_low = highs[i] - lows[i]
            high_close = abs(highs[i] - closes[i-1])
            low_close = abs(lows[i] - closes[i-1])
            tr = max(high_low, high_close, low_close)
            tr_list.append(tr)
        
        atr = np.mean(tr_list[-period:])
        return float(atr)
    
    async def get_funding_rate(self) -> Optional[float]:
        """
        Fetch current funding rate.
        
        Returns:
            Annualized funding rate percentage
        """
        if not self._exchange:
            return None
        
        try:
            # This varies by exchange - Binance specific
            if hasattr(self._exchange, 'fetch_funding_rate'):
                funding = await self._exchange.fetch_funding_rate(self.symbol)
                # Convert to annualized percentage
                rate = funding.get("fundingRate", 0)
                annualized = rate * 3 * 365 * 100  # 8-hour funding -> annual %
                return annualized
            return None
        except Exception as e:
            self._logger.warning("funding_rate_unavailable", error=str(e))
            return None
    
    async def get_sentiment_data(self) -> SentimentData:
        """
        Fetch market sentiment data.
        
        Note: Some data sources may require external APIs (Coinglass, etc.)
        This provides mock data where real APIs are unavailable.
        """
        funding_rate = await self.get_funding_rate() or 0.0
        
        # TODO: Integrate real sentiment APIs (Coinglass, LunarCrush, etc.)
        # For now, return mock/default data
        return SentimentData(
            funding_rate=funding_rate,
            open_interest=0.0,  # Would need Coinglass API
            oi_change_24h=0.0,
            long_short_ratio=1.0,
            fear_greed_index=50,  # Would need Alternative.me API
        )
    
    async def build_market_context(self) -> Dict:
        """
        Build complete market context for swarm analysis.
        
        Returns:
            Dict with all market data needed by agents
        """
        # Fetch all data concurrently
        ohlcv_task = self.get_multi_timeframe_ohlcv(["15m", "1h", "4h"])
        price_task = self.get_current_price()
        book_task = self.get_order_book()
        sentiment_task = self.get_sentiment_data()
        
        ohlcv_data, current_price, order_book, sentiment = await asyncio.gather(
            ohlcv_task, price_task, book_task, sentiment_task
        )
        
        # Calculate indicators from 1h data (most relevant)
        indicators = None
        if ohlcv_data.get("1h"):
            indicators = self.calculate_indicators(ohlcv_data["1h"])
        
        # Build context
        context = {
            "symbol": self.symbol,
            "current_price": current_price,
            "timestamp": datetime.utcnow().isoformat(),
            
            # OHLCV by timeframe
            "ohlcv_15m": ohlcv_data.get("15m", []),
            "ohlcv_1h": ohlcv_data.get("1h", []),
            "ohlcv_4h": ohlcv_data.get("4h", []),
            
            # Technical indicators
            "indicators": {
                "ema": {
                    "ema_8": indicators.ema_8 if indicators else None,
                    "ema_21": indicators.ema_21 if indicators else None,
                    "ema_50": indicators.ema_50 if indicators else None,
                    "ema_200": indicators.ema_200 if indicators else None,
                },
                "rsi": indicators.rsi if indicators else None,
                "atr": indicators.atr if indicators else None,
                "volume_profile": {
                    "sma": indicators.volume_sma if indicators else None,
                    "ratio": indicators.volume_ratio if indicators else None,
                },
            } if indicators else {},
            
            # ATR for risk manager
            "atr": indicators.atr if indicators else 0.0,
            
            # Order book
            "order_book": order_book,
            "bid_ask_spread": self.calculate_bid_ask_spread(order_book),
            
            # Sentiment
            "funding_rate": sentiment.funding_rate,
            "open_interest": sentiment.open_interest,
            "oi_change_24h": sentiment.oi_change_24h,
            "long_short_ratio": sentiment.long_short_ratio,
            "fear_greed_index": sentiment.fear_greed_index,
            
            # Session info
            "current_hour_utc": datetime.utcnow().hour,
        }
        
        return context
