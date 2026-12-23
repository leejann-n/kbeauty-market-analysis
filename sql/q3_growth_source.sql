-- Q3 보충. 2023년 이후 늘어난 보고는 누가 냈나? 2024년 이후 처음 보고한 업체와 그 전부터 있던 업체로 나눈다.
WITH f AS (SELECT company_id, MIN(year) AS first_year FROM items GROUP BY company_id)
SELECT i.year,
       COUNT(*)                   AS reports,
       SUM(f.first_year >= 2024)  AS by_companies_since_2024,
       SUM(f.first_year < 2024)   AS by_earlier_companies
FROM items i JOIN f USING (company_id)
WHERE i.year >= 2023
GROUP BY i.year
ORDER BY i.year;
