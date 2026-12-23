-- 탐색(계획에 없던 분석). 처음 보고한 업체가 다음 해에도 보고했나?
-- 보고가 없다고 폐업했다는 뜻은 아니다. 2025년 진입 업체의 다음 해(2026)는 12월 22일까지다.
WITH f AS (SELECT company_id, MIN(year) AS y FROM items GROUP BY company_id)
SELECT f.y AS entry_year,
       COUNT(*) AS newcomers,
       ROUND(100.0 * SUM(EXISTS (SELECT 1 FROM items i WHERE i.company_id = f.company_id AND i.year = f.y + 1)) / COUNT(*), 1) AS returned_pct
FROM f
WHERE f.y BETWEEN 2016 AND 2025
GROUP BY f.y
ORDER BY f.y;
