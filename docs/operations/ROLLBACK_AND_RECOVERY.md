# Rollback, Backups and Recovery

Part of [PHASE6_DEPLOYMENT_PLAN.md](PHASE6_DEPLOYMENT_PLAN.md) (stages 6G and 6I).

**Status: rollback scripts built in 6A (2026-11-25; `deploy.sh` also rolls back automatically when a health check fails); backups, restore check and operations alerts built in 6G (2026-11-29, ADR-044).** The
cycle was proven locally and in CI; the first real drill (staging backup from B2, 2026-12-01) passed in 46 s
and is recorded in `IMPLEMENTATION.md`. Do not rely on production backups until a production drill is recorded.

## 1. Targets for the pilot (to be confirmed by the founder)

| Measure | Target | How |
|---|---|---|
| RPO (data that may be lost) | ≤ 24 hours; minutes if point-in-time recovery is bought | Supabase daily backups plus our nightly encrypted dump |
| RTO (time to be working again) | ≤ 4 hours | Scripted redeploy and a practised restore |
| Code rollback | ≤ 10 minutes | Previous image digests kept on the server |

## 2. Rolling back a release

### Code only (no database change, or a backward-compatible one)

```bash
cd /opt/zuvoora-engage/app
sudo deploy/scripts/rollback.sh production      # swaps release.env with release.env.previous
```

Then run the smoke tests, note the event in `releases.log`, and tell the founder.

### A migration caused the problem

Migrations are written to be backward compatible (see `PRODUCTION_DEPLOYMENT.md` §1), so in most
cases rolling back the **code** is enough while a fix is prepared.

**Never** edit or delete an applied migration. Fix forward with a new migration, tested on staging
first.

Restoring the database to an earlier time is the last resort, because it loses everything written
since that time. Only the founder decides it (§3).

### A bad configuration value

Fix `/opt/zuvoora-engage/<env>/.env` and run `sudo deploy/scripts/deploy.sh <env> --current`. To switch AI off
quickly, set `AI_ENABLED=false` and `AI_VISION_ENABLED=false` and redeploy. Answers fall back to
the facts-first responder.

### The proxy or DNS is broken

- Validate before reloading: `caddy validate`, or `nginx -t`.
- Restore the previous proxy config file (kept as `*.bak-<date>`) and reload.
- At Cloudflare, revert the record. Changes take effect within minutes.

## 3. Backups (ADR-044)

| What | How | Where | Kept |
|---|---|---|---|
| Database (Supabase daily backup) | **Not available on the Free plan (D2).** Our own copy below is the only backup until the upgrade. | — | — |
| Database (our copy) | Nightly `deploy/scripts/backup.sh`: `pg_dump` 17, custom format, schemas `public`, `app_private`, `auth`, `storage`, `supabase_migrations`, streamed into `age` | Backblaze B2, write-only key, Object Lock (Governance) | 30 days locked, deleted after 31 |
| Stored documents (all Storage buckets) | Same run: every `storage.objects` entry downloaded through the Storage API (sizes checked), one tar streamed into `age` | Same bucket | Same |
| Manifest | Row count of every table, last migration, SHA-256 of both encrypted files (encrypted too) | Same bucket | Same |
| Encryption keys and secrets | Bitwarden, plus the **backup private key** on two USB sticks; `INTEGRATIONS_ENCRYPTION_KEY` in Bitwarden | Founder | Always |
| Server configuration | Git (`deploy/`); env files only on the server and in Bitwarden | — | — |

Objects are written to `<bucket>/<env>/<yyyy>/<mm>/<UTC stamp>/` as
`engage-<env>-<stamp>-database.dump.age`, `-files.tar.age` and `-manifest.json.age`.

### Rules
- The server can **write** backups but cannot **list, read or delete** them. Only the founder's
  offline private key can decrypt a backup. Losing that key loses every backup.
- Nothing unencrypted is written to the server's disk: dumps and archives are streamed into `age`.
- A backup that has never been restored is not trusted. Run the restore check **monthly** and
  after every major migration.
- Staging is backed up while it is used to prove the cycle (synthetic data only).
- A successful run records one row in `app_private.backup_runs`. The worker's hourly operations
  check emails `OPS_ALERT_EMAIL` (at most once a day) when the last success is older than 26 hours,
  a backup is under half the previous size, the disk is ≥ 80% full, jobs died, or ≥ 80 emails were
  sent today.

