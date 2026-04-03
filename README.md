<p align="center">
  <img src="images/02_rfm_segmentation.png" alt="E-Commerce Analytics" width="800"/>
</p>

<h1 align="center">E-Commerce Business Intelligence â€” Production Analytics</h1>

<p align="center">
  <strong>RFM Segmentation â€¢ Cohort Retention â€¢ Delivery SLA Monitoring â€¢ Seller Scorecards</strong><br>
  <em>100K+ orders | 9 relational tables | The analytics a real e-commerce company actually needs</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-blue?style=flat-square&logo=python"/>
  <img src="https://img.shields.io/badge/SQL-Advanced%20Analytics-green?style=flat-square&logo=sqlite"/>
  <img src="https://img.shields.io/badge/Pandas-MultiTable%20JOINs-purple?style=flat-square&logo=pandas"/>
  <img src="https://img.shields.io/badge/Orders-100K+-orange?style=flat-square"/>
  <img src="https://img.shields.io/badge/Tables-9%20Relational-red?style=flat-square"/>
</p>

---

## Why This Project?

> **Most portfolio projects analyze a single flat CSV.** Real companies have **normalized relational databases** with multiple tables connected by foreign keys. This project works with a **9-table star schema** from a real Brazilian e-commerce marketplace to solve the same business problems an actual Data Analyst would face on the job.

### Production-Level Techniques Demonstrated

| Technique | Tutorial-Level | This Project |
|-----------|---------------|--------------|
| **Data Model** | Single CSV | 9 interlinked tables with FK relationships |
| **SQL** | `SELECT * FROM` | Multi-table JOINs, CTEs, Window Functions (LAG, RANK, NTILE) |
| **Segmentation** | None | RFM (Recency-Frequency-Monetary) scoring |
| **Retention** | None | Monthly Cohort Retention heatmap |
| **Operations** | None | Delivery SLA monitoring (promised vs actual) |
| **Seller Analytics** | None | Multi-KPI performance scorecards |

---

## Executive Summary

| KPI | Value | Insight |
|-----|-------|---------|
| Total Orders | **99,441** | Healthy marketplace volume |
| Total Revenue | **R$13.2M** | Growing MoM through 2018 |
| Avg Order Value | **R$137** | Mid-market positioning |
| Unique Customers | **93,358** | Very low repeat-purchase rate (~3%) |
| Unique Sellers | **2,970** | Diverse seller ecosystem |
| Median Delivery | **10 days** | Room for improvement |
| On-Time Rate | **92.6%** | 7.4% late = customer churn risk |
| Avg Review | **4.08 / 5** | Generally positive, driven by delivery speed |

---

## Analysis Deep-Dive

### 1. Revenue & Growth KPIs

<p align="center"><img src="images/01_revenue_dashboard.png" alt="Revenue Dashboard" width="800"/></p>

- Revenue shows clear upward trajectory from Q1 2017 through mid-2018
- Order volume peaked in late 2017, suggesting marketplace growth maturation
- AOV remains stable around R$137, indicating consistent pricing strategy
- **96.5% of orders are successfully delivered** â€” strong fulfillment infrastructure

---

### 2. RFM Customer Segmentation

<p align="center"><img src="images/02_rfm_segmentation.png" alt="RFM Segmentation" width="800"/></p>

**What is RFM?** A proven marketing analytics technique that scores customers on three dimensions:
- **Recency:** How recently they purchased (lower = better)
- **Frequency:** How often they purchase (higher = better)
- **Monetary:** How much they spend (higher = better)

**Key Finding:** The marketplace has a **retention problem**. Most customers are classified as "New" or "Lost" â€” meaning the vast majority buy once and never return. This is critical for any subscription or marketplace business.

**Business Action:**
- ðŸŽ¯ **Champions & Loyal:** Send exclusive offers and early access to new products
- âš ï¸ **At Risk:** Trigger win-back email campaigns with personalized discounts
- ðŸ”´ **Lost Customers:** Re-engagement campaigns or written-off from active targeting

---

### 3. Cohort Retention Analysis

<p align="center"><img src="images/03_cohort_retention.png" alt="Cohort Retention" width="800"/></p>

This heatmap shows **what percentage of customers from each monthly cohort returned in subsequent months.**

**Key Finding:** Retention drops dramatically after Month 0 (first purchase). Almost no cohort retains more than 1-3% of customers beyond Month 1. This confirms the RFM finding â€” this is a **one-time purchase** marketplace, not a recurring revenue business.

**Business Action:** Implement post-purchase engagement (reviews â†’ rewards â†’ repeat purchase incentives)

---

### 4. Delivery SLA Performance

<p align="center"><img src="images/04_delivery_sla.png" alt="Delivery SLA" width="800"/></p>

- **92.6% on-time delivery** â€” decent but the 7.4% late deliveries cause measurable customer dissatisfaction
- Median delivery is **10 days** â€” competitive for Brazilian e-commerce
- **Geographic disparity:** Northern and northeastern states experience significantly longer delivery times
- Most deliveries arrive **before the promised date** â€” the company over-estimates delivery time as a buffer

---

### 5. Customer Satisfaction Drivers

