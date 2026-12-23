-- 탐색(계획에 없던 분석). 자외선 차단 품목 안에서 차단 등급이 어떻게 바뀌었나?
-- PA 숫자는 + 개수다(4 = PA++++). spf 51은 'SPF50+'를 뜻한다.
SELECT year,
       COUNT(*)                                       AS uv_reports,
       ROUND(100.0 * SUM(spf > 50) / COUNT(*), 1)     AS spf50plus,
       ROUND(100.0 * SUM(pa = 4) / COUNT(*), 1)       AS pa4
FROM items
WHERE uv = 1 AND year >= 2014
GROUP BY year
ORDER BY year;
