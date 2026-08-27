import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix
from typing import Dict, Any

def evaluate(y_true: pd.Series, y_pred: pd.Series, y_prob: pd.Series, attack_family_col: pd.Series) -> Dict[str, Any]:
    """
    Evaluates the model's performance and calculates required metrics.
    """
    precision = float(precision_score(y_true, y_pred, zero_division=0))
    recall = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    
    # Handle single class case safely
    if len(y_true.unique()) > 1:
        roc_auc = float(roc_auc_score(y_true, y_prob))
    else:
        roc_auc = 0.5
        
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0
    
    # Attack success rate (overall) = Fraud missed / Total Fraud = FNR
    attack_success_rate = fnr
    
    # Per-family metrics
    df = pd.DataFrame({
        'y_true': y_true,
        'y_pred': y_pred,
        'family': attack_family_col
    })
    
    per_family = {}
    fraud_df = df[df['y_true'] == 1]
    
    for family in fraud_df['family'].unique():
        if pd.isna(family) or family is None:
            continue
        family_df = fraud_df[fraud_df['family'] == family]
        total = len(family_df)
        detected = len(family_df[family_df['y_pred'] == 1])
        missed = total - detected
        success_rate = missed / total if total > 0 else 0.0
        
        per_family[family] = {
            'total': total,
            'detected': detected,
            'missed': missed,
            'attack_success_rate': success_rate,
            'detection_rate': 1.0 - success_rate
        }
        
    return {
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'fpr': fpr,
        'fnr': fnr,
        'roc_auc': roc_auc,
        'attack_success_rate': attack_success_rate,
        'per_family': per_family,
        'confusion_matrix': {
            'tn': int(tn),
            'fp': int(fp),
            'fn': int(fn),
            'tp': int(tp)
        }
    }

def assert_split_disjointness(train_ids, val_ids, attack_gen_ids, unseen_test_ids):
    s_train = set(train_ids)
    s_val = set(val_ids)
    s_attack = set(attack_gen_ids)
    s_unseen = set(unseen_test_ids)
    
    overlap = s_unseen.intersection(s_train) | s_unseen.intersection(s_val) | s_unseen.intersection(s_attack)
    print(f"Overlap count between unseen_test and training data: {len(overlap)}")
    
    # unseen must not overlap with anything
    if overlap:
        raise ValueError(f"unseen_test split overlaps with training/val/attack_gen data! Overlap count: {len(overlap)}")
