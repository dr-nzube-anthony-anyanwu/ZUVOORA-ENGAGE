#!/usr/bin/env bash
# ZUVOORA Engage — nightly encrypted backup of one environment (Phase 6G, ADR-044).
#
#   sudo deploy/scripts/backup.sh production      # normally started by engage-backup@.timer
#   sudo deploy/scripts/backup.sh staging
#
# What it does (stops at the first failure; a failed run records nothing, so the hourly
# operations check reports "backup missing"):
#   1. database: pg_dump (custom format) of public, app_private, auth, storage and
#      supabase_migrations, streamed straight into `age` (no plaintext on disk)
#   2. stored files: every storage.objects entry downloaded (storage_export.py) into a tar,
#      streamed into `age`
#   3. manifest: row count of every table, last migration, sizes, SHA-256 of the encrypted files
#   4. upload to Backblaze B2 with the WRITE-ONLY key (Object Lock keeps each copy 30 days)
#   5. one row in app_private.backup_runs (sizes, file count, disk use)
#
# Encryption uses only the PUBLIC key(s) in deploy/backup/age-recipients.txt; the server can
# lock backups but never open them. Secret values are read from root-only files, passed to
# tools through the environment (never arguments) and never printed.
#
# Settings: /opt/zuvoora-engage/<env>/backup.env (root:root 600)
#   BACKUP_DATABASE_URL   postgresql://postgres.<ref>:<password>@<pooler>:5432/postgres?sslmode=require
#   B2_ENDPOINT           s3.<region>.backblazeb2.com
#   B2_BUCKET             bucket name
#   B2_KEY_ID, B2_APPLICATION_KEY   the write-only key
# plus SUPABASE_URL and SUPABASE_SECRET_KEY from the environment's .env.
#
# Test mode (local machine only): ENGAGE_BACKUP_LOCAL_TARGET=<dir> copies to that directory
# instead of B2 (still through rclone), ENGAGE_BACKUP_ALLOW_NON_ROOT=1 skips the root check and
# ENGAGE_BACKUP_TEST_RECIPIENTS=<file> encrypts to a throwaway test key instead of the founder's.
set -euo pipefail

ENV_NAME="${1:-}"
case "$ENV_NAME" in
  production|staging) ;;
  *) echo "usage: $0 production|staging" >&2; exit 2 ;;
esac
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
BASE="${ENGAGE_BASE:-/opt/zuvoora-engage}"
DIR="$BASE/$ENV_NAME"
ENV_FILE="$DIR/.env"
BACKUP_ENV="$DIR/backup.env"
RECIPIENTS="$REPO/deploy/backup/age-recipients.txt"
[[ "${ENGAGE_BACKUP_ALLOW_NON_ROOT:-}" == 1 && -n "${ENGAGE_BACKUP_TEST_RECIPIENTS:-}" ]] &&
  RECIPIENTS="$ENGAGE_BACKUP_TEST_RECIPIENTS"   # local tests only: a throwaway key pair
EXPORTER="$REPO/deploy/backup/storage_export.py"
PYTHON="${PYTHON:-python3}"
LOCAL_TARGET="${ENGAGE_BACKUP_LOCAL_TARGET:-}"
# Pinned tool images (digest = exact bytes; tags only for readability).
PG_IMAGE="postgres:17.11-alpine@sha256:e5d2edd28b1f8d40a0a6c0c9cdc545b19b56a0d5d88f94bc11a97d970d4700d0"
RCLONE_IMAGE="rclone/rclone:1.76.0@sha256:7cbeec24a44f206067597c0368be4de90ae19a64d5113c7d1938bd737a81e466"
SCHEMAS=(public app_private auth storage supabase_migrations)

say() { printf '%s %s\n' "$(date -u +%H:%M:%SZ)" "$*"; }
die() { say "BACKUP FAILED: $*" >&2; exit 1; }

# ----- checks ---------------------------------------------------------------------------------
if [[ "${ENGAGE_BACKUP_ALLOW_NON_ROOT:-}" != 1 ]]; then
  [[ $EUID -eq 0 ]] || die "run with sudo"
  for f in "$ENV_FILE" "$BACKUP_ENV"; do
    [[ -f "$f" ]] || die "missing $f"
    [[ "$(stat -c '%U:%a' "$f")" == "root:600" ]] || die "$f must be owned by root with mode 600"
  done
fi
[[ -z "$LOCAL_TARGET" || "${ENGAGE_BACKUP_ALLOW_NON_ROOT:-}" == 1 ]] ||
  die "ENGAGE_BACKUP_LOCAL_TARGET is for local tests only"
