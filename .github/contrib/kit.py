"""Shared look for every profile SVG: fonts as paths, palette, the glass frame,
the light beam that runs along an edge, and the tech chips.

Performance rule: no blur filters anywhere. An SVG shown through <img> is
re-rasterised on every animation frame, so glows and shadows are built from
gradients and stacked low-opacity strokes, which cost almost nothing."""
import math
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FD = "C:/Windows/Fonts/"
SANS = "'Segoe UI Variable Display','Segoe UI',Inter,-apple-system,BlinkMacSystemFont,Roboto,'Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
EASE = "cubic-bezier(0.23,1,0.32,1)"
INOUT = "cubic-bezier(0.65,0,0.35,1)"

MINT, LEAF, TEAL = "#9FF5CF", "#34D399", "#0F766E"
INK, TEXT2, TEXT3 = "#F0FBF6", "#A7F3D0", "#8FB8A8"


class Face:
    def __init__(self, file):
        self.f = TTFont(FD + file)
        self.gs = self.f.getGlyphSet(); self.cmap = self.f.getBestCmap()
        self.upm = self.f["head"].unitsPerEm; self.hmtx = self.f["hmtx"]

    def path(self, text, size, x, y, track=0.0):
        pen = SVGPathPen(self.gs); s = size / self.upm; cx = 0
        for ch in text:
            g = self.cmap.get(ord(ch))
            if not g: continue
            self.gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x + cx, y)))
            cx += self.hmtx[g][0] * s + track
        return pen.getCommands(), cx

    def width(self, text, size, track=0.0):
        return sum(self.hmtx[self.cmap[ord(c)]][0] for c in text if ord(c) in self.cmap) * size / self.upm + track * len(text)


try:
    BOLD, SEMI, BLACK, REG = Face("segoeuib.ttf"), Face("seguisb.ttf"), Face("seguibl.ttf"), Face("segoeui.ttf")
except Exception:      # no Windows fonts (e.g. a Linux GitHub Action): text-only builders still work
    BOLD = SEMI = BLACK = REG = None


def defs_common():
    """Gradients every section shares."""
    return f'''
  <linearGradient id="cardFill" x1="0" y1="0" x2=".35" y2="1"><stop offset="0" stop-color="#103A2D"/><stop offset=".55" stop-color="#0A231C"/><stop offset="1" stop-color="#061410"/></linearGradient>
  <radialGradient id="aur1" cx=".18" cy="-.1" r=".75"><stop offset="0" stop-color="#2DD4A0" stop-opacity=".28"/><stop offset="1" stop-color="#2DD4A0" stop-opacity="0"/></radialGradient>
  <radialGradient id="aur2" cx=".95" cy="1.15" r=".65"><stop offset="0" stop-color="#14B8A6" stop-opacity=".20"/><stop offset="1" stop-color="#14B8A6" stop-opacity="0"/></radialGradient>
  <linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".08"/><stop offset=".5" stop-color="#fff" stop-opacity=".012"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <linearGradient id="edgeOuter" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7CF5C8"/><stop offset=".45" stop-color="#22C55E" stop-opacity=".7"/><stop offset="1" stop-color="#0F766E"/></linearGradient>
  <linearGradient id="chipFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#133D2F"/><stop offset="1" stop-color="#0A2219"/></linearGradient>
  <linearGradient id="chipEdge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5EE2AE" stop-opacity=".85"/><stop offset="1" stop-color="#1D6B50" stop-opacity=".85"/></linearGradient>
  <radialGradient id="shadowG" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#000" stop-opacity=".5"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>'''


def perimeter(w, h, r):
    return 2 * (w + h) - 8 * r + 2 * math.pi * r


def rrect_path(x, y, w, h, r):
    """Rounded rectangle as one path, starting at the top centre, clockwise."""
    return (f"M{x + w / 2:.1f},{y:.1f}H{x + w - r:.1f}A{r},{r} 0 0 1 {x + w:.1f},{y + r:.1f}V{y + h - r:.1f}"
            f"A{r},{r} 0 0 1 {x + w - r:.1f},{y + h:.1f}H{x + r:.1f}A{r},{r} 0 0 1 {x:.1f},{y + h - r:.1f}"
            f"V{y + r:.1f}A{r},{r} 0 0 1 {x + r:.1f},{y:.1f}Z")


