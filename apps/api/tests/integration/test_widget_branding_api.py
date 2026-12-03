"""ADR-047: clinic branding of the chat (colour, button text, logo) through the real API."""

from __future__ import annotations

import base64
import io

import pytest
from PIL import Image

from tests.integration.test_answering_api import chat  # noqa: F401 (fixture)

pytestmark = pytest.mark.integration


def url(world, path: str = "") -> str:
    return f"/api/v1/tenants/{world.tenant_a}/widget{path}"


def png(size=(600, 300), colour=(11, 34, 88, 255)) -> bytes:
    buffer = io.BytesIO()
    image = Image.new("RGBA", size, colour)
    image.info["Comment"] = "secret-metadata"
    image.save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture
def reset_branding(admin_db, world):
    yield
    admin_db.execute(
        "update public.widget_configs set brand_color = null, launcher_label = null, "
        "logo_png = null, logo_updated_at = null where tenant_id = %s",
        (world.tenant_a,),
    )


def test_colour_and_button_text(client, world, reset_branding):
    saved = client.patch(url(world), headers=world.a_owner.auth,
                         json={"brand_color": "#0E6E70", "launcher_label": "  Book or ask  "})
    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["brand_color"] == "#0e6e70"
    assert body["on_brand"] == "#ffffff"
    assert body["launcher_label"] == "Book or ask"

    light = client.patch(url(world), headers=world.a_owner.auth, json={"brand_color": "#f5c518"})
    assert light.json()["on_brand"] == "#1a2a4a"  # dark text on a light brand colour

    unreadable = client.patch(url(world), headers=world.a_owner.auth,
                              json={"brand_color": "#ff0000"})
    assert unreadable.status_code == 422
    assert unreadable.json()["error"]["code"] == "color_not_readable"
    assert "#ec0000" in unreadable.json()["error"]["message"]  # a readable shade is suggested

    for bad in ("red", "#12345", "#gggggg", "javascript:alert(1)"):
        response = client.patch(url(world), headers=world.a_owner.auth, json={"brand_color": bad})
        assert response.status_code == 422, bad

    reset = client.patch(url(world), headers=world.a_owner.auth,
                         json={"brand_color": "", "launcher_label": ""})
    assert reset.json()["brand_color"] is None and reset.json()["launcher_label"] is None

    assert client.patch(url(world), headers=world.a_receptionist.auth,
                        json={"brand_color": "#0e6e70"}).status_code == 403
    assert client.patch(f"/api/v1/tenants/{world.tenant_a}/widget", headers=world.b_owner.auth,
                        json={"brand_color": "#0e6e70"}).status_code in (403, 404)


def test_logo_is_cleaned_and_resized(client, world, reset_branding):
    uploaded = client.post(url(world, "/logo"), headers=world.a_owner.auth,
                           files={"file": ("logo.png", png(), "image/png")})
    assert uploaded.status_code == 200, uploaded.text
    logo = uploaded.json()["logo"]
    assert logo.startswith("data:image/png;base64,")
    stored = Image.open(io.BytesIO(base64.b64decode(logo.split(",", 1)[1])))
    assert stored.size == (256, 128)
    assert "Comment" not in stored.info  # re-encoded: no metadata from the original

    jpeg = io.BytesIO()
    Image.new("RGB", (120, 120), "navy").save(jpeg, "JPEG")
    jpeg_upload = client.post(url(world, "/logo"), headers=world.a_owner.auth,
                              files={"file": ("logo.jpg", jpeg.getvalue(), "image/jpeg")})
    assert jpeg_upload.status_code == 200

    removed = client.delete(url(world, "/logo"), headers=world.a_owner.auth)
    assert removed.status_code == 200 and removed.json()["logo"] is None


@pytest.mark.parametrize(
    ("name", "data", "status", "code"),
    [
        ("logo.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
         422, "logo_logo_type"),
        ("logo.png", b"<html><script>alert(1)</script></html>", 422, "logo_logo_type"),
        ("logo.png", bytes.fromhex("89504e470d0a1a0a") + b"not a png", 422, "logo_malformed"),
        ("logo.png", b"\x89PNG" + b"0" * (2 * 1024 * 1024), 413, "logo_too_large"),
    ],
)
def test_unsafe_or_unusable_logos_are_refused(
    client, world, reset_branding, name, data, status, code
):
    response = client.post(url(world, "/logo"), headers=world.a_owner.auth,
                           files={"file": (name, data, "image/png")})
    assert response.status_code == status, response.text
    assert response.json()["error"]["code"] == code
    current = client.get(url(world), headers=world.a_owner.auth).json()
    assert current["logo"] is None


def test_only_managers_of_the_clinic_set_the_logo(client, world, reset_branding):
    for user in (world.a_receptionist, world.b_owner):
        response = client.post(url(world, "/logo"), headers=user.auth,
                               files={"file": ("logo.png", png(), "image/png")})
        assert response.status_code in (403, 404)


def test_branding_reaches_the_chat_and_the_button(client, world, chat, reset_branding):  # noqa: F811
    client.patch(url(world), headers=world.a_owner.auth,
                 json={"brand_color": "#0e6e70", "launcher_label": "Book or ask"})
    client.post(url(world, "/logo"), headers=world.a_owner.auth,
                files={"file": ("logo.png", png(), "image/png")})
    key = client.get(url(world), headers=world.a_owner.auth).json()["public_key"]

    config = client.post("/api/v1/public/widget/frame-config",
                         json={"key": key, "host": chat["host"]}).json()
    assert config["brand_color"] == "#0e6e70" and config["on_brand"] == "#ffffff"
    assert config["logo"].startswith("data:image/png;base64,")

    launcher = client.get(f"/widget/v1/launcher?key={key}", headers={"Origin": "https://x.example"})
    assert launcher.status_code == 200
    assert launcher.json() == {
        "brand_color": "#0e6e70", "on_brand": "#ffffff", "label": "Book or ask"}
    assert launcher.headers["cache-control"] == "public, max-age=300"
    assert launcher.headers["access-control-allow-origin"] == "*"
    assert "logo" not in launcher.json()  # the website button never carries more than it needs

    unknown = client.get("/widget/v1/launcher?key=" + "0" * 32).json()
    assert unknown == {"brand_color": None, "on_brand": None, "label": None}
