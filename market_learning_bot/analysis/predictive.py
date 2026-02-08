import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from .technical import TechnicalAnalyzer

class PatternLearner:
    """Uses ML to identify future patterns from historical data."""
    
    def __init__(self, n_estimators: int = 100):
        self.model = RandomForestClassifier(n_estimators=n_estimators, random_state=42)
        self.analyzer = TechnicalAnalyzer()
        self.is_trained = False

    def prepare_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineers features for the ML model."""
        if df.empty:
            return pd.DataFrame()
            
        # 1. Add standard indicators
        df = self.analyzer.add_indicators(df.copy())
        
        # 2. Extract Features
        features = pd.DataFrame(index=df.index)
        features['rsi'] = df['RSI_14']
        features['rsi_lag'] = df['RSI_14'].shift(1)
        features['macd_h'] = df['MACD_Hist']
        
        # Volatility & Momentum
        returns = np.log(df['close'] / df['close'].shift(1))
        features['volatility'] = returns.rolling(window=20).std() * np.sqrt(252)
        features['returns_5d'] = df['close'].pct_change(5)
        
        # BB Distances
        features['upper_dist'] = (df['BB_Upper'] - df['close']) / df['close']
        features['lower_dist'] = (df['close'] - df['BB_Lower']) / df['close']
        
        # Target: Is price 1% higher within the next 3 bars?
        # This makes the model more stable than just predicting the next candle
        future_max = df['close'].shift(-3).rolling(window=3).max()
        features['target'] = (future_max > df['close'] * 1.01).astype(int)
        
        return features.dropna()

    def train(self, df: pd.DataFrame):
        """Trains the pattern recognition model."""
        data = self.prepare_features(df)
        if len(data) < 50:
            return False, "Not enough data to train (need at least 50 periods)."
            
        X = data.drop(columns=['target'])
        y = data['target']
        
        self.model.fit(X, y)
        self.is_trained = True
        return True, "Model trained successfully."

    def predict_next(self, df: pd.DataFrame) -> dict:
        """Predicts the probability of the next candle being bullish."""
        if not self.is_trained:
            success, msg = self.train(df)
            if not success:
                return {'error': msg}
                
        # Get latest feature row
        data = self.prepare_features(df)
        if data.empty:
            return {'error': "Feature engineering failed."}
            
        latest_X = data.drop(columns=['target']).tail(1)
        
        proba = self.model.predict_proba(latest_X)[0] # [Prob(0), Prob(1)]
        bullish_prob = proba[1]
        
        sentiment = "Neutral"
        if bullish_prob > 0.6: sentiment = "Bullish Pattern Identified"
        elif bullish_prob < 0.4: sentiment = "Bearish Pattern Identified"
        
        return {
            'probability': bullish_prob,
            'pattern': sentiment,
            'confidence': max(proba)
        }
