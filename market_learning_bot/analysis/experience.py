import json
import os
import pandas as pd
from datetime import datetime
from typing import Dict, List

class ExperienceBuffer:
    """
    Persistent storage for tracking bot predictions vs actual outcomes.
    Enables 'Learning from Mistake' by calculating historical accuracy.
    """
    def __init__(self, storage_path: str = "market_learning_bot/data/experience.json"):
        self.storage_path = storage_path
        self.experience = self._load()

    def _load(self) -> List:
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, 'r') as f:
                    return json.load(f)
            except:
                return []
        return []

    def _save(self):
        os.makedirs(os.path.dirname(self.storage_path), exist_ok=True)
        with open(self.storage_path, 'w') as f:
            json.dump(self.experience, f, indent=4)

    def record_prediction(self, symbol: str, prediction: Dict, current_price: float):
        """Saves a prediction to be verified later."""
        entry = {
            'symbol': symbol,
            'timestamp': datetime.now().isoformat(),
            'predicted_prob': prediction.get('probability'),
            'pattern': prediction.get('pattern'),
            'entry_price': current_price,
            'verified': False
        }
        self.experience.append(entry)
        self._save()

    def verify_outcomes(self, fetcher):
        """Checks past predictions against current market data to 'learn'."""
        updated = False
        for entry in self.experience:
            if not entry['verified']:
                # See if enough time has passed (we predict 3 periods ahead)
                # For this educational version, we simulate the verify on next run
                # In production, we'd check window logic
                try:
                    current_price = fetcher.get_current_price(entry['symbol'])
                    if current_price:
                        actual_move = (current_price / entry['entry_price']) - 1
                        predicted_move = 1 if entry['predicted_prob'] > 0.5 else 0
                        actual_dir = 1 if actual_move > 0.01 else 0 # 1% threshold
                        
                        entry['actual_move'] = actual_move
                        entry['success'] = (predicted_move == actual_dir)
                        entry['verified'] = True
                        updated = True
                except:
                    continue
        if updated:
            self._save()

    def get_calibration_score(self) -> float:
        """Returns the bot's current intelligence rating (Win Rate)."""
        verified = [e for e in self.experience if e.get('verified')]
        if not verified: return 0.5 # Neutral start
        
        wins = sum(1 for e in verified if e.get('success'))
        return wins / len(verified)