<p align="center"><img src="images/05_satisfaction_drivers.png" alt="Satisfaction Drivers" width="800"/></p>

**The #1 finding:** Late deliveries **directly cause bad reviews.**
- On-time orders average **4.23â˜…** while late orders average **2.51â˜…** â€” a massive 1.72-point gap
- 1-star reviews correlate with 20+ day delivery times
- **Business Action:** Reducing late deliveries by even 3% could significantly improve platform review scores

---

### 6. Product Category Profitability

<p align="center"><img src="images/06_category_analysis.png" alt="Category Analysis" width="800"/></p>

- **Health & Beauty, Watches, and Bed/Bath** are top revenue categories
- The bubble chart reveals interesting outliers: some high-priced categories have lower satisfaction scores
- Freight cost as a percentage of item price varies significantly â€” optimization opportunity

---

### 7. Seller Performance Scorecards

<p align="center"><img src="images/07_seller_performance.png" alt="Seller Performance" width="800"/></p>

- Clear negative correlation between delivery time and review scores
- Seller on-time delivery rates vary widely (40% to 100%)
- **Business Action:** Introduce seller tier systems â€” reward top performers, coach underperformers, and delist consistently poor sellers

---

### 8. Geographic Market Penetration

<p align="center"><img src="images/08_geographic_analysis.png" alt="Geographic Analysis" width="800"/></p>

- **SÃ£o Paulo (SP)** dominates both as a buyer and seller market
- **Southeast Brazil** generates the majority of revenue
- Expansion opportunity: Northern states have low penetration but growing demand

---

## SQL Highlights

The `sql/ecommerce_analytics.sql` file contains **8  queries** demonstrating:

```sql
-- Example: Monthly Revenue with MoM Growth (Window Functions)
WITH MonthlyRevenue AS (
    SELECT STRFTIME('%Y-%m', o.order_purchase_timestamp) AS month,
           SUM(oi.price) AS revenue
    FROM olist_orders o
    JOIN olist_order_items oi ON o.order_id = oi.order_id
    GROUP BY month
)
SELECT month, revenue,
    LAG(revenue) OVER (ORDER BY month) AS prev_month,
    ROUND((revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0 
        / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct,
    SUM(revenue) OVER (ORDER BY month) AS cumulative_revenue
FROM MonthlyRevenue;
```

| Query | SQL Concepts Used |
|-------|-------------------|
| Executive KPIs | 5-table JOIN, conditional aggregation |
| Revenue Trends | CTE, LAG(), cumulative SUM window |
| RFM Segmentation | Nested CTEs, NTILE(), CASE scoring |
| Delivery SLA | JULIANDAY calculations, conditional percentages |
| Seller Scorecard | Multi-metric RANK(), HAVING filters |
| Category Profitability | COALESCE, NULLIF, freight-to-price ratio |
| Cohort Retention | Nested CTEs, FIRST_VALUE(), period math |
| Payment Analysis | Multi-table aggregate with installment logic |

---

## Project Structure

```
Olist-Ecommerce-Analytics/
â”œâ”€â”€ data/                                       # 9 relational CSV tables
â”‚   â”œâ”€â”€ olist_orders_dataset.csv                # 99K orders
â”‚   â”œâ”€â”€ olist_order_items_dataset.csv           # 112K line items
â”‚   â”œâ”€â”€ olist_order_payments_dataset.csv        # 103K payments
â”‚   â”œâ”€â”€ olist_order_reviews_dataset.csv         # 99K reviews
â”‚   â”œâ”€â”€ olist_customers_dataset.csv             # 99K customers
â”‚   â”œâ”€â”€ olist_products_dataset.csv              # 32K products
â”‚   â”œâ”€â”€ olist_sellers_dataset.csv               # 3K sellers
â”‚   â”œâ”€â”€ olist_geolocation_dataset.csv           # Geo coordinates
â”‚   â””â”€â”€ product_category_name_translation.csv   # PTâ†’EN translation
â”œâ”€â”€ notebooks/
â”‚   â””â”€â”€ ecommerce_analytics.py                  # Full production pipeline
â”œâ”€â”€ sql/
â”‚   â””â”€â”€ ecommerce_analytics.sql                 # 8 advanced queries
â”œâ”€â”€ images/                                      # 8 publication-quality charts
â”œâ”€â”€ .gitignore
â”œâ”€â”€ requirements.txt
â”œâ”€â”€ LICENSE
â””â”€â”€ README.md
```

---

## Getting Started

```bash
git clone https://github.com/AnkushGit14/Olist-Ecommerce-Analytics.git
cd Olist-Ecommerce-Analytics
pip install -r requirements.txt
cd notebooks && python ecommerce_analytics.py
```

---

## Author

**Ankush Kumar Jaiswal** â€” NIT Raipur | Data Analyst

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?style=flat-square&logo=linkedin)](https://www.linkedin.com/in/ankush-jaiswal-nitrr/)
[![GitHub](https://img.shields.io/badge/GitHub-Follow-black?style=flat-square&logo=github)](https://github.com/AnkushGit14)

---

## License
This project is licensed under the MIT License.
