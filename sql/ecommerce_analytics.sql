-- =================================================================
-- OLIST E-COMMERCE — Production-Grade SQL Analytics
-- Author: Ankush Kumar Jaiswal
-- Dataset: 100K+ orders | 9 relational tables | Olist Marketplace
-- =================================================================
-- This file demonstrates COMPLEX multi-table SQL:
--   • Multi-table JOINs (3-5 tables)
--   • Window Functions (LAG, RANK, ROW_NUMBER, NTILE)
--   • CTEs (Common Table Expressions) — nested and recursive
--   • Conditional Aggregation (CASE inside AGG)
--   • Cohort & Retention Logic
--   • RFM Scoring
-- =================================================================


-- =================================================================
-- 1. EXECUTIVE KPI DASHBOARD (5-Table JOIN)
-- =================================================================
SELECT 
    COUNT(DISTINCT o.order_id) AS total_orders,
    COUNT(DISTINCT o.customer_id) AS unique_customers,
    COUNT(DISTINCT oi.seller_id) AS active_sellers,
    ROUND(SUM(oi.price), 2) AS total_revenue,
    ROUND(AVG(oi.price), 2) AS avg_item_price,
    ROUND(AVG(r.review_score), 2) AS avg_review_score,
    ROUND(AVG(
        JULIANDAY(o.order_delivered_customer_date) - 
        JULIANDAY(o.order_purchase_timestamp)
    ), 1) AS avg_delivery_days
FROM olist_orders o
JOIN olist_order_items oi ON o.order_id = oi.order_id
LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered';


-- =================================================================
-- 2. MONTHLY REVENUE WITH MoM GROWTH (Window Functions)
-- =================================================================
WITH MonthlyRevenue AS (
    SELECT 
        STRFTIME('%Y-%m', o.order_purchase_timestamp) AS order_month,
        COUNT(DISTINCT o.order_id) AS orders,
        ROUND(SUM(oi.price), 2) AS revenue,
        COUNT(DISTINCT o.customer_id) AS unique_customers
    FROM olist_orders o
    JOIN olist_order_items oi ON o.order_id = oi.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY order_month
    HAVING order_month >= '2017-01'
)
SELECT 
    order_month,
    orders,
    revenue,
    unique_customers,
    LAG(revenue) OVER (ORDER BY order_month) AS prev_month_revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY order_month)) * 100.0 / 
        LAG(revenue) OVER (ORDER BY order_month), 1
    ) AS mom_growth_pct,
    SUM(revenue) OVER (ORDER BY order_month) AS cumulative_revenue
FROM MonthlyRevenue
ORDER BY order_month;


-- =================================================================
-- 3. RFM CUSTOMER SEGMENTATION (CTE + NTILE + CASE)
-- =================================================================
WITH CustomerMetrics AS (
    SELECT 
        c.customer_unique_id,
        MAX(o.order_purchase_timestamp) AS last_purchase,
        JULIANDAY('2018-10-01') - JULIANDAY(MAX(o.order_purchase_timestamp)) AS recency_days,
        COUNT(DISTINCT o.order_id) AS frequency,
        ROUND(SUM(oi.price), 2) AS monetary
    FROM olist_orders o
    JOIN olist_order_items oi ON o.order_id = oi.order_id
    JOIN olist_customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
),
RFMScored AS (
    SELECT 
        customer_unique_id,
        recency_days, frequency, monetary,
        NTILE(5) OVER (ORDER BY recency_days DESC) AS R_score,  -- Lower recency = better
        NTILE(5) OVER (ORDER BY frequency ASC) AS F_score,
        NTILE(5) OVER (ORDER BY monetary ASC) AS M_score
    FROM CustomerMetrics
)
SELECT 
    CASE 
        WHEN R_score >= 4 AND F_score >= 4 THEN 'Champions'
        WHEN R_score >= 4 AND F_score >= 2 THEN 'Loyal'
        WHEN R_score >= 3 AND M_score >= 3 THEN 'Potential Loyalist'
        WHEN R_score >= 4 AND F_score = 1 THEN 'New Customer'
        WHEN R_score <= 2 AND F_score >= 3 THEN 'At Risk'
        WHEN R_score <= 2 AND M_score >= 3 THEN 'Cant Lose'
        WHEN R_score <= 2 THEN 'Lost'
        ELSE 'Need Attention'
    END AS segment,
    COUNT(*) AS customer_count,
    ROUND(AVG(monetary), 2) AS avg_revenue,
    ROUND(AVG(recency_days), 0) AS avg_recency_days,
    ROUND(AVG(frequency), 1) AS avg_purchases
FROM RFMScored
GROUP BY segment
ORDER BY avg_revenue DESC;


-- =================================================================
-- 4. DELIVERY SLA ANALYSIS — On-Time Rate by State
-- =================================================================
SELECT 
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(AVG(
        JULIANDAY(o.order_delivered_customer_date) - 
        JULIANDAY(o.order_purchase_timestamp)
    ), 1) AS avg_delivery_days,
    ROUND(AVG(
        JULIANDAY(o.order_estimated_delivery_date) - 
        JULIANDAY(o.order_purchase_timestamp)
    ), 1) AS avg_estimated_days,
    ROUND(
        SUM(CASE 
            WHEN JULIANDAY(o.order_delivered_customer_date) <= 
                 JULIANDAY(o.order_estimated_delivery_date) THEN 1 ELSE 0 
        END) * 100.0 / COUNT(*), 1
    ) AS on_time_delivery_pct,
    ROUND(AVG(r.review_score), 2) AS avg_review
FROM olist_orders o
JOIN olist_customers c ON o.customer_id = c.customer_id
LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
GROUP BY c.customer_state
HAVING total_orders >= 100
ORDER BY on_time_delivery_pct ASC;


