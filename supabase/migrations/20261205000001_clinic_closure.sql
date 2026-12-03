-- Phase 6 (ADR-046): closing a clinic, exporting its data, and deleting it with its stored files.
--
-- * Closing is done by an MFA-verified platform admin and is final: staff lose access and the
--   widget stops at once (both already require a pending/active tenant). The data is kept for 30
--   days (`delete_after`) so an export can still be taken; "delete now" may bring the date
--   forward, never back.
-- * Export: `platform_export_tenant` returns the clinic's records as one JSON document, and
--   `platform_tenant_files` lists its stored files; the API adds the files and streams a ZIP.
--   Secrets are never exported (calendar credentials and webhook secrets, domain tokens).
-- * Deletion: the worker (engage_jobs) deletes a due clinic's stored files through the Storage
--   API first, then `job_delete_closed_tenant` deletes the tenant row (every clinic table cascades)
--   and writes an audit event. A clinic with files left is never deleted, so no file is orphaned.

-- ----- lifecycle columns and rules ---------------------------------------------------------------
alter table public.tenants
  add column closed_at timestamptz,
  add column delete_after timestamptz,
  add constraint tenants_closed_dates check (
    (status = 'closed') = (closed_at is not null and delete_after is not null));

grant update (delete_after) on public.tenants to engage_app;

create or replace function app_private.tenant_lifecycle()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
  if old.status = 'closed' and new.status <> 'closed' then
    raise exception 'a closed clinic cannot be reopened' using errcode = 'check_violation';
  end if;
  if new.status = 'closed' and old.status <> 'closed' then
    new.closed_at := now();
    new.delete_after := now() + interval '30 days';
  elsif new.status <> 'closed' then
    new.closed_at := null;
    new.delete_after := null;
  else
    new.closed_at := old.closed_at;
    if new.delete_after is null or new.delete_after > old.delete_after then
      raise exception 'the deletion date can only be brought forward'
        using errcode = 'check_violation';
    end if;
  end if;
  return new;
end;
$$;
revoke all on function app_private.tenant_lifecycle() from public, anon, authenticated;

create trigger tenants_lifecycle before update on public.tenants
  for each row execute function app_private.tenant_lifecycle();

-- ----- export (platform admins, aal2) ------------------------------------------------------------
create or replace function app_private.platform_tenant_files(p_tenant uuid)
returns table (bucket text, name text, size bigint)
language plpgsql stable security definer
set search_path = ''
as $$
begin
  if not app_private.is_platform_admin() then
    raise exception 'platform admin required' using errcode = 'insufficient_privilege';
  end if;
  return query
    select o.bucket_id::text, o.name::text, coalesce((o.metadata ->> 'size')::bigint, 0)
      from storage.objects o
     where o.bucket_id = 'knowledge-originals' and o.name like p_tenant::text || '/%'
     order by o.name;
end;
$$;
revoke all on function app_private.platform_tenant_files(uuid) from public, anon, authenticated;
grant execute on function app_private.platform_tenant_files(uuid) to engage_app;

create or replace function app_private.platform_export_tenant(p_tenant uuid)
returns jsonb
language plpgsql stable security definer
set search_path = ''
as $$
declare
  v jsonb;
