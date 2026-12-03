-- Phase 6 (ADR-046): closing a clinic, exporting it, and deleting it with its stored files.
begin;
create extension if not exists pgtap with schema extensions;
set local search_path = extensions, public;

select plan(28);

grant engage_app to postgres with inherit false, set true;
grant engage_jobs to postgres with inherit false, set true;
grant usage on schema extensions to engage_app, engage_jobs;

create function pg_temp.login(p_email text, p_aal text default 'aal2') returns void language plpgsql as $$
declare v_uid uuid;
begin
  select id into strict v_uid from auth.users where email = p_email;
  perform set_config('request.jwt.claims',
    json_build_object('sub', v_uid, 'role', 'authenticated', 'aal', p_aal)::text, true);
end;
$$;
grant execute on function pg_temp.login(text, text) to engage_app, engage_jobs;

insert into auth.users (id, email) values
  ('00000000-0000-4000-8000-0000000000f1', 'closure.admin@test.invalid'),
  ('00000000-0000-4000-8000-0000000000a1', 'closure.owner@test.invalid');
insert into public.platform_admins (user_id) values ('00000000-0000-4000-8000-0000000000f1');
insert into public.tenants (id, legal_name, display_name, status) values
  ('10000000-0000-4000-8000-00000000000a', 'Clinic A Ltd', 'Clinic A', 'active'),
  ('10000000-0000-4000-8000-00000000000b', 'Clinic B Ltd', 'Clinic B', 'active');
insert into public.tenant_memberships (tenant_id, user_id, role) values
  ('10000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-0000000000a1', 'owner');
insert into public.conversations (id, tenant_id) values
  ('40000000-0000-4000-8000-0000000000a1', '10000000-0000-4000-8000-00000000000a');
insert into public.messages (tenant_id, conversation_id, role, content) values
  ('10000000-0000-4000-8000-00000000000a', '40000000-0000-4000-8000-0000000000a1', 'visitor', 'When are you open?');
insert into public.scheduling_connections (id, tenant_id, provider, credential_ciphertext, credential_key_id) values
  ('70000000-0000-4000-8000-0000000000a1', '10000000-0000-4000-8000-00000000000a', 'calcom', '\x00'::bytea, 'abcdef012345');
insert into storage.objects (bucket_id, name, metadata) values
  ('knowledge-originals', '10000000-0000-4000-8000-00000000000a/d1/v1', '{"size": 11}'),
  ('knowledge-originals', '10000000-0000-4000-8000-00000000000b/d2/v2', '{"size": 22}');

-- 1. Closing (1-6)
select pg_temp.login('closure.owner@test.invalid', 'aal2');
set local role engage_app;
select is_empty($$update public.tenants set status = 'closed' where id = '10000000-0000-4000-8000-00000000000a' returning 1$$,
  'A clinic owner cannot close the clinic');
reset role;
select pg_temp.login('closure.admin@test.invalid', 'aal2');
set local role engage_app;
select lives_ok($$update public.tenants set status = 'closed' where id = '10000000-0000-4000-8000-00000000000a'$$,
  'A platform admin closes the clinic');
select ok((select delete_after between now() + interval '29 days 23 hours' and now() + interval '30 days 1 hour'
             and closed_at is not null from public.tenants where id = '10000000-0000-4000-8000-00000000000a'),
  'Closing sets closed_at and a deletion date 30 days later');
select throws_ok($$update public.tenants set status = 'active' where id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'A closed clinic cannot be reopened');
select throws_ok($$update public.tenants set delete_after = delete_after + interval '1 day' where id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'The deletion date cannot be pushed back');
select throws_ok($$update public.tenants set delete_after = null where id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'The deletion date cannot be removed');
reset role;

-- 2. Export (7-15)
select pg_temp.login('closure.owner@test.invalid', 'aal2');
set local role engage_app;
select throws_ok($$select app_private.platform_export_tenant('10000000-0000-4000-8000-00000000000a')$$,
  '42501', null, 'A clinic owner cannot use the platform export');
select throws_ok($$select * from app_private.platform_tenant_files('10000000-0000-4000-8000-00000000000a')$$,
  '42501', null, 'A clinic owner cannot list the clinic''s stored files');
reset role;
select pg_temp.login('closure.admin@test.invalid', 'aal1');
set local role engage_app;
select throws_ok($$select app_private.platform_export_tenant('10000000-0000-4000-8000-00000000000a')$$,
  '42501', null, 'A platform admin without MFA cannot export');
reset role;
select pg_temp.login('closure.admin@test.invalid', 'aal2');
set local role engage_app;
select is((app_private.platform_export_tenant('10000000-0000-4000-8000-00000000000a')) #>> '{clinic,status}', 'closed',
  'The export includes the clinic, also when closed');
