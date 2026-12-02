# Competition deployment checklist

Use the keyless configuration for independent judging. The browser talks to one HTTPS origin. The Next.js server proxies `/api/*` to FastAPI over the private network, and FastAPI connects to PostgreSQL. Docker Compose rehearses this topology on loopback.

## 1. Choose the host and set the environment

| Process | Variable | Value for judging |
|---|---|---|
| Python API | `DATABASE_URL` | Required by the production image. Use the managed database's internal PostgreSQL URI. Both `postgresql://` and `postgresql+psycopg://` work in the application. URL-encode credentials if assembling a URI manually. |
| Python API | `COOKIE_SECURE` | `1` for the public HTTPS origin. Use `0` for ordinary local HTTP. The cookie is HttpOnly and SameSite=Lax. |
| Next.js server | `API_BACKEND_HOSTPORT` **or** `API_BASE_URL` | Render supplies the private API's `host:port`. On another host set `API_BASE_URL=http://<private-api-host>:8000`. The full URL takes precedence. Keep these server-side. |
| Both containers | `PORT` | Each process binds its own host-assigned port on `0.0.0.0`. Image defaults are 3000 for Next.js and 8000 for FastAPI. The Blueprint fixes the private API port at 8000. |
| Python API | `OPENAI_API_KEY`, `OPENAI_MODEL` | Leave the key unset. The optional model defaults to `gpt-4o-mini` and is unused without a key. Samples always use the local engine. |
| Python API | `CORS_ORIGINS` | Optional for a deliberate cross-origin client. The judging topology needs no override because the browser uses the same-origin proxy. |
| Compose only | `POSTGRES_PASSWORD`, `WEB_PORT` | Generate a URL-safe password with `python scripts/init_env.py`. Default loopback port is 3000. Compose supplies database/user `proofdeck`, the API database URL, and `API_BASE_URL=http://api:8000`. |

Store credentials in the host's secret manager. Preserve the frontend hostname during recovery so browser workspace cookies continue to apply. Native Python reads the process environment and defaults to local SQLite for development.

## 2. Provision PostgreSQL and persistent storage

For Render, when the owner is ready to publish, choose **New → Blueprint**, connect the intended repository and release branch, and select the root `render.yaml`. Review the two service plans, the database plan, region and estimated charges before applying. Keep all three resources on the same private network. For another host, provision the three components separately using the settings below.

- [ ] Create a durable PostgreSQL 16 database and dedicated application role. The role needs schema migration and ordinary read/write privileges on its application database. Place both services and the database in the same region and private network. Restrict external database access. Use verified TLS for connections that cross an untrusted network.
- [ ] Put originals, immutable segments, workspace token digests, decks, revisions, claim evidence and export records in PostgreSQL. Exported PPTX bytes are generated on demand and delivered to the browser. The app containers need ephemeral temporary space. The three fictional sample files ship inside the API image under `/app/sample_data/`.
- [ ] Agree on retention, storage monitoring and a recovery point with the event owner. Schedule an encrypted logical dump to access-controlled storage outside the database instance and exercise a restore before judging. A volume protects against process restarts. It does not provide off-host recovery.

## 3. Build the API and apply migrations

- [ ] Use the repository root as the Docker build context and `backend/Dockerfile` as the Dockerfile. The default final stage is `production`. Ship `backend/app/`, `backend/migrations/`, `backend/__init__.py`, `backend/requirements.txt`, `alembic.ini` and all three files in `sample_data/`. The lookup table `backend/app/places.txt` is part of the application.
- [ ] Supply `DATABASE_URL` and `COOKIE_SECURE=1`. The container runs as a non-root user. Its startup command applies migrations before Uvicorn accepts traffic. For the first release keep a single API instance. For multiple instances, serialize migrations in a release job before starting the workers.
- [ ] From the root of the release image with the target database configured, run the following before accepting traffic. Take a recoverable backup before migrating an existing database.

```sh
python -m alembic upgrade head
python -m alembic current
python -m alembic check
```

Expected revision for this release is `0002 (head)`. The schema check should report `No new upgrade operations detected.` An operator-managed Python 3.12 host can install `python -m pip install -r backend/requirements.txt`, run the same migrations, then start `python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000` from the repository root.

## 4. Build the frontend and configure health checks

