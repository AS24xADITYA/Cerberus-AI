from pydantic import BaseModel
from typing import List, Optional, Tuple

class Customer(BaseModel):
    customer_id: str
    synthetic_name: str
    home_location: str
    typical_devices: List[str]
    typical_amount_range: Tuple[float, float]
    typical_merchants: List[str]
    typical_transaction_hours: List[int]
    typical_frequency_per_day: float
    typical_recipients: List[str]
    account_ids: List[str]
    risk_segment: str

class Account(BaseModel):
    account_id: str
    customer_id: str
    account_type: str
    open_date: str
    status: str

class Device(BaseModel):
    device_id: str
    device_type: str
    os_fingerprint: str
    first_seen_customer_id: str

class Merchant(BaseModel):
    merchant_id: str
    merchant_name: str
    category: str
    risk_weight: float

class Recipient(BaseModel):
    recipient_id: str
    recipient_type: str
    relationship_age_days: int

class Transaction(BaseModel):
    transaction_id: str
    timestamp: str
    customer_id: str
    account_id: str
    device_id: str
    merchant_id: Optional[str] = None
    recipient_id: Optional[str] = None
    amount: float
    currency: str
    location: str
    channel: str
    label_ground_truth: str
    attack_family: Optional[str] = None
    attack_variant_id: Optional[str] = None
    generation_batch_id: str
    split: str
