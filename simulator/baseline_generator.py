import random
import uuid
import numpy as np
import pandas as pd
from faker import Faker
import os

from .entities import Customer, Account, Device, Merchant, Recipient

fake = Faker()

def generate_population(n_customers: int, seed: int = 42, data_dir: str = "data/raw"):
    """
    Generates synthetic population and persists to CSVs.
    """
    Faker.seed(seed)
    random.seed(seed)
    np.random.seed(seed)
    
    os.makedirs(data_dir, exist_ok=True)
    
    # 1. Generate Merchants (fixed pool, say 500)
    n_merchants = min(500, max(50, n_customers // 5))
    merchants = []
    merchant_categories = ['grocery', 'electronics', 'travel', 'dining', 'gaming', 'crypto', 'gift_cards', 'retail']
    for _ in range(n_merchants):
        cat = random.choice(merchant_categories)
        risk = 1.5 if cat in ['crypto', 'gift_cards', 'gaming'] else 1.0
        merchants.append(Merchant(
            merchant_id=str(uuid.uuid4()),
            merchant_name=fake.company(),
            category=cat,
            risk_weight=risk
        ))
        
    merchant_ids = [m.merchant_id for m in merchants]
    
    # 2. Generate Global Recipients pool (e.g. for P2P transfers)
    n_recipients = n_customers // 2
    recipients = []
    for _ in range(n_recipients):
        recipients.append(Recipient(
            recipient_id=str(uuid.uuid4()),
            recipient_type=random.choice(['person', 'external_account']),
            relationship_age_days=random.randint(0, 1000)
        ))
    recipient_ids = [r.recipient_id for r in recipients]
    
    customers = []
    accounts = []
    devices = []
    
    for _ in range(n_customers):
        cust_id = str(uuid.uuid4())
        
        # Generate 1-2 accounts
        n_accs = random.randint(1, 2)
        cust_accs = []
        for _ in range(n_accs):
            acc_id = str(uuid.uuid4())
            cust_accs.append(acc_id)
            accounts.append(Account(
                account_id=acc_id,
                customer_id=cust_id,
                account_type=random.choice(['checking', 'wallet', 'credit']),
                open_date=fake.date_between(start_date='-5y', end_date='today').isoformat(),
                status='active'
            ))
            
        # Generate 1-3 devices
        n_devs = random.choices([1, 2, 3], weights=[0.6, 0.3, 0.1])[0]
        cust_devs = []
        for _ in range(n_devs):
            dev_id = str(uuid.uuid4())
            cust_devs.append(dev_id)
            devices.append(Device(
                device_id=dev_id,
                device_type=random.choice(['mobile', 'desktop']),
                os_fingerprint=fake.sha256()[:16],
                first_seen_customer_id=cust_id
            ))
            
        # Customer baseline behaviors
        # Log-normal spend
        mu = np.random.uniform(2.0, 4.0)
        sigma = np.random.uniform(0.5, 1.0)
        
        # We store min/max as a rough "typical" range (+/- 2 sigma roughly)
        # But for actual generation we'll use lognormal. Let's just store a wide range.
        typical_min = max(1.0, np.exp(mu - 2*sigma))
        typical_max = np.exp(mu + 2*sigma)
        
        # Active hours
        start_hr = random.randint(6, 10)
        end_hr = random.randint(18, 23)
        active_hours = list(range(start_hr, end_hr + 1))
        
        customers.append(Customer(
            customer_id=cust_id,
            synthetic_name=fake.name(),
            home_location=fake.city(),
            typical_devices=cust_devs,
            typical_amount_range=(float(typical_min), float(typical_max)),
            typical_merchants=random.sample(merchant_ids, k=min(len(merchant_ids), random.randint(3, 8))),
            typical_transaction_hours=active_hours,
            typical_frequency_per_day=max(0.1, np.random.poisson(2) + np.random.normal(0, 0.5)),
            typical_recipients=random.sample(recipient_ids, k=min(len(recipient_ids), random.randint(0, 3))),
            account_ids=cust_accs,
            risk_segment=random.choices(['low', 'medium', 'high'], weights=[0.7, 0.2, 0.1])[0]
        ))

    # Save to CSV using pandas
    pd.DataFrame([c.model_dump() for c in customers]).to_csv(f"{data_dir}/customers.csv", index=False)
    pd.DataFrame([a.model_dump() for a in accounts]).to_csv(f"{data_dir}/accounts.csv", index=False)
    pd.DataFrame([d.model_dump() for d in devices]).to_csv(f"{data_dir}/devices.csv", index=False)
    pd.DataFrame([m.model_dump() for m in merchants]).to_csv(f"{data_dir}/merchants.csv", index=False)
    pd.DataFrame([r.model_dump() for r in recipients]).to_csv(f"{data_dir}/recipients.csv", index=False)
    
    return customers, accounts, devices, merchants, recipients

