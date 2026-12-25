# CDEBite — End-to-end architecture

![CDEBite Architecture](CDEBITE_architecture.png)

[Download the editable Draw.io architecture diagram](CDEBITE_architecture.drawio)

Open the downloaded file in [Draw.io](https://app.diagrams.net/) to view or edit the diagram.

## Architecture overview

This diagram shows how data moves from the three original sources to the final tables and business metrics in Snowflake.

I used Apache Airflow to control when the pipeline tasks run and in what order. Python collects and loads the data. Amazon S3 stores the original data as Parquet files. Snowflake stores the data for analysis and runs the SQL that dbt provides.

Airflow and Python run locally on my laptop using Docker Compose. The S3 storage and Snowflake warehouse run in the cloud.

### Data sources

| Source | Number of datasets | How I collect the data |
|---|---:|---|
| Supabase PostgreSQL | 6 | Python uses psycopg to connect to PostgreSQL. A watermark (a saved bookmark of the last processed timestamp) helps collect new and updated records. |
| AWS S3 | 2 | Python uses boto3 to find and collect new S3 files and prepare the Parquet data. |
| Google Sheets | 4 | Python uses the Google Sheets API to read the spreadsheets. A content hash (a digital fingerprint of the sheet) helps avoid uploading a sheet again when its contents have not changed. |
| **Total** | **12** | |

PostgreSQL contains users, restaurants, orders, order items, payments and couriers.

S3 contains app events and driver GPS pings (location records sent by couriers).

Google Sheets contains restaurant commission contracts, courier shifts and incentives, support refunds and disputes, and marketing campaigns and promotions.

### How data moves through the platform

1. **Start the pipeline:** The Airflow DAG (a group of connected tasks) starts the three Python extraction tasks. These tasks can run at the same time.
2. **Save the raw data:** Python collects the data and saves it as Parquet files in the destination S3 bucket in Stockholm, Sweden (`eu-north-1`).
3. **Load Snowflake:** The local Python loader sends SQL instructions to Snowflake. Snowflake reads the S3 files through external stages and loads them into the RAW tables. An external stage points to the files, and a storage integration allows Snowflake to access them securely.
4. **Clean and model the data:** dbt tells Snowflake how to clean values, remove unwanted repeated versions, join related records and create tables for analysis. This happens in three main layers:
   - **STAGING:** Clean the data and make its format consistent.
   - **INTERMEDIATE:** Keep the current records, combine related data and apply business rules.
   - **MARTS:** Create the final tables that analysts can use to answer business questions.
5. **Keep historical records:** dbt snapshots keep old and new versions of restaurant and commission contract records. This is a separate branch of the data flow. Not every MARTS model depends on a snapshot.
6. **Check data quality:** dbt runs data tests during the build. Elementary records information about model runs and data quality so problems can be investigated.
7. **Make business metrics available:** The dbt semantic layer defines how to calculate business metrics, such as total orders and cancellation rate. MetricFlow queries were tested against Snowflake. An interactive dashboard is a possible future improvement.

## Where each part of the system runs

| Environment | What runs or is stored there |
|---|---|
| Local Docker Compose | Airflow API server, scheduler, DAG processor, Celery worker, triggerer, PostgreSQL metadata database and Redis broker. The Python extractors, Snowflake loader and dbt command-line tool also run in the local environment. |
| AWS cloud | The destination S3 bucket where raw data is stored, access permissions and Terraform state (the saved record of cloud resources managed by Terraform). |
| Snowflake cloud | The storage integration, external stages, RAW and CONTROL schemas, virtual warehouse (SQL compute power), transformed tables, snapshots and Elementary records. |
| GitHub | Project code, automated checks, Docker image building and publishing to GitHub Container Registry (GHCR). |

### Important differences

- Airflow manages the tasks. dbt provides the transformation instructions. Snowflake runs the SQL using its cloud virtual warehouse, not my laptop.
- Airflow uses its own PostgreSQL database to store information about its tasks and runs. This is not the Supabase PostgreSQL database that contains the original food delivery data.
- The original S3 bucket is a data source. The destination S3 bucket belongs to the platform I built and stores the collected raw data.

## Orchestration

The Airflow DAG is named `cdebite_data_pipeline`. It is scheduled to run every day at **06:00 WAT**.

Here is the order of the tasks:

1. Start the pipeline.
2. Extract data from PostgreSQL, S3 and Google Sheets (three tasks can run together).
3. Wait for all three extraction tasks to succeed, then load the data into Snowflake RAW.
4. Run dbt build to transform and test the data.
5. Mark the pipeline as complete.

I configured Airflow to retry a failed task twice, with a three-minute wait between retries. If the task still fails, Airflow records the error in its logs and sends an email notification through Gmail SMTP.

I tested this feature by deliberately failing a separate test task. Airflow retried the task twice and successfully sent an email after the final failure.

### Failure Notification Flow

Airflow sends an automatic email when a task fails after all its retries.

```mermaid
flowchart TD
    A[Airflow task fails] --> B[Retry the task]
    B --> C{Task successful?}
    C -->|Yes| D[Continue the pipeline]
    C -->|No, retries remain| B
    C -->|No, all retries used| E[Failure callback]
    E --> F[Record error in Airflow logs]
    E --> G[Send email through Gmail SMTP]
    G --> H[Data engineer receives alert]
```

The SMTP connection stores the email connection details, while an Airflow variable stores the recipient's email address. No email passwords are stored in the project source code.

This notification system requires Airflow to be running. An independent monitoring service is needed to detect when Airflow itself is unavailable.

Airflow must stay running locally for the daily schedule to work.

## Infrastructure, security and image publishing

- **Terraform:** Creates and manages the AWS, Google and Snowflake cloud resources using code. Its state is stored remotely in S3.
- **Secure access:** I use separate AWS profiles for source and destination access, Google service account credentials and Snowflake RSA key-pair authentication. These private credentials are supplied when the application runs, not stored inside the Docker image or written in this document.
- **Snowflake permissions:** Separate Snowflake pipeline and dbt roles are used for loading and transforming data.
- **GitHub Actions:** Automatically checks Python code and tests, validates Terraform, checks whether dbt can read the project, checks for secrets, builds the Docker image and runs smoke checks (quick tests of the packaged application). The image is published to GHCR.
- **Image testing:** I downloaded the published image and ran the complete pipeline successfully in my existing configured environment. I have not tested it on a completely new computer.
- **Image security:** A complete container vulnerability scan (a check for known security weaknesses in the packaged software) has not been demonstrated.

See the [GHCR image demonstration runbook](GHCR_IMAGE_DEMO_RUNBOOK.md) for the steps to download the image, check it, run the pipeline and return to the original environment.

## Validation results

These are the recorded results from the project build and validation.

| What I checked | Recorded result |
|---|---:|
| RAW source datasets | 12 |
| RAW records | 235,793 |
| Parquet files at ingestion reconciliation (when I compared the loaded files and records) | 77 |
| Orders in the final order fact table | 15,500 |
| Unique GPS pings in the final GPS fact table | 79,241 |
| App sessions in the final session fact table | 15,500 |
| dbt models (43 project models plus 30 Elementary package models) | 73 |
| dbt snapshots | 2 |
| dbt semantic models | 2 |
| dbt business metrics | 15 |
| Pipeline run using the published Docker image | 7 out of 7 tasks succeeded |

These numbers describe the recorded build; they are not fixed limits. The counts can increase or change when new or updated source data arrives.

I confirmed that running the pipeline again with unchanged source data kept the recorded counts stable and the fact table IDs unique.
