"""
Universal Market Adapter
Handles any asset class: Crypto, Forex, Stocks, Commodities, Derivatives
"""

from typing import Dict, List, Optional, Callable, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum, auto
import asyncio
import numpy as np
from datetime import datetime, timedelta


class AssetClass(Enum):
    CRYPTO_SPOT = auto()
    CRYPTO_PERP = auto()
    CRYPTO_OPTION = auto()
    FOREX_MAJOR = auto()
    FOREX_MINOR = auto()
    FOREX_EXOTIC = auto()
    EQUITY = auto()
    EQUITY_OPTION = auto()
    FUTURES = auto()
    COMMODITY = auto()
    BOND = auto()
    INDEX = auto()
    ETF = auto()


@dataclass
class MarketSpec:
    """Market specification for any asset"""
    asset_class: AssetClass
    symbol: str
    exchange: str
    tick_size: float
    lot_size: float
    min_order_size: float
    max_leverage: float = 1.0
    trading_hours: str = "24/7"
    settlement_currency: str = "USD"
    is_inverse: bool = False  # For inverse contracts
    
    # Market microstructure
    maker_fee: float = 0.0
    taker_fee: float = 0.0
    slippage_model: str = "linear"
    
    # Risk parameters
    max_position_size: float = float('inf')
    margin_type: str = "cross"  # cross or isolated


@dataclass
class UniversalTick:
    """Normalized tick data for any market"""
    timestamp: datetime
    symbol: str
    price: float
    size: float
    side: str  # 'buy' or 'sell'
    
    # Extended data
    bid: float = 0.0
    ask: float = 0.0
    bid_size: float = 0.0
    ask_size: float = 0.0
    
    # Market-specific
    liquidation: bool = False
    is_market_order: bool = True
    
    # Metadata
    received_at: datetime = field(default_factory=datetime.now)
    latency_ms: float = 0.0


class MarketDataNormalizer:
    """
    Normalizes any market data format to universal internal representation.
    """
    
    def __init__(self):
        self.specs: Dict[str, MarketSpec] = {}
        self.normalizers: Dict[AssetClass, Callable] = {
            AssetClass.CRYPTO_SPOT: self._normalize_crypto,
            AssetClass.CRYPTO_PERP: self._normalize_crypto,
            AssetClass.FOREX_MAJOR: self._normalize_forex,
            AssetClass.EQUITY: self._normalize_equity,
            AssetClass.FUTURES: self._normalize_futures,
            AssetClass.COMMODITY: self._normalize_commodity,
        }
    
    def register_spec(self, spec: MarketSpec):
        """Register market specification"""
        self.specs[spec.symbol] = spec
    
    def normalize(self, 
                  raw_data: Dict,
                  symbol: str,
                  source_type: AssetClass) -> UniversalTick:
        """Convert raw data to universal format"""
        
        # Auto-register spec if not exists
        if symbol not in self.specs:
            self.specs[symbol] = MarketSpec(
                asset_class=source_type,
                symbol=symbol,
                exchange="unknown",
                tick_size=0.01,
                lot_size=1.0,
                min_order_size=0.001
            )
        
        spec = self.specs[symbol]
        
        normalizer = self.normalizers.get(source_type)
        if not normalizer:
            # Default normalizer
            return self._default_normalize(raw_data, spec)
        
        return normalizer(raw_data, spec)
    
    def _default_normalize(self, data: Dict, spec: MarketSpec) -> UniversalTick:
        """Default normalization for unknown asset types"""
        return UniversalTick(
            timestamp=datetime.now(),
            symbol=spec.symbol,
            price=float(data.get('price', data.get('p', 0))),
            size=float(data.get('size', data.get('q', 0))),
            side='buy' if data.get('side', data.get('m', False)) else 'sell',
            bid=float(data.get('bid', data.get('b', 0))),
            ask=float(data.get('ask', data.get('a', 0)))
        )
    
    def _normalize_crypto(self, data: Dict, spec: MarketSpec) -> UniversalTick:
        """Normalize cryptocurrency data"""
        return UniversalTick(
            timestamp=datetime.fromtimestamp(data['T'] / 1000) if 'T' in data else datetime.now(),
            symbol=spec.symbol,
            price=float(data['p']),
            size=float(data['q']),
            side='buy' if data.get('m', False) else 'sell',
            bid=float(data.get('b', 0)),
            ask=float(data.get('a', 0)),
            bid_size=float(data.get('B', 0)),
            ask_size=float(data.get('A', 0)),
            liquidation=data.get('liq', False)
        )
    
    def _normalize_forex(self, data: Dict, spec: MarketSpec) -> UniversalTick:
        """Normalize forex data"""
        return UniversalTick(
            timestamp=datetime.now(),  # Forex often doesn't have precise timestamps
            symbol=spec.symbol,
            price=float(data['rate']),
            size=float(data.get('amount', 100000)),  # Standard lot
            side='buy' if data.get('direction') == 1 else 'sell',
            bid=float(data['bid']),
            ask=float(data['ask']),
            bid_size=float(data.get('bid_size', 1000000)),
            ask_size=float(data.get('ask_size', 1000000))
        )
    
    def _normalize_equity(self, data: Dict, spec: MarketSpec) -> UniversalTick:
        """Normalize stock/equity data"""
        ts = data.get('timestamp', datetime.now().isoformat())
        if isinstance(ts, str):
            try:
                timestamp = datetime.strptime(ts, '%Y-%m-%d %H:%M:%S.%f')
            except ValueError:
                timestamp = datetime.now()
        else:
            timestamp = ts
        
        return UniversalTick(
            timestamp=timestamp,
            symbol=spec.symbol,
            price=float(data['price']),
            size=int(data['size']),
            side='buy' if data.get('side', 'B') == 'B' else 'sell',
            bid=float(data.get('bid', 0)),
            ask=float(data.get('ask', 0))
        )
    
    def _normalize_futures(self, data: Dict, spec: MarketSpec) -> UniversalTick:
        """Normalize futures data"""
        return UniversalTick(
            timestamp=datetime.now(),
            symbol=spec.symbol,
            price=float(data['last']),
            size=int(data['volume']),
            side='buy',  # Futures often don't specify side
            bid=float(data['bid']),
            ask=float(data['ask'])
        )
    
    def _normalize_commodity(self, data: Dict, spec: MarketSpec) -> UniversalTick:
        """Normalize commodity data"""
        return UniversalTick(
            timestamp=datetime.now(),
            symbol=spec.symbol,
            price=float(data['price']),
            size=float(data['quantity']),
            side='buy' if data.get('side') == 1 else 'sell'
        )


