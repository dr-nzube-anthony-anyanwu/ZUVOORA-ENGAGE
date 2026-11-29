-- Phase 6G: backup records and the daily operations check.
begin;
create extension if not exists pgtap with schema extensions;
set local search_path = extensions, public;

select plan(16);

grant engage_app to postgres with inherit false, set true;
grant engage_jobs to postgres with inherit false, set true;
grant usage on schema extensions to engage_app, engage_jobs;

-- Isolate from other tests' jobs (rolled back at the end).
delete from app_private.jobs;
delete from app_private.backup_runs;

create function pg_temp.backup(p_hours_ago int, p_db bigint, p_files bigint, p_disk int default 40)
returns void language sql as $$
  insert into app_private.backup_runs (environment, started_at, finished_at, database_bytes,
    files_bytes, file_count, disk_used_percent, object_prefix)
  values ('staging', now() - make_interval(hours => p_hours_ago) - interval '5 minutes',
          now() - make_interval(hours => p_hours_ago), p_db, p_files, 3, p_disk, 'staging/test');
$$;

-- 1-2: before any backup, a missing backup is reported only when backups are expected.
select is(app_private.ops_findings(false), '{}'::text[], 'no backups yet and none expected: quiet');
select is(app_private.ops_findings(true), '{backup_missing}'::text[], 'expected but never run: missing');

-- 3-4: a recent backup is fine; one older than 26 hours is missing (even if not "expected").
select pg_temp.backup(30, 1000, 1000);
select is(app_private.ops_findings(false), '{backup_missing}'::text[], 'last backup 30 h ago: missing');
select pg_temp.backup(2, 1000, 1000);
select is(app_private.ops_findings(true), '{}'::text[], 'recent backup of a similar size: quiet');

-- 5-6: shrinking below half of the previous backup, and a nearly full disk.
select pg_temp.backup(1, 400, 500);
select is(app_private.ops_findings(true), '{backup_shrank}'::text[], 'below half the previous size');
select pg_temp.backup(0, 900, 1000, 85);
select is(app_private.ops_findings(true), '{disk_nearly_full}'::text[], 'disk at 85%: reported');

-- 7: a job that died in the last 24 hours.
insert into app_private.jobs (kind, payload, idempotency_key, status, finished_at)
values ('handover_alert', '{}', 'test/dead', 'dead', now() - interval '1 hour'),
       ('handover_alert', '{}', 'test/old-dead', 'dead', now() - interval '3 days');
select is(app_private.ops_findings(true), '{disk_nearly_full,dead_jobs:1}'::text[],
  'only dead jobs from the last 24 hours count');
delete from app_private.jobs;
delete from app_private.backup_runs;
select pg_temp.backup(1, 1000, 1000);

-- 8: close to Resend's daily allowance.
insert into app_private.jobs (kind, payload, idempotency_key, status, finished_at, result)
select 'handover_alert', '{}', 'test/sent/' || g, 'done', now(), '{"message_id": "m"}'
  from generate_series(1, 80) g;
select is(app_private.ops_findings(true), '{emails_today:80}'::text[], '80 emails sent today');
delete from app_private.jobs;

-- 9-12: the worker role queues at most one alert per day, with finding codes only.
select pg_temp.backup(30, 1000, 1000);
delete from app_private.backup_runs where finished_at > now() - interval '26 hours';
set local role engage_jobs;
select is(app_private.queue_ops_alert(true), '{backup_missing}'::text[], 'worker role runs the check');
select is(app_private.queue_ops_alert(true), '{backup_missing}'::text[], 'second run the same day');
reset role;
select is((select count(*)::int from app_private.jobs where kind = 'ops_alert'), 1,
  'only one alert job per day');
select is((select payload from app_private.jobs where kind = 'ops_alert'),
  '{"findings": ["backup_missing"]}'::jsonb, 'the alert carries finding codes only');

-- 13: nothing to report queues nothing.
delete from app_private.jobs;
select pg_temp.backup(1, 1000, 1000);
set local role engage_jobs;
select is(app_private.queue_ops_alert(true), '{}'::text[], 'healthy: empty findings');
reset role;
select is((select count(*)::int from app_private.jobs), 0, 'healthy: no alert queued');

-- 15-16: no application role reads backup records or runs the check.
set local role engage_jobs;
select throws_ok('select count(*) from app_private.backup_runs', '42501', null,
  'the worker role cannot read backup records');
reset role;
set local role engage_app;
select throws_ok('select app_private.queue_ops_alert(true)', '42501', null,
  'the dashboard/API role cannot run the check');
reset role;

select * from finish();
rollback;