-- =================================================================
-- 5. SELLER PERFORMANCE SCORECARD (RANK + Multiple Metrics)
-- =================================================================
WITH SellerKPIs AS (
    SELECT 
        oi.seller_id,
        s.seller_state,
        COUNT(DISTINCT o.order_id) AS total_orders,
        ROUND(SUM(oi.price), 2) AS total_revenue,
        ROUND(AVG(r.review_score), 2) AS avg_review,
        ROUND(AVG(
            JULIANDAY(o.order_delivered_customer_date) - 
            JULIANDAY(o.order_purchase_timestamp)
        ), 1) AS avg_delivery_days,
        ROUND(
            SUM(CASE WHEN JULIANDAY(o.order_delivered_customer_date) <= 
                JULIANDAY(o.order_estimated_delivery_date) THEN 1 ELSE 0 END) * 100.0 / 
            COUNT(*), 1
        ) AS on_time_pct
    FROM olist_order_items oi
    JOIN olist_orders o ON oi.order_id = o.order_id
    JOIN olist_sellers s ON oi.seller_id = s.seller_id
    LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
    WHERE o.order_status = 'delivered'
    GROUP BY oi.seller_id, s.seller_state
    HAVING total_orders >= 20
)
SELECT 
    seller_id,
    seller_state,
    total_orders,
    total_revenue,
    avg_review,
    avg_delivery_days,
    on_time_pct,
    RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank,
    RANK() OVER (ORDER BY avg_review DESC) AS review_rank,
    RANK() OVER (ORDER BY on_time_pct DESC) AS delivery_rank
FROM SellerKPIs
ORDER BY total_revenue DESC
LIMIT 20;


-- =================================================================
-- 6. PRODUCT CATEGORY PROFITABILITY (Revenue + Margin Proxy)
-- =================================================================
SELECT 
    COALESCE(t.product_category_name_english, p.product_category_name) AS category,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(SUM(oi.price), 2) AS total_revenue,
    ROUND(AVG(oi.price), 2) AS avg_price,
    ROUND(SUM(oi.freight_value), 2) AS total_freight,
    ROUND(AVG(oi.freight_value / NULLIF(oi.price, 0)) * 100, 1) AS freight_pct_of_price,
    ROUND(AVG(r.review_score), 2) AS avg_review,
    ROUND(
        SUM(CASE WHEN r.review_score >= 4 THEN 1 ELSE 0 END) * 100.0 / 
        NULLIF(COUNT(r.review_score), 0), 1
    ) AS positive_review_pct
FROM olist_order_items oi
JOIN olist_orders o ON oi.order_id = o.order_id
JOIN olist_products p ON oi.product_id = p.product_id
LEFT JOIN product_category_name_translation t ON p.product_category_name = t.product_category_name
LEFT JOIN olist_order_reviews r ON o.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY category
HAVING orders >= 50
ORDER BY total_revenue DESC
LIMIT 20;


-- =================================================================
-- 7. COHORT RETENTION ANALYSIS (Advanced CTE)
-- =================================================================
WITH FirstPurchase AS (
    SELECT 
        c.customer_unique_id,
        STRFTIME('%Y-%m', MIN(o.order_purchase_timestamp)) AS cohort_month,
        MIN(o.order_purchase_timestamp) AS first_order_date
    FROM olist_orders o
    JOIN olist_customers c ON o.customer_id = c.customer_id
    WHERE o.order_status = 'delivered'
    GROUP BY c.customer_unique_id
),
OrdersWithCohort AS (
    SELECT 
        fp.customer_unique_id,
        fp.cohort_month,
        STRFTIME('%Y-%m', o.order_purchase_timestamp) AS order_month,
        -- Calculate period number (months since first purchase)
        (CAST(STRFTIME('%Y', o.order_purchase_timestamp) AS INT) - 
         CAST(STRFTIME('%Y', fp.first_order_date) AS INT)) * 12 +
        (CAST(STRFTIME('%m', o.order_purchase_timestamp) AS INT) - 
         CAST(STRFTIME('%m', fp.first_order_date) AS INT)) AS period_number
    FROM olist_orders o
    JOIN olist_customers c ON o.customer_id = c.customer_id
    JOIN FirstPurchase fp ON c.customer_unique_id = fp.customer_unique_id
    WHERE o.order_status = 'delivered'
)
SELECT 
    cohort_month,
    period_number,
    COUNT(DISTINCT customer_unique_id) AS active_customers,
    ROUND(
        COUNT(DISTINCT customer_unique_id) * 100.0 / 
        FIRST_VALUE(COUNT(DISTINCT customer_unique_id)) OVER (
            PARTITION BY cohort_month ORDER BY period_number
        ), 1
    ) AS retention_rate_pct
FROM OrdersWithCohort
WHERE period_number <= 12
  AND cohort_month >= '2017-01'
GROUP BY cohort_month, period_number
ORDER BY cohort_month, period_number;


-- =================================================================
-- 8. PAYMENT BEHAVIOR ANALYSIS
-- =================================================================
SELECT 
    p.payment_type,
    COUNT(DISTINCT p.order_id) AS total_orders,
    ROUND(SUM(p.payment_value), 2) AS total_value,
    ROUND(AVG(p.payment_value), 2) AS avg_payment,
    ROUND(AVG(p.payment_installments), 1) AS avg_installments,
    ROUND(AVG(r.review_score), 2) AS avg_review
FROM olist_order_payments p
JOIN olist_orders o ON p.order_id = o.order_id
LEFT JOIN olist_order_reviews r ON p.order_id = r.order_id
WHERE o.order_status = 'delivered'
GROUP BY p.payment_type
ORDER BY total_value DESC;
