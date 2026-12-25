# CDEBite | Unified Food Delivery Data Platform

CDEBite is a data platform for a food delivery business. It brings data from three different places into one Snowflake database, cleans it, connects related records and makes it ready for business reports.

**Built by:** Salome Gabriel (Sallie25) — Consulting Data Engineer

**Project scope:** CDEBite is a food delivery company headquartered in Lisbon, Portugal. It connects customers, restaurants and delivery couriers across Lisbon, Porto, Braga and Coimbra.

**Project results recorded:** December 2026.

| 12 datasets | 235,793 raw rows | 77 Parquet files | 43 project dbt models | 15 business metrics |
|---|---|---|---|---|

## Table of contents

- [Business problem](#business-problem)
- [Architecture](#architecture)
- [Technology stack](#technology-stack)
- [Data sources and profiling](#data-sources-and-profiling)
- [Data cleaning and transformation](#data-cleaning-and-transformation)
- [Warehouse and dimensional modeling](#warehouse-and-dimensional-modeling)
- [Incremental ingestion and orchestration](#incremental-ingestion-and-orchestration)
- [Data quality and validation](#data-quality-and-validation)
- [Business insights](#business-insights)
- [Repository structure](#repository-structure)
- [Setup and reproduction](#setup-and-reproduction)
- [CI/CD and published image](#cicd-and-published-image)
- [Security and limitations](#security-and-limitations)
- [Supporting documentation](#supporting-documentation)

## Business problem

CDEBite is a food delivery business. Customers use an app to order food from restaurants, and couriers deliver it to them.

The business keeps its information in three different places: a PostgreSQL database, files in AWS S3 and Google Sheets. Because the information is spread out, it is hard to answer important business questions.

| Business question | How this project helps |
|---|---|
| How much money does CDEBite make or spend on orders? | Brings together payments, refunds, restaurant commissions and estimated courier costs for each order. |
| Why do some deliveries take longer than others? | Calculates food preparation and delivery times and makes courier location data available for analysis. |
| Are marketing campaigns and promo codes effective? | Groups app activities into sessions, tracks the steps customers take towards placing an order, and supports analysis of promo code use and repeat orders. |
| Can the different teams trust the same numbers? | Cleans data, removes repeated versions from the final models, checks the results and defines shared business metrics. |

The goal is to give the Finance, Operations and Marketing teams one place to get reliable information for making decisions.

Read the [project brief](docs/project_description.md) for the original requirements.

## Architecture

![CDEBite implemented architecture](docs/CDEBITE_architecture.png)

[Architecture explanation](docs/ARCHITECTURE.md)

An architecture diagram is a picture showing the parts of a system and how they work together.

I used the ELT method: **Extract, Load and Transform**. This means I collect data, store and load it into Snowflake, and then clean and organise it.

Here is how the system works from beginning to end:

1. Airflow starts three Python tasks at the same time to collect data from PostgreSQL, S3 and Google Sheets.
2. The Python scripts save the collected data as Parquet files in one AWS S3 bucket in Stockholm, Sweden (`eu-north-1`). Parquet is a file format that stores data by column and is useful for analytics.
3. Snowflake uses an external stage (a pointer to the S3 files) and a storage integration (a secure way to access S3 without putting AWS keys in SQL). A Python loader sends `COPY INTO` commands to Snowflake to load the files into RAW tables.
4. dbt tells Snowflake which SQL statements to run. The statements clean the data in STAGING, combine and prepare it in INTERMEDIATE, and build business-ready tables in MARTS.
5. dbt snapshots keep older versions of restaurant and commission contract records. Elementary helps track data tests and pipeline runs.
6. The dbt semantic layer defines how business metrics should be calculated. MetricFlow and SQL can then use those definitions to answer business questions.

**Where the tools run:** Airflow and Python run on my laptop using Docker. Amazon S3 stores the files in the cloud. Snowflake runs the SQL in its cloud virtual warehouse, not on my laptop.

The source S3 files are in Frankfurt, the destination S3 bucket is in Stockholm, and Snowflake is hosted on AWS in Cape Town. Airflow also has its own PostgreSQL database for tracking jobs, which is separate from the Supabase database containing business data.

## Technology stack

| Tool | What it does and why I used it |
|---|---|
| Python 3.13, uv | Python collects and loads data. uv installs the project's required Python packages using a lockfile so the same versions can be installed again. |
| psycopg | Connects Python to PostgreSQL so the extractor can read the source data. |
| boto3, PyArrow | boto3 connects Python to AWS. PyArrow helps read and write Parquet files. |
| Google Sheets API | Allows Python to read the business spreadsheets automatically. |
| Amazon S3 | Stores the raw files in the cloud so they can be loaded again if needed. |
| Snowflake | Stores the data and runs SQL for analysis. Its compute power can be turned off separately from its storage. |
| dbt Core 1.12.8, dbt-snowflake 1.12.6 | Organises SQL models, tests, snapshots and metrics so the steps used to prepare the data are repeatable. |
| Elementary | Tracks dbt test results and model runs so data problems are easier to find. |
| MetricFlow | Runs queries using the metric definitions in dbt, so people can calculate metrics the same way. |
| Apache Airflow 3.4.0 | Schedules the pipeline, runs independent tasks together, waits for earlier tasks, and retries failed tasks. |
| PostgreSQL 16, Redis 7.2 | PostgreSQL stores Airflow's task and run information. Redis helps send tasks to the Celery workers. |
| Docker, Docker Compose | Packages the application and runs the services together in a consistent environment. |
| Terraform | Creates and manages cloud resources with code, including the saved record of those resources (Terraform state). |
| GitHub Actions, GHCR | Automatically checks changes, builds the Docker image and publishes it to GitHub Container Registry (GHCR). |
| Ruff, pytest | Ruff checks Python code for style and other issues. pytest runs automated tests. |
| Draw.io | Creates editable architecture, relationship, dimensional model and data flow diagrams. |

## Data sources and profiling

Data profiling means looking closely at the original data before cleaning it. I wrote Python scripts to check the tables, column names, data types (such as text, numbers and dates), row counts, missing values and information about the Parquet files.

In PostgreSQL, I confirmed six business tables, six primary keys (one unique identifier per table), five foreign keys (links to other tables) and a rule that prevents duplicate email addresses. I inspected Google Sheets separately because spreadsheets do not enforce the same database rules.

### Source inventory

These are the row counts recorded when I checked the running pipeline. They may change when the source data changes.

| Source system | Dataset | RAW rows |
|---|---|---:|
| Supabase PostgreSQL | users | 2,000 |
| Supabase PostgreSQL | restaurants | 120 |
| Supabase PostgreSQL | couriers | 150 |
| Supabase PostgreSQL | orders | 15,500 |
| Supabase PostgreSQL | order_items | 38,754 |
| Supabase PostgreSQL | payments | 17,327 |
| AWS S3 Parquet | app_events | 77,490 |
| AWS S3 Parquet | driver_gps_pings | 80,073 |
| Google Sheets | restaurant_commission_contracts | 240 |
| Google Sheets | courier_shifts_incentives | 3,472 |
| Google Sheets | support_refunds_disputes | 662 |
| Google Sheets | marketing_campaigns_promos | 5 |
| **Total** | **12 datasets** | **235,793** |

### What profiling and validation revealed

| What I found | Why this matters |
|---|---|
| PostgreSQL uses UUIDs (unique IDs) and decimal numbers for money. Some fields, such as courier assignments and delivery times, can be empty. | We must keep the original IDs, exact money values and genuinely missing information. |
| There were 17,327 payment records for 15,500 orders. One order may also contain several food items. | We must not count every payment attempt or item as a separate order, or count failed payments as money received. |
| Some spreadsheet values were stored as text, even when they represented dates, percentages or money. | We need to convert them into the correct data types before doing calculations. |
| There were 80,073 GPS rows but only 79,241 different ping IDs. | The 832 extra versions could make courier activity look higher than it really is. |
| 220 of the 662 support tickets had order IDs that did not match any order in the data. | We must not link those tickets or refunds to an unrelated order. |
| Restaurant commission contracts and courier shift payments depend on dates or times. | We must check when an order happened, not just the restaurant or courier ID. |
| A promo code may belong to more than one campaign. | We must check the campaign's dates and other rules before deciding which promotion applies. |
| App events record individual actions, not whole visits to the app. | We need to group events by session ID to study how a visit progresses. |

I also added rules to detect extra spaces, mixed letter case, blank text, failed conversions, repeated file loads and events arriving late. These rules help prevent problems; they do not mean every possible problem was found during profiling.

I did not edit the original source data.

## Data cleaning and transformation

I kept the original values and repeated versions in RAW so I could check what was received from the sources later. All cleaning happens in dbt after loading the data into Snowflake.

| What needed cleaning or changing | What I did |
|---|---|
| Extra spaces | Used `TRIM` to remove spaces around IDs, names, emails, phone numbers and selected text fields. |
| Blank text | Used `NULLIF(TRIM(value), '')` to turn empty strings into NULL (missing value). |
| Mixed uppercase and lowercase letters | Made fields such as email, city, status, vehicle, cuisine and platform lowercase. Made currency codes uppercase. |
| IDs | Cleaned the ID text without making up new IDs or relationships. Preserved the original UUID identifiers. |
| Spreadsheet amounts and rates | Used `TRY_TO_DECIMAL(..., 18, 4)` to turn text into decimal numbers for commissions, fees, refunds, discounts, minimum subtotals and courier rates. |
| Spreadsheet dates and times | Used `TRY_TO_DATE` and `TRY_TO_TIMESTAMP_NTZ` to convert dates and times in contracts, campaigns, shifts and support records. |
| Failed conversions | Kept the original `*_raw` fields so tests could detect values that could not be converted. The conversion test passed in the recorded build. |
| Missing optional values | Kept NULL for missing courier assignments, order times or costs instead of guessing their values. |
| Repeated source IDs | Selected one current version per business ID in the intermediate models. Kept source record counts and earlier versions in RAW for checking. |
| Repeated GPS pings | Removed extra versions from the final GPS flow using ping IDs. The final GPS fact has 79,241 unique pings. |
| Payment retries | Grouped payment attempts by order ID and kept successful and failed payments separate. Kept currency information so amounts in different currencies are not added together incorrectly. |
| Support refunds | Linked support tickets to orders using order IDs. Kept unmatched tickets and marked them with `is_order_matched`. Did not add unmatched refunds to order totals. |
| Orders with several related rows | Summarised order items, payments and refunds before joining them to orders, so the final order table still has one row per order. |
| Commission and courier costs | Matched contracts and shifts using IDs and the relevant dates or times. Kept match counts and missing cost estimates visible. |
| Delivery times | Calculated preparation time, travel time and total delivery time from order timestamps. |
| App sessions | Grouped app events into sessions and calculated steps, flags and event counts for the marketing funnel (the steps a user takes towards completing an order). |
| History | Used Slowly Changing Dimension Type 2 (SCD Type 2) snapshots to keep old and new versions of restaurant and commission records. |

The extraction and loading steps also save extra information about each record, including when it was loaded, the original S3 object key and last modified time, the source filename, row number and file content key. This information is called metadata. It helps us trace records and avoid processing the same data unnecessarily.

See the [staging models](dbt/cdebite/models/staging/), [intermediate models](dbt/cdebite/models/intermediate/) and [mart models](dbt/cdebite/models/marts/) for the exact SQL.

## Warehouse and dimensional modeling

Snowflake database: `CDEBITE_DB`.

Compute warehouse: `CDEBITE_WH` (X-Small, automatically pauses after 60 seconds of inactivity to reduce idle compute costs).

A schema is like a folder inside a database. I used different schemas to separate the stages of data preparation.

| Schema | What it contains |
|---|---|
| RAW | 12 original datasets, with information about their files and loads. |
| CONTROL | Information used to track loading and processing. |
| STAGING | 12 models that clean values and make data types consistent. |
| INTERMEDIATE | 18 models that keep current records, group related rows and apply business rules. |
| MARTS | 13 models containing facts, dimensions and business reports. |
| SNAPSHOTS | 2 SCD Type 2 snapshots that keep record history. |
| ELEMENTARY | Tables managed by Elementary to help track dbt runs and data quality. |

The project has 43 dbt models of its own and 30 models installed by the Elementary package (73 models in total). It also has two snapshots, two semantic models and 15 business metrics.

### Fact and dimension design

A **fact table** records something that happened, such as an order or a GPS ping. A **dimension table** gives more details about the people, places or dates connected to those activities.

The **grain** of a table means what one row represents. For example, one row in `fct_orders` represents one order, even if that order contains five food items.

| Fact | What one row represents | Recorded rows |
|---|---|---:|
| fct_orders | One order | 15,500 |
| fct_driver_gps_pings | One unique GPS ping | 79,241 |
| fct_app_sessions | One app session | 15,500 |
| fct_support_tickets | One support ticket | 662 |

The dimensions are `dim_users`, `dim_restaurants`, `dim_couriers`, `dim_campaigns`, `dim_date` and `dim_metric_date`.

The reporting tables are `mart_daily_restaurant_performance`, `mart_marketing_funnel` and `mart_promo_performance`.

`restaurant_snapshot` and `restaurant_commission_snapshot` keep historical versions. `dim_metric_date` is a separate calendar table (time spine) for date-based metric queries.

The source ERDs show how records relate to each other. The dbt lineage diagrams show which models read data from other models. These are not the same thing.

One order can have many GPS pings or support tickets. Summarise those records before combining them with orders when calculating order totals. Otherwise, the same order could be counted several times.

- [Source ERDs](docs/ERD.md)
- [Dimensional model and reporting marts](docs/DIMENSIONAL_MODEL.md)
- [dbt lineage — 55 distinct direct dependencies](docs/DBT_LINEAGE.md)

### Data dictionary

The [complete data dictionary](docs/DATA_DICTIONARY.md) is a guide to the tables and columns. It covers **57 business objects and 831 column entries** in RAW, STAGING, INTERMEDIATE, MARTS and SNAPSHOTS.

It explains what columns mean, their Snowflake data types, whether they can contain NULL, what each table row represents, the keys, load information and metric definitions. Internal Elementary and CONTROL tables are not part of this business dictionary.

It also explains the difference between keys checked by dbt tests and keys enforced by a database. The dictionary should be updated whenever the SQL models or YAML definitions change.

## Incremental ingestion and orchestration

**Incremental ingestion** means collecting only new or changed data instead of collecting everything again on every run.

**Idempotency** means running the same pipeline again with unchanged inputs should not create unwanted duplicate data or change the final counts.

| Where data comes from or goes | How the pipeline handles repeat runs |
|---|---|
| PostgreSQL | Saves a watermark (a bookmark of the last processed timestamp) and uses it to collect new or updated records. |
| Source S3 | Looks for new files and keeps information about the original objects. |
| Google Sheets | Calculates a content hash (a digital fingerprint of the sheet). If the fingerprint is unchanged, the sheet is not uploaded again. |
| Snowflake RAW | Uses file-aware `COPY INTO` loading and load information to help avoid loading the same files again. |
| dbt marts | Updates or adds GPS and app-session facts using their unique IDs. |

The extractor checks for changes by reading the source at intervals (polling). It does not read PostgreSQL's database change logs. Deletions and every possible case of late-arriving data have not been tested.

### How Airflow runs the pipeline

The Airflow DAG (task workflow) is called `cdebite_data_pipeline`. It runs daily at **06:00 WAT**. CeleryExecutor helps send tasks to workers so the three extraction tasks can run at the same time.

```mermaid
flowchart LR
    A[start_pipeline] --> B[extract_postgres]
    A --> C[extract_s3]
    A --> D[extract_google_sheets]
    B --> E[load_snowflake_raw]
    C --> E
    D --> E
    E --> F[run_dbt_build]
    F --> G[pipeline_completed]
```

The Snowflake load waits until all three extraction tasks succeed. dbt starts only after loading finishes. The pipeline is marked complete when dbt succeeds.

I configured Airflow to retry failed tasks twice, wait three minutes between retries and allow only one pipeline run at a time.

If a task still fails after all its retries, Airflow records the failure in its logs and sends an email through Gmail SMTP. The email includes the pipeline name, failed task name, run ID and failure status.

### Failure Notifications

I used Airflow's SMTP notifier to send automatic email alerts when a task fails.

To enable email notifications:

1. Enable two-step verification on your Gmail account.
2. Generate a Google app password.
3. Open Airflow and go to Admin > Connections.
4. Create an SMTP connection named `cdebite_smtp`.
5. Use `smtp.gmail.com` as the host and `587` as the port.
6. Enter your Gmail address and generated app password.
7. Enable STARTTLS by turning Disable SSL on and leaving Disable TLS off.
8. Set the From email to your sending Gmail address.
9. Create an Airflow variable named `cdebite_alert_email` containing the email address that should receive failure notifications.

Make sure Airflow's Fernet encryption is configured before storing credentials. Never commit app passwords or other credentials to GitHub.

#### Testing Results

On 25 December 2026, I tested the notification system using a separate temporary DAG.

| Test | Result |
|---|---|
| Send a normal test email | Passed |
| Deliberately fail a safe test task | Passed |
| Retry the failed task twice | Passed |
| Receive an automatic failure email | Passed |
| Run the updated production pipeline | All 7 tasks passed in 64 seconds |
| Verify the updated Docker image in GHCR | Passed |

The temporary failure test used a 15-second retry delay to make testing faster. The production pipeline retains its original three-minute retry delay.

The notification system works while Airflow is running. If Airflow itself stops working or my laptop is switched off, a separate external monitoring system is needed to detect that problem.

Airflow must stay running on the laptop for the daily schedule to work.

## Data quality and validation

I ran checks to make sure the Python code, cloud configuration, data pipeline and final tables worked as expected.

| Check | Recorded result |
|---|---|
| Python code checks | Ruff passed. |
| Python tests | 14 passed; one test that needs live AWS access was intentionally skipped. |
| Terraform | Formatting and validation passed in GitHub Actions for all four Terraform folders. |
| dbt parse | Passed in GitHub Actions without using live warehouse credentials. It checks whether dbt can read and understand the project. |
| dbt build | 165 data tests were found; there were two known warnings and no errors. |
| dbt build summary (project selection) | 210 passed, 2 warnings, 0 errors, 0 skipped, 212 total results (includes models, snapshots and other build resources, not only tests). |
| Source and warehouse counts | 12 RAW tables, 235,793 rows and 77 Parquet files. |
| Unique fact IDs | Orders: 15,500 out of 15,500; GPS pings: 79,241 out of 79,241; sessions: 15,500 out of 15,500. |
| Repeated pipeline runs | RAW row counts and unique fact counts stayed the same when source data did not change. |
| Scheduled Airflow run | Finished successfully in 1 minute 7 seconds. |
| Published GHCR image | All seven DAG tasks passed in 1 minute 35 seconds. |

Two warnings were kept visible because they describe real data problems: 832 extra GPS versions and 220 support tickets with unmatched order IDs. I handled them in the later dbt models while keeping the original RAW rows.

A warning does not stop this build, but it tells us something needs attention. A successful build does not mean every source value is correct.

I used dbt tests to check for duplicate IDs, required values, links between tables and allowed values (such as order statuses). I also wrote custom tests to check that staging keeps the expected rows and that spreadsheet values can be converted to the right data types. Elementary helps keep records of tests and runs.

## Business insights

These results were recorded on 23 December 2026. They describe the data used in the warehouse validation; they are not confirmed to be October-only results.

| Metric | Observed value |
|---|---:|
| Total orders | 15,500 |
| Delivered orders | 12,402 |
| Cancelled orders | 1,098 |
| Delivery completion rate | 80.01% |
| Cancellation rate | 7.08% |
| Successful EUR payments | €1,104,276.18 |
| Average delivered order value | 76.38 |
| Average delivery duration | 47.86 minutes |
| Estimated contribution before peak bonuses | -103,387.31 |
| Orders with contribution estimate | 2,261 |
| Contribution coverage | 18.23% |
| App sessions | 15,500 |
| App-open sessions | 15,495 |
| Converted sessions | 15,495 |
| Modeled conversion rate | 100% |

### What the results mean and what management should do

- **Finance:** The estimated contribution is negative, but costs could only be estimated for 2,261 delivered orders (18.23%). This is not the profit or loss for the whole company, and peak bonuses are not included. Check missing courier shifts and commission contracts, and compare estimated costs with actual costs.
- **Operations:** Average delivery duration was 47.86 minutes. Compare food preparation time and travel time by restaurant, city and time of day to find where delays occur. There was no stated delivery-time target, so the average alone does not prove that deliveries were late.
- **Marketing:** The calculated conversion rate was 100%. Check that app events are being collected correctly and that visits where users leave without completing an order are included. Also check promotion dates and rules before judging campaign success.
- **Support and payments:** Correct the 220 unmatched order IDs. Only link refunds to orders when the match is valid. Failed payment attempts are not money received.

I obtained SQL results for all 15 metrics. Twelve matched the earlier results available for comparison. I still need the exact earlier MetricFlow results for the other three to check both methods fully.

See [KPI validation, SQL and recommendations](docs/KPI_VALIDATION.md) for the calculation rules, test results and limitations.

## Repository structure

These are the main folders and files in the repository. Generated files and private credentials are not shown.

```text
.
├── .github/workflows/           # Automated checks and Docker image publishing
├── airflow/
│   └── dags/cdebite_pipeline.py # Airflow task workflow
├── dbt/cdebite/
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   ├── snapshots/
│   ├── tests/
│   ├── macros/
│   └── dbt_project.yml
├── docs/                        # Technical and business documentation
├── scripts/
│   ├── dbt_auth.sh               # dbt authentication helper
│   └── load_snowflake.py         # Standalone warehouse loader
├── src/cdebite/
│   ├── config/                  # Settings and dataset registry
│   ├── extractors/              # PostgreSQL, S3, Google Sheets
│   ├── loaders/                 # S3 and Snowflake loading
│   ├── profiling/               # Checking the source data and files
│   └── utils/                   # Connections and data bookmarks
├── terraform/
│   ├── state_bucket/
│   ├── aws/
│   ├── google/
│   └── snowflake/
├── tests/
├── .env.example
├── .dockerignore
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
└── README.md
```

## Setup and reproduction

This section explains how to set up and run the project on Linux. To run it on a new computer or cloud account, you need your own approved access to the source data, AWS, Google and Snowflake. You must also set up permissions, Terraform storage settings, credentials and local file paths. Cloning the repository alone is not enough to run the project.

### 1. Prerequisites and clone

Install Git, uv (Python 3.13), Terraform, AWS CLI, Docker Engine and Docker Compose. You need permission to read the original capstone data; cloning this repository does not give you that permission.

```bash
git clone https://github.com/Sallie25/CDEbite-food-delivery-unified-data-platform.git
cd CDEbite-food-delivery-unified-data-platform

uv sync --locked
```

Create the local settings file if it does not exist. The second command allows only your user account to read or write it:

```bash
test -e .env || cp .env.example .env
chmod 600 .env
```

Use [the environment template](.env.example), [settings](src/cdebite/config/settings.py) and the Docker Compose configuration to see which settings and file paths you need. Fill them in with values from your own approved environment.

| Configuration | Requirement |
|---|---|
| Source AWS profile | Permission to read the source S3 files and the SSM parameter; the profile I used was `cde-source` |
| Target AWS profile | Permission to access the destination S3 bucket, Terraform state and related resources; the profile I used was `personal-target` |
| Supabase | Get the source database login details securely from AWS SSM Parameter Store; use the official TLS certificate to verify the database. |
| Google | Copy the four sheets into a private Google account, share them with the service account and supply its credentials file. |
| Snowflake loader | Set the Snowflake account, warehouse, database, RAW schema, loader user and role, encrypted private key and passphrase. |
| dbt | Use a separate Snowflake user and role for dbt, with a private key, passphrase and local `dbt/cdebite/profiles.yml` |
| Airflow | Create a private `airflow/.env` containing settings, your Linux user ID (UID), project folder and Fernet key (used to protect sensitive Airflow values). |

Never commit login details, private keys, passphrases or Terraform state files to Git. Update Docker's mounted folder and file paths to match the new computer. Do not display the full Docker Compose settings or environment if they contain secrets.

First, check that you can read the original data sources. These commands inspect the source data:

```bash
aws configure list-profiles

uv run python -m cdebite.profiling.inspect_postgres
uv run python -m cdebite.profiling.postgres_profiler
uv run python -m cdebite.profiling.inspect_google_sheets
uv run python -m cdebite.profiling.s3_profiler
```

### 2. Provision the cloud infrastructure (new authorized deployment only)

If your cloud resources already exist and have the correct settings, you do not need to run Terraform again just to run the data pipeline.

Each Terraform folder has a different job:

1. `terraform/state_bucket/` — create the secure S3 bucket that keeps Terraform's record of resources, and move the state to that bucket when needed.
2. `terraform/aws/` — create the destination S3 bucket and AWS IAM permissions that allow Snowflake to read it.
3. `terraform/google/` — create the Google service account and share the private sheets with it.
4. `terraform/snowflake/` — create the Snowflake storage integration, database, schemas, compute warehouse, service users, roles, stages and permissions.

For a new setup, fill in the bucket names, Terraform state storage settings, cloud region, project variables and credentials for each folder. AWS needs to trust the correct Snowflake identity before Snowflake can read the files. First create the required IAM role and storage integration, get the AWS identity and external ID provided by Snowflake, update the approved AWS trust settings, and check that Snowflake can read its external stage.

In my setup, an AWS organisation policy also needed an approved exception for the specific Snowflake read role. Do not give wider permissions just to get around a policy.

After creating the required resources and state storage for a folder, run these commands to prepare and check the Terraform code and view its proposed changes:

```bash
# Example from the repository root; repeat in the relevant directory.
cd terraform/aws

terraform init
terraform fmt -check
terraform validate
terraform plan
```

Read the plan and check what the changes may cost before running `terraform apply`. Follow the order above and adjust the setup and trust settings to your own accounts. Never apply changes to someone else's resources or copy a live Terraform state file into a new account.

Return to the project root before application commands.

### 3. Run the pipeline components manually (optional)

These commands need working access to the cloud services and source data. They actually read and load data, so do not run them while Airflow is already running this pipeline.

```bash
uv run python -m cdebite.extractors.postgres_extractor
uv run python -m cdebite.extractors.s3_extractor
uv run python -m cdebite.extractors.google_sheets_extractor

uv run python scripts/load_snowflake.py
```

Set up the dbt connection profile and login details using the project's `scripts/dbt_auth.sh` helper. Read the script before using it. Then run these commands in the dbt folder to install packages, test the connection, check the project and build the models:

```bash
cd dbt/cdebite

uv run dbt deps
uv run dbt debug --profiles-dir .
uv run dbt parse --profiles-dir .
uv run dbt build --select package:cdebite --profiles-dir .
```

To open dbt's documentation and see which models depend on each other:

```bash
uv run dbt docs generate --profiles-dir .
uv run dbt docs serve --profiles-dir .
```

MetricFlow runs in a separate Python environment from the main Python 3.13 application. I used Python 3.12 when testing MetricFlow. The SQL queries for checking the metrics are in [KPI validation](docs/KPI_VALIDATION.md).

### 4. Run through Airflow and Docker

From the main project folder, prepare Airflow's private settings file and folders. For a new setup, enter your Linux user ID, project folder and a new Fernet key. For an existing setup, keep the original Fernet key and Airflow database. Make sure Docker uses the correct local files for settings and secrets.

```bash
mkdir -p airflow/dags airflow/config airflow/logs airflow/plugins

docker compose --env-file airflow/.env config --quiet
docker compose --env-file airflow/.env build airflow-worker

# Initialize the metadata database for a new deployment.
docker compose --env-file airflow/.env up airflow-init

docker compose --env-file airflow/.env up -d
docker compose --env-file airflow/.env ps
```

Open [Airflow](http://localhost:8082), sign in with your private Airflow login, find `cdebite_data_pipeline` and start a run. Confirm that all seven tasks succeed. Turn on the daily schedule only when everything is ready.

Use the SQL checks in the [GHCR runbook](docs/GHCR_IMAGE_DEMO_RUNBOOK.md) and [KPI report](docs/KPI_VALIDATION.md) to confirm the Snowflake results. Pause the DAG when you do not want it to start new scheduled runs.

### 5. Development checks

From the repository root:

```bash
uv run ruff check src/ tests/ scripts/ airflow/dags/
uv run pytest -q -rs tests/
terraform fmt -check -recursive terraform/
```

The live AWS test is skipped unless you specifically turn it on. If you enable it, use a separate test environment where you have permission.

## CI/CD and published image

CI/CD stands for Continuous Integration and Continuous Delivery. CI means automatically checking the project when code changes. CD means building and making the checked application image available for use.

GitHub Actions automatically runs Ruff, pytest, dbt parse, Terraform formatting and validation in four folders, and checks for accidentally committed secrets. When the checks pass, it builds the Airflow Docker image and runs smoke tests (quick checks to see whether the packaged application works). The image is published from the main branch to GitHub Container Registry (GHCR).

The Docker image contains the Python code, loader, dbt project and Airflow DAG. The application uses its own uv Python environment, separate from Airflow's Python environment. Login details and keys are supplied only when the containers run; they are not saved inside the image.

| Artifact | Value |
|---|---|
| Registry image | `ghcr.io/sallie25/cdebite-airflow` |
| Tag of the image I tested successfully | `8b88310266c968cd5050b70f7052c7370e02279d` |
| Digest (unique checksum) of the tested image | `sha256:31928d49f7a149430e88669f94f6373a8ee68d424d4b001ec1bfb22e48ab688d` |

[View GitHub Actions](https://github.com/Sallie25/CDEbite-food-delivery-unified-data-platform/actions)

To download the exact version of the image that I tested:

```bash
docker pull ghcr.io/sallie25/cdebite-airflow:8b88310266c968cd5050b70f7052c7370e02279d
```

The [published image deployment and validation runbook](docs/GHCR_IMAGE_DEMO_RUNBOOK.md) is a step-by-step guide. It shows how to check the downloaded image, use a temporary Docker Compose configuration to run the DAG and loader from the image, keep the existing Airflow database safe, check the Snowflake results and return to the original setup.

This test passed in the environment I had already set up. I have not yet tested the image on a completely new computer.

## Security and limitations

**How I protected the system and data**

- I used separate AWS profiles for the source and destination. The PostgreSQL connection gets its login details from AWS SSM Parameter Store, checks the server's TLS certificate and performs read-only transactions.
- Terraform manages the cloud resources and saves its state in S3. Snowflake uses a storage integration to access staged files instead of putting AWS keys inside SQL statements.
- I used separate Snowflake service users and roles for loading and transforming data. They authenticate using encrypted RSA private keys.
- I kept private login details out of the Docker image and Git repository. The automated secret check passed, but that does not prove the project has no exposed secrets or security weaknesses.
- Access to personal IDs, contact details, locations and payment references should be limited to people who need them. I left customer contact details out of the user dimension.
- I configured Snowflake's compute warehouse to pause automatically when it is not being used, to reduce idle compute costs.

**What I would improve next**

- Move Airflow from my laptop to an always-on cloud server so the pipeline can run even when my laptop is switched off.
- Add an independent monitoring system that sends alerts when Airflow itself becomes unavailable.
- Test how the production pipeline recovers from unexpected service outages and interrupted data loads.
- I tested repeat runs with unchanged data. I still need to test new and updated records, records that arrive late, deleted records and historical snapshot changes under controlled conditions.
- The Docker image built successfully, package checks and smoke tests passed, and I fixed a system package issue. A complete security scan of the image did not finish successfully, so I cannot claim that all image vulnerabilities have been checked.
- Some initial Terraform setup steps needed administrator access. For a live business deployment, reduce permissions further and keep runtime passphrases in a managed secret store.
- Fix missing cost matches and unmatched support order IDs before using the estimates to judge the whole company's profit. Check whether the unusually high app conversion rate is accurate.
- The prepared tables can be used by Business Intelligence (BI) tools to build reports and dashboards. I did not build an interactive dashboard because it was not required by the original project brief.

## Supporting documentation

| Document | Contents |
|---|---|
| [Project brief](docs/project_description.md) | Original business scenario and deliverables |
| [Simplified project brief](docs/SIMPLIFIED_PROJECT_BRIEF.md) | Project requirements explained in simple English |
| [Architecture](docs/ARCHITECTURE.md) | How data moves, where tools run and why I chose them |
| [Source ERDs](docs/ERD.md) | PostgreSQL table rules and how data from different sources connects |
| [Dimensional model](docs/DIMENSIONAL_MODEL.md) | What one row means in each fact, dimensions, reports and metric definitions |
| [dbt lineage](docs/DBT_LINEAGE.md) | Which sources and models each dbt model reads |
| [Data dictionary](docs/DATA_DICTIONARY.md) | 831 column entries, data types, meanings and keys |
| [KPI validation](docs/KPI_VALIDATION.md) | Metric calculations, results, limitations and recommendations |
| [GHCR deployment runbook](docs/GHCR_IMAGE_DEMO_RUNBOOK.md) | How to download and run the published image, check results and restore the original setup |
| [Project tracker](docs/PROJECT_TRACKER.md) | Original project plan and progress |
| [Capstone Project Presentation](docs/CDEBITE_CAPSTONE_PRESENTATION.pptx) | Editable PowerPoint slides |
| [Capstone Project Presentation](docs/CDEBITE_CAPSTONE_PRESENTATION.pdf) | PDF version for reading |

---

Built by Salome Gabriel as a data engineering capstone project.