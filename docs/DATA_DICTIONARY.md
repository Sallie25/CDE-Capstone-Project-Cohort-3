# CDEBite — Data Dictionary

- **Platform:** CDEBite Food Delivery Unified Data Platform
- **Warehouse:** Snowflake / CDEBITE_DB
- **Metadata captured:** 23 December 2026

## What is a data dictionary?

A data dictionary is a guide to the data in our database. It tells us what each table or view contains, what each row represents, and what each column means. It helps developers and analysts understand which data to use when answering a business question.

This dictionary covers all 12 raw sources, 43 CDEBite dbt models and 2 snapshots. Internal Elementary tables and the CONTROL schema are not included because they are used for pipeline management and monitoring rather than business analysis.

## How to use this document

Each table has a name, a short explanation, its grain, its key and a list of columns.

- **Schema:** A named group of tables or views in Snowflake, such as RAW or MARTS.
- **Grain:** What one row represents. For example, FCT_ORDERS has one row for each order, even when the order contains several food items.
- **Source identifier:** The ID that identifies a record in its original data source. The same ID can appear more than once in RAW or STAGING when different versions of that record were loaded.
- **Intended grain key:** The column (or combination of columns) that should identify one row in a model. This does not mean that Snowflake enforces a primary key on that table.
- **Type:** The kind of data a column stores. The actual Snowflake data types, text lengths and number precision/scale from the metadata export are unchanged.
- **Nullable:** Whether Snowflake allows a column to contain NULL (a missing value). YES does not mean the column actually contains NULL, or that a dbt not-null test allows missing values. The export lists 828 nullable and 3 non-nullable column entries.
- **Role:** Shows how the column is used. A dash means no special role was listed.

### Understanding the data types

| Type | Meaning |
|---|---|
| TEXT(n) | Text, with a maximum length of n characters. |
| NUMBER(p,s) | A number with up to p total digits and s digits after the decimal point. For example, NUMBER(10,2) allows up to 10 digits, including 2 decimal places. |
| BOOLEAN | A true or false value. |
| DATE | A calendar date. |
| TIMESTAMP_LTZ | A date and time shown using the Snowflake session's time zone. |
| TIMESTAMP_NTZ | A date and time without time zone information. |
| FLOAT | A number that may contain decimal places, stored approximately. |

### Understanding the roles

| Role | Meaning |
|---|---|
| Source ID (not unique across versions) | The original record's ID. It can repeat when more than one version is stored. |
| Grain key | The field used to identify a row at the intended grain of a model. |
| Logical match | A field used to match related data, such as ORDER_ID. It is not proof of a direct dbt join or an enforced foreign key. |
| Logical match (not unique) | A matching field that can repeat, such as PROMO_CODE. Check campaign dates and other applicable rules before matching promotions. |
| Load / audit | Information about where the data came from or when it was loaded, used to track and check the data. |
| Business ID | The original ID of a business record, which can appear in more than one historical version. |
| Snapshot metadata | Fields dbt adds to track a record's history, including when each version was valid. |

### Important notes about the dictionary

The Snowflake export did not contain column comments. The descriptions here are based on the known data sources, project design, model names and metric definitions. Check the actual dbt SQL for exact calculation formulas, time zone rules and unusual cases before treating these explanations as formal data rules.

This dictionary contains column names and descriptions, not real customers' names, emails, phone numbers, payment references or coordinates. Access to sensitive fields must be restricted.

## Coverage

