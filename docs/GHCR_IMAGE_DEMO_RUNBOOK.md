# CDEBite — Pull, Test and Run the Published Docker Image

**Purpose:** Prove that we can download the published CDEBite Docker image and run the entire pipeline without building the image again from the code on our laptop.

- **Owner:** Salome Gabriel (Sallie25)
- **First successful test using the published image:** 23 December 2026, around 11:15–11:17 AM WAT. All 7 tasks succeeded in 1 minute 35 seconds.
- **Document location:** `docs/GHCR_IMAGE_DEMO_RUNBOOK.md`

## What are we testing?

A Docker image is a package containing our application code and the software it needs. A container is a running instance of that image.

GitHub Container Registry (GHCR) is where we publish the image so it can be downloaded again. Our GitHub Actions workflow builds and publishes the image.

We want to prove that the published image contains the Python code, Airflow DAG and dbt project needed to run the pipeline. A DAG is Airflow's definition of the tasks and their order.

Docker Compose starts the containers that work together to run Airflow. For this demo, we will temporarily switch the Airflow containers to the downloaded image, run the pipeline, check the results, and then return to our normal local setup.

---

## 1. Before you begin

A runbook is a step-by-step guide for doing a technical task. These steps are written for Bash on the existing CDEBite Linux setup. Run each command block in order. Do not paste the whole document into the terminal.

You need:

