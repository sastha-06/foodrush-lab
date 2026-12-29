SELECT
    r.city,
    ROUND(AVG(o.delivery_minutes), 1) AS avg_delivery_minutes
FROM orders o
JOIN restaurants r
    ON o.restaurant_id = r.restaurant_id
WHERE o.status = 'DELIVERED'
GROUP BY r.city
ORDER BY r.city;

SELECT
    c.customer_id,
    c.name,
    SUM(oi.qty * oi.unit_price) AS total_spend
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
JOIN order_items oi
    ON o.order_id = oi.order_id
WHERE o.status = 'DELIVERED'
GROUP BY c.customer_id, c.name
ORDER BY total_spend DESC
LIMIT 3;

SELECT
    payment_mode,
    ROUND(
        COUNT(customer_rating) * 100.0 / COUNT(*),
        1
    ) AS rating_percentage
FROM orders
WHERE status = 'DELIVERED'
GROUP BY payment_mode
ORDER BY payment_mode;