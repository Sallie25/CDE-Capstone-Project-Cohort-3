# CDEBite — dbt Data Lineage

## What is data lineage?

Data lineage shows where our data comes from, how we change it, and which tables use it. Think of it as a map that helps us follow the data from its source to the final report.

For example, if the total payment amount in a report is wrong, we can follow the map backwards to find the model or source where the problem started.

These diagrams were built from the project's dbt manifest (`target/manifest.json`) on 23 December 2026. The manifest is a file that dbt generates to describe the project and its dependencies.

A **dependency** means that one model needs data from another model or source.

An arrow from A to B means that B reads data from A. It does not mean that A and B have a foreign key, a one-to-many relationship, or that they must be joined.

## How the data moves

| Layer | What happens here |
|---|---|
| Raw sources | Original data from PostgreSQL, AWS S3 and Google Sheets, loaded into Snowflake. |
| Staging (`stg_`) | Clean column names, values and data types. |
| Intermediate (`int_`) | Keep the current records, combine data and apply business rules. |
| Facts (`fct_`) | Store business activities, such as orders, support tickets and app sessions. |
| Dimensions (`dim_`) | Describe people, places, campaigns and dates. |
| Reports (`mart_`) | Prepare summaries for business analysis. |
| Snapshots | Keep a history of changes to selected records. |

## Lineage diagrams

The full lineage is split into three images so that the model names and arrows are easier to read. Click an image to view it at full size.

### Diagram 1 — Orders and financial data

[![Order and financial lineage](CDEBITE_DBT_LINEAGE-1%20-%20Order%20processing.drawio.png)](CDEBITE_DBT_LINEAGE-1%20-%20Order%20processing.drawio.png)

This diagram shows how orders, order items, payments, refunds, restaurant commissions and courier costs come together in `fct_orders`.

For example, an order may have several items or payment attempts. The intermediate models summarize the related records before combining them in the final order fact table. This helps keep just one row for each order.

Support tickets are also kept separately in `fct_support_tickets`, with one row for each support ticket.

### Diagram 2 — Dimensions, history and order reports

[![Dimensions, history and order reports](CDEBITE_DBT_LINEAGE-2%20-%20Dimensions%20and%20reporting.drawio.png)](CDEBITE_DBT_LINEAGE-2%20-%20Dimensions%20and%20reporting.drawio.png)

This diagram shows how we create the user, courier, restaurant and campaign dimension tables. It also shows how we keep restaurant and commission history and build reports about restaurant and promotion performance.

Notice that `dim_date` is built from the dates in `fct_orders`, not the other way around.

### Diagram 3 — App sessions, GPS pings and metric dates

[![App sessions, GPS and metric dates](CDEBITE_DBT_LINEAGE-3%20-%20Events%20and%20metric%20dates.drawio.png)](CDEBITE_DBT_LINEAGE-3%20-%20Events%20and%20metric%20dates.drawio.png)

This diagram shows how app events become session records, and how driver GPS readings become a GPS fact table.

Both event fact models read from their staging and current-record models. The app session fact table feeds the marketing funnel report.

The `dim_metric_date` table is created separately. It gives the metric calculations a list of calendar dates, including dates that may have no activity.

### Editable diagram

