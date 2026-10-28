import numpy as np
import pandas as pd
import pytest

from data_generation.generate_data import (
    COUNTRIES,
    COUNTRY_WEIGHTS,
    LOCATION_ALLOC,
    DATE_START,
    DATE_END,
    FRAUD_BUDGET,
    MERCH_TYPES,
    MERCHANTS,
    HOUR_WEIGHTS,
    norm,
    pick,
    rand_ts,
    assign_locations,
    generate_locations,
    generate_customers,
    generate_devices,
    generate_time,
    generate_accounts,
    fill_account_details,
    merchant_for,
    base_rows,
    clamp_window,
    validate,
)


# ---------------------------------------------------------------------------
# norm()
# ---------------------------------------------------------------------------

class TestNorm:
    def test_sums_to_one(self):
        result = norm([3, 1, 1])
        assert abs(result.sum() - 1.0) < 1e-10

    def test_preserves_relative_order(self):
        result = norm([5, 2, 1])
        assert result[0] > result[1] > result[2]

    def test_single_value(self):
        result = norm([42])
        assert result[0] == pytest.approx(1.0)

    def test_all_equal_weights(self):
        result = norm([2, 2, 2, 2])
        assert all(abs(v - 0.25) < 1e-10 for v in result)


# ---------------------------------------------------------------------------
# pick()
# ---------------------------------------------------------------------------

class TestPick:
    def test_returns_correct_size(self, rng):
        result = pick(rng, ["A", "B", "C"], [1, 1, 1], 100)
        assert len(result) == 100

    def test_values_from_options(self, rng):
        options = ["X", "Y", "Z"]
        result = pick(rng, options, [1, 1, 1], 50)
        assert all(v in options for v in result)

    def test_respects_weights(self, rng):
        result = pick(rng, ["A", "B"], [100, 1], 1000)
        a_count = (result == "A").sum()
        assert a_count > 900

    def test_size_one(self, rng):
        result = pick(rng, ["A", "B"], [1, 1], 1)
        assert len(result) == 1


# ---------------------------------------------------------------------------
# rand_ts()
# ---------------------------------------------------------------------------

class TestRandTs:
    def test_within_bounds(self, rng):
        ts = rand_ts(rng, 100, 200)
        assert ts.min() >= DATE_START
        assert ts.max() <= DATE_END + pd.Timedelta(days=1)

    def test_correct_count(self, rng):
        ts = rand_ts(rng, 100, 50)
        assert len(ts) == 50

    def test_returns_timestamps(self, rng):
        ts = rand_ts(rng, 10, 5)
        assert isinstance(ts, pd.DatetimeIndex)
        assert hasattr(ts[0], "hour")


# ---------------------------------------------------------------------------
# assign_locations()
# ---------------------------------------------------------------------------

class TestAssignLocations:
    def test_returns_correct_length(self, rng):
        country_idx = np.array([0, 1, 2, 0, 1])
        pools = [np.array([0, 1]), np.array([2, 3]), np.array([4, 5])]
        result = assign_locations(rng, country_idx, pools)
        assert len(result) == 5

    def test_values_are_positive_ints(self, rng):
        country_idx = np.array([0, 0, 0])
        pools = [np.array([0, 1, 2])]
        result = assign_locations(rng, country_idx, pools)
        assert all(v > 0 for v in result)


# ---------------------------------------------------------------------------
# generate_locations()
# ---------------------------------------------------------------------------

class TestGenerateLocations:
    def test_columns(self, sample_locations):
        expected = {"location_id", "city", "country", "region", "timezone"}
        assert expected == set(sample_locations.columns)

    def test_ids_unique(self, sample_locations):
        assert sample_locations["location_id"].is_unique

    def test_count_at_full_scale(self, rng):
        df = generate_locations(rng, 1.0)
        expected = sum(LOCATION_ALLOC.values())
        assert len(df) == expected

    def test_count_at_small_scale(self, rng):
        df = generate_locations(rng, 0.01)
        assert len(df) > 0

    def test_countries_match_config(self, sample_locations):
        valid = set(COUNTRIES.keys())
        assert set(sample_locations["country"].unique()).issubset(valid)


