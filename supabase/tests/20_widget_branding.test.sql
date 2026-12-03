-- ADR-047: clinic branding of the chat widget: format checks, who may change it, public look-up.
begin;
create extension if not exists pgtap with schema extensions;
set local search_path = extensions, public;

select plan(13);

grant engage_app to postgres with inherit false, set true;
grant engage_widget to postgres with inherit false, set true;
grant usage on schema extensions to engage_app, engage_widget;

create function pg_temp.login(p_email text) returns void language plpgsql as $$
declare v_uid uuid;
begin
  select id into strict v_uid from auth.users where email = p_email;
  perform set_config('request.jwt.claims',
    json_build_object('sub', v_uid, 'role', 'authenticated', 'aal', 'aal1')::text, true);
end;
$$;
grant execute on function pg_temp.login(text) to engage_app;

insert into auth.users (id, email) values
  ('00000000-0000-4000-8000-0000000000a1', 'brand.owner@test.invalid'),
  ('00000000-0000-4000-8000-0000000000a3', 'brand.reception@test.invalid');
insert into public.tenants (id, legal_name, display_name, status) values
  ('10000000-0000-4000-8000-00000000000a', 'Clinic A Ltd', 'Clinic A', 'active'),
  ('10000000-0000-4000-8000-00000000000b', 'Clinic B Ltd', 'Clinic B', 'suspended');
insert into public.tenant_memberships (tenant_id, user_id, role) values
  ('10000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-0000000000a1', 'owner'),
  ('10000000-0000-4000-8000-00000000000a', '00000000-0000-4000-8000-0000000000a3', 'receptionist');
update public.widget_configs set enabled = true, brand_color = '#0e6e70', launcher_label = 'Book or ask'
 where tenant_id in ('10000000-0000-4000-8000-00000000000a', '10000000-0000-4000-8000-00000000000b');
select set_config('test.key_a', (select public_key from public.widget_configs where tenant_id = '10000000-0000-4000-8000-00000000000a'), true);
select set_config('test.key_b', (select public_key from public.widget_configs where tenant_id = '10000000-0000-4000-8000-00000000000b'), true);

-- 1. Format checks (1-5)
select throws_ok($$update public.widget_configs set brand_color = 'red' where tenant_id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'A colour must be #rrggbb');
select throws_ok($$update public.widget_configs set launcher_label = repeat('x', 41) where tenant_id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'The button text is at most 40 characters');
select throws_ok($$update public.widget_configs set launcher_label = 'Chat' || chr(10) || 'now' where tenant_id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'The button text has no control characters');
select throws_ok($$update public.widget_configs set logo_png = '<svg/>'::bytea, logo_updated_at = now() where tenant_id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'Only a PNG can be stored as the logo');
select throws_ok($$update public.widget_configs set logo_png = '\x89504e470d0a1a0a'::bytea || decode(repeat('00', 102400), 'hex'), logo_updated_at = now() where tenant_id = '10000000-0000-4000-8000-00000000000a'$$,
  '23514', null, 'The stored logo is at most 100 KB');

-- 2. Who may change it (6-8)
select pg_temp.login('brand.reception@test.invalid');
set local role engage_app;
select is_empty($$update public.widget_configs set brand_color = '#000000' where tenant_id = '10000000-0000-4000-8000-00000000000a' returning 1$$,
  'A receptionist cannot change the branding');
reset role;
select pg_temp.login('brand.owner@test.invalid');
set local role engage_app;
select isnt_empty($$update public.widget_configs set brand_color = '#0b2258', logo_png = '\x89504e470d0a1a0a00'::bytea, logo_updated_at = now() where tenant_id = '10000000-0000-4000-8000-00000000000a' returning 1$$,
  'The owner changes the colour and the logo');
select is_empty($$update public.widget_configs set brand_color = '#000000' where tenant_id = '10000000-0000-4000-8000-00000000000b' returning 1$$,
  'The owner cannot change another clinic''s branding');
reset role;

-- 3. The public look-up for the chat button (9-13)
set local role engage_widget;
select results_eq($$select brand_color, launcher_label from app_private.widget_launcher(current_setting('test.key_a'))$$,
  $$values ('#0b2258'::text, 'Book or ask'::text)$$, 'An enabled widget of an active clinic: colour and text');
select is_empty($$select * from app_private.widget_launcher(current_setting('test.key_b'))$$,
  'A suspended clinic reveals nothing');
select is_empty($$select * from app_private.widget_launcher(repeat('0', 32))$$, 'An unknown key reveals nothing');
reset role;
update public.widget_configs set enabled = false where tenant_id = '10000000-0000-4000-8000-00000000000a';
set local role engage_widget;
select is_empty($$select * from app_private.widget_launcher(current_setting('test.key_a'))$$,
  'A switched-off widget reveals nothing');
reset role;
set local role engage_app;
select throws_ok($$select * from app_private.widget_launcher(current_setting('test.key_a'))$$,
  '42501', null, 'Only the widget role may use the look-up');
reset role;

select * from finish();
rollback;