begin
  if not app_private.is_platform_admin() then
    raise exception 'platform admin required' using errcode = 'insufficient_privilege';
  end if;
  if not exists (select 1 from public.tenants where id = p_tenant) then
    return null;
  end if;
  select jsonb_build_object(
    'format', 'zuvoora-engage-export/1',
    'exported_at', now(),
    'clinic', (select to_jsonb(t) from public.tenants t where t.id = p_tenant),
    'profile', (select to_jsonb(p) - 'tenant_id' from public.clinic_profiles p where p.tenant_id = p_tenant),
    'branches', coalesce((select jsonb_agg(to_jsonb(b) order by b.created_at) from public.branches b where b.tenant_id = p_tenant), '[]'),
    'services', coalesce((select jsonb_agg(to_jsonb(s) order by s.created_at) from public.services s where s.tenant_id = p_tenant), '[]'),
    'faqs', coalesce((select jsonb_agg(to_jsonb(f) order by f.created_at) from public.faqs f where f.tenant_id = p_tenant), '[]'),
    'documents', coalesce((select jsonb_agg(to_jsonb(d) || jsonb_build_object('versions', coalesce(
        (select jsonb_agg(to_jsonb(v2) order by v2.version_no) from public.knowledge_document_versions v2
          where v2.document_id = d.id), '[]')) order by d.created_at)
        from public.knowledge_documents d where d.tenant_id = p_tenant), '[]'),
    'website_domains', coalesce((select jsonb_agg(to_jsonb(dm) - 'verification_token' order by dm.created_at)
        from public.tenant_domains dm where dm.tenant_id = p_tenant), '[]'),
    'widget', (select to_jsonb(w) - 'tenant_id' from public.widget_configs w where w.tenant_id = p_tenant),
    'team', coalesce((select jsonb_agg(jsonb_build_object('email', u.email, 'role', m.role,
        'is_active', m.is_active, 'created_at', m.created_at, 'revoked_at', m.revoked_at) order by m.created_at)
        from public.tenant_memberships m join auth.users u on u.id = m.user_id
        where m.tenant_id = p_tenant), '[]'),
    'conversations', coalesce((select jsonb_agg(to_jsonb(c) || jsonb_build_object('messages', coalesce(
        (select jsonb_agg(jsonb_build_object('role', mm.role, 'content', mm.content,
                 'answer_source', mm.answer_source, 'created_at', mm.created_at) order by mm.id)
           from public.messages mm where mm.conversation_id = c.id), '[]')) order by c.started_at)
        from public.conversations c where c.tenant_id = p_tenant), '[]'),
    'call_back_requests', coalesce((select jsonb_agg(to_jsonb(h) order by h.created_at)
        from public.handover_requests h where h.tenant_id = p_tenant), '[]'),
    'calendar_connections', coalesce((select jsonb_agg(to_jsonb(sc) - 'credential_ciphertext'
        - 'credential_key_id' - 'webhook_secret_ciphertext' - 'webhook_key_id' order by sc.connected_at)
        from public.scheduling_connections sc where sc.tenant_id = p_tenant), '[]'),
    'appointment_types', coalesce((select jsonb_agg(to_jsonb(at) order by at.sort_order, at.name)
        from public.appointment_types at where at.tenant_id = p_tenant), '[]'),
    'appointments', coalesce((select jsonb_agg(to_jsonb(a) order by a.start_at)
        from public.appointments a where a.tenant_id = p_tenant), '[]'),
    'subscription', (select to_jsonb(s2) - 'tenant_id' from public.tenant_subscriptions s2 where s2.tenant_id = p_tenant)
  ) into v;
  return v;
end;
$$;
revoke all on function app_private.platform_export_tenant(uuid) from public, anon, authenticated;
grant execute on function app_private.platform_export_tenant(uuid) to engage_app;

-- ----- deletion (worker) -------------------------------------------------------------------------
create or replace function app_private.job_tenants_due_for_deletion()
returns table (tenant_id uuid)
language sql stable security definer
set search_path = ''
as $$
  select t.id from public.tenants t
   where t.status = 'closed' and t.delete_after <= now()
   order by t.delete_after
   limit 20;
$$;
revoke all on function app_private.job_tenants_due_for_deletion() from public, anon, authenticated;
grant execute on function app_private.job_tenants_due_for_deletion() to engage_jobs;

-- Files of a clinic that is due for deletion only; nothing else is visible to the worker.
create or replace function app_private.job_closed_tenant_files(p_tenant uuid)
returns table (bucket text, name text)
language sql stable security definer
set search_path = ''
as $$
  select o.bucket_id::text, o.name::text
    from storage.objects o
    join public.tenants t on t.id = p_tenant
   where t.status = 'closed' and t.delete_after <= now()
     and o.bucket_id = 'knowledge-originals' and o.name like p_tenant::text || '/%'
   order by o.name
   limit 1000;
$$;
revoke all on function app_private.job_closed_tenant_files(uuid) from public, anon, authenticated;
grant execute on function app_private.job_closed_tenant_files(uuid) to engage_jobs;

create or replace function app_private.job_delete_closed_tenant(p_tenant uuid)
returns boolean
language plpgsql volatile security definer
set search_path = ''
as $$
declare
  v_name text;
  v_closed timestamptz;
begin
  select display_name, closed_at into v_name, v_closed
    from public.tenants where id = p_tenant and status = 'closed' and delete_after <= now()
    for update;
  if not found then
    return false;
  end if;
  if exists (select 1 from storage.objects
              where bucket_id = 'knowledge-originals' and name like p_tenant::text || '/%') then
    return false;  -- files first: never orphan a stored file
  end if;
  delete from public.tenants where id = p_tenant;
  insert into public.audit_events (actor_user_id, tenant_id, action, target_type, target_id,
                                   request_id, metadata)
  values ('00000000-0000-0000-0000-000000000000', p_tenant, 'tenant.deleted', 'tenant',
          p_tenant::text, 'job:delete_closed_tenant',
          jsonb_build_object('clinic', v_name, 'closed_at', v_closed));
  return true;
end;
$$;
revoke all on function app_private.job_delete_closed_tenant(uuid) from public, anon, authenticated;
grant execute on function app_private.job_delete_closed_tenant(uuid) to engage_jobs;