| Schema | Objects | Columns |
|---|---:|---:|
| [RAW](#raw) | 12 | 186 |
| [STAGING](#staging) | 12 | 200 |
| [INTERMEDIATE](#intermediate) | 18 | 255 |
| [SNAPSHOTS](#snapshots) | 2 | 42 |
| [MARTS](#marts) | 13 | 148 |
| **Total** | **57** | **831** |

## Business keys and data quality rules

- The PostgreSQL primary keys (PKs) were verified: users.user_id, couriers.courier_id, restaurants.restaurant_id, orders.order_id, order_items.order_item_id and payments.payment_id. The users.email column also has a unique constraint, meaning the same email cannot be used by two records under that rule.
- PostgreSQL enforces foreign keys from orders to users, restaurants and couriers, and from order items and payments to orders. A foreign key connects a record to an existing record in another table. An order may have no courier assigned yet.
- IDs from S3 and Google Sheets are used to match related data. They are not foreign keys enforced by PostgreSQL.
- Raw tables can keep several versions of a record. The current-record intermediate models choose the current version. For example, the raw GPS table contains 80,073 rows, while the GPS fact table contains 79,241 different pings. That is 832 extra raw versions.
- We keep support tickets even when their order cannot be found. The validation found 220 unmatched tickets. These tickets are marked as unmatched and must not be counted as refunds for matched orders.
- Use ORDER_ID when summarizing orders. An order can have several items, payment attempts, GPS readings or support tickets. Summarize those details by order before joining them to the order fact table, or the same order amount could be counted several times.
- DIM_DATE uses dates found in orders. DIM_METRIC_DATE is a separately generated list of calendar dates (a time spine). It can be used to line up dates with FCT_ORDERS.ORDER_DATE and FCT_APP_SESSIONS.SESSION_DATE when calculating metrics.
- Snapshots keep old versions of restaurant details and commission contracts. DBT_SCD_ID identifies an intended historical version. Use the original business ID and the dates when each version was valid to find the right record in history.
- Do not add different currencies together as if they were all the same. The successful EUR payment metric includes only orders with one payment currency, EUR.
- The estimated contribution is the amount calculated for orders with enough matching data, before possible peak-hour courier bonuses. It is not actual net profit. Always report the share of delivered orders that have a contribution estimate (contribution coverage), alongside the estimate.

## Semantic layer: 15 business metrics

The semantic layer gives the business one consistent way to calculate its important numbers. These 15 metric definitions come from the supplied YAML configuration. The two semantic models use FCT_ORDERS and FCT_APP_SESSIONS. Rates are fractions unless they are shown as percentages. For example, 0.25 is 25%.

| Metric | Definition |
|---|---|
| total_orders | Count of order IDs. |
| delivered_orders | Number of orders marked as delivered. |
| cancelled_orders | Number of orders marked as cancelled. |
| successful_payments_eur | Sum of successful_payment_amount where currency = EUR and currency_count = 1. |
| average_delivered_order_value | Average total_amount for delivered orders. |
| average_delivery_minutes | Average total_delivery_minutes for delivered orders. |
| estimated_matched_contribution | Sum of estimated_contribution_before_peak_bonus. |
| orders_with_contribution | Number of orders with a value for estimated_contribution_before_peak_bonus (not NULL). |
| cancellation_rate | cancelled_orders / total_orders. |
| delivery_completion_rate | delivered_orders / total_orders. |
| contribution_coverage | orders_with_contribution / delivered_orders. |
| total_app_sessions | Count of session IDs. |
| app_open_sessions | Number of sessions marked opened_app. |
| converted_sessions | Number of sessions marked completed_funnel. |
| app_conversion_rate | converted_sessions / app_open_sessions. |

Read the [dbt lineage document](DBT_LINEAGE.md) to see which models read from which tables. For the actual calculation logic and tests, see the SQL and YAML files in `dbt/cdebite/models/` and `dbt/cdebite/snapshots/`.

## Table inventory and columns

The sections below follow the actual Snowflake schemas. Use the links in the coverage table above to go directly to a layer.

## RAW

The original source records loaded into Snowflake. Data can contain repeated versions and values that still need cleaning.

### RAW.APP_EVENTS

App actions recorded during customer sessions. Source: AWS S3.

**Grain:** One row loaded from the source for an app event. The same ID may appear in more than one version.

**Source identifier:** `EVENT_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `APP_VERSION` | `TEXT(16777216)` | YES | — | Version of the app. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 3 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Location (object key) of the original file in S3. |
| 4 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | When the original S3 file was last changed. |
| 5 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 6 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 7 | `EVENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of an app event. The same ID may appear in more than one version. |
| 8 | `SESSION_ID` | `TEXT(16777216)` | YES | — | ID of a user's app session. |
| 9 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 10 | `DAY` | `NUMBER(38,0)` | YES | — | Day used in the source file's partition (folder grouping). |
| 11 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 12 | `EVENT_PROPERTIES` | `TEXT(16777216)` | YES | — | Additional details about the app event. |
| 13 | `YEAR` | `NUMBER(38,0)` | YES | — | Year used in the source file's partition (folder grouping). |
| 14 | `MONTH` | `NUMBER(38,0)` | YES | — | Month used in the source file's partition (folder grouping). |
| 15 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 16 | `DEVICE_PLATFORM` | `TEXT(16777216)` | YES | — | Device operating platform used to access the app. |
| 17 | `EVENT_NAME` | `TEXT(16777216)` | YES | — | Name or type of action recorded in the app. |
| 18 | `EVENT_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the app action occurred. |
| 19 | `INGESTED_AT` | `TIMESTAMP_LTZ` | YES | — | When the source system received the app event. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.COURIERS

Courier account and vehicle details. Source: PostgreSQL.

**Grain:** One row loaded from the source for a courier. The same ID may appear in more than one version.

**Source identifier:** `COURIER_ID`
**Columns:** 11

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the delivery courier. The same ID may appear in more than one version. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.COURIER_SHIFTS_INCENTIVES

Shift schedules, hourly pay and potential bonuses. Source: Google Sheets.

**Grain:** One row loaded from the source for a courier shift. The same ID may appear in more than one version.

**Source identifier:** `SHIFT_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SHIFT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the courier work shift. The same ID may appear in more than one version. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 3 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 4 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 5 | `SHIFT_START_TS` | `TEXT(16777216)` | YES | — | Start time of the courier's work shift. |
| 6 | `SHIFT_END_TS` | `TEXT(16777216)` | YES | — | End time of the courier's work shift. |
| 7 | `BASE_HOURLY_RATE` | `TEXT(16777216)` | YES | — | Basic hourly pay for the courier. |
| 8 | `PEAK_BONUS_PER_ORDER` | `TEXT(16777216)` | YES | — | Extra pay for each order that qualifies during a busy period. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.DRIVER_GPS_PINGS

Courier locations and movement readings. Source: AWS S3.

**Grain:** One row loaded from the source for a GPS reading. The same ID may appear in more than one version.

**Source identifier:** `PING_ID`
**Columns:** 22

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 2 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 3 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 4 | `YEAR` | `NUMBER(38,0)` | YES | — | Year used in the source file's partition (folder grouping). |
| 5 | `MONTH` | `NUMBER(38,0)` | YES | — | Month used in the source file's partition (folder grouping). |
| 6 | `DAY` | `NUMBER(38,0)` | YES | — | Day used in the source file's partition (folder grouping). |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 8 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Location (object key) of the original file in S3. |
| 9 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | When the original S3 file was last changed. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | What the courier was doing when the GPS reading was recorded. |
| 12 | `LATITUDE` | `FLOAT` | YES | — | Latitude: north or south location in decimal degrees. Sensitive location data. |
| 13 | `LONGITUDE` | `FLOAT` | YES | — | Longitude: east or west location in decimal degrees. Sensitive location data. |
| 14 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 15 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 16 | `PING_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the GPS location reading. The same ID may appear in more than one version. |
| 17 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 18 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 19 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 20 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 21 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 22 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.MARKETING_CAMPAIGNS_PROMOS

Promotion rules, discount values and dates. Source: Google Sheets.

**Grain:** One row loaded from the source for a campaign or promotion record. The same ID may appear in more than one version.

**Source identifier:** `CAMPAIGN_PROMO_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the marketing campaign or promotion record. The same ID may appear in more than one version. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `TEXT(16777216)` | YES | — | Size of the discount. DISCOUNT_TYPE tells us whether it is a percentage or a fixed amount. |
| 6 | `MIN_ORDER_SUBTOTAL` | `TEXT(16777216)` | YES | — | Lowest order subtotal allowed to qualify for the offer. |
| 7 | `START_DATE` | `TEXT(16777216)` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `TEXT(16777216)` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |
| 10 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 11 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 12 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 13 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 14 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.ORDERS

Customer orders, amounts and delivery milestones. Source: PostgreSQL.

**Grain:** One row loaded from the source for an order. The same ID may appear in more than one version.

**Source identifier:** `ORDER_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the order. The same ID may appear in more than one version. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 4 | `DELIVERY_LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude of the order's delivery location (sensitive location data). |
| 5 | `DELIVERY_LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude of the order's delivery location (sensitive location data). |
| 6 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 7 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 8 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 9 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Cost of the order before the separately recorded delivery fee and discount. |
| 10 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 11 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 12 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 13 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 14 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | When the restaurant started preparing the order. |
| 15 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 16 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 17 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | When the order was cancelled, if applicable. |
| 18 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.ORDER_ITEMS

Food and drink items purchased in each order. Source: PostgreSQL.

**Grain:** One row loaded from the source for an order item line. The same ID may appear in more than one version.

**Source identifier:** `ORDER_ITEM_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `UNIT_PRICE` | `NUMBER(10,2)` | YES | — | Price of one unit of the item. |
| 2 | `LINE_TOTAL` | `NUMBER(10,2)` | YES | — | Total amount recorded for this item line. |
| 3 | `ORDER_ITEM_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of an individual order line. The same ID may appear in more than one version. |
| 4 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 5 | `ITEM_NAME` | `TEXT(16777216)` | YES | — | Name of the food or drink item. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 8 | `ITEM_CATEGORY` | `TEXT(16777216)` | YES | — | Category of the item. |
| 9 | `QUANTITY` | `NUMBER(38,0)` | YES | — | Number of units ordered for this item line. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.PAYMENTS

Payment attempts and their outcomes. Source: PostgreSQL.

**Grain:** One row loaded from the source for a payment attempt. The same ID may appear in more than one version.

**Source identifier:** `PAYMENT_ID`
**Columns:** 15

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PROVIDER_TXN_REF` | `TEXT(16777216)` | YES | — | Payment provider's transaction reference (restricted data). |
| 2 | `ATTEMPT_NUMBER` | `NUMBER(38,0)` | YES | — | Number showing which payment attempt this was. |
| 3 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 4 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 5 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 6 | `PAYMENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the payment record. The same ID may appear in more than one version. |
| 7 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 8 | `PAYMENT_METHOD` | `TEXT(16777216)` | YES | — | Method used for the payment. |
| 9 | `PAYMENT_STATUS` | `TEXT(16777216)` | YES | — | Current payment attempt status, such as success or failure. |
| 10 | `AMOUNT` | `NUMBER(10,2)` | YES | — | Amount recorded for this payment attempt. |
| 11 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code for the payment or order payment summary. |
| 12 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 13 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 14 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 15 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.RESTAURANTS

Restaurant profile and operating details. Source: PostgreSQL.

**Grain:** One row loaded from the source for a restaurant. The same ID may appear in more than one version.

**Source identifier:** `RESTAURANT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the restaurant. The same ID may appear in more than one version. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude: north or south location in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude: east or west location in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.RESTAURANT_COMMISSION_CONTRACTS

Commission rates, fees and contract dates. Source: Google Sheets.

**Grain:** One row loaded from the source for a commission contract. The same ID may appear in more than one version.

**Source identifier:** `CONTRACT_ID`
**Columns:** 12

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the restaurant commission contract. The same ID may appear in more than one version. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `TEXT(16777216)` | YES | — | Commission percentage agreed in the contract. |
| 5 | `ONBOARDING_FEE` | `TEXT(16777216)` | YES | — | Fee for joining the platform, as stated in the contract. |
| 6 | `EFFECTIVE_FROM` | `TEXT(16777216)` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `TEXT(16777216)` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 9 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 10 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 11 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 12 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.SUPPORT_REFUNDS_DISPUTES

Support cases, refund amounts and statuses. Source: Google Sheets.

**Grain:** One row loaded from the source for a support ticket. The same ID may appear in more than one version.

**Source identifier:** `TICKET_ID`
**Columns:** 11

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the support ticket. The same ID may appear in more than one version. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `TEXT(16777216)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TEXT(16777216)` | YES | — | When the record was first created in the original system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### RAW.USERS

Customer account details. Source: PostgreSQL.

**Grain:** One row loaded from the source for a customer account. The same ID may appear in more than one version.

**Source identifier:** `USER_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the customer account. The same ID may appear in more than one version. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `EMAIL` | `TEXT(16777216)` | YES | — | Customer email address (personal data). |
| 4 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 5 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 6 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 7 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |
| 8 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |


## STAGING

Models that clean the data and put it into a consistent format. There may still be multiple versions of the same source record.

### STAGING.STG_APP_EVENTS

Cleans and standardizes app events.

**Grain:** One cleaned source row for an app event. The same ID may appear in more than one version.

**Source identifier:** `EVENT_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `EVENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of an app event. The same ID may appear in more than one version. |
| 2 | `SESSION_ID` | `TEXT(16777216)` | YES | — | ID of a user's app session. |
| 3 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 4 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 5 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 6 | `EVENT_NAME` | `TEXT(16777216)` | YES | — | Name or type of action recorded in the app. |
| 7 | `EVENT_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the app action occurred. |
| 8 | `INGESTED_AT` | `TIMESTAMP_LTZ` | YES | — | When the source system received the app event. |
| 9 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 10 | `DEVICE_PLATFORM` | `TEXT(16777216)` | YES | — | Device operating platform used to access the app. |
| 11 | `APP_VERSION` | `TEXT(16777216)` | YES | — | Version of the app. |
| 12 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 13 | `EVENT_PROPERTIES` | `TEXT(16777216)` | YES | — | Additional details about the app event. |
| 14 | `YEAR` | `NUMBER(38,0)` | YES | — | Year used in the source file's partition (folder grouping). |
| 15 | `MONTH` | `NUMBER(38,0)` | YES | — | Month used in the source file's partition (folder grouping). |
| 16 | `DAY` | `NUMBER(38,0)` | YES | — | Day used in the source file's partition (folder grouping). |
| 17 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Location (object key) of the original file in S3. |
| 18 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | When the original S3 file was last changed. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_COURIERS

Cleans and standardizes couriers.

**Grain:** One cleaned source row for a courier. The same ID may appear in more than one version.

**Source identifier:** `COURIER_ID`
**Columns:** 11

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the delivery courier. The same ID may appear in more than one version. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_COURIER_SHIFTS_INCENTIVES

Cleans and standardizes courier shifts and incentives.

**Grain:** One cleaned source row for a courier shift. The same ID may appear in more than one version.

**Source identifier:** `SHIFT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SHIFT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the courier work shift. The same ID may appear in more than one version. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 3 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 4 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 5 | `SHIFT_START_TS` | `TIMESTAMP_NTZ` | YES | — | Start time of the courier's work shift. |
| 6 | `SHIFT_END_TS` | `TIMESTAMP_NTZ` | YES | — | End time of the courier's work shift. |
| 7 | `BASE_HOURLY_RATE` | `NUMBER(18,4)` | YES | — | Basic hourly pay for the courier. |
| 8 | `PEAK_BONUS_PER_ORDER` | `NUMBER(18,4)` | YES | — | Extra pay for each order that qualifies during a busy period. |
| 9 | `SHIFT_START_TS_RAW` | `TEXT(16777216)` | YES | — | Original value of SHIFT_START_TS before conversion. Kept to help find format or data problems. |
| 10 | `SHIFT_END_TS_RAW` | `TEXT(16777216)` | YES | — | Original value of SHIFT_END_TS before conversion. Kept to help find format or data problems. |
| 11 | `BASE_HOURLY_RATE_RAW` | `TEXT(16777216)` | YES | — | Original value of BASE_HOURLY_RATE before conversion. Kept to help find format or data problems. |
| 12 | `PEAK_BONUS_PER_ORDER_RAW` | `TEXT(16777216)` | YES | — | Original value of PEAK_BONUS_PER_ORDER before conversion. Kept to help find format or data problems. |
| 13 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 14 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 15 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 16 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 17 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_DRIVER_GPS_PINGS

Cleans and standardizes driver GPS readings.

**Grain:** One cleaned source row for a GPS reading. The same ID may appear in more than one version.

**Source identifier:** `PING_ID`
**Columns:** 22

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PING_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the GPS location reading. The same ID may appear in more than one version. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 3 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 4 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 5 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 6 | `LATITUDE` | `FLOAT` | YES | — | Latitude: north or south location in decimal degrees. Sensitive location data. |
| 7 | `LONGITUDE` | `FLOAT` | YES | — | Longitude: east or west location in decimal degrees. Sensitive location data. |
| 8 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 9 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | What the courier was doing when the GPS reading was recorded. |
| 12 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 13 | `YEAR` | `NUMBER(38,0)` | YES | — | Year used in the source file's partition (folder grouping). |
| 14 | `MONTH` | `NUMBER(38,0)` | YES | — | Month used in the source file's partition (folder grouping). |
| 15 | `DAY` | `NUMBER(38,0)` | YES | — | Day used in the source file's partition (folder grouping). |
| 16 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Location (object key) of the original file in S3. |
| 17 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | When the original S3 file was last changed. |
| 18 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 19 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 20 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 21 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 22 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_MARKETING_CAMPAIGNS_PROMOS

Cleans and standardizes marketing campaigns and promotions.

**Grain:** One cleaned source row for a campaign or promotion record. The same ID may appear in more than one version.

**Source identifier:** `CAMPAIGN_PROMO_ID`
**Columns:** 18

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the marketing campaign or promotion record. The same ID may appear in more than one version. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `NUMBER(18,4)` | YES | — | Size of the discount. DISCOUNT_TYPE tells us whether it is a percentage or a fixed amount. |
| 6 | `MIN_ORDER_SUBTOTAL` | `NUMBER(18,4)` | YES | — | Lowest order subtotal allowed to qualify for the offer. |
| 7 | `START_DATE` | `DATE` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `DATE` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |
| 10 | `DISCOUNT_VALUE_RAW` | `TEXT(16777216)` | YES | — | Original value of DISCOUNT_VALUE before conversion. Kept to help find format or data problems. |
| 11 | `MIN_ORDER_SUBTOTAL_RAW` | `TEXT(16777216)` | YES | — | Original value of MIN_ORDER_SUBTOTAL before conversion. Kept to help find format or data problems. |
| 12 | `START_DATE_RAW` | `TEXT(16777216)` | YES | — | Original value of START_DATE before conversion. Kept to help find format or data problems. |
| 13 | `END_DATE_RAW` | `TEXT(16777216)` | YES | — | Original value of END_DATE before conversion. Kept to help find format or data problems. |
| 14 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 15 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 16 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 17 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 18 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_ORDERS

Cleans and standardizes orders.

**Grain:** One cleaned source row for an order. The same ID may appear in more than one version.

**Source identifier:** `ORDER_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the order. The same ID may appear in more than one version. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 4 | `DELIVERY_LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude of the order's delivery location (sensitive location data). |
| 5 | `DELIVERY_LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude of the order's delivery location (sensitive location data). |
| 6 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 7 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 8 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 9 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Cost of the order before the separately recorded delivery fee and discount. |
| 10 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 11 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 12 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 13 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 14 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | When the restaurant started preparing the order. |
| 15 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 16 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 17 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | When the order was cancelled, if applicable. |
| 18 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_ORDER_ITEMS

Cleans and standardizes order items.

**Grain:** One cleaned source row for an order item line. The same ID may appear in more than one version.

**Source identifier:** `ORDER_ITEM_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ITEM_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of an individual order line. The same ID may appear in more than one version. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `ITEM_NAME` | `TEXT(16777216)` | YES | — | Name of the food or drink item. |
| 4 | `ITEM_CATEGORY` | `TEXT(16777216)` | YES | — | Category of the item. |
| 5 | `QUANTITY` | `NUMBER(38,0)` | YES | — | Number of units ordered for this item line. |
| 6 | `UNIT_PRICE` | `NUMBER(10,2)` | YES | — | Price of one unit of the item. |
| 7 | `LINE_TOTAL` | `NUMBER(10,2)` | YES | — | Total amount recorded for this item line. |
| 8 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_PAYMENTS

Cleans and standardizes payments.

**Grain:** One cleaned source row for a payment attempt. The same ID may appear in more than one version.

**Source identifier:** `PAYMENT_ID`
**Columns:** 15

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PAYMENT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the payment record. The same ID may appear in more than one version. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `PAYMENT_METHOD` | `TEXT(16777216)` | YES | — | Method used for the payment. |
| 4 | `PAYMENT_STATUS` | `TEXT(16777216)` | YES | — | Current payment attempt status, such as success or failure. |
| 5 | `AMOUNT` | `NUMBER(10,2)` | YES | — | Amount recorded for this payment attempt. |
| 6 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code for the payment or order payment summary. |
| 7 | `PROVIDER_TXN_REF` | `TEXT(16777216)` | YES | — | Payment provider's transaction reference (restricted data). |
| 8 | `ATTEMPT_NUMBER` | `NUMBER(38,0)` | YES | — | Number showing which payment attempt this was. |
| 9 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 10 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 11 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 12 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 13 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 14 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 15 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_RESTAURANTS

Cleans and standardizes restaurants.

**Grain:** One cleaned source row for a restaurant. The same ID may appear in more than one version.

**Source identifier:** `RESTAURANT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the restaurant. The same ID may appear in more than one version. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude: north or south location in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude: east or west location in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_RESTAURANT_COMMISSION_CONTRACTS

Cleans and standardizes restaurant commission contracts.

**Grain:** One cleaned source row for a commission contract. The same ID may appear in more than one version.

**Source identifier:** `CONTRACT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the restaurant commission contract. The same ID may appear in more than one version. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage agreed in the contract. |
| 5 | `ONBOARDING_FEE` | `NUMBER(18,4)` | YES | — | Fee for joining the platform, as stated in the contract. |
| 6 | `EFFECTIVE_FROM` | `DATE` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `DATE` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `COMMISSION_PCT_RAW` | `TEXT(16777216)` | YES | — | Original value of COMMISSION_PCT before conversion. Kept to help find format or data problems. |
| 9 | `ONBOARDING_FEE_RAW` | `TEXT(16777216)` | YES | — | Original value of ONBOARDING_FEE before conversion. Kept to help find format or data problems. |
| 10 | `EFFECTIVE_FROM_RAW` | `TEXT(16777216)` | YES | — | Original value of EFFECTIVE_FROM before conversion. Kept to help find format or data problems. |
| 11 | `EFFECTIVE_TO_RAW` | `TEXT(16777216)` | YES | — | Original value of EFFECTIVE_TO before conversion. Kept to help find format or data problems. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_SUPPORT_REFUNDS_DISPUTES

Cleans and standardizes support refunds and disputes.

**Grain:** One cleaned source row for a support ticket. The same ID may appear in more than one version.

**Source identifier:** `TICKET_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the support ticket. The same ID may appear in more than one version. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | When the record was first created in the original system. |
| 7 | `REFUND_AMOUNT_RAW` | `TEXT(16777216)` | YES | — | Original value of REFUND_AMOUNT before conversion. Kept to help find format or data problems. |
| 8 | `CREATED_AT_RAW` | `TEXT(16777216)` | YES | — | Original value of CREATED_AT before conversion. Kept to help find format or data problems. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |

### STAGING.STG_USERS

Cleans and standardizes users.

**Grain:** One cleaned source row for a customer account. The same ID may appear in more than one version.

**Source identifier:** `USER_ID`
**Columns:** 13

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Source ID (not unique across versions) | ID of the customer account. The same ID may appear in more than one version. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `EMAIL` | `TEXT(16777216)` | YES | — | Customer email address (personal data). |
| 4 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 5 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 6 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 7 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |
| 8 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |


## INTERMEDIATE

Models that choose current records, combine related data and prepare business calculations.

### INTERMEDIATE.INT_APP_EVENTS_CURRENT

Keeps the current records from the cleaned app events.

**Grain:** One current record per app event.

**Intended grain key:** `EVENT_ID`
**Columns:** 24

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `EVENT_ID` | `TEXT(16777216)` | YES | Grain key | ID of an app event. |
| 2 | `SESSION_ID` | `TEXT(16777216)` | YES | — | ID of a user's app session. |
| 3 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 4 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 5 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 6 | `EVENT_NAME` | `TEXT(16777216)` | YES | — | Name or type of action recorded in the app. |
| 7 | `EVENT_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the app action occurred. |
| 8 | `INGESTED_AT` | `TIMESTAMP_LTZ` | YES | — | When the source system received the app event. |
| 9 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 10 | `DEVICE_PLATFORM` | `TEXT(16777216)` | YES | — | Device operating platform used to access the app. |
| 11 | `APP_VERSION` | `TEXT(16777216)` | YES | — | Version of the app. |
| 12 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 13 | `EVENT_PROPERTIES` | `TEXT(16777216)` | YES | — | Additional details about the app event. |
| 14 | `YEAR` | `NUMBER(38,0)` | YES | — | Year used in the source file's partition (folder grouping). |
| 15 | `MONTH` | `NUMBER(38,0)` | YES | — | Month used in the source file's partition (folder grouping). |
| 16 | `DAY` | `NUMBER(38,0)` | YES | — | Day used in the source file's partition (folder grouping). |
| 17 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Location (object key) of the original file in S3. |
| 18 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | When the original S3 file was last changed. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 24 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_COURIERS_CURRENT

Keeps the current records from the cleaned couriers.

**Grain:** One current record per courier.

**Intended grain key:** `COURIER_ID`
**Columns:** 12

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the delivery courier. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 6 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 7 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 8 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 9 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 10 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 11 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 12 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_COURIER_SHIFTS_INCENTIVES_CURRENT

Keeps the current records from the cleaned courier shifts and incentives.

**Grain:** One current record per courier shift.

**Intended grain key:** `SHIFT_ID`
**Columns:** 18

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SHIFT_ID` | `TEXT(16777216)` | YES | Grain key | ID of the courier work shift. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 3 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 4 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 5 | `SHIFT_START_TS` | `TIMESTAMP_NTZ` | YES | — | Start time of the courier's work shift. |
| 6 | `SHIFT_END_TS` | `TIMESTAMP_NTZ` | YES | — | End time of the courier's work shift. |
| 7 | `BASE_HOURLY_RATE` | `NUMBER(18,4)` | YES | — | Basic hourly pay for the courier. |
| 8 | `PEAK_BONUS_PER_ORDER` | `NUMBER(18,4)` | YES | — | Extra pay for each order that qualifies during a busy period. |
| 9 | `SHIFT_START_TS_RAW` | `TEXT(16777216)` | YES | — | Original value of SHIFT_START_TS before conversion. Kept to help find format or data problems. |
| 10 | `SHIFT_END_TS_RAW` | `TEXT(16777216)` | YES | — | Original value of SHIFT_END_TS before conversion. Kept to help find format or data problems. |
| 11 | `BASE_HOURLY_RATE_RAW` | `TEXT(16777216)` | YES | — | Original value of BASE_HOURLY_RATE before conversion. Kept to help find format or data problems. |
| 12 | `PEAK_BONUS_PER_ORDER_RAW` | `TEXT(16777216)` | YES | — | Original value of PEAK_BONUS_PER_ORDER before conversion. Kept to help find format or data problems. |
| 13 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 14 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 15 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 16 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 17 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 18 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_DRIVER_GPS_PINGS_CURRENT

Keeps the current records from the cleaned driver GPS readings.

**Grain:** One current record per GPS reading.

**Intended grain key:** `PING_ID`
**Columns:** 23

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PING_ID` | `TEXT(16777216)` | YES | Grain key | ID of the GPS location reading. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 3 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 4 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 5 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 6 | `LATITUDE` | `FLOAT` | YES | — | Latitude: north or south location in decimal degrees. Sensitive location data. |
| 7 | `LONGITUDE` | `FLOAT` | YES | — | Longitude: east or west location in decimal degrees. Sensitive location data. |
| 8 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 9 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | What the courier was doing when the GPS reading was recorded. |
| 12 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 13 | `YEAR` | `NUMBER(38,0)` | YES | — | Year used in the source file's partition (folder grouping). |
| 14 | `MONTH` | `NUMBER(38,0)` | YES | — | Month used in the source file's partition (folder grouping). |
| 15 | `DAY` | `NUMBER(38,0)` | YES | — | Day used in the source file's partition (folder grouping). |
| 16 | `_SOURCE_KEY` | `TEXT(16777216)` | YES | Load / audit | Location (object key) of the original file in S3. |
| 17 | `_SOURCE_LAST_MODIFIED` | `TIMESTAMP_LTZ` | YES | Load / audit | When the original S3 file was last changed. |
| 18 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 19 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 20 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 21 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 22 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 23 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_MARKETING_CAMPAIGNS_PROMOS_CURRENT

Keeps the current records from the cleaned marketing campaigns and promotions.

**Grain:** One current record per campaign or promotion record.

**Intended grain key:** `CAMPAIGN_PROMO_ID`
**Columns:** 19

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Grain key | ID of the marketing campaign or promotion record. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `NUMBER(18,4)` | YES | — | Size of the discount. DISCOUNT_TYPE tells us whether it is a percentage or a fixed amount. |
| 6 | `MIN_ORDER_SUBTOTAL` | `NUMBER(18,4)` | YES | — | Lowest order subtotal allowed to qualify for the offer. |
| 7 | `START_DATE` | `DATE` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `DATE` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |
| 10 | `DISCOUNT_VALUE_RAW` | `TEXT(16777216)` | YES | — | Original value of DISCOUNT_VALUE before conversion. Kept to help find format or data problems. |
| 11 | `MIN_ORDER_SUBTOTAL_RAW` | `TEXT(16777216)` | YES | — | Original value of MIN_ORDER_SUBTOTAL before conversion. Kept to help find format or data problems. |
| 12 | `START_DATE_RAW` | `TEXT(16777216)` | YES | — | Original value of START_DATE before conversion. Kept to help find format or data problems. |
| 13 | `END_DATE_RAW` | `TEXT(16777216)` | YES | — | Original value of END_DATE before conversion. Kept to help find format or data problems. |
| 14 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 15 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 16 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 17 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 18 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 19 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_ORDERS_CURRENT

Keeps the current records from the cleaned orders.

**Grain:** One current record per order.

**Intended grain key:** `ORDER_ID`
**Columns:** 24

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 4 | `DELIVERY_LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude of the order's delivery location (sensitive location data). |
| 5 | `DELIVERY_LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude of the order's delivery location (sensitive location data). |
| 6 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 7 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 8 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 9 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Cost of the order before the separately recorded delivery fee and discount. |
| 10 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 11 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 12 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 13 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 14 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | When the restaurant started preparing the order. |
| 15 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 16 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 17 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | When the order was cancelled, if applicable. |
| 18 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 19 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 20 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 21 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 22 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 23 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 24 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_ORDER_COMMISSIONS

Finds the restaurant contract that applies to an order and estimates the commission.

**Grain:** One row per order represented by the commission model.

**Intended grain key:** `ORDER_ID`
**Columns:** 5

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `MATCHING_CONTRACT_COUNT` | `NUMBER(18,0)` | NO | — | Number of contracts matching the restaurant and the order's applicable date. |
| 3 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant commission contract. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage agreed in the contract. |
| 5 | `ESTIMATED_COMMISSION_AMOUNT` | `NUMBER(35,2)` | YES | — | Estimated commission for the order using the matching restaurant contract. |

### INTERMEDIATE.INT_ORDER_COURIER_COSTS

Matches orders to shifts and estimates courier costs.

**Grain:** One row per order represented by the courier cost model.

**Intended grain key:** `ORDER_ID`
**Columns:** 6

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `MATCHING_SHIFT_COUNT` | `NUMBER(18,0)` | NO | — | Number of courier shifts that match the order using the cost model's time rules. |
| 3 | `SHIFT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the courier work shift. |
| 4 | `DELIVERED_ORDERS_IN_SHIFT` | `NUMBER(13,0)` | YES | — | Number of delivered orders the cost model assigns to the shift. |
| 5 | `ESTIMATED_BASE_COURIER_COST` | `NUMBER(38,4)` | YES | — | Estimated part of the courier's basic shift pay assigned to this order. |
| 6 | `POTENTIAL_PEAK_BONUS` | `NUMBER(18,4)` | YES | — | Possible extra courier bonus during a busy period. This is not confirmed pay. |

### INTERMEDIATE.INT_ORDER_ITEMS_CURRENT

Keeps the current records from the cleaned order items.

**Grain:** One current record per order item line.

**Intended grain key:** `ORDER_ITEM_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ITEM_ID` | `TEXT(16777216)` | YES | Grain key | ID of an individual order line. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `ITEM_NAME` | `TEXT(16777216)` | YES | — | Name of the food or drink item. |
| 4 | `ITEM_CATEGORY` | `TEXT(16777216)` | YES | — | Category of the item. |
| 5 | `QUANTITY` | `NUMBER(38,0)` | YES | — | Number of units ordered for this item line. |
| 6 | `UNIT_PRICE` | `NUMBER(10,2)` | YES | — | Price of one unit of the item. |
| 7 | `LINE_TOTAL` | `NUMBER(10,2)` | YES | — | Total amount recorded for this item line. |
| 8 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_ORDER_ITEMS_SUMMARY

Counts the item lines and adds their quantities and amounts for each order.

**Grain:** One row per order with item records.

**Intended grain key:** `ORDER_ID`
**Columns:** 4

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `ORDER_LINE_COUNT` | `NUMBER(18,0)` | YES | — | Number of order item lines belonging to the order. |
| 3 | `TOTAL_ITEMS` | `NUMBER(38,0)` | YES | — | Total quantity of items in the order. |
| 4 | `ITEMS_SUBTOTAL` | `NUMBER(22,2)` | YES | — | Sum of the recorded item line amounts for the order. |

### INTERMEDIATE.INT_ORDER_PAYMENTS

Summarizes payment attempts, outcomes and amounts by order.

**Grain:** One row per order with payment records.

**Intended grain key:** `ORDER_ID`
**Columns:** 8

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `PAYMENT_ATTEMPTS` | `NUMBER(18,0)` | YES | — | Number of payment attempt records for the order. |
| 3 | `SUCCESSFUL_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of successful payment attempts for the order. |
| 4 | `FAILED_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of failed payment attempts for the order. |
| 5 | `SUCCESSFUL_PAYMENT_AMOUNT` | `NUMBER(22,2)` | YES | — | Sum of amounts on successful payment attempts. |
| 6 | `FAILED_ATTEMPT_AMOUNT` | `NUMBER(22,2)` | YES | — | Sum of amounts on failed attempts; not collected cash. |
| 7 | `CURRENCY_COUNT` | `NUMBER(18,0)` | YES | — | Number of different currencies in the order's payment records. |
| 8 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code for the payment or order payment summary. |

### INTERMEDIATE.INT_ORDER_REFUNDS

Adds up refunds from support tickets matched to each order.

**Grain:** One row per order with included refund records.

**Intended grain key:** `ORDER_ID`
**Columns:** 5

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `SUPPORT_TICKET_COUNT` | `NUMBER(18,0)` | YES | — | Number of support tickets included in the order refund summary. |
| 3 | `APPROVED_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from approved tickets included in the order summary. |
| 4 | `PENDING_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from pending tickets included in the order summary. |
| 5 | `MISSING_APPROVED_REFUND_AMOUNTS` | `NUMBER(13,0)` | YES | — | Number of approved refunds without a usable refund amount. |

### INTERMEDIATE.INT_PAYMENTS_CURRENT

Keeps the current records from the cleaned payments.

**Grain:** One current record per payment attempt.

**Intended grain key:** `PAYMENT_ID`
**Columns:** 16

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PAYMENT_ID` | `TEXT(16777216)` | YES | Grain key | ID of the payment record. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `PAYMENT_METHOD` | `TEXT(16777216)` | YES | — | Method used for the payment. |
| 4 | `PAYMENT_STATUS` | `TEXT(16777216)` | YES | — | Current payment attempt status, such as success or failure. |
| 5 | `AMOUNT` | `NUMBER(10,2)` | YES | — | Amount recorded for this payment attempt. |
| 6 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code for the payment or order payment summary. |
| 7 | `PROVIDER_TXN_REF` | `TEXT(16777216)` | YES | — | Payment provider's transaction reference (restricted data). |
| 8 | `ATTEMPT_NUMBER` | `NUMBER(38,0)` | YES | — | Number showing which payment attempt this was. |
| 9 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 10 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 11 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 12 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 13 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 14 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 15 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 16 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_RESTAURANTS_CURRENT

Keeps the current records from the cleaned restaurants.

**Grain:** One current record per restaurant.

**Intended grain key:** `RESTAURANT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Grain key | ID of the restaurant. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude: north or south location in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude: east or west location in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_RESTAURANT_COMMISSION_CONTRACTS_CURRENT

Keeps the current records from the cleaned restaurant commission contracts.

**Grain:** One current record per commission contract.

**Intended grain key:** `CONTRACT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Grain key | ID of the restaurant commission contract. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage agreed in the contract. |
| 5 | `ONBOARDING_FEE` | `NUMBER(18,4)` | YES | — | Fee for joining the platform, as stated in the contract. |
| 6 | `EFFECTIVE_FROM` | `DATE` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `DATE` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `COMMISSION_PCT_RAW` | `TEXT(16777216)` | YES | — | Original value of COMMISSION_PCT before conversion. Kept to help find format or data problems. |
| 9 | `ONBOARDING_FEE_RAW` | `TEXT(16777216)` | YES | — | Original value of ONBOARDING_FEE before conversion. Kept to help find format or data problems. |
| 10 | `EFFECTIVE_FROM_RAW` | `TEXT(16777216)` | YES | — | Original value of EFFECTIVE_FROM before conversion. Kept to help find format or data problems. |
| 11 | `EFFECTIVE_TO_RAW` | `TEXT(16777216)` | YES | — | Original value of EFFECTIVE_TO before conversion. Kept to help find format or data problems. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_SUPPORT_REFUNDS_DISPUTES_CURRENT

Keeps the current records from the cleaned support refunds and disputes.

**Grain:** One current record per support ticket.

**Intended grain key:** `TICKET_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Grain key | ID of the support ticket. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | When the record was first created in the original system. |
| 7 | `REFUND_AMOUNT_RAW` | `TEXT(16777216)` | YES | — | Original value of REFUND_AMOUNT before conversion. Kept to help find format or data problems. |
| 8 | `CREATED_AT_RAW` | `TEXT(16777216)` | YES | — | Original value of CREATED_AT before conversion. Kept to help find format or data problems. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |

### INTERMEDIATE.INT_SUPPORT_REFUNDS_ENRICHED

Matches tickets to orders and keeps a mark on tickets that could not be matched.

**Grain:** One row per current support ticket.

**Intended grain key:** `TICKET_ID`
**Columns:** 15

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Grain key | ID of the support ticket. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | When the record was first created in the original system. |
| 7 | `REFUND_AMOUNT_RAW` | `TEXT(16777216)` | YES | — | Original value of REFUND_AMOUNT before conversion. Kept to help find format or data problems. |
| 8 | `CREATED_AT_RAW` | `TEXT(16777216)` | YES | — | Original value of CREATED_AT before conversion. Kept to help find format or data problems. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | NO | Load / audit | Number of source rows with this same ID that the current-record model considered. |
| 15 | `IS_ORDER_MATCHED` | `BOOLEAN` | YES | — | Whether the support ticket's order ID matches an available order. |

### INTERMEDIATE.INT_USERS_CURRENT

Keeps the current records from the cleaned users.

**Grain:** One current record per customer account.

**Intended grain key:** `USER_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the customer account. |
| 2 | `FULL_NAME` | `TEXT(16777216)` | YES | — | Person's full name (personal data). |
| 3 | `EMAIL` | `TEXT(16777216)` | YES | — | Customer email address (personal data). |
| 4 | `PHONE_NUMBER` | `TEXT(16777216)` | YES | — | Person's phone number (personal data). |
| 5 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 6 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 7 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |
| 8 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 9 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 10 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 11 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 12 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 13 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 14 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |


## SNAPSHOTS

Models that keep a history of changes. One business record may have several historical versions.

### SNAPSHOTS.RESTAURANT_COMMISSION_SNAPSHOT

Tracks changes to commission contracts over time.

**Grain:** One row per historical commission contract version.

**Intended grain key:** `DBT_SCD_ID`
**Columns:** 21

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Business ID | ID of the restaurant commission contract. |
| 2 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 3 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 4 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage agreed in the contract. |
| 5 | `ONBOARDING_FEE` | `NUMBER(18,4)` | YES | — | Fee for joining the platform, as stated in the contract. |
| 6 | `EFFECTIVE_FROM` | `DATE` | YES | — | Date from which the commission contract applies. |
| 7 | `EFFECTIVE_TO` | `DATE` | YES | — | Date when the commission contract ends, if specified. |
| 8 | `COMMISSION_PCT_RAW` | `TEXT(16777216)` | YES | — | Original value of COMMISSION_PCT before conversion. Kept to help find format or data problems. |
| 9 | `ONBOARDING_FEE_RAW` | `TEXT(16777216)` | YES | — | Original value of ONBOARDING_FEE before conversion. Kept to help find format or data problems. |
| 10 | `EFFECTIVE_FROM_RAW` | `TEXT(16777216)` | YES | — | Original value of EFFECTIVE_FROM before conversion. Kept to help find format or data problems. |
| 11 | `EFFECTIVE_TO_RAW` | `TEXT(16777216)` | YES | — | Original value of EFFECTIVE_TO before conversion. Kept to help find format or data problems. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |
| 18 | `DBT_SCD_ID` | `TEXT(32)` | YES | Grain key | ID created by dbt for each stored version of a record. |
| 19 | `DBT_UPDATED_AT` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Date and time dbt recorded as the update time for this version. |
| 20 | `DBT_VALID_FROM` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Date and time this version became valid. |
| 21 | `DBT_VALID_TO` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Date and time this version stopped being valid. A version that is still open has no end time. |

### SNAPSHOTS.RESTAURANT_SNAPSHOT

Keeps previous versions of restaurant details when they change.

**Grain:** One row per historical restaurant version.

**Intended grain key:** `DBT_SCD_ID`
**Columns:** 21

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Business ID | ID of the restaurant. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `STREET_ADDRESS` | `TEXT(16777216)` | YES | — | Restaurant's street address. |
| 6 | `LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude: north or south location in decimal degrees. |
| 7 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude: east or west location in decimal degrees. |
| 8 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 9 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 10 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |
| 11 | `UPDATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the original system last changed this record. |
| 12 | `_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Date and time added when the data was loaded by the ingestion process. |
| 13 | `SF_SOURCE_FILE` | `TEXT(16777216)` | YES | Load / audit | Name or location of the file that Snowflake loaded. |
| 14 | `SF_SOURCE_ROW_NUMBER` | `NUMBER(38,0)` | YES | Load / audit | Row number in the original file. |
| 15 | `SF_FILE_CONTENT_KEY` | `TEXT(16777216)` | YES | Load / audit | Snowflake's identifier for the contents of the source file. |
| 16 | `SF_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | When the record was loaded into Snowflake. |
| 17 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |
| 18 | `DBT_SCD_ID` | `TEXT(32)` | YES | Grain key | ID created by dbt for each stored version of a record. |
| 19 | `DBT_UPDATED_AT` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Date and time dbt recorded as the update time for this version. |
| 20 | `DBT_VALID_FROM` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Date and time this version became valid. |
| 21 | `DBT_VALID_TO` | `TIMESTAMP_NTZ` | YES | Snapshot metadata | Date and time this version stopped being valid. A version that is still open has no end time. |


## MARTS

Tables and views ready for business analysis. These include facts (activities and measurements), dimensions (descriptive information) and reports (summaries).

### MARTS.DIM_CAMPAIGNS

Describes marketing campaigns and promotions.

**Grain:** One row per campaign/promotion identifier.

**Intended grain key:** `CAMPAIGN_PROMO_ID`
**Columns:** 9

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `CAMPAIGN_PROMO_ID` | `TEXT(16777216)` | YES | Grain key | ID of the marketing campaign or promotion record. |
| 2 | `CAMPAIGN_NAME` | `TEXT(16777216)` | YES | — | Name of the marketing campaign. |
| 3 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 4 | `DISCOUNT_TYPE` | `TEXT(16777216)` | YES | — | Type of discount, such as percentage or fixed amount. |
| 5 | `DISCOUNT_VALUE` | `NUMBER(18,4)` | YES | — | Size of the discount. DISCOUNT_TYPE tells us whether it is a percentage or a fixed amount. |
| 6 | `MIN_ORDER_SUBTOTAL` | `NUMBER(18,4)` | YES | — | Lowest order subtotal allowed to qualify for the offer. |
| 7 | `START_DATE` | `DATE` | YES | — | Date when the campaign or promotion starts. |
| 8 | `END_DATE` | `DATE` | YES | — | Date when the campaign or promotion ends. |
| 9 | `TARGET_CITY` | `TEXT(16777216)` | YES | — | City targeted by the campaign. |

### MARTS.DIM_COURIERS

Describes courier city, vehicle and creation date.

**Grain:** One row per courier.

**Intended grain key:** `COURIER_ID`
**Columns:** 4

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `COURIER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the delivery courier. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 3 | `VEHICLE_TYPE` | `TEXT(16777216)` | YES | — | Type of vehicle used by the courier. |
| 4 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |

### MARTS.DIM_DATE

Calendar details, such as year and month, taken from the order dates.

**Grain:** One row per distinct order date.

**Intended grain key:** `DATE_DAY`
**Columns:** 8

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `DATE_DAY` | `DATE` | YES | Grain key | Calendar date in the date table or list of metric dates. |
| 2 | `CALENDAR_YEAR` | `NUMBER(4,0)` | YES | — | Year of the calendar date. |
| 3 | `CALENDAR_QUARTER` | `NUMBER(2,0)` | YES | — | Quarter of the calendar year, from 1 to 4. |
| 4 | `CALENDAR_MONTH` | `NUMBER(2,0)` | YES | — | Month number in the calendar year. |
| 5 | `MONTH_NAME` | `TEXT(3)` | YES | — | Name of the calendar month. |
| 6 | `DAY_OF_MONTH` | `NUMBER(2,0)` | YES | — | Day number within the month. |
| 7 | `DAY_NAME` | `TEXT(3)` | YES | — | Name of the day of the week. |
| 8 | `IS_WEEKEND` | `BOOLEAN` | YES | — | Whether the date falls on the weekend. |

### MARTS.DIM_METRIC_DATE

A separate list of calendar dates for calculating business metrics over time.

**Grain:** One row per generated calendar date.

**Intended grain key:** `DATE_DAY`
**Columns:** 1

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `DATE_DAY` | `DATE` | YES | Grain key | Calendar date in the date table or list of metric dates. |

### MARTS.DIM_RESTAURANTS

Describes restaurant profile and preparation time.

**Grain:** One row per restaurant.

**Intended grain key:** `RESTAURANT_ID`
**Columns:** 9

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Grain key | ID of the restaurant. |
| 2 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 3 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 4 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 5 | `LATITUDE` | `NUMBER(9,6)` | YES | — | Latitude: north or south location in decimal degrees. |
| 6 | `LONGITUDE` | `NUMBER(9,6)` | YES | — | Longitude: east or west location in decimal degrees. |
| 7 | `AVG_PREP_TIME_MINS` | `NUMBER(38,0)` | YES | — | Average food preparation time recorded for the restaurant, in minutes. |
| 8 | `IS_ACTIVE` | `BOOLEAN` | YES | — | Whether the restaurant is active. |
| 9 | `CREATED_AT` | `TIMESTAMP_LTZ` | YES | — | When the record was first created in the original system. |

### MARTS.DIM_USERS

Describes customer city, signup and account status.

**Grain:** One row per user.

**Intended grain key:** `USER_ID`
**Columns:** 4

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `USER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the customer account. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 3 | `SIGNUP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the customer account was created. |
| 4 | `ACCOUNT_STATUS` | `TEXT(16777216)` | YES | — | Status of the customer account. |

### MARTS.FCT_APP_SESSIONS

Summarizes app actions and the stages customers reached before ordering.

**Grain:** One row per app session.

**Intended grain key:** `SESSION_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SESSION_ID` | `TEXT(16777216)` | YES | Grain key | ID of a user's app session. |
| 2 | `SESSION_DATE` | `DATE` | YES | — | Date assigned to the app session for reporting. |
| 3 | `EVENT_COUNT` | `NUMBER(18,0)` | YES | — | Number of app events included in the session. |
| 4 | `LAST_SOURCE_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Latest source-load time used by the fact model when processing new or changed data. |
| 5 | `APP_OPENED_AT` | `TIMESTAMP_LTZ` | YES | — | When the app was opened during the session. |
| 6 | `RESTAURANT_VIEWED_AT` | `TIMESTAMP_LTZ` | YES | — | When a restaurant was viewed during the session. |
| 7 | `ITEM_ADDED_AT` | `TIMESTAMP_LTZ` | YES | — | When an item was added during the session. |
| 8 | `CHECKOUT_STARTED_AT` | `TIMESTAMP_LTZ` | YES | — | When checkout started during the session. |
| 9 | `ORDER_PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | When an order was placed during the session. |
| 10 | `OPENED_APP` | `BOOLEAN` | YES | — | Whether the session reached the app-open stage. |
| 11 | `REACHED_RESTAURANT` | `BOOLEAN` | YES | — | Whether the session reached the restaurant-view stage. |
| 12 | `REACHED_CART` | `BOOLEAN` | YES | — | Whether the session reached the cart stage. |
| 13 | `REACHED_CHECKOUT` | `BOOLEAN` | YES | — | Whether the session reached the checkout stage. |
| 14 | `COMPLETED_FUNNEL` | `BOOLEAN` | YES | — | Whether the session completed the funnel according to the model's rules. |

### MARTS.FCT_DRIVER_GPS_PINGS

Stores courier GPS readings after removing repeated versions.

**Grain:** One row per GPS ping.

**Intended grain key:** `PING_ID`
**Columns:** 14

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PING_ID` | `TEXT(16777216)` | YES | Grain key | ID of the GPS location reading. |
| 2 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 3 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 4 | `PING_TIMESTAMP` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was recorded. |
| 5 | `RECEIVED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the GPS reading was received by the source system. |
| 6 | `LATITUDE` | `FLOAT` | YES | — | Latitude: north or south location in decimal degrees. Sensitive location data. |
| 7 | `LONGITUDE` | `FLOAT` | YES | — | Longitude: east or west location in decimal degrees. Sensitive location data. |
| 8 | `SPEED_KMH` | `FLOAT` | YES | — | Courier speed in kilometres per hour. |
| 9 | `HEADING_DEG` | `FLOAT` | YES | — | Direction of travel in degrees. |
| 10 | `ACCURACY_M` | `FLOAT` | YES | — | Estimated location accuracy in metres. |
| 11 | `COURIER_STATUS` | `TEXT(16777216)` | YES | — | What the courier was doing when the GPS reading was recorded. |
| 12 | `BATTERY_PCT` | `NUMBER(38,0)` | YES | — | Device battery level as a percentage. |
| 13 | `SOURCE_RECORD_COUNT` | `NUMBER(18,0)` | YES | Load / audit | Number of source rows with this same ID that the current-record model considered. |
| 14 | `LAST_SOURCE_LOADED_AT` | `TIMESTAMP_LTZ` | YES | Load / audit | Latest source-load time used by the fact model when processing new or changed data. |

### MARTS.FCT_ORDERS

Brings together order details, items, payments, refunds, commissions and estimated courier costs.

**Grain:** One row per order.

**Intended grain key:** `ORDER_ID`
**Columns:** 44

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_ID` | `TEXT(16777216)` | YES | Grain key | ID of the order. |
| 2 | `USER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the customer account. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant. |
| 4 | `COURIER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the delivery courier. |
| 5 | `PROMO_CODE` | `TEXT(16777216)` | YES | Logical match (not unique) | Promotion code recorded for the order, event or campaign. |
| 6 | `ORDER_STATUS` | `TEXT(16777216)` | YES | — | Current order status, such as placed, preparing, picked up, delivered or cancelled. |
| 7 | `ORDER_DATE` | `DATE` | YES | Logical match | Calendar date assigned to the order for reporting. |
| 8 | `PLACED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was placed. |
| 9 | `PREPARING_AT` | `TIMESTAMP_LTZ` | YES | — | When the restaurant started preparing the order. |
| 10 | `PICKED_UP_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the courier picked up the order. |
| 11 | `DELIVERED_AT` | `TIMESTAMP_LTZ` | YES | — | Time when the order was delivered. |
| 12 | `CANCELLED_AT` | `TIMESTAMP_LTZ` | YES | — | When the order was cancelled, if applicable. |
| 13 | `SUBTOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Cost of the order before the separately recorded delivery fee and discount. |
| 14 | `DELIVERY_FEE` | `NUMBER(10,2)` | YES | — | Delivery charge recorded for the order. |
| 15 | `DISCOUNT_AMOUNT` | `NUMBER(10,2)` | YES | — | Discount amount recorded for the order. |
| 16 | `TOTAL_AMOUNT` | `NUMBER(10,2)` | YES | — | Final order amount recorded by the order system. |
| 17 | `ORDER_LINE_COUNT` | `NUMBER(18,0)` | YES | — | Number of order item lines belonging to the order. |
| 18 | `TOTAL_ITEMS` | `NUMBER(38,0)` | YES | — | Total quantity of items in the order. |
| 19 | `ITEMS_SUBTOTAL` | `NUMBER(22,2)` | YES | — | Sum of the recorded item line amounts for the order. |
| 20 | `PAYMENT_ATTEMPTS` | `NUMBER(18,0)` | YES | — | Number of payment attempt records for the order. |
| 21 | `SUCCESSFUL_PAYMENT_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of successful payment attempts for the order. |
| 22 | `FAILED_PAYMENT_ATTEMPTS` | `NUMBER(13,0)` | YES | — | Number of failed payment attempts for the order. |
| 23 | `SUCCESSFUL_PAYMENT_AMOUNT` | `NUMBER(22,2)` | YES | — | Sum of amounts on successful payment attempts. |
| 24 | `CURRENCY` | `TEXT(16777216)` | YES | — | Currency code for the payment or order payment summary. |
| 25 | `CURRENCY_COUNT` | `NUMBER(18,0)` | YES | — | Number of different currencies in the order's payment records. |
| 26 | `SUPPORT_TICKET_COUNT` | `NUMBER(18,0)` | YES | — | Number of support tickets included in the order refund summary. |
| 27 | `APPROVED_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from approved tickets included in the order summary. |
| 28 | `PENDING_REFUND_AMOUNT` | `NUMBER(30,4)` | YES | — | Total refund amount from pending tickets included in the order summary. |
| 29 | `MISSING_APPROVED_REFUND_AMOUNTS` | `NUMBER(13,0)` | YES | — | Number of approved refunds without a usable refund amount. |
| 30 | `CONTRACT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the restaurant commission contract. |
| 31 | `COMMISSION_PCT` | `NUMBER(18,4)` | YES | — | Commission percentage agreed in the contract. |
| 32 | `MATCHING_CONTRACT_COUNT` | `NUMBER(18,0)` | YES | — | Number of contracts matching the restaurant and the order's applicable date. |
| 33 | `ESTIMATED_COMMISSION_AMOUNT` | `NUMBER(35,2)` | YES | — | Estimated commission for the order using the matching restaurant contract. |
| 34 | `SHIFT_ID` | `TEXT(16777216)` | YES | Logical match | ID of the courier work shift. |
| 35 | `MATCHING_SHIFT_COUNT` | `NUMBER(18,0)` | YES | — | Number of courier shifts that match the order using the cost model's time rules. |
| 36 | `ESTIMATED_BASE_COURIER_COST` | `NUMBER(38,4)` | YES | — | Estimated part of the courier's basic shift pay assigned to this order. |
| 37 | `POTENTIAL_PEAK_BONUS` | `NUMBER(18,4)` | YES | — | Possible extra courier bonus during a busy period. This is not confirmed pay. |
| 38 | `IS_DELIVERED` | `BOOLEAN` | YES | — | Whether the model marks the order as delivered. |
| 39 | `IS_CANCELLED` | `BOOLEAN` | YES | — | Whether the model marks the order as cancelled. |
| 40 | `PREPARATION_MINUTES` | `NUMBER(24,6)` | YES | — | Food preparation time calculated by the model, in minutes. |
| 41 | `TRANSIT_MINUTES` | `NUMBER(24,6)` | YES | — | Courier travel time calculated by the model, in minutes. |
| 42 | `TOTAL_DELIVERY_MINUTES` | `NUMBER(24,6)` | YES | — | Total delivery time calculated by the model, in minutes. |
| 43 | `PAYMENT_RECONCILIATION_DIFFERENCE` | `NUMBER(23,2)` | YES | — | Difference between the order amount and successful payment amount, using the model's rules for checking payments against orders. |
| 44 | `ESTIMATED_CONTRIBUTION_BEFORE_PEAK_BONUS` | `NUMBER(38,2)` | YES | — | Estimated money left from the order before possible peak courier bonuses. This is not actual net profit. |

### MARTS.FCT_SUPPORT_TICKETS

Contains support details, refund amounts and whether the ticket matches an order.

**Grain:** One row per support ticket.

**Intended grain key:** `TICKET_ID`
**Columns:** 7

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `TICKET_ID` | `TEXT(16777216)` | YES | Grain key | ID of the support ticket. |
| 2 | `ORDER_ID` | `TEXT(16777216)` | YES | Logical match | ID of the order. |
| 3 | `REASON` | `TEXT(16777216)` | YES | — | Reason recorded for the support ticket or refund. |
| 4 | `REFUND_AMOUNT` | `NUMBER(18,4)` | YES | — | Refund amount recorded for the support ticket. |
| 5 | `STATUS` | `TEXT(16777216)` | YES | — | Status of the support ticket or refund request. |
| 6 | `CREATED_AT` | `TIMESTAMP_NTZ` | YES | — | When the record was first created in the original system. |
| 7 | `IS_ORDER_MATCHED` | `BOOLEAN` | YES | — | Whether the support ticket's order ID matches an available order. |

### MARTS.MART_DAILY_RESTAURANT_PERFORMANCE

Daily financial and delivery results for each restaurant.

**Grain:** One row per restaurant per order date.

**Intended grain key:** `ORDER_DATE + RESTAURANT_ID`
**Columns:** 17

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `ORDER_DATE` | `DATE` | YES | Grain key | Calendar date assigned to the order for reporting. |
| 2 | `CITY` | `TEXT(16777216)` | YES | — | City recorded for the person, place or activity. |
| 3 | `RESTAURANT_ID` | `TEXT(16777216)` | YES | Grain key | ID of the restaurant. |
| 4 | `RESTAURANT_NAME` | `TEXT(16777216)` | YES | — | Name of the restaurant. |
| 5 | `CUISINE_TYPE` | `TEXT(16777216)` | YES | — | Type of food served by the restaurant. |
| 6 | `TOTAL_ORDERS` | `NUMBER(18,0)` | YES | — | Number of orders for this restaurant on this date. |
| 7 | `DELIVERED_ORDERS` | `NUMBER(13,0)` | YES | — | Number of delivered orders in the group being reported. |
| 8 | `CANCELLED_ORDERS` | `NUMBER(13,0)` | YES | — | Number of cancelled orders in the group being reported. |
| 9 | `CANCELLATION_RATE_PCT` | `NUMBER(23,2)` | YES | — | Cancelled orders as a percentage of total orders. |
| 10 | `DELIVERED_ORDER_VALUE` | `NUMBER(22,2)` | YES | — | Sum of order values for delivered orders. |
| 11 | `SUCCESSFUL_PAYMENTS_EUR` | `NUMBER(34,2)` | YES | — | Total successful payments for orders that qualify and use EUR as their only payment currency. |
| 12 | `APPROVED_REFUNDS` | `NUMBER(38,4)` | YES | — | Total approved refund amount included in the restaurant-date report. |
| 13 | `AVG_PREPARATION_MINUTES` | `NUMBER(38,12)` | YES | — | Average preparation time calculated by the model, in minutes. |
| 14 | `AVG_TRANSIT_MINUTES` | `NUMBER(38,12)` | YES | — | Average courier travel time calculated by the model, in minutes. |
| 15 | `AVG_DELIVERY_MINUTES` | `NUMBER(38,12)` | YES | — | Average total delivery time calculated by the model, in minutes. |
| 16 | `ORDERS_WITH_CONTRIBUTION_ESTIMATE` | `NUMBER(18,0)` | YES | — | Count of orders with a usable contribution estimate. |
| 17 | `ESTIMATED_CONTRIBUTION_MATCHED_ORDERS` | `NUMBER(38,2)` | YES | — | Sum of estimated contribution for orders with a usable estimate. |

### MARTS.MART_MARKETING_FUNNEL

Daily counts of sessions at each app stage and the conversion rate.

**Grain:** One row per session date.

**Intended grain key:** `SESSION_DATE`
**Columns:** 8

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `SESSION_DATE` | `DATE` | YES | Grain key | Date assigned to the app session for reporting. |
| 2 | `TOTAL_SESSIONS` | `NUMBER(18,0)` | YES | — | Number of app sessions on this date. |
| 3 | `APP_OPEN_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions that reached the app-open stage. |
| 4 | `RESTAURANT_VIEW_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions reaching the restaurant-view stage. |
| 5 | `CART_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions reaching the cart stage. |
| 6 | `CHECKOUT_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions reaching the checkout stage. |
| 7 | `CONVERTED_SESSIONS` | `NUMBER(13,0)` | YES | — | Count of sessions that completed the modeled funnel. |
| 8 | `CONVERSION_RATE_PCT` | `NUMBER(23,2)` | YES | — | Converted sessions as a percentage of app-open sessions. |

### MARTS.MART_PROMO_PERFORMANCE

Shows how promo codes were used, the discounts given and order amounts.

**Grain:** One row per promo code.

**Intended grain key:** `PROMO_CODE`
**Columns:** 9

| # | Column | Type | Nullable | Role | Description |
|---:|---|---|---|---|---|
| 1 | `PROMO_CODE` | `TEXT(16777216)` | YES | Grain key | Promotion code recorded for the order, event or campaign. |
| 2 | `DELIVERED_PROMO_ORDERS` | `NUMBER(18,0)` | YES | — | Count of delivered orders with this promo code. |
| 3 | `UNIQUE_CUSTOMERS` | `NUMBER(18,0)` | YES | — | Number of different customers in this promo-code group. |
| 4 | `FIRST_ORDER_USAGES` | `NUMBER(13,0)` | YES | — | Number of promo uses that the model marks as a customer's first order. |
| 5 | `REPEAT_ORDER_USAGES` | `NUMBER(13,0)` | YES | — | Number of promo uses that the model marks as repeat orders. |
| 6 | `TOTAL_DISCOUNT` | `NUMBER(22,2)` | YES | — | Sum of order discounts included in the promo report. |
| 7 | `TOTAL_ORDER_VALUE` | `NUMBER(22,2)` | YES | — | Sum of order values included in the promo report. |
| 8 | `ORDERS_WITH_CONTRIBUTION_ESTIMATE` | `NUMBER(18,0)` | YES | — | Count of orders with a usable contribution estimate. |
| 9 | `ESTIMATED_CONTRIBUTION_MATCHED_ORDERS` | `NUMBER(38,2)` | YES | — | Sum of estimated contribution for orders with a usable estimate. |

## Keeping the dictionary up to date

When you add or change a dbt model, the dictionary should be updated too. Run the query below in Snowflake to see the current column names, types and nullable settings. Compare the results with this document and check the dbt SQL and YAML before changing the descriptions. This query only reads metadata; it does not change any tables.

```sql
SELECT TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME,
       DATA_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH,
       NUMERIC_PRECISION, NUMERIC_SCALE, COMMENT
FROM CDEBITE_DB.INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA IN ('RAW', 'STAGING', 'INTERMEDIATE', 'MARTS', 'SNAPSHOTS')
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION;
```
