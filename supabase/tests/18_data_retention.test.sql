-- Phase 6 (R17, D12, ADR-045): automatic deletion past the retention periods; the audit log
-- stays append-only except for the retention delete.
begin;
create extension if not exists pgtap with schema extensions;
set local search_path = extensions, public;

select plan(20);

grant engage_app to postgres with inherit false, set true;
grant engage_jobs to postgres with inherit false, set true;
grant usage on schema extensions to engage_app, engage_jobs;

insert into public.tenants (id, legal_name, display_name, status) values
  ('10000000-0000-4000-8000-00000000000a', 'Clinic A Ltd', 'Clinic A', 'active');
insert into public.scheduling_connections (id, tenant_id, provider, credential_ciphertext, credential_key_id) values
  ('70000000-0000-4000-8000-0000000000a1', '10000000-0000-4000-8000-00000000000a', 'calcom', '\x00'::bytea, 'abcdef012345');

-- Conversations: c1 old; c2 recent; c3 old but its call-back was updated recently; c4 old but its
-- appointment was last month; c5 old; c6 old with an old appointment (batching must never unlink
-- an appointment before deleting it, which would reset its retention clock).
insert into public.conversations (id, tenant_id) values
  ('40000000-0000-4000-8000-0000000000c1', '10000000-0000-4000-8000-00000000000a'),
  ('40000000-0000-4000-8000-0000000000c2', '10000000-0000-4000-8000-00000000000a'),
  ('40000000-0000-4000-8000-0000000000c3', '10000000-0000-4000-8000-00000000000a'),
  ('40000000-0000-4000-8000-0000000000c4', '10000000-0000-4000-8000-00000000000a'),
  ('40000000-0000-4000-8000-0000000000c5', '10000000-0000-4000-8000-00000000000a'),
  ('40000000-0000-4000-8000-0000000000c6', '10000000-0000-4000-8000-00000000000a');
insert into public.messages (tenant_id, conversation_id, role, content) values
  ('10000000-0000-4000-8000-00000000000a', '40000000-0000-4000-8000-0000000000c1', 'visitor', 'Old question'),
  ('10000000-0000-4000-8000-00000000000a', '40000000-0000-4000-8000-0000000000c2', 'visitor', 'Recent question');
insert into public.handover_requests (tenant_id, conversation_id, contact_name, contact_email, consent_given) values
  ('10000000-0000-4000-8000-00000000000a', '40000000-0000-4000-8000-0000000000c1', 'Ada Test', 'ada@example.com', true),
  ('10000000-0000-4000-8000-00000000000a', '40000000-0000-4000-8000-0000000000c3', 'Ben Test', 'ben@example.com', true);
insert into public.appointments (id, tenant_id, connection_id, conversation_id, provider,
    provider_event_type_id, type_name, start_at, attendee_name, attendee_email, attendee_time_zone, consent_given) values
  ('80000000-0000-4000-8000-0000000000a1', '10000000-0000-4000-8000-00000000000a', '70000000-0000-4000-8000-0000000000a1',
   '40000000-0000-4000-8000-0000000000c1', 'calcom', '101', 'Eye exam', now(), 'Ada Test', 'ada@example.com', 'Africa/Lagos', true),
  ('80000000-0000-4000-8000-0000000000a4', '10000000-0000-4000-8000-00000000000a', '70000000-0000-4000-8000-0000000000a1',
   '40000000-0000-4000-8000-0000000000c4', 'calcom', '101', 'Eye exam', now(), 'Cy Test', 'cy@example.com', 'Africa/Lagos', true),
  ('80000000-0000-4000-8000-0000000000a6', '10000000-0000-4000-8000-00000000000a', '70000000-0000-4000-8000-0000000000a1',
   '40000000-0000-4000-8000-0000000000c6', 'calcom', '101', 'Eye exam', now(), 'Di Test', 'di@example.com', 'Africa/Lagos', true);
insert into app_private.provider_events (connection_id, event_key, trigger, result) values
  ('70000000-0000-4000-8000-0000000000a1', repeat('a', 64), 'BOOKING_CANCELLED', 'applied'),
  ('70000000-0000-4000-8000-0000000000a1', repeat('b', 64), 'BOOKING_CANCELLED', 'applied');
insert into public.audit_events (occurred_at, actor_user_id, tenant_id, action, target_id) values
  (now() - interval '25 months', '00000000-0000-4000-8000-0000000000a1', '10000000-0000-4000-8000-00000000000a', 'retention.test_old', 'old'),
  (now() - interval '23 months', '00000000-0000-4000-8000-0000000000a1', '10000000-0000-4000-8000-00000000000a', 'retention.test_recent', 'recent');

-- Test setup only: back-date the rows (the triggers rightly forbid this for everyone).
alter table public.conversations disable trigger user;
alter table public.handover_requests disable trigger user;
alter table public.appointments disable trigger user;
update public.conversations set last_message_at = now() - interval '13 months', started_at = now() - interval '14 months'
 where id in ('40000000-0000-4000-8000-0000000000c1', '40000000-0000-4000-8000-0000000000c3',
              '40000000-0000-4000-8000-0000000000c4', '40000000-0000-4000-8000-0000000000c5',
              '40000000-0000-4000-8000-0000000000c6');
