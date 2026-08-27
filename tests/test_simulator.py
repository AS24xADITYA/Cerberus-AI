import pytest
import os
from simulator.baseline_generator import generate_population

def test_generate_population(tmp_path):
    data_dir = str(tmp_path)
    customers, accounts, devices, merchants, recipients = generate_population(n_customers=100, data_dir=data_dir)
    
    assert len(customers) == 100
    assert len(accounts) >= 100
    assert len(devices) >= 100
    assert len(merchants) > 0
    
    # Check if files are created
    assert os.path.exists(os.path.join(data_dir, "customers.csv"))
    assert os.path.exists(os.path.join(data_dir, "accounts.csv"))
    
    # Check consistency
    cust_0 = customers[0]
    assert cust_0.account_ids[0] in [a.account_id for a in accounts]