select is((app_private.platform_export_tenant('10000000-0000-4000-8000-00000000000a')) #>> '{conversations,0,messages,0,content}',
  'When are you open?', 'The export includes conversations with their messages');
select is((app_private.platform_export_tenant('10000000-0000-4000-8000-00000000000a')) #>> '{team,0,email}',
  'closure.owner@test.invalid', 'The export includes the team with email addresses');
select ok(not ((app_private.platform_export_tenant('10000000-0000-4000-8000-00000000000a')) -> 'calendar_connections' -> 0
               ?| array['credential_ciphertext', 'credential_key_id', 'webhook_secret_ciphertext', 'webhook_key_id']),
  'The export never contains calendar credentials or webhook secrets');
select results_eq($$select name, size from app_private.platform_tenant_files('10000000-0000-4000-8000-00000000000a')$$,
  $$values ('10000000-0000-4000-8000-00000000000a/d1/v1'::text, 11::bigint)$$,
  'The file list covers this clinic''s files only, with sizes');
select is(app_private.platform_export_tenant('10000000-0000-4000-8000-0000000000ff'), null,
  'An unknown clinic exports nothing');
reset role;

-- 3. Only the worker may delete (16-17)
set local role engage_app;
select throws_ok($$select app_private.job_delete_closed_tenant('10000000-0000-4000-8000-00000000000a')$$,
  '42501', null, 'The app role cannot run the deletion');
select throws_ok($$select * from app_private.job_tenants_due_for_deletion()$$,
  '42501', null, 'The app role cannot list clinics due for deletion');
reset role;

-- 4. Not before the deletion date (18-20)
set local role engage_jobs;
select is_empty($$select * from app_private.job_tenants_due_for_deletion()$$, 'Nothing is due before the date');
select is_empty($$select * from app_private.job_closed_tenant_files('10000000-0000-4000-8000-00000000000a')$$,
  'The worker sees no files of a clinic that is not yet due');
select is(app_private.job_delete_closed_tenant('10000000-0000-4000-8000-00000000000a'), false,
  'A clinic is not deleted before its date');
reset role;

-- 5. "Delete now", files first (21-28)
select pg_temp.login('closure.admin@test.invalid', 'aal2');
set local role engage_app;
select lives_ok($$update public.tenants set delete_after = now() where id = '10000000-0000-4000-8000-00000000000a'$$,
  'A platform admin brings the deletion forward');
reset role;
set local role engage_jobs;
select results_eq($$select tenant_id from app_private.job_tenants_due_for_deletion()$$,
  $$values ('10000000-0000-4000-8000-00000000000a'::uuid)$$, 'The closed clinic is now due; the active one is not');
select results_eq($$select name from app_private.job_closed_tenant_files('10000000-0000-4000-8000-00000000000a')$$,
  $$values ('10000000-0000-4000-8000-00000000000a/d1/v1'::text)$$, 'The worker sees only the due clinic''s files');
select is(app_private.job_delete_closed_tenant('10000000-0000-4000-8000-00000000000a'), false,
  'A clinic with stored files left is not deleted (no orphaned files)');
reset role;
-- Stand-in for the Storage API delete the worker makes (Supabase blocks direct deletes otherwise).
select set_config('storage.allow_delete_query', 'true', true);
delete from storage.objects where name = '10000000-0000-4000-8000-00000000000a/d1/v1';
select set_config('storage.allow_delete_query', 'false', true);
set local role engage_jobs;
select is(app_private.job_delete_closed_tenant('10000000-0000-4000-8000-00000000000a'), true,
  'Once its files are gone, the clinic is deleted');
reset role;
select is((select count(*)::int from public.messages where tenant_id = '10000000-0000-4000-8000-00000000000a')
        + (select count(*)::int from public.conversations where tenant_id = '10000000-0000-4000-8000-00000000000a')
        + (select count(*)::int from public.tenant_memberships where tenant_id = '10000000-0000-4000-8000-00000000000a')
        + (select count(*)::int from public.scheduling_connections where tenant_id = '10000000-0000-4000-8000-00000000000a'),
  0, 'All of the clinic''s data went with it');
select is((select metadata ->> 'clinic' from public.audit_events where action = 'tenant.deleted'
             and tenant_id = '10000000-0000-4000-8000-00000000000a'), 'Clinic A', 'The deletion is audited with the clinic''s name');
select ok((select status = 'active' from public.tenants where id = '10000000-0000-4000-8000-00000000000b')
          and exists (select 1 from storage.objects where name = '10000000-0000-4000-8000-00000000000b/d2/v2'),
  'Another clinic and its files are untouched');

select * from finish();
rollback;
