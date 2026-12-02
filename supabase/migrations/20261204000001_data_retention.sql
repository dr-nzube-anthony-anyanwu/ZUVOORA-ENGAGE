-- Phase 6 (R17, D12, ADR-045): automatic deletion of personal data past its retention period.
--
-- Schedule (provisional until the legal review, D12):
-- * Conversations: 12 months after the last activity (last message, closing, call-back update),
--   and only once no appointment links to them any more. Messages and call-back requests go
--   with them (ON DELETE CASCADE).
-- * Appointments (attendee name, email, phone): 12 months after the appointment time or the last
--   update, whichever is later. Deleted before their conversations, so no unlink resets the clock.
-- * Scheduling provider events (webhook deduplication records): 90 days.
-- * Audit events: 24 months. The audit log stays append-only for every role; the only exception
--   is this function deleting rows older than 24 months (a transaction-local flag that only the
--   database owner's DELETE honours). TRUNCATE stays forbidden.
-- Demo requests (12 months) and finished jobs (30 days) are purged by their own functions.
--
-- The worker (role engage_jobs) calls app_private.purge_expired_data() every hour. Each call
-- removes at most p_batch rows per category, so a large backlog is cleared over several runs
-- with short transactions. Encrypted backups keep deleted data for at most 31 days (ADR-044).

-- ----- audit log: allow only the retention delete -----------------------------------------------
create or replace function app_private.reject_audit_mutation()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  if tg_op = 'DELETE'
     and current_setting('engage.audit_retention', true) = 'on'
     and old.occurred_at < now() - interval '24 months'
     and current_user not in ('engage_app', 'engage_widget', 'engage_api', 'engage_jobs',
                              'authenticated', 'anon', 'service_role') then
    return old;
  end if;
  raise exception 'audit_events is append-only' using errcode = 'insufficient_privilege';
end;
$$;
revoke all on function app_private.reject_audit_mutation() from public, anon, authenticated;

-- ----- the purge ---------------------------------------------------------------------------------
create or replace function app_private.purge_expired_data(p_batch integer default 5000)
returns jsonb
language plpgsql volatile security definer
set search_path = ''
as $$
declare
  v_batch integer := least(greatest(coalesce(p_batch, 5000), 1), 50000);
  v_conversations integer;
  v_appointments integer;
  v_provider_events integer;
  v_audit_events integer;
begin
  -- Appointments first: deleting a conversation would unlink its appointments, and that update
  -- would reset their updated_at (and so their retention clock).
  with expired as (
    select a.id
      from public.appointments a
     where greatest(a.updated_at, coalesce(a.end_at, a.start_at)) < now() - interval '12 months'
     limit v_batch
  ), gone as (
    delete from public.appointments a using expired e where a.id = e.id returning 1
  )
  select count(*)::integer into v_appointments from gone;

  with expired as (
    select c.id
      from public.conversations c
     where greatest(
             c.last_message_at,
             coalesce(c.closed_at, '-infinity'),
             coalesce((select max(greatest(h.updated_at, coalesce(h.resolved_at, '-infinity')))
                         from public.handover_requests h where h.conversation_id = c.id),
                      '-infinity')
           ) < now() - interval '12 months'
       -- A conversation waits for its appointments: they are deleted first, by their own rule.
       and not exists (select 1 from public.appointments a where a.conversation_id = c.id)
     limit v_batch
  ), gone as (
    delete from public.conversations c using expired e where c.id = e.id returning 1
  )
  select count(*)::integer into v_conversations from gone;

  with expired as (
    select p.id from app_private.provider_events p
     where p.received_at < now() - interval '90 days'
     limit v_batch
  ), gone as (
    delete from app_private.provider_events p using expired e where p.id = e.id returning 1
  )
  select count(*)::integer into v_provider_events from gone;

  perform set_config('engage.audit_retention', 'on', true);
  with expired as (
    select ae.id from public.audit_events ae
     where ae.occurred_at < now() - interval '24 months'
     limit v_batch
  ), gone as (
    delete from public.audit_events ae using expired e where ae.id = e.id returning 1
  )
  select count(*)::integer into v_audit_events from gone;
  perform set_config('engage.audit_retention', 'off', true);

  return jsonb_build_object(
    'conversations', v_conversations,
    'appointments', v_appointments,
    'provider_events', v_provider_events,
    'audit_events', v_audit_events);
end;
$$;
revoke all on function app_private.purge_expired_data(integer) from public, anon, authenticated;
grant execute on function app_private.purge_expired_data(integer) to engage_jobs;
