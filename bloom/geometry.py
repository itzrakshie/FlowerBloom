"""Procedural petals, sepals, stem, leaves, and the typography laid along their surfaces.

Every surface is a function S(u, v) -> xyz with u across (-1..1) and v from base to tip.
A phrase is a thin rectangle in (u, v) space, so it bends exactly with the surface.
"""
import numpy as np

SEG = 9  # segments per phrase strip

def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def petal(az, L, W, base, tip, lift, seed, twist, scale):
    vv = np.linspace(0, 1, 128)
    phi = np.radians(base + (tip - base) * vv ** 1.25)
    r = np.concatenate([[0], np.cumsum(np.sin((phi[1:] + phi[:-1]) / 2))]) * L / 127 + 0.07
    y = np.concatenate([[0], np.cumsum(np.cos((phi[1:] + phi[:-1]) / 2))]) * L / 127 + lift
    def width(v):
        tipround = np.sqrt(np.clip(1 - np.clip((v - 0.52) / 0.48, 0, 1) ** 2.2, 0, 1))
        return W * (0.10 + 0.90 * np.clip(v, 0, 1) ** 0.72) * np.maximum(tipround, 0.04)
    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        w = width(v)
        vn = v * (1 - 0.05 * np.abs(u) ** 2.5 * v ** 4)          # soft notch at the tip
        rr, yy = np.interp(vn, vv, r), np.interp(vn, vv, y)
        rho = rr + 0.42
        th = az + u * w / rho * 1.04 + twist * v
        ruffle = (np.sin(u * 6.0 + seed) * 0.045 + np.sin(u * 11 + seed * 2.3) * 0.008) * v ** 4
        curl = 0.07 * u ** 2 * smooth(0.45, 1.0, v) * (1 if base > 70 else -0.15)
        rad = rho - 0.42 + ruffle + curl
        x = np.cos(th) * (rho) - np.cos(az + twist * v) * 0.42 + np.cos(th) * (ruffle + curl)
        z = np.sin(th) * (rho) - np.sin(az + twist * v) * 0.42 + np.sin(th) * (ruffle + curl)
        h = yy - 0.05 * np.abs(u) ** 4 * v + 0.04 * np.sin(u * 5 + seed * 1.7) * v ** 3
        return np.stack([x, h, z], -1) * scale
    return S, width

def leaf(root, az, L, W, rise):
    d = np.array([np.cos(az), 0, np.sin(az)]); side = np.array([-d[2], 0, d[0]]); up = np.array([0, 1.0, 0])
    def width(v):
        v = np.clip(v, 0, 1)
        return W * np.maximum(np.sin(np.pi * v ** 0.75), 0) ** 0.9 + 0.015
    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        w = width(v)
        axis = root + d * (v * L)[..., None] + up * (rise * L * np.sin(v * np.pi * 0.72))[..., None]
        fold = (np.abs(u) * w * 0.42 + np.sin(v * 17 + u * 2) * 0.018 * np.abs(u))[..., None]
        return axis + side * (u * w)[..., None] + up * fold
    return S, width

def stem_point(v, length):
    """v = 0 at the flower, 1 at the bottom."""
    v = np.asarray(v, float)
    return np.stack([0.34 * np.sin(v * 2.4) * v, 0.03 - v * length, 0.16 * np.sin(v * 3.3) * v], -1)

