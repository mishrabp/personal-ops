"""Infernetes house style — the look of the original AKS explainers
(`outputs/inferenetes-videos/aks/01-AKS-Ingress-After-NGINX-Gateway-API-Explained.mp4`, `12-Kubernetes-Explained-Every-Component.mp4`,
`06-Secretless-Identity-on-AKS-OIDC-FIC-ServiceAccounts.mp4`). Values follow references/visual_and_animation_specs.md.

Reusable for every topic. engine.py imports it; topic scripts get it via `from engine import *`:
    from house_style import *
Everything is drawn with pycairo at 1920x1080. Flat style: outlined boxes with coloured text, no neon glow, faint grid, numbered chapter
title, chapter segments top-right, burned-in caption box bottom-centre, thin progress bar along the bottom edge.
"""
import math
try:
    import cairo
except ImportError:   # pycairo needs build headers; cairocffi only needs the system libcairo (Linux/WSL)
    import cairocffi as cairo
    from collections import namedtuple
    _TextExtents = namedtuple("TextExtents", "x_bearing y_bearing width height x_advance y_advance")
    _text_extents = cairo.Context.text_extents
    cairo.Context.text_extents = lambda self, s: _TextExtents(*_text_extents(self, s))

W, H, FPS = 1920, 1080, 30
TAU = 2 * math.pi

