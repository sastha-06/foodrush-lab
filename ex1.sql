-- Query 1: Total and cancelled orders
SELECT COUNT(*) AS orders,
COUNT(*) FILTER (WHERE status = 'CANCELLED') AS cancelled
FROM orders;

-- Query 2: Five most expensive dishes
SELECT dish_name, price
FROM dishes
ORDER BY price DESC, dish_name
LIMIT 5;

-- Query 3: Restaurants with rating 4 or above
SELECT name, cuisine, area, rating
FROM restaurants
WHERE city = 'Coimbatore' AND rating >= 4.0
ORDER BY rating DESC, name;