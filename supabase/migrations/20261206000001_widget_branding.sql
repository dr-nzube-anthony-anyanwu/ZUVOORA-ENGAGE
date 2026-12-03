-- ADR-047: clinic branding of the chat widget (all plans).
--
-- * brand_color: the clinic's colour for the chat button, header, Send button and the patient's
--   own messages. The API refuses colours on which neither white nor dark text is readable (WCAG
--   4.5:1) and picks the text colour itself; the database keeps the format honest.
-- * launcher_label: the text on the chat button on the clinic's website.
-- * logo_png: the clinic's logo, already virus-scanned and re-encoded by the API's isolated image
--   process (fresh PNG, at most 256 x 256, no metadata). The database only accepts a real PNG
--   signature up to 100 KB. It is shown in the chat header as a data: URI.
-- Writes go through the existing RLS policy (owners/admins of the clinic, or platform admins).

alter table public.widget_configs
  add column brand_color text check (brand_color ~ '^#[0-9a-f]{6}$'),
  add column launcher_label text check (char_length(launcher_label) between 1 and 40
                                        and launcher_label !~ '[[:cntrl:]]'),
  add column logo_png bytea check (octet_length(logo_png) <= 102400
                                   and substring(logo_png from 1 for 8) = '\x89504e470d0a1a0a'::bytea),
  add column logo_updated_at timestamptz,
  add constraint widget_configs_logo_dated check ((logo_png is null) = (logo_updated_at is null));

grant update (brand_color, launcher_label, logo_png, logo_updated_at)
  on public.widget_configs to engage_app;
-- The chat window reads its own clinic's branding (the existing RLS policy limits the row).
grant select (brand_color, launcher_label, logo_png) on public.widget_configs to engage_widget;

-- The chat button's colour and text, looked up by the public key the clinic put on its website.
-- Only for an enabled widget of an active clinic; nothing else is revealed.
create or replace function app_private.widget_launcher(p_public_key text)
returns table (brand_color text, launcher_label text)
language sql stable security definer
set search_path = ''
as $$
  select w.brand_color, w.launcher_label
    from public.widget_configs w
    join public.tenants t on t.id = w.tenant_id
   where w.public_key = p_public_key and w.enabled and t.status = 'active';
$$;
revoke all on function app_private.widget_launcher(text) from public, anon, authenticated;
grant execute on function app_private.widget_launcher(text) to engage_widget;
