import argparse
from pathlib import Path

import numpy as np
import pandas as pd

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

COUNTRIES = {
    "Nigeria": {
        "currency": "NGN", "prefix": "+234", "region": "West Africa", "timezone": "Africa/Lagos",
        "cities": ["Lagos", "Abuja", "Kano", "Ibadan", "Port Harcourt", "Benin City", "Kaduna", "Enugu", "Abeokuta", "Jos"],
    },
    "Kenya": {
        "currency": "KES", "prefix": "+254", "region": "East Africa", "timezone": "Africa/Nairobi",
        "cities": ["Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Thika", "Malindi", "Kitale", "Nyeri", "Machakos"],
    },
    "Ghana": {
        "currency": "GHS", "prefix": "+233", "region": "West Africa", "timezone": "Africa/Accra",
        "cities": ["Accra", "Kumasi", "Tamale", "Takoradi", "Cape Coast", "Tema", "Ho", "Sunyani", "Koforidua", "Wa"],
    },
    "South Africa": {
        "currency": "ZAR", "prefix": "+27", "region": "Southern Africa", "timezone": "Africa/Johannesburg",
        "cities": ["Johannesburg", "Cape Town", "Durban", "Pretoria", "Port Elizabeth", "Bloemfontein", "East London", "Polokwane", "Nelspruit", "Kimberley"],
    },
    "Egypt": {
        "currency": "EGP", "prefix": "+20", "region": "North Africa", "timezone": "Africa/Cairo",
        "cities": ["Cairo", "Alexandria", "Giza", "Luxor", "Aswan", "Mansoura", "Tanta", "Hurghada", "Port Said", "Suez"],
    },
    "Tanzania": {
        "currency": "TZS", "prefix": "+255", "region": "East Africa", "timezone": "Africa/Dar_es_Salaam",
        "cities": ["Dar es Salaam", "Dodoma", "Arusha", "Mwanza", "Zanzibar", "Mbeya", "Morogoro", "Tanga", "Moshi", "Tabora"],
    },
    "Uganda": {
        "currency": "UGX", "prefix": "+256", "region": "East Africa", "timezone": "Africa/Kampala",
        "cities": ["Kampala", "Entebbe", "Jinja", "Gulu", "Mbarara", "Mbale", "Lira", "Masaka", "Fort Portal", "Soroti"],
    },
    "Rwanda": {
        "currency": "RWF", "prefix": "+250", "region": "East Africa", "timezone": "Africa/Kigali",
        "cities": ["Kigali", "Butare", "Gitarama", "Ruhengeri", "Gisenyi", "Byumba", "Cyangugu", "Kibungo", "Nyamata", "Rwamagana"],
    },
}

COUNTRY_WEIGHTS = [0.25, 0.15, 0.10, 0.18, 0.12, 0.08, 0.07, 0.05]
LOCATION_ALLOC = {"Nigeria": 90, "South Africa": 80, "Kenya": 75, "Egypt": 70,
                  "Ghana": 60, "Tanzania": 55, "Uganda": 45, "Rwanda": 25}

FIRST_NAMES = [
    "Chinedu", "Amina", "Kwame", "Thabo", "Zanele", "Fatima", "Ibrahim", "Grace", "Kofi", "Ama",
    "Tunde", "Ngozi", "Emeka", "Halima", "Sipho", "Lerato", "Chiamaka", "Yusuf", "Aisha", "Peter",
    "Mary", "John", "Esther", "Samuel", "Ruth", "Daniel", "Blessing", "Kelechi", "Abiola", "Funmi",
    "Wanjiku", "Musa", "Sadiq", "Chika", "Obi", "Adaeze", "Bola", "Segun", "Naledi", "Themba",
    "Ayanda", "Baraka", "Neema", "Juma", "Rehema", "Mariam", "Selam", "Hanna", "Abel", "Dawit",
    "Kagiso", "Palesa", "Sipho", "Lindiwe", "Mpho", "Karabo", "Ify", "Obinna", "Ekene", "Chidi",
    "Adanna", "Zainab", "Basiru", "Olumide", "Folasade", "Adebayo", "Chebet", "Kiptoo", "Nafula", "Wafula",
]

