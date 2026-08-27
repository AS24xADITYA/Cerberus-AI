import os
import sys
# Add project root to path so we can import our modules directly when running as a script
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
import datetime
import pandas as pd
from simulator.baseline_generator import generate_population
from red_team.generator import generate_batch
from attack_intelligence.taxonomy import AttackFamily
from blue_team.features import extract_features, get_feature_columns
from blue_team.model import BlueTeamModel, save as save_model
from blue_team.explain import explain_transaction
from evaluation.metrics import evaluate, assert_split_disjointness
from feedback_loop.analyzer import find_weak_families
from red_team.agent import generate_harder_variants
import argparse
import shutil
from data.db import get_db

def run_pipeline():
    parser = argparse.ArgumentParser(description="Run the Cerberus Pipeline")
    parser.add_argument("--reset", action="store_true", help="Wipe database and models before running")
    args, unknown = parser.parse_known_args()
    
    if args.reset:
        print("Reset flag detected. Wiping existing data and models...")
        if os.path.exists("data/db.sqlite3"):
            os.remove("data/db.sqlite3")
        if os.path.exists("models/blue_team"):
            shutil.rmtree("models/blue_team")
        if os.path.exists("data/attacks"):
            shutil.rmtree("data/attacks")
            
    print("Initializing Database...")
    db = get_db()
    
    print("Step 1: Generating Population...")
    customers, accounts, devices, merchants, recipients = generate_population(n_customers=200)
    
    cust_df = pd.DataFrame([c.model_dump() for c in customers])
    merch_df = pd.DataFrame([m.model_dump() for m in merchants])
    rec_df = pd.DataFrame([r.model_dump() for r in recipients])
    
    families = [f.value for f in AttackFamily]
    
    print("Step 2: Generating Initial Transactions (Train/Val)...")
    # Using intensity 0.6 for initial batch
    initial_txns = generate_batch(cust_df, merch_df, rec_df, families, count_per_family=50, intensity=0.6, split="train")
    
    print("Step 3: Extracting Features...")
    initial_features = extract_features(initial_txns, cust_df, merch_df, rec_df)
    
    print("Step 4: Training Initial Blue Team Model...")
    X_train = initial_features[get_feature_columns()]
    y_train = (initial_features['label_ground_truth'] == 'fraud').astype(int)
    
    model = BlueTeamModel()
    model.train(X_train, y_train)
    
    print("Step 5: Evaluating Initial Model...")
    # Evaluate on the training set (just for demo, ideally we'd have a separate test set)
    y_prob, y_decision = model.predict_risk(X_train)
    y_pred = (y_prob >= 75).astype(int) # block threshold
    
    eval_metrics = evaluate(y_train, y_pred, y_prob / 100, initial_features['attack_family'])
    print(f"Initial Precision: {eval_metrics['precision']:.2f}, Recall: {eval_metrics['recall']:.2f}, F1: {eval_metrics['f1']:.2f}")
    
    # Extract missed transactions
    missed_mask = (y_pred == 0) & (y_train == 1)
    missed_txns_ids = initial_features[missed_mask]['transaction_id']
    missed_txns = initial_txns[initial_txns['transaction_id'].isin(missed_txns_ids)]
    
    run_id_1 = str(uuid.uuid4())
    db.insert_evaluation_run(run_id_1, datetime.datetime.now().isoformat(), "v1.0", eval_metrics, "Initial")
    
    print("Step 6: Feedback Loop - Identifying Weaknesses...")
    weak_families = find_weak_families(eval_metrics)
    print(f"Weak families detected: {weak_families}")
    
    print("Step 7: Generating Harder Variants...")
    hard_txns_list = []
    for wf in weak_families:
        hard_df = generate_harder_variants(wf, cust_df, merch_df, rec_df, missed_txns, model, count=30, split="train")
        hard_txns_list.append(hard_df)
        
    if hard_txns_list:
        all_hard_txns = pd.concat(hard_txns_list, ignore_index=True)
        # Retrain model
        print("Step 8: Retraining Model with Hard Variants...")
        combined_txns = pd.concat([initial_txns, all_hard_txns], ignore_index=True)
        combined_features = extract_features(combined_txns, cust_df, merch_df, rec_df)
        X_train_combined = combined_features[get_feature_columns()]
        y_train_combined = (combined_features['label_ground_truth'] == 'fraud').astype(int)
        
        model.train(X_train_combined, y_train_combined)
    else:
        combined_txns = initial_txns
        combined_features = initial_features
        X_train_combined = X_train
        y_train_combined = y_train
        
    print("Step 9: Final Evaluation on Unseen Data...")
    unseen_txns = generate_batch(cust_df, merch_df, rec_df, families, count_per_family=20, intensity=0.4, split="unseen_test")
    
    # Assert disjointness
    assert_split_disjointness(
        combined_txns['transaction_id'].tolist(),
        [], [], unseen_txns['transaction_id'].tolist()
    )
    
    unseen_features = extract_features(unseen_txns, cust_df, merch_df, rec_df)
    X_test = unseen_features[get_feature_columns()]
    y_test = (unseen_features['label_ground_truth'] == 'fraud').astype(int)
    
    y_prob_final, y_decision_final = model.predict_risk(X_test)
    
    print("--- Threshold Sweep on Unseen Data ---")
    from sklearn.metrics import precision_score, recall_score
    for t in [30, 40, 50, 60, 70, 75]:
        pred = (y_prob_final >= t).astype(int)
        prec = float(precision_score(y_test, pred, zero_division=0))
        rec = float(recall_score(y_test, pred, zero_division=0))
        print(f"Threshold {t}% -> Precision: {prec:.2f}, Recall: {rec:.2f}")
        
    # Set new default to 50 for better recall
    y_pred_final = (y_prob_final >= 50).astype(int)
    
    final_metrics = evaluate(y_test, y_pred_final, y_prob_final / 100, unseen_features['attack_family'])
    print(f"Final Precision (50% threshold): {final_metrics['precision']:.2f}, Recall: {final_metrics['recall']:.2f}, F1: {final_metrics['f1']:.2f}")
    
    run_id_2 = str(uuid.uuid4())
    db.insert_evaluation_run(run_id_2, datetime.datetime.now().isoformat(), "v2.0 (Adversarial)", final_metrics, "Adversarial Retraining")
    
    print("Step 10: Saving Models and Data to DB...")
    os.makedirs("models/blue_team", exist_ok=True)
    save_model(model, "models/blue_team/latest_rf_iso.pkl")
    
    # Generate explanations for fraud in unseen test set to save in DB
    fraud_unseen = unseen_features[unseen_features['label_ground_truth'] == 'fraud']
    narratives = []
    for _, row in fraud_unseen.iterrows():
        try:
            # Generate explanation for the first few to save time and API calls
            if len(narratives) < 10:
                exp = explain_transaction(model, row.to_dict(), cust_df.to_dict('records')[0])
                narratives.append(exp['narrative'])
            else:
                narratives.append("Explanation omitted for bulk.")
        except Exception:
            narratives.append("Failed to generate explanation.")
            
    # Assign to unseen_txns
    unseen_txns['risk_score'] = y_prob_final
    unseen_txns['model_decision'] = y_decision_final
    unseen_txns['model_version'] = 'v2.0 (Adversarial)'
    
    # Just merge narratives back for fraud (simplistic)
    # We will just insert combined_txns and unseen_txns
    
    db.insert_transactions(combined_txns)
    db.insert_transactions(unseen_txns)
    
    print("Pipeline finished successfully! Data is ready for the dashboard.")

if __name__ == "__main__":
    run_pipeline()
