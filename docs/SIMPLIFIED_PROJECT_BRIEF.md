# CDEBite | Project Brief in Simple English

> This is a plain-English guide to the updated official capstone project brief. It is not a replacement for the instructor's official requirements. See [the official project brief](project_description.md).

## 1. About the client

- **Client:** CDEBite
- **Headquarters:** Lisbon, Portugal
- **My role:** Consulting Data Engineer
- **Business:** On-demand food delivery
- **Operating cities:** Lisbon, Porto, Braga and Coimbra, Portugal

CDEBite connects people who want to order food with restaurants and couriers who deliver the food.

As more people started using the service, the company began collecting more data. However, its data is stored in different places and is not connected properly. This makes it difficult for the business to understand what is working and what needs improvement.

## 2. Business problems

| Problem | What this means in simple English |
|---|---|
| Unclear order profitability | The company cannot easily tell how much money it makes or spends on each order because payments, discounts, restaurant commissions, courier pay, bonuses and refunds are stored separately. |
| Unexplained delivery delays | When an order is late or cancelled, the company cannot easily tell whether the restaurant took too long to prepare the food, the courier took too long to deliver it, there were not enough couriers working, or traffic or busy periods caused delays. |
| Unclear marketing performance | The marketing team cannot easily tell which promo codes encourage customers to order again, or where users stop before completing an order in the app. |
| Unreliable data and reporting | Duplicate records, inconsistent spreadsheet formats, late-arriving data and changing contract terms can cause different teams to get different answers from the same business data. |

## 3. Project objective

Build one data platform that collects data from all three source systems, stores it in the cloud, cleans it, connects related records and prepares it for business analysis.

The final data should be easy for analysts, management and other users, including machine learning teams, to use.

## 4. Data sources

The project uses three source systems. Although the official brief refers to eleven entities, the listed sources contain **12 datasets**: six PostgreSQL tables, two S3 datasets and four Google Sheets.

### A. Supabase PostgreSQL — 6 tables

PostgreSQL is the database where CDEBite stores its daily business activities.

| Table | What it contains | Columns listed in the brief |
|---|---|---|
| Users | Information about customers | user_id (PK), full_name, email, phone_number, city, signup_at, account_status, updated_at |
| Restaurants | Information about restaurants | restaurant_id (PK), restaurant_name, cuisine_type, city, street_address, latitude, longitude, avg_prep_time_mins, is_active, created_at, updated_at |
| Orders | Information about food orders | order_id (PK), user_id, restaurant_id, courier_id, promo_code, order_status, subtotal_amount, delivery_fee, discount_amount, total_amount, placed_at, preparing_at, picked_up_at, delivered_at, cancelled_at, updated_at |
| Order_Items | The individual food items in each order | order_item_id (PK), order_id, item_name, item_category, quantity, unit_price, line_total, created_at |
| Payments | Payment records and payment attempts | payment_id (PK), order_id, payment_method, payment_status, amount, currency, provider_txn_ref, attempt_number, created_at, updated_at |
| Couriers | Information about delivery drivers | courier_id (PK), full_name, phone_number, city, vehicle_type, created_at |

PK means primary key. It identifies a record in a database table.

The database login details are provided through AWS SSM Parameter Store. Use your authorised AWS credentials to access the parameter described in the official project brief.

### B. AWS S3 — 2 datasets

S3 is cloud storage. The data files are saved in Parquet format and organised into folders by year, month and day (partitions).

| Dataset | What it contains | Columns listed in the brief |
|---|---|---|
| App_Events | Actions performed by users in the app, such as browsing or moving towards checkout | event_id (PK), session_id, user_id, order_id, restaurant_id, event_name, event_timestamp, ingested_at, promo_code, device_platform, app_version, city, event_properties (nested JSON/struct), year, month, day |
| Driver_gps_pings | Location and movement information sent by delivery drivers | ping_id (PK), courier_id, order_id, ping_timestamp, received_at, latitude, longitude, speed_kmh, heading_deg, accuracy_m, courier_status, battery_pct, year, month, day |

The official brief labels the event and ping IDs as primary keys. Unlike PostgreSQL, Parquet files do not enforce database primary-key rules, so uniqueness should be checked during profiling and cleaning.

