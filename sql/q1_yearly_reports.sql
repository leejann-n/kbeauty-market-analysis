-- Q1. 보고가 늘고 있나?
-- 2017-05-30 염모·탈모·여드름·제모 제품이 기능성화장품에 새로 들어왔으므로 기존 3대 기능과 나눠 센다.
-- 2026년은 12월 22일까지라서 모든 해를 같은 기간(1/1~12/22)으로도 센다.
WITH yearly AS (
    SELECT year,
           COUNT(*)                                                        AS reports,
           SUM(whitening OR wrinkle OR uv)                                 AS core,
           SUM((hair_color OR hair_loss OR acne OR hair_removal)
               AND NOT (whitening OR wrinkle OR uv))                       AS added_2017,
           SUM(unknown)                                                    AS unknown,
           SUM(strftime('%m%d', report_date) <= '1222')                    AS same_period,
           SUM(strftime('%m%d', report_date) <= '1222'
               AND company_id <> '1068643373')                             AS same_period_ex_amore
    FROM items
    WHERE year >= 2014
    GROUP BY year
)
SELECT *,
       ROUND(100.0 * same_period / LAG(same_period) OVER (ORDER BY year) - 100, 1)                   AS yoy_pct,
       ROUND(100.0 * same_period_ex_amore / LAG(same_period_ex_amore) OVER (ORDER BY year) - 100, 1) AS yoy_ex_amore_pct
FROM yearly
ORDER BY year;