def hx(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

# ---- palette (sampled from the 06 reference) ------------------------------------------------
BG = hx('#040914')          # page
GLOW = hx('#0B1A33')        # soft radial light, top-right
GRIDC = (0.45, 0.6, 0.9, 0.045)  # grid lines, every 48 px
WHITE = hx('#E6EBF2')       # primary text
MUTED = hx('#94A3B8')       # secondary text
DIMLINE = hx('#2F3652')     # lifelines, separators
PANEL = hx('#0E1626')       # card fill
PANEL_EDGE = hx('#1E293B')  # card border
CAP_FILL = hx('#0B1220')    # caption box (92 %)
CAP_EDGE = hx('#1E293B')
CYAN = hx('#22D3EE')        # eyebrow, current chapter, OIDC issuer / cluster
GREEN = hx('#34D399')       # pod / ServiceAccount / your app
BLUE = hx('#3B82F6')        # Entra ID
AMBER = hx('#FBBF24')       # Key Vault / Azure resources / highlights
VIOLET = hx('#A78BFA')      # managed identity / FIC
CORAL = hx('#F87171')       # errors, "no"
SEG_DONE, SEG_CUR, SEG_TODO = hx('#2D5CAB'), hx('#22D3EE'), hx('#1E293B')
BAR_A, BAR_B = hx('#3B82F6'), hx('#22D3EE')

F_TITLE, F_UI, F_CAP, F_MONO = "Inter", "Inter", "Inter", "DejaVu Sans Mono"
EMOJI_DIR = "emoji/package/img/google/64"   # `npm pack emoji-datasource-google@15.1.2 && tar xzf emoji-datasource-google-15.1.2.tgz`

# ---- easing ----------------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def ramp(t, a, d=0.4): return ease((t - a) / d) if d > 0 else float(t >= a)
def win(t, a, b, d=0.35): return ramp(t, a, d) * (1 - ramp(t, b - d, d))
def lerp(a, b, m): return a + (b - a) * m
def mix(c1, c2, m): return tuple(lerp(a, b, m) for a, b in zip(c1, c2))

class Draw:
    def __init__(d, ctx): d.x = ctx
    def rgba(d, c, a=1.0): d.x.set_source_rgba(c[0], c[1], c[2], a)
    # -- text
    def font(d, size, face=F_UI, bold=True):
        d.x.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        d.x.set_font_size(size)
    def tw(d, s, size, face=F_UI, bold=True, track=0):
        d.font(size, face, bold); return d.x.text_extents(s).x_advance + track * max(0, len(s) - 1)
    def text(d, s, x, y, size=30, col=WHITE, a=1.0, face=F_UI, bold=True, align='l', track=0):
        if a <= 0.003 or not s: return 0
        w = d.tw(s, size, face, bold, track)
        ox = x - (w if align == 'r' else w / 2 if align == 'c' else 0)
        d.rgba(col, a)
        if track:
            for ch in s:
                d.x.move_to(ox, y); d.x.show_text(ch); ox += d.x.text_extents(ch).x_advance + track
        else:
            d.x.move_to(ox, y); d.x.show_text(s)
        return w
    def mono(d, s, x, y, size=22, col=WHITE, a=1.0, align='l', bold=False):
        return d.text(s, x, y, size, col, a, F_MONO, bold, align)
    def runs(d, rs, x, y, size, a=1.0, face=F_UI, bold=True, align='l', mono=False):
        """rs: [(text, colour)] drawn on one line"""
        face = F_MONO if mono else face
        tot = sum(d.tw(s, size, face, bold) for s, _ in rs)
        px = x - (tot / 2 if align == 'c' else tot if align == 'r' else 0)
        for s, c in rs: px += d.text(s, px, y, size, c, a, face, bold)
        return tot
    def wrap(d, s, size, maxw, face=F_UI, bold=True):
        words, lines, cur = s.split(), [], ""
        for w_ in words:
            t = (cur + " " + w_).strip()
            if d.tw(t, size, face, bold) > maxw and cur: lines.append(cur); cur = w_
            else: cur = t
        lines.append(cur); return lines
    # -- shapes
    def rrect_path(d, x0, y0, w, h, r):
        x = d.x; x.new_path(); r = min(r, h / 2, w / 2)
        x.arc(x0 + w - r, y0 + r, r, -math.pi / 2, 0); x.arc(x0 + w - r, y0 + h - r, r, 0, math.pi / 2)
        x.arc(x0 + r, y0 + h - r, r, math.pi / 2, math.pi); x.arc(x0 + r, y0 + r, r, math.pi, 1.5 * math.pi); x.close_path()
    def rrect(d, x0, y0, w, h, r=14, fill=None, a=1.0, edge=None, ea=1.0, ew=2.0):
        if a <= 0.003: return
        d.rrect_path(x0, y0, w, h, r)
        if fill is not None: d.rgba(fill, a); d.x.fill_preserve()
        if edge is not None: d.rgba(edge, a * ea); d.x.set_line_width(ew); d.x.stroke()
        d.x.new_path()
    def soft_glow(d, x0, y0, w, h, r, col, a):
        """the gentle coloured halo the 06 reference uses on the 'current' card"""
        if a <= 0.003: return
        for k, aa in ((14, 0.05), (9, 0.08), (5, 0.12)):
            d.rrect(x0 - k, y0 - k, w + 2 * k, h + 2 * k, r + k, None, a, col, aa, 3)
    def line(d, x1, y1, x2, y2, col, w=3, a=1.0, dash=None):
        if a <= 0.003: return
        x = d.x; x.set_line_cap(cairo.LINE_CAP_ROUND)
        if dash: x.set_dash(dash)
        d.rgba(col, a); x.set_line_width(w); x.move_to(x1, y1); x.line_to(x2, y2); x.stroke()
        if dash: x.set_dash([])
    def poly(d, pts, col, w=3, a=1.0, dash=None, close=False):
        if a <= 0.003 or len(pts) < 2: return
        x = d.x; x.set_line_cap(cairo.LINE_CAP_ROUND); x.set_line_join(cairo.LINE_JOIN_ROUND)
        if dash: x.set_dash(dash)
        x.new_path(); x.move_to(*pts[0])
        for p in pts[1:]: x.line_to(*p)
        if close: x.close_path()
        d.rgba(col, a); x.set_line_width(w); x.stroke()
        if dash: x.set_dash([])
    def head(d, x, y, ang, col, a=1.0, s=16, w=3.5):
        d.poly([(x - s * math.cos(ang - 0.5), y - s * math.sin(ang - 0.5)), (x, y),
                (x - s * math.cos(ang + 0.5), y - s * math.sin(ang + 0.5))], col, w, a)
    def arrow(d, x1, y1, x2, y2, col, a=1.0, prog=1.0, w=3.5, dash=None):
        if a <= 0.003 or prog <= 0: return
        xe, ye = lerp(x1, x2, prog), lerp(y1, y2, prog)
        d.line(x1, y1, xe, ye, col, w, a, dash)
        if prog > 0.1: d.head(xe, ye, math.atan2(y2 - y1, x2 - x1), col, a)
    def dot(d, x, y, r, col, a=1.0):
        if a <= 0.003: return
        d.rgba(col, a); d.x.new_path(); d.x.arc(x, y, r, 0, TAU); d.x.fill()
    def check(d, x, y, s, col=GREEN, a=1.0, w=5):
        d.poly([(x - s * 0.45, y), (x - s * 0.1, y + s * 0.35), (x + s * 0.5, y - s * 0.4)], col, w, a)
    def cross(d, x, y, s, col=CORAL, a=1.0, w=5):
        d.line(x - s / 2, y - s / 2, x + s / 2, y + s / 2, col, w, a); d.line(x - s / 2, y + s / 2, x + s / 2, y - s / 2, col, w, a)
    def group(d): d.x.push_group()
    def ungroup(d, a): d.x.pop_group_to_source(); d.x.paint_with_alpha(clamp(a))

    # ---- components ------------------------------------------------------------------------
    def box(d, cx, cy, w, h, label, col, a=1.0, hi=0.0, size=27, sub=None, subsize=21, r=15):
        """outlined actor/node box: tinted fill, coloured border + coloured bold label (06 style)"""
        if a <= 0.003: return
        x0, y0 = cx - w / 2, cy - h / 2
        if hi > 0: d.soft_glow(x0, y0, w, h, r, col, a * hi)
        d.rrect(x0, y0, w, h, r, BG, a)
        d.rrect(x0, y0, w, h, r, col, a * 0.09, col, 0.95, 3.5)
        if sub:
            d.text(label, cx, cy - 4, size, col, a, F_UI, True, 'c')
            d.text(sub, cx, cy + subsize + 6, subsize, MUTED, a, F_UI, True, 'c')
        else:
            d.text(label, cx, cy + size * 0.36, size, col, a, F_UI, True, 'c')
    def card(d, x0, y0, w, h, eyebrow=None, col=CYAN, a=1.0, hi=0.0, r=22):
        """content panel with letter-spaced coloured eyebrow (06 style); hi = soft glow border"""
        if a <= 0.003: return
        if hi > 0: d.soft_glow(x0, y0, w, h, r, col, a * hi)
        d.rrect(x0, y0, w, h, r, PANEL, a * 0.97, mix(PANEL_EDGE, col, 0.75 * hi), 1, 2)
        if eyebrow: d.text(eyebrow.upper(), x0 + 30, y0 + 46, 20, col, a, F_UI, True, 'l', 3.2)
    def chip(d, s, cx, cy, col, a=1.0, size=22, fill=True):
        if a <= 0.003: return
        w = d.tw(s, size) + 40; h = size * 1.75
        d.rrect(cx - w / 2, cy - h / 2, w, h, 12, BG if fill else None, a, col, 0.95, 2.5)
        if fill: d.rrect(cx - w / 2, cy - h / 2, w, h, 12, col, a * 0.08)
        d.text(s, cx, cy + size * 0.36, size, col, a, F_UI, True, 'c')
        return w
    def code(d, lines, x, y, size=22, a=1.0, lh=1.55, hl=None, hlcol=AMBER, hla=1.0, hlw=None):
        """lines: str or [(text, colour), ...]. hl: line indexes with a highlight band."""
        for i, ln in enumerate(lines):
            yy = y + i * size * lh
            if hl and i in hl and hla > 0:
                d.rrect(x - 12, yy - size * 1.0, hlw or 900, size * 1.42, 6, hlcol, a * 0.16 * hla)
            if isinstance(ln, str): d.mono(ln, x, yy, size, WHITE, a)
            else: d.runs(ln, x, yy, size, a, mono=True, bold=False)
    def terminal(d, x0, y0, w, h, a=1.0):
        d.rrect(x0, y0, w, h, 22, hx('#060A14'), a, PANEL_EDGE, 1, 2)
        for k, c in enumerate((hx('#F87171'), hx('#FBBF24'), hx('#34D399'))): d.dot(x0 + 34 + k * 26, y0 + 32, 7, c, a)

# ---- emoji (Google Noto set, same as the originals) ---------------------------------------
_emo = {}
def emoji(ctx, code, x, y, size, a=1.0):
    """draw emoji PNG `code` (e.g. '1f511') centred at x,y with the given pixel size"""
    if a <= 0.003: return
    if code not in _emo:
        import os
        p = f"{EMOJI_DIR}/{code}.png"
        _emo[code] = cairo.ImageSurface.create_from_png(p) if os.path.exists(p) else None
    s = _emo[code]
    if s is None: return
    sc = size / s.get_width()
    ctx.save(); ctx.translate(x - size / 2, y - size / 2); ctx.scale(sc, sc)
    ctx.set_source_surface(s, 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint_with_alpha(a); ctx.restore()

# ---- photos (presenter profile photo) ------------------------------------------------------
_photos = {}
def _load_photo(path):
    """cairo reads only PNG: other formats (JPG, WebP ...) are converted once with ffmpeg into ~/.cache/infernetes/photos/"""
    import os, hashlib, subprocess
    from pathlib import Path
    p = Path(path)
    if not p.exists():
        print(f"WARNING photo not found: {p}"); return None
    if p.suffix.lower() != ".png":
        key = hashlib.sha1(f"{p.resolve()}|{p.stat().st_mtime_ns}".encode()).hexdigest()[:16]
        out = Path(os.environ.get("INFERNETES_CACHE", Path.home() / ".cache" / "infernetes")) / "photos" / f"{key}.png"
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(p), str(out)], capture_output=True, text=True)
            except FileNotFoundError:
                print(f"WARNING ffmpeg not on PATH: cannot convert {p.name} to PNG, photo skipped"); return None
            if r.returncode:
                print(f"WARNING could not convert {p} to PNG: {r.stderr.strip()[:200]}"); return None
        p = out
    return cairo.ImageSurface.create_from_png(str(p))

