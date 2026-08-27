import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from typing import Tuple

class BlueTeamModel:
    def __init__(self):
        self.rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, class_weight="balanced")
        self.iso = IsolationForest(n_estimators=100, contamination=0.05, random_state=42)
        self.feature_names = []
        
    def train(self, X_train: pd.DataFrame, y_train: pd.Series):
        self.feature_names = X_train.columns.tolist()
        
        # Train supervised model
        self.rf.fit(X_train, y_train)
        
        # Train anomaly detection on legitimate data only
        legit_mask = (y_train == 0)
        X_legit = X_train[legit_mask]
        if len(X_legit) > 0:
            self.iso.fit(X_legit)
        else:
            self.iso.fit(X_train) # Fallback if no legit data
            
        return self

    def predict_risk(self, X: pd.DataFrame) -> Tuple[pd.Series, pd.Series]:
        """
        Returns:
            risk_scores: Series of float 0-100
            decisions: Series of str ('approve', 'verify', 'block')
        """
        # Ensure column order matches
        X = X[self.feature_names]
        
        # Random forest probability of fraud (class 1)
        # Handle case where model only saw 1 class (e.g. in bad tests)
        if len(self.rf.classes_) > 1:
            rf_prob = self.rf.predict_proba(X)[:, 1]
        else:
            rf_prob = [float(self.rf.classes_[0])] * len(X)
            
        # Isolation forest anomaly score (-1 for anomalies, 1 for normal)
        # Convert to 0-1 probability of being anomalous
        iso_decision = self.iso.decision_function(X)
        # decision_function returns negative for anomalies, positive for normal
        # We want higher score = more anomalous
        # Typical range is around -0.5 to 0.5. Let's normalize it somewhat.
        # Just simple inversion and scaling:
        iso_prob = 0.5 - (iso_decision * 0.5)
        iso_prob = [max(0.0, min(1.0, p)) for p in iso_prob]
        
        # Blend probabilities
        blended_prob = [0.7 * r + 0.3 * i for r, i in zip(rf_prob, iso_prob)]
        
        risk_scores = pd.Series([round(p * 100, 1) for p in blended_prob], index=X.index)
        
        def decide(score):
            if score >= 75: return 'block'
            if score >= 40: return 'verify'
            return 'approve'
            
        decisions = risk_scores.apply(decide)
        
        return risk_scores, decisions
        
def save(model: BlueTeamModel, path: str):
    joblib.dump(model, path)
    
def load(path: str) -> BlueTeamModel:
    return joblib.load(path)