LAST_NAMES = [
    "Okafor", "Olawale", "Adeyemi", "Mwangi", "Kimani", "Ochieng", "Mutua", "Njoroge", "Mensah", "Asante",
    "Boateng", "Owusu", "Dlamini", "Nkosi", "Mokoena", "Botha", "Hassan", "Omar", "Farah", "Abdi",
    "Banda", "Phiri", "Moyo", "Ndlovu", "Sibanda", "Chirwa", "Kamau", "Otieno", "Wafula", "Kiptoo",
    "Abebe", "Tesfaye", "Bekele", "Haile", "Ngeny", "Korir", "Chesang", "Barasa", "Wekesa", "Nyongesa",
    "Appiah", "Darko", "Antwi", "Boakye", "Salifu", "Mahama", "Abubakar", "Bello", "Suleiman", "Okonkwo",
    "Obasanjo", "Balogun", "Ogunleye", "Eze", "Nwosu", "Onyeka", "Mahlangu", "Zwane", "Khumalo", "Ngwenya",
]

MERCHANTS = [
    "MTN Airtime", "Safaricom M-Pesa", "Airtel Data", "Glo Data", "Vodacom Bundle", "StarTimes",
    "Multichoice DSTV", "Kenya Power", "Eko Electricity", "Ikeja Electric", "Shoprite", "Pick n Pay",
    "Checkers", "Game Stores", "Naivas Supermarket", "Jumia", "Konga", "Jiji", "Total Energies",
    "Shell Fuel", "Rubis Energy", "Uber", "Bolt", "Glovo", "Jumia Food", "SafeBoda", "Java House",
    "Chicken Republic", "Dominos Pizza", "Mr Biggs", "Tantalizers", "Cold Stone Creamery", "Filmhouse Cinemas",
    "Genesis Cinemas", "SportPesa", "Betway", "Kilimall",
]

TX_TYPES = ["TRANSFER", "PAYMENT", "WITHDRAWAL", "DEPOSIT", "AIRTIME", "BILL_PAYMENT"]
TX_TYPE_WEIGHTS = [0.22, 0.30, 0.18, 0.14, 0.09, 0.07]
CHANNELS = ["MOBILE", "USSD", "WEB", "ATM", "POS", "BANK_TRANSFER"]
CHANNEL_WEIGHTS = [0.38, 0.17, 0.13, 0.16, 0.10, 0.06]
ACCOUNT_TYPES = ["SAVINGS", "CHECKING", "BUSINESS", "WALLET"]
ACCOUNT_TYPE_WEIGHTS = [0.30, 0.32, 0.16, 0.22]
AVG_BY_TYPE = {"SAVINGS": 280.0, "CHECKING": 350.0, "BUSINESS": 1500.0, "WALLET": 120.0}

DATE_START = pd.Timestamp("2023-08-22")
DATE_END = pd.Timestamp("2026-08-20")

FRAUD_BUDGET = {"OFF_HOURS": 6000, "UNUSUAL_AMOUNT": 6500, "SHARED_DEVICE": 5500,
                "SALARY_CYCLE": 5000, "RAPID_TRANSFER": 5000, "IMPOSSIBLE_TRAVEL": 2000}


def norm(weights):
    w = np.asarray(weights, dtype=float)
    return w / w.sum()


def pick(rng, options, weights, size):
    idx = rng.choice(len(options), size=size, p=norm(weights))
    return np.asarray(options)[idx]


HOUR_WEIGHTS = norm([1, 0.6, 0.4, 0.4, 0.6, 1.4, 2.6, 4.2, 6, 7, 7, 7.4, 7.6,
                     7.6, 7, 6.6, 6.6, 7, 8, 8, 7, 5.6, 3.6, 2])

MERCH_TYPES = np.array(["PAYMENT", "AIRTIME", "BILL_PAYMENT"])


def rand_ts(rng, n_days, n):
    day = rng.integers(0, n_days, size=n)
    hour = rng.choice(24, size=n, p=HOUR_WEIGHTS)
    return (DATE_START + pd.to_timedelta(day, unit="D")
            + pd.to_timedelta(hour, unit="h")
            + pd.to_timedelta(rng.integers(0, 3600, size=n), unit="s"))


def assign_locations(rng, country_idx, loc_pools):
    all_pools = np.concatenate(loc_pools)
    out = np.empty(len(country_idx), dtype=np.int64)
    home = rng.random(len(country_idx)) < 0.88
    for ci, pool in enumerate(loc_pools):
        m = home & (country_idx == ci)
        if m.any():
            out[m] = rng.choice(pool, size=int(m.sum()))
    m = ~home
    if m.any():
        out[m] = rng.choice(all_pools, size=int(m.sum()))
    return out + 1