def photo(ctx, path, cx, cy, size, a=1.0, ring=None, ring_w=4):
    """draw an image as a circle of diameter `size` centred at cx,cy (scaled to cover, centre-cropped).
    ring: optional border colour. Used for the presenter's profile photo (engine.PROFILE_PHOTO)."""
    if a <= 0.003: return
    key = str(path)
    if key not in _photos: _photos[key] = _load_photo(path)
    s = _photos[key]
    if s is None: return
    iw, ih = s.get_width(), s.get_height(); sc = size / min(iw, ih)
    ctx.save(); ctx.new_path(); ctx.arc(cx, cy, size / 2, 0, TAU); ctx.clip()
    ctx.translate(cx - iw * sc / 2, cy - ih * sc / 2); ctx.scale(sc, sc)
    ctx.set_source_surface(s, 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST); ctx.paint_with_alpha(a)
    ctx.restore()
    if ring is not None:
        ctx.save(); ctx.new_path(); ctx.arc(cx, cy, size / 2, 0, TAU)
        ctx.set_source_rgba(ring[0], ring[1], ring[2], a); ctx.set_line_width(ring_w); ctx.stroke(); ctx.restore()

# ---- page chrome ---------------------------------------------------------------------------
_bg = {}
def background(ctx, w=W, h=H):
    key = (w, h)
    if key not in _bg:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s)
        c.set_source_rgb(*BG); c.paint()
        g = cairo.RadialGradient(w - 20, 0, 50, w - 220, 100, max(w, h) * 0.68)
        g.add_color_stop_rgba(0, 0.07, 0.16, 0.32, 0.85); g.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(g); c.paint()
        g = cairo.RadialGradient(0, h, 50, 0, h, max(w, h) * 0.47)
        g.add_color_stop_rgba(0, 0.05, 0.10, 0.22, 0.5); g.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(g); c.paint()
        c.set_source_rgba(*GRIDC); c.set_line_width(1)
        step = 48
        for x in range(0, w, step): c.move_to(x + 0.5, 0); c.line_to(x + 0.5, h)
        for y in range(0, h, step): c.move_to(0, y + 0.5); c.line_to(w, y + 0.5)
        c.stroke(); _bg[key] = s
    ctx.set_source_surface(_bg[key]); ctx.paint()

