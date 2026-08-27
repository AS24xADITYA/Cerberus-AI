import pandas as pd
import numpy as np
import random
import uuid
import datetime
from typing import List

from blue_team.features import extract_features, get_feature_columns
from blue_team.model import BlueTeamModel

def generate_harder_variants(family: str, 
                             customers_df: pd.DataFrame, 
                             merchants_df: pd.DataFrame, 
                             recipients_df: pd.DataFrame, 
                             missed_txns: pd.DataFrame,
                             model: BlueTeamModel,
                             count: int, 
                             split: str = "train", 
                             data_dir: str = "data/attacks") -> pd.DataFrame:
    """
    Uses vectorized local search to find mutations of missed transactions 
    that minimize the Blue Team model's risk score.
    """
    if missed_txns.empty:
        return pd.DataFrame()
        
    # 1. Isolate missed transactions for this family
    family_missed = missed_txns[missed_txns['attack_family'] == family]
    if family_missed.empty:
        family_missed = missed_txns
        
    # 2. Sample 'count' transactions as base for mutation
    if len(family_missed) >= count:
        base_txns = family_missed.sample(n=count)
    else:
        base_txns = family_missed.sample(n=count, replace=True)
        
    # Get original risk scores for demonstration
    base_features = extract_features(base_txns, customers_df, merchants_df, recipients_df)
    base_X = base_features[get_feature_columns()]
    base_probs, _ = model.predict_risk(base_X)
    
    N_CANDIDATES = 10
    candidates = []
    
    # 3. Create N candidates per base transaction
    for i, (_, row) in enumerate(base_txns.iterrows()):
        parent_id = row['transaction_id']
        orig_prob = base_probs.iloc[i]
        
        for j in range(N_CANDIDATES):
            mutated = row.copy()
            # Mutate amount
            mutated['amount'] = max(0.01, mutated['amount'] * random.uniform(0.5, 1.5))
            
            # Mutate timestamp slightly (shift by -12 to +12 hours)
            ts = pd.to_datetime(mutated['timestamp'])
            shifted_ts = ts + datetime.timedelta(hours=random.uniform(-12, 12))
            mutated['timestamp'] = shifted_ts.isoformat()
            
            # Randomly swap device or location 20% of the time
            if random.random() < 0.2:
                mutated['device_id'] = str(uuid.uuid4())
            if random.random() < 0.2:
                mutated['location'] = "Simulated Origin"
                
            mutated['transaction_id'] = f"mut_{parent_id}_{j}"
            mutated['attack_variant_id'] = "ATK-ADV-SEARCH"
            mutated['split'] = split
            mutated['_parent_id'] = parent_id # temp tracking
            mutated['_orig_prob'] = orig_prob
            
            candidates.append(mutated)
            
    candidates_df = pd.DataFrame(candidates)
    
    # 4. Batch feature extraction
    cand_features = extract_features(candidates_df, customers_df, merchants_df, recipients_df)
    cand_X = cand_features[get_feature_columns()]
    
    # 5. Model Evaluation
    cand_probs, _ = model.predict_risk(cand_X)
    candidates_df['_new_prob'] = cand_probs.values
    
    # 6. Selection: group by parent, pick min prob
    best_candidates_idx = candidates_df.groupby('_parent_id')['_new_prob'].idxmin()
    best_candidates = candidates_df.loc[best_candidates_idx].copy()
    
    print(f"\n--- Adversarial Search Results for '{family}' ---")
    for _, row in best_candidates.head(10).iterrows():
        diff = row['_new_prob'] - row['_orig_prob']
        print(f"Original Risk: {row['_orig_prob']:>5.1f}% | Mutated Risk: {row['_new_prob']:>5.1f}% | Diff: {diff:>5.1f}%")
        
    best_candidates = best_candidates.drop(columns=['_parent_id', '_orig_prob', '_new_prob'])
    
    import os
    os.makedirs(data_dir, exist_ok=True)
    batch_id = str(uuid.uuid4())
    best_candidates['generation_batch_id'] = batch_id
    best_candidates.to_csv(f"{data_dir}/adv_search_{batch_id}.csv", index=False)
    
    return best_candidates