def generate_locations(rng, scale):
    rows = []
    loc_id = 1
    for name, alloc in LOCATION_ALLOC.items():
        info = COUNTRIES[name]
        n = max(1, round(alloc * scale))
        for _ in range(n):
            rows.append((loc_id, str(rng.choice(info["cities"])), name,
                         info["region"], info["timezone"]))
            loc_id += 1
    return pd.DataFrame(rows, columns=["location_id", "city", "country", "region", "timezone"])


def generate_customers(rng, n):
    cid = np.arange(1, n + 1)
    country_idx = rng.choice(len(COUNTRIES), size=n, p=COUNTRY_WEIGHTS)
    names_list = list(COUNTRIES)
    countries = np.asarray(names_list)[country_idx]
    first = rng.choice(FIRST_NAMES, size=n)
    last = rng.choice(LAST_NAMES, size=n)
    email = np.array([f"{f}.{l}{c:05d}@example.com".lower() for f, l, c in zip(first, last, cid)])
    prefix = np.array([COUNTRIES[c]["prefix"] for c in countries])
    phone = prefix + np.array([str(rng.integers(600_000_000, 999_999_999)) for _ in range(n)])
    city = np.array([str(rng.choice(COUNTRIES[c]["cities"])) for c in countries])
    age = np.clip(np.round(rng.normal(38, 13, size=n)), 18, 90).astype(int)
    gender = pick(rng, ["FEMALE", "MALE", "OTHER"], [0.49, 0.49, 0.02], n)
    risk = pick(rng, ["LOW", "MEDIUM", "HIGH", "CRITICAL"], [0.52, 0.30, 0.13, 0.05], n)
    reg_span = (pd.Timestamp("2023-07-31") - pd.Timestamp("2018-01-01")).days
    reg_date = (pd.Timestamp("2018-01-01") + pd.to_timedelta(rng.integers(0, reg_span + 1, size=n), unit="D"))
    return pd.DataFrame({
        "customer_id": cid, "first_name": first, "last_name": last, "email": email,
        "phone": phone, "country": countries, "city": city, "age": age,
        "gender": gender, "risk_profile": risk,
        "registration_date": reg_date.strftime("%Y-%m-%d"),
    }), country_idx


def generate_devices(rng, n):
    device_type = pick(rng, ["MOBILE", "DESKTOP", "TABLET"], [0.70, 0.18, 0.12], n)
    os_by_type = {"MOBILE": (["Android", "iOS"], [0.65, 0.35]),
                  "DESKTOP": (["Windows", "macOS", "Linux"], [0.70, 0.18, 0.12]),
                  "TABLET": (["Android", "iPadOS"], [0.55, 0.45])}
    browser_by_type = {"MOBILE": (["Chrome", "Safari", "Opera Mini", "Firefox"], [0.50, 0.25, 0.15, 0.10]),
                       "DESKTOP": (["Chrome", "Firefox", "Edge", "Safari"], [0.55, 0.18, 0.15, 0.12]),
                       "TABLET": (["Chrome", "Safari"], [0.60, 0.40])}
    os = np.empty(n, dtype=object)
    browser = np.empty(n, dtype=object)
    for t in os_by_type:
        m = device_type == t
        os[m] = pick(rng, *os_by_type[t], size=int(m.sum()))
        browser[m] = pick(rng, *browser_by_type[t], size=int(m.sum()))
    return pd.DataFrame({
        "device_id": np.arange(1, n + 1),
        "device_type": device_type, "operating_system": os, "browser": browser,
    })


def generate_time():
    dates = pd.date_range(DATE_START, DATE_END, freq="D")
    assert len(dates) == 1095
    return pd.DataFrame({
        "time_key": dates.year * 10000 + dates.month * 100 + dates.day,
        "full_date": dates.strftime("%Y-%m-%d"),
        "year": dates.year, "quarter": dates.quarter, "month": dates.month, "day": dates.day,
        "day_of_week": dates.dayofweek + 1,
        "is_weekend": (dates.dayofweek >= 5).astype(int),
        "is_month_end": dates.is_month_end.astype(int),
        "is_salary_day": dates.day.isin([25, 26, 27, 28]).astype(int),
    })


