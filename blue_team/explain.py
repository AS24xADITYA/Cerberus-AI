import pandas as pd
import numpy as np

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

from .features import get_feature_columns
from genai_narrative.narrator import phrase_explanation

def explain_transaction(model, transaction_features: dict, customer_dict: dict = None) -> dict:
    """
    Returns an explanation separating evidence and confidence.
    """
    # Convert single dict to DataFrame
    df = pd.DataFrame([transaction_features])
    
    # 1. Compute Confidence
    risk_score, decision = model.predict_risk(df)
    score = risk_score.iloc[0]
    
    # 2. Compute Evidence
    evidence = []
    
    # Attempt SHAP if available
    if HAS_SHAP and hasattr(model.rf, 'estimators_'):
        try:
            explainer = shap.TreeExplainer(model.rf)
            shap_values = explainer.shap_values(df)
            
            if isinstance(shap_values, list):
                sv = shap_values[1][0] # Fraud class
            else:
                sv = shap_values[0]
                
            # Get top 3 features by absolute SHAP value
            feature_names = model.feature_names
            top_indices = np.argsort(np.abs(sv))[-3:][::-1]
            
            for idx in top_indices:
                fname = feature_names[idx]
                val = df[fname].iloc[0]
                contribution = sv[idx]
                if contribution > 0: # Only care about factors increasing risk
                    evidence.append(f"{fname} (value: {val:.2f}) increased risk score.")
        except Exception:
            evidence = [] # Fall back to manual
            
    # Fallback / manual logic if SHAP fails or not available, or didn't find positive evidence
    if not evidence:
        # Check standard deviations
        if df.get('amount_z_score', pd.Series([0])).iloc[0] > 2:
            evidence.append(f"Transaction amount is {df['amount_z_score'].iloc[0]:.1f} std-devs from baseline.")
        if df.get('is_new_device_for_customer', pd.Series([0])).iloc[0] > 0:
            evidence.append("Unrecognized device for this customer.")
        if df.get('is_new_recipient', pd.Series([0])).iloc[0] > 0:
            evidence.append("First time transferring to this recipient.")
        if df.get('is_outside_active_hours', pd.Series([0])).iloc[0] > 0:
            evidence.append("Transaction occurred outside customer's typical active hours.")
        if df.get('is_far_from_home', pd.Series([0])).iloc[0] > 0:
            evidence.append("Transaction location significantly far from home.")
        if df.get('txn_count_last_1h', pd.Series([0])).iloc[0] > 5:
            evidence.append("Unusually high transaction velocity in the last hour.")
            
        if not evidence:
            evidence.append("Model detected subtle anomalies based on historical combinations.")
            
    # Optional GenAI Phrasing
    narrative = phrase_explanation(tuple(evidence))
    
    return {
        "confidence": {
            "score": score,
            "decision": decision.iloc[0]
        },
        "evidence": evidence,
        "narrative": narrative
    }
