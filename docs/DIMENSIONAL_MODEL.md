# CDEBite — Dimensional model

[View the facts and dimensions diagram](CDEBITE_DIMENSIONA L_MODEL-01%20-%20Facts%20and%20dimensions.drawio.png)

![CDEBite dimensional model](CDEBITE_DIMENSIONAL_MODEL-01%20-%20Facts%20and%20dimensions.drawio.png)

The diagram shows the final facts and dimensions in the Snowflake MARTS schema. The blue boxes are dimensions, and the orange boxes are facts. The lines show columns that can be used to match records, not foreign keys enforced by Snowflake.

The original [editable Draw.io file](CDEBITE_DIMENSIONAL_MODEL.drawio) contains two pages: facts and dimensions, and reporting marts and business metrics.

## What is dimensional modeling?

Dimensional modeling is a way of organising data in a warehouse so people can easily answer business questions.

- A **fact table** records something that happened, such as an order, GPS ping or app session.
- A **dimension table** gives more information about a fact, such as the customer, restaurant or date connected to an order.
- The **grain** of a table tells us what one row represents. For example, the grain of the orders fact is one row per order.

The orders fact is connected to several dimensions, forming a star-like structure. The warehouse also has separate fact tables for GPS pings, support tickets and app sessions because they record different activities. This is called a multi-fact dimensional model.

## Facts

| Table | What one row represents (grain) | Unique, non-null key tested by dbt | Recorded rows |
|---|---|---|---:|
| fct_orders | One order | order_id | 15,500 |
| fct_app_sessions | One visit to the app | session_id | 15,500 |
| fct_driver_gps_pings | One unique GPS ping | ping_id | 79,241 |
| fct_support_tickets | One support ticket | ticket_id | 662 |

The orders fact brings together information about an order, including its items, payments, refunds, restaurant commission and estimated courier costs.

For example, if an order has five food items and two payment attempts, the final orders fact must still contain just one row for that order. I summarised the related records by order ID before joining them to the order table so the same order is not counted several times.

GPS pings and app sessions use incremental dbt models. This means the models can add new records or update existing ones without rebuilding everything on each run. The orders and support tickets facts are built as table models.

The row counts above were recorded during validation and can change when the source data changes.

## Dimensions

| Table | What one row represents | Key | What it tells us |
|---|---|---|---|
| dim_users | One user | user_id | Information about customers, such as city and account status. |
| dim_restaurants | One restaurant | restaurant_id | Information about restaurants, such as cuisine and city. |
| dim_couriers | One courier | courier_id | Information about couriers, such as city and vehicle type. |
| dim_date | One date found in the orders data | date_day | Helps group orders by day, month or year. |
| dim_campaigns | One campaign or promo record | campaign_promo_id | Describes promotional offers and their rules. |
| dim_metric_date | One calendar date in the metric date list | date_day | Helps MetricFlow calculate and group metrics by date. |

The key columns identify rows at the stated grain. The supplied dbt test definitions check the unique, non-null keys in the five ordinary dimensions. The metric date list is generated separately.

### Why there are two date dimensions

- `dim_date` is created using the dates found in the orders fact.
- `dim_metric_date` is a separate calendar list, also called a time spine, used by the semantic layer for date-based metric queries.

They serve different purposes; the metric date list supports date-based queries for both orders and app sessions.

## How the tables connect

| Fact table | Related table | Column used to match records | How the relationship works |
|---|---|---|---|
| fct_orders | dim_users | user_id | One user can have many orders. |
| fct_orders | dim_restaurants | restaurant_id | One restaurant can have many orders. |
| fct_orders | dim_couriers | courier_id | One courier can have many orders. An order may have no courier assigned. |
| fct_orders | dim_date | order_date = date_day | One date can have many orders. |
| fct_driver_gps_pings | dim_couriers | courier_id | One courier can have many GPS pings. |
| fct_driver_gps_pings | fct_orders | order_id | One order can have many GPS pings. |
| fct_support_tickets | fct_orders | order_id | One order can have many support tickets. Some tickets may not match any order. |
| fct_orders | dim_campaigns | promo_code | A promo code may match more than one campaign record. Check the dates and business rules first. |

The date list in `dim_metric_date` also supports metric queries based on `fct_orders.order_date` and `fct_app_sessions.session_date`.

These relationships describe how the tables can be matched for analysis. They are not database-enforced foreign keys in Snowflake. The supplied dbt tests check the uniqueness of the keys, but do not prove that every matching relationship has a valid record for every row.

### Why app sessions are not connected directly to users or orders

The `fct_app_sessions` table does not contain `user_id`, `restaurant_id` or `order_id`.

I have not drawn direct relationships from that fact to those dimensions or the orders fact. App sessions have their own date (`session_date`) and can be analysed by time using the semantic layer.

### Why the grain matters when joining tables

Suppose one order costs 50 and has three GPS pings. If we join that order directly to the three pings and then sum the order amount, the amount may appear three times. The total would incorrectly become 150.

To avoid this, summarise GPS or support records to one row per order before joining them when calculating order totals. Keep the detailed facts separate when analysing individual pings or tickets.

Support tickets that have no matching order are kept and marked as unmatched. Promo codes are also not proven to be unique in the campaign dimension, so use campaign dates and other relevant business rules before joining.

## Reporting marts

Reporting marts are tables that already contain data prepared for a particular type of business report. They make it easier to answer questions without writing the same calculations over and over again.

| Model | What one row represents | Key checked by dbt | Which tables it reads from |
|---|---|---|---|
| mart_daily_restaurant_performance | One restaurant on one order date | order_date + restaurant_id | fct_orders, dim_restaurants |
| mart_marketing_funnel | One session date | session_date | fct_app_sessions |
| mart_promo_performance | One promo code | promo_code | fct_orders |

The daily restaurant performance model uses a left join to the restaurant dimension. This keeps the order records even if the restaurant information cannot be found. The other two reporting models read their own fact tables.

The daily restaurant performance mart uses a combined-column uniqueness test. This means the combination of order date and restaurant ID must be unique. Neither column needs to be unique by itself, because one date can have many restaurants and a restaurant can appear on many dates.

## Semantic layer

The semantic layer is where I define how business metrics should be calculated, so people can use the same definition when answering business questions.

MetricFlow uses the metric definitions in the orders and app sessions facts:

- **Orders fact:** 11 metrics, including order counts, cancellation and delivery completion rates, successful EUR payments, average delivered order value, average delivery time, estimated contribution and contribution coverage.
- **App sessions fact:** 4 metrics, including total app sessions, app-open sessions, converted sessions and app conversion rate.

The metric date list helps group these metrics by date.

The estimated contribution is available only for orders where the required cost information could be matched. It is not the total profit or loss of the company.

## Scope

I based the diagrams on the actual Snowflake column inspection, dbt model descriptions, dbt test YAML files and model reference output supplied on 23 December 2026.

This document describes how the analytical tables are organised and how they can be matched. It does not show every step used to create each model. For that, see [dbt lineage](DBT_LINEAGE.md).

See the [data dictionary](DATA_DICTIONARY.md) for a guide to the columns, data types and table grain.
