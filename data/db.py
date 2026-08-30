import sqlite3
import pandas as pd
from typing import Dict, Any, List

class Database:
    def __init__(self, db_path: str = "data/db.sqlite3"):
        self.db_path = db_path
        self._init_db()
        
    def _get_conn(self):
        return sqlite3.connect(self.db_path)
        
    def _init_db(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            
            # Simple schema for hackathon purposes
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS evaluation_runs (
                run_id TEXT PRIMARY KEY,
                timestamp TEXT,
                model_version TEXT,
                precision REAL,
                recall REAL,
                f1 REAL,
                false_positive_rate REAL,
                false_negative_rate REAL,
                roc_auc REAL,
                attack_success_rate REAL,
                per_family_metrics_json TEXT,
                stage TEXT
            )
            ''')
            
            cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id TEXT PRIMARY KEY,
                timestamp TEXT,
                customer_id TEXT,
                account_id TEXT,
                device_id TEXT,
                merchant_id TEXT,
                recipient_id TEXT,
                amount REAL,
                currency TEXT,
                location TEXT,
                channel TEXT,
                label_ground_truth TEXT,
                attack_family TEXT,
                attack_variant_id TEXT,
                generation_batch_id TEXT,
                split TEXT,
                risk_score REAL,
                model_decision TEXT,
                model_version TEXT,
                narrative TEXT
            )
            ''')
            
            conn.commit()

    def insert_evaluation_run(self, run_id, timestamp, model_version, metrics, stage):
        import json
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute('''
            INSERT INTO evaluation_runs 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                run_id, timestamp, model_version,
                metrics.get('precision', 0),
                metrics.get('recall', 0),
                metrics.get('f1', 0),
                metrics.get('fpr', 0),
                metrics.get('fnr', 0),
                metrics.get('roc_auc', 0),
                metrics.get('attack_success_rate', 0),
                json.dumps(metrics.get('per_family', {})),
                stage
            ))
            conn.commit()
            
    def get_evaluation_runs(self):
        with self._get_conn() as conn:
            return pd.read_sql_query("SELECT * FROM evaluation_runs ORDER BY timestamp DESC", conn)

    def insert_transactions(self, df: pd.DataFrame):
        with self._get_conn() as conn:
            # Drop any columns that aren't in schema if using raw dataframe, but we assume it matches mostly
            # Just use to_sql with append
            
            # Ensure columns exist in df
            schema_cols = [
                'transaction_id', 'timestamp', 'customer_id', 'account_id', 'device_id',
                'merchant_id', 'recipient_id', 'amount', 'currency', 'location', 'channel',
                'label_ground_truth', 'attack_family', 'attack_variant_id', 'generation_batch_id',
                'split'
            ]
            
            # Add placeholders for model outputs if they don't exist in original df
            for col in ['risk_score', 'model_decision', 'model_version', 'narrative']:
                if col not in df.columns:
                    df[col] = None
                schema_cols.append(col)
                    
            insert_df = df[schema_cols].copy()
            insert_df.to_sql('transactions', conn, if_exists='append', index=False)

    def get_dashboard_summary(self):
        with self._get_conn() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM transactions")
            total = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE label_ground_truth = 'legitimate'")
            legit = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE label_ground_truth = 'fraud'")
            fraud = cursor.fetchone()[0]
            
            # Latest eval run
            cursor.execute("SELECT precision, recall, attack_success_rate, false_positive_rate FROM evaluation_runs ORDER BY timestamp DESC LIMIT 1")
            latest_run = cursor.fetchone()
            
            return {
                "total_transactions": total,
                "legitimate": legit,
                "fraudulent": fraud,
                "latest_precision": latest_run[0] if latest_run else 0.0,
                "latest_recall": latest_run[1] if latest_run else 0.0,
                "latest_attack_success_rate": latest_run[2] if latest_run else 0.0,
                "latest_fpr": latest_run[3] if latest_run else 0.0
            }

    def get_transactions(self, limit=100, fraud_only=False):
        with self._get_conn() as conn:
            query = """
                SELECT *
                FROM transactions
                WHERE risk_score IS NOT NULL
            """

            if fraud_only:
                query += " AND label_ground_truth = 'fraud'"

            query += " ORDER BY timestamp DESC LIMIT ?"

            return pd.read_sql_query(query, conn, params=(limit,))
            
    def get_transaction_by_id(self, tx_id):
        with self._get_conn() as conn:
            df = pd.read_sql_query("SELECT * FROM transactions WHERE transaction_id = ?", conn, params=(tx_id,))
            return df.iloc[0].to_dict() if not df.empty else None

_db_instance = None
def get_db(db_path: str = "data/db.sqlite3") -> Database:
    global _db_instance
    if _db_instance is None:
        _db_instance = Database(db_path)
    return _db_instance
