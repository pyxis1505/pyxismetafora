# -*- coding: utf-8 -*-
# PyxisMetafora v17.0.0
"""UI / screen-space widget library (namespace "ui."): phone screens, chats, notifications, kinetic captions.

Every widget: fn(ctx, x, y, t=0.0, progress=0.5, scale=1.0, text=None, items=None, accent=None, **kw)
drawn CENTRED at (x, y) in a 720x1280 canvas and clamped into the safe area (12% top / 18% bottom).
`progress` is the widget's own life: 0 enter (pop with overshoot), ~0.15-0.85 hold, 1 exit.
Generic designs only (no real app logos). All default strings are ASCII (lesson L12).
"""
import math
import zlib

import cairo
import numpy as np

import style_dna as sd
from cinema_stage_engine import resolve_brand_font

W, H = 720, 1280
SAFE_TOP, SAFE_BOTTOM = 0.12 * H, 0.82 * H
FONT = resolve_brand_font("display")


def hx(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


GOLD, MINT, ROSE, SKY, VIOLET = hx("#FFD166"), hx("#2CE6B8"), hx("#FF4D6D"), hx("#38BDF8"), hx("#A855F7")
NAVY, NAVY2, NAVY3 = (0.06, 0.09, 0.17), (0.11, 0.16, 0.29), (0.17, 0.23, 0.38)
WHITE, MUTED = (0.96, 0.97, 1.0), (0.62, 0.68, 0.80)
ACCENTS = (GOLD, MINT, ROSE, SKY, VIOLET)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def lerp(a, b, f):
    return a + (b - a) * f


def seg(u, a, b):
    return clamp((u - a) / (b - a)) if b > a else (1.0 if u >= b else 0.0)


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def out_cubic(x):
    return 1 - (1 - clamp(x)) ** 3


def out_back(x, s=1.0):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1


def bounce_out(x):
    x = clamp(x)
    if x < 1 / 2.75:
        return 7.5625 * x * x
    if x < 2 / 2.75:
        x -= 1.5 / 2.75
        return 7.5625 * x * x + 0.75
    if x < 2.5 / 2.75:
        x -= 2.25 / 2.75
        return 7.5625 * x * x + 0.9375
    x -= 2.625 / 2.75
    return 7.5625 * x * x + 0.984375


def mix(c1, c2, f):
    return tuple(lerp(a, b, f) for a, b in zip(c1, c2))


def shade(c, f):
    return tuple(clamp(v * f) for v in c)


def asc(s):
    return str(s).encode("ascii", "ignore").decode("ascii")


def fmt_id(n):
    return f"{int(round(n)):,}".replace(",", ".")


def hval(i, salt=0):
    return (zlib.crc32(f"ui:{i}:{salt}".encode()) % 1000) / 1000.0


def safe_clamp_box(x, y, w, h, margin=8.0):
    """Clamp a box centred at (x, y) size (w, h) so it sits inside the safe area. Returns the new centre."""
    lo_x, hi_x = w / 2 + margin, W - w / 2 - margin
    lo_y, hi_y = SAFE_TOP + h / 2, SAFE_BOTTOM - h / 2
    cx = (W / 2) if lo_x > hi_x else clamp(x, lo_x, hi_x)
    cy = ((SAFE_TOP + SAFE_BOTTOM) / 2) if lo_y > hi_y else clamp(y, lo_y, hi_y)
    return cx, cy


def src(c, col, a=1.0):
    c.set_source_rgba(col[0], col[1], col[2], a)


def rr(c, x, y, w, h, r):
    r = max(0.0, min(r, w / 2, h / 2))
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def fill_rr(c, x, y, w, h, r, col, a=1.0):
    rr(c, x, y, w, h, r)
    src(c, col, a)
    c.fill()


def grad_rr(c, x, y, w, h, r, c1, c2, a=1.0, horizontal=False):
    g = cairo.LinearGradient(x, y, x + (w if horizontal else 0), y + (0 if horizontal else h))
    g.add_color_stop_rgba(0, c1[0], c1[1], c1[2], a)
    g.add_color_stop_rgba(1, c2[0], c2[1], c2[2], a)
    rr(c, x, y, w, h, r)
    c.set_source(g)
    c.fill()


def circle(c, x, y, r, col, a=1.0):
    if r <= 0:
        return
    c.new_sub_path()
    c.arc(x, y, r, 0, 2 * math.pi)
    src(c, col, a)
    c.fill()


def glow(c, x, y, r, col, a=0.35):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    c.set_source(g)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


def card(c, w, h, r=26, top=NAVY2, bot=NAVY, rim=True):
    x, y = -w / 2, -h / 2
    for i in range(5):
        fill_rr(c, x - i * 2, y - i * 2 + 7, w + 4 * i, h + 4 * i, r + 2 * i, (0, 0, 0), 0.05)
    grad_rr(c, x, y, w, h, r, top, bot, 0.95)
    sh = cairo.LinearGradient(0, y, 0, y + h * 0.55)
    sh.add_color_stop_rgba(0, 1, 1, 1, 0.08)
    sh.add_color_stop_rgba(1, 1, 1, 1, 0)
    rr(c, x, y, w, h * 0.55, r)
    c.set_source(sh)
    c.fill()
    if rim:
        rr(c, x + 0.75, y + 0.75, w - 1.5, h - 1.5, r)
        src(c, WHITE, 0.10)
        c.set_line_width(1.5)
        c.stroke()


def font(c, size, bold=True):
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def tw(c, s, size, bold=True):
    font(c, size, bold)
    return c.text_extents(asc(s)).x_advance


def txt(c, s, x, y, size=24, col=WHITE, al="l", bold=True, maxw=None, a=1.0):
    s = asc(s)
    if not s:
        return 0.0
    w = tw(c, s, size, bold)
    if maxw and w > maxw:
        size *= maxw / w
        w = tw(c, s, size, bold)
    bx = x - (w if al == "r" else w / 2 if al == "c" else 0)
    src(c, col, a)
    c.move_to(bx, y + 0.35 * size)
    c.show_text(s)
    return w


def wrap(c, s, size, maxw, bold=True):
    lines, cur = [], ""
    for word in asc(s).split():
        trial = (cur + " " + word).strip()
        if cur and tw(c, trial, size, bold) > maxw:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def poly_part(pts, f):
    """Polyline prefix covering fraction f of its length."""
    segs = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    goal, out = sum(segs) * clamp(f), [pts[0]]
    for i, sl in enumerate(segs):
        if goal >= sl:
            out.append(pts[i + 1])
            goal -= sl
        else:
            k = goal / sl if sl else 0
            out.append((lerp(pts[i][0], pts[i + 1][0], k), lerp(pts[i][1], pts[i + 1][1], k)))
            break
    return out


def stroke_poly(c, pts, col, lw, a=1.0):
    if len(pts) < 2:
        return
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    src(c, col, a)
    c.set_line_width(lw)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke()


def check(c, x, y, s, col, lw, f=1.0):
    stroke_poly(c, poly_part([(x - s * 0.5, y), (x - s * 0.12, y + s * 0.38), (x + s * 0.55, y - s * 0.4)], f), col, lw)


def heart(c, x, y, s, col, a=1.0):
    c.new_sub_path()
    c.move_to(x, y + s * 0.9)
    c.curve_to(x - s * 1.5, y - s * 0.1, x - s * 0.7, y - s * 1.1, x, y - s * 0.35)
    c.curve_to(x + s * 0.7, y - s * 1.1, x + s * 1.5, y - s * 0.1, x, y + s * 0.9)
    c.close_path()
    src(c, col, a)
    c.fill()


def star(c, x, y, r, col, a=1.0):
    c.new_sub_path()
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45
        ang = -math.pi / 2 + i * math.pi / 5
        (c.move_to if i == 0 else c.line_to)(x + rad * math.cos(ang), y + rad * math.sin(ang))
    c.close_path()
    src(c, col, a)
    c.fill()


def tri(c, x, y, s, col, a=1.0, direction=1):
    c.new_sub_path()
    c.move_to(x - direction * s * 0.45, y - s * 0.6)
    c.line_to(x + direction * s * 0.65, y)
    c.line_to(x - direction * s * 0.45, y + s * 0.6)
    c.close_path()
    src(c, col, a)
    c.fill()


def handset(c, x, y, size, col):
    c.save()
    c.translate(x, y)
    c.rotate(-0.65)
    c.new_sub_path()
    c.arc(0, -size * 0.1, size * 0.5, 0.18 * math.pi, 0.82 * math.pi)
    src(c, col)
    c.set_line_width(size * 0.3)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.stroke()
    c.restore()


def bell(c, x, y, s, col, swing=0.0):
    c.save()
    c.translate(x, y - s * 0.6)
    c.rotate(swing)
    c.translate(0, s * 0.6)
    c.new_sub_path()
    c.move_to(-s * 0.7, s * 0.45)
    c.curve_to(-s * 0.7, s * 0.1, -s * 0.5, -s * 0.2, -s * 0.5, -s * 0.5)
    c.curve_to(-s * 0.5, -s * 0.95, s * 0.5, -s * 0.95, s * 0.5, -s * 0.5)
    c.curve_to(s * 0.5, -s * 0.2, s * 0.7, s * 0.1, s * 0.7, s * 0.45)
    c.close_path()
    src(c, col)
    c.fill()
    circle(c, 0, s * 0.62, s * 0.2, col)
    c.restore()


def person(c, x, y, s, col, bg):
    """Generic avatar bust: head circle + shoulders clipped to a circle of radius s."""
    c.save()
    c.new_sub_path()
    c.arc(x, y, s, 0, 2 * math.pi)
    c.clip()
    circle(c, x, y, s, bg)
    circle(c, x, y - s * 0.18, s * 0.34, col)
    c.new_sub_path()
    c.arc(x, y + s * 0.95, s * 0.62, math.pi, 2 * math.pi)
    src(c, col)
    c.fill()
    c.restore()


def odometer(c, v, digits, cw, ch, size, col, x0, y0):
    """Rolling digit columns; (x0, y0) is the left/centre of the cell row. Leading zeros hidden."""
    for k in range(digits):
        cx = x0 + (digits - 1 - k) * cw + cw / 2
        s = v / (10 ** k)
        if k > 0 and s < 1:
            continue
        f = s % 10
        d0 = int(f)
        off = (f - d0) * ch
        c.save()
        rr(c, cx - cw / 2, y0 - ch / 2, cw, ch, 8)
        c.clip()
        for dd, yy in ((d0, y0 - off), ((d0 + 1) % 10, y0 - off + ch)):
            fade = 1 - clamp(abs(yy - y0) / ch)
            txt(c, str(dd), cx, yy, size, col, "c", a=0.25 + 0.75 * fade)
        c.restore()


class P:
    """Per-call animation state handed to widget bodies."""

    def __init__(self, t, progress, text, items, acc, kw):
        self.t, self.prog, self.text, self.items, self.acc, self.kw = t, progress, text, items, acc, kw
        self.u = smooth(seg(progress, 0.10, 0.80))
        self.raw = seg(progress, 0.02, 0.80)


LIBRARY = {}
_DEFAULT_STRINGS = {}


def widget(name, w, h, kind, desc, text=None, items=None, params=None, tags=(), accent=None):
    """Register a widget. Body signature body(c, p, w, h) drawn around local origin (0, 0)."""
    full = "ui." + name
    defaults = dict(params or {})

    def deco(body):
        def fn(ctx, x, y, t=0.0, progress=0.5, scale=1.0, text=None, items=None, accent=None, clamp=True, **kw):
            e_in, e_out = seg(progress, 0.0, 0.15), seg(progress, 0.85, 1.0)
            alpha = smooth(e_in) * (1 - smooth(e_out))
            if alpha <= 0.002:
                return
            sc = scale * (0.9 + 0.1 * out_back(e_in)) * (1 - 0.04 * smooth(e_out))
            y = y + 16 * scale * (1 - smooth(e_in)) - 8 * scale * smooth(e_out)
            pad = 18
            if clamp:
                x, y = safe_clamp_box(x, y, (w + pad) * scale * 1.03, (h + pad) * scale * 1.03)
            acc = accent if accent is not None else (kw.get("acc") or default_acc)
            if isinstance(acc, str):
                acc = hx(acc)
            merged = dict(defaults)
            merged.update(kw)
            p = P(t, progress, text if text is not None else default_text, items if items is not None else default_items,
                  acc, merged)
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(sc, sc)
            ctx.push_group()
            body(ctx, p, w, h)
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(alpha)
            ctx.restore()

        default_text, default_items = text, items
        default_acc = accent or GOLD
        fn.__name__ = "ui_" + name
        sd.register_component(full, layer="hud", box=(int(w + 70), int(h + 70)), allow_outline=True,
                              tags=("ui",) + tuple(tags),
                              sample_kwargs={"progress": 0.5, "t": 1.0, "clamp": False})(fn)
        LIBRARY[full] = {"fn": fn, "kind": kind, "params": dict(text=text, items=items, accent=None, **defaults),
                         "tags": ["ui"] + list(tags), "desc": desc, "anchor": "centre", "size": [w, h]}
        _DEFAULT_STRINGS[full] = {"text": text, "items": items, "params": defaults}
        return fn
    return deco


def item_text(it, key="text", default=""):
    return asc(it.get(key, default)) if isinstance(it, dict) else asc(it)


# ----------------------------------------------------------------- phone & apps
@widget("phone_frame_handheld", 340, 680, "phone", "Bingkai ponsel yang dipegang dengan slot layar untuk konten.",
        text="09:41", params={"content": None}, tags=("phone", "frame"))
def phone_frame_handheld(c, p, w, h):
    c.rotate(0.012 * math.sin(p.t * 1.3))
    c.translate(0, 3 * math.sin(p.t * 1.9))
    card(c, w, h, 46, NAVY3, NAVY2, rim=True)
    sw, sh = w - 24, h - 24
    grad_rr(c, -sw / 2, -sh / 2, sw, sh, 36, mix(NAVY, p.acc, 0.18), NAVY, 1.0)
    fill_rr(c, -42, -sh / 2 + 14, 84, 22, 11, (0.02, 0.03, 0.07))
    fill_rr(c, -52, sh / 2 - 20, 104, 6, 3, WHITE, 0.55)
    slot = p.kw.get("content")
    if callable(slot):
        c.save()
        rr(c, -sw / 2, -sh / 2, sw, sh, 36)
        c.clip()
        slot(c, sw, sh, p)
        c.restore()
    else:
        txt(c, p.text, 0, -sh / 2 + 120, 78, WHITE, "c", maxw=sw - 40)
        txt(c, "Selasa, 14 Maret", 0, -sh / 2 + 176, 24, MUTED, "c", False)
        for i, col in enumerate((p.acc, SKY, MINT)):
            a = smooth(seg(p.u, i * 0.2, i * 0.2 + 0.3))
            y = -40 + i * 92
            fill_rr(c, -sw / 2 + 22, y, sw - 44, 76, 20, NAVY3, 0.9 * a)
            circle(c, -sw / 2 + 62, y + 38, 20, col, a)
            fill_rr(c, -sw / 2 + 96, y + 22, 120 + 30 * i, 12, 6, WHITE, 0.8 * a)
            fill_rr(c, -sw / 2 + 96, y + 44, 90, 9, 4.5, MUTED, 0.6 * a)


@widget("chat_thread", 560, 640, "phone", "Percakapan chat: gelembung muncul satu per satu dengan titik mengetik.",
        text="Dina", items=[{"from": "them", "text": "Kamu udah sampai kosan belum?"},
                            {"from": "me", "text": "Belum, masih macet di jalan"},
                            {"from": "them", "text": "Hati-hati ya, jangan lupa makan"},
                            {"from": "me", "text": "Siap, nanti aku kabarin"}], tags=("chat",))
def chat_thread(c, p, w, h):
    card(c, w, h, 34)
    person(c, -w / 2 + 52, -h / 2 + 48, 24, WHITE, mix(NAVY3, p.acc, 0.5))
    txt(c, p.text, -w / 2 + 92, -h / 2 + 40, 26, WHITE, maxw=300)
    txt(c, "online", -w / 2 + 92, -h / 2 + 68, 18, MINT, bold=False)
    fill_rr(c, -w / 2 + 20, -h / 2 + 90, w - 40, 2, 1, WHITE, 0.12)
    items = [it if isinstance(it, dict) else {"from": "them", "text": it} for it in p.items]
    n = max(1, len(items))
    maxw, size, y = 350, 24, -h / 2 + 116
    laid = []
    for it in items:
        lines = wrap(c, it.get("text", ""), size, maxw)
        bw = min(maxw, max(tw(c, ln, size) for ln in lines) if lines else 60) + 36
        bh = len(lines) * 30 + 24
        laid.append((it, lines, bw, bh, y))
        y += bh + 14
    for i, (it, lines, bw, bh, by) in enumerate(laid):
        st = i / (n + 0.4)
        k = seg(p.raw, st, st + 0.16)
        me = it.get("from") == "me"
        nxt = i / (n + 0.4) - 0.14
        if not me and seg(p.raw, nxt, st) > 0 and k <= 0:
            dots(c, -w / 2 + 70, by + 20, p.t)
        if k <= 0:
            continue
        sc = 0.85 + 0.15 * out_back(k)
        bx = (w / 2 - 28 - bw) if me else (-w / 2 + 28)
        c.save()
        c.translate(bx + (bw if me else 0), by + bh)
        c.scale(sc, sc)
        c.translate(-(bw if me else 0), -bh)
        fill_rr(c, 0, 0, bw, bh, 22, p.acc if me else NAVY3, k)
        for j, ln in enumerate(lines):
            txt(c, ln, 18, 12 + j * 30 + 15, size, NAVY if me else WHITE, a=k, bold=False)
        c.restore()


def dots(c, x, y, t, col=MUTED):
    fill_rr(c, x - 36, y - 20, 72, 40, 20, NAVY3)
    for i in range(3):
        b = max(0.0, math.sin(t * 6 - i * 0.7))
        circle(c, x - 16 + i * 16, y - 5 * b, 5, col, 0.55 + 0.45 * b)


@widget("typing_indicator", 150, 70, "phone", "Tiga titik mengetik yang memantul.", tags=("chat",))
def typing_indicator(c, p, w, h):
    card(c, 110, 54, 27)
    for i in range(3):
        b = max(0.0, math.sin(p.t * 6 - i * 0.7))
        circle(c, -22 + i * 22, -6 * b, 6.5, p.acc if i == 1 else MUTED, 0.6 + 0.4 * b)


@widget("push_notification_banner", 600, 130, "phone", "Banner notifikasi dorong dengan ikon lonceng bergetar.",
        text="Pesan baru", items=["Kamu di mana? Udah ditunggu dari tadi"], tags=("notification",))
def push_notification_banner(c, p, w, h):
    card(c, w, h, 32)
    grad_rr(c, -w / 2 + 22, -34, 68, 68, 18, p.acc, shade(p.acc, 0.7))
    shake = math.sin(p.t * 22) * 0.18 * max(0.0, 1 - seg(p.u, 0, 0.5)) if p.u < 0.5 else 0.0
    bell(c, -w / 2 + 56, -4, 20, NAVY, shake)
    txt(c, p.text, -w / 2 + 108, -26, 26, WHITE, maxw=360)
    txt(c, item_text(p.items[0]), -w / 2 + 108, 12, 21, MUTED, bold=False, maxw=w - 200)
    txt(c, "sekarang", w / 2 - 24, -26, 18, MUTED, "r", False)


@widget("missed_call_card", 560, 210, "phone", "Kartu panggilan tak terjawab dengan tombol telepon balik.",
        text="Panggilan tak terjawab", items=["Ibu", "3x - 22:14"], tags=("call",))
def missed_call_card(c, p, w, h):
    card(c, w, h, 30)
    pulse = 0.5 + 0.5 * math.sin(p.t * 3)
    glow(c, -w / 2 + 70, -20, 54 + 8 * pulse, ROSE, 0.35)
    circle(c, -w / 2 + 70, -20, 34, ROSE)
    handset(c, -w / 2 + 70, -22, 34, WHITE)
    stroke_poly(c, [(-w / 2 + 84, -38), (-w / 2 + 96, -50), (-w / 2 + 96, -38)], WHITE, 3)
    txt(c, p.text, -w / 2 + 128, -38, 24, ROSE, maxw=360)
    txt(c, item_text(p.items[0]), -w / 2 + 128, -2, 30, WHITE, maxw=300)
    txt(c, item_text(p.items[1]) if len(p.items) > 1 else "", -w / 2 + 128, 28, 20, MUTED, bold=False)
    for i, (col, lab) in enumerate(((MINT, "Telepon"), (SKY, "Pesan"))):
        bx = -w / 2 + 28 + i * 250
        fill_rr(c, bx, 56, 232, 44, 22, col, 0.18)
        txt(c, lab, bx + 116, 78, 21, col, "c")


@widget("voice_note_bubble", 520, 110, "phone", "Gelembung pesan suara dengan gelombang suara bergerak.",
        params={"duration": 23}, tags=("chat", "audio"))
def voice_note_bubble(c, p, w, h):
    card(c, w, h, 55, NAVY3, NAVY2)
    circle(c, -w / 2 + 56, 0, 30, p.acc)
    tri(c, -w / 2 + 58, 0, 22, NAVY)
    n, x0 = 30, -w / 2 + 110
    for i in range(n):
        base = 0.35 + 0.65 * abs(math.sin(i * 1.7 + 0.8 * hval(i)))
        amp = base * (0.8 + 0.2 * math.sin(p.t * 5 + i * 0.6))
        hh = 8 + 40 * amp
        lit = (i + 0.5) / n <= p.u
        fill_rr(c, x0 + i * 10.5, -hh / 2, 6, hh, 3, p.acc if lit else MUTED, 1.0 if lit else 0.45)
    dur = p.kw.get("duration", 23)
    s = int(dur * p.u)
    txt(c, f"0:{s:02d}", w / 2 - 24, 0, 20, WHITE, "r")


@widget("video_call_split", 560, 600, "phone", "Panggilan video layar terbagi dua dengan kontrol dan timer.",
        items=["Aku", "Mama"], tags=("call", "video"))
def video_call_split(c, p, w, h):
    card(c, w, h, 34)
    names = [item_text(i) for i in p.items][:2] or ["Aku", "Mama"]
    pw, ph = w - 32, 220
    for i in range(2):
        y = -h / 2 + 56 + i * (ph + 14)
        col = (SKY, ROSE)[i]
        grad_rr(c, -pw / 2, y, pw, ph, 24, mix(NAVY3, col, 0.35), mix(NAVY, col, 0.15))
        speaking = (int(p.t * 0.6) + i) % 2 == 0
        if speaking:
            r = 62 + 6 * math.sin(p.t * 5)
            glow(c, 0, y + ph / 2, r + 34, col, 0.28)
        person(c, 0, y + ph / 2, 56, mix(WHITE, col, 0.2), mix(NAVY2, col, 0.25))
        fill_rr(c, -pw / 2 + 14, y + ph - 40, 24 + tw(c, names[min(i, len(names) - 1)], 18) + 16, 28, 14, NAVY, 0.7)
        txt(c, names[min(i, len(names) - 1)], -pw / 2 + 28, y + ph - 26, 18, WHITE)
    txt(c, "Panggilan video", -w / 2 + 28, -h / 2 + 28, 20, MUTED)
    m = int(p.u * 754)
    txt(c, f"{m // 60:02d}:{m % 60:02d}", w / 2 - 28, -h / 2 + 28, 20, MINT, "r")
    cy = h / 2 - 30
    for i, col in enumerate((NAVY3, ROSE, NAVY3)):
        cx = (i - 1) * 90
        circle(c, cx, cy, 20, col)
    fill_rr(c, -90 - 6, cy - 9, 12, 18, 6, WHITE)
    fill_rr(c, 90 - 11, cy - 7, 14, 14, 3, WHITE)
    tri(c, 90 + 11, cy, 10, WHITE, 1, -1)
    fill_rr(c, -12, cy - 3, 24, 7, 3.5, WHITE)


@widget("social_feed_post", 560, 660, "phone", "Kiriman media sosial dengan foto, tombol suka, dan hitungan suka naik.",
        text="kosan_diaries", items=["Sore di atap kos, cukup buat hari ini"], params={"likes": 12840},
        tags=("social",))
def social_feed_post(c, p, w, h):
    card(c, w, h, 32)
    person(c, -w / 2 + 52, -h / 2 + 50, 26, WHITE, mix(NAVY3, p.acc, 0.6))
    txt(c, p.text, -w / 2 + 92, -h / 2 + 40, 24, WHITE, maxw=300)
    txt(c, "2 jam lalu", -w / 2 + 92, -h / 2 + 68, 18, MUTED, bold=False)
    iw, ih, iy = w - 32, 380, -h / 2 + 96
    c.save()
    rr(c, -iw / 2, iy, iw, ih, 22)
    c.clip()
    g = cairo.LinearGradient(0, iy, 0, iy + ih)
    g.add_color_stop_rgb(0, *VIOLET)
    g.add_color_stop_rgb(0.6, *ROSE)
    g.add_color_stop_rgb(1, *GOLD)
    c.set_source(g)
    c.paint()
    circle(c, 70, iy + 210 + 6 * math.sin(p.t), 60, GOLD)
    for k, (cx, hgt, col) in enumerate(((-150, 150, NAVY2), (20, 110, NAVY), (170, 170, NAVY2))):
        c.new_sub_path()
        c.move_to(cx - 200, iy + ih)
        c.line_to(cx - 40, iy + ih - hgt)
        c.line_to(cx + 40, iy + ih - hgt)
        c.line_to(cx + 200, iy + ih)
        c.close_path()
        src(c, col, 0.92)
        c.fill()
    c.restore()
    ay = iy + ih + 36
    liked = p.u > 0.45
    pop = 1 + 0.35 * math.sin(math.pi * seg(p.u, 0.45, 0.65)) if liked else 1
    heart(c, -w / 2 + 40, ay, 14 * pop, ROSE if liked else MUTED)
    fill_rr(c, -w / 2 + 80, ay - 13, 30, 22, 8, MUTED)
    tri(c, -w / 2 + 92, ay + 14, 8, MUTED, 1, 0)
    tri(c, -w / 2 + 140, ay, 18, MUTED)
    likes = int(p.kw.get("likes", 12840) * out_cubic(p.u))
    txt(c, f"{fmt_id(likes)} suka", -w / 2 + 28, ay + 40, 22, WHITE)
    txt(c, item_text(p.items[0]), -w / 2 + 28, ay + 72, 20, MUTED, bold=False, maxw=w - 56)


@widget("story_progress_bars", 600, 40, "phone", "Bilah kemajuan cerita: yang lalu penuh, yang sekarang terisi.",
        params={"count": 5, "current": 2}, tags=("social",))
def story_progress_bars(c, p, w, h):
    n, cur = int(p.kw.get("count", 5)), int(p.kw.get("current", 2))
    gap = 8
    bw = (w - gap * (n - 1)) / n
    for i in range(n):
        x = -w / 2 + i * (bw + gap)
        fill_rr(c, x, -4, bw, 8, 4, WHITE, 0.28)
        f = 1.0 if i < cur else (p.raw if i == cur else 0.0)
        if f > 0:
            fill_rr(c, x, -4, max(8.0, bw * f), 8, 4, WHITE)


@widget("comment_stream_scrolling", 560, 560, "phone", "Daftar komentar yang bergulir ke atas terus-menerus.",
        items=[{"user": "rina_w", "text": "Ini aku banget sih"}, {"user": "bagas.k", "text": "Relate parah, tiap bulan gini"},
               {"user": "ayu", "text": "Semangat ya, kita pasti bisa"}, {"user": "dimas99", "text": "Dikirim ke grup kantor"},
               {"user": "sari_m", "text": "Pelukan jarak jauh buat semua"}, {"user": "toni", "text": "Mantap, jujur banget"}],
        tags=("social",))
def comment_stream_scrolling(c, p, w, h):
    card(c, w, h, 32)
    items = [it if isinstance(it, dict) else {"user": "user", "text": it} for it in p.items]
    n, slot = len(items), 96
    s = p.t * 46
    base, frac = int(s // slot), s - int(s // slot) * slot
    c.save()
    rr(c, -w / 2, -h / 2, w, h, 32)
    c.clip()
    for j in range(8):
        y = -h / 2 + 20 + j * slot - frac
        a = smooth(clamp((y + 20 + h / 2) / 80)) * smooth(clamp((h / 2 - y - 40) / 80))
        if a <= 0.01:
            continue
        it = items[(base + j) % n]
        col = ACCENTS[(base + j) % 5]
        person(c, -w / 2 + 50, y + 40, 26, WHITE, mix(NAVY3, col, 0.7))
        txt(c, it.get("user", ""), -w / 2 + 92, y + 28, 20, MUTED, a=a)
        txt(c, it.get("text", ""), -w / 2 + 92, y + 58, 23, WHITE, bold=False, a=a, maxw=w - 130)
    c.restore()


@widget("like_heart_counter", 260, 120, "phone", "Hati berdenyut dengan angka suka yang menghitung naik.",
        params={"value": 1284}, tags=("social",))
def like_heart_counter(c, p, w, h):
    card(c, w, h, 60)
    beat = 1 + 0.12 * max(0.0, math.sin(p.t * 6)) ** 2
    glow(c, -70, 0, 60, ROSE, 0.3)
    heart(c, -70, 0, 26 * beat, ROSE)
    for i in range(3):
        f = (p.t * 0.5 + i / 3) % 1
        heart(c, -70 + 22 * math.sin(f * 6 + i), -24 - f * 60, 6, ROSE, 0.7 * (1 - f))
    txt(c, fmt_id(p.kw.get("value", 1284) * out_cubic(p.u)), 30, 0, 38, WHITE, "c", maxw=130)


@widget("follower_counter_rolling", 460, 200, "phone", "Hitungan pengikut berputar seperti odometer.",
        text="Pengikut", params={"start": 980, "end": 1000}, tags=("social", "counter"))
def follower_counter_rolling(c, p, w, h):
    card(c, w, h, 32)
    txt(c, p.text, 0, -h / 2 + 40, 24, MUTED, "c")
    v = lerp(p.kw.get("start", 980), p.kw.get("end", 1000), out_cubic(p.u))
    nd = max(len(str(int(max(p.kw.get("start", 980), p.kw.get("end", 1000))))), 3)
    cw, ch = 62, 92
    odometer(c, v, nd, cw, ch, 74, p.acc, -nd * cw / 2, 18)
    fill_rr(c, -w / 2 + 30, h / 2 - 28, (w - 60) * out_cubic(p.u), 6, 3, p.acc, 0.8)


@widget("bank_balance_card", 540, 280, "finance", "Kartu saldo bank, angka berputar dari nilai awal ke akhir.",
        text="Saldo", params={"start": 2450000, "end": 180000, "delta": "- Rp 2.270.000"}, tags=("finance",))
def bank_balance_card(c, p, w, h):
    x, y = -w / 2, -h / 2
    for i in range(5):
        fill_rr(c, x - i * 2, y - i * 2 + 7, w + 4 * i, h + 4 * i, 30 + 2 * i, (0, 0, 0), 0.05)
    grad_rr(c, x, y, w, h, 30, shade(mix(NAVY3, SKY, 0.35), 1.0), NAVY2, 0.97, True)
    c.save()
    rr(c, x, y, w, h, 30)
    c.clip()
    glow(c, w / 2 - 40, -h / 2 + 30, 160, p.acc, 0.12)
    c.restore()
    grad_rr(c, x + 30, y + 30, 54, 40, 9, GOLD, shade(GOLD, 0.7))
    for k in (14, 26):
        fill_rr(c, x + 30, y + 30 + k, 54, 2, 1, shade(GOLD, 0.6))
    txt(c, p.text, x + 30, y + 100, 22, MUTED)
    v = lerp(p.kw.get("start", 2450000), p.kw.get("end", 180000), out_cubic(p.u))
    txt(c, "Rp " + fmt_id(v), x + 30, y + 150, 54, WHITE, maxw=w - 60)
    txt(c, "**** 4821", x + 30, y + h - 36, 22, MUTED, bold=False)
    dcol = ROSE if p.kw.get("end", 0) < p.kw.get("start", 1) else MINT
    wpill = tw(c, p.kw.get("delta", ""), 20) + 28
    fill_rr(c, w / 2 - 30 - wpill, y + h - 54, wpill, 36, 18, dcol, 0.2)
    txt(c, p.kw.get("delta", ""), w / 2 - 30 - wpill / 2, y + h - 36, 20, dcol, "c")


@widget("transfer_success_receipt", 480, 540, "finance", "Struk transfer berhasil dengan centang menggambar diri.",
        text="Transfer Berhasil", items=[["Ke", "Budi Santoso"], ["Jumlah", "Rp 500.000"], ["Biaya", "Rp 0"],
                                        ["Waktu", "23:58 WIB"]], tags=("finance",))
def transfer_success_receipt(c, p, w, h):
    card(c, w, h, 30)
    k = out_back(seg(p.raw, 0, 0.3))
    glow(c, 0, -h / 2 + 90, 80, MINT, 0.3)
    circle(c, 0, -h / 2 + 90, 48 * k, MINT)
    check(c, 0, -h / 2 + 92, 44, NAVY, 8, seg(p.raw, 0.15, 0.45))
    txt(c, p.text, 0, -h / 2 + 170, 30, WHITE, "c", maxw=w - 60)
    for i, row in enumerate(p.items[:5]):
        y = -h / 2 + 235 + i * 56
        a = smooth(seg(p.raw, 0.3 + i * 0.1, 0.5 + i * 0.1))
        for dx in range(0, int(w - 60), 14):
            fill_rr(c, -w / 2 + 30 + dx, y - 26, 7, 2, 1, WHITE, 0.2 * a)
        txt(c, row[0], -w / 2 + 34, y, 22, MUTED, bold=False, a=a)
        txt(c, row[1], w / 2 - 34, y, 24, WHITE, "r", a=a, maxw=280)


@widget("ewallet_payment_qr", 420, 540, "finance", "Kartu bayar dompet digital dengan pola kode QR abstrak dan garis pindai.",
        text="Pindai untuk bayar", params={"amount": "Rp 25.000"}, tags=("finance", "qr"))
def ewallet_payment_qr(c, p, w, h):
    card(c, w, h, 32)
    txt(c, p.text, 0, -h / 2 + 40, 26, WHITE, "c", maxw=w - 50)
    q, n = 280, 21
    qy = -h / 2 + 76
    fill_rr(c, -q / 2 - 16, qy, q + 32, q + 32, 22, WHITE)
    m = q / n
    ox, oy = -q / 2, qy + 16

    def finder(r0, c0):
        return r0 < 7 and c0 < 7 or r0 < 7 and c0 >= n - 7 or r0 >= n - 7 and c0 < 7

    for r0 in range(n):
        for c0 in range(n):
            if finder(r0, c0):
                rr0, cc0 = r0 % (n - 7) if r0 >= n - 7 else r0, c0 % (n - 7) if c0 >= n - 7 else c0
                on = max(abs(rr0 - 3), abs(cc0 - 3)) in (3, 1, 0)
            else:
                on = (zlib.crc32(f"qr:{r0}:{c0}".encode()) % 100) < 48
            if on:
                c.rectangle(ox + c0 * m, oy + r0 * m, m + 0.5, m + 0.5)
    src(c, NAVY)
    c.fill()
    sy = oy + (q - 6) * (0.5 + 0.5 * math.sin(p.t * 2.2))
    glow(c, 0, sy + 3, 60, SKY, 0.0)
    fill_rr(c, ox - 6, sy, q + 12, 5, 2.5, SKY, 0.9)
    txt(c, p.kw.get("amount", ""), 0, h / 2 - 50, 34, p.acc, "c", maxw=w - 60)


@widget("online_shop_cart", 520, 460, "finance", "Keranjang belanja daring dengan jumlah barang dan tombol bayar.",
        text="Keranjang", items=[{"name": "Kaos polos", "price": "Rp 59.000"}, {"name": "Case ponsel", "price": "Rp 35.000"},
                                 {"name": "Kabel data", "price": "Rp 22.000"}], params={"total": "Rp 116.000"},
        tags=("shop",))
def online_shop_cart(c, p, w, h):
    card(c, w, h, 32)
    txt(c, p.text, -w / 2 + 32, -h / 2 + 44, 28, WHITE)
    cx, cy = w / 2 - 66, -h / 2 + 44
    stroke_poly(c, [(cx - 22, cy - 14), (cx - 14, cy - 14), (cx - 8, cy + 8), (cx + 14, cy + 8), (cx + 18, cy - 8), (cx - 12, cy - 8)],
                WHITE, 3)
    circle(c, cx - 4, cy + 18, 4, WHITE)
    circle(c, cx + 11, cy + 18, 4, WHITE)
    items = [it if isinstance(it, dict) else {"name": it, "price": ""} for it in p.items][:4]
    bs = 0.8 + 0.2 * out_back(seg(p.raw, 0, 0.2))
    circle(c, cx + 22, cy - 18, 13 * bs, ROSE)
    txt(c, str(max(1, int(len(items) * smooth(seg(p.raw, 0, 0.5))))), cx + 22, cy - 18, 17, WHITE, "c")
    for i, it in enumerate(items):
        k = smooth(seg(p.raw, 0.1 + i * 0.12, 0.3 + i * 0.12))
        y = -h / 2 + 96 + i * 76
        fill_rr(c, -w / 2 + 24 + (1 - k) * 40, y, w - 48, 64, 18, NAVY3, 0.9 * k)
        grad_rr(c, -w / 2 + 36 + (1 - k) * 40, y + 10, 44, 44, 12, ACCENTS[i % 5], shade(ACCENTS[i % 5], 0.65), k)
        txt(c, it.get("name", ""), -w / 2 + 96 + (1 - k) * 40, y + 22, 22, WHITE, a=k, maxw=220)
        txt(c, it.get("price", ""), w / 2 - 40, y + 32, 21, MUTED, "r", a=k)
    by = h / 2 - 48
    txt(c, "Total", -w / 2 + 32, by - 2, 20, MUTED, bold=False)
    txt(c, p.kw.get("total", ""), -w / 2 + 32 + 70, by - 2, 24, WHITE)
    pulse = 1 + 0.03 * math.sin(p.t * 4)
    bw = 170 * pulse
    fill_rr(c, w / 2 - 28 - bw, by - 24, bw, 48, 24, p.acc)
    txt(c, "Bayar", w / 2 - 28 - bw / 2, by, 22, NAVY, "c")


@widget("delivery_tracking_map", 560, 480, "phone", "Peta pelacakan kurir: garis rute dengan titik bergerak.",
        text="Kurir 7 menit lagi", tags=("map", "delivery"))
def delivery_tracking_map(c, p, w, h):
    card(c, w, h, 32)
    mh = h - 90
    c.save()
    rr(c, -w / 2 + 12, -h / 2 + 12, w - 24, mh, 24)
    c.clip()
    grad_rr(c, -w / 2, -h / 2, w, mh + 20, 0, mix(NAVY, MINT, 0.12), mix(NAVY, SKY, 0.1))
    for i in range(7):
        fill_rr(c, -w / 2 + 24 + i * 84, -h / 2 + 12, 26, mh, 6, NAVY3, 0.55)
    for j in range(4):
        fill_rr(c, -w / 2 + 12, -h / 2 + 50 + j * 90, w - 24, 22, 6, NAVY3, 0.55)
    fill_rr(c, -w / 2 + 40, -h / 2 + 150, 120, 60, 14, mix(NAVY, MINT, 0.3), 0.7)
    pts = [(-200, 80), (-200, 20), (-60, 20), (-60, -50), (110, -50), (110, -120), (190, -120)]
    stroke_poly(c, pts, WHITE, 8, 0.15)
    f = out_cubic(p.u)
    stroke_poly(c, poly_part(pts, f), p.acc, 8)
    dx, dy = poly_part(pts, f)[-1]
    glow(c, dx, dy, 34 + 6 * math.sin(p.t * 5), p.acc, 0.4)
    circle(c, dx, dy, 12, WHITE)
    circle(c, dx, dy, 7, p.acc)
    circle(c, -200, 80, 9, SKY)
    fill_rr(c, 190 - 12, -120 - 12, 24, 24, 6, ROSE)
    c.restore()
    txt(c, p.text, -w / 2 + 32, h / 2 - 38, 26, WHITE, maxw=w - 64)


@widget("ride_hailing_eta_card", 560, 270, "phone", "Kartu ojek/taksi daring: perkiraan tiba menghitung mundur.",
        text="Driver menuju lokasimu", items=["Pak Joko", "B 1234 XYZ"], params={"start_min": 6, "end_min": 1},
        tags=("transport",))
def ride_hailing_eta_card(c, p, w, h):
    card(c, w, h, 32)
    txt(c, p.text, -w / 2 + 28, -h / 2 + 36, 22, MUTED, maxw=w - 56)
    mins = lerp(p.kw.get("start_min", 6), p.kw.get("end_min", 1), p.u)
    txt(c, f"{int(math.ceil(mins))} min", -w / 2 + 28, -h / 2 + 96, 60, p.acc, maxw=210)
    fill_rr(c, -w / 2 + 28, 6, w - 56, 8, 4, WHITE, 0.15)
    fill_rr(c, -w / 2 + 28, 6, max(8.0, (w - 56) * p.u), 8, 4, p.acc)
    circle(c, -w / 2 + 28 + (w - 56) * p.u, 10, 10, WHITE)
    person(c, -w / 2 + 62, h / 2 - 58, 30, WHITE, mix(NAVY3, SKY, 0.5))
    txt(c, item_text(p.items[0]), -w / 2 + 108, h / 2 - 72, 24, WHITE, maxw=190)
    star(c, -w / 2 + 120, h / 2 - 42, 10, GOLD)
    txt(c, "4.9", -w / 2 + 136, h / 2 - 42, 19, MUTED)
    pw = tw(c, p.items[1] if len(p.items) > 1 else "", 22) + 30
    fill_rr(c, w / 2 - 28 - pw, h / 2 - 78, pw, 40, 12, WHITE, 0.92)
    txt(c, item_text(p.items[1]) if len(p.items) > 1 else "", w / 2 - 28 - pw / 2, h / 2 - 58, 22, NAVY, "c")


@widget("calendar_month_highlight", 480, 480, "phone", "Kalender sebulan dengan satu tanggal disorot lingkaran.",
        text="Maret", params={"day": 17, "start": 2, "days": 31}, tags=("calendar",))
def calendar_month_highlight(c, p, w, h):
    card(c, w, h, 30)
    txt(c, p.text, -w / 2 + 32, -h / 2 + 40, 30, WHITE)
    cell = (w - 40) / 7
    for i, d in enumerate("SSRKJSM"):
        txt(c, d, -w / 2 + 20 + cell * (i + 0.5), -h / 2 + 88, 19, MUTED, "c")
    day, st, nd = p.kw.get("day", 17), p.kw.get("start", 2), p.kw.get("days", 31)
    for d in range(1, nd + 1):
        r, col = divmod(d - 1 + st, 7)
        x, y = -w / 2 + 20 + cell * (col + 0.5), -h / 2 + 130 + r * 56
        if d == day:
            k = out_back(seg(p.raw, 0.2, 0.5), 1.4)
            glow(c, x, y, 34, p.acc, 0.3 * k)
            circle(c, x, y, 24 * k, p.acc)
            txt(c, str(d), x, y, 22, NAVY if k > 0.5 else WHITE, "c")
        else:
            txt(c, str(d), x, y, 20, WHITE if d > day else MUTED, "c", d > day, a=0.9 if d > day else 0.55)


@widget("todo_checklist_ticking", 520, 440, "phone", "Daftar tugas yang dicentang satu per satu.",
        text="Hari ini", items=["Bayar kos", "Kirim laporan", "Jemput adik", "Tidur sebelum jam 10"], tags=("tasks",))
def todo_checklist_ticking(c, p, w, h):
    card(c, w, h, 30)
    txt(c, p.text, -w / 2 + 32, -h / 2 + 42, 28, WHITE)
    n = len(p.items)
    for i, it in enumerate(p.items[:6]):
        y = -h / 2 + 100 + i * 66
        k = seg(p.raw, 0.1 + i * 0.8 / (n + 1), 0.1 + i * 0.8 / (n + 1) + 0.12)
        fill_rr(c, -w / 2 + 28, y - 4, 38, 38, 11, mix(NAVY3, MINT, smooth(k)))
        check(c, -w / 2 + 47, y + 16, 22, NAVY, 4.5, out_cubic(k))
        label = item_text(it)
        tx = -w / 2 + 84
        txt(c, label, tx, y + 15, 24, mix(WHITE, MUTED, smooth(k)), maxw=w - 130, bold=k < 0.5)
        if k > 0:
            lw = min(tw(c, label, 24), w - 130)
            fill_rr(c, tx, y + 14, lw * smooth(k), 3, 1.5, MINT, 0.9)


@widget("alarm_ringing_screen", 400, 600, "phone", "Layar alarm berdering dengan lonceng bergetar, tombol tunda dan stop.",
        text="05:30", items=["Alarm - Bangun!"], tags=("alarm",))
def alarm_ringing_screen(c, p, w, h):
    card(c, w, h, 40, mix(NAVY3, p.acc, 0.1), NAVY)
    ring = math.sin(p.t * 24) * 0.2
    for i in range(3):
        f = (p.t * 0.9 + i / 3) % 1
        circle(c, 0, -h / 2 + 150, 40 + f * 70, p.acc, 0.22 * (1 - f))
    bell(c, 0, -h / 2 + 150, 42, p.acc, ring)
    txt(c, p.text, 0, -20, 92, WHITE, "c", maxw=w - 50)
    txt(c, item_text(p.items[0]), 0, 50, 24, MUTED, "c", False, maxw=w - 50)
    fill_rr(c, -w / 2 + 30, h / 2 - 150, 160, 62, 31, NAVY3)
    txt(c, "Tunda", -w / 2 + 110, h / 2 - 119, 24, WHITE, "c")
    circle(c, w / 2 - 110, h / 2 - 119, 38, ROSE)
    fill_rr(c, w / 2 - 110 - 13, h / 2 - 119 - 13, 26, 26, 6, WHITE)
    fill_rr(c, -60, h / 2 - 50, 120, 6, 3, WHITE, 0.4)


@widget("battery_low_warning", 480, 270, "phone", "Peringatan baterai lemah dengan ikon berkedip.",
        text="Baterai lemah", items=["Segera colok charger"], params={"start": 20, "end": 8}, tags=("battery",))
def battery_low_warning(c, p, w, h):
    card(c, w, h, 30)
    blink = 0.55 + 0.45 * math.sin(p.t * 5)
    pct = int(lerp(p.kw.get("start", 20), p.kw.get("end", 8), p.u))
    bx, by = -w / 2 + 48, -34
    rr(c, bx, by, 120, 66, 14)
    src(c, WHITE, 0.85)
    c.set_line_width(5)
    c.stroke()
    fill_rr(c, bx + 124, by + 20, 8, 26, 3, WHITE, 0.85)
    fill_rr(c, bx + 8, by + 8, max(10.0, 104 * pct / 100), 50, 8, ROSE, blink)
    txt(c, p.text, -w / 2 + 214, -38, 28, ROSE, maxw=240)
    txt(c, f"{pct}%", -w / 2 + 214, 4, 44, WHITE)
    txt(c, item_text(p.items[0]), 0, h / 2 - 40, 21, MUTED, "c", False, maxw=w - 50)


@widget("signal_wifi_bars", 300, 120, "phone", "Ikon sinyal seluler dan wifi yang terisi bertahap.",
        params={"level": 3, "wifi": 3}, tags=("status",))
def signal_wifi_bars(c, p, w, h):
    card(c, w, h, 34)
    lvl = p.kw.get("level", 3)
    for i in range(4):
        k = smooth(seg(p.raw, i * 0.18, i * 0.18 + 0.2))
        on = (i < lvl) and k > 0.5
        fill_rr(c, -100 + i * 22, 24 - (i + 1) * 14, 14, (i + 1) * 14, 4, p.acc if on else MUTED, 1 if on else 0.35)
    wl = p.kw.get("wifi", 3)
    for i in range(3):
        k = smooth(seg(p.raw, 0.3 + i * 0.18, 0.5 + i * 0.18))
        on = (i < wl) and k > 0.5
        r = 14 + i * 14
        c.new_sub_path()
        c.arc(70, 22, r, -math.pi * 0.78, -math.pi * 0.22)
        src(c, SKY if on else MUTED, 1 if on else 0.35)
        c.set_line_width(6)
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.stroke()
    circle(c, 70, 22, 5, SKY)


@widget("screen_time_report_bars", 560, 410, "phone", "Laporan waktu layar mingguan dengan batang tumbuh.",
        text="6j 42m", items=[3.2, 4.5, 5.1, 4.0, 6.7, 8.2, 6.4], tags=("report",))
def screen_time_report_bars(c, p, w, h):
    card(c, w, h, 32)
    txt(c, "Waktu layar", -w / 2 + 30, -h / 2 + 36, 22, MUTED)
    txt(c, p.text, -w / 2 + 30, -h / 2 + 84, 52, WHITE)
    vals = [float(v) for v in p.items[:7]]
    mx, n = max(vals), len(vals)
    bw, base = 48, h / 2 - 50
    avg = sum(vals) / n
    top = int(vals.index(mx))
    for i, v in enumerate(vals):
        k = out_cubic(seg(p.raw, i * 0.07, i * 0.07 + 0.4))
        hh = 170 * v / mx * k
        x = -w / 2 + 42 + i * ((w - 84 - bw) / (n - 1))
        grad_rr(c, x, base - hh, bw, max(hh, 2), 12, ROSE if i == top else p.acc, shade(ROSE if i == top else p.acc, 0.7))
        txt(c, "SSRKJSM"[i % 7], x + bw / 2, base + 24, 19, MUTED, "c")
    ay = base - 170 * avg / mx
    for dx in range(0, int(w - 70), 16):
        fill_rr(c, -w / 2 + 35 + dx, ay, 8, 2, 1, WHITE, 0.35)


@widget("email_inbox_count", 440, 190, "phone", "Ikon amplop dengan lencana jumlah surel belum dibaca.",
        text="Kotak Masuk", params={"count": 128}, tags=("email",))
def email_inbox_count(c, p, w, h):
    card(c, w, h, 32)
    ex, ey = -w / 2 + 38, -26
    fill_rr(c, ex, ey, 100, 70, 14, WHITE, 0.95)
    stroke_poly(c, [(ex + 8, ey + 12), (ex + 50, ey + 42), (ex + 92, ey + 12)], SKY, 5)
    bs = 1 + 0.08 * math.sin(p.t * 4)
    circle(c, ex + 100, ey, 22 * bs, ROSE)
    txt(c, str(int(p.kw.get("count", 128) * out_cubic(p.u))), ex + 100, ey, 22, WHITE, "c", maxw=40)
    txt(c, p.text, -w / 2 + 170, -22, 28, WHITE, maxw=240)
    txt(c, "belum dibaca", -w / 2 + 170, 20, 21, MUTED, bold=False)


@widget("music_player_mini", 560, 160, "phone", "Pemutar musik mini dengan bilah kemajuan dan equalizer.",
        text="Hujan di Sore Hari", items=["Tanpa Nama"], tags=("music",))
def music_player_mini(c, p, w, h):
    card(c, w, h, 32)
    grad_rr(c, -w / 2 + 22, -h / 2 + 22, 84, 84, 18, VIOLET, SKY)
    circle(c, -w / 2 + 56, -h / 2 + 78, 9, WHITE)
    fill_rr(c, -w / 2 + 63, -h / 2 + 42, 4, 36, 2, WHITE)
    txt(c, p.text, -w / 2 + 126, -h / 2 + 38, 24, WHITE, maxw=260)
    txt(c, item_text(p.items[0]), -w / 2 + 126, -h / 2 + 66, 19, MUTED, bold=False)
    for i in range(4):
        hh = 10 + 18 * abs(math.sin(p.t * 4 + i * 1.3))
        fill_rr(c, w / 2 - 150 + i * 10, -h / 2 + 52 - hh / 2, 6, hh, 3, p.acc)
    tri(c, w / 2 - 52, -h / 2 + 52, 20, WHITE)
    tri(c, w / 2 - 92, -h / 2 + 52, 12, MUTED, 1, -1)
    tri(c, w / 2 - 24, -h / 2 + 52, 12, MUTED)
    bx, bw, by = -w / 2 + 126, w - 126 - 130, h / 2 - 34
    fill_rr(c, bx, by - 3, bw, 6, 3, WHITE, 0.18)
    fill_rr(c, bx, by - 3, max(6.0, bw * p.u), 6, 3, p.acc)
    circle(c, bx + bw * p.u, by, 8, WHITE)
    sec = int(30 + 195 * p.u)
    txt(c, f"{sec // 60}:{sec % 60:02d}/3:45", w / 2 - 24, by, 18, MUTED, "r", False)


@widget("map_pin_drop", 200, 280, "phone", "Pin lokasi jatuh dengan pantulan dan riak air di titik mendarat.",
        text="Kosan", tags=("map",))
def map_pin_drop(c, p, w, h):
    k = bounce_out(seg(p.raw, 0, 0.45))
    base_y = 50
    for i in range(2):
        f = (p.t * 0.7 + i * 0.5) % 1
        if p.raw >= 0.45:
            c.save()
            c.translate(0, base_y)
            c.scale(1, 0.4)
            c.new_sub_path()
            c.arc(0, 0, 14 + f * 52, 0, 2 * math.pi)
            src(c, p.acc, 0.5 * (1 - f))
            c.set_line_width(4)
            c.stroke()
            c.restore()
    c.save()
    c.translate(0, base_y)
    c.scale(1, 0.4)
    circle(c, 0, 0, 22 * (0.4 + 0.6 * k), (0, 0, 0), 0.25)
    c.restore()
    py = base_y - 10 - (1 - k) * 170
    c.new_sub_path()
    c.move_to(0, py)
    c.curve_to(-14, py - 22, -38, py - 40, -38, py - 76)
    c.arc(0, py - 76, 38, math.pi, 2 * math.pi)
    c.curve_to(38, py - 40, 14, py - 22, 0, py)
    c.close_path()
    g = cairo.LinearGradient(-38, 0, 38, 0)
    g.add_color_stop_rgb(0, *p.acc)
    g.add_color_stop_rgb(1, *shade(p.acc, 0.7))
    c.set_source(g)
    c.fill()
    circle(c, 0, py - 76, 15, NAVY)
    txt(c, p.text, 0, base_y + 42, 24, WHITE, "c", maxw=w)


@widget("weather_widget", 440, 270, "phone", "Widget cuaca: matahari berputar, awan melayang, ramalan tiga waktu.",
        text="Yogyakarta", items=["Pagi 26", "Siang 33", "Malam 27"], params={"temp": 31, "label": "Cerah berawan"},
        tags=("weather",))
def weather_widget(c, p, w, h):
    card(c, w, h, 32, mix(NAVY3, SKY, 0.25), NAVY2)
    sx, sy = -w / 2 + 84, -h / 2 + 90
    glow(c, sx, sy, 80, GOLD, 0.3)
    c.save()
    c.translate(sx, sy)
    c.rotate(p.t * 0.4)
    for i in range(10):
        c.rotate(math.pi / 5)
        fill_rr(c, 38, -3, 16, 6, 3, GOLD)
    c.restore()
    circle(c, sx, sy, 30, GOLD)
    cx = sx + 20 + 8 * math.sin(p.t * 0.8)
    for dx, dy, r in ((0, 0, 24), (26, -10, 30), (56, 4, 22)):
        circle(c, cx + dx, sy + 22 + dy, r, mix(WHITE, SKY, 0.15))
    fill_rr(c, cx - 22, sy + 24, 100, 24, 12, mix(WHITE, SKY, 0.15))
    txt(c, str(int(p.kw.get("temp", 31))), w / 2 - 80, -h / 2 + 76, 78, WHITE, "c")
    circle(c, w / 2 - 38, -h / 2 + 52, 6, WHITE)
    txt(c, p.text, w / 2 - 28, -h / 2 + 130, 22, WHITE, "r", maxw=200)
    txt(c, p.kw.get("label", ""), w / 2 - 28, -h / 2 + 156, 19, MUTED, "r", False, maxw=220)
    for i, it in enumerate(p.items[:3]):
        x = -w / 2 + 28 + i * ((w - 56) / 3)
        a = smooth(seg(p.raw, 0.2 + i * 0.12, 0.4 + i * 0.12))
        fill_rr(c, x, h / 2 - 76, (w - 56) / 3 - 10, 54, 16, NAVY, 0.55 * a)
        txt(c, item_text(it), x + ((w - 56) / 3 - 10) / 2, h / 2 - 49, 20, WHITE, "c", a=a, maxw=((w - 56) / 3 - 22))


@widget("exam_score_card", 440, 420, "school", "Kartu hasil ujian: cincin nilai terisi, angka naik, stempel lulus.",
        text="Hasil Ujian", items=[{"label": "Matematika", "score": 90}, {"label": "Bahasa", "score": 84},
                                  {"label": "IPA", "score": 82}], params={"score": 86}, tags=("school",))
def exam_score_card(c, p, w, h):
    card(c, w, h, 30)
    txt(c, p.text, -w / 2 + 28, -h / 2 + 36, 24, MUTED)
    sc = p.kw.get("score", 86)
    rcx, rcy, r = -w / 2 + 112, -h / 2 + 140, 70
    c.new_sub_path()
    c.arc(rcx, rcy, r, 0, 2 * math.pi)
    src(c, WHITE, 0.12)
    c.set_line_width(16)
    c.stroke()
    c.new_sub_path()
    c.arc(rcx, rcy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * sc / 100 * out_cubic(p.u))
    src(c, p.acc)
    c.set_line_width(16)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.stroke()
    txt(c, str(int(sc * out_cubic(p.u))), rcx, rcy, 54, WHITE, "c")
    k = out_back(seg(p.raw, 0.6, 0.8), 1.8)
    if k > 0:
        c.save()
        c.translate(w / 2 - 100, -h / 2 + 140)
        c.rotate(-0.2)
        c.scale(k, k)
        rr(c, -70, -28, 140, 56, 12)
        src(c, MINT)
        c.set_line_width(5)
        c.stroke()
        txt(c, "LULUS", 0, 0, 30, MINT, "c")
        c.restore()
    for i, it in enumerate(p.items[:4]):
        y = -h / 2 + 260 + i * 44
        a = smooth(seg(p.raw, 0.3 + i * 0.1, 0.5 + i * 0.1))
        txt(c, item_text(it, "label"), -w / 2 + 32, y, 22, WHITE, a=a, bold=False)
        v = it.get("score", 0) if isinstance(it, dict) else 0
        fill_rr(c, 20, y - 5, 130, 10, 5, WHITE, 0.12 * a)
        fill_rr(c, 20, y - 5, 130 * v / 100 * a, 10, 5, p.acc, a)
        txt(c, str(v), w / 2 - 28, y, 22, WHITE, "r", a=a)


@widget("job_application_status", 560, 300, "work", "Status lamaran kerja: melamar, wawancara, tawaran.",
        text="Lamaran - Staf Admin", items=["Melamar", "Wawancara", "Tawaran"], params={"step": 2}, tags=("work",))
def job_application_status(c, p, w, h):
    card(c, w, h, 32)
    txt(c, p.text, -w / 2 + 30, -h / 2 + 40, 26, WHITE, maxw=w - 60)
    n = min(len(p.items), 4)
    step = p.kw.get("step", 2)
    xs = [-w / 2 + 80 + i * ((w - 160) / max(1, n - 1)) for i in range(n)]
    for i in range(n - 1):
        fill_rr(c, xs[i], 0, xs[i + 1] - xs[i], 8, 4, WHITE, 0.15)
        f = seg(p.raw * (n + 0.5), i, i + 1) if i < step - 1 else 0
        fill_rr(c, xs[i], 0, max(0.1, (xs[i + 1] - xs[i]) * f), 8, 4, MINT)
    for i in range(n):
        k = out_back(seg(p.raw * (n + 0.5), i - 0.3, i + 0.2))
        done = i < step - 1 and k > 0.9
        cur = i == step - 1 and k > 0.9
        col = MINT if done else (p.acc if cur else MUTED)
        if cur:
            glow(c, xs[i], 4, 36 + 6 * math.sin(p.t * 4), p.acc, 0.35)
        circle(c, xs[i], 4, 22 * max(0.0, k), col, 1 if (done or cur) else 0.4)
        if done:
            check(c, xs[i], 5, 20, NAVY, 4)
        else:
            txt(c, str(i + 1), xs[i], 4, 20, NAVY if cur else WHITE, "c")
        txt(c, item_text(p.items[i]), xs[i], 62, 21, WHITE if i <= step - 1 else MUTED, "c", maxw=130)
    pill = "Dalam proses" if step < n else "Diterima"
    pw = tw(c, pill, 21) + 36
    fill_rr(c, -pw / 2, h / 2 - 64, pw, 40, 20, p.acc if step < n else MINT, 0.2)
    txt(c, pill, 0, h / 2 - 44, 21, p.acc if step < n else MINT, "c")


@widget("salary_slip_simple", 480, 470, "finance", "Slip gaji sederhana dengan batang komponen dan total diterima.",
        text="Slip Gaji", items=[{"label": "Gaji pokok", "value": 3800000}, {"label": "Tunjangan", "value": 900000},
                                 {"label": "Potongan", "value": -500000}], tags=("finance", "work"))
def salary_slip_simple(c, p, w, h):
    card(c, w, h, 30)
    txt(c, p.text, -w / 2 + 30, -h / 2 + 40, 28, WHITE)
    rows = [it for it in p.items if isinstance(it, dict)][:4]
    mx = max(abs(r["value"]) for r in rows) or 1
    total = sum(r["value"] for r in rows)
    for i, r in enumerate(rows):
        y = -h / 2 + 100 + i * 70
        k = out_cubic(seg(p.raw, 0.1 + i * 0.15, 0.4 + i * 0.15))
        col = ROSE if r["value"] < 0 else (MINT, SKY, GOLD)[i % 3]
        txt(c, r["label"], -w / 2 + 30, y, 21, MUTED, bold=False)
        txt(c, ("-" if r["value"] < 0 else "") + "Rp " + fmt_id(abs(r["value"]) * k), w / 2 - 30, y, 21, WHITE, "r")
        fill_rr(c, -w / 2 + 30, y + 16, w - 60, 12, 6, WHITE, 0.1)
        fill_rr(c, -w / 2 + 30, y + 16, max(6.0, (w - 60) * abs(r["value"]) / mx * k), 12, 6, col)
    y = h / 2 - 54
    for dx in range(0, int(w - 60), 14):
        fill_rr(c, -w / 2 + 30 + dx, y - 34, 7, 2, 1, WHITE, 0.25)
    txt(c, "Diterima", -w / 2 + 30, y, 22, MUTED)
    txt(c, "Rp " + fmt_id(total * out_cubic(p.u)), w / 2 - 30, y, 30, p.acc, "r", maxw=280)


@widget("budget_pie_chart", 500, 400, "finance", "Diagram lingkaran anggaran dengan irisan menyapu animasi.",
        text="Rp 3,5 jt", items=[{"label": "Makan", "value": 40}, {"label": "Kos", "value": 30},
                                 {"label": "Transport", "value": 15}, {"label": "Lain-lain", "value": 15}],
        tags=("finance", "chart"))
def budget_pie_chart(c, p, w, h):
    card(c, w, h, 32)
    items = [it for it in p.items if isinstance(it, dict)][:5]
    tot = sum(i["value"] for i in items) or 1
    cx, cy, r = -w / 2 + 130, 0, 100
    ang, sweep = -math.pi / 2, 2 * math.pi * out_cubic(p.u)
    used = 0.0
    for i, it in enumerate(items):
        span = 2 * math.pi * it["value"] / tot
        draw_span = clamp(sweep - used, 0, span)
        used += span
        if draw_span <= 0.001:
            ang += span
            continue
        col = it.get("color") or ACCENTS[i % 5]
        mid = ang + span / 2
        ox, oy = 4 * math.cos(mid), 4 * math.sin(mid)
        c.move_to(cx + ox, cy + oy)
        c.arc(cx + ox, cy + oy, r, ang, ang + draw_span)
        c.close_path()
        g = cairo.RadialGradient(cx, cy, 20, cx, cy, r)
        g.add_color_stop_rgb(0, *shade(col, 0.85))
        g.add_color_stop_rgb(1, *col)
        c.set_source(g)
        c.fill()
        ang += span
    circle(c, cx, cy, 52, NAVY2)
    txt(c, p.text, cx, cy, 20, WHITE, "c", maxw=80)
    for i, it in enumerate(items):
        y = -60 + i * 44 - (len(items) - 4) * 22
        a = smooth(seg(p.raw, 0.1 + i * 0.1, 0.3 + i * 0.1))
        col = it.get("color") or ACCENTS[i % 5]
        fill_rr(c, 20, y - 10, 20, 20, 6, col, a)
        txt(c, it["label"], 52, y, 21, WHITE, a=a, bold=False, maxw=110)
        txt(c, f"{int(it['value'] * 100 / tot)}%", w / 2 - 26, y, 21, MUTED, "r", a=a)


# ----------------------------------------------------------------- kinetic typography
@widget("caption_word_pop", 640, 230, "caption", "Teks narasi muncul kata demi kata dengan efek pop.",
        text="Gaji habis sebelum tanggal tua", params={"size": 54}, tags=("caption",))
def caption_word_pop(c, p, w, h):
    size = p.kw.get("size", 54)
    words = asc(p.text).split()
    n = max(1, len(words))
    lines, cur, cw = [], [], 0.0
    gap = size * 0.28
    for i, wd in enumerate(words):
        ww = tw(c, wd, size)
        if cur and cw + gap + ww > w:
            lines.append(cur)
            cur, cw = [], 0.0
        cur.append((i, wd, ww))
        cw += (gap if len(cur) > 1 else 0) + ww
    if cur:
        lines.append(cur)
    y = -(len(lines) - 1) * size * 0.62
    cur_i = min(n - 1, int(p.raw * (n + 0.5)))
    for ln in lines:
        total = sum(x[2] for x in ln) + gap * (len(ln) - 1)
        x = -total / 2
        for i, wd, ww in ln:
            k = seg(p.raw * (n + 0.5), i, i + 0.6)
            if k > 0:
                s = out_back(k, 1.8)
                c.save()
                c.translate(x + ww / 2, y)
                c.scale(s, s)
                txt(c, wd, 3, 5, size, (0, 0, 0), "c", a=0.35 * k)
                txt(c, wd, 0, 0, size, p.acc if i == cur_i else WHITE, "c", a=k)
                c.restore()
            x += ww + gap
        y += size * 1.25


@widget("caption_highlight_marker", 640, 150, "caption", "Teks dengan sapuan spidol di belakang kata kunci.",
        text="Capek tapi tetap jalan", params={"keyword": "tetap jalan", "size": 52}, tags=("caption",))
def caption_highlight_marker(c, p, w, h):
    size = p.kw.get("size", 52)
    full, key = asc(p.text), asc(p.kw.get("keyword", ""))
    i = full.find(key) if key else -1
    pre, post = (full[:i], full[i + len(key):]) if i >= 0 else (full, "")
    k = key if i >= 0 else ""
    wa, wk, wb = tw(c, pre, size), tw(c, k, size), tw(c, post, size)
    tot = wa + wk + wb
    sc = min(1.0, (w - 20) / tot) if tot else 1.0
    size *= sc
    wa, wk, wb = wa * sc, wk * sc, wb * sc
    x0 = -(wa + wk + wb) / 2
    a = smooth(seg(p.raw, 0, 0.12))
    swipe = out_cubic(seg(p.raw, 0.25, 0.65))
    if k:
        c.save()
        c.translate(x0 + wa + wk / 2, 0)
        c.rotate(-0.015)
        fill_rr(c, -wk / 2 - 12, -size * 0.55, (wk + 24) * swipe, size * 1.1, 12, p.acc, 0.95)
        c.restore()
    txt(c, pre, x0, 0, size, WHITE, a=a)
    txt(c, k, x0 + wa, 0, size, NAVY if swipe > 0.6 else WHITE, a=a)
    txt(c, post, x0 + wa + wk, 0, size, WHITE, a=a)


@widget("big_number_counter", 520, 270, "caption", "Angka besar yang menghitung, mis. 'Hari ke- 365'.",
        text="Hari ke-", params={"start": 1, "end": 365, "sub": "tanpa libur"}, tags=("number",))
def big_number_counter(c, p, w, h):
    txt(c, p.text, 0, -h / 2 + 30, 34, MUTED, "c")
    v = int(lerp(p.kw.get("start", 1), p.kw.get("end", 365), out_cubic(p.u)))
    pop = 1 + 0.04 * math.sin(math.pi * ((p.u * 20) % 1)) * (1 - p.u)
    c.save()
    c.translate(0, 10)
    c.scale(pop, pop)
    glow(c, 0, 0, 200, p.acc, 0.14)
    txt(c, "9" * 0 + str(v), 4, 5, 160, (0, 0, 0), "c", a=0.3, maxw=w)
    txt(c, str(v), 0, 0, 160, p.acc, "c", maxw=w)
    c.restore()
    fill_rr(c, -60, h / 2 - 54, 120 * smooth(seg(p.raw, 0.3, 0.6)), 5, 2.5, p.acc)
    txt(c, p.kw.get("sub", ""), 0, h / 2 - 22, 26, WHITE, "c", False, a=smooth(seg(p.raw, 0.4, 0.7)))


@widget("timestamp_card", 480, 200, "caption", "Kartu penanda waktu bergaya jam dengan titik dua berkedip.",
        text="23:49", items=["WIB", "Selasa, 14 Maret"], tags=("time",))
def timestamp_card(c, p, w, h):
    card(c, w, h, 36)
    ccx, ccy = -w / 2 + 52, -h / 2 + 42
    circle(c, ccx, ccy, 15, p.acc)
    stroke_poly(c, [(ccx, ccy - 8), (ccx, ccy), (ccx + 6, ccy + 4)], NAVY, 3)
    txt(c, item_text(p.items[1]) if len(p.items) > 1 else "", ccx + 28, ccy, 21, MUTED, bold=False, maxw=300)
    parts = asc(p.text).split(":")
    blink = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(p.t * 6))
    size = 100
    tot = tw(c, p.text, size)
    x = -tot / 2 - 20
    for i, part in enumerate(parts):
        x += txt(c, part, x, 22, size, WHITE)
        if i < len(parts) - 1:
            x += txt(c, ":", x, 18, size, p.acc, a=blink)
    txt(c, item_text(p.items[0]), w / 2 - 26, h / 2 - 34, 22, p.acc, "r")


@widget("chapter_title_card", 640, 300, "caption", "Kartu judul bab dengan nomor besar transparan dan garis tumbuh.",
        text="Kerja Keras dan Lelah", params={"label": "BAB", "number": "02"}, tags=("title",))
def chapter_title_card(c, p, w, h):
    a = smooth(seg(p.raw, 0, 0.12))
    txt(c, p.kw.get("number", "02"), w / 2 - 10, -h / 2 + 90, 200, p.acc, "r", a=0.16 * a)
    txt(c, p.kw.get("label", "BAB") + " " + p.kw.get("number", "02"), -w / 2 + 20, -h / 2 + 50, 28, p.acc, a=a)
    fill_rr(c, -w / 2 + 20, -h / 2 + 80, 200 * out_cubic(seg(p.raw, 0.1, 0.5)), 5, 2.5, p.acc)
    lines = wrap(c, p.text, 64, w - 40)[:3]
    for i, ln in enumerate(lines):
        k = out_cubic(seg(p.raw, 0.25 + i * 0.12, 0.6 + i * 0.12))
        txt(c, ln, -w / 2 + 20 + (1 - k) * 40, -h / 2 + 150 + i * 76, 64, WHITE, a=k, maxw=w - 40)


@widget("quote_card_glass", 620, 350, "caption", "Kartu kutipan kaca dengan tanda petik dan teks muncul bertahap.",
        text="Pelan-pelan saja, yang penting kita tidak berhenti.", items=["- Anonim"], tags=("quote",))
def quote_card_glass(c, p, w, h):
    card(c, w, h, 36, mix(NAVY3, p.acc, 0.12), NAVY)
    for dx in (0, 34):
        circle(c, -w / 2 + 52 + dx, -h / 2 + 56, 15, p.acc)
        c.new_sub_path()
        c.move_to(-w / 2 + 38 + dx, -h / 2 + 58)
        c.line_to(-w / 2 + 66 + dx, -h / 2 + 58)
        c.line_to(-w / 2 + 44 + dx, -h / 2 + 90)
        c.close_path()
        src(c, p.acc)
        c.fill()
    lines = wrap(c, p.text, 32, w - 80)[:5]
    for i, ln in enumerate(lines):
        k = smooth(seg(p.raw, 0.1 + i * 0.12, 0.35 + i * 0.12))
        txt(c, ln, -w / 2 + 40, -h / 2 + 130 + i * 44 + (1 - k) * 10, 32, WHITE, a=k, bold=False)
    txt(c, item_text(p.items[0]), w / 2 - 36, h / 2 - 36, 24, p.acc, "r", a=smooth(seg(p.raw, 0.6, 0.9)))


@widget("lower_third_name_role", 600, 130, "caption", "Strip nama dan peran di bagian bawah layar dengan sapuan masuk.",
        text="Pak Slamet", params={"role": "Penjual warung kopi"}, tags=("lower_third",))
def lower_third_name_role(c, p, w, h):
    k = out_cubic(seg(p.raw, 0, 0.3))
    x0 = -w / 2
    c.save()
    c.rectangle(x0 - 20, -h / 2 - 20, (w + 40) * k, h + 40)
    c.clip()
    card(c, w, h - 10, 22)
    fill_rr(c, x0 + 14, -h / 2 + 20, 8, h - 50, 4, p.acc)
    txt(c, p.text, x0 + 44, -14, 36, WHITE, maxw=w - 80)
    txt(c, p.kw.get("role", ""), x0 + 44, 24, 23, MUTED, bold=False, maxw=w - 80)
    c.restore()


@widget("stat_compare_bars", 560, 380, "chart", "Dua batang statistik tumbuh untuk membandingkan nilai.",
        text="Gaji naik, harga naik lebih cepat",
        items=[{"label": "Gaji", "value": 12, "suffix": "%"}, {"label": "Harga", "value": 31, "suffix": "%"}],
        tags=("chart", "compare"))
def stat_compare_bars(c, p, w, h):
    card(c, w, h, 32)
    txt(c, p.text, 0, -h / 2 + 40, 24, WHITE, "c", maxw=w - 50)
    rows = [it for it in p.items if isinstance(it, dict)][:3]
    mx = max(r["value"] for r in rows) or 1
    for i, r in enumerate(rows):
        y = -h / 2 + 120 + i * 90
        k = out_cubic(seg(p.raw, 0.1 + i * 0.2, 0.55 + i * 0.2))
        col = (p.acc, ROSE, SKY)[i % 3]
        txt(c, r["label"], -w / 2 + 30, y, 22, MUTED)
        fill_rr(c, -w / 2 + 30, y + 22, w - 60, 28, 14, WHITE, 0.1)
        fill_rr(c, -w / 2 + 30, y + 22, max(28.0, (w - 60) * r["value"] / mx * k), 28, 14, col)
        txt(c, f"{int(r['value'] * k)}{r.get('suffix', '')}", w / 2 - 30, y, 30, col, "r")
    if len(rows) >= 2 and rows[0]["value"]:
        ratio = rows[1]["value"] / rows[0]["value"]
        s = max(0.01, out_back(seg(p.raw, 0.6, 0.85)))
        c.save()
        c.translate(0, h / 2 - 42)
        c.scale(s, s)
        fill_rr(c, -70, -20, 140, 40, 20, ROSE, 0.2)
        txt(c, f"x{ratio:.1f}", 0, 0, 24, ROSE, "c")
        c.restore()


@widget("countdown_timer", 340, 340, "caption", "Hitung mundur melingkar dengan cincin menyusut dan denyut tiap detik.",
        params={"start": 10}, tags=("timer",))
def countdown_timer(c, p, w, h):
    st = int(p.kw.get("start", 10))
    v = st * (1 - p.raw)
    n = int(math.ceil(v)) if v > 0 else 0
    col = ROSE if n <= 3 else p.acc
    r = 130
    c.new_sub_path()
    c.arc(0, 0, r, 0, 2 * math.pi)
    src(c, WHITE, 0.12)
    c.set_line_width(18)
    c.stroke()
    c.new_sub_path()
    c.arc(0, 0, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (v / st))
    src(c, col)
    c.set_line_width(18)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.stroke()
    pulse = 1 + 0.12 * math.exp(-6 * (1 - (v % 1 if v % 1 else 1)))
    glow(c, 0, 0, 120, col, 0.14)
    c.save()
    c.scale(pulse, pulse)
    txt(c, str(n), 0, 0, 130, WHITE, "c")
    c.restore()


@widget("question_poll_card", 560, 470, "caption", "Kartu polling 2-4 pilihan dengan batang suara yang terisi.",
        text="Kamu pilih mana?", items=["Kerja kantoran", "Bisnis sendiri", "Kuliah lagi"],
        params={"votes": [48, 31, 21]}, tags=("poll",))
def question_poll_card(c, p, w, h):
    card(c, w, h, 32)
    lines = wrap(c, p.text, 30, w - 60)[:2]
    for i, ln in enumerate(lines):
        txt(c, ln, -w / 2 + 30, -h / 2 + 44 + i * 38, 30, WHITE)
    opts = [item_text(i) for i in p.items][:4]
    votes = list(p.kw.get("votes", [])) + [25] * 4
    lead = max(range(len(opts)), key=lambda i: votes[i]) if opts else 0
    top = -h / 2 + 44 + len(lines) * 38 + 24
    for i, o in enumerate(opts):
        y = top + i * 76
        k = out_cubic(seg(p.raw, 0.15 + i * 0.12, 0.6 + i * 0.12))
        col = p.acc if i == lead else SKY
        fill_rr(c, -w / 2 + 24, y, w - 48, 62, 18, NAVY3, 0.9)
        c.save()
        rr(c, -w / 2 + 24, y, w - 48, 62, 18)
        c.clip()
        fill_rr(c, -w / 2 + 24, y, (w - 48) * votes[i] / 100 * k, 62, 18, col, 0.85 if i == lead else 0.55)
        c.restore()
        txt(c, o, -w / 2 + 44, y + 31, 23, NAVY if i == lead and k > 0.6 else WHITE, maxw=300)
        txt(c, f"{int(votes[i] * k)}%", w / 2 - 44, y + 31, 24, NAVY if i == lead and k > 0.95 else WHITE, "r")


# ----------------------------------------------------------------- public API
def _resolve(name):
    return name if name in LIBRARY else "ui." + name.split("ui.", 1)[-1]


def spawn_ui(ctx, name, x, y, t, t0, duration, **kw):
    """Draw widget `name` (with or without 'ui.') only while t0 <= t <= t0+duration; progress from absolute time."""
    full = _resolve(name)
    if full not in LIBRARY or duration <= 0 or t < t0 or t > t0 + duration:
        return
    kw.pop("progress", None)
    kw.pop("t", None)
    LIBRARY[full]["fn"](ctx, x, y, t=t - t0, progress=(t - t0) / duration, **kw)


def draw(name, ctx, x, y, **kw):
    full = _resolve(name)
    return LIBRARY[full]["fn"](ctx, x, y, **kw)


def list_items():
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"],
             "anchor": v["anchor"]} for n, v in sorted(LIBRARY.items())]


