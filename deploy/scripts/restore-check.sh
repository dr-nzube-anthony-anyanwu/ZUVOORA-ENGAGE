#!/usr/bin/env bash
# ZUVOORA Engage — restore drill for one backup (Phase 6G, ADR-044). Run on the FOUNDER'S LAPTOP
# (Git Bash on Windows, or Linux/macOS), never on the server: it needs the backup PRIVATE key.
#
#   deploy/scripts/restore-check.sh <folder with the three .age files> <private key file>
#
# Steps (stops at the first failure; prints counts, never data or keys):
#   1. decrypt the manifest; the two encrypted files must match its SHA-256 fingerprints
#   2. start a scratch database (the Supabase Postgres image, no ports published) and restore
#      the database dump into it, decrypted on the fly (no plaintext dump on disk)
#   3. every table's row count must equal the manifest; the last migration must match; row
#      level security must be on for every public table, and policies must exist
#   4. the stored-files archive (also decrypted on the fly): every file's size and SHA-256
#      must match its index, and the files must be exactly those listed in the restored database
#   5. remove the scratch database; print the timings
#
# Needs: docker, age, python3 (or python). Uses no network except pulling the image once.
set -euo pipefail

FOLDER="${1:-}"; KEY="${2:-}"
[[ -d "$FOLDER" && -f "$KEY" ]] || { echo "usage: $0 <backup folder> <private key file>" >&2; exit 2; }
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../.." && pwd)"
IMAGE="${RESTORE_IMAGE:-public.ecr.aws/supabase/postgres:17.12.0.000}"
NAME="engage-restore-check-$$"
PY=""
for candidate in python3 python; do  # Windows has a python3 "install from the Store" stub
  if command -v "$candidate" >/dev/null && "$candidate" -c 'import sys' 2>/dev/null; then
    PY="$(command -v "$candidate")"; break
  fi
done
[[ -n "$PY" ]] || { echo "python 3 is required" >&2; exit 2; }
export MSYS_NO_PATHCONV=1  # Git Bash: keep container paths as written
native() { if command -v cygpath >/dev/null; then cygpath -w "$1"; else printf '%s' "$1"; fi; }
# Windows tools (age.exe, python.exe) do not understand /d/... paths once conversion is off.
if command -v cygpath >/dev/null; then FOLDER="$(cygpath -m "$FOLDER")"; KEY="$(cygpath -m "$KEY")"; fi

say() { printf '%s %s\n' "$(date +%H:%M:%S)" "$*"; }
die() { say "RESTORE CHECK FAILED: $*" >&2; exit 1; }
START=$(date +%s)
cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; rm -rf "$TMP"; }
TMP="$(mktemp -d)"; trap cleanup EXIT

