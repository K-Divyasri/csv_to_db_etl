-- A few queries to run against the sales_clean table once the pipeline has
-- loaded it. Works on SQLite or Postgres. Open the database in a SQL client
-- (or run these from the notebooks) and try them.

-- 1. How many clean rows did we load, and total revenue?
SELECT COUNT(*) AS orders, ROUND(SUM(revenue), 2) AS total_revenue
FROM sales_clean;

-- 2. Revenue by product, biggest first.
SELECT product,
       COUNT(*)            AS orders,
       ROUND(SUM(revenue), 2) AS revenue
FROM sales_clean
GROUP BY product
ORDER BY revenue DESC;

-- 3. Revenue per month. strftime works in SQLite; on Postgres use
--    to_char(order_date, 'YYYY-MM').
SELECT strftime('%Y-%m', order_date) AS month,
       ROUND(SUM(revenue), 2)        AS revenue
FROM sales_clean
GROUP BY month
ORDER BY month;

-- 4. Top 5 customers by spend.
SELECT customer, ROUND(SUM(revenue), 2) AS spent
FROM sales_clean
GROUP BY customer
ORDER BY spent DESC
LIMIT 5;

-- 5. A window function: rank products by revenue within nothing (overall),
--    and show each product's share of the running total. Good interview talk.
SELECT product,
       ROUND(SUM(revenue), 2) AS revenue,
       RANK() OVER (ORDER BY SUM(revenue) DESC) AS revenue_rank
FROM sales_clean
GROUP BY product;
