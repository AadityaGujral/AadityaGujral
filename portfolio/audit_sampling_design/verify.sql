CREATE TABLE files(tier INTEGER, file_no INTEGER, exception INTEGER NOT NULL CHECK(exception IN (0,1)), PRIMARY KEY(tier,file_no));
CREATE TABLE reviewed(tier INTEGER, file_no INTEGER, PRIMARY KEY(tier,file_no));
-- ESTIMATOR
WITH frame AS (SELECT tier, COUNT(*) AS Npop FROM files GROUP BY tier),
draw AS (SELECT tier, COUNT(*) AS nobs, SUM(exception) AS hits,
         AVG(exception) AS rate FROM reviewed JOIN files USING(tier,file_no) GROUP BY tier),
cells AS (SELECT *,1.0*Npop/(SELECT COUNT(*) FROM files) AS w
          FROM frame JOIN draw USING(tier))
SELECT SUM(nobs),SUM(hits),SUM(w*rate),
       SUM(w*w*(1.0-nobs*1.0/Npop)*rate*(1-rate)/(nobs-1)) FROM cells;
