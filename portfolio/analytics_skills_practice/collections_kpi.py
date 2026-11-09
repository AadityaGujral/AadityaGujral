"""Synthetic collections practice: retries, reversals, orphan payments and weighted KPIs."""
import pandas as pd

accounts = pd.DataFrame([
    ("A", "Early", 100000), ("B", "Early", 300000),
    ("C", "Late", 200000), ("D", "Late", 400000),
], columns=["account_id", "segment", "opening_cents"])
payments = pd.DataFrame([
    ("p1", "A", 10000), ("p1", "A", 10000),
    ("p2", "A", -2000), ("p3", "B", 30000),
    ("p4", "C", 20000), ("p5", "X", 5000),
], columns=["payment_id", "account_id", "amount_cents"])

# Exercise 1: remove exact retries, but fail on conflicting payment IDs.
clean = payments.drop_duplicates()
assert clean["payment_id"].is_unique, "Conflicting payment IDs"
assert clean[["payment_id", "account_id"]].notna().all().all()
assert accounts["account_id"].notna().all()
joined = clean.merge(accounts, on="account_id", how="left",
                     validate="many_to_one", indicator=True)
orphans = joined.loc[joined["_merge"].eq("left_only")]
valid = joined.loc[joined["_merge"].eq("both")]

# Exercise 2: aggregate to account grain BEFORE attaching opening balances.
net = valid.groupby("account_id", as_index=False).agg(net_cents=("amount_cents", "sum"))
base = accounts.merge(net, on="account_id", how="left", validate="one_to_one")
base["net_cents"] = base["net_cents"].fillna(0).astype("int64")
kpi = base.groupby("segment").agg(
    accounts=("account_id", "size"),
    opening_cents=("opening_cents", "sum"),
    net_cents=("net_cents", "sum"),
)
kpi["recovery_pct"] = 100 * kpi["net_cents"] / kpi["opening_cents"].where(kpi["opening_cents"].ne(0))

# Stretch: assertions are educational checks; do not run with python -O.
assert len(base) == len(accounts)
assert base["account_id"].is_unique
assert base["net_cents"].sum() == valid["amount_cents"].sum()
assert clean["amount_cents"].sum() == base["net_cents"].sum() + orphans["amount_cents"].sum()
assert len(payments) - len(clean) == 1
assert orphans["payment_id"].tolist() == ["p5"]
assert base["net_cents"].sum() == 58000
assert kpi.loc["Early", "net_cents"] == 38000
assert kpi.loc["Late", "net_cents"] == 20000
portfolio_pct = 100 * base["net_cents"].sum() / base["opening_cents"].sum()
assert round(portfolio_pct, 2) == 5.8
print(kpi.round(2).to_string())
print("Quarantined payments:")
print(orphans[["payment_id", "account_id", "amount_cents"]].to_string(index=False))
print(f"Portfolio recovery: {portfolio_pct:.2f}%")
print("All reconciliation and expected-result checks passed.")
