-- ADR-048: the per-clinic patient privacy notice reveals only published details of an enabled
-- widget of an active clinic, and only to the widget role.
begin;
create extension if not exists pgtap with schema extensions;
set local search_path = extensions, public;

select plan(6);

grant engage_app to postgres with inherit false, set true;
grant engage_widget to postgres with inherit false, set true;
grant usage on schema extensions to engage_app, engage_widget;

insert into public.tenants (id, legal_name, display_name, status) values
  ('10000000-0000-4000-8000-00000000000a', 'Clinic A Ltd', 'Clinic A', 'active'),
  ('10000000-0000-4000-8000-00000000000b', 'Clinic B Ltd', 'Clinic B', 'suspended');
update public.widget_configs set enabled = true
 where tenant_id in ('10000000-0000-4000-8000-00000000000a', '10000000-0000-4000-8000-00000000000b');
insert into public.clinic_profiles (tenant_id, draft) values
  ('10000000-0000-4000-8000-00000000000a',
   '{"public_phone": "+234 801 555 0101", "public_email": "desk@a.example.com", "website_url": "https://a.example.com"}'::jsonb)
on conflict (tenant_id) do update set draft = excluded.draft;
update public.clinic_profiles set published = draft where tenant_id = '10000000-0000-4000-8000-00000000000a';
update public.clinic_profiles set draft = '{"public_phone": "+234 000 DRAFT"}'::jsonb
 where tenant_id = '10000000-0000-4000-8000-00000000000a';
select set_config('test.key_a', (select public_key from public.widget_configs where tenant_id = '10000000-0000-4000-8000-00000000000a'), true);
select set_config('test.key_b', (select public_key from public.widget_configs where tenant_id = '10000000-0000-4000-8000-00000000000b'), true);

set local role engage_widget;
select results_eq($$select display_name, public_phone, public_email, website_url from app_private.widget_privacy(current_setting('test.key_a'))$$,
  $$values ('Clinic A'::text, '+234 801 555 0101'::text, 'desk@a.example.com'::text, 'https://a.example.com'::text)$$,
  'An enabled widget of an active clinic: its PUBLISHED name and contact details (never the draft)');
select is_empty($$select * from app_private.widget_privacy(current_setting('test.key_b'))$$,
  'A suspended clinic reveals nothing');
select is_empty($$select * from app_private.widget_privacy(repeat('0', 32))$$, 'An unknown key reveals nothing');
reset role;
update public.widget_configs set enabled = false where tenant_id = '10000000-0000-4000-8000-00000000000a';
set local role engage_widget;
select is_empty($$select * from app_private.widget_privacy(current_setting('test.key_a'))$$,
  'A switched-off widget reveals nothing');
reset role;
set local role engage_app;
select throws_ok($$select * from app_private.widget_privacy(current_setting('test.key_a'))$$,
  '42501', null, 'The staff role may not use the look-up');
reset role;
set local role anon;
select throws_ok($$select * from app_private.widget_privacy(current_setting('test.key_a'))$$,
  '42501', null, 'Anonymous callers may not use the look-up');
reset role;

select * from finish();
rollback;