class CrossMarketAnalyzer:
    """
    Analyzes relationships between different markets.
    Enables arbitrage and correlation trading.
    """
    
    def __init__(self):
        self.correlation_matrix: Dict[str, Dict[str, float]] = {}
        self.lead_lag: Dict[str, Dict[str, float]] = {}  # Who leads whom
        self.cointegration_pairs: List[Tuple[str, str]] = []
        
    def update_correlation(self, 
                          returns: Dict[str, List[float]],
                          window: int = 100):
        """Update rolling correlation matrix"""
        assets = list(returns.keys())
        
        for i, asset1 in enumerate(assets):
            for asset2 in assets[i+1:]:
                if len(returns[asset1]) >= window and len(returns[asset2]) >= window:
                    corr = np.corrcoef(
                        returns[asset1][-window:],
                        returns[asset2][-window:]
                    )[0, 1]
                    
                    if asset1 not in self.correlation_matrix:
                        self.correlation_matrix[asset1] = {}
                    if asset2 not in self.correlation_matrix:
                        self.correlation_matrix[asset2] = {}
                    
                    self.correlation_matrix[asset1][asset2] = corr
                    self.correlation_matrix[asset2][asset1] = corr
    
    def find_arbitrage_opportunities(self, 
                                     prices: Dict[str, float],
                                     specs: Dict[str, MarketSpec]) -> List[Dict]:
        """Find cross-market arbitrage opportunities"""
        opportunities = []
        
        # Check for price discrepancies
        assets = list(prices.keys())
        for i, asset1 in enumerate(assets):
            for asset2 in assets[i+1:]:
                if self._is_same_underlying(asset1, asset2):
                    price_diff = abs(prices[asset1] - prices[asset2])
                    diff_pct = price_diff / min(prices[asset1], prices[asset2])
                    
                    # Account for trading costs
                    spec1 = specs.get(asset1)
                    spec2 = specs.get(asset2)
                    
                    if spec1 and spec2:
                        total_cost = (spec1.taker_fee + 
                                     spec2.taker_fee + 
                                     diff_pct * 0.001)  # Slippage estimate
                    else:
                        total_cost = diff_pct * 0.001
                    
                    if diff_pct > total_cost * 2:  # 2x cost for profit
                        opportunities.append({
                            'pair': (asset1, asset2),
                            'price_diff': price_diff,
                            'diff_pct': diff_pct,
                            'expected_profit': diff_pct - total_cost,
                            'direction': 'buy_low_sell_high',
                            'urgency': 'high' if diff_pct > total_cost * 3 else 'medium'
                        })
        
        return opportunities
    
    def _is_same_underlying(self, asset1: str, asset2: str) -> bool:
        """Determine if two assets represent the same underlying"""
        # Simplified logic - would be more complex in production
        base1 = asset1.split('-')[0].split('/')[0]
        base2 = asset2.split('-')[0].split('/')[0]
        return base1 == base2
    
    def get_leading_indicator(self, target: str) -> Optional[str]:
        """Find which market leads the target market"""
        if target not in self.lead_lag:
            return None
        
        leader = max(self.lead_lag[target].items(), key=lambda x: x[1])
        return leader[0] if leader[1] > 0.7 else None
