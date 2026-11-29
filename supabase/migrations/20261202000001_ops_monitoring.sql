-- Phase 6G: backup records and the daily operations check (ADR-044).
--
-- * deploy/scripts/backup.sh records every SUCCESSFUL nightly backup in app_private.backup_runs
--   (connected as the project's postgres role, which owns app_private). A failed or missing
--   backup leaves no row; the check below notices the gap.
-- * The worker calls app_private.queue_ops_alert() hourly (role engage_jobs). When something
--   needs attention it queues ONE 'ops_alert' email job per UTC day for the operator; the job
--   carries finding codes and counts only (no clinic or patient data).

create table app_private.backup_runs (
  id bigint generated always as identity primary key,
  environment text not null check (environment in ('staging', 'production')),
  started_at timestamptz not null,
  finished_at timestamptz not null default now(),
  database_bytes bigint not null check (database_bytes > 0),
  files_bytes bigint not null check (files_bytes >= 0),
  file_count integer not null check (file_count >= 0),
  disk_used_percent smallint check (disk_used_percent between 0 and 100),
  object_prefix text not null check (char_length(object_prefix) between 1 and 300),
  check (finished_at >= started_at)
);
create index backup_runs_finished_idx on app_private.backup_runs (finished_at desc);
revoke all on app_private.backup_runs from public, anon, authenticated, service_role;

-- Finding codes: backup_missing, backup_shrank, disk_nearly_full, dead_jobs:<n>,
-- emails_today:<n> (Resend Free allows 100 a day, shared with Supabase Auth emails).
create or replace function app_private.ops_findings(p_expect_backups boolean)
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
  return findings;
end;
$$;
revoke all on function app_private.ops_findings(boolean) from public, anon, authenticated;

-- Hourly from the worker: at most one alert email per UTC day.
create or replace function app_private.queue_ops_alert(p_expect_backups boolean)
returns text[]
language plpgsql volatile security definer
set search_path = ''
as $$
declare
  findings text[] := app_private.ops_findings(p_expect_backups);
begin
  if cardinality(findings) > 0 then
    perform app_private.enqueue_job('ops_alert', null, jsonb_build_object('findings', findings),
      'ops_alert/' || to_char(now() at time zone 'utc', 'YYYY-MM-DD'));
  end if;
  return findings;
end;
$$;
revoke all on function app_private.queue_ops_alert(boolean) from public, anon, authenticated;
grant execute on function app_private.queue_ops_alert(boolean) to engage_jobs;

alter table app_private.jobs drop constraint jobs_kind_check;
alter table app_private.jobs add constraint jobs_kind_check check (kind in
  ('handover_alert', 'domain_lapsed', 'booking_confirmation', 'booking_alert', 'booking_reconcile',
   'booking_reminder', 'booking_cancelled', 'quota_alert', 'demo_request_alert', 'ops_alert'));
