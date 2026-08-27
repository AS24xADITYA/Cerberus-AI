import numpy as np
import pandas as pd
from typing import Dict, Any

def extract_features(transactions_df: pd.DataFrame, customers_df: pd.DataFrame, merchants_df: pd.DataFrame, recipients_df: pd.DataFrame) -> pd.DataFrame:
    if transactions_df.empty:
        return transactions_df
        
    df = transactions_df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df = df.sort_values(by=['customer_id', 'timestamp'])
    
    customers_dict = customers_df.set_index('customer_id').to_dict('index') if not customers_df.empty else {}
    merchants_dict = merchants_df.set_index('merchant_id').to_dict('index') if merchants_df is not None and not merchants_df.empty else {}
    recipients_dict = recipients_df.set_index('recipient_id').to_dict('index') if recipients_df is not None and not recipients_df.empty else {}
    
    # 1. Transaction Features
    df['log_amount'] = np.log1p(df['amount'])
    df['hour_of_day'] = df['timestamp'].dt.hour
    df['day_of_week'] = df['timestamp'].dt.dayofweek
    
    # One-hot encode channel (simplistic approach for hackathon: explicit columns)
    for ch in ['card_present', 'card_not_present', 'upi']:
        df[f'channel_{ch}'] = (df['channel'] == ch).astype(int)
        
    # Merchant risk
    df['merchant_risk'] = df['merchant_id'].apply(lambda x: merchants_dict.get(x, {}).get('risk_weight', 1.0) if pd.notnull(x) else 1.0)
    
    # 2. Behavioral Features
    def calc_behavior(row):
        c = customers_dict.get(row['customer_id'], {})
        if not c:
            return pd.Series([0, 0, 0, 0])
            
        typical_min, typical_max = c.get('typical_amount_range', (0, 0))
        mu = (typical_min + typical_max) / 2
        sigma = max(0.1, (typical_max - typical_min) / 4) # approx
        
        amount_z_score = abs(row['amount'] - mu) / sigma
        
        is_new_merchant = 1 if row['merchant_id'] not in c.get('typical_merchants', []) else 0
        is_outside_active_hours = 1 if row['hour_of_day'] not in c.get('typical_transaction_hours', []) else 0
        is_far_location = 1 if row['location'] != c.get('home_location', '') else 0
        
        return pd.Series([amount_z_score, is_new_merchant, is_outside_active_hours, is_far_location])
        
    df[['amount_z_score', 'is_new_merchant_category', 'is_outside_active_hours', 'is_far_from_home']] = df.apply(calc_behavior, axis=1)
    
    # 3. Device Features
    def calc_device(row):
        c = customers_dict.get(row['customer_id'], {})
        is_new = 1 if row['device_id'] not in c.get('typical_devices', []) else 0
        return is_new
    df['is_new_device_for_customer'] = df.apply(calc_device, axis=1)
    
    # 4. Velocity Features (per customer)
    df = df.set_index('timestamp')
    df['txn_count_last_1h'] = df.groupby('customer_id')['amount'].transform(lambda x: x.rolling('1h').count())
    df['txn_count_last_24h'] = df.groupby('customer_id')['amount'].transform(lambda x: x.rolling('24h').count())
    df['sum_amount_last_1h'] = df.groupby('customer_id')['amount'].transform(lambda x: x.rolling('1h').sum())
    df['sum_amount_last_24h'] = df.groupby('customer_id')['amount'].transform(lambda x: x.rolling('24h').sum())
    df = df.reset_index()
    
    # 5. Relationship Features
    def calc_rel(row):
        is_new = 0
        age = 0
        if pd.notnull(row['recipient_id']):
            r = recipients_dict.get(row['recipient_id'], {})
            age = r.get('relationship_age_days', 0)
            c = customers_dict.get(row['customer_id'], {})
            if row['recipient_id'] not in c.get('typical_recipients', []):
                is_new = 1
        return pd.Series([age, is_new])
        
    df[['recipient_relationship_age_days', 'is_new_recipient']] = df.apply(calc_rel, axis=1)
    
    # Fill NAs
    df = df.fillna(0)
    
    return df

def get_feature_columns():
    return [
        'amount', 'log_amount', 'hour_of_day', 'day_of_week',
        'channel_card_present', 'channel_card_not_present', 'channel_upi',
        'merchant_risk', 'amount_z_score', 'is_new_merchant_category',
        'is_outside_active_hours', 'is_far_from_home', 'is_new_device_for_customer',
        'txn_count_last_1h', 'txn_count_last_24h', 'sum_amount_last_1h', 'sum_amount_last_24h',
        'recipient_relationship_age_days', 'is_new_recipient'
    ]