update public.conversations set last_message_at = now() - interval '11 months'
 where id = '40000000-0000-4000-8000-0000000000c2';
update public.handover_requests set created_at = now() - interval '13 months', updated_at = now() - interval '13 months'
 where conversation_id = '40000000-0000-4000-8000-0000000000c1';
update public.handover_requests set created_at = now() - interval '13 months', updated_at = now() - interval '2 months'
 where conversation_id = '40000000-0000-4000-8000-0000000000c3';
update public.appointments set start_at = now() - interval '14 months', updated_at = now() - interval '13 months'
 where id in ('80000000-0000-4000-8000-0000000000a1', '80000000-0000-4000-8000-0000000000a6');
update public.appointments set start_at = now() - interval '1 month', updated_at = now() - interval '13 months'
 where id = '80000000-0000-4000-8000-0000000000a4';
alter table public.conversations enable trigger user;
alter table public.handover_requests enable trigger user;
alter table public.appointments enable trigger user;
update app_private.provider_events set received_at = now() - interval '91 days' where event_key = repeat('a', 64);
update app_private.provider_events set received_at = now() - interval '10 days' where event_key = repeat('b', 64);

-- 1. Only the worker role may run the purge (1)
set local role engage_app;
select throws_ok('select app_private.purge_expired_data()', '42501', null, 'The app role cannot run the purge');
reset role;

-- 2. Batch size: one row per category per call; three old conversations take three calls (2-4)
set local role engage_jobs;
select is((app_private.purge_expired_data(1)) ->> 'conversations', '1', 'A batch of 1 deletes one old conversation');
select is((app_private.purge_expired_data(1)) ->> 'conversations', '1', 'The next batch deletes another');
select is((app_private.purge_expired_data(1)) ->> 'conversations', '1', 'The third batch deletes the last');
reset role;

-- 3. What was deleted and what stays (5-13)
select results_eq(
  $$select id from public.conversations where tenant_id = '10000000-0000-4000-8000-00000000000a' order by id$$,
  $$values ('40000000-0000-4000-8000-0000000000c2'::uuid), ('40000000-0000-4000-8000-0000000000c3'::uuid),
           ('40000000-0000-4000-8000-0000000000c4'::uuid)$$,
  'Kept: recent activity, a recent call-back update, a recent appointment');
select is((select count(*)::int from public.messages where conversation_id = '40000000-0000-4000-8000-0000000000c1'), 0,
  'Messages of a deleted conversation are gone');
select is((select count(*)::int from public.messages where conversation_id = '40000000-0000-4000-8000-0000000000c2'), 1,
  'Messages of a kept conversation stay');
select is((select count(*)::int from public.handover_requests where conversation_id = '40000000-0000-4000-8000-0000000000c1'), 0,
  'The call-back request of a deleted conversation is gone');
select is((select count(*)::int from public.handover_requests where conversation_id = '40000000-0000-4000-8000-0000000000c3'), 1,
  'A recently updated call-back request stays');
select results_eq($$select id from public.appointments where tenant_id = '10000000-0000-4000-8000-00000000000a'$$,
  $$values ('80000000-0000-4000-8000-0000000000a4'::uuid)$$,
  'Old appointments deleted (never unlinked first); last month''s appointment kept');
select results_eq($$select event_key from app_private.provider_events
                    where connection_id = '70000000-0000-4000-8000-0000000000a1'$$,
  $$values (repeat('b', 64))$$, 'Provider events older than 90 days are deleted');
select results_eq($$select target_id from public.audit_events where action like 'retention.test%'$$,
  $$values ('recent'::text)$$, 'Audit events older than 24 months are deleted; newer ones stay');
select is(current_setting('engage.audit_retention', true), 'off', 'The audit retention flag is switched off again');

-- 4. Nothing left to delete (14)
set local role engage_jobs;
select is(app_private.purge_expired_data(),
  '{"conversations": 0, "appointments": 0, "provider_events": 0, "audit_events": 0}'::jsonb,
  'A second run deletes nothing');
reset role;

-- 5. The audit log is still append-only outside the purge (15-20)
insert into public.audit_events (occurred_at, actor_user_id, action, target_id) values
  (now() - interval '30 months', '00000000-0000-4000-8000-0000000000a1', 'retention.test_direct', 'direct');
select throws_ok($$delete from public.audit_events where target_id = 'direct'$$, '42501', null,
  'Even the owner cannot delete an old audit event directly');
select throws_ok($$update public.audit_events set target_id = 'x' where target_id = 'direct'$$, '42501', null,
  'Audit events cannot be changed');
select set_config('engage.audit_retention', 'on', true);
select throws_ok($$delete from public.audit_events where target_id = 'recent'$$, '42501', null,
  'With the flag on, an audit event newer than 24 months still cannot be deleted');
select throws_ok($$update public.audit_events set target_id = 'x' where target_id = 'direct'$$, '42501', null,
  'With the flag on, audit events still cannot be changed');
select throws_ok($$truncate public.audit_events$$, '42501', null, 'The audit log cannot be truncated');
select set_config('engage.audit_retention', 'off', true);
set local role engage_jobs;
select throws_ok($$delete from public.audit_events where target_id = 'direct'$$, '42501', null,
  'The worker role cannot delete audit events directly');
reset role;

select * from finish();
rollback;
