"""ADR-048: the per-clinic patient privacy notice, via the real API and the engage_widget role."""

from __future__ import annotations

import json

import pytest

from tests.integration.test_widget_api import site  # noqa: F401 (fixture)

pytestmark = pytest.mark.integration


@pytest.fixture
def published(admin_db, world, site):  # noqa: F811
    """Clinic A publishes contact details; its name carries markup that must be escaped."""
    admin_db.execute(
        "insert into public.clinic_profiles (tenant_id) values (%s) on conflict do nothing",
        (world.tenant_a,),
    )
    name, draft, profile = admin_db.execute(
        "select t.display_name, p.draft, p.published from public.tenants t "
        "join public.clinic_profiles p on p.tenant_id = t.id where t.id = %s",
        (world.tenant_a,),
    ).fetchone()
    admin_db.execute(
        "update public.tenants set display_name = %s where id = %s",
        ("Clinic A <script>alert(1)</script> & Eyes", world.tenant_a),
    )
    details = json.dumps(
        {
            "public_phone": "+234 801 555 0101",
            "public_email": "front.desk@clinic-a.example.com",
            "website_url": "javascript:alert(1)",
        }
    )
    # Only the current draft can be published (content trigger), so set both together.
    admin_db.execute(
        "update public.clinic_profiles set draft = %s::jsonb, published = %s::jsonb "
        "where tenant_id = %s",
        (details, details, world.tenant_a),
    )
    yield site
    admin_db.execute(
        "update public.tenants set display_name = %s where id = %s", (name, world.tenant_a)
    )
    if profile is None:
        admin_db.execute(
            "update public.clinic_profiles set published = null where tenant_id = %s",
            (world.tenant_a,),
        )
    else:
        admin_db.execute(
            "update public.clinic_profiles set draft = %s::jsonb, published = %s::jsonb "
            "where tenant_id = %s",
            (json.dumps(profile), json.dumps(profile), world.tenant_a),
        )
    admin_db.execute(
        "update public.clinic_profiles set draft = %s::jsonb where tenant_id = %s",
        (json.dumps(draft), world.tenant_a),
    )


def test_notice_names_the_clinic_and_escapes_its_details(client, world, published):
    response = client.get(f"/widget/v1/privacy?key={published['key']}")
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/html")
    csp = response.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "frame-ancestors 'none'" in csp
    assert "script-src" not in csp  # no scripts at all
    assert response.headers["x-robots-tag"] == "noindex"
    assert response.headers["cache-control"] == "public, max-age=300, no-transform"
    # Cloudflare must not rewrite e-mail addresses into script-decoded links (CSP blocks them).
    assert "<!--email_off-->" in response.text and "<!--/email_off-->" in response.text

    page = response.text
    assert "Clinic A &lt;script&gt;alert(1)&lt;/script&gt; &amp; Eyes" in page
    assert "<script" not in page
    assert "+234 801 555 0101" in page
    assert 'href="mailto:front.desk@clinic-a.example.com"' in page
    assert "javascript:" not in page  # only http(s) websites become links
    assert "12 months" in page and "does not give medical advice" in page
    assert "privacy@engage.zuvoora.com" in page


def test_nothing_from_another_clinic(client, admin_db, world, published):
    b_name = admin_db.execute(
        "select display_name from public.tenants where id = %s", (world.tenant_b,)
    ).fetchone()[0]
    page = client.get(f"/widget/v1/privacy?key={published['key']}").text
    assert b_name not in page
    # Clinic B has no enabled widget, so its key shows nothing.
    other = client.get(f"/widget/v1/privacy?key={published['b_key']}")
    assert other.status_code == 404
    assert b_name not in other.text


def test_unknown_disabled_or_inactive_clinic_gets_404(client, admin_db, world, published):
    for key in ("", "not-a-key", "x" * 64):
        response = client.get("/widget/v1/privacy", params={"key": key})
        assert response.status_code == 404, key
        assert "Clinic A" not in response.text

    admin_db.execute(
        "update public.widget_configs set enabled = false where tenant_id = %s", (world.tenant_a,)
    )
    try:
        assert client.get(f"/widget/v1/privacy?key={published['key']}").status_code == 404
    finally:
        admin_db.execute(
            "update public.widget_configs set enabled = true where tenant_id = %s",
            (world.tenant_a,),
        )

    admin_db.execute(
        "update public.tenants set status = 'suspended' where id = %s", (world.tenant_a,)
    )
    try:
        assert client.get(f"/widget/v1/privacy?key={published['key']}").status_code == 404
    finally:
        admin_db.execute(
            "update public.tenants set status = 'active' where id = %s", (world.tenant_a,)
        )
