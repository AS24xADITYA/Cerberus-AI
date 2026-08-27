import pytest
import pandas as pd
from simulator.baseline_generator import generate_population
from red_team.generator import generate_batch
from attack_intelligence.taxonomy import AttackFamily
from blue_team.features import extract_features, get_feature_columns
from blue_team.model import BlueTeamModel
from blue_team.explain import explain_transaction

def test_blue_team(tmp_path):
    data_dir = str(tmp_path)
    customers, accounts, devices, merchants, recipients = generate_population(n_customers=50, data_dir=data_dir)
    
    cust_df = pd.DataFrame([c.model_dump() for c in customers])
    merch_df = pd.DataFrame([m.model_dump() for m in merchants])
    rec_df = pd.DataFrame([r.model_dump() for r in recipients])
    
    families = [f.value for f in AttackFamily]
    
    txns_df = generate_batch(cust_df, merch_df, rec_df, families, count_per_family=10, intensity=0.8, split="train", data_dir=data_dir)
    
    features_df = extract_features(txns_df, cust_df, merch_df, rec_df)
    
    assert not features_df.empty
    
    # Train model
    X = features_df[get_feature_columns()]
    y = (features_df['label_ground_truth'] == 'fraud').astype(int)
    
    model = BlueTeamModel()
    model.train(X, y)
    
    # Predict
    scores, decisions = model.predict_risk(X)
    assert len(scores) == len(X)
    assert len(decisions) == len(X)
    
    # Explain
    row = X.iloc[0].to_dict()
    explanation = explain_transaction(model, row, cust_df.to_dict('records')[0])
    
    assert 'confidence' in explanation
    assert 'evidence' in explanation
    assert 'score' in explanation['confidence']