def generate_accounts(rng, n_accounts, n_customers):
    counts = rng.choice([1, 2, 3], size=n_customers, p=[0.55, 0.33, 0.12])
    excess = int(counts.sum() - n_accounts)
    while excess > 0 and (counts > 1).any():
        elig = np.flatnonzero(counts > 1)
        take = min(excess, len(elig))
        idx = rng.choice(elig, size=take, replace=False)
        counts[idx] -= 1
        excess -= take
    deficit = -min(excess, 0)
    while deficit > 0:
        elig = np.flatnonzero(counts < 3)
        if len(elig) == 0:
            elig = np.arange(n_customers)
        take = min(deficit, len(elig))
        idx = rng.choice(elig, size=take, replace=False)
        counts[idx] += 1
        deficit -= take
    cust_of_acct = np.repeat(np.arange(n_customers), counts)
    acct_type = pick(rng, ACCOUNT_TYPES, ACCOUNT_TYPE_WEIGHTS, n_accounts)
    avg_base = np.array([AVG_BY_TYPE[t] for t in acct_type])
    avg_amt = np.round(avg_base * np.exp(rng.normal(0, 0.6, size=n_accounts)), 2)
    avg_amt = np.maximum(avg_amt, 1.0)
    balance = np.round(avg_amt * rng.uniform(8, 60, size=n_accounts), 2)
    status = pick(rng, ["ACTIVE", "DORMANT", "BLOCKED"], [0.86, 0.09, 0.05], n_accounts)
    return pd.DataFrame({
        "account_id": np.arange(1, n_accounts + 1),
        "customer_id": cust_of_acct + 1,
        "account_type": acct_type, "currency": None, "balance": balance,
        "status": status, "open_date": None, "avg_transaction_amount": avg_amt,
    }), cust_of_acct


def fill_account_details(accounts, cust_country_idx, rng, reg_dates):
    country_names = list(COUNTRIES)
    cust_currency = np.array([COUNTRIES[country_names[ci]]["currency"] for ci in cust_country_idx])
    accounts["currency"] = cust_currency[accounts["customer_id"].to_numpy() - 1]
    reg = pd.to_datetime(reg_dates)[accounts["customer_id"].to_numpy() - 1]
    cap = pd.Timestamp("2023-08-15")
    span = np.maximum((cap - reg).days.to_numpy(), 0)
    open_date = reg + pd.to_timedelta(rng.integers(0, span + 1), unit="D")
    accounts["open_date"] = open_date.strftime("%Y-%m-%d")
    return accounts


def merchant_for(rng, tx_type, n):
    r = rng.random(n)
    arr = np.asarray(tx_type, dtype=object)
    is_merch = np.isin(arr, MERCH_TYPES)
    mask = (is_merch & (r < 0.85)) | (~is_merch & (r < 0.03))
    out = np.full(n, "", dtype=object)
    if mask.any():
        out[mask] = rng.choice(MERCHANTS, size=int(mask.sum()))
    return out


def base_rows(acct_pos, ts, amount, tx_type, channel, merchant):
    return {
        "account_pos": acct_pos,
        "ts": ts,
        "amount": np.round(np.maximum(amount, 0.01), 2),
        "transaction_type": tx_type,
        "channel": channel,
        "merchant": merchant,
    }


def fraud_off_hours(rng, n, cust_of_acct, avg_amt, country_idx_of_acct, n_days, acct_p):
    pos = rng.choice(len(cust_of_acct), size=n, p=acct_p)
    day = rng.integers(0, n_days, size=n)
    hour = rng.choice([2, 3], size=n)
    ts = (DATE_START + pd.to_timedelta(day, unit="D") + pd.to_timedelta(hour, unit="h")
          + pd.to_timedelta(rng.integers(0, 3600, size=n), unit="s"))
    amount = np.maximum(rng.uniform(10_000, 45_000, size=n), avg_amt[pos] * rng.uniform(2, 8, size=n))
    tx_type = pick(rng, ["WITHDRAWAL", "TRANSFER"], [0.6, 0.4], n)
    channel = pick(rng, ["ATM", "MOBILE", "USSD"], [0.5, 0.35, 0.15], n)
    rows = base_rows(pos, ts, amount, tx_type, channel, np.full(n, "", dtype=object))
    rows["country_idx"] = country_idx_of_acct[pos]
    return rows


def fraud_unusual_amount(rng, n, cust_of_acct, avg_amt, country_idx_of_acct, n_days, acct_p):
    pos = rng.choice(len(cust_of_acct), size=n, p=acct_p)
    ts = rand_ts(rng, n_days, n)
    amount = avg_amt[pos] * rng.uniform(15, 40, size=n)
    tx_type = pick(rng, ["TRANSFER", "PAYMENT", "WITHDRAWAL"], [0.5, 0.25, 0.25], n)
    channel = pick(rng, ["MOBILE", "WEB", "BANK_TRANSFER"], [0.55, 0.30, 0.15], n)
    rows = base_rows(pos, ts, amount, tx_type, channel, merchant_for(rng, tx_type, n))
    rows["country_idx"] = country_idx_of_acct[pos]
    return rows


