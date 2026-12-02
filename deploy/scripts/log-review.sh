#!/usr/bin/env bash
# ZUVOORA Engage — privacy review of one environment's container logs (checklist item 31).
#   sudo deploy/scripts/log-review.sh staging|production [hours, default 24]
# Prints only counts, event names and request paths with ids masked: never a log line, a value,
# an address or a query-string value. The output is safe to share. Any non-zero count in
# "Possible personal data or secrets" must be looked at on the server, by the founder.
set -euo pipefail
export LC_ALL=C

case "${1:-}" in
  production) PROJECT=engage-prod ;;
  staging) PROJECT=engage-staging ;;
  *) echo "usage: $0 production|staging [hours]" >&2; exit 2 ;;
esac
HOURS="${2:-24}"
[[ "$HOURS" =~ ^[0-9]{1,3}$ ]] || { echo "hours must be a number" >&2; exit 2; }
[[ $EUID -eq 0 ]] || { echo "run with sudo" >&2; exit 2; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
chmod 700 "$WORK"

echo "== Log review: $1, last ${HOURS} h, $(date -u +%FT%TZ)"
for svc in api worker web; do
  name="$PROJECT-$svc-1"
  if docker inspect "$name" >/dev/null 2>&1; then
    docker logs --since "${HOURS}h" "$name" > "$WORK/$svc.log" 2>&1 || true
  else
    : > "$WORK/$svc.log"
  fi
  echo "   $name: $(wc -l < "$WORK/$svc.log") lines"
done
cat "$WORK"/*.log > "$WORK/all.log"

echo
echo "== Application events (api and worker; name only, values removed)"
cat "$WORK/api.log" "$WORK/worker.log" \
  | grep -E '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9:,]+ (DEBUG|INFO|WARNING|ERROR|CRITICAL) ' \
  | awk '{ev=$5; sub(/=.*/, "", ev); print $3, $4, ev}' | sort | uniq -c | sort -rn | head -40 \
  || true

echo
echo "== API requests (method, path with ids masked, status)"
grep -E '"(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) /' "$WORK/api.log" \
  | sed -E 's/.*"(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) ([^ ?"]*)[^"]*" ([0-9]{3}).*/\1 \2 \3/' \
  | sed -E 's/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/:id/g;
            s#/[A-Za-z0-9_-]{20,}(/|$| )#/:token\1#g; s#/[0-9]+(/|$| )#/:n\1#g' \
  | sort | uniq -c | sort -rn | head -40 \
  || true

echo
echo "== Query-string parameter NAMES seen in API requests (values never shown)"
grep -oE '"(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS) /[^ "]*\?[^ "]*' "$WORK/api.log" \
  | sed -E 's/^[^?]*\?//' | tr '&' '\n' | sed -E 's/=.*//' | sort | uniq -c | sort -rn | head -20 \
  || true

echo
echo "== Possible personal data or secrets (counts only; should all be 0)"
check() {
  local label="$1" pattern="$2" n
  n="$(grep -Eic -- "$pattern" "$WORK/all.log" || true)"
  printf '   %-34s %s\n' "$label" "${n:-0}"
}
check "email addresses (also URL-encoded)" '[A-Za-z0-9._%+-]+(@|%40)[A-Za-z0-9.-]+\.[A-Za-z]{2,}'
check "outgoing-request lines (httpx)" ' INFO httpx '
check "phone-like numbers" '(\+|00)[0-9][0-9 ()-]{8,}[0-9]'
check "JWTs (eyJ...)" 'eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}'
check "Supabase secret keys" 'sb_secret_'
check "OpenRouter keys" 'sk-or-'
check "Resend keys" 're_[A-Za-z0-9]{8,}_'
check "Cal.com keys" 'cal_(live|test)_'
check "the word password with a value" 'password[=:] *[^ ,;]'
check "Python tracebacks" '^Traceback'