[Source S3 bucket](https://eu-central-1.console.aws.amazon.com/s3/buckets/cde-capstone-project?region=eu-central-1)

Use the Frankfurt AWS region (`eu-central-1`) to access the original AWS data. The pipeline must collect these files programmatically, not depend on downloading them by hand.

### C. Google Sheets — 4 datasets

These spreadsheets contain information maintained by the business teams.

| Spreadsheet | What it contains |
|---|---|
| Restaurant commission contracts | Agreements showing how much commission CDEBite earns from restaurants and when the agreements apply. |
| Courier shifts and incentives | Driver working hours, pay rates and bonus information. |
| Support refunds and disputes | Customer complaints, refunds and other support records. |
| Marketing campaigns and promos | Marketing campaigns, promo codes, discount rules and campaign dates. |

The brief describes the spreadsheets as static datasets. The names and descriptions above reflect the four datasets used in the project.

[Original Google Sheets folder](https://drive.google.com/drive/folders/1-VuHw3Rl40UIm98bS988SdUOSpELzisW?usp=sharing)

Copy the spreadsheets into your own private Google account. Set up a Google service account, give it permission to read the sheets, and use the Google Sheets API to collect the data automatically.

**Important:** Never upload passwords, AWS access keys, private keys or service account credentials to GitHub.

## 5. What the project must include

### A. Data ingestion and raw storage

Data ingestion means collecting data and bringing it into the data platform.

- Write an extraction process for each of the three source systems.
- Store the original, unprocessed data in cloud object storage, such as Amazon S3, Google Cloud Storage or Azure Blob Storage, using Parquet files.
- Save load metadata, such as the time when each record was loaded.
- Look for problems such as inconsistent column names, mixed-case emails, extra spaces, missing values, different date formats, duplicates and late-arriving data.

### B. Data warehouse and modeling

A data warehouse is a central database built for analysing large amounts of data.

- Choose and set up a warehouse such as Snowflake, Redshift or BigQuery.
- Bring together the data from all sources in the warehouse.
- Use dbt to clean, transform and model the data so it is easy to query and use in downstream analytics or machine learning.

### C. Data cleaning and enrichment

- Clean and standardise the data where necessary.
- Connect related records using joins.
- Summarise records using aggregations, such as counts and totals.
- Group records into useful categories where appropriate.
- Check that the final data is accurate and dependable.

### D. Orchestration with Apache Airflow

Orchestration means controlling the order in which each step of the pipeline runs.

Use Airflow to manage the entire workflow:

1. Collect data from the sources and save it in the data lake.
2. Clean and transform the data.
3. Build models that are easy and efficient to query.
4. Test the data and check the results.

The workflow should also follow good engineering practices:

| Requirement | Simple meaning |
|---|---|
| Incremental processing | Collect or process new and changed data instead of repeating all the work each time. |
| Idempotency | Running the same process again with unchanged inputs should not create unwanted duplicates or incorrect results. |
| Retries | Let a failed task try again automatically. |
| Failure notification or alert | Notify the responsible person automatically if a task fails, so they do not have to keep checking the logs. |

### E. Containerisation with Docker

A Docker image is a package containing the application and the software it needs to run.

- Package the project code, including the Python code and Airflow DAG, into a Docker image.
- Publish the image to a cloud container registry, such as Docker Hub or GitHub Container Registry (GHCR).

This helps other people run the same version of the project in a consistent environment.

### F. CI/CD with GitHub Actions or another suitable GitHub-integrated workflow

CI means Continuous Integration. It automatically checks code when changes are made.

CD means Continuous Delivery or Deployment. For this project, the required delivery step is to build the Docker image and publish it to a cloud container registry.

- Set up automated linting (checking code against coding rules).
- Set up an automated Docker image build.
- Push the image to the container registry.

### G. Infrastructure as Code with Terraform

Infrastructure as Code means using code to create and manage cloud resources instead of setting everything up manually in the cloud console.

- Use Terraform to create and manage cloud infrastructure, including IAM permissions, object storage, database or data warehouse resources, and required networking resources.
- Store Terraform state remotely in cloud object storage. Terraform state is the record Terraform uses to remember which resources it manages.

## 6. Bonus task (optional)

Use the prepared data to find useful business insights and recommend what CDEBite can do to improve.

For example:

- Investigate the factors that affect order profitability.
- Study preparation and delivery times.
- Check cancellations and successful deliveries.
- Study app conversion and promotion performance.
- Identify data problems that should be corrected.

The bonus is not a mandatory requirement.

## 7. Submission requirements

Submit a public GitHub repository containing the implemented solution and a well-documented README.

The README should explain:

- The project background and business problems.
- The project folder structure.
- The architecture diagram.
- The tools selected and why they were selected.
- How to set up and run the project.
- Other useful information needed to understand the solution.

Also prepare a PowerPoint or similar presentation explaining the project to management.

**Official submission deadline:** 23 December 2026.

[Official submission form](https://forms.gle/Xb2sibHQgytwELYy6)

Contact the instructors on Slack if clarification is needed. The deadline above is the one stated in the official brief; this guide does not extend it.

---

This plain-English version explains the updated brief shared on 24 December 2026. The official brief remains the source of the requirements.
