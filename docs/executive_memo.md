# Executive memo: Promise at Risk

## Decision requested

Prioritize delivery improvements where a late delivery combines high order value and a meaningful decline in customer satisfaction. Start with the seller/category pairs that appear at the top of the dashboard’s exposure queue, then validate the operational cause before acting.

## Headline findings

- Of **96,470** valid delivered orders, **8.1%** arrived after the promised date.
- Delivered order value totals **BRL 15.42M**; **BRL 1.35M** is attached to late orders. This is exposure, not confirmed revenue loss.
- Customer reviews fall sharply as promise performance worsens: **4.30/5** for on-track orders, **2.61/5** for late orders, and **2.44/5** for high-value late orders.
- The largest anonymized seller exposure in the data is **Seller 001** (BRL 29.5K of late-order value across 1,132 orders); **Seller 004** follows at BRL 26.9K and has a lower average review score (3.83/5).
- Some smaller categories have materially worse late rates than the portfolio average: `audio` (12.7%) and `home_confort` (10.3%) are useful diagnostic starting points. Volume and cost-to-fix should be checked before prioritizing them over higher-value categories.

## What the model measures

At the order level, the model compares the actual customer delivery date with the promised delivery date. It labels an order as late only when the actual date is after the promise date. High-value late orders are the late orders in the top quartile of order value.

This avoids a common dashboard mistake: ranking sellers only by the number of late orders, without considering the value and customer experience tied to those orders.

## How to use the dashboard

1. Review the executive KPIs for the baseline volume, late-delivery rate, and exposed order value.
2. Compare customer review scores across the risk segments. A material gap between on-track and late orders signals an experience risk worth investigating.
3. Use category and seller tables to identify where exposure is concentrated.
4. Adjust the scenario slider to size the amount of late-order value operations could reach at different prevention rates.

## Recommended actions

1. **Investigate high-value late orders first.** Use the seller exposure queue as the starting point; diagnose carrier hand-off, inventory, and packaging constraints before applying penalties.
2. **Create an early-warning queue.** Orders within two days of their promised delivery date are watchlist orders. Alert operations before the promise is broken, rather than waiting for a poor review.
3. **Measure outcome, not only activity.** Track late-delivery rate, high-value late-order value, and review score after each intervention by seller/category cohort. A 10% prevention scenario reaches approximately **782 late orders** and **BRL 135.1K** of late-order value.

## Limitations

- The dataset does not show profitability, cancellations caused by delay, or customer lifetime value. Exposed value is therefore not a financial-loss estimate.
- This is historical delivery analysis. A real predictive watchlist would require data known *before* delivery—carrier scans, inventory availability, route distance, and service-level commitments.
- Eight delivered orders have no actual delivery timestamp; they are classified as a data-quality exception and do not enter the late-rate calculation.