- Docker Engine and Docker Compose.
- The CDEBite repository and its original working `docker-compose.yml`.
- A working local Airflow setup, including PostgreSQL (which stores Airflow's settings and run history) and Redis.
- The original local image, `cdebite-airflow:3.4.0`, so you can switch back to it after the demo.
- The project `.env`, `airflow/.env`, valid AWS source and target profiles, Google service account credentials, PostgreSQL CA certificate, Snowflake pipeline and dbt private keys/passphrases, and dbt profile. Keep these files private and never commit them to GitHub.
- Access to the source systems, S3 destination and Snowflake infrastructure.

This is **a test using an existing setup**, not a guide for setting up the project on a new computer. A new engineer must first set up the cloud resources, authorized credentials, file locations and Airflow database. The image supplies our packaged application, not those private settings and resources.

### What the test changes

We temporarily replace the five Airflow containers with containers running the downloaded GHCR image. We keep the same Airflow metadata database, Redis, settings, logs and credentials.

We do not intend to replace PostgreSQL or Redis, recreate AWS or Snowflake resources, or change the original Compose file. The pipeline still reads and writes real data as usual. Only run it in an environment you have permission to use. Running cloud services may cost money.

**Never use** `docker compose down -v`, `docker system prune -a --volumes`, or `terraform destroy` as part of this demo.

---

## 2. Check the original environment

Open a terminal in the main project folder:

```bash
cd ~/CDE-Capstone-Project-Cohort-3
```

If the local folder was renamed, use the actual path instead. Renaming a GitHub repository does not automatically rename your local folder.

```bash
git status --short --branch
docker compose version

docker compose --env-file airflow/.env -f docker-compose.yml config --quiet
docker compose --env-file airflow/.env -f docker-compose.yml config --images
docker compose --env-file airflow/.env -f docker-compose.yml ps

docker image inspect cdebite-airflow:3.4.0 --format '{{.Id}}'
```

Check that all five Airflow containers are healthy and use the local image. PostgreSQL and Redis must also be healthy. If the setup differs from what you expect, stop and find out why. If the local image is missing, follow the original project setup instructions to restore or build it first.

Save the PostgreSQL and Redis container IDs and the original Compose file checksum. A checksum is a value calculated from a file's contents. Comparing it later helps us check that our original file did not change.

```bash
docker inspect --format '{{.Name}} {{.Id}}' \
    cdebite-postgres-1 cdebite-redis-1

sha256sum docker-compose.yml
docker system df
```

Save the results somewhere private. The Compose project name in this guide is `cdebite`.

---

## 3. Pause the Airflow pipeline before replacing containers

1. Open [http://localhost:8082](http://localhost:8082).
2. Find `cdebite_data_pipeline`.
3. Make a note of whether the DAG was on or off before the test, so you can return it to that setting afterwards.
4. Switch the DAG off (paused).
5. Open **DAG Runs** and confirm there are no running or queued runs. Wait for any existing run to finish before continuing.

If the DAG disappears from the list after pausing, clear the **Paused state: Active Dags** filter and verify the toggle is off.

Pausing stops new automatically scheduled runs. It does not stop a task that is already running or delete past runs.

Optional: run the SQL in section 9 now to save the row counts before the test so you can compare them with the counts afterwards.

---

## 4. Pull the published image from GHCR

Download the exact image version used in the successful test. The export command saves its name in a shell variable so the following commands can reuse it.

```bash
export CDEBITE_AIRFLOW_IMAGE="ghcr.io/sallie25/cdebite-airflow:8b88310266c968cd5050b70f7052c7370e02279d"

docker manifest inspect "$CDEBITE_AIRFLOW_IMAGE" > /dev/null

docker pull "$CDEBITE_AIRFLOW_IMAGE"

docker image inspect "$CDEBITE_AIRFLOW_IMAGE" \
    --format 'Image ID: {{.Id}} | Digests: {{json .RepoDigests}}'
```

Expected digest (the image's content ID) from the original successful download:

```text
sha256:31928d49f7a149430e88669f94f6373a8ee68d424d4b001ec1bfb22e48ab688d
```

A digest identifies the exact contents of an image. A tag is a label for an image and can be changed to point to a different image. If you are repeating the original test and the digest differs, stop and check that you have the right image.

To test a newer published image, use its confirmed Git commit tag. The `latest` tag can point to a different image over time. Do not use the current Git commit from `git rev-parse HEAD` unless the CI/CD workflow actually published that commit as an image.

If the GHCR package is still public, you do not need a Docker Hub token to download it. If the package becomes private, sign in to GHCR using credentials that have permission to pull the image. Never show tokens on screen.

### Where was it downloaded?

```bash
docker image ls ghcr.io/sallie25/cdebite-airflow
docker info --format '{{.DockerRootDir}}'
docker system df
```

Docker stores the parts of the image in its own storage, sometimes using a separate containerd store. The image is not saved as an ordinary file inside the project folder. Let Docker manage its storage; do not delete those files by hand.

---

## 5. Smoke-test the image by itself

A smoke test is a quick check that the basic parts of an application are present and work. This command starts a temporary container and checks whether the required Python packages, Airflow, dbt and project files are inside the image. It does not use the local project code or live credentials, and it does not run the pipeline.

```bash
docker run --rm \
    --entrypoint bash \
    "$CDEBITE_AIRFLOW_IMAGE" \
    -ec '
        echo "===== PYTHON DEPENDENCIES ====="
        /opt/cdebite/.venv/bin/python -c "
import cdebite
import boto3
import psycopg
import pyarrow
import snowflake.connector
print(\"Python dependencies available\")
"

        echo "===== AIRFLOW ====="
        airflow version

        echo "===== DBT ====="
        /opt/cdebite/.venv/bin/dbt --version

        echo "===== PACKAGED FILES ====="
        ls -l /opt/airflow/dags/cdebite_pipeline.py
        ls -l /opt/cdebite/scripts/load_snowflake.py
        ls -l /opt/cdebite/load_snowflake.py
        ls -l /opt/cdebite/dbt/cdebite/dbt_project.yml

        echo "===== SYSTEM PACKAGE ====="
        dpkg-query -W linux-libc-dev

        echo "===== ALL IMAGE CHECKS PASSED ====="
    '
```

The image used for the original test had Airflow 3.4.0, dbt Core 1.12.8, dbt Snowflake adapter 1.12.6 and Linux headers 6.12.122-1+deb13u0+dhi0. Newer images may use different versions.

Stop if any check fails. Seeing the expected package version does not mean that every security weakness in the image has been checked.

---

## 6. Create and edit a temporary Compose file

Make a separate copy of the Compose file so we can test the image without changing the working setup. A bind mount makes a file or folder on the laptop available inside a container. If the mount covers a file already inside the image, the container sees the laptop's file instead of the packaged copy.

```bash
cp -i docker-compose.yml docker-compose.registry-test.yml
code docker-compose.registry-test.yml
```

If the copy already exists, do not overwrite it unless you have checked that it is an old test file you no longer need.

### Change A: use the registry image

Find:

```yaml
image: cdebite-airflow:3.4.0
```

Replace with:

```yaml
image: ${CDEBITE_AIRFLOW_IMAGE}
```

Keep the project name `cdebite`, the other services, networks and storage volumes. We can leave the `build:` section because the command used to start the containers will tell Docker not to build an image.

### Change B: remove every mount that supplies the DAG from the laptop

Find and remove **both** of these lines if they exist. This ensures Airflow uses the DAG stored inside the image, including in the worker container.

```yaml
- ${AIRFLOW_PROJ_DIR:-.}/dags:/opt/airflow/dags
- ./airflow/dags:/opt/airflow/dags
```

The lines may be in different places: one in the shared Airflow settings and the other under `airflow-worker`.

### Change C: remove the mount that supplies the loader script from the laptop

Remove the mount line that points to this path inside the container:

```text
/opt/cdebite/load_snowflake.py
```

Do not delete the script from your laptop. We only want to stop the temporary Compose file from using the copy on the laptop. The container must use the loader packaged in the image.

### Keep the settings and credential mounts

Leave the configuration, logs, plugins, AWS credentials, project environment file, Google service account JSON, PostgreSQL certificate, Snowflake keys/passphrase files and dbt profile mounts unchanged.

If a newer Compose file also mounts local Python, dbt or other code on top of files inside the image, check those mounts too. Otherwise we cannot claim that the pipeline is running only the packaged code. Keep mounts needed for credentials and runtime settings.

### Check the temporary Compose file

```bash
grep -nE '/opt/airflow/dags|/opt/cdebite/load_snowflake.py' \
    docker-compose.registry-test.yml
```

For the original tested setup, the first command should return no matching mount lines.

```bash
docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml config --quiet

docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml config --images

git diff -- docker-compose.yml
```

The Airflow services should reference the chosen GHCR tag. PostgreSQL should still be `postgres:16` and Redis should still be `redis:7.2-bookworm` for the original setup. The original Compose file should remain unchanged.

Do not show the full Compose configuration after Docker has filled in its variables. It may contain private settings or credentials.

---

## 7. Replace only the Airflow containers

Make sure the DAG is paused, no runs are running or waiting, and PostgreSQL and Redis are healthy. The next command replaces only the five listed Airflow containers.

```bash
docker compose \
    --env-file airflow/.env \
    -f docker-compose.registry-test.yml \
    up -d \
    --no-build \
    --pull never \
    --no-deps \
    --force-recreate \
    airflow-apiserver \
    airflow-scheduler \
    airflow-dag-processor \
    airflow-worker \
    airflow-triggerer
```

| Option | Meaning |
|---|---|
| `-d` | Run in the background. |
| `--no-build` | Do not build a local image. |
| `--pull never` | Use the previously downloaded image. |
| `--no-deps` | Do not start or recreate dependency services. |
| `--force-recreate` | Replace the selected containers. |

### Check that the containers are healthy and use the right image

```bash
docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml ps

for service in airflow-apiserver airflow-scheduler airflow-dag-processor airflow-worker airflow-triggerer; do
    docker inspect --format '{{.Name}} | {{.Config.Image}} | {{.Image}}' \
        "cdebite-${service}-1"
done

docker image inspect "$CDEBITE_AIRFLOW_IMAGE" --format '{{.Id}}'

docker inspect --format '{{.Name}} {{.Id}}' \
    cdebite-postgres-1 cdebite-redis-1
```

Wait until all seven services show healthy. All five Airflow containers should use the GHCR image with the same image ID as the downloaded image. Compare PostgreSQL and Redis container IDs with those saved in section 2. They should be the same.

### Check that the containers are using the packaged code

```bash
for service in airflow-worker airflow-dag-processor; do
    echo "===== $service ====="
    docker inspect --format '{{range .Mounts}}{{println .Type .Destination}}{{end}}' \
        "cdebite-${service}-1"
done

docker exec cdebite-airflow-worker-1 ls -l \
    /opt/airflow/dags/cdebite_pipeline.py \
    /opt/cdebite/load_snowflake.py

docker exec cdebite-airflow-dag-processor-1 ls -l \
    /opt/airflow/dags/cdebite_pipeline.py
```

Neither the worker nor the DAG processor should have a mount that replaces the packaged DAG or loader with a file on the laptop. Check for other mounts that could hide packaged code. The credential mounts are expected and should remain.

**If the worker still uses a local DAG mount:** edit only the temporary Compose file to remove its remaining worker-specific entry, check the file again, then replace only the worker container:

```bash
docker compose --env-file airflow/.env \
    -f docker-compose.registry-test.yml \
    up -d --no-build --pull never --no-deps --force-recreate airflow-worker
```

Check the container's health and mounts again before moving on.

---

## 8. Run the complete pipeline using the downloaded image

1. Open [http://localhost:8082](http://localhost:8082).
2. Find `cdebite_data_pipeline` (clear any Active Dags filter if necessary).
3. Confirm no run is active or queued.
4. Unpause the DAG.
5. Check again to see if Airflow has started or queued a scheduled run. If there is no active or queued run, click **Trigger** once. If one starts automatically, let it finish before deciding whether another manual run is needed.
6. Open the new run in Graph view and wait until all seven tasks are green.

Expected flow:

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

The three extraction tasks can run at the same time. Snowflake loading waits until all three finish successfully. dbt then cleans, combines, models and tests the data.

Save proof of the successful run:

- The GHCR image tag and healthy container status.
- The new run ID, timestamps, duration and all seven green tasks.
- The dbt build summary from the `run_dbt_build` task log.
- The source extraction and RAW load summaries, showing whether files/records were new or skipped.

Do not expose credentials, keys, passphrases or sensitive log content in screenshots.

If a task fails, read its logs to find the problem. Do not claim that the demo succeeded or keep triggering new runs. Pause the DAG and wait until all remaining runs have finished or failed before switching back to the original setup.

---

## 9. Verify the data in Snowflake

Open a SQL worksheet in Snowflake. Use a role that has permission to read RAW and MARTS. These queries only read data; they do not change any tables.

### Check row counts in all 12 RAW datasets

```sql
SELECT 'USERS' AS DATASET, COUNT(*) AS TOTAL_ROWS FROM CDEBITE_DB.RAW.USERS
UNION ALL SELECT 'RESTAURANTS', COUNT(*) FROM CDEBITE_DB.RAW.RESTAURANTS
UNION ALL SELECT 'ORDERS', COUNT(*) FROM CDEBITE_DB.RAW.ORDERS
UNION ALL SELECT 'ORDER_ITEMS', COUNT(*) FROM CDEBITE_DB.RAW.ORDER_ITEMS
UNION ALL SELECT 'PAYMENTS', COUNT(*) FROM CDEBITE_DB.RAW.PAYMENTS
UNION ALL SELECT 'COURIERS', COUNT(*) FROM CDEBITE_DB.RAW.COURIERS
UNION ALL SELECT 'RESTAURANT_COMMISSION_CONTRACTS', COUNT(*) FROM CDEBITE_DB.RAW.RESTAURANT_COMMISSION_CONTRACTS
UNION ALL SELECT 'COURIER_SHIFTS_INCENTIVES', COUNT(*) FROM CDEBITE_DB.RAW.COURIER_SHIFTS_INCENTIVES
UNION ALL SELECT 'SUPPORT_REFUNDS_DISPUTES', COUNT(*) FROM CDEBITE_DB.RAW.SUPPORT_REFUNDS_DISPUTES
UNION ALL SELECT 'MARKETING_CAMPAIGNS_PROMOS', COUNT(*) FROM CDEBITE_DB.RAW.MARKETING_CAMPAIGNS_PROMOS
UNION ALL SELECT 'APP_EVENTS', COUNT(*) FROM CDEBITE_DB.RAW.APP_EVENTS
UNION ALL SELECT 'DRIVER_GPS_PINGS', COUNT(*) FROM CDEBITE_DB.RAW.DRIVER_GPS_PINGS;
```

Row counts recorded on 23 December 2026 (use them as a historical reference):

| Dataset | Rows |
|---|---:|
| USERS | 2,000 |
| RESTAURANTS | 120 |
| ORDERS | 15,500 |
| ORDER_ITEMS | 38,754 |
| PAYMENTS | 17,327 |
| COURIERS | 150 |
| RESTAURANT_COMMISSION_CONTRACTS | 240 |
| COURIER_SHIFTS_INCENTIVES | 3,472 |
| SUPPORT_REFUNDS_DISPUTES | 662 |
| MARKETING_CAMPAIGNS_PROMOS | 5 |
| APP_EVENTS | 77,490 |
| DRIVER_GPS_PINGS | 80,073 |
| **Total** | **235,793** |

### Check whether each fact table has one row for each intended record

```sql
SELECT
    'ORDERS' AS DATASET,
    COUNT(*) AS TOTAL_ROWS,
    COUNT(DISTINCT ORDER_ID) AS UNIQUE_RECORDS,
    COUNT(*) - COUNT(DISTINCT ORDER_ID) AS EXCESS_OR_NULL_KEYS
FROM CDEBITE_DB.MARTS.FCT_ORDERS
UNION ALL
SELECT 'GPS_PINGS', COUNT(*), COUNT(DISTINCT PING_ID),
    COUNT(*) - COUNT(DISTINCT PING_ID)
FROM CDEBITE_DB.MARTS.FCT_DRIVER_GPS_PINGS
UNION ALL
SELECT 'APP_SESSIONS', COUNT(*), COUNT(DISTINCT SESSION_ID),
    COUNT(*) - COUNT(DISTINCT SESSION_ID)
FROM CDEBITE_DB.MARTS.FCT_APP_SESSIONS;
```

| Dataset | Historical rows | Unique records | Excess or null keys |
|---|---:|---:|---:|
| ORDERS | 15,500 | 15,500 | 0 |
| GPS_PINGS | 79,241 | 79,241 | 0 |
| APP_SESSIONS | 15,500 | 15,500 | 0 |

The GPS RAW table keeps 832 extra source versions. The fact model removes repeated versions, so 80,073 raw rows and 79,241 unique GPS fact rows are expected. The EXCESS_OR_NULL_KEYS result is the total row count minus the number of different non-null keys. Zero means the check found no repeated or missing keys.

If new data has arrived, the row counts may change. Compare the counts with those you saved before the test and check the extraction and loading logs. When the source data has not changed, unchanged row counts and unique keys provide evidence of idempotency (rerunning without unwanted duplicate records). These checks alone do not prove that every data value stayed the same or that new and late-arriving data are handled correctly.

---

## 10. Restore the original working setup

Follow these steps after a successful or failed demo to return to the original setup. Keep the temporary Compose file until you have confirmed that the original setup works again.

1. Pause the DAG again.
2. Verify no DAG runs are running or queued.
3. Verify the original local image still exists.

```bash
docker image inspect cdebite-airflow:3.4.0 --format '{{.Id}}'
docker compose --env-file airflow/.env -f docker-compose.yml config --quiet
```

Use the original file to replace only the five Airflow containers:

```bash
docker compose \
    --env-file airflow/.env \
    -f docker-compose.yml \
    up -d \
    --no-build \
    --pull never \
    --no-deps \
    --force-recreate \
    airflow-apiserver \
    airflow-scheduler \
    airflow-dag-processor \
    airflow-worker \
    airflow-triggerer
```

### Check the original setup before deleting the temporary file

```bash
docker compose --env-file airflow/.env -f docker-compose.yml ps

for service in airflow-apiserver airflow-scheduler airflow-dag-processor airflow-worker airflow-triggerer; do
    docker inspect --format '{{.Name}} | {{.Config.Image}}' \
        "cdebite-${service}-1"
done

docker inspect --format '{{.Name}} {{.Id}}' \
    cdebite-postgres-1 cdebite-redis-1

docker inspect --format '{{range .Mounts}}{{println .Destination}}{{end}}' \
    cdebite-airflow-worker-1

sha256sum docker-compose.yml
git status --short --branch
```

Confirm:

- All seven services return to healthy status.
- The five Airflow containers again use `cdebite-airflow:3.4.0`.
- The original local DAG and loader mounts return, as defined by your original Compose file.
- PostgreSQL and Redis IDs match the original IDs.
- The original Compose checksum still matches.
- Airflow shows the original DAG and previous execution history, including the demo run.

Return the DAG to its original on/off setting only after completing the checks. You can leave it paused on purpose if you want to stop automatic runs and avoid unnecessary cloud costs.

---

## 11. Clean up only the temporary test resources

Once the original setup is working again, delete only the temporary Compose file:

```bash
rm -i docker-compose.registry-test.yml
```

### Optional: remove the downloaded local image

You can keep the downloaded image for another demo. This saves download time later but uses disk space.

First check that no container, including a stopped container, still uses the downloaded image:

```bash
docker ps -a --filter "ancestor=$CDEBITE_AIRFLOW_IMAGE" \
    --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'

docker image ls ghcr.io/sallie25/cdebite-airflow
```

If no containers are listed and you want to remove the downloaded tag, run:

```bash
docker image rm "$CDEBITE_AIRFLOW_IMAGE"
unset CDEBITE_AIRFLOW_IMAGE

docker system df
docker compose --env-file airflow/.env -f docker-compose.yml ps
git status --short --branch
```

If Docker refuses to remove the image, stop and find out why rather than forcing deletion. Docker can share image layers between images, so deleting one image may free less space than its displayed size.

This removes only the chosen downloaded image or tag from the laptop. It does not delete the GHCR package, the original local image, cloud data or Airflow run history.

Do not commit the temporary Compose file or credentials. Save this runbook under `docs/` in your repository and commit only the intended documentation changes.

---

## Failure Notifications

The CDEBite pipeline sends an automatic email when a task fails after all its retries.

The updated Airflow DAG was tested locally, merged into the main branch and packaged into a new Docker image through GitHub Actions.

### Configure Email Notifications

Email credentials are not included in the Docker image. They must be configured in Airflow after deployment.

Create the following SMTP connection in Airflow under Admin > Connections:

| Setting | Value |
|---|---|
| Connection ID | `cdebite_smtp` |
| Connection type | SMTP |
| Host | `smtp.gmail.com` |
| Port | 587 |
| Login | Your Gmail address |
| Password | Your Google app password |
| From email | Your Gmail address |
| Disable TLS | Off |
| Disable SSL | On |
| Connection timeout | 30 seconds |

Create an Airflow variable under Admin > Variables:

| Setting | Value |
|---|---|
| Key | `cdebite_alert_email` |
| Value | Email address that should receive alerts |

Ensure Airflow's Fernet encryption is configured before saving credentials. Do not commit passwords or app passwords to GitHub.

### Updated Published Image

On 25 December 2026, GitHub Actions successfully built and published the updated Docker image after pull request #5 was merged.

The following commit-specific image was downloaded and verified:

```bash
IMAGE="ghcr.io/sallie25/cdebite-airflow"
COMMIT="10afbb8e60626ab9fc0a70c135066204c045b4e0"

docker pull "$IMAGE:$COMMIT"
```

The image was published with both a `latest` tag and a commit-specific tag.

Recorded image digest:

```text
sha256:ab39db7623b396642dc0e97d593750bb96dbc808a8c6546cf95a8c01d961f1e8
```

At the time of verification, both tags pointed to the same image. The `latest` tag may point to a newer image after future updates.

### Verify the Notification Code

Check that the published image contains the updated DAG:

```bash
docker run --rm --entrypoint grep \
    "$IMAGE:$COMMIT" \
    -nE "SmtpNotifier|cdebite_smtp|cdebite_alert_email|failure_notification" \
    /opt/airflow/dags/cdebite_pipeline.py
```

Check that the SMTP notifier is installed:

```bash
docker run --rm --entrypoint python "$IMAGE:$COMMIT" \
    -c "from airflow.providers.smtp.notifications.smtp import SmtpNotifier; print('SMTP notifier is available')"
```

### Verification Results

| Check | Result |
|---|---|
| Normal test email received | Passed |
| Automatic failure email received | Passed |
| Two automatic retries verified | Passed |
| Updated local production pipeline | All 7 tasks succeeded in 64 seconds |
| Ruff linting | Passed |
| Airflow DAG import errors | None |
| GitHub Actions workflow | Passed |
| Updated Docker image downloaded from GHCR | Passed |
| Packaged DAG matches local DAG | Passed |
| SMTP notifier available inside published image | Passed |

The email delivery and full pipeline tests were performed in the local Airflow environment. The published image was separately checked to confirm that it contained the updated DAG and SMTP notifier.

### Limitations

Failure notifications work when Airflow is running and can connect to the email server.

If Airflow stops completely, the laptop is switched off, or the internet connection is unavailable, email notifications may not be delivered.

Independent monitoring of Airflow availability remains a future improvement.

---

## 12. Demo completion checklist

- [ ] Original environment checked and DAG paused before replacement.
- [ ] Published image pulled using the intended release tag and digest checked.
- [ ] Standalone image smoke tests passed.
- [ ] Temporary Compose file validated and all relevant local source mounts removed.
- [ ] All five Airflow containers use the published image and are healthy.
- [ ] PostgreSQL and Redis remained unchanged.
- [ ] End-to-end run shows all seven tasks succeeded.
- [ ] RAW and MARTS validation results captured and explained.
- [ ] Original environment restored and healthy.
- [ ] Temporary configuration cleaned up; local registry image removed only if desired.
- [ ] Evidence saved without exposing secrets.

## Notes and limitations

- The downloaded image successfully ran the pipeline on the existing CDEBite setup. We did not test a fresh installation on a completely new computer.
- The original CI/CD workflow checks Python code quality, whether dbt can read its project files, Terraform configuration, secrets in Git, and whether Docker can build and smoke-test the image. Trivy (an image security scanner) was removed by agreement. This does not mean that the image was fully scanned for security weaknesses or secrets stored inside it.
- This document records the original successful run and its image version. The Snowflake data checks and steps for returning to the original setup are instructions for each demo. We are not claiming those later steps had already been completed when the runbook was written.

## Docker reference

- [Docker Compose up](https://docs.docker.com/reference/cli/docker/compose/up/)
- [Docker image removal](https://docs.docker.com/reference/cli/docker/image/rm/)
- [Docker volumes](https://docs.docker.com/engine/storage/volumes/)
