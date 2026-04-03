"""
=================================================================
OLIST E-COMMERCE BUSINESS INTELLIGENCE — Production Analytics
=================================================================
Author: Ankush Kumar Jaiswal
Dataset: 100K+ orders, 9 relational tables, Olist marketplace
=================================================================
Production-Level Techniques Demonstrated:
  1. RFM Customer Segmentation (Recency-Frequency-Monetary)
  2. Cohort Analysis with Monthly Retention Curves
  3. Delivery SLA Performance (promised vs actual)
  4. Revenue Decomposition & Trend Forecasting
  5. Seller Performance Scorecard
  6. Product Category Profitability Analysis
  7. Customer Satisfaction Driver Analysis
  8. Geographic Market Penetration
=================================================================
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import warnings, os
from datetime import datetime

warnings.filterwarnings('ignore')
plt.style.use('seaborn-v0_8-darkgrid')
plt.rcParams.update({'figure.figsize': (14, 7), 'font.size': 11,
                     'axes.titlesize': 14, 'axes.titleweight': 'bold'})
os.makedirs('../images', exist_ok=True)

C = ['#2E86AB','#A23B72','#F18F01','#C73E1D','#3B1F2B',
     '#44BBA4','#E94F37','#393E41','#8ACB88','#F4D35E']

# =================================================================
# DATA LOADING — Multi-table Relational Dataset
# =================================================================
print("=" * 60)
print("LOADING 9 RELATIONAL TABLES")
print("=" * 60)

orders = pd.read_csv('../data/olist_orders_dataset.csv')
items = pd.read_csv('../data/olist_order_items_dataset.csv')
payments = pd.read_csv('../data/olist_order_payments_dataset.csv')
reviews = pd.read_csv('../data/olist_order_reviews_dataset.csv')
customers = pd.read_csv('../data/olist_customers_dataset.csv')
products = pd.read_csv('../data/olist_products_dataset.csv')
sellers = pd.read_csv('../data/olist_sellers_dataset.csv')
category_trans = pd.read_csv('../data/product_category_name_translation.csv')

# Parse dates
date_cols = ['order_purchase_timestamp', 'order_approved_at',
             'order_delivered_carrier_date', 'order_delivered_customer_date',
             'order_estimated_delivery_date']
for col in date_cols:
    orders[col] = pd.to_datetime(orders[col])

print(f"Orders: {len(orders):,}")
print(f"Items: {len(items):,}")
print(f"Payments: {len(payments):,}")
print(f"Reviews: {len(reviews):,}")
print(f"Customers: {len(customers):,}")
print(f"Products: {len(products):,}")
print(f"Sellers: {len(sellers):,}")

# =================================================================
# MASTER TABLE — Join everything
# =================================================================
print("\n[Building Master Table...]")
master = (orders
    .merge(items, on='order_id', how='left')
    .merge(payments.groupby('order_id').agg(
        total_payment=('payment_value', 'sum'),
        payment_installments=('payment_installments', 'max'),
        payment_type=('payment_type', 'first')
    ).reset_index(), on='order_id', how='left')
    .merge(reviews[['order_id', 'review_score']].groupby('order_id')['review_score'].mean().reset_index(),
           on='order_id', how='left')
    .merge(customers[['customer_id', 'customer_unique_id', 'customer_city', 'customer_state']],
           on='customer_id', how='left')
    .merge(products[['product_id', 'product_category_name']], on='product_id', how='left')
    .merge(category_trans, on='product_category_name', how='left')
    .merge(sellers[['seller_id', 'seller_city', 'seller_state']], on='seller_id', how='left')
)

# Delivery metrics
master['delivery_days'] = (master['order_delivered_customer_date'] - master['order_purchase_timestamp']).dt.days
master['estimated_days'] = (master['order_estimated_delivery_date'] - master['order_purchase_timestamp']).dt.days
master['delivery_delta'] = master['delivery_days'] - master['estimated_days']  # positive = late
master['on_time'] = master['delivery_delta'] <= 0
master['order_month'] = master['order_purchase_timestamp'].dt.to_period('M')

# Filter delivered orders for most analyses
delivered = master[master['order_status'] == 'delivered'].copy()
print(f"Master Table: {len(master):,} rows | Delivered: {len(delivered):,}")

# =================================================================
# CHART 1: REVENUE & ORDER TRENDS (Executive Dashboard)
# =================================================================
print("\n[1/8] Revenue & Order Trends...")

fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('E-Commerce Executive Dashboard — Revenue & Growth KPIs',
             fontsize=18, fontweight='bold', y=1.02)

# 1a. Monthly Revenue Trend
monthly_rev = delivered.groupby(delivered['order_purchase_timestamp'].dt.to_period('M')).agg(
    revenue=('price', 'sum'),
    orders=('order_id', 'nunique'),
    aov=('price', 'mean')
).reset_index()
monthly_rev['month'] = monthly_rev['order_purchase_timestamp'].dt.to_timestamp()
monthly_rev = monthly_rev[monthly_rev['month'] >= '2017-01-01']

axes[0,0].fill_between(monthly_rev['month'], monthly_rev['revenue']/1000, alpha=0.3, color=C[0])
axes[0,0].plot(monthly_rev['month'], monthly_rev['revenue']/1000, 'o-', color=C[0], linewidth=2)
axes[0,0].set_title('Monthly Revenue (R$ Thousands)')
axes[0,0].set_ylabel('Revenue (R$ K)')
axes[0,0].xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
axes[0,0].tick_params(axis='x', rotation=45)

# 1b. Monthly Order Count
axes[0,1].bar(monthly_rev['month'], monthly_rev['orders'], width=20, color=C[1], alpha=0.85)
axes[0,1].set_title('Monthly Order Volume')
axes[0,1].set_ylabel('Number of Orders')
axes[0,1].xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
axes[0,1].tick_params(axis='x', rotation=45)

# 1c. Average Order Value Trend
axes[1,0].plot(monthly_rev['month'], monthly_rev['aov'], 'o-', color=C[2], linewidth=2)
axes[1,0].axhline(monthly_rev['aov'].mean(), color='gray', linestyle='--', alpha=0.5,
                   label=f"Overall AOV: R${monthly_rev['aov'].mean():.0f}")
axes[1,0].set_title('Average Order Value (AOV) Trend')
axes[1,0].set_ylabel('AOV (R$)'); axes[1,0].legend()
axes[1,0].xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
axes[1,0].tick_params(axis='x', rotation=45)

# 1d. Order Status Breakdown
status_counts = orders['order_status'].value_counts()
axes[1,1].pie(status_counts.values, labels=status_counts.index, autopct='%1.1f%%',
              colors=C[:len(status_counts)], startangle=90, textprops={'fontsize': 9})
axes[1,1].set_title('Order Status Distribution')

plt.tight_layout()
plt.savefig('../images/01_revenue_dashboard.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 01_revenue_dashboard.png")

# =================================================================
# CHART 2: RFM CUSTOMER SEGMENTATION
# =================================================================
print("[2/8] RFM Segmentation...")

# Calculate RFM
snapshot_date = delivered['order_purchase_timestamp'].max() + pd.Timedelta(days=1)
rfm = delivered.groupby('customer_unique_id').agg(
    recency=('order_purchase_timestamp', lambda x: (snapshot_date - x.max()).days),
    frequency=('order_id', 'nunique'),
    monetary=('price', 'sum')
).reset_index()

# Score RFM (1-5, with 5 being best)
rfm['R_score'] = pd.qcut(rfm['recency'], 5, labels=[5, 4, 3, 2, 1])
rfm['F_score'] = pd.cut(rfm['frequency'], bins=[0, 1, 2, 3, 5, 100], labels=[1, 2, 3, 4, 5])
rfm['M_score'] = pd.qcut(rfm['monetary'].rank(method='first'), 5, labels=[1, 2, 3, 4, 5])
rfm['RFM_score'] = rfm['R_score'].astype(int) + rfm['F_score'].astype(int) + rfm['M_score'].astype(int)

# Segment customers
def segment_customer(row):
    r, f, m = int(row['R_score']), int(row['F_score']), int(row['M_score'])
    if r >= 4 and f >= 4: return 'Champions'
    if r >= 4 and f >= 2: return 'Loyal'
    if r >= 3 and f >= 1 and m >= 3: return 'Potential Loyalist'
    if r >= 4 and f <= 1: return 'New Customer'
    if r <= 2 and f >= 3: return 'At Risk'
    if r <= 2 and f <= 2 and m >= 3: return 'Can\'t Lose'
    if r <= 2 and f <= 2: return 'Lost'
    return 'Need Attention'

rfm['Segment'] = rfm.apply(segment_customer, axis=1)

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
fig.suptitle('RFM Customer Segmentation — 96K+ Customers Classified',
             fontsize=18, fontweight='bold', y=1.03)

# 2a. Segment Distribution
seg_counts = rfm['Segment'].value_counts()
bars = axes[0].barh(seg_counts.index[::-1], seg_counts.values[::-1],
                    color=C[:len(seg_counts)], edgecolor='white')
axes[0].set_title('Customer Segment Distribution')
axes[0].set_xlabel('Number of Customers')
for bar, val in zip(bars, seg_counts.values[::-1]):
    axes[0].text(val + 200, bar.get_y() + bar.get_height()/2,
                 f'{val:,}', va='center', fontsize=9, fontweight='bold')

# 2b. Revenue by Segment
seg_rev = rfm.groupby('Segment')['monetary'].sum().sort_values(ascending=True)
bars = axes[1].barh(seg_rev.index, seg_rev.values / 1000,
                    color=C[:len(seg_rev)], edgecolor='white')
axes[1].set_title('Revenue Contribution by Segment (R$ Thousands)')
axes[1].set_xlabel('Total Revenue (R$ K)')
for bar, val in zip(bars, seg_rev.values):
    axes[1].text(val/1000 + 10, bar.get_y() + bar.get_height()/2,
                 f'R${val/1000:,.0f}K', va='center', fontsize=9, fontweight='bold')

plt.tight_layout()
plt.savefig('../images/02_rfm_segmentation.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 02_rfm_segmentation.png")

# =================================================================
# CHART 3: COHORT ANALYSIS — Monthly Retention
# =================================================================
print("[3/8] Cohort Retention Analysis...")

# Assign cohort (first purchase month)
cohort_data = delivered.copy()
cohort_data['order_month_dt'] = cohort_data['order_purchase_timestamp'].dt.to_period('M')
first_purchase = cohort_data.groupby('customer_unique_id')['order_month_dt'].min().reset_index()
first_purchase.columns = ['customer_unique_id', 'cohort_month']
cohort_data = cohort_data.merge(first_purchase, on='customer_unique_id')

# Calculate period number
cohort_data['period_number'] = (cohort_data['order_month_dt'] - cohort_data['cohort_month']).apply(lambda x: x.n if hasattr(x, 'n') else 0)

# Build cohort table
cohort_table = cohort_data.groupby(['cohort_month', 'period_number'])['customer_unique_id'].nunique().reset_index()
cohort_pivot = cohort_table.pivot(index='cohort_month', columns='period_number', values='customer_unique_id')

# Retention rates
cohort_sizes = cohort_pivot.iloc[:, 0]
retention = cohort_pivot.divide(cohort_sizes, axis=0) * 100

# Filter to meaningful cohorts (2017 onwards, first 12 months)
retention_filtered = retention.loc[
    (retention.index >= pd.Period('2017-01', 'M')) & 
    (retention.index <= pd.Period('2018-04', 'M'))
].iloc[:, :13]

fig, ax = plt.subplots(figsize=(16, 8))
sns.heatmap(retention_filtered.round(1), annot=True, fmt='.1f',
            cmap='YlOrRd', ax=ax, linewidths=0.5,
            cbar_kws={'label': 'Retention Rate (%)'})
ax.set_title('Monthly Cohort Retention Analysis — Customer Loyalty Over Time',
             fontsize=16, fontweight='bold')
ax.set_xlabel('Months Since First Purchase', fontsize=12)
ax.set_ylabel('Cohort (First Purchase Month)', fontsize=12)

plt.tight_layout()
plt.savefig('../images/03_cohort_retention.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 03_cohort_retention.png")

# =================================================================
# CHART 4: DELIVERY SLA PERFORMANCE
# =================================================================
print("[4/8] Delivery SLA Performance...")

del_data = delivered[delivered['delivery_days'].notna() & (delivered['delivery_days'] > 0)].copy()

fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('Delivery Performance & SLA Analysis',
             fontsize=18, fontweight='bold', y=1.02)

# 4a. Delivery time distribution
axes[0,0].hist(del_data['delivery_days'], bins=50, color=C[0], edgecolor='white', alpha=0.85)
axes[0,0].axvline(del_data['delivery_days'].median(), color=C[3], linestyle='--', linewidth=2,
                   label=f"Median: {del_data['delivery_days'].median():.0f} days")
axes[0,0].set_title('Delivery Time Distribution')
axes[0,0].set_xlabel('Days to Deliver'); axes[0,0].set_ylabel('Count')
axes[0,0].legend(fontsize=10)

# 4b. On-time vs Late
on_time_rate = del_data['on_time'].mean() * 100
ot_data = [on_time_rate, 100 - on_time_rate]
axes[0,1].pie(ot_data, labels=['On Time / Early', 'Late'], autopct='%1.1f%%',
              colors=[C[5], C[3]], startangle=90, textprops={'fontsize': 12, 'fontweight': 'bold'},
              explode=[0.03, 0.03])
axes[0,1].set_title(f'On-Time Delivery Rate: {on_time_rate:.1f}%')

# 4c. Delivery delta distribution (how early/late)
axes[1,0].hist(del_data['delivery_delta'].clip(-30, 30), bins=60,
               color=C[0], edgecolor='white', alpha=0.85)
axes[1,0].axvline(0, color=C[3], linestyle='-', linewidth=2, label='Promise Date')
axes[1,0].set_title('Delivery vs Promise (Negative = Early)')
axes[1,0].set_xlabel('Days Difference (- early, + late)')
axes[1,0].legend()

# 4d. Avg delivery time by state (top 10)
state_delivery = del_data.groupby('customer_state')['delivery_days'].agg(['mean', 'count'])
state_delivery = state_delivery[state_delivery['count'] >= 100].sort_values('mean', ascending=True)
top_states = state_delivery.tail(10)
bars = axes[1,1].barh(top_states.index, top_states['mean'],
                       color=C[3], alpha=0.85)
axes[1,1].set_title('Avg Delivery Days by State (Slowest 10)')
axes[1,1].set_xlabel('Average Delivery Days')
for bar, val in zip(bars, top_states['mean']):
    axes[1,1].text(val + 0.3, bar.get_y() + bar.get_height()/2,
                   f'{val:.1f}d', va='center', fontsize=9, fontweight='bold')

plt.tight_layout()
plt.savefig('../images/04_delivery_sla.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 04_delivery_sla.png")

# =================================================================
# CHART 5: CUSTOMER SATISFACTION DRIVERS
# =================================================================
print("[5/8] Satisfaction Driver Analysis...")

fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle('Customer Satisfaction — What Drives Review Scores?',
             fontsize=18, fontweight='bold', y=1.02)

# 5a. Review score distribution
review_dist = delivered['review_score'].value_counts().sort_index()
colors_rev = [C[3], C[3], C[2], C[5], C[5]]
bars = axes[0,0].bar(review_dist.index, review_dist.values, color=colors_rev, edgecolor='white')
axes[0,0].set_title('Review Score Distribution')
axes[0,0].set_xlabel('Review Score (1-5)'); axes[0,0].set_ylabel('Count')
for bar, val in zip(bars, review_dist.values):
    axes[0,0].text(bar.get_x() + bar.get_width()/2, val + 200,
                   f'{val:,}', ha='center', fontsize=10, fontweight='bold')

# 5b. Review score vs delivery time
delivery_by_score = del_data.groupby(del_data['review_score'].round())['delivery_days'].median()
axes[0,1].bar(delivery_by_score.index, delivery_by_score.values, color=C[0], edgecolor='white')
axes[0,1].set_title('Median Delivery Days by Review Score')
axes[0,1].set_xlabel('Review Score'); axes[0,1].set_ylabel('Median Delivery Days')
for x, y in zip(delivery_by_score.index, delivery_by_score.values):
    axes[0,1].text(x, y + 0.3, f'{y:.0f}d', ha='center', fontsize=10, fontweight='bold')

# 5c. Late delivery → bad review?
late_review = del_data.groupby('on_time')['review_score'].mean()
bars = axes[1,0].bar(['Late', 'On Time'], [late_review.get(False, 0), late_review.get(True, 0)],
                     color=[C[3], C[5]], edgecolor='white')
axes[1,0].set_title('Avg Review Score: Late vs On-Time Delivery')
axes[1,0].set_ylabel('Avg Review Score')
axes[1,0].set_ylim(1, 5)
for bar, val in zip(bars, [late_review.get(False, 0), late_review.get(True, 0)]):
    axes[1,0].text(bar.get_x() + bar.get_width()/2, val + 0.05,
                   f'{val:.2f}', ha='center', fontsize=12, fontweight='bold')

# 5d. Review score by payment type
pay_review = delivered.groupby('payment_type')['review_score'].mean().sort_values()
bars = axes[1,1].barh(pay_review.index, pay_review.values, color=C[1], alpha=0.85)
axes[1,1].set_title('Avg Review Score by Payment Type')
axes[1,1].set_xlabel('Avg Review Score')
axes[1,1].set_xlim(3, 5)

plt.tight_layout()
plt.savefig('../images/05_satisfaction_drivers.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 05_satisfaction_drivers.png")

# =================================================================
# CHART 6: PRODUCT CATEGORY ANALYSIS
# =================================================================
print("[6/8] Product Category Profitability...")

cat_analysis = delivered.groupby('product_category_name_english').agg(
    revenue=('price', 'sum'),
    orders=('order_id', 'nunique'),
    avg_price=('price', 'mean'),
    avg_review=('review_score', 'mean'),
    avg_freight=('freight_value', 'mean')
).reset_index()
cat_analysis = cat_analysis[cat_analysis['orders'] >= 50].sort_values('revenue', ascending=False)

fig, axes = plt.subplots(1, 2, figsize=(18, 8))
fig.suptitle('Product Category Revenue & Profitability Analysis',
             fontsize=18, fontweight='bold', y=1.03)

# Top 15 by revenue
top15 = cat_analysis.head(15)
bars = axes[0].barh(top15['product_category_name_english'].values[::-1],
                    top15['revenue'].values[::-1] / 1000,
                    color=C[0], alpha=0.85, edgecolor='white')
axes[0].set_title('Top 15 Categories by Revenue')
axes[0].set_xlabel('Revenue (R$ Thousands)')
for bar, val in zip(bars, top15['revenue'].values[::-1]):
    axes[0].text(val/1000 + 5, bar.get_y() + bar.get_height()/2,
                 f'R${val/1000:,.0f}K', va='center', fontsize=8, fontweight='bold')

# Scatter: Price vs Review (bubble = orders)
scatter = cat_analysis.head(20)
sizes = (scatter['orders'] / scatter['orders'].max()) * 500
axes[1].scatter(scatter['avg_price'], scatter['avg_review'],
                s=sizes, alpha=0.6, c=C[1], edgecolors='white')
axes[1].set_title('Price vs Customer Satisfaction (Bubble = Order Volume)')
axes[1].set_xlabel('Average Price (R$)'); axes[1].set_ylabel('Avg Review Score')
for _, row in scatter.head(8).iterrows():
    axes[1].annotate(row['product_category_name_english'][:15],
                     (row['avg_price'], row['avg_review']),
                     fontsize=7, alpha=0.8)

plt.tight_layout()
plt.savefig('../images/06_category_analysis.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 06_category_analysis.png")

# =================================================================
# CHART 7: SELLER PERFORMANCE SCORECARD
# =================================================================
print("[7/8] Seller Performance...")

seller_kpis = delivered.groupby('seller_id').agg(
    total_orders=('order_id', 'nunique'),
    total_revenue=('price', 'sum'),
    avg_review=('review_score', 'mean'),
    avg_delivery=('delivery_days', 'mean'),
    on_time_pct=('on_time', 'mean')
).reset_index()
seller_kpis = seller_kpis[seller_kpis['total_orders'] >= 10]
seller_kpis['on_time_pct'] *= 100

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
fig.suptitle('Seller Performance Scorecard — Quality vs Speed',
             fontsize=18, fontweight='bold', y=1.03)

# 7a. Review vs Delivery Speed
axes[0].scatter(seller_kpis['avg_delivery'], seller_kpis['avg_review'],
                alpha=0.4, s=30, c=C[0])
axes[0].axhline(4.0, color='green', linestyle='--', alpha=0.5, label='Good (4.0+)')
axes[0].axhline(3.0, color='red', linestyle='--', alpha=0.5, label='Poor (<3.0)')
axes[0].set_title('Avg Review Score vs Avg Delivery Time')
axes[0].set_xlabel('Avg Delivery Days'); axes[0].set_ylabel('Avg Review Score')
axes[0].legend()

# 7b. On-time % distribution
axes[1].hist(seller_kpis['on_time_pct'], bins=20, color=C[5], edgecolor='white', alpha=0.85)
axes[1].axvline(seller_kpis['on_time_pct'].median(), color=C[3], linestyle='--', linewidth=2,
                label=f"Median: {seller_kpis['on_time_pct'].median():.1f}%")
axes[1].set_title('Seller On-Time Delivery Rate Distribution')
axes[1].set_xlabel('On-Time Delivery %'); axes[1].set_ylabel('Number of Sellers')
axes[1].legend()

plt.tight_layout()
plt.savefig('../images/07_seller_performance.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 07_seller_performance.png")

# =================================================================
# CHART 8: GEOGRAPHIC MARKET PENETRATION
# =================================================================
print("[8/8] Geographic Analysis...")

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
fig.suptitle('Geographic Market Penetration & Revenue Distribution',
             fontsize=18, fontweight='bold', y=1.03)

state_analysis = delivered.groupby('customer_state').agg(
    orders=('order_id', 'nunique'),
    revenue=('price', 'sum'),
    avg_review=('review_score', 'mean')
).sort_values('revenue', ascending=False)

# Top 10 states by revenue
top10_states = state_analysis.head(10)
bars = axes[0].barh(top10_states.index[::-1], top10_states['revenue'].values[::-1] / 1000,
                    color=C[0], alpha=0.85, edgecolor='white')
axes[0].set_title('Top 10 States by Revenue')
axes[0].set_xlabel('Revenue (R$ Thousands)')
for bar, val in zip(bars, top10_states['revenue'].values[::-1]):
    axes[0].text(val/1000 + 10, bar.get_y() + bar.get_height()/2,
                 f'R${val/1000:,.0f}K', va='center', fontsize=9, fontweight='bold')

# Seller concentration — top states
seller_states = delivered.groupby('seller_state')['seller_id'].nunique().sort_values(ascending=False).head(10)
bars = axes[1].barh(seller_states.index[::-1], seller_states.values[::-1],
                    color=C[1], alpha=0.85, edgecolor='white')
axes[1].set_title('Top 10 Seller States (Unique Sellers)')
axes[1].set_xlabel('Number of Unique Sellers')

plt.tight_layout()
plt.savefig('../images/08_geographic_analysis.png', dpi=150, bbox_inches='tight')
plt.close()
print("[DONE] 08_geographic_analysis.png")

# =================================================================
# SUMMARY STATS
# =================================================================
print("\n" + "=" * 60)
print("EXECUTIVE SUMMARY - KEY METRICS")
print("=" * 60)
print(f"Total Orders: {orders['order_id'].nunique():,}")
print(f"Total Revenue: R${delivered['price'].sum():,.0f}")
print(f"Avg Order Value: R${delivered.groupby('order_id')['price'].sum().mean():,.2f}")
print(f"Unique Customers: {delivered['customer_unique_id'].nunique():,}")
print(f"Unique Sellers: {delivered['seller_id'].nunique():,}")
print(f"Unique Products: {delivered['product_id'].nunique():,}")
print(f"Median Delivery: {del_data['delivery_days'].median():.0f} days")
print(f"On-Time Rate: {del_data['on_time'].mean()*100:.1f}%")
print(f"Avg Review Score: {delivered['review_score'].mean():.2f}/5")
print(f"RFM Segments Created: {rfm['Segment'].nunique()}")
print("=" * 60)
print("\n[ALL COMPLETE] 8 production-grade charts generated!")
