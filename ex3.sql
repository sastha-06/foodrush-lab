SELECT forecast_time, temp_c
FROM weather_hourly
ORDER BY temp_c DESC
LIMIT 3;

SELECT category,
       COUNT(*) AS products,
       ROUND(AVG(price)::numeric, 2) AS avg_price
FROM products
GROUP BY category
ORDER BY products DESC, category
LIMIT 5;

SELECT p.title,
       COUNT(*) AS reviews,
       ROUND(AVG(r.rating)::numeric, 2) AS avg_review
FROM products p
JOIN product_reviews r
ON p.product_id = r.product_id
GROUP BY p.title
ORDER BY avg_review DESC, reviews DESC, p.title
LIMIT 5;

SELECT forecast_time, wind_kmh
FROM weather_hourly
LIMIT 5;