"""Colour schemes for the profile. Every SVG is drawn once in the emerald
master palette; recolor() moves each tinted colour to the scheme's hue so all
sections stay in step (same lightness steps, same contrast), and leaves alone
what must keep its own colour: brand logos (written as rgb()), the window
buttons, white and black, and the project screenshots."""
import re, io, base64, colorsys
import numpy as np
from PIL import Image

BASE_HUE = 158  # emerald master

# key: (label, hue in degrees or None to keep, saturation factor, lightness lift)
PALETTES = {
    "emerald":  ("Emerald",  None, 1.00, 0.00),
    "glacier":  ("Glacier",  190,  0.95, 0.00),
    "cobalt":   ("Cobalt",   216,  0.90, 0.03),
    "amber":    ("Amber",    40,   0.92, 0.00),
    "ember":    ("Ember",    14,   0.88, 0.02),
    "graphite": ("Graphite", None, 0.07, 0.02),
    # the graphite family: near-neutral, each with its own faint temperature
    "titanium": ("Titanium", 210,  0.16, 0.02),
    "slate":    ("Slate",    222,  0.32, 0.02),
    "onyx":     ("Onyx",     None, 0.00, 0.03),
    "champagne": ("Champagne", 42, 0.24, 0.02),
    "taupe":    ("Taupe",    24,   0.16, 0.02),
}

KEEP = {"#FF5F57", "#FEBC2E", "#28C840"}
HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


def _shift(hexs, pal):
    _, hue, sf, lift = PALETTES[pal]
    h = hexs.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    H, L, S = colorsys.rgb_to_hls(r, g, b)
    if S < 0.03 or not (80 / 360 <= H <= 210 / 360):
        return None
    if hue is not None:
        H = (H + (hue - BASE_HUE) / 360) % 1
    S = min(1, S * sf)
    L = min(1, L + lift * (1 - L))
    r, g, b = colorsys.hls_to_rgb(H, L, S)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def recolor_image_b64(b64, pal):
    _, hue, sf, lift = PALETTES[pal]
    im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGB").convert("HSV")
    a = np.asarray(im).astype(np.int16)
    if hue is not None:
        a[..., 0] = (a[..., 0] + round((hue - BASE_HUE) / 360 * 256)) % 256
    a[..., 1] = np.clip(a[..., 1] * sf, 0, 255)
    out = Image.fromarray(a.astype(np.uint8), "HSV").convert("RGB")
    buf = io.BytesIO(); out.save(buf, "JPEG", quality=86, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def recolor(svg, pal):
    if pal == "emerald":
        return svg
    out = HEX.sub(lambda m: m.group(0) if m.group(0).upper() in KEEP else (_shift(m.group(0), pal) or m.group(0)), svg)
    # only the portrait carries the theme colour; screenshots stay as they are
    out = re.sub(r'(<image class="portrait"[^>]*?href="data:image/jpeg;base64,)([A-Za-z0-9+/=]+)',
                 lambda m: m.group(1) + recolor_image_b64(m.group(2), pal), out)
    return out