def chrome(d, eyebrow, title, seg, nseg, progress, caption, cap_a=1.0, title_a=1.0, watermark="Infernetes",
           w=W, h=H, vertical=False):
    """eyebrow + numbered title (top-left), chapter segments (top-right), caption box, progress bar, watermark."""
    if vertical:
        ex, ey, ty, tsz = 70, 250, 312, 52
    else:
        ex, ey, ty, tsz = 86, 72, 128, 46
    d.text(eyebrow.upper(), ex, ey, 20 if not vertical else 26, CYAN, title_a, F_UI, True, 'l', 4.4 if not vertical else 5.7)
    if title:
        if vertical:
            for i, ln in enumerate(d.wrap(title, tsz, w - 2 * ex, F_TITLE)):
                d.text(ln, ex, ty + i * tsz * 1.15, tsz, WHITE, title_a, F_TITLE, True)
        else:
            d.text(title, ex, ty, tsz, WHITE, title_a, F_TITLE, True)
    if nseg and not vertical:
        sw, gap = 44, 10
        x0 = w - 80 - nseg * (sw + gap) + gap
        for i in range(nseg):
            col = SEG_CUR if i == seg else SEG_DONE if i < seg else SEG_TODO
            d.rrect(x0 + i * (sw + gap), 54, sw, 7, 3.5, col, 1)
    # caption box
    if caption and cap_a > 0.003:
        size = 34 if not vertical else 40
        maxw = 1480 if not vertical else 900
        lines = d.wrap(caption, size, maxw, F_CAP, True)
        lh = size * 1.38
        bw = max(max(d.tw(l, size, F_CAP, True) for l in lines) + 90, 520)
        bh = len(lines) * lh + 36
        by = (h - 52 if not vertical else h - 330) - bh
        d.rrect(w / 2 - bw / 2, by, bw, bh, 18, CAP_FILL, cap_a * 0.92, CAP_EDGE, 1, 2)
        for i, ln in enumerate(lines):
            d.text(ln, w / 2, by + 18 + size + i * lh - 4, size, WHITE, cap_a, F_CAP, True, 'c')
    # progress bar
    pw = w * clamp(progress)
    if pw > 1:
        g = cairo.LinearGradient(0, 0, w, 0); g.add_color_stop_rgb(0, *BAR_A); g.add_color_stop_rgb(1, *BAR_B)
        d.x.set_source(g); d.x.rectangle(0, h - 6, pw, 6); d.x.fill()
    if watermark:
        if vertical: d.text(watermark, w - 60, 1660, 28, WHITE, 0.28, F_UI, True, 'r')
        else: d.text(watermark, w - 60, h - 40, 20, WHITE, 0.28, F_UI, True, 'r')

