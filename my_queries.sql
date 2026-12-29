-- 24ADI008 Lab 1 · Exercise 2: my answers
-- Name:SASTHA JEYASRI A        Roll number:24BAD106
-- Write each query under its heading, run it in psql or pgAdmin, and check it against the "Check" column of the manual.

-- Q1 Revenue per restaurant (delivered orders only), highest first
SELECT
    r.name,
    COUNT(o.order_id) AS total_orders,
    SUM(o.order_amount) AS revenue
FROM restaurants r
JOIN order_totals o
    ON r.restaurant_id = o.restaurant_id
WHERE o.status = 'DELIVERED'
GROUP BY r.restaurant_id, r.name
ORDER BY revenue DESC;

-- Q2 Loyal customers: 20 or more delivered orders
SELECT
    c.customer_id,
    c.name,
    COUNT(ot.order_id) AS delivered_orders
FROM customers c
JOIN order_totals ot
    ON c.customer_id = ot.customer_id
WHERE ot.status = 'DELIVERED'
GROUP BY c.customer_id, c.name
HAVING COUNT(ot.order_id) >= 20
ORDER BY c.customer_id;

-- Q3 Dishes that were never ordered
SELECT
    d.dish_id,
    d.dish_name
FROM dishes d
LEFT JOIN order_items oi
    ON d.dish_id = oi.dish_id
WHERE oi.dish_id IS NULL
ORDER BY d.dish_id;

-- Q4 Average order value by customer segment (use a CTE)
WITH customer_orders AS (
    SELECT
        c.segment,
        ot.order_amount
    FROM customers c
    JOIN order_totals ot
        ON c.customer_id = ot.customer_id
    WHERE ot.status = 'DELIVERED'
)
SELECT
    segment,
    COUNT(*) AS total_orders,
    ROUND(AVG(order_amount), 2) AS avg_order_value
FROM customer_orders
GROUP BY segment
ORDER BY segment;

-- Q5 Top 2 dishes by quantity sold within each restaurant (RANK window)
WITH dish_qty AS (
    SELECT
        r.name AS restaurant,
        d.dish_name,
        SUM(oi.qty) AS qty_sold
    FROM restaurants r
    JOIN dishes d
        ON r.restaurant_id = d.restaurant_id
    JOIN order_items oi
        ON d.dish_id = oi.dish_id
    JOIN orders o
        ON oi.order_id = o.order_id
    WHERE o.status = 'DELIVERED'
    GROUP BY r.name, d.dish_id, d.dish_name
),
ranked AS (
    SELECT *,
        RANK() OVER (
            PARTITION BY restaurant
            ORDER BY qty_sold DESC
        ) AS rnk
    FROM dish_qty
)
SELECT
    restaurant,
    dish_name,
    qty_sold
FROM ranked
WHERE rnk <= 2
ORDER BY restaurant, rnk, dish_name;

-- Q6 Daily revenue with running total
SELECT
    order_ts::date AS day,
    SUM(order_amount) AS revenue,
    SUM(SUM(order_amount)) OVER (
        ORDER BY order_ts::date
    ) AS running_revenue
FROM order_totals
WHERE status = 'DELIVERED'
GROUP BY order_ts::date
ORDER BY day;

-- Q7 Day-over-day change in order count (LAG)
WITH daily_orders AS (
    SELECT
        order_ts::date AS day,
        COUNT(*) AS orders
    FROM orders
    GROUP BY order_ts::date
)
SELECT
    day,
    orders,
    LAG(orders) OVER (ORDER BY day) AS prev_day,
    orders - LAG(orders) OVER (ORDER BY day) AS change
FROM daily_orders
ORDER BY day;

-- Q8 Delivery speed bands per vehicle type
SELECT
    r.vehicle,
    COUNT(*) FILTER (
        WHERE o.delivery_minutes <= 25
    ) AS fast,
    COUNT(*) FILTER (
        WHERE o.delivery_minutes BETWEEN 26 AND 40
    ) AS normal,
    COUNT(*) FILTER (
        WHERE o.delivery_minutes > 40
    ) AS late,
    ROUND(AVG(o.delivery_minutes), 1) AS avg_minutes
FROM orders o
JOIN riders r
    ON o.rider_id = r.rider_id
WHERE o.status = 'DELIVERED'
GROUP BY r.vehicle
ORDER BY r.vehicle;

-- Q9 Big orders: more than twice the customer's own average order value
SELECT
    ot.order_id,
    ot.customer_id,
    ot.order_amount
FROM order_totals ot
WHERE ot.status = 'DELIVERED'
AND ot.order_amount > 2 * (
    SELECT AVG(ot2.order_amount)
    FROM order_totals ot2
    WHERE ot2.customer_id = ot.customer_id
      AND ot2.status = 'DELIVERED'
)
ORDER BY ot.order_id;

-- Q10 Revenue by city and cuisine with subtotals (ROLLUP)
SELECT
    r.city,
    r.cuisine,
    SUM(ot.order_amount) AS revenue
FROM restaurants r
JOIN order_totals ot
    ON r.restaurant_id = ot.restaurant_id
WHERE ot.status = 'DELIVERED'
GROUP BY ROLLUP(r.city, r.cuisine)
ORDER BY r.city, r.cuisine;

-- C1 (challenge) Busiest hour on weekdays and on weekends
WITH hourly_orders AS (
    SELECT
        CASE
            WHEN EXTRACT(ISODOW FROM order_ts) BETWEEN 1 AND 5
            THEN 'Weekday'
            ELSE 'Weekend'
        END AS day_type,
        EXTRACT(HOUR FROM order_ts) AS hour,
        COUNT(*) AS total_orders
    FROM orders
    GROUP BY day_type, hour
),
ranked AS (
    SELECT *,
        RANK() OVER (
            PARTITION BY day_type
            ORDER BY total_orders DESC
        ) AS rnk
    FROM hourly_orders
)
SELECT day_type, hour, total_orders
FROM ranked
WHERE rnk = 1
ORDER BY day_type;

-- C2 (challenge) Each rider's share of all delivered orders
SELECT
    r.rider_id,
    r.name,
    COUNT(o.order_id) AS delivered_orders,
    ROUND(
        COUNT(o.order_id) * 100.0 /
        SUM(COUNT(o.order_id)) OVER (),
        1
    ) AS order_share_percentage
FROM riders r
JOIN orders o ON r.rider_id = o.rider_id
WHERE o.status = 'DELIVERED'
GROUP BY r.rider_id, r.name
ORDER BY r.rider_id;