# ---------------------------------------------------------------------------
# generate_customers()
# ---------------------------------------------------------------------------

class TestGenerateCustomers:
    def test_columns(self, sample_customers):
        df, _ = sample_customers
        expected = {
            "customer_id", "first_name", "last_name", "email", "phone",
            "country", "city", "age", "gender", "risk_profile", "registration_date",
        }
        assert expected == set(df.columns)

    def test_age_range(self, sample_customers):
        df, _ = sample_customers
        assert df["age"].between(18, 90).all()

    def test_emails_unique(self, sample_customers):
        df, _ = sample_customers
        assert df["email"].is_unique

    def test_country_idx_length(self, sample_customers):
        df, country_idx = sample_customers
        assert len(country_idx) == len(df)

    def test_returns_correct_count(self, rng):
        df, idx = generate_customers(rng, 20)
        assert len(df) == 20
        assert len(idx) == 20


# ---------------------------------------------------------------------------
# generate_devices()
# ---------------------------------------------------------------------------

class TestGenerateDevices:
    def test_columns(self, sample_devices):
        expected = {"device_id", "device_type", "operating_system", "browser"}
        assert expected == set(sample_devices.columns)

    def test_ids_unique(self, sample_devices):
        assert sample_devices["device_id"].is_unique

    def test_valid_device_types(self, sample_devices):
        valid = {"MOBILE", "DESKTOP", "TABLET"}
        assert set(sample_devices["device_type"].unique()).issubset(valid)

    def test_correct_count(self, rng):
        df = generate_devices(rng, 50)
        assert len(df) == 50


# ---------------------------------------------------------------------------
# generate_time()
# ---------------------------------------------------------------------------

class TestGenerateTime:
    def test_1095_rows(self, sample_dim_time):
        assert len(sample_dim_time) == 1095

    def test_columns(self, sample_dim_time):
        expected = {
            "time_key", "full_date", "year", "quarter", "month", "day",
            "day_of_week", "is_weekend", "is_month_end", "is_salary_day",
        }
        assert expected == set(sample_dim_time.columns)

    def test_salary_days_only_25_to_28(self, sample_dim_time):
        salary_days = sample_dim_time[sample_dim_time["is_salary_day"] == 1]["day"]
        assert salary_days.between(25, 28).all()

    def test_time_keys_unique(self, sample_dim_time):
        assert sample_dim_time["time_key"].is_unique


# ---------------------------------------------------------------------------
# generate_accounts()
# ---------------------------------------------------------------------------

class TestGenerateAccounts:
    def test_correct_count(self, sample_accounts):
        accounts, _, _ = sample_accounts
        assert len(accounts) == 10

    def test_customer_ids_valid(self, sample_accounts):
        accounts, _, _ = sample_accounts
        assert accounts["customer_id"].between(1, 5).all()

    def test_avg_amount_positive(self, sample_accounts):
        accounts, _, _ = sample_accounts
        assert (accounts["avg_transaction_amount"] > 0).all()

    def test_balance_positive(self, sample_accounts):
        accounts, _, _ = sample_accounts
        assert (accounts["balance"] >= 0).all()

    def test_valid_account_types(self, sample_accounts):
        accounts, _, _ = sample_accounts
        valid = {"SAVINGS", "CHECKING", "BUSINESS", "WALLET"}
        assert set(accounts["account_type"].unique()).issubset(valid)


# ---------------------------------------------------------------------------
# fill_account_details()
# ---------------------------------------------------------------------------

class TestFillAccountDetails:
    def test_currency_filled(self, sample_accounts):
        accounts, _, _ = sample_accounts
        assert accounts["currency"].notna().all()

    def test_open_date_filled(self, sample_accounts):
        accounts, _, _ = sample_accounts
        assert accounts["open_date"].notna().all()


# ---------------------------------------------------------------------------
# merchant_for()
# ---------------------------------------------------------------------------

