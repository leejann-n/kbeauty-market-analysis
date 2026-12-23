-- Q3. 소수 업체에 몰려 있나? 업체는 사업자등록번호로 묶는다.
-- 신규 = 이 자료(2008년~)에서 처음 보고한 해. 자료 초기에는 과대 집계되므로 2016년 이후만 해석한다.
WITH per_company AS (
    SELECT year, company_id, COUNT(*) AS n
    FROM items
    GROUP BY year, company_id
), first_year AS (
    SELECT company_id, MIN(year) AS first_year FROM items GROUP BY company_id
), ranked AS (
    SELECT p.*, f.first_year,
           SUM(n) OVER (PARTITION BY year)                                     AS total,
           ROW_NUMBER() OVER (PARTITION BY year ORDER BY n DESC, p.company_id) AS rnk
    FROM per_company p JOIN first_year f USING (company_id)
    WHERE year >= 2014
)
SELECT year,
       COUNT(*)                                                             AS companies,
       SUM(first_year = year)                                               AS new_companies,
       SUM(first_year < year)                                               AS existing_companies,
       ROUND(1.0 * MAX(total) / COUNT(*), 2)                                AS reports_per_company,
       ROUND(100.0 * SUM(CASE WHEN rnk <= 10 THEN n ELSE 0 END) / MAX(total), 1) AS top10_share,
       ROUND(SUM(10000.0 * n * n / (1.0 * total * total)), 1)               AS hhi,
       ROUND(100.0 * SUM(CASE WHEN company_id = '1068643373' THEN n ELSE 0 END) / MAX(total), 1) AS amore_share
FROM ranked
GROUP BY year
ORDER BY year;