command -v age >/dev/null || die "age is not installed (sudo apt install age)"
command -v docker >/dev/null || die "docker is not available"
grep -Eq '^age1[0-9a-z]{58}$' "$RECIPIENTS" || die "no age public key in $RECIPIENTS"

# Read KEY=value without executing the file (env files are data, not scripts).
value() {
  local line
  line="$(grep -E "^$1=" "$2" | tail -n1 || true)"
  printf '%s' "${line#*=}"
}
DB_URL="$(value BACKUP_DATABASE_URL "$BACKUP_ENV")"
SUPABASE_URL="$(value SUPABASE_URL "$ENV_FILE")"
SUPABASE_SECRET_KEY="$(value SUPABASE_SECRET_KEY "$ENV_FILE")"
[[ "$DB_URL" == postgresql://* ]] || die "BACKUP_DATABASE_URL is not set in backup.env"
[[ -n "$SUPABASE_URL" && -n "$SUPABASE_SECRET_KEY" ]] || die "SUPABASE_URL/SUPABASE_SECRET_KEY missing in .env"
if [[ -z "$LOCAL_TARGET" ]]; then
  B2_ENDPOINT="$(value B2_ENDPOINT "$BACKUP_ENV")"; B2_BUCKET="$(value B2_BUCKET "$BACKUP_ENV")"
  B2_KEY_ID="$(value B2_KEY_ID "$BACKUP_ENV")"; B2_APPLICATION_KEY="$(value B2_APPLICATION_KEY "$BACKUP_ENV")"
  [[ "$B2_ENDPOINT" =~ ^s3\.[a-z0-9-]+\.backblazeb2\.com$ ]] || die "B2_ENDPOINT looks wrong"
  [[ "$B2_BUCKET" =~ ^[a-z0-9-]{6,63}$ ]] || die "B2_BUCKET looks wrong"
  [[ -n "$B2_KEY_ID" && -n "$B2_APPLICATION_KEY" ]] || die "B2 key missing in backup.env"
fi
export DB_URL SUPABASE_URL SUPABASE_SECRET_KEY

STARTED="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
PREFIX="$ENV_NAME/$(date -u +%Y/%m)/$STAMP"
umask 077
WORK="$(mktemp -d "${TMPDIR:-/var/tmp}/engage-backup.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
mkdir "$WORK/out"
NAME="engage-$ENV_NAME-$STAMP"

# psql/pg_dump in the pinned image; the URL travels in the environment, not the arguments.
pg() { docker run --rm -i --network "${ENGAGE_BACKUP_NETWORK:-bridge}" -e DB_URL "$PG_IMAGE" "$@"; }
sql() { pg sh -c 'psql "$DB_URL" -X -q -v ON_ERROR_STOP=1 -At -F "$2" -c "$1"' sh "$1" $'	'; }

say "backup $ENV_NAME -> $PREFIX"

# ----- 1. database ----------------------------------------------------------------------------
say "1. database"
schema_args=""
for s in "${SCHEMAS[@]}"; do schema_args+=" -n $s"; done
pg sh -c "pg_dump \"\$DB_URL\" -Fc --no-owner --no-privileges$schema_args" \
  | age -R "$RECIPIENTS" > "$WORK/out/$NAME-database.dump.age"
[[ "${PIPESTATUS[0]}" == 0 && "${PIPESTATUS[1]}" == 0 ]] || die "database dump failed"
DB_BYTES="$(stat -c %s "$WORK/out/$NAME-database.dump.age")"
(( DB_BYTES > 1024 )) || die "database dump is suspiciously small ($DB_BYTES bytes)"

# ----- 2. stored files ------------------------------------------------------------------------
say "2. stored files"
sql "select bucket_id, name, coalesce(metadata->>'size', '0') from storage.objects order by 1, 2" \
  > "$WORK/objects.tsv" || die "could not list stored files"
FILE_COUNT="$(grep -c . "$WORK/objects.tsv" || true)"
"$PYTHON" "$EXPORTER" < "$WORK/objects.tsv" | age -R "$RECIPIENTS" > "$WORK/out/$NAME-files.tar.age"
[[ "${PIPESTATUS[0]}" == 0 && "${PIPESTATUS[1]}" == 0 ]] || die "stored files export failed"
FILES_BYTES="$(stat -c %s "$WORK/out/$NAME-files.tar.age")"
rm -f "$WORK/objects.tsv"

# ----- 3. manifest ----------------------------------------------------------------------------
say "3. manifest"
in_list="$(printf "'%s'," "${SCHEMAS[@]}")"; in_list="${in_list%,}"
COUNTS="$(sql "select n.nspname || '.' || c.relname,
  (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', n.nspname, c.relname), false, true, '')))[1]::text
  from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where c.relkind in ('r', 'p') and n.nspname in ($in_list) order by 1")" || die "row counts failed"
MIGRATION="$(sql "select max(version) from supabase_migrations.schema_migrations")" || die "migration version failed"
DB_SHA="$(sha256sum "$WORK/out/$NAME-database.dump.age" | cut -d' ' -f1)"
FILES_SHA="$(sha256sum "$WORK/out/$NAME-files.tar.age" | cut -d' ' -f1)"
{
  printf '{\n "environment": "%s",\n "started_at": "%s",\n "last_migration": "%s",\n' \
    "$ENV_NAME" "$STARTED" "$MIGRATION"
  printf ' "database": {"file": "%s", "bytes": %s, "sha256": "%s"},\n' \
    "$NAME-database.dump.age" "$DB_BYTES" "$DB_SHA"
  printf ' "files": {"file": "%s", "bytes": %s, "sha256": "%s", "objects": %s},\n' \
    "$NAME-files.tar.age" "$FILES_BYTES" "$FILES_SHA" "$FILE_COUNT"
  printf ' "row_counts": {'
  printf '%s\n' "$COUNTS" | awk -F'\t' 'NF==2 {printf "%s\"%s\": %s", (n++ ? ", " : ""), $1, $2}'
  printf '}\n}\n'
} | age -R "$RECIPIENTS" > "$WORK/out/$NAME-manifest.json.age"

# ----- 4. upload ------------------------------------------------------------------------------
say "4. upload"
if [[ -n "$LOCAL_TARGET" ]]; then
  mkdir -p "$LOCAL_TARGET/$PREFIX"
  docker run --rm -v "$WORK/out:/data:ro" -v "$LOCAL_TARGET:/target" "$RCLONE_IMAGE" \
    copy /data "/target/$PREFIX" --no-check-dest -q || die "upload (local test target) failed"
else
  # Write-only key: it may not list, HEAD or read. --s3-no-check-bucket (no bucket check),
  # --no-check-dest (no listing), --s3-no-head (no HEAD after upload), and --s3-no-head-object
  # plus the trailing "/" (otherwise rclone HEADs the destination, gets 403, cannot list either
  # and wrongly concludes "is a file not a directory"; seen on staging 2026-12-01).
  # Object Lock (bucket default retention) protects each object for 30 days.
  RCLONE_CONFIG_B2_TYPE=s3 RCLONE_CONFIG_B2_PROVIDER=Other \
  RCLONE_CONFIG_B2_ENDPOINT="https://$B2_ENDPOINT" \
  RCLONE_CONFIG_B2_ACCESS_KEY_ID="$B2_KEY_ID" RCLONE_CONFIG_B2_SECRET_ACCESS_KEY="$B2_APPLICATION_KEY" \
  docker run --rm -v "$WORK/out:/data:ro" \
    -e RCLONE_CONFIG_B2_TYPE -e RCLONE_CONFIG_B2_PROVIDER -e RCLONE_CONFIG_B2_ENDPOINT \
    -e RCLONE_CONFIG_B2_ACCESS_KEY_ID -e RCLONE_CONFIG_B2_SECRET_ACCESS_KEY \
    "$RCLONE_IMAGE" copy /data "b2:$B2_BUCKET/$PREFIX/" \
    --s3-no-check-bucket --s3-no-head-object --no-check-dest --s3-no-head --retries 3 -q \
    || die "upload to B2 failed"
fi

# ----- 5. record ------------------------------------------------------------------------------
say "5. record"
DISK="$(df --output=pcent / | tail -n1 | tr -dc '0-9')"
sql "insert into app_private.backup_runs (environment, started_at, database_bytes, files_bytes,
  file_count, disk_used_percent, object_prefix)
  values ('$ENV_NAME', '$STARTED', $DB_BYTES, $FILES_BYTES, $FILE_COUNT, ${DISK:-null}, '$PREFIX')" \
  >/dev/null || die "could not record the backup run"

say "backup OK: database $DB_BYTES bytes, $FILE_COUNT stored files ($FILES_BYTES bytes), disk ${DISK:-?}%"