def stem(length):
    def S(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        th = u * np.pi
        rad = 0.085 + 0.02 * v + 0.13 * np.exp(-v * 28)
        off = np.stack([np.cos(th) * rad, np.zeros_like(th), np.sin(th) * rad], -1)
        return stem_point(v, length) + off
    return S

def normals(S, u, v, e=1e-3):
    du = S(u + e, v) - S(u - e, v)
    dv = S(u, np.clip(v + e, 0, 1)) - S(u, np.clip(v - e, 0, 1))
    return unit(np.cross(du, dv))

class Builder:
    def __init__(self, cfg, rects):
        self.cfg, self.rects = cfg, rects
        self.rng = np.random.default_rng(cfg["seed"])
        self.text, self.mesh, self.meshidx, self.nmesh = [], [], [], 0
        self.order = self.rng.permutation(len(rects)); self.k = 0
        self.count = 0

    def phrase_id(self):
        i = self.order[self.k % len(self.order)]; self.k += 1
        if self.k % len(self.order) == 0:
            self.order = self.rng.permutation(len(self.rects))
        return i

    # ---- solid surface behind the words -------------------------------
    def surface(self, S, color_fn, reveal_fn, kind, nu=36, nv=44):
        u, v = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(0.0, 1.0, nv))
        p, n = S(u, v), normals(S, u, v)
        data = np.concatenate([p, n, color_fn(u, v), np.stack([u, v], -1),
                               reveal_fn(u, v)[..., None], np.full(u.shape + (1,), kind)], -1)
        idx = np.arange(nu * nv).reshape(nv, nu) + self.nmesh
        a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
        self.meshidx.append(np.stack([a, b, c, a, c, d], -1).reshape(-1))
        self.mesh.append(data.reshape(-1, 13)); self.nmesh += nu * nv

    # ---- one phrase ---------------------------------------------------
    def phrase(self, S, pid, uc, du, v0, v1, side, color, delay, dur, kind, gap=0.006):
        u0, t0, u1, t1, asp = self.rects[pid]
        x = np.linspace(0, 1, SEG + 1)
        v = v0 + (v1 - v0) * x
        uu = np.stack([uc + side * du * np.ones_like(x), uc - side * du * np.ones_like(x)])  # bottom, top
        vv = np.stack([v, v])
        n = normals(S, uu, vv) * side
        p = S(uu, vv) + n * gap
        ctr = p[:, SEG // 2].mean(0)
        length = np.linalg.norm(np.diff(p.mean(0), axis=0), axis=1).sum()
        height = length / asp
        local = np.stack([np.stack([(x - 0.5) * length, np.full_like(x, -height / 2)], -1),
                          np.stack([(x - 0.5) * length, np.full_like(x, height / 2)], -1)])
        uv = np.stack([np.stack([u0 + (u1 - u0) * x, np.full_like(x, t1)], -1),
                       np.stack([u0 + (u1 - u0) * x, np.full_like(x, t0)], -1)])
        const = np.concatenate([ctr, color, [delay, dur, self.rng.random(), kind]])
        self.text.append(np.concatenate([p, n, local, uv, np.broadcast_to(const, (2, SEG + 1, 10))], -1).astype("f4"))
        self.count += 1

    def cover(self, S, width, L, h, color_fn, delay_fn, dur, kind, sides=(1, -1)):
        """Fill a surface with columns of phrases flowing from base to tip."""
        vs = np.linspace(0, 1, 80)
        mid = S(np.zeros_like(vs), vs)
        arc = np.linalg.norm(np.diff(mid, axis=0), axis=1).sum()
        wmax = width(vs).max()
        ncol = max(3, int(round(2 * wmax / (h * 1.12))))
        du = 0.86 / ncol
        for side in sides:
            for c in range(ncol):
                uc = -1 + (2 * c + 1) / ncol
                v = 0.015 + self.rng.random() * 0.03
                while v < 0.975:
                    pid = self.phrase_id()
                    asp = self.rects[pid][4]
                    hv = 2 * du * float(width(v + 0.04))
                    dv = asp * hv / max(arc, 1e-3)
                    if v + dv > 0.995:
                        dv = 0.995 - v
                        if dv < 0.035:
                            break
                    vm = v + dv / 2
                    col = color_fn(np.array(uc), np.array(vm)) * self.rng.uniform(0.86, 1.16)
                    self.phrase(S, pid, uc, du, v, v + dv, side, col, delay_fn(vm), dur, kind)
                    v += dv + 0.012

def build(cfg, rects):
    b = Builder(cfg, rects); C = {k: np.array(v) for k, v in cfg["colors"].items()}
    F, T = cfg["flower"], cfg["text"]; rng = b.rng
    h = T["height"] / np.sqrt(cfg["q"]["density"]); scale = F["scale"]
    nl = len(F["layers"])

    def petal_color(layer):
        def f(u, v):
            u, v = np.broadcast_arrays(u, v)
            a = C["petal_base"] + (C["petal_mid"] - C["petal_base"]) * smooth(0.04, 0.50, v)[..., None]
            a = a + (C["petal_tip"] - a) * (smooth(0.55, 1.0, v) * 0.85 + smooth(0.72, 1.0, np.abs(u)) * 0.4).clip(0, 1)[..., None]
            return a * (0.82 + 0.06 * layer)
        return f

    for li, P in enumerate(F["layers"]):
        for k in range(P["petals"]):
            az = 2 * np.pi * k / P["petals"] + li * 0.83 + rng.uniform(-0.09, 0.09)
            S, width = petal(az, P["length"] * rng.uniform(0.95, 1.05), P["width"] * rng.uniform(0.95, 1.05),
                             P["base"] + rng.uniform(-4, 4), P["tip"] + rng.uniform(-7, 7), P["lift"],
                             rng.uniform(0, 6.3), rng.uniform(-0.12, 0.12), scale)
            col = petal_color(li)
            start = 3.0 + li * 1.35 + k * 0.07           # inner layers form first
            under = lambda u, v, col=col: col(u, v) * T["underlay"] * (1 + 0.16 * np.cos(u * 23)[..., None] * (1 - v)[..., None]) \
                + col(u, v) * (smooth(0.86, 1.0, np.abs(u)) * 0.10 + smooth(0.88, 1.0, v) * 0.10)[..., None]
            b.surface(S, under, lambda u, v, s=start: s + 1.5 + v * 0.8, 0)
            b.cover(S, width, P["length"], h, col, lambda v, s=start: s + v * 0.7 + rng.random() * 0.6, 2.1, 0)

    # sepals
    for k in range(5):
        S, width = petal(2 * np.pi * k / 5 + 0.3, 1.35, 0.20, 118, 138, -0.02, k, 0.1, scale)
        col = lambda u, v: np.broadcast_to(C["leaf"] * 0.75, np.broadcast(u, v).shape + (3,))
        b.surface(S, lambda u, v: col(u, v) * T["underlay"], lambda u, v: 11.0 + v, 1, 14, 30)
        b.cover(S, width, 1.35, h, col, lambda v: 10.6 + v, 0.9, 1)

    # stem: grows from the ground up
    length = F["stem_length"]; st = stem(length)
    green = lambda u, v: np.broadcast_to(C["stem"], np.broadcast(u, v).shape + (3,))
    b.surface(st, lambda u, v: green(u, v) * T["underlay"], lambda u, v: 10.0 + (1 - v) * 2.0 + 0.35, 1, 24, 90)
    for c in range(9):
        uc = -1 + (2 * c + 1) / 9
        v = rng.random() * 0.04
        while v < 0.97:
            pid = b.phrase_id(); dv = min(b.rects[pid][4] * h * 0.95 / length, 0.99 - v)
            col = C["stem"] * rng.uniform(0.8, 1.35)
            radial = np.array([np.cos(uc * np.pi), 0, np.sin(uc * np.pi)])
            side = 1 if normals(st, np.array(uc), np.array(v + 0.01)) @ radial > 0 else -1
            b.phrase(st, pid, uc, 0.086, v, v + dv, side, col, 9.8 + (1 - v) * 2.0, 0.8, 1)
            v += dv + 0.008

    # leaves
    for i, (vv, az, L, W, rise) in enumerate([(0.46, 0.45, 1.9, 0.52, 0.28), (0.66, 3.5, 1.65, 0.46, 0.34), (0.30, 2.2, 0.95, 0.27, 0.40)]):
        S, width = leaf(stem_point(vv, length), az, L, W, rise)
        col = lambda u, v: C["leaf"] * (0.72 + 0.45 * np.exp(-(np.asarray(u) * 7) ** 2) + 0.2 * smooth(0.8, 1, np.abs(u)))[..., None]
        start = 11.3 + i * 0.35
        b.surface(S, lambda u, v: col(u, v) * T["underlay"], lambda u, v, s=start: s + v * 0.9 + 0.3, 2, 24, 40)
        b.cover(S, width, L, h, col, lambda v, s=start: s + v * 0.9, 0.8, 2)

    # golden heart: tiny words on short filaments
    for i in range(150):
        r, a = 0.30 * np.sqrt(rng.random()), rng.uniform(0, 6.3)
        top = np.array([r * np.cos(a), 0.66 + rng.uniform(-0.1, 0.24), r * np.sin(a)]) * scale
        base = top * [0.35, 0.3, 0.35]
        def S(u, v, top=top, base=base, a=a):
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
            side = np.array([-np.sin(a), 0, np.cos(a)])
            return base + (top - base) * v[..., None] + side * (u * 0.014)[..., None]
        for side in (1, -1):
            b.phrase(S, b.phrase_id(), 0.0, 1.0, 0.45, 1.0, side, C["heart"] * rng.uniform(0.7, 1.15), 6.0 + rng.random() * 2, 1.6, 0, 0.001)

    text = np.stack(b.text)                              # (phrases, 2, SEG+1, 20)
    quad = []
    for i in range(SEG):                                  # bottom row then top row, CCW
        a, c = i, SEG + 1 + i
        quad += [a, a + 1, c + 1, a, c + 1, c]
    quad = np.array(quad)
    tidx = (quad[None] + np.arange(len(text))[:, None] * 2 * (SEG + 1)).astype("i4").ravel()
    return dict(text=text.reshape(-1, 20), tidx=tidx,
                mesh=np.concatenate(b.mesh).astype("f4"), midx=np.concatenate(b.meshidx).astype("i4"), phrases=b.count)
