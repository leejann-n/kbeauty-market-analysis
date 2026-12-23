-- Q5. 첫 보고 후 366~730일 사이에 다시 보고한 업체는 첫해에 뭐가 달랐나?
-- 2년을 다 지켜볼 수 있는 업체(2016-01-01~2024-12-22 진입)만 센다.
WITH f AS (SELECT company_id, MIN(report_date) AS d0 FROM items GROUP BY company_id),
c AS (
    SELECT f.company_id,
           SUM(julianday(i.report_date) - julianday(f.d0) <= 365)                                  AS n,
           COUNT(DISTINCT CASE WHEN julianday(i.report_date) - julianday(f.d0) <= 365
                               THEN substr(i.report_date, 1, 7) END)                              AS months,
           MAX(i.uv AND julianday(i.report_date) - julianday(f.d0) <= 365)                         AS uv,
           MAX(julianday(i.report_date) - julianday(f.d0) BETWEEN 366 AND 730)                     AS stayed
    FROM f JOIN items i USING (company_id)
    WHERE f.d0 BETWEEN '2016-01-01' AND '2024-12-22'
    GROUP BY f.company_id
), g AS (
    SELECT *, CASE WHEN n = 1 THEN '1건' WHEN n <= 3 THEN '2~3건' WHEN n <= 9 THEN '4~9건' ELSE '10건 이상' END AS size FROM c
), u AS (
    SELECT '전체' AS cut, '전체' AS size, 0 AS ord, stayed FROM g
    UNION ALL SELECT '첫해 보고 건수', size, MIN(n, 10), stayed FROM g
    UNION ALL SELECT '한 달에 몰아서', size, MIN(n, 10), stayed FROM g WHERE n > 1 AND months = 1
    UNION ALL SELECT '세 달 이상 나눠서', size, MIN(n, 10), stayed FROM g WHERE n > 1 AND months >= 3
    UNION ALL SELECT '자외선 차단 있음', size, MIN(n, 10), stayed FROM g WHERE uv = 1
    UNION ALL SELECT '자외선 차단 없음', size, MIN(n, 10), stayed FROM g WHERE uv = 0
), a AS (
    SELECT cut, size, MIN(ord) AS ord, COUNT(*) AS n, 1.0 * AVG(stayed) AS p FROM u GROUP BY cut, size
)
-- 95% 신뢰구간은 Wilson 방식
SELECT cut, size AS label, n AS companies, ROUND(100 * p, 1) AS stayed_pct,
       ROUND(100 * ((p + 1.92 / n) - 1.96 * sqrt(p * (1 - p) / n + 0.9604 / (n * n))) / (1 + 3.8416 / n), 1) AS low,
       ROUND(100 * ((p + 1.92 / n) + 1.96 * sqrt(p * (1 - p) / n + 0.9604 / (n * n))) / (1 + 3.8416 / n), 1) AS high
FROM a ORDER BY cut, ord;
