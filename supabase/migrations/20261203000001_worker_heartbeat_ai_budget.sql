-- Phase 6H: close two alerting gaps found while preparing the security tests (ADR-044 addendum).
--
-- 1. Worker heartbeat in the database. The operations check runs INSIDE the worker, so a stopped
--    worker could not report itself. The worker now records `seen_at` about once a minute; the
--    public endpoint /health/worker answers 503 when it is older than 5 minutes, and UptimeRobot
--    watches that endpoint. Nothing but the age is exposed.
-- 2. AI budget findings: the hourly check reports platform AI spend at ≥ 80% of the daily or
--    monthly cap (the caps are settings, passed in by the worker), using the same windows as
--    app_private.ai_spend().

create table app_private.worker_heartbeat (
  id boolean primary key default true check (id),
  seen_at timestamptz not null
);
revoke all on app_private.worker_heartbeat from public, anon, authenticated, service_role;

create or replace function app_private.touch_worker_heartbeat()
returns void
language sql volatile security definer
set search_path = ''
as $$
  insert into app_private.worker_heartbeat (id, seen_at) values (true, now())
  on conflict (id) do update set seen_at = excluded.seen_at;
$$;
revoke all on function app_private.touch_worker_heartbeat() from public, anon, authenticated;
grant execute on function app_private.touch_worker_heartbeat() to engage_jobs;

-- Seconds since the worker was last seen; null if it never ran.
create or replace function app_private.worker_heartbeat_age()
returns integer
language sql stable security definer
set search_path = ''
as $$
  select extract(epoch from now() - seen_at)::integer from app_private.worker_heartbeat where id;
$$;
revoke all on function app_private.worker_heartbeat_age() from public, anon, authenticated;
grant execute on function app_private.worker_heartbeat_age() to engage_jobs;

-- ----- operations check with AI budget findings ------------------------------------------------
drop function app_private.queue_ops_alert(boolean);
drop function app_private.ops_findings(boolean);

-- Finding codes: backup_missing, backup_shrank, disk_nearly_full, dead_jobs:<n>,
-- emails_today:<n>, ai_daily_budget:<percent>, ai_monthly_budget:<percent>.
create or replace function app_private.ops_findings(
  p_expect_backups boolean, p_ai_daily_cap numeric default null,
  p_ai_monthly_cap numeric default null
)
returns text[]
language plpgsql stable security definer
set search_path = ''
as $$
declare
  findings text[] := '{}'::text[];
  latest app_private.backup_runs;
  previous app_private.backup_runs;
  dead integer;
  sent integer;
  spent_today numeric;
  spent_month numeric;
  percent integer;
begin
  select * into latest from app_private.backup_runs order by finished_at desc, id desc limit 1;
  if (p_expect_backups or latest.id is not null)
     and (latest.id is null or latest.finished_at < now() - interval '26 hours') then
    findings := findings || 'backup_missing'::text;
  end if;
  if latest.id is not null then
    select * into previous from app_private.backup_runs
     where id <> latest.id order by finished_at desc, id desc limit 1;
    if previous.id is not null
       and (latest.database_bytes + latest.files_bytes) * 2
           < (previous.database_bytes + previous.files_bytes) then
      findings := findings || 'backup_shrank'::text;
    end if;
    if latest.disk_used_percent >= 80 then
      findings := findings || 'disk_nearly_full'::text;
    end if;
  end if;

  select count(*) into dead from app_private.jobs
   where status = 'dead' and finished_at > now() - interval '24 hours';
  if dead > 0 then
    findings := findings || ('dead_jobs:' || dead);
  end if;

  select count(*) into sent from app_private.jobs
   where status = 'done' and result ? 'message_id'
     and finished_at >= date_trunc('day', now() at time zone 'utc') at time zone 'utc';
  if sent >= 80 then
    findings := findings || ('emails_today:' || sent);
  end if;

  select coalesce(sum(cost_usd) filter (where occurred_at >= date_trunc('day', now())), 0),
         coalesce(sum(cost_usd), 0)
    into spent_today, spent_month
    from public.usage_events where occurred_at >= date_trunc('month', now());
  if p_ai_daily_cap > 0 then
    percent := floor(spent_today * 100 / p_ai_daily_cap);
    if percent >= 80 then
      findings := findings || ('ai_daily_budget:' || percent);
    end if;
  end if;
  if p_ai_monthly_cap > 0 then
    percent := floor(spent_month * 100 / p_ai_monthly_cap);
    if percent >= 80 then
      findings := findings || ('ai_monthly_budget:' || percent);
    end if;
  end if;
  return findings;
end;
$$;
revoke all on function app_private.ops_findings(boolean, numeric, numeric)
  from public, anon, authenticated;

create or replace function app_private.queue_ops_alert(
  p_expect_backups boolean, p_ai_daily_cap numeric default null,
  p_ai_monthly_cap numeric default null
)
returns text[]
language plpgsql volatile security definer
set search_path = ''
as $$
declare
  findings text[] := app_private.ops_findings(p_expect_backups, p_ai_daily_cap, p_ai_monthly_cap);
begin
  if cardinality(findings) > 0 then
    perform app_private.enqueue_job('ops_alert', null, jsonb_build_object('findings', findings),
      'ops_alert/' || to_char(now() at time zone 'utc', 'YYYY-MM-DD'));
  end if;
  return findings;
end;
$$;
revoke all on function app_private.queue_ops_alert(boolean, numeric, numeric)
  from public, anon, authenticated;
grant execute on function app_private.queue_ops_alert(boolean, numeric, numeric) to engage_jobs;