def render_alpha(name, x=W / 2, y=H / 2, **kw):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    draw(name, ctx, x, y, **kw)
    surf.flush()
    buf = np.ndarray((H, W, 4), dtype=np.uint8, buffer=surf.get_data(), strides=(surf.get_stride(), 4, 1)).copy()
    return buf


def run_selftest():
    failures = []

    def strings(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, dict):
            for x in v.values():
                yield from strings(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                yield from strings(x)

    for name in sorted(LIBRARY):
        try:
            if any(not s.isascii() for s in strings(_DEFAULT_STRINGS[name])):
                failures.append(f"{name}: non-ascii default string")
            for prog in (0.05, 0.5, 0.95):
                for t in (0.0, 1.3):
                    a = render_alpha(name, progress=prog, t=t)[..., 3]
                    if not (a > 8).any():
                        failures.append(f"{name}: nothing drawn at progress={prog} t={t}")
                    if prog == 0.5:
                        ys, xs = np.nonzero(a > 12)
                        if ys.min() < SAFE_TOP - 4 or ys.max() > SAFE_BOTTOM + 4 or xs.min() < -1 or xs.max() > W:
                            failures.append(f"{name}: outside safe area y=[{ys.min()},{ys.max()}] x=[{xs.min()},{xs.max()}]")
            if not np.array_equal(render_alpha(name, progress=0.5, t=0.7), render_alpha(name, progress=0.5, t=0.7)):
                failures.append(f"{name}: not deterministic")
            for ey in (60, 1250):
                a = render_alpha(name, y=ey, progress=0.5, t=0.7)[..., 3]
                ys, xs = np.nonzero(a > 12)
                if ys.min() < SAFE_TOP - 4 or ys.max() > SAFE_BOTTOM + 4:
                    failures.append(f"{name}: clamp failed at y={ey}")
            if not sd.audit_component(name)["passed"]:
                failures.append(f"{name}: audit failed {sd.audit_component(name)}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    return {"ok": not failures, "count": len(LIBRARY), "failures": failures}


if __name__ == "__main__":
    res = run_selftest()
    print(res["ok"], res["count"], *res["failures"][:20], sep="\n")