[Download the editable Draw.io file](CDEBITE_DBT_LINEAGE.drawio) and open it in [diagrams.net](https://app.diagrams.net/) if you want to edit the diagrams. GitHub may display the XML (the code that stores the diagram) instead of the drawing when you open this file directly.

A few models appear on more than one diagram so that the arrows are easier to follow. They are the same models, not additional tables.

## Number of models

| Layer | Count |
|---|---:|
| Raw sources | 12 |
| Staging models | 12 |
| Intermediate models | 18 |
| Marts (facts, dimensions and reporting tables) | 13 |
| Snapshots | 2 |
| Total CDEBite models | 43 |
| Total CDEBite models and snapshots | 45 |

There are 55 different direct connections between the sources, models and snapshots. The 12 raw sources are inputs; they are not counted as dbt models. Models supplied by dbt packages such as Elementary are not included in these diagrams. Individual data tests and semantic metrics are also not drawn.

## 1. From raw data to current records

Each of the 12 raw datasets has its own staging model and a current-record intermediate model. The staging model cleans the data. The current-record model keeps the latest available version of each record, so repeated loads do not create multiple current versions of the same record.

| Source system | Raw dataset | Staging model | Current-record model |
|---|---|---|---|
| PostgreSQL | users | stg_users | int_users_current |
| PostgreSQL | restaurants | stg_restaurants | int_restaurants_current |
| PostgreSQL | couriers | stg_couriers | int_couriers_current |
| PostgreSQL | orders | stg_orders | int_orders_current |
| PostgreSQL | order_items | stg_order_items | int_order_items_current |
| PostgreSQL | payments | stg_payments | int_payments_current |
| Google Sheets | restaurant_commission_contracts | stg_restaurant_commission_contracts | int_restaurant_commission_contracts_current |
| Google Sheets | courier_shifts_incentives | stg_courier_shifts_incentives | int_courier_shifts_incentives_current |
| Google Sheets | support_refunds_disputes | stg_support_refunds_disputes | int_support_refunds_disputes_current |
| Google Sheets | marketing_campaigns_promos | stg_marketing_campaigns_promos | int_marketing_campaigns_promos_current |
| AWS S3 | app_events | stg_app_events | int_app_events_current |
| AWS S3 | driver_gps_pings | stg_driver_gps_pings | int_driver_gps_pings_current |

## 2. Preparing data for business calculations

After cleaning the data and choosing the current records, these six models prepare information needed by the fact tables.

| Model | Models it reads from | Purpose |
|---|---|---|
| int_order_items_summary | int_order_items_current | Combine item totals and counts for each order |
| int_order_payments | int_payments_current | Combine payment information for each order |
| int_support_refunds_enriched | int_support_refunds_disputes_current, int_orders_current | Connect support tickets to their matching orders |
| int_order_refunds | int_support_refunds_enriched | Combine refund information for each order |
| int_order_commissions | int_orders_current, int_restaurant_commission_contracts_current | Calculate restaurant commissions for orders |
| int_order_courier_costs | int_orders_current, int_courier_shifts_incentives_current | Estimate the cost of paying couriers for orders |

## 3. Facts, dimensions and reports

The tables below show what each final model reads and what one row means. What one row represents is called the **grain** of the table. For example, one row per order means that an order appears only once in the order fact table, even if it contains several food items.

| Model | Models it reads from | What it represents |
|---|---|---|
| fct_orders | int_orders_current, int_order_items_summary, int_order_payments, int_order_refunds, int_order_commissions, int_order_courier_costs | One row per order |
| fct_support_tickets | int_support_refunds_enriched | One row per support ticket |
| fct_driver_gps_pings | stg_driver_gps_pings, int_driver_gps_pings_current | One row for each unique GPS reading |
| fct_app_sessions | stg_app_events, int_app_events_current | One row for each app session (a customer's visit to the app) |
| dim_users | int_users_current | One row per user |
| dim_restaurants | int_restaurants_current | One row per restaurant |
| dim_couriers | int_couriers_current | One row per courier |
| dim_campaigns | int_marketing_campaigns_promos_current | One row for each campaign/promo identifier |
| dim_date | fct_orders | Dates found in the orders |
| dim_metric_date | None | Calendar dates generated separately for metric calculations |
| mart_daily_restaurant_performance | fct_orders, dim_restaurants | One row for each restaurant and order date |
| mart_marketing_funnel | fct_app_sessions | One row for each session date |
| mart_promo_performance | fct_orders | One row for each promo code |

## 4. Historical records

| Snapshot | Model it reads from | Purpose |
|---|---|---|
| restaurant_snapshot | int_restaurants_current | Keep old restaurant details when they change |
| restaurant_commission_snapshot | int_restaurant_commission_contracts_current | Keep old commission contract details when they change |

These are examples of **Slowly Changing Dimension Type 2 (SCD2)**. This means that when a tracked value changes, dbt keeps the old version and adds a new version instead of simply replacing the old value. For example, if a restaurant commission rate changes from 15% to 20%, we can keep both versions and see when each was valid. This example is for explanation, not an actual measured commission rate.

## 5. Semantic metrics

The **semantic layer** defines how business numbers, such as total orders and app conversion rates, should be calculated consistently. Our project defines 15 metrics across two semantic models:

- Order metrics use `fct_orders`.
- App funnel metrics use `fct_app_sessions`.

The `dim_metric_date` table is the **time spine**: a list of calendar dates used for calculating metrics over time.

The diagrams show only model and snapshot dependencies from the supplied manifest listing. The date connections used by the semantic layer are not direct SQL dependencies, so they are not drawn as arrows.

## 6. How to check the lineage yourself

Open a terminal in the main project folder. Run the commands below to check the manifest and print the models that each model or snapshot depends on:

```bash
cd dbt/cdebite
ls -lh target/manifest.json
uv run python - <<'PY'
import json
from pathlib import Path

manifest = json.loads(Path("target/manifest.json").read_text())

for node in manifest["nodes"].values():
    if node["package_name"] != "cdebite":
        continue
    if node["resource_type"] not in ("model", "snapshot"):
        continue
    print(f"\n{node['name']}")
    for parent in node.get("depends_on", {}).get("nodes", []):
        print(f"  <- {parent}")
PY
```

To see the interactive lineage graph, use the following commands with your existing dbt settings and authorized Snowflake connection:

```bash
uv run dbt docs generate --profiles-dir .
uv run dbt docs serve --profiles-dir .
```

Open the address shown in the terminal to view the dbt documentation. Select a model and follow its arrows back to the tables it reads.

The Python command above only reads the manifest already saved on your computer. It does not rebuild the models. Generating dbt documentation may connect to Snowflake.