# ---- sequence diagrams (06 style) ------------------------------------------------------------
class Seq:
    """actors: [(key, x, label, colour)]. Messages: M(...), notes: N(...). Call layout() once, then draw(d, t)."""
    def __init__(s, actors, top=172, bottom=860, bw=300, bh=58):
        s.ax = {k: (x, lab, c) for k, x, lab, c in actors}; s.order = [k for k, *_ in actors]
        s.top, s.bottom, s.bw, s.bh = top, bottom, bw, bh
    def layout(s, items, y0, dy=66):
        y = y0
        for it in items:
            if it.get("k") == "note":
                n = len(it["lines"]); it["y"] = y; it["h"] = 30 * n + 22; y += it["h"] + 20
            else:
                subs = it.get("sub") or []
                if isinstance(subs, str): subs = [subs]
                it["sub"] = subs; it["y"] = y + 32; y += dy + 24 * len(subs)
        s.end = y
        return items
    def heads(s, d, a=1.0, hi=None):
        for k in s.order:
            x, lab, c = s.ax[k]
            d.line(x, s.top + s.bh / 2 + 4, x, s.bottom, DIMLINE, 2, a, [7, 8])
            d.box(x, s.top, s.bw, s.bh, lab, c, a, (hi or {}).get(k, 0), 25)
    def draw(s, d, t, items, a=1.0):
        for it in items:
            if t < it["at"]: continue
            p = ramp(t, it["at"], 0.45)
            if it.get("k") == "note": s._note(d, it, a * p)
            else: s._msg(d, it, a, ramp(t, it["at"], 0.55), t)
    def _msg(s, d, it, a, p, t):
        x1 = s.ax[it["fr"]][0]; x2 = s.ax[it["to"]][0]; sg = 1 if x2 > x1 else -1
        y = it["y"]; c = it.get("col", WHITE)
        d.arrow(x1, y, x2 - sg * 4, y, c, a, p, 3.5, [12, 9] if it.get("resp") else None)
        la = a * ramp(t, it["at"] + 0.15, 0.4)
        lab = it["label"]; lw = d.tw(lab, 22, F_MONO, True)
        mid = (x1 + x2) / 2
        lx = clamp(min(x1, x2) + 30 if not it.get("center") else mid - lw / 2, 60, W - 60 - lw)
        d.mono(lab, lx, y - 15, 22, c, la, bold=True)
        if it.get("n"): s._badge(d, it["n"], lx - 26, y - 23, c, la)
        for j, sb in enumerate(it["sub"]):
            sw = d.tw(sb, 19, F_MONO, False)
            d.mono(sb, clamp(lx, 60, W - 60 - sw), y + 30 + j * 24, 19, MUTED, la)
        if it.get("cross"): d.cross(mid, y, 30, CORAL, la)
    def _note(s, d, it, a):
        on = it["on"]; c = it.get("col", s.ax[on][2] if on in s.ax else WHITE)
        x = s.ax[on][0] if on in s.ax else on
        w = max(d.tw(l, 21, F_UI, True) for l in it["lines"]) + 40
        x0 = clamp(x - w / 2 + it.get("dx", 0), 60, W - 60 - w)
        d.rrect(x0, it["y"], w, it["h"], 10, BG, a, c, 0.9, 2)
        d.rrect(x0, it["y"], w, it["h"], 10, c, a * 0.10)
        for j, l in enumerate(it["lines"]): d.text(l, x0 + 20, it["y"] + 34 + j * 30, 21, c, a, F_UI, True)
        if it.get("tag"):
            tw_ = d.tw(it["tag"], 19) + 40
            tx = x0 + w + 24 + tw_ / 2 if x0 + w + 40 + tw_ < W - 40 else x0 - 56 - tw_ / 2
            d.chip(it["tag"], tx, it["y"] + it["h"] / 2, it.get("tagcol", c), a, 19)
        if it.get("n"): s._badge(d, it["n"], x0 - 24, it["y"] + 20, c, a)
    @staticmethod
    def _badge(d, n, x, y, c, a):
        d.dot(x, y + 8, 14, c, a); d.text(str(n), x, y + 16, 19, BG, a, F_UI, True, 'c')

