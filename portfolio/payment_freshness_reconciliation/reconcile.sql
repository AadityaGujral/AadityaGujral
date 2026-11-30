-- Select what was known at each cut BEFORE ranking versions.
WITH eligible AS (
 SELECT c.cut_hour,s.*,
 ROW_NUMBER() OVER(PARTITION BY c.cut_hour,s.account_id ORDER BY s.version DESC) rn
 FROM cuts c JOIN source_versions s ON s.observed_hour<=c.cut_hour
), expected AS (SELECT * FROM eligible WHERE rn=1)
SELECT e.cut_hour,e.account_id,e.version expected_version,t.version target_version,
 e.balance_cents expected_cents,t.balance_cents target_cents,
 CASE WHEN t.account_id IS NULL THEN 'missing'
      WHEN t.version<e.version THEN 'stale'
      WHEN t.version>e.version THEN 'unexpected_version'
      WHEN t.balance_cents<>e.balance_cents THEN 'value_mismatch'
      ELSE 'matched' END status,
 CASE WHEN t.version<e.version THEN e.cut_hour-e.observed_hour END stale_age_hours,
 CASE WHEN t.account_id IS NOT NULL THEN t.balance_cents-e.balance_cents END gap_cents
FROM expected e LEFT JOIN target_snapshots t
 ON t.cut_hour=e.cut_hour AND t.account_id=e.account_id
ORDER BY e.cut_hour,e.account_id;