class TestMerchantFor:
    def test_payment_types_get_merchants(self, rng):
        tx_types = np.array(["PAYMENT"] * 100)
        result = merchant_for(rng, tx_types, 100)
        has_merchant = (result != "").sum()
        assert has_merchant > 70

    def test_transfer_types_rarely_get_merchants(self, rng):
        tx_types = np.array(["TRANSFER"] * 100)
        result = merchant_for(rng, tx_types, 100)
        has_merchant = (result != "").sum()
        assert has_merchant < 15

    def test_returns_correct_length(self, rng):
        tx_types = np.array(["PAYMENT", "TRANSFER", "PAYMENT", "TRANSFER", "PAYMENT"])
        result = merchant_for(rng, tx_types, 5)
        assert len(result) == 5


# ---------------------------------------------------------------------------
# base_rows()
# ---------------------------------------------------------------------------

class TestBaseRows:
    def test_keys(self):
        result = base_rows(
            np.array([0]), pd.Timestamp("2024-01-01"),
            np.array([50.0]), np.array(["PAYMENT"]),
            np.array(["MOBILE"]), np.array(["Shoprite"]),
        )
        expected_keys = {"account_pos", "ts", "amount", "transaction_type", "channel", "merchant"}
        assert expected_keys == set(result.keys())

    def test_amount_clamped(self):
        result = base_rows(
            np.array([0]), pd.Timestamp("2024-01-01"),
            np.array([-5.0]), np.array(["PAYMENT"]),
            np.array(["MOBILE"]), np.array([""]),
        )
        assert result["amount"][0] == 0.01

    def test_amount_rounded(self):
        result = base_rows(
            np.array([0]), pd.Timestamp("2024-01-01"),
            np.array([10.567]), np.array(["PAYMENT"]),
            np.array(["MOBILE"]), np.array([""]),
        )
        assert result["amount"][0] == 10.57


# ---------------------------------------------------------------------------
# clamp_window()
# ---------------------------------------------------------------------------

class TestClampWindow:
    def test_filters_out_of_range(self):
        df = pd.DataFrame({
            "ts": [
                DATE_START - pd.Timedelta(days=1),
                DATE_START + pd.Timedelta(days=1),
                DATE_END + pd.Timedelta(days=5),
            ],
            "amount": [1, 2, 3],
        })
        result = clamp_window(df)
        assert len(result) == 1

    def test_keeps_valid_rows(self):
        df = pd.DataFrame({
            "ts": [DATE_START + pd.Timedelta(hours=12)],
            "amount": [100],
        })
        result = clamp_window(df)
        assert len(result) == 1


# ---------------------------------------------------------------------------
# validate()
# ---------------------------------------------------------------------------

class TestValidate:
    def test_passes_with_good_data(self, sample_transactions):
        tx, customers, accounts, devices, locations, dim_time = sample_transactions
        validate(tx, customers, accounts, devices, locations, dim_time)

    def test_fails_on_duplicate_ids(self, sample_transactions):
        tx, customers, accounts, devices, locations, dim_time = sample_transactions
        tx = pd.concat([tx, tx.iloc[:1]], ignore_index=True)
        with pytest.raises(AssertionError, match="duplicate"):
            validate(tx, customers, accounts, devices, locations, dim_time)

    def test_fails_on_orphan_customer(self, sample_transactions):
        tx, customers, accounts, devices, locations, dim_time = sample_transactions
        tx = tx.copy()
        tx.loc[0, "customer_id"] = 99999
        with pytest.raises(AssertionError, match="orphan"):
            validate(tx, customers, accounts, devices, locations, dim_time)

    def test_fails_on_negative_amount(self, sample_transactions):
        tx, customers, accounts, devices, locations, dim_time = sample_transactions
        tx = tx.copy()
        tx.loc[0, "amount"] = -100
        with pytest.raises(AssertionError, match="non-positive"):
            validate(tx, customers, accounts, devices, locations, dim_time)

    def test_fails_on_fraud_type_mismatch(self, sample_transactions):
        tx, customers, accounts, devices, locations, dim_time = sample_transactions
        tx = tx.copy()
        tx.loc[0, "is_fraud"] = 1
        tx.loc[0, "fraud_type"] = ""
        with pytest.raises(AssertionError, match="mismatch"):
            validate(tx, customers, accounts, devices, locations, dim_time)
