import pytest
import os
import pandas as pd
from simulator.baseline_generator import generate_population
from red_team.generator import generate_batch
from attack_intelligence.taxonomy import AttackFamily

def test_generate_batch(tmp_path):
    data_dir = str(tmp_path)
    customers, accounts, devices, merchants, recipients = generate_population(n_customers=50, data_dir=data_dir)
    
    cust_df = pd.DataFrame([c.model_dump() for c in customers])
    merch_df = pd.DataFrame([m.model_dump() for m in merchants])
    rec_df = pd.DataFrame([r.model_dump() for r in recipients])
    
    families = [f.value for f in AttackFamily]
    
    df = generate_batch(cust_df, merch_df, rec_df, families, count_per_family=10, intensity=0.8, split="train", data_dir=data_dir)
    
    assert not df.empty
    assert "label_ground_truth" in df.columns
    assert "attack_family" in df.columns
    
    # We generated 10 per family (8 families * 10 = 80) + legit (10*5 = 50) = 130 txns
    assert len(df) == len(families) * 10 + 50
    
    # Check that attacks exist
    fraud = df[df["label_ground_truth"] == "fraud"]
    assert not fraud.empty
    
    legit = df[df["label_ground_truth"] == "legitimate"]
    assert not legit.empty
