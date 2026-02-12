"""
Technical Indicator Engine v3.0
Proven, battle-tested indicators using only numpy.
Each function is pure (no state), takes price/volume arrays, returns floats.
"""

import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field


@dataclass
class IndicatorSnapshot:
    """All indicators computed for a single point in time."""
    ema_fast: float = 0.0
    ema_slow: float = 0.0
    ema_crossover: int = 0       # +1 = bullish cross, -1 = bearish cross, 0 = no cross
    rsi: float = 50.0
    atr: float = 0.0
    vwap: float = 0.0
    volume_ratio: float = 1.0
    bollinger_upper: float = 0.0
    bollinger_lower: float = 0.0
    bollinger_mid: float = 0.0
    trend_direction: int = 0     # +1 = up, -1 = down, 0 = sideways
    signal_strength: float = 0.0 # 0.0 to 1.0


class TechnicalIndicatorEngine:
    """
    Computes technical indicators from price/volume history.
    All methods are stateless — pass in the data, get the result.
    """

    @staticmethod
    def ema(prices: List[float], period: int) -> float:
        """
        Exponential Moving Average.
        More weight on recent prices. Standard for trend detection.
        """
        if len(prices) < period:
            return np.mean(prices) if prices else 0.0

        multiplier = 2.0 / (period + 1)
        ema_val = np.mean(prices[:period])  # SMA seed

        for price in prices[period:]:
            ema_val = (price - ema_val) * multiplier + ema_val

        return ema_val

    @staticmethod
    def ema_series(prices: List[float], period: int) -> List[float]:
        """Full EMA series for crossover detection."""
        if len(prices) < period:
            return [np.mean(prices)] * len(prices) if prices else []

        multiplier = 2.0 / (period + 1)
        ema_vals = [np.mean(prices[:period])]

        for i in range(period, len(prices)):
            new_ema = (prices[i] - ema_vals[-1]) * multiplier + ema_vals[-1]
            ema_vals.append(new_ema)

        return ema_vals

    @staticmethod
    def rsi(prices: List[float], period: int = 14) -> float:
        """
        Relative Strength Index (Wilder's method).
        > 70 = overbought, < 30 = oversold.
        """
        if len(prices) < period + 1:
            return 50.0  # Neutral when insufficient data

        deltas = np.diff(prices[-(period + 1):])
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)

        avg_gain = np.mean(gains)
        avg_loss = np.mean(losses)

        if avg_loss == 0:
            return 100.0
        
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

    @staticmethod
    def atr(highs: List[float], lows: List[float], closes: List[float],
            period: int = 14) -> float:
        """
        Average True Range — measures volatility.
        Used for stop-loss placement and position sizing.
        """
        if len(closes) < 2:
            return 0.0

        # For tick data where we don't have OHLC, approximate
        if not highs or not lows:
            price_changes = np.abs(np.diff(closes[-min(period + 1, len(closes)):]))
            return float(np.mean(price_changes)) if len(price_changes) > 0 else 0.0

        n = min(period + 1, len(closes), len(highs), len(lows))
        tr_values = []

        for i in range(1, n):
            high_low = highs[-n + i] - lows[-n + i]
            high_close = abs(highs[-n + i] - closes[-n + i - 1])
            low_close = abs(lows[-n + i] - closes[-n + i - 1])
            tr_values.append(max(high_low, high_close, low_close))

        return float(np.mean(tr_values)) if tr_values else 0.0

    @staticmethod
    def atr_from_prices(prices: List[float], period: int = 14) -> float:
        """
        Simplified ATR from price series only (no OHLC needed).
        Uses absolute price changes as a proxy for True Range.
        """
        if len(prices) < period + 1:
            if len(prices) >= 2:
                return float(np.mean(np.abs(np.diff(prices))))
            return abs(prices[-1] * 0.005) if prices else 0.0

        changes = np.abs(np.diff(prices[-(period + 1):]))
        return float(np.mean(changes))

    @staticmethod
    def vwap(prices: List[float], volumes: List[float],
             period: int = 20) -> float:
        """
        Volume Weighted Average Price.
        Institutional benchmark — price above VWAP = bullish bias.
        """
        n = min(period, len(prices), len(volumes))
        if n == 0:
            return prices[-1] if prices else 0.0

        p = np.array(prices[-n:])
        v = np.array(volumes[-n:])

        total_volume = np.sum(v)
        if total_volume == 0:
            return float(np.mean(p))

        return float(np.sum(p * v) / total_volume)

    @staticmethod
    def volume_ratio(volumes: List[float], period: int = 20) -> float:
        """
        Current volume relative to the average.
        > 1.2 = above-average activity (confirms moves).
        """
        if len(volumes) < 2:
            return 1.0

        n = min(period, len(volumes) - 1)
        avg_vol = np.mean(volumes[-(n + 1):-1])

        if avg_vol == 0:
            return 1.0

        return float(volumes[-1] / avg_vol)

    @staticmethod
    def bollinger_bands(prices: List[float], period: int = 20,
                        num_std: float = 2.0) -> Tuple[float, float, float]:
        """
        Bollinger Bands: (upper, middle, lower).
        Price near upper = overbought, near lower = oversold.
        """
        n = min(period, len(prices))
        if n < 2:
            p = prices[-1] if prices else 0.0
            return (p, p, p)

        window = prices[-n:]
        mid = float(np.mean(window))
        std = float(np.std(window))

        return (mid + num_std * std, mid, mid - num_std * std)

    @staticmethod
    def detect_ema_crossover(prices: List[float],
                              fast_period: int = 9,
                              slow_period: int = 21) -> int:
        """
        Detect EMA crossover.
        Returns: +1 (bullish cross), -1 (bearish cross), 0 (no cross).
        """
        min_needed = slow_period + 2
        if len(prices) < min_needed:
            return 0

        fast_series = TechnicalIndicatorEngine.ema_series(prices, fast_period)
        slow_series = TechnicalIndicatorEngine.ema_series(prices, slow_period)

        if len(slow_series) < 2 or len(fast_series) < 2:
            return 0

        # Both series end at the last price point.
        # fast_series starts at index fast_period-1, slow_series at slow_period-1
        # Align by taking the last 2 values from each
        fast_now = fast_series[-1]
        fast_prev = fast_series[-2]
        slow_now = slow_series[-1]
        slow_prev = slow_series[-2]

        # Bullish cross: fast crosses above slow
        if fast_prev <= slow_prev and fast_now > slow_now:
            return 1
        # Bearish cross: fast crosses below slow
        elif fast_prev >= slow_prev and fast_now < slow_now:
            return -1

        return 0

    def compute_all(self, prices: List[float], volumes: List[float],
                    config: Dict[str, Any] = None) -> IndicatorSnapshot:
        """
        Compute all indicators at once from price and volume history.
        Returns a complete IndicatorSnapshot.
        """
        if config is None:
            config = {
                'ema_fast': 9,
                'ema_slow': 21,
                'rsi_period': 14,
                'atr_period': 14,
                'volume_avg_period': 20,
                'bollinger_period': 20,
            }

        fast_p = config.get('ema_fast', 9)
        slow_p = config.get('ema_slow', 21)
        rsi_p = config.get('rsi_period', 14)
        atr_p = config.get('atr_period', 14)
        vol_p = config.get('volume_avg_period', 20)
        bb_p = config.get('bollinger_period', 20)

        ema_f = self.ema(prices, fast_p)
        ema_s = self.ema(prices, slow_p)
        crossover = self.detect_ema_crossover(prices, fast_p, slow_p)
        rsi_val = self.rsi(prices, rsi_p)
        atr_val = self.atr_from_prices(prices, atr_p)
        vwap_val = self.vwap(prices, volumes, vol_p)
        vol_ratio = self.volume_ratio(volumes, vol_p)
        bb_upper, bb_mid, bb_lower = self.bollinger_bands(prices, bb_p)

        # Determine trend direction
        if ema_f > ema_s * 1.001:
            trend = 1
        elif ema_f < ema_s * 0.999:
            trend = -1
        else:
            trend = 0

        # Compute composite signal strength (0-1)
        strength = 0.0
        factors = 0

        # EMA alignment
        if trend != 0:
            strength += 0.3
            factors += 1

        # RSI confirmation (not extreme)
        if 30 < rsi_val < 70:
            strength += 0.2
            factors += 1

        # Volume confirmation
        if vol_ratio > 1.2:
            strength += 0.3
            factors += 1

        # Price vs VWAP alignment
        if prices and ((trend == 1 and prices[-1] > vwap_val) or
                       (trend == -1 and prices[-1] < vwap_val)):
            strength += 0.2
            factors += 1

        return IndicatorSnapshot(
            ema_fast=ema_f,
            ema_slow=ema_s,
            ema_crossover=crossover,
            rsi=rsi_val,
            atr=atr_val,
            vwap=vwap_val,
            volume_ratio=vol_ratio,
            bollinger_upper=bb_upper,
            bollinger_lower=bb_lower,
            bollinger_mid=bb_mid,
            trend_direction=trend,
            signal_strength=min(strength, 1.0)
        )
