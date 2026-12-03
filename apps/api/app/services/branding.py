"""Clinic branding of the chat widget (ADR-047): readable colours only.

The clinic picks one brand colour. It is used only as a background (chat button, header, Send
button, the patient's own messages), with text in either white or the design system's dark ink,
whichever contrasts more. A colour on which neither reaches WCAG 2.2 AA (4.5:1 for normal text) is
refused, so a clinic can never make its own chat unreadable.
"""

from __future__ import annotations

import re

HEX = re.compile(r"^#[0-9a-f]{6}$")
LIGHT_TEXT = "#ffffff"
DARK_TEXT = "#1a2a4a"
MIN_CONTRAST = 4.5


def _channel(value: int) -> float:
    c = value / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(color: str) -> float:
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def normalise(color: str) -> str:
    """Lower-case `#rrggbb`; raises ValueError for anything else."""
    value = color.strip().lower()
    if not HEX.match(value):
        raise ValueError("use a colour like #0b2258")
    return value


def text_on(color: str) -> str | None:
    """The readable text colour on `color`, or None when neither white nor dark text is."""
    best = max((LIGHT_TEXT, DARK_TEXT), key=lambda text: contrast(color, text))
    return best if contrast(color, best) >= MIN_CONTRAST else None


def readable_shade(color: str) -> str:
    """The nearest darker shade of `color` that takes white text (offered when it is refused)."""
    r, g, b = (int(color[i : i + 2], 16) for i in (1, 3, 5))
    for step in range(1, 40):
        factor = 1 - step * 0.025
        shade = "#{:02x}{:02x}{:02x}".format(*(round(c * factor) for c in (r, g, b)))
        if contrast(shade, LIGHT_TEXT) >= MIN_CONTRAST:
            return shade
    return "#0b2258"