def M(fr, to, label, at, **kw): return dict(fr=fr, to=to, label=label, at=at, **kw)
def N(on, lines, at, **kw): return dict(k="note", on=on, lines=lines, at=at, **kw)

# ---- starting slide / title card (06 original opening, also the thumbnail layout) ------------
def title_card(d, kicker, line1, line2, subtitle, row, side, footer, footer_hi):
    """Full-frame starting slide. line2 = [(text, colour), ...] (one word cyan); row = [(chip, colour)];
    side = [(mono text, colour, struck?)] x3; footer + footer_hi (amber). Draw over background(), no chrome()."""
    c = d.x
    for (gx, gy, rad, col, al) in ((420, 300, 760, (0.10, 0.25, 0.60), 0.55), (1640, 780, 640, (0.30, 0.25, 0.60), 0.28)):
        g = cairo.RadialGradient(gx, gy, 10, gx, gy, rad); g.add_color_stop_rgba(0, *col, al); g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g); c.paint()
    d.text(kicker, 90, 118, 36, MUTED, 1, F_UI, True, 'l', 8)
    d.text(line1, 82, 258, 132, WHITE, 1, F_UI, True, 'l', -3.5)
    px = 82
    for s, col in line2: px += d.text(s, px, 392, 132, col, 1, F_UI, True, 'l', -3.5)
    d.text(subtitle, 90, 492, 50, VIOLET, 1, F_UI, True)
    x = 90
    for i, (txt, col) in enumerate(row):
        w = d.tw(txt, 38) + 64
        d.rrect(x, 645, w, 100, 22, BG, 1, col, 1, 4); d.text(txt, x + w / 2, 709, 38, col, 1, F_UI, True, 'c'); x += w
        if i < len(row) - 1: d.arrow(x + 22, 695, x + 64, 695, MUTED, 1, w=5); x += 86
    for i, (txt, col, strike) in enumerate(side):
        y = 120 + i * 114
        d.soft_glow(1425, y, 405, 88, 18, col, 1); d.rrect(1425, y, 405, 88, 18, BG, 1, col, 1, 3.5)
        w = d.mono(txt, 1458, y + 58, 40, col, 1, bold=True)
        if strike and w: d.line(1458, y + 46, 1458 + w, y + 46, col, 4, 1)
    px = 90 + d.text(footer, 90, 985, 32, MUTED, 1, F_UI, True)
    d.text(footer_hi, px, 985, 32, AMBER, 1, F_UI, True)
