-- PostgreSQL practice. Synthetic USD replacement balances, NOT additive transactions.
BEGIN;
CREATE TEMP TABLE reserve_history (
  revision_id int PRIMARY KEY, claim_id text NOT NULL,
  effective_on date NOT NULL, received_on date NOT NULL, reserve_usd int NOT NULL
);
INSERT INTO reserve_history VALUES
 (1,'A','2026-10-01','2026-10-01',10000),
 (2,'A','2026-10-28','2026-10-28',7000),
 (3,'A','2026-10-28','2026-11-01',6500),
 (4,'B','2026-09-15','2026-09-15',4000),
 (5,'B','2026-11-01','2026-11-01',0),
 (6,'C','2026-10-30','2026-11-01',2000);

-- Exercise 1: filter first, then pick the latest eligible version.
CREATE TEMP VIEW oct_close AS
SELECT DISTINCT ON (claim_id) claim_id, reserve_usd
FROM reserve_history
WHERE effective_on < DATE '2026-11-01' AND received_on < DATE '2026-11-01'
ORDER BY claim_id, effective_on DESC, revision_id DESC;
SELECT claim_id, reserve_usd, SUM(reserve_usd) OVER () AS total_usd
FROM oct_close ORDER BY claim_id;

-- Exercise 2: change only the knowledge cutoff.
CREATE TEMP VIEW oct_restated AS
SELECT DISTINCT ON (claim_id) claim_id, reserve_usd
FROM reserve_history
WHERE effective_on < DATE '2026-11-01' AND received_on < DATE '2026-11-02'
ORDER BY claim_id, effective_on DESC, revision_id DESC;
SELECT SUM(reserve_usd) AS restated_usd,
 SUM(reserve_usd)-(SELECT SUM(reserve_usd) FROM oct_close) AS change_usd
FROM oct_restated;

-- Stretch: preserve missing values in displayed balances; use zero for the bridge only.
SELECT claim_id, c.reserve_usd AS original_usd, r.reserve_usd AS restated_usd,
 COALESCE(r.reserve_usd,0)-COALESCE(c.reserve_usd,0) AS change_usd
FROM oct_close c FULL JOIN oct_restated r USING(claim_id)
WHERE c.reserve_usd IS DISTINCT FROM r.reserve_usd ORDER BY claim_id;

DO $$
BEGIN
 IF (SELECT SUM(reserve_usd) FROM oct_close) IS DISTINCT FROM 11000
 THEN RAISE EXCEPTION 'Original close must equal 11000'; END IF;
 IF (SELECT SUM(reserve_usd) FROM oct_restated) IS DISTINCT FROM 12500
 THEN RAISE EXCEPTION 'Restatement must equal 12500'; END IF;
END $$;
ROLLBACK;
