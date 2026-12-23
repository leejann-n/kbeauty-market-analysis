-- Q4. 새 업체(첫 보고 후 365일 이내)와 기존 업체의 기능별 보고 비중, 2024~2026년.
-- 염모제는 소수 전문 업체에 몰려 있어 다른 기능의 비중을 끌어내린다. 그래서 염모제를 뺀 결과도 함께 본다.
WITH f AS (SELECT company_id, MIN(report_date) AS d0 FROM items GROUP BY company_id),
t AS (
    SELECT i.*, julianday(i.report_date) - julianday(f.d0) <= 365 AS is_new
    FROM items i JOIN f USING (company_id) WHERE i.year >= 2024
), scoped AS (
    SELECT '전체' AS scope, * FROM t
    UNION ALL SELECT '염모제 제외', * FROM t WHERE hair_color = 0
)
SELECT scope, CASE is_new WHEN 1 THEN '새 업체' ELSE '기존 업체' END AS company_type,
       COUNT(*) AS reports,
       ROUND(100.0 * AVG(whitening), 1)  AS whitening,
       ROUND(100.0 * AVG(wrinkle), 1)    AS wrinkle,
       ROUND(100.0 * AVG(uv), 1)         AS uv,
       ROUND(100.0 * AVG(hair_color), 1) AS hair_color,
       ROUND(100.0 * AVG(hair_loss), 1)  AS hair_loss
FROM scoped GROUP BY scope, is_new ORDER BY scope DESC, is_new DESC;
