"""ADR-047: brand colours are only accepted when text on them stays readable (WCAG 2.2 AA)."""

import pytest

from app.services import branding


@pytest.mark.parametrize(
    ("color", "text"),
    [("#0b2258", "#ffffff"), ("#0e6e70", "#ffffff"),
     ("#f5c518", "#1a2a4a"), ("#ffffff", "#1a2a4a")],
)
def test_readable_colours_get_the_better_text_colour(color, text):
    assert branding.text_on(color) == text
    assert branding.contrast(color, text) >= 4.5


@pytest.mark.parametrize("color", ["#ff0000", "#777777", "#808080", "#0f8b8d"])
def test_mid_tones_are_refused_with_a_readable_shade_offered(color):
    assert branding.text_on(color) is None
    shade = branding.readable_shade(color)
    assert branding.text_on(shade) == "#ffffff"
    assert branding.contrast(shade, "#ffffff") >= 4.5


@pytest.mark.parametrize("value", ["red", "#fff", "#12345g", "0b2258", " #0B2258 "])
def test_only_six_digit_hex_is_accepted(value):
    if value.strip().lower() == "#0b2258":
        assert branding.normalise(value) == "#0b2258"
    else:
        with pytest.raises(ValueError):
            branding.normalise(value)


def test_contrast_matches_the_wcag_formula():
    assert round(branding.contrast("#000000", "#ffffff"), 1) == 21.0
    assert branding.contrast("#0b2258", "#0b2258") == 1.0