### Server set-up (once per environment)
1. `sudo apt install age` (encryption only uses the public key).
2. `sudo install -m 600 -o root -g root /opt/zuvoora-engage/app/deploy/env/backup.env.example /opt/zuvoora-engage/<env>/backup.env`, then replace every `REPLACE`.
3. Install and enable the timer (see the header of `deploy/backup/engage-backup@.service`).
4. Run once by hand: `sudo systemctl start engage-backup@<env>.service`, then
   `sudo journalctl -u engage-backup@<env> -n 20` must end with `backup OK`.
5. Set `OPS_EXPECT_BACKUPS=true` and `OPS_ALERT_EMAIL` in the environment's `.env`, redeploy.

## 4. Restore drill (monthly, on the founder's laptop)

Never on the server, never into production. The target is a throwaway local container.

1. Backblaze → **Browse Files** → the environment → the latest date folder → download the three
   `.age` files into an empty folder.
2. Insert the USB stick with the private key.
3. In Git Bash, from the repository folder:
   `bash deploy/scripts/restore-check.sh <folder> <path to the private key file>`
4. It must end with `RESTORE CHECK PASSED`. It checks the fingerprints, restores into a scratch
   database (decrypted on the fly, no ports published), and requires identical row counts for
   every table, the same last migration, RLS on every public table, restored policies, and every
   stored file matching its size and SHA-256. The scratch database is removed afterwards.
5. Record the date, the duration, the sizes and any problems in `IMPLEMENTATION.md`.
6. Delete the downloaded folder and remove the USB stick.

### Disaster recovery into a new project (documented; not yet rehearsed)
Used if a Supabase project is lost. Not rehearsed yet: the Free organisation allows only two
projects (ADR-044).
1. Stop writes: `docker compose … stop api worker` for the environment.
2. Create a new Supabase project in the same region; apply the repository migrations
   (`supabase db push` from a linked ops folder) and the Auth settings (`config push`).
3. Decrypt the database dump on the laptop and restore the data only:
   `pg_restore --data-only --no-owner --disable-triggers -n public -n app_private -n auth -n storage`
   with `session_replication_role = replica` (connected as `postgres` through the session pooler).
4. Upload the stored files from the archive to the same bucket paths with the service key.
5. Recreate the `engage_*` role passwords, update `DATABASE_URL`, `SUPABASE_URL` and keys in the
   env file, redeploy, run the smoke checks, then re-run `restore-check.sh` on the next backup.

## 5. Disaster scenarios

| Scenario | First steps |
|---|---|
| **VPS lost or unbootable** | Order or restore a VPS (snapshot if available). Run [CONTABO_VPS_SETUP.md](CONTABO_VPS_SETUP.md) §3, recreate the env files from the password manager, run `deploy.sh` with the last release, and point DNS to the new IP. The data is safe in Supabase. |
| **Supabase outage** | The API reports `/health/ready` 503 and the widget shows "chat not available". Wait, and follow Supabase status. Do not fail over to another database without the founder. |
| **Data corrupted by a bug** | Stop writes: put the affected clinic on hold (suspend), or stop the `api` and `worker` containers. Assess with the founder. Restore the affected rows from a backup into a scratch database and copy them back with a reviewed script; otherwise do a point-in-time restore. |
| **Leaked secret** | Rotate it immediately (`PRODUCTION_DEPLOYMENT.md` §5) and check provider logs for misuse. If patient data may be affected, start the incident procedure (§6). |
| **AI cost spike** | The budgets stop calls automatically. Also set `AI_ENABLED=false` and check the OpenRouter activity page. The key's own credit limit is the hard stop. |
| **Disk full** | Run `sudo docker system df`, prune old Engage images (`PRODUCTION_DEPLOYMENT.md` §4) and check the log caps. Never delete ZUVOORA's data. |

## 6. Suspected data breach — first hour

1. **Contain.** Revoke the exposed keys, suspend affected accounts or clinics, and block the
   source at Cloudflare.
2. **Preserve evidence.** Keep the logs (`docker compose logs > file`), the audit events and the
   provider logs. Do not wipe anything.
3. **Assess.** Which clinics and which data were involved, and when.
4. **Inform the founder and the legal or privacy lead.** Follow the notification duties in the
   incident runbook, [INCIDENT_RESPONSE.md](INCIDENT_RESPONSE.md) §6 (Nigeria Data Protection Act
   2023 and the NDPC rules, and the clinics' DPAs).
5. Fix, independently retest, and write a post-incident report.
