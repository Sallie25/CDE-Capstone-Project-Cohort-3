# CDEBite — Entity Relationship Diagrams (ERDs)

An Entity Relationship Diagram (ERD) shows what data tables exist and how records in those tables are connected.

The project contains two ERD diagrams:

1. [**PostgreSQL physical ERD**](CDEBITE_ERD-01%20%E2%80%A2%20PostgreSQL%20physical%20ERD.drawio.png): Shows the actual database tables, columns, data types and rules.

2. [**Unified logical ERD (Animated)**](CDEBITE_ERD-02%20%E2%80%A2%20Unified%20logical%20ERD.gif): Shows how data from PostgreSQL, S3 and Google Sheets can be connected.

The original diagrams are also available as an [editable Draw.io file](CDEBITE_ERD.drawio).
I created these diagrams using the actual PostgreSQL database rules and column information.

## 1. PostgreSQL physical ERD

Database schema: `cde_capstone_project`.

A schema is like a folder inside a database that contains related tables.

```mermaid
erDiagram
    direction LR
    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ ORDERS : receives
    COURIERS |o--o{ ORDERS : delivers
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS ||--o{ PAYMENTS : has
```

### Understanding the symbols

| Symbol or term | What it means |
|---|---|
| PK — Primary Key | A column that uniquely identifies a row in a table. |
| FK — Foreign Key | A column that connects a record to a valid record in another table. |
| UQ — Unique constraint | A rule that prevents duplicate values in a column, such as the email address in the users table. |
| ? — Nullable | The column is allowed to have a missing value (NULL). |
| Circle on a relationship line | A record is optional; zero records are allowed. |
| Straight bar | One record. |
| Crow's foot | Many records are allowed. |

PostgreSQL has six primary keys, five foreign keys and one additional unique constraint on `users.email`.

All six primary keys use UUIDs (unique identifiers) and cannot be NULL. The physical Draw.io diagram includes all the actual column names, data types and information about which columns may be NULL. The short type names `varchar`, `char` and `timestamptz` mean variable-length text, fixed-length text and timestamp with time zone.

### Verified foreign keys

These are relationships that PostgreSQL actually enforces. A constraint is a rule that the database checks.

| Foreign key | Primary key it references | Database constraint name | Can this foreign key be NULL? |
|---|---|---|---|
| orders.user_id | users.user_id | orders_user_id_fkey | No |
| orders.restaurant_id | restaurants.restaurant_id | orders_restaurant_id_fkey | No |
| orders.courier_id | couriers.courier_id | orders_courier_id_fkey | Yes |
| order_items.order_id | orders.order_id | order_items_order_id_fkey | No |
| payments.order_id | orders.order_id | payments_order_id_fkey | No |

### How the tables relate to each other

| Relationship | Simple explanation |
|---|---|
| Users and orders | One user can place zero or many orders. Every order must belong to exactly one user. |
| Restaurants and orders | One restaurant can receive zero or many orders. Every order must belong to exactly one restaurant. |
| Couriers and orders | One courier can deliver zero or many orders. An order can have zero or one courier assigned. |
| Orders and order items | One order can have zero or many item records under the database rules. Each item record must belong to exactly one order. |
| Orders and payments | One order can have zero or many payment records, including retry attempts. Each payment record must belong to exactly one order. |

The rules do not require a user, restaurant, courier or order to already have related records. These are the relationships allowed by the actual database constraints, not a claim that every order in the real business has zero items or payments.

## 2. Unified source-level logical ERD

The logical ERD combines all 12 datasets from the original sources. It shows the important columns that help us connect related records, rather than showing every column in every dataset.

| Dataset | Source | Column used to identify a record |
|---|---|---|
| users | PostgreSQL | user_id |
| restaurants | PostgreSQL | restaurant_id |
| couriers | PostgreSQL | courier_id |
| orders | PostgreSQL | order_id |
| order_items | PostgreSQL | order_item_id |
| payments | PostgreSQL | payment_id |
| app_events | AWS S3 | event_id |
| driver_gps_pings | AWS S3 | ping_id |
| restaurant_commission_contracts | Google Sheets | contract_id |
| courier_shifts_incentives | Google Sheets | shift_id |
| support_refunds_disputes | Google Sheets | ticket_id |
| marketing_campaigns_promos | Google Sheets | campaign_promo_id |

The IDs in S3 files and Google Sheets help identify records. However, these sources do not enforce PostgreSQL-style primary-key rules. The same ID may appear more than once in RAW.

### How data from different sources connects

| Dataset | Related dataset or table | Column they share |
|---|---|---|
| app_events | users | user_id |
| app_events | restaurants | restaurant_id |
| app_events | orders | order_id |
| driver_gps_pings | couriers | courier_id |
| driver_gps_pings | orders | order_id |
| restaurant_commission_contracts | restaurants | restaurant_id |
| courier_shifts_incentives | couriers | courier_id |
| support_refunds_disputes | orders | order_id |
| marketing_campaigns_promos | orders | promo_code |
| marketing_campaigns_promos | app_events | promo_code |

**Blue solid lines:** Show foreign-key relationships that PostgreSQL enforces.

**Yellow dashed lines:** Show columns that can be used to match records from different data sources. PostgreSQL does not enforce these cross-source relationships.

The dashed lines do not say how many records can match or whether every match is required. We must check the data and business rules to establish that. A line also does not necessarily mean that a dbt model currently performs that join.

### What I noticed about the source data

- **Repeated GPS pings:** RAW contained 80,073 GPS records but only 79,241 different ping IDs. I kept the 832 extra versions in RAW and removed the extra versions when preparing the final GPS data.
- **Unmatched support tickets:** 220 support tickets had order IDs that did not match an order. I kept those tickets and marked them as unmatched instead of making up a relationship.
- **Promo codes:** The same promo code may match different campaigns. We need to check the code, campaign dates and other promotion rules to find the correct match. A promo code is not a verified unique primary-key or foreign-key relationship here.
- **Commission contracts and courier shifts:** A restaurant or courier can have more than one related contract or shift. We check the relevant dates and times, along with the business rules, to find the correct record for an order.
- **App sessions and menu items:** The inspected source datasets do not have separate session or product/menu tables. Session IDs appear in app events, and food item information appears in order items. I did not invent source tables that do not exist.

## How the ERDs differ from the warehouse design

These ERDs describe the original source data and its relationships. The dimensional model describes the facts and dimensions created for analysis in the warehouse. dbt lineage shows how data moves from sources through the dbt models to the final outputs.

The dimensional model, reporting marts and dbt lineage are documented separately.
