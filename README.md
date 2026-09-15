## Live dashboard

[Open the interactive dashboard](https://varun-bhai.github.io/E-commerce-Delivery-Risk-and-KPI-Analysis./dashboard/)

# Promise at Risk

**An e-commerce operations analytics case study that identifies delivery failures most likely to damage customer trust and expose high-value orders.**

## Business question

Marketplace leadership needs to decide where to focus delivery improvements. A late order does not carry the same business risk as every other late order: a high-value late order, or one delivered by a seller with a repeat pattern of failure, deserves earlier attention.

This project answers:

1. What proportion of delivered orders arrive after the promised date?
2. How are late deliveries associated with customer review scores?
3. Which categories, seller cohorts, and customer states combine high order value with delivery risk?
4. What order value could be reached if operations prevented a chosen proportion of late deliveries?

## Why this is not a generic sales dashboard

The analytical grain is the **order promise**, not a sales transaction. The project ties order value, estimated and actual delivery dates, seller exposure, and customer reviews into an intervention queue. It also documents data-quality exceptions and explicitly separates an illustrative scenario from a financial-savings claim.

## Deliverables

| Asset | Purpose |
|---|---|
| `data/processed/promise_at_risk.db` | Reproducible SQLite analytics database |
| `sql/01_data_model.sql` | Order-level risk model and seller mart |
| `sql/02_analysis_queries.sql` | Portfolio-ready business queries |
| `dashboard/index.html` | Interactive executive dashboard; no package install needed |
| `data/processed/data_quality_report.json` | Automated data-quality checks |
| `docs/executive_memo.md` | Decision-focused findings and recommendations |
| `docs/data_dictionary.md` | Business definitions for the analytical model |

## Method

1. Ingest eight public Olist CSV tables into SQLite.
2. Aggregate order items and payments to the order grain.
3. Join customer geography, product category, seller, delivery, and review data.
4. Compute `delivery_delta_days = actual_delivery_date − estimated_delivery_date`.
5. Segment delivered orders:
   - **On track:** delivered at least three days before the promise.
   - **Watchlist:** delivered on time, but within two days of the promise.
   - **Late:** delivered after the promise.
   - **High-value late:** late and in the top order-value quartile.
6. Surface risks by seller, category, and customer state.

## Run it locally

Python 3 is the only requirement.

```bash
python3 scripts/download_data.py
python3 scripts/build_project.py
open dashboard/index.html
```

If the browser restricts local scripts, serve the repository directory instead:

```bash
python3 -m http.server 8000
```

Then open `http://localhost:8000/dashboard/`.

## Dataset and scope

The source is the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), containing marketplace orders from 2016–2018. `scripts/download_data.py` downloads the required source files from a public GitHub mirror. The raw files stay local and are deliberately excluded from version control.

This is an analytical case study, not a claim about Olist’s current operations. Currency values are displayed as BRL. The data has no margin, returns, retention outcome, or intervention-cost fields; the scenario therefore measures **order value reached**, not actual revenue or profit saved.

## Skills demonstrated

SQL data modelling · joins and aggregations · data-quality validation · KPI design · operational segmentation · dashboard design · business communication