def fraud_shared_device(rng, n, cust_of_acct, avg_amt, country_idx_of_acct, n_days, n_devices, acct_p, cust_index):
    order, starts, counts, n_customers = cust_index
    n_shared = max(4, min(n_devices // 4, int(n * 0.16)))
    shared = rng.choice(n_devices, size=n_shared, replace=False)
    links_dev = []
    links_acct = []
    for d in shared:
        k = int(rng.integers(2, 5))
        k = min(k, n_customers)
        custs = rng.choice(n_customers, size=k, replace=False)
        js = rng.integers(0, counts[custs])
        links_dev.append(np.full(k, d))
        links_acct.append(order[starts[custs] + js])
    links_dev = np.concatenate(links_dev)
    links_acct = np.concatenate(links_acct)
    link_pick = rng.integers(0, len(links_dev), size=n)
    pos = links_acct[link_pick]
    device_col = links_dev[link_pick]
    ts = rand_ts(rng, n_days, n)
    amount = avg_amt[pos] * rng.uniform(0.8, 4.0, size=n)
    tx_type = pick(rng, ["PAYMENT", "TRANSFER", "AIRTIME"], [0.5, 0.35, 0.15], n)
    channel = pick(rng, ["MOBILE", "WEB", "USSD"], [0.65, 0.25, 0.10], n)
    rows = base_rows(pos, ts, amount, tx_type, channel, merchant_for(rng, tx_type, n))
    rows["country_idx"] = country_idx_of_acct[pos]
    rows["device_override"] = device_col
    return rows


def fraud_salary_cycle(rng, n, cust_of_acct, avg_amt, country_idx_of_acct, n_days, acct_p):
    pos = rng.choice(len(cust_of_acct), size=n, p=acct_p)
    slot = pd.PeriodIndex((DATE_START + pd.to_timedelta(rng.integers(0, n_days, size=n), unit="D")), freq="M")
    years = np.array(slot.year)
    months = np.array(slot.month)
    dom = rng.choice([25, 26, 27, 28], size=n)
    ts = (pd.to_datetime({"year": years, "month": months, "day": dom})
          + pd.to_timedelta(rng.integers(17, 24, size=n), unit="h")
          + pd.to_timedelta(rng.integers(0, 3600, size=n), unit="s"))
    limit = DATE_END + pd.Timedelta(days=1)
    bad = (ts < DATE_START) | (ts >= limit)
    while bad.any():
        k = int(bad.sum())
        slot_new = pd.PeriodIndex(DATE_START + pd.to_timedelta(rng.integers(0, n_days, size=k), unit="D"), freq="M")
        years[bad] = slot_new.year.to_numpy()
        months[bad] = slot_new.month.to_numpy()
        dom[bad] = rng.choice([25, 26, 27, 28], size=k)
        ts[bad] = (pd.to_datetime({"year": years[bad], "month": months[bad], "day": dom[bad]})
                   + pd.to_timedelta(rng.integers(17, 24, size=k), unit="h")
                   + pd.to_timedelta(rng.integers(0, 3600, size=k), unit="s"))
        bad = (ts < DATE_START) | (ts >= limit)
    amount = avg_amt[pos] * rng.uniform(2, 8, size=n)
    tx_type = pick(rng, ["TRANSFER", "WITHDRAWAL", "BILL_PAYMENT"], [0.45, 0.35, 0.20], n)
    channel = pick(rng, ["MOBILE", "USSD", "WEB"], [0.5, 0.3, 0.2], n)
    rows = base_rows(pos, ts, amount, tx_type, channel, merchant_for(rng, tx_type, n))
    rows["country_idx"] = country_idx_of_acct[pos]
    return rows


def fraud_rapid_transfer(rng, target, cust_of_acct, avg_amt, country_idx_of_acct, n_days):
    est_bursts = int(np.ceil(target / 6.5)) + 8
    burst_accounts = rng.choice(len(cust_of_acct), size=min(est_bursts, len(cust_of_acct)),
                                replace=est_bursts > len(cust_of_acct))
    positions, times, amounts, channels, types, merchants, cidx = [], [], [], [], [], [], []
    total = 0
    bi = 0
    while total < target:
        pos = int(burst_accounts[bi % len(burst_accounts)])
        bi += 1
        k = int(rng.integers(5, 9))
        t0 = (DATE_START + pd.to_timedelta(int(rng.integers(0, n_days)), unit="D")
              + pd.to_timedelta(int(rng.integers(9, 23)), unit="h")
              + pd.to_timedelta(int(rng.integers(0, 3600)), unit="s"))
        offsets = np.concatenate([[0], np.cumsum(rng.integers(20, 141, size=k))[:-1]])
        ts = t0 + pd.to_timedelta(offsets, unit="s")
        amt = avg_amt[pos] * rng.uniform(0.8, 3.0, size=k)
        ch = pick(rng, ["MOBILE", "USSD", "WEB"], [0.55, 0.30, 0.15], k)
        ty = np.full(k, "TRANSFER", dtype=object)
        me = np.full(k, "", dtype=object)
        positions.append(np.full(k, pos)); times.append(ts); amounts.append(amt)
        channels.append(ch); types.append(ty); merchants.append(me)
        cidx.append(np.full(k, country_idx_of_acct[pos]))
        total += k
    rows = base_rows(np.concatenate(positions), pd.DatetimeIndex(np.concatenate([t.values for t in times])),
                     np.concatenate(amounts), np.concatenate(types), np.concatenate(channels), np.concatenate(merchants))
    rows["country_idx"] = np.concatenate(cidx)
    return rows


def fraud_impossible_travel(rng, n_pairs, cust_of_acct, avg_amt, country_idx_of_acct, n_days):
    pair_accounts = rng.choice(len(cust_of_acct), size=min(n_pairs, len(cust_of_acct)),
                               replace=n_pairs > len(cust_of_acct))
    pairs_a, pairs_b = [], []
    for pos in pair_accounts:
        pos = int(pos)
        day = int(rng.integers(0, n_days))
        h = int(rng.integers(6, 22))
        t0 = (DATE_START + pd.to_timedelta(day, unit="D") + pd.to_timedelta(h, unit="h")
              + pd.to_timedelta(int(rng.integers(0, 3600)), unit="s"))
        t1 = t0 + pd.Timedelta(minutes=float(rng.integers(15, 46)))
        ci = country_idx_of_acct[pos]
        cj = int(rng.choice([x for x in range(len(COUNTRIES)) if x != ci]))
        pairs_a.append((pos, t0, avg_amt[pos] * float(rng.uniform(0.5, 2.0)), ci))
        pairs_b.append((pos, t1, avg_amt[pos] * float(rng.uniform(0.5, 2.0)), cj))

    def unpack(pairs):
        pos = np.array([p[0] for p in pairs])
        ts = pd.DatetimeIndex([p[1] for p in pairs])
        amt = np.array([p[2] for p in pairs])
        cidx = np.array([p[3] for p in pairs])
        ty = pick(rng, ["PAYMENT", "WITHDRAWAL"], [0.6, 0.4], len(pairs))
        ch = pick(rng, ["MOBILE", "POS"], [0.7, 0.3], len(pairs))
        return pos, ts, amt, ty, ch, cidx

    pos_a, ts_a, amt_a, ty_a, ch_a, ci_a = unpack(pairs_a)
    pos_b, ts_b, amt_b, ty_b, ch_b, ci_b = unpack(pairs_b)
    pos = np.concatenate([pos_a, pos_b])
    ts = ts_a.append(ts_b)
    amt = np.concatenate([amt_a, amt_b])
    ty = np.concatenate([ty_a, ty_b])
    ch = np.concatenate([ch_a, ch_b])
    cidx = np.concatenate([ci_a, ci_b])
    me = np.full(len(pos), "", dtype=object)
    rows = base_rows(pos, ts, amt, ty, ch, me)
    rows["country_idx"] = cidx
    return rows


def clamp_window(df):
    limit = DATE_END + pd.Timedelta(days=1)
    return df[(df["ts"] >= DATE_START) & (df["ts"] < limit)]


def _to_cats(df):
    for col in ("transaction_type", "channel", "merchant", "fraud_type"):
        if col in df.columns:
            df[col] = df[col].astype("category")
    return df


def _downcast_small_ints(df, cols, max_val):
    for col in cols:
        if col in df.columns:
            df[col] = df[col].astype(np.int32)
    return df


def _peak_rss_mb():
    if psutil is None:
        return None
    return psutil.Process().memory_info().rss / (1024 * 1024)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", default="data/raw")
    ap.add_argument("--report-memory", action="store_true",
                    help="print peak RSS (MB) at assembly milestones via psutil")
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)

    def mem(label):
        if args.report_memory and psutil is not None:
            print(f"  [mem] {label:<28} {_peak_rss_mb():8.1f} MB")

    s = args.scale
    n_customers = max(10, round(10000 * s))
    n_accounts = max(15, round(15000 * s))
    n_devices = max(20, round(20000 * s))
    n_transactions = round(1_000_000 * s)
    n_days = (DATE_END - DATE_START).days + 1

    print(f"Generating at scale {s:.4g}: {n_customers} customers, {n_accounts} accounts, "
          f"{n_devices} devices, {n_transactions} transactions...")

    locations = generate_locations(rng, s)
    customers, cust_country_idx = generate_customers(rng, n_customers)
    devices = generate_devices(rng, n_devices)
    dim_time = generate_time()

    accounts, cust_of_acct = generate_accounts(rng, n_accounts, n_customers)
    accounts = fill_account_details(accounts, cust_country_idx, rng,
                                    customers["registration_date"].to_numpy())

    avg_amt = accounts["avg_transaction_amount"].to_numpy()
    country_idx_of_acct = cust_country_idx[cust_of_acct]
    loc_pools = [np.flatnonzero(locations["country"].to_numpy() == name)
                 for name in COUNTRIES]

    status_arr = accounts["status"].to_numpy()
    w = np.select([status_arr == "ACTIVE", status_arr == "DORMANT"], [1.0, 0.12], default=0.03)
    acct_p = w / w.sum()

    order = np.argsort(cust_of_acct, kind="stable")
    sorted_cust = cust_of_acct[order]
    starts = np.searchsorted(sorted_cust, np.arange(n_customers))
    ends = np.searchsorted(sorted_cust, np.arange(n_customers), side="right")
    counts_per_cust = ends - starts
    cust_index = (order, starts, counts_per_cust, n_customers)

    prim_dev = rng.choice(n_devices, size=n_customers, replace=n_devices < n_customers)
    sec_dev = np.full(n_customers, -1)
    two_idx = np.flatnonzero(rng.random(n_customers) < 0.35)
    if len(two_idx):
        sec_dev[two_idx] = rng.choice(n_devices, size=len(two_idx))

    budget = {k: max(1, round(v * s)) for k, v in FRAUD_BUDGET.items()}
    builders = {
        "OFF_HOURS": lambda n: fraud_off_hours(rng, n, cust_of_acct, avg_amt, country_idx_of_acct, n_days, acct_p),
        "UNUSUAL_AMOUNT": lambda n: fraud_unusual_amount(rng, n, cust_of_acct, avg_amt, country_idx_of_acct,
                                                         n_days, acct_p),
        "SHARED_DEVICE": lambda n: fraud_shared_device(rng, n, cust_of_acct, avg_amt, country_idx_of_acct,
                                                       n_days, n_devices, acct_p, cust_index),
        "SALARY_CYCLE": lambda n: fraud_salary_cycle(rng, n, cust_of_acct, avg_amt, country_idx_of_acct,
                                                     n_days, acct_p),
        "RAPID_TRANSFER": lambda n: fraud_rapid_transfer(rng, n, cust_of_acct, avg_amt, country_idx_of_acct, n_days),
        "IMPOSSIBLE_TRAVEL": lambda n: fraud_impossible_travel(rng, max(1, n // 2), cust_of_acct, avg_amt,
                                                               country_idx_of_acct, n_days),
    }

    pieces = []
    for label, builder in builders.items():
        df = clamp_window(pd.DataFrame(builder(budget[label])))
        df["fraud_type"] = label
        df = _to_cats(df)
        pieces.append(df)
        print(f"  injected {len(df):>7} rows -> {label}")
    mem("fraud frames built")

    legit_n = n_transactions - sum(len(f) for f in pieces)
    pos = rng.choice(n_accounts, size=legit_n, p=acct_p)
    ts = rand_ts(rng, n_days, legit_n)
    amount = avg_amt[pos] * np.exp(rng.normal(0, 0.7, size=legit_n))
    tx_type = pick(rng, TX_TYPES, TX_TYPE_WEIGHTS, legit_n)
    channel = pick(rng, CHANNELS, CHANNEL_WEIGHTS, legit_n)
    legit = pd.DataFrame(base_rows(pos, ts, amount, tx_type, channel, merchant_for(rng, tx_type, legit_n)))
    legit["country_idx"] = country_idx_of_acct[pos]
    legit["fraud_type"] = ""
    legit = _to_cats(legit)
    pieces.append(legit)
    del pos, ts, amount, tx_type, channel, legit
    mem("legit + concat pieces")

    tx = pd.concat(pieces, ignore_index=True)
    del pieces
    tx = tx.iloc[rng.permutation(len(tx))].reset_index(drop=True)
    tx.insert(0, "transaction_id", np.arange(1, len(tx) + 1))
    mem("concat + shuffle")

    tx["customer_id"] = cust_of_acct[tx["account_pos"].to_numpy()] + 1
    tx["account_id"] = tx["account_pos"].to_numpy() + 1
    tx["transaction_time"] = tx["ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
    tx["time_key"] = tx["ts"].dt.year * 10000 + tx["ts"].dt.month * 100 + tx["ts"].dt.day
    tx = tx.drop(columns=["ts"])
    mem("customer/account/time derived")

    owner = cust_of_acct[tx["account_pos"].to_numpy()]
    dev = prim_dev[owner].copy()
    has_sec = sec_dev[owner] >= 0
    swap = has_sec & (rng.random(len(tx)) < 0.35)
    dev[swap] = sec_dev[owner][swap]
    ext = rng.random(len(tx)) < 0.06
    dev[ext] = rng.integers(0, n_devices, size=int(ext.sum()))
    if "device_override" in tx.columns:
        ov = tx["device_override"].to_numpy(dtype=float)
        keep = ~np.isnan(ov)
        dev[keep] = ov[keep].astype(np.int64)
    tx["device_id"] = dev + 1
    tx = tx.drop(columns=["account_pos", "device_override"])
    mem("device ids derived")

    tx["location_id"] = assign_locations(rng, tx["country_idx"].to_numpy(), loc_pools)
    tx = tx.drop(columns=["country_idx"])
    tx["is_fraud"] = (tx["fraud_type"] != "").astype(np.int8)
    mem("location + flags derived")

    fact_cols = ["transaction_id", "customer_id", "account_id", "time_key", "transaction_time",
                 "device_id", "location_id", "amount", "transaction_type", "channel",
                 "merchant", "is_fraud", "fraud_type"]
    tx = _downcast_small_ints(tx, ["customer_id", "account_id", "device_id", "location_id", "time_key"], None)
    tx = tx[fact_cols]
    mem("final fact frame")

    validate(tx, customers, accounts, devices, locations, dim_time)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    write_csv(customers, outdir / "customers.csv")
    write_csv(accounts, outdir / "accounts.csv")
    write_csv(devices, outdir / "devices.csv")
    write_csv(locations, outdir / "locations.csv")
    write_csv(dim_time, outdir / "time.csv")
    write_csv(tx, outdir / "transactions.csv")

    fraud_total = int(tx["is_fraud"].sum())
    print("\n=== SUMMARY ===")
    print(f"transactions: {len(tx):,} | fraud: {fraud_total:,} ({100 * fraud_total / len(tx):.2f}%)")
    print(tx.loc[tx['is_fraud'] == 1, 'fraud_type'].value_counts().to_string())
    print(f"\nCSV files written to {outdir.resolve()}")
    if args.report_memory and psutil is not None:
        print(f"\nfinal peak RSS: {_peak_rss_mb():.1f} MB")


def write_csv(df, path):
    df.to_csv(path, index=False, lineterminator="\n", encoding="utf-8")
    print(f"wrote {path} ({path.stat().st_size / 1e6:.1f} MB)")


def validate(tx, customers, accounts, devices, locations, dim_time):
    assert tx["transaction_id"].is_unique, "duplicate transaction ids"
    assert tx["customer_id"].isin(customers["customer_id"]).all(), "orphan customer_id"
    assert tx["account_id"].isin(accounts["account_id"]).all(), "orphan account_id"
    assert tx["device_id"].isin(devices["device_id"]).all(), "orphan device_id"
    assert tx["location_id"].isin(locations["location_id"]).all(), "orphan location_id"
    assert tx["time_key"].isin(dim_time["time_key"]).all(), "orphan time_key"
    assert (tx["amount"] > 0).all(), "non-positive amount"
    assert ((tx["is_fraud"] == 1) == (tx["fraud_type"] != "")).all(), "is_fraud/fraud_type mismatch"
    assert accounts["balance"].ge(0).all(), "negative balance"
    assert accounts["avg_transaction_amount"].gt(0).all(), "non-positive avg amount"
    assert customers["age"].between(18, 100).all(), "age out of range"
    assert customers["email"].is_unique, "duplicate email"
    print("validation passed: no orphan keys, unique ids, constraints satisfied")


if __name__ == "__main__":
    main()
