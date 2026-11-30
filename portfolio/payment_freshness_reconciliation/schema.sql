PRAGMA foreign_keys=ON;
CREATE TABLE accounts(account_id INTEGER PRIMARY KEY);
CREATE TABLE source_versions(
 account_id INTEGER REFERENCES accounts, version INTEGER, effective_hour INTEGER NOT NULL,
 observed_hour INTEGER NOT NULL, balance_cents INTEGER NOT NULL CHECK(balance_cents>=0),
 PRIMARY KEY(account_id,version), CHECK(observed_hour>=effective_hour));
CREATE TABLE cuts(cut_hour INTEGER PRIMARY KEY);
CREATE TABLE target_snapshots(
 cut_hour INTEGER REFERENCES cuts, account_id INTEGER REFERENCES accounts,
 version INTEGER NOT NULL, balance_cents INTEGER NOT NULL,
 PRIMARY KEY(cut_hour,account_id));
CREATE INDEX source_asof ON source_versions(account_id,observed_hour,version);
