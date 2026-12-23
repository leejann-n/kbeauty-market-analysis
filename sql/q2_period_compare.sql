-- Q2 판정. 최근 3년(2024~2026)과 그 전 3년(2021~2023)의 비중 차이가 5%p 이상이면 "커졌다"(계획서 기준).
-- scope를 나눠 아모레퍼시픽을 빼도 결론이 같은지 확인한다.
WITH scoped AS (
    SELECT '전체' AS scope, * FROM items WHERE year >= 2021
    UNION ALL
    SELECT '아모레퍼시픽 제외', * FROM items WHERE year >= 2021 AND company_id <> '1068643373'
)
SELECT scope,
       CASE WHEN year <= 2023 THEN '2021~2023' ELSE '2024~2026' END AS period,
       COUNT(*)                                       AS reports,
       ROUND(100.0 * SUM(whitening) / COUNT(*), 1)    AS whitening,
       ROUND(100.0 * SUM(wrinkle) / COUNT(*), 1)      AS wrinkle,
       ROUND(100.0 * SUM(uv) / COUNT(*), 1)           AS uv,
       ROUND(100.0 * SUM(hair_color) / COUNT(*), 1)   AS hair_color,
       ROUND(100.0 * SUM(hair_loss) / COUNT(*), 1)    AS hair_loss
FROM scoped
GROUP BY scope, period
ORDER BY scope DESC, period;
