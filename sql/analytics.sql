-- name: 1. Monthly revenue (cancelled orders excluded)
SELECT strftime(order_date, '%Y-%m') AS month,
       ROUND(SUM(total_amount), 2)   AS revenue,
       COUNT(*)                      AS orders
FROM fact_orders
WHERE status <> 'CANCELLED'
GROUP BY 1
ORDER BY 1;

-- name: 2. Top 10 customers by spend (JOIN to the current customer version)
SELECT c.customer_id, c.name, c.city,
       ROUND(SUM(f.total_amount), 2) AS total_spent
FROM fact_orders f
JOIN dim_customer c ON f.customer_id = c.customer_id AND c.is_current
WHERE f.status <> 'CANCELLED'
GROUP BY 1, 2, 3
ORDER BY total_spent DESC
LIMIT 10;

-- name: 3. Top 3 products per category (WINDOW function: RANK)
SELECT *
FROM (
    SELECT p.category, p.product_name,
           ROUND(SUM(f.total_amount), 2) AS revenue,
           RANK() OVER (PARTITION BY p.category ORDER BY SUM(f.total_amount) DESC) AS rnk
    FROM fact_orders f
    JOIN dim_product p ON f.product_id = p.product_id
    WHERE f.status <> 'CANCELLED'
    GROUP BY 1, 2
) ranked
WHERE rnk <= 3
ORDER BY category, rnk;

-- name: 4. Running total of revenue (CTE + WINDOW function)
WITH monthly AS (
    SELECT strftime(order_date, '%Y-%m') AS month,
           SUM(total_amount)             AS revenue
    FROM fact_orders
    WHERE status <> 'CANCELLED'
    GROUP BY 1
)
SELECT month,
       ROUND(revenue, 2) AS revenue,
       ROUND(SUM(revenue) OVER (ORDER BY month), 2) AS running_total
FROM monthly
ORDER BY month;

-- name: 5. Orders by city and status (GROUP BY on a join)
SELECT c.city, f.status, COUNT(*) AS orders
FROM fact_orders f
JOIN dim_customer c ON f.customer_id = c.customer_id AND c.is_current
GROUP BY 1, 2
ORDER BY 1, 2;
