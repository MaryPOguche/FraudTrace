import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from data_generation.generate_data import (
    DATE_START,
    DATE_END,
    LOCATION_ALLOC,
    COUNTRIES,
    generate_locations,
    generate_customers,
    generate_devices,
    generate_time,
    generate_accounts,
    fill_account_details,
)


@pytest.fixture
def rng():
    return np.random.default_rng(42)


@pytest.fixture
def sample_locations(rng):
    return generate_locations(rng, 0.01)


@pytest.fixture
def sample_customers(rng):
    df, country_idx = generate_customers(rng, 5)
    return df, country_idx


@pytest.fixture
def sample_devices(rng):
    return generate_devices(rng, 10)


@pytest.fixture
def sample_dim_time():
    return generate_time()


@pytest.fixture
def sample_accounts(rng, sample_customers):
    customers, country_idx = sample_customers
    n_customers = len(customers)
    n_accounts = 10
    accounts, cust_of_acct = generate_accounts(rng, n_accounts, n_customers)
    accounts = fill_account_details(
        accounts, country_idx, rng, customers["registration_date"].to_numpy()
    )
    return accounts, cust_of_acct, country_idx


@pytest.fixture
def sample_transactions(rng, sample_accounts, sample_customers, sample_devices, sample_locations, sample_dim_time):
    accounts, cust_of_acct, cust_country_idx = sample_accounts
    customers, _ = sample_customers
    devices = sample_devices
    locations = sample_locations
    dim_time = sample_dim_time

    n = 50
    country_idx_of_acct = cust_country_idx[cust_of_acct]
    avg_amt = accounts["avg_transaction_amount"].to_numpy()

    from data_generation.generate_data import (
        rand_ts, pick, base_rows, merchant_for,
        TX_TYPES, TX_TYPE_WEIGHTS, CHANNELS, CHANNEL_WEIGHTS,
    )

    n_days = (DATE_END - DATE_START).days + 1
    pos = rng.choice(len(cust_of_acct), size=n)
    ts = rand_ts(rng, n_days, n)
    amount = avg_amt[pos] * np.exp(rng.normal(0, 0.7, size=n))
    tx_type = pick(rng, TX_TYPES, TX_TYPE_WEIGHTS, n)
    channel = pick(rng, CHANNELS, CHANNEL_WEIGHTS, n)
    merchant = merchant_for(rng, tx_type, n)
    rows = base_rows(pos, ts, amount, tx_type, channel, merchant)

    tx = pd.DataFrame(rows)
    tx["transaction_id"] = np.arange(1, n + 1)
    tx["customer_id"] = cust_of_acct[tx["account_pos"].to_numpy()] + 1
    tx["account_id"] = tx["account_pos"].to_numpy() + 1
    tx["time_key"] = tx["ts"].dt.year * 10000 + tx["ts"].dt.month * 100 + tx["ts"].dt.day
    tx["device_id"] = rng.choice(devices["device_id"].to_numpy(), size=n)
    tx["location_id"] = rng.choice(locations["location_id"].to_numpy(), size=n)
    tx["is_fraud"] = 0
    tx["fraud_type"] = ""

    fact_cols = [
        "transaction_id", "customer_id", "account_id", "time_key",
        "device_id", "location_id", "amount", "transaction_type", "channel",
        "merchant", "is_fraud", "fraud_type",
    ]
    tx = tx[fact_cols]
    return tx, customers, accounts, devices, locations, dim_time
