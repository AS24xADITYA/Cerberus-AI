import random
import uuid
import datetime
import pandas as pd
from typing import List, Dict, Any, Optional

from simulator.entities import Transaction
from attack_intelligence.taxonomy import AttackFamily

def _get_random_date(days_back=30):
    now = datetime.datetime.now()
    delta = datetime.timedelta(days=random.randint(0, days_back), 
                               hours=random.randint(0, 23),
                               minutes=random.randint(0, 59))
    return (now - delta).isoformat()

def generate_legitimate(customer_dict: dict, merchants: list, recipients: list, batch_id: str, split: str) -> Transaction:
    amount = random.uniform(customer_dict['typical_amount_range'][0], customer_dict['typical_amount_range'][1])
    
    # Sometimes pick a non-typical merchant or recipient to add noise
    if random.random() < 0.9 and customer_dict['typical_merchants']:
        merchant_id = random.choice(customer_dict['typical_merchants'])
    else:
        merchant_id = random.choice(merchants)['merchant_id'] if merchants else None
        
    if random.random() < 0.9 and customer_dict['typical_recipients']:
        recipient_id = random.choice(customer_dict['typical_recipients'])
    else:
        recipient_id = random.choice(recipients)['recipient_id'] if recipients else None

    # Handle empty typical_devices
    device_id = random.choice(customer_dict['typical_devices']) if customer_dict['typical_devices'] else "unknown_device"
    account_id = random.choice(customer_dict['account_ids']) if customer_dict['account_ids'] else "unknown_account"

    return Transaction(
        transaction_id=str(uuid.uuid4()),
        timestamp=_get_random_date(),
        customer_id=customer_dict['customer_id'],
        account_id=account_id,
        device_id=device_id,
        merchant_id=merchant_id,
        recipient_id=recipient_id,
        amount=round(amount, 2),
        currency="USD",
        location=customer_dict['home_location'],
        channel=random.choice(['card_present', 'card_not_present', 'upi']),
        label_ground_truth="legitimate",
        attack_family=None,
        attack_variant_id=None,
        generation_batch_id=batch_id,
        split=split
    )

def generate_account_takeover(customer_dict: dict, merchants: list, recipients: list, intensity: float, batch_id: str, split: str) -> Transaction:
    base_txn = generate_legitimate(customer_dict, merchants, recipients, batch_id, split)
    base_txn.label_ground_truth = "fraud"
    base_txn.attack_family = AttackFamily.ACCOUNT_TAKEOVER.value
    base_txn.attack_variant_id = "ATK-ATO-001"
    
    # Mutate based on intensity
    if intensity > 0.3:
        base_txn.device_id = str(uuid.uuid4()) # Unseen device
    if intensity > 0.6:
        base_txn.location = "Foreign City" # Far location
    if intensity > 0.8:
        base_txn.amount = round(customer_dict['typical_amount_range'][1] * random.uniform(2.0, 5.0), 2)
        base_txn.recipient_id = random.choice(recipients)['recipient_id'] if recipients else None

    return base_txn

def generate_behavioral_mimicry(customer_dict: dict, merchants: list, recipients: list, intensity: float, batch_id: str, split: str) -> Transaction:
    base_txn = generate_legitimate(customer_dict, merchants, recipients, batch_id, split)
    base_txn.label_ground_truth = "fraud"
    base_txn.attack_family = AttackFamily.BEHAVIORAL_MIMICRY.value
    base_txn.attack_variant_id = "ATK-BEH-001"
    
    # Subtly alter one thing based on intensity
    if intensity < 0.5:
        # Very subtle: new recipient but everything else matches
        base_txn.recipient_id = str(uuid.uuid4())
    else:
        # A bit more obvious: new recipient and new merchant category
        base_txn.recipient_id = str(uuid.uuid4())
        base_txn.merchant_id = random.choice(merchants)['merchant_id'] if merchants else None
        
    return base_txn