def beam(x, y, w, h, r, name, period=7.0, delay=2.5, spot=150, core=55, strength=1.0):
    """A light that travels along the edge: the edge itself lights up under a soft
    moving spot (white core, mint body, faint halo) that fades out on both sides,
    so it reads as light, never as a solid segment. The spot rides the edge with
    animateMotion inside a mask; no blur filter. Returns (css, svg)."""
    d = rrect_path(x, y, w, h, r)
    m = 40
    t_on = .46
    motion = (f'<animateMotion path="{d}" dur="{period}s" begin="{delay}s" repeatCount="indefinite" '
              f'calcMode="spline" keyPoints="0;1;1" keyTimes="0;{t_on};1" keySplines=".65 0 .35 1;0 0 1 1"/>'
              f'<animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.05;{t_on - .06};{t_on};1" '
              f'dur="{period}s" begin="{delay}s" repeatCount="indefinite"/>')

    def spot_el(rad, gid):
        return f'<circle r="{rad}" fill="url(#{gid})" opacity="0">{motion}</circle>'

    svg = (f'<g class="beamg">'
           f'<radialGradient id="{name}G"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#fff" stop-opacity=".7"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
           f'<mask id="{name}Mb" maskUnits="userSpaceOnUse" x="{x - m}" y="{y - m}" width="{w + 2 * m}" height="{h + 2 * m}">{spot_el(spot, name + "G")}</mask>'
           f'<mask id="{name}Ms" maskUnits="userSpaceOnUse" x="{x - m}" y="{y - m}" width="{w + 2 * m}" height="{h + 2 * m}">{spot_el(core, name + "G")}</mask>'
           f'<g mask="url(#{name}Mb)" fill="none" opacity="{strength}">'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke="{LEAF}" stroke-width="14" stroke-opacity=".16"/>'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke="#6EE7B7" stroke-width="6" stroke-opacity=".35"/>'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke="#C8FBE6" stroke-width="2.4"/></g>'
           f'<g mask="url(#{name}Ms)" fill="none">'
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" stroke="#fff" stroke-width="3"/></g></g>')
    css = "@media (prefers-reduced-motion: reduce){.beamg{display:none}}"
    return css, svg


def glass(x, y, w, h, r, clip_id, glow=True, shadow=True):
    """The green glass panel: ground shadow, soft outer glow, body, aurora, gloss, double edge."""
    out = []
    if shadow:
        out.append(f'<ellipse cx="{x + w / 2}" cy="{y + h + 6}" rx="{w / 2 - 40}" ry="22" fill="url(#shadowG)"/>')
    if glow:
        for sw, op in ((16, .035), (9, .06), (4, .10)):
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="none" stroke="{LEAF}" stroke-width="{sw}" opacity="{op}"/>')
    out.append(f'<clipPath id="{clip_id}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>')
    out.append(f'<g clip-path="url(#{clip_id})"><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#cardFill)"/>'
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#aur1)"/><rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#aur2)"/>'
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#gloss)"/></g>')
    out.append(f'<rect x="{x + .8}" y="{y + .8}" width="{w - 1.6}" height="{h - 1.6}" rx="{r - .8}" fill="none" stroke="url(#edgeOuter)" stroke-width="1.6"/>')
    out.append(f'<rect x="{x + 7}" y="{y + 7}" width="{w - 14}" height="{h - 14}" rx="{max(r - 6, 4)}" fill="none" stroke="#0E2E23"/>')
    return "".join(out)


def chip(x, y, label, color=None, size=14, cls="", delay=None, h=36):
    """Tech chip: rounded rectangle like the card's corners, a small square in the brand colour."""
    w = SEMI.width(label, size) + (46 if color else 28)
    st = f' style="animation-delay:{delay:.2f}s"' if delay is not None else ""
    out = [f'<g class="{cls}"{st}>',
           f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="10" fill="url(#chipFill)" stroke="url(#chipEdge)" stroke-width="1.1"/>',
           f'<line x1="{x + 10:.1f}" y1="{y + 1.2}" x2="{x + w - 10:.1f}" y2="{y + 1.2}" stroke="#B6FCE0" stroke-opacity=".35"/>']
    tx = x + 14
    if color:
        out.append(f'<rect x="{x + 14:.1f}" y="{y + h / 2 - 4}" width="8" height="8" rx="2" fill="{color}"/>')
        tx = x + 30
    out.append(f'<text x="{tx:.1f}" y="{y + h / 2 + 5}" font-size="{size}" font-weight="600" fill="#D9F8EA">{label.replace("&", "&amp;")}</text></g>')
    return "".join(out), w