- [ ] Build from `frontend/` using `frontend/Dockerfile`. Include the package manifests and lockfile, Next.js/TypeScript/CSS configuration, and the `app/`, `components/` and `lib/` trees. The image builds the standalone Next.js server and copies its static chunks. Run its default `node server.js` command with the private API address. A static-file-only host cannot run the proxy.
- [ ] Expose only the HTTPS frontend. The Render Blueprint uses one public web service, one private Python service and PostgreSQL with an empty external IP allowlist. Its proposed compute plans are paid. Review cost, region and availability before approving provisioning. Automatic code deploys are disabled in the Blueprint. [Render Blueprint fields](https://render.com/docs/blueprint-spec) · [Private services](https://render.com/docs/private-services)
- [ ] Set the public web HTTP health path to `/api/health`. Expect HTTP 200 and `{"status":"ok"}` through the proxy after a successful database query. Render uses TCP readiness on the private API. Compose checks PostgreSQL with `pg_isready`, checks the API directly and checks the same public path on the web container. [Render health checks](https://render.com/docs/health-checks)

## 5. Rehearse locally

From the repository root, with Docker Engine and Compose running:

```sh
python scripts/init_env.py
docker compose config --quiet
docker compose up --build --detach --wait
docker compose ps
docker compose port web 3000
docker compose exec -T api python -m alembic current
docker compose exec -T api python -m alembic check
```

Open the printed loopback address. Use `docker compose stop` to pause the services while preserving their data. For native frontend development, run `npm ci` then `npm run dev` under `frontend/`. For Windows native Python, PyMuPDF also requires the Microsoft Visual C++ x64 runtime.

## 6. Back up, restore and verify ownership

Use PostgreSQL client tools compatible with the server. Run from an authorized host with private database connectivity. In the following example `proofdeck_source` and `proofdeck_recovery` are libpq service entries with the source and **new empty recovery database** connection settings. Supply passwords with the host secret mechanism or a protected password file. Set `BACKUP_FILE` to a protected path outside the repository.

```sh
pg_dump --dbname=service=proofdeck_source --format=custom --file="$BACKUP_FILE"
pg_restore --list "$BACKUP_FILE"
pg_restore --dbname=service=proofdeck_recovery --single-transaction --exit-on-error --no-owner --no-acl "$BACKUP_FILE"
```

For Compose a binary-safe alternative on Windows is shown below. Pick a new dump filename on each run. Copy the file to protected off-host storage after creation.

```powershell
docker compose exec -T db pg_dump -U proofdeck -d proofdeck -Fc -f /tmp/judging.dump
docker compose cp db:/tmp/judging.dump "$env:BACKUP_FILE"
```

- [ ] Point a recovery API at the restored database. Apply the release migrations and run `alembic current` and `alembic check`. Verify original download hashes, slide order and revision, claim text/excerpts/segment references, and a freshly exported PPTX with its native chart. Check access using a second workspace. Keep the original database available until cutover is accepted.
- [ ] For cutover, pause writes, account for changes since the dump, update the API connection secret, restart the API and verify the frontend health and workspace on the original HTTPS origin. Retain the previous database and release image for rollback. Restoring a database cannot recreate an anonymous browser cookie lost by a judge. Paid Render Postgres also supports managed recovery. Confirm the actual recovery window and perform a rehearsal on the selected plan. [Render recovery and backups](https://render.com/docs/postgresql-backups)

### Scheduled off-host backup

The Blueprint prepares one daily cron job at **02:15 UTC**. It uses a separate image with the PostgreSQL 16 client. It dumps to a mode-restricted temporary directory, reads the archive catalog, computes SHA-256, and requires S3 to confirm that checksum on upload. It removes the temporary archive on exit. Failed dumps and uploads exit nonzero. The single PUT supports a dump up to 5,000,000,000 bytes and needs at least the dump size in temporary space. Review disk headroom as the database grows.

**Destination and retention.** The owner supplies a dedicated private AWS S3 Standard bucket in a separate account or failure domain. Keys use `proofdeck/daily/<UTC timestamp>-<UUID>.dump` and SSE-S3 encryption. The proposed recovery point is the last successful daily backup, nominally within 24 hours. Keep daily objects for 30 days. The lifecycle rule expires noncurrent versions after one additional day and cleans up expired delete markers. S3 expiration is asynchronous. Restrict deletion and retention-policy changes to administrators. Set an alert for failed runs and for the newest verified dump becoming older than 26 hours. Managed PostgreSQL recovery is a separate layer. [S3 lifecycle](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html)

**Owner setup after approval**

1. Create a new dedicated bucket in the chosen AWS account. Set `BACKUP_BUCKET`, `BACKUP_BUCKET_OWNER` (12-digit account ID) and `AWS_REGION` in your administrative shell. Enable Block Public Access, enforce bucket-owner ownership and HTTPS-only access, and enable versioning. Apply the following lifecycle configuration **only to the dedicated bucket**. The command replaces its current lifecycle configuration.

```sh
aws s3api put-public-access-block --bucket "$BACKUP_BUCKET" --expected-bucket-owner "$BACKUP_BUCKET_OWNER" --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-versioning --bucket "$BACKUP_BUCKET" --expected-bucket-owner "$BACKUP_BUCKET_OWNER" --versioning-configuration Status=Enabled
aws s3api put-bucket-lifecycle-configuration --bucket "$BACKUP_BUCKET" --expected-bucket-owner "$BACKUP_BUCKET_OWNER" --lifecycle-configuration file://ops/backup/lifecycle.json
aws s3api get-bucket-lifecycle-configuration --bucket "$BACKUP_BUCKET" --expected-bucket-owner "$BACKUP_BUCKET_OWNER"
```

2. Give the cron identity only `s3:PutObject` on `arn:aws:s3:::<bucket>/proofdeck/daily/*`. Use a separate recovery identity with `s3:GetObject` and prefix-limited `s3:ListBucket`. Restrict lifecycle administration to the bucket owner. The cron job requires `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `BACKUP_BUCKET`, and `BACKUP_BUCKET_OWNER`. Put credentials only in the cron service's secret settings. Leave AWS endpoint overrides unset on the host.
3. Review the release commit and security decision, then publish the approved revision to the owner's repository. In Render choose **New → Blueprint**, select the release branch and root `render.yaml`, review the paid resources and supply the cron secrets. Keep all Render resources in the same private region. The database provisions 5 GB. Only the web service gets a public route.
4. Once PostgreSQL exists, connect with psql as the application table owner. Create the backup login, set its password interactively, and use that same secret as the cron job's `PGPASSWORD`. Replace `<database>` with the provisioned name. Run the default-privilege grants as the role that will create future application tables.

```sql
CREATE ROLE proofdeck_backup LOGIN;
\password proofdeck_backup
GRANT CONNECT ON DATABASE "<database>" TO proofdeck_backup;
GRANT USAGE ON SCHEMA public TO proofdeck_backup;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO proofdeck_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO proofdeck_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO proofdeck_backup;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON SEQUENCES TO proofdeck_backup;
```

5. Render supplies the cron's private `PGHOST` and `PGDATABASE` from the database reference. `PGUSER=proofdeck_backup`; the client uses port 5432. Confirm the API migration reached `0002`, public health is green and the public cookie is Secure. Run the cron manually with synthetic data first. Record the successful key, expected SHA-256 and job time. Confirm a **scheduled** run, alert delivery and bucket retention settings separately.
6. With the recovery identity, set `KEY` to a successfully logged key and `BACKUP_FILE` to a protected local path. Download and compare its checksum with the successful-job log. Stop on a mismatch. Then restore to a new empty database using the commands above.

```sh
set -eu
umask 077
remote=$(aws s3api get-object --bucket "$BACKUP_BUCKET" --expected-bucket-owner "$BACKUP_BUCKET_OWNER" --key "$KEY" --checksum-mode ENABLED "$BACKUP_FILE" --query ChecksumSHA256 --output text)
local_digest=$(openssl dgst -sha256 -binary "$BACKUP_FILE" | openssl base64 -A)
test "$remote" = "$local_digest"
test "$local_digest" = "$EXPECTED_SHA256_BASE64"
pg_restore --list "$BACKUP_FILE"
```

7. Before switching traffic, verify original hashes, normalized table content, schema revision, persisted workspace ownership, claim evidence, slide order and a new PPTX export. Record elapsed restore time, operator, dump age and tested destination. Run the eight-step judge walkthrough at the real URL and retain the previous database during cutover. Real S3 delivery, lifecycle expiry, scheduled execution, off-host restore and public HTTPS judging are pending owner acceptance.

### Estimated monthly cost in USD

Assuming a Hobby workspace, one instance per service and the configured 5 GB database, the frontend is $7, the private API $7, PostgreSQL compute $6 and database storage $1.50 ($0.30/GB). A short daily cron has a $1 monthly minimum. **Estimated Render baseline is $22.50/month**. Cron usage above the minimum, bandwidth, build overages, optional workspace charges and taxes can raise the bill. S3 storage and requests are additional. For example, 30 dumps averaging 100 MB use about 3 GB, or roughly $0.07/month at $0.023/GB in US East before requests, transfer and version overhead. No provider-key spend is included. Confirm the provider quotes before provisioning. [Render pricing](https://render.com/pricing) · [Cron billing](https://render.com/docs/cronjobs) · [S3 pricing](https://aws.amazon.com/s3/pricing/)

## 7. Public judge acceptance

- [ ] Rescan the chosen release images and review the residual Debian advisories with the release owner. For a local repeat, save an image with `docker image save -o candidate.tar IMAGE` and run `trivy image --input candidate.tar --scanners vuln --severity HIGH,CRITICAL`. The dated engineering review records the findings in the locally tested images.
- [ ] Use a fresh browser profile on the final HTTPS URL. Open the health path and inspect the workspace cookie for Secure, HttpOnly and SameSite=Lax. Verify the backend has no provider key and inspect public ingress rules.
- [ ] Import Energy, Business and Technology. Download each original and open it. Generate an energy deck and confirm **Deterministic demo**. Change the wind claim from 46% to 99%, save, filter to **Conflicting**, and inspect the original 46% excerpt.
- [ ] Reorder slides, save, reload, and reopen from Dashboard. Test unsaved navigation. Export, open the PPTX in the judge's presentation editor and inspect text, chart data and evidence notes. On a 12-slide deck, the agenda and appendix label selected entries when the list exceeds six.
- [ ] Open a second fresh profile and confirm the first workspace's private document and deck are inaccessible. Record the tested URL, release commit, test time, backup owner, retention period and restore result before sharing the judging link.
