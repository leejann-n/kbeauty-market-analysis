-- Q2. 어떤 기능의 비중이 커지나? 한 품목에 기능이 여러 개면 각각 세므로 합이 100%를 넘는다.
SELECT year,
       ROUND(100.0 * SUM(whitening)  / COUNT(*), 1)                             AS whitening,
       ROUND(100.0 * SUM(wrinkle)    / COUNT(*), 1)                             AS wrinkle,
       ROUND(100.0 * SUM(uv)         / COUNT(*), 1)                             AS uv,
       ROUND(100.0 * SUM(hair_color) / COUNT(*), 1)                             AS hair_color,
       ROUND(100.0 * SUM(hair_loss)  / COUNT(*), 1)                             AS hair_loss,
       ROUND(100.0 * SUM(acne)       / COUNT(*), 1)                             AS acne,
       ROUND(100.0 * SUM(whitening AND wrinkle AND NOT uv) / COUNT(*), 1)       AS whitening_wrinkle_only
FROM items
WHERE year >= 2014
GROUP BY year
ORDER BY year;
