-- ADR-048: the patient privacy notice Engage shows for each clinic (linked from the chat).
--
-- The notice is a public page, like the chat itself: it is looked up by the clinic's public widget
-- key and shows only what the clinic has PUBLISHED (its name, public phone, public email and
-- website). Nothing is returned for an unknown key, a switched-off widget or a clinic that is not
-- active, so the page never reveals more than the clinic's own website already shows.

create or replace function app_private.widget_privacy(p_public_key text)
returns table (display_name text, public_phone text, public_email text, website_url text)
language sql stable security definer
set search_path = ''
as $$
  select t.display_name,
         p.published ->> 'public_phone',
         p.published ->> 'public_email',
         p.published ->> 'website_url'
    from public.widget_configs w
    join public.tenants t on t.id = w.tenant_id
    left join public.clinic_profiles p on p.tenant_id = w.tenant_id and p.archived_at is null
   where w.public_key = p_public_key and w.enabled and t.status = 'active';
$$;
revoke all on function app_private.widget_privacy(text) from public, anon, authenticated;
grant execute on function app_private.widget_privacy(text) to engage_widget;