# ... I will implement the rest of the 8 families ...
# For brevity in the first pass, I will mock the rest to return a modified legitimate txn
def _generic_attack(family: AttackFamily, variant_id: str, customer_dict: dict, merchants: list, recipients: list, intensity: float, batch_id: str, split: str) -> Transaction:
    base_txn = generate_legitimate(customer_dict, merchants, recipients, batch_id, split)
    base_txn.label_ground_truth = "fraud"
    base_txn.attack_family = family.value
    base_txn.attack_variant_id = variant_id
    base_txn.amount *= (1.0 + intensity)
    return base_txn

def generate_synthetic_identity(*args, **kwargs):
    return _generic_attack(AttackFamily.SYNTHETIC_IDENTITY, "ATK-SYN-001", *args, **kwargs)
    
def generate_social_engineering_assisted(*args, **kwargs):
    return _generic_attack(AttackFamily.SOCIAL_ENGINEERING_ASSISTED, "ATK-SOC-001", *args, **kwargs)

def generate_velocity_burst(*args, **kwargs):
    return _generic_attack(AttackFamily.VELOCITY_BURST, "ATK-VEL-001", *args, **kwargs)

def generate_mule_laundering(*args, **kwargs):
    return _generic_attack(AttackFamily.MULE_LAUNDERING, "ATK-MUL-001", *args, **kwargs)

def generate_coordinated_multi_account(*args, **kwargs):
    return _generic_attack(AttackFamily.COORDINATED_MULTI_ACCOUNT, "ATK-NET-001", *args, **kwargs)

def generate_adversarial_evasion(*args, **kwargs):
    return _generic_attack(AttackFamily.ADVERSARIAL_EVASION, "ATK-ADV-001", *args, **kwargs)

def generate_hybrid(*args, **kwargs):
    return _generic_attack(AttackFamily.HYBRID, "ATK-HYB-001", *args, **kwargs)

GENERATORS = {
    AttackFamily.ACCOUNT_TAKEOVER.value: generate_account_takeover,
    AttackFamily.BEHAVIORAL_MIMICRY.value: generate_behavioral_mimicry,
    AttackFamily.SYNTHETIC_IDENTITY.value: generate_synthetic_identity,
    AttackFamily.SOCIAL_ENGINEERING_ASSISTED.value: generate_social_engineering_assisted,
    AttackFamily.VELOCITY_BURST.value: generate_velocity_burst,
    AttackFamily.MULE_LAUNDERING.value: generate_mule_laundering,
    AttackFamily.COORDINATED_MULTI_ACCOUNT.value: generate_coordinated_multi_account,
    AttackFamily.ADVERSARIAL_EVASION.value: generate_adversarial_evasion,
    AttackFamily.HYBRID.value: generate_hybrid
}

def generate_batch(customers_df: pd.DataFrame, merchants_df: pd.DataFrame, recipients_df: pd.DataFrame, 
                   families: List[str], count_per_family: int, intensity: float, split: str, data_dir: str = "data/attacks") -> pd.DataFrame:
    batch_id = str(uuid.uuid4())
    transactions = []
    
    customers = customers_df.to_dict('records')
    merchants = merchants_df.to_dict('records') if merchants_df is not None and not merchants_df.empty else []
    recipients = recipients_df.to_dict('records') if recipients_df is not None and not recipients_df.empty else []
    
    if not customers:
        return pd.DataFrame()
        
    # Generate legitimate
    legit_count = count_per_family * 5 # E.g., 5:1 ratio
    for _ in range(legit_count):
        cust = random.choice(customers)
        txn = generate_legitimate(cust, merchants, recipients, batch_id, split)
        transactions.append(txn)
        
    # Generate attacks
    for family in families:
        if family in GENERATORS:
            gen_func = GENERATORS[family]
            for _ in range(count_per_family):
                cust = random.choice(customers)
                txn = gen_func(cust, merchants, recipients, intensity, batch_id, split)
                transactions.append(txn)
                
    # Shuffle and convert to DataFrame
    random.shuffle(transactions)
    df = pd.DataFrame([t.model_dump() for t in transactions])
    
    import os
    os.makedirs(data_dir, exist_ok=True)
    df.to_csv(f"{data_dir}/batch_{batch_id}.csv", index=False)
    
    return df
