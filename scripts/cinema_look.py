#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""v16.3 look layer: parallax camera, cel shading for the 3/4 rig, bloom/grade, transitions."""
import math
import cairo, cv2
import numpy as np

W, H = 720, 1280
SC_X, SC_Y = 360.0, 660.0


def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = clamp01(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def mix(a, b, u):
    return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))


class Camera:
    """setups: [[t0, zoom0, fx0, fy0, zoom1, fx1, fy1], ...]. Each new t0 is a hard cut; inside it eases."""

    def __init__(self, setups, dur, t, shake=0.0):
        i = max(k for k, s in enumerate(setups) if k == 0 or t >= s[0])
        t0, z0, x0, y0, z1, x1, y1 = setups[i]
        t_end = setups[i + 1][0] if i + 1 < len(setups) else dur
        u = (t - t0) / max(0.1, t_end - t0)
        u = 0.5 * clamp01(u) + 0.5 * smooth(u)
        self.z = z0 + (z1 - z0) * u
        self.fx = x0 + (x1 - x0) * u + math.sin(t * 0.9) * 2.5 + math.sin(t * 47) * shake
        self.fy = y0 + (y1 - y0) * u + math.sin(t * 1.3) * 3.0 + math.cos(t * 39) * shake

    def params(self, p):
        z = max(0.6, 1 + (self.z - 1) * p)
        return z, SC_X + (self.fx - SC_X) * p, SC_Y + (self.fy - SC_Y) * p

    def apply(self, ctx, p=1.0):
        z, fx, fy = self.params(p)
        ctx.translate(SC_X, SC_Y)
        ctx.scale(z, z)
        ctx.translate(-fx, -fy)

    def to_screen(self, x, y, p=1.0):
        z, fx, fy = self.params(p)
        return SC_X + (x - fx) * z, SC_Y + (y - fy) * z


def new_surface():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    return s, cairo.Context(s)


def _arr(surf):
    surf.flush()
    return np.ndarray((H, W, 4), np.uint8, buffer=surf.get_data())


def _shift(a, dx, dy):
    m = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(a, m, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)


def composite_lit(base_surf, actor_surf, key, shadow, light_dir, zoom, rim=0.80, shade=0.42, glow=0.12):
    """Cel-shade the actor from its own silhouette (core shadow + rim light + halo), then composite."""
    src = _arr(actor_surf)
    ys, xs = np.nonzero(src[:, :, 3])
    if len(ys) == 0:
        return
    pad = 60
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    x0, x1 = max(0, xs.min() - pad), min(W, xs.max() + pad)
    roi = src[y0:y1, x0:x1].astype(np.float32) / 255.0
    col, a = roi[:, :, :3].copy(), roi[:, :, 3]
    solid = np.clip((a - 0.6) / 0.35, 0, 1)  # excludes the soft ground shadow
    k = min(zoom, 3.0)
    d = -1.0 if light_dir < 0 else 1.0
    # core shadow on the side facing away from the light
    sh = solid * (1 - _shift(solid, d * 11 * k, 6 * k))
    sh = cv2.GaussianBlur(sh, (0, 0), 0.8) * solid
    sh_bgr = np.float32(shadow[::-1])
    col = col * (1 - sh[:, :, None] * shade) + sh_bgr * (sh * shade)[:, :, None] * a[:, :, None]
    # crisp rim light on the lit side
    rm = solid * (1 - _shift(solid, -d * 3.6 * k, 3.0 * k))
    rm = cv2.GaussianBlur(rm, (0, 0), 0.7) * solid
    key_bgr = np.float32(key[::-1])
    col = col * (1 - rm[:, :, None] * rim) + key_bgr * (rm * rim)[:, :, None]
    dst = _arr(base_surf)
    reg = dst[y0:y1, x0:x1, :3].astype(np.float32) / 255.0
    if glow > 0:
        small = cv2.resize(solid, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 3.0 * k)
        halo = cv2.resize(small, (x1 - x0, y1 - y0))
        reg = reg + key_bgr * (halo * glow * (1 - solid))[:, :, None]
    reg = col + reg * (1 - a[:, :, None])
    dst[y0:y1, x0:x1, :3] = np.clip(reg * 255, 0, 255).astype(np.uint8)
    base_surf.mark_dirty()


_VIG = None


def post_grade(surf):
    """Selective bloom + soft vignette. No grain. Returns RGB."""
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - SC_X) / 520) ** 2 + ((yy - H / 2) / 860) ** 2)
        _VIG = (1 - 0.30 * np.clip(r - 0.45, 0, 1))[:, :, None].astype(np.float32)
    bgr = _arr(surf)[:, :, :3].astype(np.float32)
    small = cv2.resize(bgr, (180, 320), interpolation=cv2.INTER_AREA)
    lum = small.max(axis=2, keepdims=True)
    bright = small * np.clip((lum - 195) / 60, 0, 1)
    bloom = cv2.GaussianBlur(bright, (0, 0), 3.0) * 0.55 + cv2.GaussianBlur(bright, (0, 0), 11.0) * 0.45
    out = bgr + cv2.resize(bloom, (W, H)) * 0.34
    out = np.clip(out * _VIG, 0, 255).astype(np.uint8)
    return out[:, :, ::-1].copy()


def zoom_frame(img, cx, cy, z):
    m = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
    return cv2.warpAffine(img, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def tr_zoom_through(a, b, u, pa, pb):
    """Dive into a point of A, B settles out of it."""
    e = ease_io(u)
    A = zoom_frame(a, pa[0], pa[1], 1 + 5.0 * e * e)
    B = zoom_frame(b, pb[0], pb[1], 1 + 0.5 * (1 - e))
    k = smooth((u - 0.35) / 0.4)
    return cv2.addWeighted(A, 1 - k, B, k, 0)


def tr_iris(a, b, u, pa, color):
    """B grows from a point in A inside two flat colour rings."""
    r = ease_io(u) * 1650
    rgb = tuple(int(c * 255) for c in color)
    out = a.copy()
    c = (int(pa[0]), int(pa[1]))
    if r > 1:
        cv2.circle(out, c, int(r + 70), tuple(int(v * 0.55) for v in rgb), -1, cv2.LINE_AA)
        cv2.circle(out, c, int(r + 34), rgb, -1, cv2.LINE_AA)
        mask = np.zeros((H, W), np.uint8)
        cv2.circle(mask, c, int(r), 255, -1, cv2.LINE_AA)
        m = (mask.astype(np.float32) / 255)[:, :, None]
        out = (out * (1 - m) + b * m).astype(np.uint8)
    return out