shopt -s nullglob
manifests=("$FOLDER"/*-manifest.json.age); dumps=("$FOLDER"/*-database.dump.age); tars=("$FOLDER"/*-files.tar.age)
(( ${#manifests[@]} == 1 && ${#dumps[@]} == 1 && ${#tars[@]} == 1 )) ||
  die "the folder must hold exactly one backup (manifest, database and files .age)"

# ----- 1. manifest and fingerprints -----------------------------------------------------------
say "1. manifest"
age -d -i "$KEY" "${manifests[0]}" > "$TMP/manifest.json" || die "could not decrypt the manifest (wrong key?)"
field() { "$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); v=d
for k in sys.argv[2].split("."): v=v[k]
print(v)' "$(native "$TMP/manifest.json")" "$1"; }
[[ "$(sha256sum "${dumps[0]}" | cut -d' ' -f1)" == "$(field database.sha256)" ]] || die "database file fingerprint differs from the manifest"
[[ "$(sha256sum "${tars[0]}" | cut -d' ' -f1)" == "$(field files.sha256)" ]] || die "files archive fingerprint differs from the manifest"
say "   backup of $(field environment) started $(field started_at); fingerprints match"

# ----- 2. scratch database and restore --------------------------------------------------------
say "2. restore into a scratch database"
docker run -d --name "$NAME" -e POSTGRES_PASSWORD="$(head -c 18 /dev/urandom | base64 | tr -dc A-Za-z0-9)" \
  "$IMAGE" >/dev/null || die "could not start the scratch database"
for _ in $(seq 1 90); do
  docker exec "$NAME" pg_isready -U postgres -h 127.0.0.1 -q 2>/dev/null && break; sleep 2
done
sleep 5  # the image finishes its own setup after accepting connections
psql_s() { docker exec -i "$NAME" psql -U supabase_admin -h 127.0.0.1 -X -q -v ON_ERROR_STOP=1 "$@"; }
psql_s -d postgres -c "create database restore_check" || die "could not create the scratch database"
# Our own roles are cluster-wide, so they are not in the dump (supabase/migrations creates them).
for role in $(grep -rhoiE "create role [a-z_]+" "$REPO/supabase/migrations" | awk '{print tolower($3)}' | sort -u); do
  psql_s -d postgres -c "create role $role nologin" || die "could not create role $role"
done
RESTORE_START=$(date +%s)
age -d -i "$KEY" "${dumps[0]}" \
  | docker exec -i "$NAME" pg_restore -U supabase_admin -h 127.0.0.1 -d restore_check \
      --no-owner --no-privileges 2> "$TMP/restore.err" || true
# The only acceptable error: the target already has an empty "public" schema.
if grep -E "error:" "$TMP/restore.err" | grep -vqE 'schema "public" already exists|errors ignored on restore: 1$'; then
  grep -E "error:" "$TMP/restore.err" | head -5 >&2
  die "pg_restore reported errors"
fi
say "   restored in $(( $(date +%s) - RESTORE_START )) s"

# ----- 3. database checks ---------------------------------------------------------------------
say "3. database checks"
q() { psql_s -d restore_check -At -F "$(printf '\t')" -c "$1"; }
q "select n.nspname || '.' || c.relname,
   (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', n.nspname, c.relname), false, true, '')))[1]::text
   from pg_class c join pg_namespace n on n.oid = c.relnamespace
   where c.relkind in ('r', 'p') and n.nspname in ('public','app_private','auth','storage','supabase_migrations') order by 1" \
  > "$TMP/restored-counts.tsv"
"$PY" - "$(native "$TMP/manifest.json")" "$(native "$TMP/restored-counts.tsv")" <<'PY' || die "row counts differ"
import json, sys
expected = json.load(open(sys.argv[1]))["row_counts"]
restored = {}
for line in open(sys.argv[2]):
    if line.strip():
        table, count = line.rstrip("\n").split("\t")
        restored[table] = int(count)
diff = sorted(t for t in set(expected) | set(restored) if expected.get(t) != restored.get(t))
for t in diff[:10]:
    print(f"   {t}: manifest {expected.get(t)}, restored {restored.get(t)}", file=sys.stderr)
print(f"   {len(restored)} tables, {sum(restored.values())} rows; differences: {len(diff)}")
sys.exit(1 if diff else 0)
PY
[[ "$(q "select max(version) from supabase_migrations.schema_migrations")" == "$(field last_migration)" ]] \
  || die "last migration differs from the manifest"
no_rls="$(q "select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace
  where n.nspname = 'public' and c.relkind = 'r' and not c.relrowsecurity")"
policies="$(q "select count(*) from pg_policies where schemaname in ('public', 'storage')")"
[[ "$no_rls" == 0 ]] || die "$no_rls public tables without row level security"
(( policies > 0 )) || die "no row level security policies restored"
users="$(q "select count(*) from auth.users")"
latest_audit="$(q "select coalesce(max(occurred_at)::text, 'none') from public.audit_events")"
say "   last migration $(field last_migration); RLS on every public table; $policies policies; $users sign-in accounts; latest audit event $latest_audit"

# ----- 4. stored files ------------------------------------------------------------------------
say "4. stored files"
q "select bucket_id, name, coalesce(metadata->>'size', '0') from storage.objects order by 1, 2" > "$TMP/restored-objects.tsv"
age -d -i "$KEY" "${tars[0]}" \
  | "$PY" "$(native "$REPO/deploy/backup/verify_files.py")" "$(native "$TMP/restored-objects.tsv")" "$(field files.objects)" \
  || die "stored files check failed"

say "RESTORE CHECK PASSED in $(( $(date +%s) - START )) s (backup $(field environment), $(field started_at))"
