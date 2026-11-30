"""Batch20_L1_Kit: tileable texture sets of the L1 surface slots for Unity (albedo, normal, mask).

The review node graphs (drylib.materials, the zones' own) run on object or world coordinates with non-periodic noise,
Cycles AO and the `Weather` vertex colour, so a Cycles bake of them never tiles. This script draws the same recipes
(colours, unit sizes, per-unit tone ramps, soot, moss, joints; ART_BIBLE 3.2, rounds 7 to 9 of the kit) again with
periodic noise and periodic cell patterns in numpy, in metres, so every set tiles exactly in both axes (the windowed
facades in U only). Nothing is downloaded; no scans.

Per set (Art/Export/Batch20_L1_Kit/Textures):
  T_L1_<Slot>_Albedo.png  sRGB RGB
  T_L1_<Slot>_Normal.png  tangent space, OpenGL (Y+, Unity), RGB
  T_L1_<Slot>_Mask.png    linear RGBA: R metallic, G ambient occlusion, B wetness (ground: standing water in low spots;
                          walls and roofs: porosity, where rain darkens first), A smoothness (dry)
Plus T_L1_Weather_Grime_Albedo (linear multiply map) and T_L1_Weather_Moss_{Albedo,Normal,Mask}, and manifest.json.

Run (background only, about 2 minutes for every set, CPU only):
  blender --background --factory-startup --python Art/Blender/Batch20_L1_Kit/bake_textures.py -- [--only A,B]
  ... -- --proof N [--only A,B] [--no-maps]   review renders to Builds/art-review/Batch20_L1_Kit/bake_round<N>/
"""

import argparse
import json
import math
import os
import struct
import sys
import time
import zlib

import numpy as np

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "blender"))
OUT = os.path.join(REPO, "Art", "Export", "Batch20_L1_Kit", "Textures")
REVIEW = os.path.join(REPO, "Builds", "art-review", "Batch20_L1_Kit")
CONCEPT = os.path.join(REPO, "docs", "reference", "tutorial-surroundings", "concept_01.png")
SHEET = os.path.join(os.path.dirname(REPO), "..", "dry-run", "Builds", "l1-ref", "show", "kit_textures_sheet.jpg")

F = np.float32


# ---------------------------------------------------------------- colour
def hexl(h):
    """sRGB hex -> linear RGB."""
    h = h.lstrip("#")
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=F)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(F)


def to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def srgb_hex(lin):
    s = to_srgb(np.asarray(lin, dtype=np.float64))
    return "#" + "".join(f"{int(round(v * 255)):02X}" for v in s)


def luma(lin):
    s = to_srgb(np.asarray(lin, dtype=np.float64)) * 255
    return float(0.2126 * s[0] + 0.7152 * s[1] + 0.0722 * s[2])


def mix(a, b, t):
    """Mix colour images or colours a -> b by t (H, W)."""
    t = np.clip(t, 0, 1)[..., None] if np.ndim(t) == 2 else np.clip(t, 0, 1)
    return a + (b - a) * t


def ramp(t, stops):
    """Colour ramp: t (H, W) in 0..1, stops [(pos, lin rgb)]."""
    pos = np.array([p for p, _ in stops], dtype=F)
    cols = np.stack([c for _, c in stops]).astype(F)
    out = np.empty(t.shape + (3,), dtype=F)
    for ch in range(3):
        out[..., ch] = np.interp(t, pos, cols[:, ch])
    return out


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return (t * t * (3 - 2 * t)).astype(F)


# ---------------------------------------------------------------- canvas and periodic noise
class Canvas:
    """A square tile of tw metres at px pixels; row 0 is the bottom (v = 0), rows go up."""

    def __init__(self, px, tw, seed):
        self.W = self.H = px
        self.tw = tw
        self.ppm = px / tw
        self.x = ((np.arange(px) + 0.5) / px * tw).astype(F)
        self.y = self.x.copy()
        self.seed = seed

    def full(self, v=0.0):
        return np.full((self.H, self.W), v, dtype=F)

    def s(self, k):
        return self.seed * 1000 + k


def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def vnoise(c, nx, ny, seed):
    lat = np.random.default_rng(seed).random((ny, nx)).astype(F)
    gx = (np.arange(c.W) + 0.5) / c.W * nx
    gy = (np.arange(c.H) + 0.5) / c.H * ny
    x0 = np.floor(gx).astype(int)
    y0 = np.floor(gy).astype(int)
    sx = _fade(gx - x0).astype(F)[None, :]
    sy = _fade(gy - y0).astype(F)[:, None]
    x0 %= nx
    y0 %= ny
    x1 = (x0 + 1) % nx
    y1 = (y0 + 1) % ny
    a = lat[np.ix_(y0, x0)]
    b = lat[np.ix_(y0, x1)]
    d = lat[np.ix_(y1, x0)]
    e = lat[np.ix_(y1, x1)]
    top = a + (b - a) * sx
    bot = d + (e - d) * sx
    return top + (bot - top) * sy


def nz(c, sx, seed, sy=None, octaves=4, gain=0.5):
    """Periodic fBm with features of about sx by sy metres; normalised so the 5th..95th percentile spans 0..1."""
    sy = sx if sy is None else sy
    acc = c.full()
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        nx = max(1, int(round(c.tw / sx)) * 2 ** o)
        ny = max(1, int(round(c.tw / sy)) * 2 ** o)
        if nx > c.W or ny > c.H:
            break
        acc += vnoise(c, nx, ny, seed * 31 + o) * amp
        tot += amp
        amp *= gain
    acc /= tot
    lo, hi = np.percentile(acc[::4, ::4], [5, 95])
    return ((acc - lo) / max(1e-6, hi - lo)).astype(F)


def blur(a, sigma_px):
    """Periodic gaussian blur (FFT)."""
    H, W = a.shape
    fy = np.fft.fftfreq(H)[:, None]
    fx = np.fft.rfftfreq(W)[None, :]
    g = np.exp(-2 * (np.pi * sigma_px) ** 2 * (fx ** 2 + fy ** 2))
    return np.fft.irfft2(np.fft.rfft2(a) * g, s=a.shape).astype(F)


def worley(c, size, seed, jitter=0.9):
    """Periodic cellular noise, cells about `size` metres: (F1, F2 in cell units, cell random 0..1 x 3)."""
    n = max(2, int(round(c.tw / size)))
    rng = np.random.default_rng(seed)
    pts = rng.random((n, n, 2)) * jitter + (1 - jitter) / 2
    rnd = rng.random((n, n, 3)).astype(F)
    gx = ((np.arange(c.W) + 0.5) / c.W * n)[None, :].repeat(c.H, 0)
    gy = ((np.arange(c.H) + 0.5) / c.H * n)[:, None].repeat(c.W, 1)
    ix = np.floor(gx).astype(int)
    iy = np.floor(gy).astype(int)
    f1 = np.full(gx.shape, 9.0)
    f2 = np.full(gx.shape, 9.0)
    idx = np.zeros(gx.shape + (2,), dtype=int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx = (ix + dx) % n
            cy = (iy + dy) % n
            p = pts[cy, cx]
            d = np.hypot(gx - (ix + dx + p[..., 0]), gy - (iy + dy + p[..., 1]))
            closer = d < f1
            f2 = np.where(closer, f1, np.minimum(f2, d))
            f1 = np.where(closer, d, f1)
            idx[..., 0] = np.where(closer, cy, idx[..., 0])
            idx[..., 1] = np.where(closer, cx, idx[..., 1])
    return f1.astype(F), f2.astype(F), rnd[idx[..., 0], idx[..., 1]]


def courses(c, rows, seed, lengths=None, fixed=None, offsets=None):
    """Coursed units that tile: rows = course heights (m, bottom first, summing to the tile), block lengths random in
    `lengths` (lo, hi) fitted to the tile per course, or `fixed`; `offsets` per course (m) or random.
    Returns dict of (H, W) arrays: dx, dy (m to the nearest vertical / horizontal joint), fx, fy (0..1 in the unit),
    L (unit length), row (course index), rnd (H, W, 4) per-unit random numbers."""
    rng = np.random.default_rng(seed)
    out = {k: c.full() for k in ("dx", "dy", "fx", "fy", "L", "row")}
    out["rnd"] = np.zeros((c.H, c.W, 4), dtype=F)
    edges = np.concatenate([[0.0], np.cumsum(rows)])
    edges *= c.tw / edges[-1]
    for i in range(len(rows)):
        y0, y1 = edges[i], edges[i + 1]
        sel = (c.y >= y0) & (c.y < y1)
        if fixed:
            n = max(1, int(round(c.tw / fixed)))
            ls = np.full(n, c.tw / n)
        else:
            ls = []
            while sum(ls) < c.tw - lengths[0] * 0.5:
                ls.append(rng.uniform(*lengths))
            ls = np.array(ls) * (c.tw / sum(ls))
        off = offsets[i] if offsets is not None else rng.random() * c.tw
        cum = np.concatenate([[0.0], np.cumsum(ls)])
        xs = (c.x - off) % c.tw
        k = np.clip(np.searchsorted(cum, xs, side="right") - 1, 0, len(ls) - 1)
        left, right = cum[k], cum[k + 1]
        r = rng.random((len(ls), 4)).astype(F)
        yy = c.y[sel]
        out["dx"][sel, :] = np.minimum(xs - left, right - xs)[None, :]
        out["fx"][sel, :] = ((xs - left) / (right - left))[None, :]
        out["L"][sel, :] = (right - left)[None, :]
        out["dy"][sel, :] = np.minimum(yy - y0, y1 - yy)[:, None]
        out["fy"][sel, :] = ((yy - y0) / (y1 - y0))[:, None]
        out["row"][sel, :] = i
        out["rnd"][sel, :, :] = r[k][None, :, :]
    out["d"] = np.minimum(out["dx"], out["dy"])
    return out


def row_rand(c, cs, seed):
    """One random number per course."""
    r = np.random.default_rng(seed).random(int(cs["row"].max()) + 1).astype(F)
    return r[cs["row"].astype(int)]


# ---------------------------------------------------------------- derived maps
def normal_map(c, h, strength=1.0):
    px = c.tw / c.W
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
    n = np.stack([-dx * strength, -dy * strength, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def cavity_ao(c, h, radius_m, depth_m, strength=0.8, floor=0.25):
    cav = blur(h, max(1.0, radius_m * c.ppm)) - h
    return np.clip(1.0 - strength * np.clip(cav / depth_m, 0, 1), floor, 1.0).astype(F)


# ---------------------------------------------------------------- PNG writer (straight alpha, exact bytes)
def write_png(path, arr):
    """arr uint8 (H, W, C), row 0 = bottom. Adaptive per-row filters (sub, up, paeth), zlib 9."""
    a = np.ascontiguousarray(arr[::-1])
    h, w, ch = a.shape
    raw = a.reshape(h, w * ch).astype(np.int16)
    left = np.zeros_like(raw)
    left[:, ch:] = raw[:, :-ch]
    up = np.zeros_like(raw)
    up[1:] = raw[:-1]
    ul = np.zeros_like(raw)
    ul[1:, ch:] = raw[:-1, :-ch]
    p = left + up - ul
    pa, pb, pc = np.abs(p - left), np.abs(p - up), np.abs(p - ul)
    pred = np.where((pa <= pb) & (pa <= pc), left, np.where(pb <= pc, up, ul))
    cands = [(raw % 256), ((raw - left) % 256), ((raw - up) % 256), ((raw - ((left + up) // 2)) % 256),
             ((raw - pred) % 256)]
    cost = np.stack([np.abs(((x + 128) % 256) - 128).sum(1) for x in cands])
    best = cost.argmin(0)
    rows = np.stack(cands)[best, np.arange(h)].astype(np.uint8)
    data = np.concatenate([best.astype(np.uint8)[:, None], rows], 1).tobytes()

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    ctype = {3: 2, 4: 6, 1: 0}[ch]
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ctype, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(data, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def q8(x):
    return np.clip(np.round(np.asarray(x) * 255.0), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- shared weathering layers
def soot_layer(c, k, width=0.3, length=2.0, blotch=1.2):
    """Vertical run-off streaks plus broad blotches, 0..1."""
    st = sstep(0.55, 0.95, nz(c, width, c.s(k), sy=length, octaves=4))
    st *= sstep(0.3, 0.8, nz(c, blotch, c.s(k + 2), octaves=3))
    bl = sstep(0.35, 1.0, nz(c, blotch, c.s(k + 1), octaves=4))
    return np.clip(st * 0.6 + bl * 0.35, 0, 1)


def speckle(c, size, k):
    return nz(c, size, c.s(k), octaves=2)


# ---------------------------------------------------------------- recipes: each returns alb (lin), h (m), sm, wet, ao
def r_brick(c, p):
    base = hexl(p["albedo"])
    cs = courses(c, [0.075] * int(round(c.tw / 0.075)), c.s(1), fixed=0.225,
                 offsets=[(i % 2) * 0.1125 for i in range(int(round(c.tw / 0.075)))])
    t = cs["rnd"][..., 0]
    col = ramp(t, [(0.0, hexl("#4A3B34")), (0.12, base * 0.80), (0.45, base), (0.72, hexl("#7E5444")),
                   (0.88, hexl("#8A6050")), (1.0, hexl("#6E655F"))])
    hue = cs["rnd"][..., 1]
    col = mix(col, col * np.array([1.10, 0.94, 0.86], F), sstep(0.88, 1.0, hue))      # orange-fired stock
    col = mix(col, col * np.array([0.86, 0.86, 0.95], F), sstep(0.25, 0.0, hue))      # purple-grey clinker
    rr = row_rand(c, cs, c.s(2))
    col *= (1.0 - 0.28 * sstep(0.78, 1.0, rr) * (0.6 + 0.4 * nz(c, 0.6, c.s(3))))[..., None]   # darker courses
    burnt = (cs["rnd"][..., 2] > 0.97).astype(F)
    col = mix(col, hexl("#3A302D"), burnt * 0.6)
    sp = speckle(c, 0.006, 4)
    col *= (0.9 + 0.2 * sp)[..., None]
    pits = sstep(0.82, 0.95, nz(c, 0.004, c.s(5), octaves=2))
    col *= (1 - 0.35 * pits)[..., None]
    chip = nz(c, 0.012, c.s(6), octaves=3)
    jw = 0.005 + 0.0035 * (chip - 0.5) + 0.002 * sstep(0.8, 1.0, nz(c, 0.05, c.s(7)))
    edge = sstep(jw - 0.0012, jw + 0.0012, cs["d"])                                         # 1 on the brick face
    mortar_col = mix(hexl("#7E766C"), hexl("#9A9186"), nz(c, 0.05, c.s(8)))
    col = mix(mortar_col, col, edge)
    soot = soot_layer(c, 10, width=0.15, length=1.8, blotch=0.9)
    col = mix(col, hexl("#2B2522"), soot * 0.5)
    face = 0.0008 * sstep(0.0, 0.03, cs["d"]) + 0.0006 * (sp - 0.5) - 0.0008 * pits
    h = np.where(edge > 0.5, face, -0.007).astype(F)
    h = blur(h, 0.8)
    sm = (0.20 - 0.08 * (1 - edge) + 0.04 * (sp - 0.5)).astype(F)
    wet = np.clip(0.45 + 0.4 * (1 - edge) + 0.2 * (t - 0.5), 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.012, 0.006, 0.75))


def _ashlar(c, p, sooted=False):
    base = hexl(p["albedo"])
    cs = courses(c, [0.30] * int(round(c.tw / 0.30)), c.s(1), lengths=(0.45, 0.95))
    t = cs["rnd"][..., 0]
    col = ramp(t, [(0.0, base * 0.84), (0.5, base), (1.0, base * 1.08)])
    col = mix(col, col * np.array([1.05, 0.98, 0.92], F), sstep(0.6, 1.0, cs["rnd"][..., 1]))
    col = mix(col, col * np.array([0.93, 0.95, 0.97], F), sstep(0.4, 0.0, cs["rnd"][..., 1]))
    bed = nz(c, 0.9, c.s(2), sy=0.02, octaves=3)                                   # bedding lines
    col *= (0.975 + 0.05 * bed)[..., None]
    sp = speckle(c, 0.004, 3)
    col *= (0.93 + 0.14 * sp)[..., None]
    chip = nz(c, 0.02, c.s(4), octaves=3)
    jw = 0.003 + 0.002 * (chip - 0.5)
    face = sstep(jw - 0.001, jw + 0.001, cs["d"])
    arris = sstep(0.004, 0.02 + 0.012 * chip, cs["d"])                              # eroded, darker arrises
    col = mix(col * 0.72, col, arris)
    joint_col = hexl("#4E453B") if not sooted else hexl("#3A352F")
    col = mix(joint_col, col, face)
    stain = soot_layer(c, 10, width=0.4, length=2.5, blotch=1.0)
    lich = sstep(0.62, 0.8, nz(c, 0.15, c.s(12), octaves=4)) * sstep(0.4, 0.8, nz(c, 1.0, c.s(13)))
    col = mix(col, hexl("#857C68"), lich * (0.25 if not sooted else 0.1))
    col = mix(col, hexl("#5A4E42") if not sooted else hexl("#2A2724"), stain * (0.25 if not sooted else 0.5))
    if sooted:
        col = mix(col, hexl("#36312C"), (0.12 + 0.12 * nz(c, 0.6, c.s(14)))[...])
    h = (0.0015 * arris + 0.0004 * (sp - 0.5) + 0.0003 * bed)
    h = np.where(face > 0.5, h, -0.005).astype(F)
    h = blur(h, 0.8)
    sm = (p["smooth"] - 0.05 * (1 - face) + 0.03 * (sp - 0.5)).astype(F)
    wet = np.clip(0.35 + 0.45 * (1 - arris) + 0.2 * stain, 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.015, 0.005, 0.8))


def r_ashlar(c, p):
    return _ashlar(c, p)


def r_ashlar_sooted(c, p):
    return _ashlar(c, p, sooted=True)


def _dressed(c, p, sooted=False):
    base = hexl(p["albedo"])
    tone = nz(c, 0.5, c.s(1))
    col = base[None, None, :] * (0.9 + 0.2 * tone)[..., None]
    tool = nz(c, 0.0035, c.s(2), sy=0.12, octaves=2)                                  # batted tooling
    col *= (0.95 + 0.1 * tool)[..., None]
    sp = speckle(c, 0.004, 3)
    col *= (0.93 + 0.14 * sp)[..., None]
    bl = sstep(0.55, 0.9, nz(c, 0.7, c.s(4)))
    col = mix(col, hexl("#6E6458"), bl * 0.15)
    stain = soot_layer(c, 10, width=0.15, length=1.2, blotch=0.8 if not sooted else 1.6)
    col = mix(col, hexl("#5A5046") if not sooted else hexl("#2C2926"), stain * (0.28 if not sooted else 0.3))
    if sooted:
        col = mix(col, hexl("#3A3530"), 0.18)
    lich = sstep(0.66, 0.82, nz(c, 0.08, c.s(12), octaves=4)) * sstep(0.45, 0.8, nz(c, 0.8, c.s(13)))
    col = mix(col, hexl("#7A7664"), lich * 0.2)
    h = (0.0004 * tool + 0.0004 * sp - 0.0003 * lich).astype(F)
    sm = (p["smooth"] + 0.03 * (sp - 0.5)).astype(F)
    wet = np.clip(0.3 + 0.4 * stain + 0.2 * tone, 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.004, 0.0006, 0.4, 0.7))


def r_dressed(c, p):
    return _dressed(c, p)


def r_stone_sooted(c, p):
    return _dressed(c, p, sooted=True)


def r_render(c, p):
    base = hexl(p["albedo"])
    white = p.get("white", False)
    mott = nz(c, 0.8, c.s(1), octaves=5)
    col = base[None, None, :] * (0.9 + 0.18 * mott)[..., None]
    trow = nz(c, 0.04, c.s(2), octaves=3)
    col *= (0.96 + 0.08 * trow)[..., None]
    st = sstep(0.55, 0.95, nz(c, 0.12, c.s(3), sy=1.6, octaves=5)) * sstep(0.3, 0.8, nz(c, 1.0, c.s(8)))
    col = mix(col, hexl("#77726B") if white else hexl("#756B5F"), st * 0.45)
    blot = sstep(0.45, 1.0, nz(c, 1.2, c.s(4)))
    col = mix(col, hexl("#948F86") if white else hexl("#8F8473"), blot * 0.35)
    fl = nz(c, 0.5, c.s(5), octaves=6)
    flake = sstep(1.04, 1.055, fl)
    under = hexl("#A9A090") if white else hexl("#9A8676")                       # white: buff render; buff: brick
    col = mix(col, under * (0.85 + 0.3 * trow)[..., None], flake * 0.7)
    crack = sstep(0.006, 0.0, np.abs(nz(c, 0.35, c.s(6), octaves=4) - 0.5)) * sstep(0.6, 0.8, nz(c, 1.0, c.s(7)))
    col = mix(col, col * 0.55, crack * 0.7)
    h = (0.0008 * trow + 0.0004 * mott - 0.003 * flake - 0.0008 * crack).astype(F)
    h = blur(h, 0.7)
    sm = (p["smooth"] + 0.04 * (trow - 0.5) - 0.04 * flake).astype(F)
    wet = np.clip(0.3 + 0.4 * st + 0.3 * flake, 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.01, 0.0025, 0.6))


def r_slate(c, p):
    base = hexl(p["albedo"])
    n = int(round(c.tw / 0.25))
    cs = courses(c, [0.25] * n, c.s(1), lengths=(0.22, 0.36))
    t = cs["rnd"][..., 0]
    col = ramp(t, [(0.0, hexl("#363331")), (0.25, base * 0.84), (0.6, base), (0.85, hexl("#6E6962")),
                   (1.0, hexl("#7A766E"))])
    col *= (0.88 + 0.24 * sstep(0.2, 1.0, cs["fy"]) * cs["rnd"][..., 3])[..., None]          # weathered heads
    riv = nz(c, 0.09, c.s(2), sy=0.03, octaves=4)                                 # riven cleavage
    col *= (0.9 + 0.2 * riv)[..., None]
    drop = 0.008 + 0.016 * cs["rnd"][..., 1] + 0.006 * nz(c, 0.03, c.s(3), octaves=2)
    yl = cs["fy"] * 0.25
    tail = sstep(drop + 0.002, drop - 0.002, yl)                                 # course below shows: shadow
    jw = 0.0025 + 0.0015 * cs["rnd"][..., 2]
    joint = sstep(jw + 0.001, jw - 0.001, cs["dx"])
    shade = np.maximum(tail, joint)
    col = mix(col, hexl("#1E1C1A"), shade * 0.9)
    patch = nz(c, 0.35, c.s(4), octaves=5)
    near = np.maximum(sstep(0.10, 0.0, yl - drop), sstep(0.04, 0.0, cs["dx"]))
    edge_n = nz(c, 0.04, c.s(5), octaves=3)
    moss = np.clip(sstep(0.6, 0.85, patch * 0.8 + edge_n * 0.2) * sstep(0.2, 0.6, near + 0.3 * edge_n), 0, 1)
    mfine = nz(c, 0.006, c.s(6), octaves=2)
    mcol = mix(hexl("#3E3F24"), hexl("#6A6438"), mfine)
    col = mix(col, mcol, moss * 0.85)
    lf1, lf2, lr = worley(c, 0.035, c.s(7))
    lich = sstep(0.32, 0.22, lf1 * (0.8 + 0.4 * lr[..., 1])) * (lr[..., 0] > 0.7) * sstep(0.3, 0.7, nz(c, 0.6, c.s(8)))
    col = mix(col, mix(hexl("#9A9680"), hexl("#B0A46A"), lr[..., 2]), lich * 0.55)
    h = (0.006 * (1.0 - cs["fy"]) + 0.0004 * riv + 0.002 * moss * mfine - 0.004 * shade).astype(F)
    sm = (p["smooth"] + 0.05 * (riv - 0.5) - 0.28 * moss - 0.15 * lich).astype(F)
    wet = np.clip(0.3 + 0.5 * moss + 0.4 * shade, 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.02, 0.004, 0.7))


def _puddles(c, k, size, cover, low=None):
    """Standing water in low spots: (mask 0..1, depression height)."""
    f = nz(c, size, c.s(k), octaves=5)
    if low is not None:
        f = f * 0.7 + low * 0.3
    thr = np.percentile(f[::4, ::4], cover * 100)
    m = sstep(thr, thr - 0.08, f)
    return m, -0.003 * sstep(thr + 0.1, thr - 0.1, f)


def r_flags(c, p):
    base = hexl(p["albedo"])
    rows = [0.6, 0.45] * int(round(c.tw / 1.05))
    cs = courses(c, rows, c.s(1), lengths=(0.48, 0.98))
    t = cs["rnd"][..., 0]
    col = ramp(t, [(0.0, base * 0.72), (0.3, base * 0.88), (0.65, base), (0.9, base * 1.12), (1.0, hexl("#7E766E"))])
    col = mix(col, col * np.array([1.06, 0.98, 0.9], F), sstep(0.6, 1.0, cs["rnd"][..., 1]))
    bed = nz(c, 0.5, c.s(2), sy=0.06, octaves=4)
    col *= (0.92 + 0.16 * bed)[..., None]
    sp = speckle(c, 0.005, 3)
    col *= (0.9 + 0.2 * sp)[..., None]
    d = cs["d"]
    chip = nz(c, 0.03, c.s(4), octaves=3)
    joint = sstep(0.008 + 0.005 * chip, 0.004, d)
    worn = sstep(0.06, 0.0, d) * 0.6
    col = mix(col, hexl("#3A332D"), np.maximum(worn * 0.8, joint))
    grime = sstep(0.35, 1.0, nz(c, 0.6, c.s(5), octaves=5))
    col = mix(col, base * 0.5, grime * 0.3)
    oil = sstep(0.92, 0.98, nz(c, 0.25, c.s(6), octaves=4))
    col = mix(col, hexl("#2E2A27"), oil * 0.3)
    gum = sstep(0.93, 0.97, nz(c, 0.012, c.s(7), octaves=2)) * sstep(0.5, 0.7, nz(c, 0.5, c.s(8)))
    col = mix(col, hexl("#A49C92"), gum * 0.6)
    crk = (cs["rnd"][..., 2] > 0.85) * sstep(0.005, 0.0, np.abs(nz(c, 0.25, c.s(9), octaves=4) - 0.5))
    col = mix(col, hexl("#2E2925"), crk * 0.8)
    tilt = (cs["rnd"][..., 3] - 0.5) * 0.004 * (cs["fx"] - 0.5) + (cs["rnd"][..., 1] - 0.5) * 0.003 * (cs["fy"] - 0.5)
    pud, dep = _puddles(c, 10, 0.9, 0.12, low=1 - sstep(0.0, 0.08, d))
    col = mix(col, col * 0.85, pud * 0.5)
    h = (tilt + 0.0005 * (sp - 0.5) + 0.0004 * bed - 0.006 * joint - 0.001 * worn - 0.002 * crk + dep).astype(F)
    h = blur(h, 0.7)
    sm = (p["smooth"] + 0.1 * worn + 0.03 * (sp - 0.5) - 0.05 * joint + 0.08 * oil).astype(F)
    wet = np.clip(np.maximum(pud, joint * 0.8), 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.012, 0.004, 0.7))


def r_granite(c, p):
    base = hexl(p["albedo"])
    f1, f2, rnd = worley(c, 0.004, c.s(1))
    m = rnd[..., 0]
    col = np.where((m < 0.14)[..., None], hexl("#2E2D2E"),
                   np.where((m < 0.45)[..., None], hexl("#B5B1AB"), hexl("#86857F")))
    col = col * (0.85 + 0.3 * rnd[..., 1])[..., None]
    col = mix(col, base, 0.35)
    dirt = sstep(0.4, 1.0, nz(c, 0.3, c.s(2), octaves=5))
    col = mix(col, hexl("#57524C"), dirt * 0.2)
    h = (0.0003 * (f2 - f1) + 0.0004 * nz(c, 0.05, c.s(3))).astype(F)
    sm = (p["smooth"] + 0.1 * (m < 0.14) - 0.05 * dirt).astype(F)
    wet = np.clip(0.3 + 0.4 * dirt, 0, 1)
    return dict(alb=col.astype(F), h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.003, 0.0004, 0.3, 0.8))


def r_quay(c, p):
    base = hexl(p["albedo"])
    cs = courses(c, [0.22] * int(round(c.tw / 0.22)), c.s(1), lengths=(0.38, 0.72))
    t = cs["rnd"][..., 0]
    col = ramp(t, [(0.0, base * 0.76), (0.5, base), (1.0, base * 1.16)])
    col = mix(col, col * np.array([1.05, 1.0, 0.92], F), sstep(0.6, 1.0, cs["rnd"][..., 1]))
    rock = nz(c, 0.09, c.s(2), octaves=5)
    rock2 = nz(c, 0.025, c.s(3), octaves=3)
    col *= (0.82 + 0.36 * rock)[..., None]
    chip = nz(c, 0.03, c.s(4), octaves=3)
    jw = 0.006 + 0.004 * (chip - 0.5)
    face = sstep(jw - 0.002, jw + 0.002, cs["d"])
    pillow = sstep(0.0, 0.06, cs["d"])
    col = mix(hexl("#3E3A33"), col, face)
    runs = sstep(0.6, 0.95, nz(c, 0.1, c.s(5), sy=1.4, octaves=5)) * sstep(0.3, 0.8, nz(c, 1.1, c.s(7)))
    col = mix(col, hexl("#2F3428"), runs * 0.4)
    alg = sstep(0.6, 0.9, nz(c, 0.3, c.s(6), octaves=5)) * (0.4 + 0.6 * (1 - face))
    col = mix(col, hexl("#3E4A2A"), alg * 0.35)
    h = (0.018 * pillow + 0.01 * rock + 0.003 * rock2)
    h = np.where(face > 0.5, h, -0.01).astype(F)
    h = blur(h, 1.0)
    sm = (p["smooth"] - 0.05 * rock + 0.1 * alg).astype(F)
    wet = np.clip(0.3 + 0.5 * (1 - face) + 0.3 * runs + 0.2 * alg, 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.03, 0.012, 0.75))


def r_asphalt(c, p):
    base = hexl(p["albedo"])
    fresh = p.get("fresh", False)
    tone = nz(c, 1.0, c.s(1), octaves=5)
    col = base[None, None, :] * (0.94 + 0.12 * tone)[..., None]
    f1, f2, rnd = worley(c, 0.008, c.s(2))
    chipm = sstep(0.55, 0.35, f1) * (rnd[..., 0] > (0.55 if not fresh else 0.8))
    chipc = mix(hexl("#6E6B66"), hexl("#9A958E"), rnd[..., 1])
    wear = sstep(0.4, 0.8, nz(c, 0.8, c.s(3), octaves=4)) * (0.2 if fresh else 1.0)
    col = mix(col, chipc, chipm * (0.35 + 0.5 * wear)[...])
    fine = speckle(c, 0.003, 4)
    col *= (0.88 + 0.24 * fine)[..., None]
    crack = sstep(0.004, 0.0, np.abs(nz(c, 0.7, c.s(5), octaves=5) - 0.5)) * sstep(0.62, 0.78, nz(c, 1.6, c.s(6)))
    if fresh:
        crack *= 0
    col = mix(col, hexl("#1C1B1A"), crack * 0.85)
    patch = c.full()
    seal = c.full()
    if not fresh:
        rng = np.random.default_rng(c.s(7))
        X, Y = np.meshgrid(c.x, c.y)
        for _ in range(2):
            x0, y0 = rng.random(2) * c.tw
            w, hh = rng.uniform(0.6, 1.5), rng.uniform(0.5, 1.2)
            dx = (X - x0) % c.tw
            dy = (Y - y0) % c.tw
            edge = np.minimum(np.minimum(dx, w - dx), np.minimum(dy, hh - dy))
            edge = np.where((dx < w) & (dy < hh), edge, -1.0) + 0.04 * (nz(c, 0.15, c.s(20 + _)) - 0.5)
            inside = edge > 0
            patch = np.maximum(patch, inside.astype(F))
            seal = np.maximum(seal, sstep(0.05, 0.02, np.abs(edge)))
        col = mix(col, col * 0.78, patch * 0.8)
        col = mix(col, hexl("#1A1918"), seal * 0.4)
    oil = sstep(0.88, 0.95, nz(c, 0.3, c.s(8), octaves=4))
    col = mix(col, hexl("#1E1D1C"), oil * 0.45)
    pud, dep = _puddles(c, 9, 1.1, 0.14)
    h = (0.0012 * (sstep(0.55, 0.3, f1) * rnd[..., 0]) + 0.0003 * fine - 0.003 * crack + dep + 0.0008 * patch).astype(F)
    sm = (p["smooth"] + 0.15 * seal + 0.05 * patch + 0.1 * oil - 0.05 * wear).astype(F)
    wet = np.clip(np.maximum(pud, crack), 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.008, 0.002, 0.5))


def r_concrete(c, p):
    base = hexl(p["albedo"])
    n = int(round(c.tw / 1.2))
    cs = courses(c, [1.2] * n, c.s(1), fixed=1.2, offsets=[0.0] * n)
    t = cs["rnd"][..., 0]
    col = base[None, None, :] * (0.88 + 0.22 * t)[..., None]
    mott = nz(c, 0.4, c.s(2), octaves=5)
    col *= (0.88 + 0.24 * mott)[..., None]
    agg = sstep(0.75, 0.9, speckle(c, 0.005, 3))
    col = mix(col, hexl("#A39C92"), agg * 0.4)
    stain = sstep(0.4, 1.0, nz(c, 0.7, c.s(4), octaves=5))
    col = mix(col, base * 0.6, stain * 0.3)
    rust = sstep(0.93, 0.97, nz(c, 0.08, c.s(5), octaves=3))
    col = mix(col, hexl("#6A4A35"), rust * 0.5)
    chip = nz(c, 0.03, c.s(6), octaves=3)
    joint = sstep(0.008 + 0.006 * chip, 0.004, cs["d"])
    col = mix(col, hexl("#3E3A35"), joint)
    tilt = (cs["rnd"][..., 1] - 0.5) * 0.004 * (cs["fx"] - 0.5) + (cs["rnd"][..., 2] - 0.5) * 0.004 * (cs["fy"] - 0.5)
    pud, dep = _puddles(c, 8, 1.0, 0.12, low=1 - sstep(0.0, 0.1, cs["d"]))
    h = (tilt + 0.0004 * mott - 0.006 * joint + dep).astype(F)
    h = blur(h, 0.8)
    sm = (p["smooth"] + 0.04 * (mott - 0.5) - 0.05 * joint).astype(F)
    wet = np.clip(np.maximum(pud, joint * 0.8), 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.015, 0.004, 0.6))


def r_setts(c, p):
    base = hexl(p["albedo"])
    cs = courses(c, [0.11] * int(round(c.tw / 0.11)), c.s(1), lengths=(0.12, 0.22))
    t = cs["rnd"][..., 0]
    col = ramp(t, [(0.0, base * 0.7), (0.5, base), (0.85, base * 1.2), (1.0, hexl("#6E6258"))])
    sp = speckle(c, 0.004, 2)
    col *= (0.88 + 0.24 * sp)[..., None]
    dome = sstep(0.0, 0.03, cs["d"])
    f1, f2, rnd = worley(c, 0.012, c.s(3))
    gcol = mix(hexl("#5E594F"), hexl("#8A8478"), rnd[..., 0]) * (0.7 + 0.3 * sstep(0.9, 0.3, f1))[..., None]
    cover = np.maximum(sstep(0.5, 0.75, nz(c, 0.45, c.s(4), octaves=5)), sstep(0.016, 0.008, cs["d"]))
    col = mix(col, gcol, cover)
    leaves = sstep(0.86, 0.92, nz(c, 0.03, c.s(5), octaves=3)) * sstep(0.5, 0.8, nz(c, 0.8, c.s(6)))
    col = mix(col, mix(hexl("#6A3E1E"), hexl("#8C6A2C"), nz(c, 0.05, c.s(7))), leaves * 0.8)
    pud, dep = _puddles(c, 8, 0.8, 0.12, low=cover)
    hs = 0.008 * dome + 0.0005 * sp
    hg = 0.003 * sstep(0.9, 0.2, f1)
    h = (hs * (1 - cover) + hg * cover + dep + 0.0008 * leaves).astype(F)
    h = blur(h, 0.8)
    sm = (p["smooth"] * 0.6 + 0.1 * (1 - cover) * dome - 0.05 * leaves).astype(F)
    wet = np.clip(np.maximum(pud, cover * 0.4), 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.015, 0.005, 0.7))


def r_gravel(c, p):
    base = hexl(p["albedo"])
    f1, f2, rnd = worley(c, 0.014, c.s(1))
    col = mix(base * 0.7, base * 1.3, rnd[..., 0]) * (0.75 + 0.25 * sstep(0.9, 0.3, f1))[..., None]
    col = mix(col, col * np.array([1.1, 0.98, 0.85], F), sstep(0.7, 1.0, rnd[..., 1]))
    fines = sstep(0.4, 1.0, nz(c, 0.3, c.s(2), octaves=5))
    col = mix(col, hexl("#4A4339"), fines * 0.35)
    cs = courses(c, [0.11] * int(round(c.tw / 0.11)), c.s(3), lengths=(0.12, 0.22))
    sett = sstep(0.68, 0.72, nz(c, 0.6, c.s(4), octaves=4)) * sstep(0.008, 0.016, cs["d"])
    col = mix(col, hexl("#5C574F") * (0.85 + 0.3 * cs["rnd"][..., 0])[..., None], sett)
    leaves = sstep(0.84, 0.9, nz(c, 0.03, c.s(5), octaves=3)) * sstep(0.4, 0.8, nz(c, 0.7, c.s(6)))
    col = mix(col, mix(hexl("#6A3E1E"), hexl("#9A7430"), nz(c, 0.05, c.s(7))), leaves * 0.85)
    pud, dep = _puddles(c, 8, 0.9, 0.1, low=fines)
    h = (0.004 * sstep(0.9, 0.2, f1) * (1 - fines * 0.7) + 0.004 * sett + dep + 0.0008 * leaves).astype(F)
    sm = (p["smooth"] + 0.08 * fines - 0.05 * leaves).astype(F)
    wet = np.clip(np.maximum(pud, fines * 0.4), 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.01, 0.003, 0.7))


def r_grass(c, p):
    base = hexl(p["albedo"])
    b1 = nz(c, 0.006, c.s(1), sy=0.02, octaves=2)
    b2 = nz(c, 0.02, c.s(2), sy=0.006, octaves=2)
    blades = np.maximum(b1, b2)
    clump = nz(c, 0.25, c.s(3), octaves=5)
    col = ramp(np.clip(blades * 0.75 + clump * 0.25, 0, 1), [(0.0, base * 0.6), (0.5, base), (1.0, base * 1.3)])
    straw = sstep(0.6, 0.85, nz(c, 0.4, c.s(4), octaves=5)) * sstep(0.5, 0.9, b1)
    col = mix(col, hexl("#7E7450"), straw * 0.6)
    earth = sstep(1.0, 1.1, nz(c, 0.5, c.s(5), octaves=5))
    col = mix(col, hexl("#43392D") * (0.85 + 0.3 * speckle(c, 0.005, 6))[..., None], earth * 0.85)
    leaves = sstep(0.86, 0.92, nz(c, 0.03, c.s(7), octaves=3)) * sstep(0.5, 0.85, nz(c, 0.8, c.s(8)))
    col = mix(col, hexl("#6A4426"), leaves * 0.7)
    pud, dep = _puddles(c, 9, 0.9, 0.06, low=earth)
    h = (0.006 * blades * (1 - earth) + 0.004 * clump + dep).astype(F)
    sm = (p["smooth"] + 0.1 * earth - 0.1 * straw).astype(F)
    wet = np.clip(pud, 0, 1)
    return dict(alb=col, h=h, sm=sm, wet=wet, ao=cavity_ao(c, h, 0.01, 0.004, 0.6))


def r_earth(c, p):
    base = hexl(p["albedo"])
    tone = nz(c, 0.3, c.s(1), octaves=5)
    col = base[None, None, :] * (0.8 + 0.4 * tone)[..., None]
    f1, f2, rnd = worley(c, 0.02, c.s(2))
    stones = sstep(0.4, 0.25, f1) * (rnd[..., 0] > 0.82)
    col = mix(col, mix(hexl("#6E675C"), hexl("#8A8274"), rnd[..., 1]), stones)
    lf1, lf2, lr = worley(c, 0.045, c.s(3), jitter=1.0)
    leaf = sstep(0.42, 0.3, lf1) * (lr[..., 0] > 0.45) * sstep(0.3, 0.7, nz(c, 0.6, c.s(4)))
    lcol = ramp(lr[..., 1], [(0.0, hexl("#3A2A1C")), (0.5, hexl("#6A4426")), (1.0, hexl("#8C6A2C"))])
    col = mix(col, lcol, leaf * 0.9)
    pud, dep = _puddles(c, 8, 0.7, 0.14, low=1 - tone)
    col = mix(col, col * 0.75, pud * 0.6)
    h = (0.006 * tone + 0.003 * stones + 0.0015 * leaf + dep).astype(F)
    h = blur(h, 0.8)
    sm = (p["smooth"] + 0.05 * pud - 0.05 * leaf).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=np.clip(pud, 0, 1), ao=cavity_ao(c, h, 0.015, 0.004, 0.6))


def r_mud(c, p):
    base = hexl(p["albedo"])
    tone = nz(c, 0.4, c.s(1), octaves=6)
    ridge = 1 - np.abs(nz(c, 0.25, c.s(2), sy=0.5, octaves=5) - 0.5) * 2
    col = base[None, None, :] * (0.78 + 0.4 * tone)[..., None]
    col = mix(col, base * 1.3, sstep(0.75, 0.95, ridge) * 0.4)
    f1, f2, rnd = worley(c, 0.03, c.s(3))
    stones = sstep(0.35, 0.2, f1) * (rnd[..., 0] > 0.88)
    col = mix(col, hexl("#6E675C"), stones * 0.8)
    pud, dep = _puddles(c, 8, 0.8, 0.22, low=1 - ridge)
    col = mix(col, col * 0.7, pud * 0.6)
    h = (0.012 * ridge + 0.006 * tone + 0.004 * stones + 2 * dep).astype(F)
    h = blur(h, 1.0)
    sm = (p["smooth"] + 0.1 * pud + 0.05 * (tone - 0.5)).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=np.clip(pud, 0, 1), ao=cavity_ao(c, h, 0.02, 0.006, 0.6))


def r_ballast(c, p):
    base = hexl(p["albedo"])
    f1, f2, rnd = worley(c, 0.04, c.s(1), jitter=1.0)
    e = f2 - f1
    col = base[None, None, :] * (0.7 + 0.6 * rnd[..., 0])[..., None]
    col = mix(col, col * np.array([1.1, 0.95, 0.85], F), sstep(0.6, 1.0, rnd[..., 1]))
    face = nz(c, 0.01, c.s(2), octaves=2)
    col *= (0.88 + 0.24 * face)[..., None]
    rust = sstep(0.55, 0.85, nz(c, 0.3, c.s(3), octaves=5))
    col = mix(col, hexl("#6A4A35"), rust * 0.45)
    gap = sstep(0.12, 0.02, e)
    col = mix(col, hexl("#2A2724"), gap * 0.85)
    h = (0.02 * sstep(0.0, 0.35, e) + 0.002 * face).astype(F)
    sm = (p["smooth"] + 0.04 * (face - 0.5)).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=np.clip(gap * 0.6, 0, 1), ao=cavity_ao(c, h, 0.02, 0.012, 0.85))


def r_timber(c, p):
    """Painted joinery (shopfronts, sashes, doors): satin paint, brush marks along V (the stiles run vertically),
    no scattered chips (the first kit's chips read as white speckles on the black shopfronts). Wear only as a few
    soft rubs through to the undercoat, most of them in v 0 to 0.15 of the 1 m tile: 1.0 to 1.15 m above a floor
    at UV v = 0 (hand height); the mesh carries no edge mask, so edge wear is left to the model."""
    base = hexl(p["albedo"])
    dark = luma(base) < 100
    brush = nz(c, 0.0016, c.s(2), sy=0.18, octaves=3)
    drag = nz(c, 0.006, c.s(5), sy=0.5, octaves=2)
    tone = nz(c, 0.35, c.s(1), octaves=3)
    col = base[None, None, :] * (1.0 + 0.04 * (tone - 0.5) + 0.02 * (brush - 0.5))[..., None]
    band = np.exp(-((c.y[:, None] / c.tw - 0.08) / 0.04) ** 2).astype(F)          # hand height, see above
    rub = band * sstep(0.45, 0.85, nz(c, 0.12, c.s(8), sy=0.02, octaves=3))
    under = hexl("#3D3732") if dark else hexl("#BDB5A7")
    col = mix(col, under, rub * (0.4 if dark else 0.28))
    if not dark:
        col = mix(col, base * 0.92, sstep(0.55, 1.0, nz(c, 0.3, c.s(3), octaves=4)) * 0.12)
    h = (0.00003 * brush + 0.00001 * drag - 0.00004 * rub).astype(F)
    sm = (p["smooth"] + 0.03 * (brush - 0.5) - 0.15 * rub).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=np.clip(0.15 + 0.5 * rub, 0, 1), ao=c.full(1.0) - 0.05 * rub)


def r_ply(c, p):
    base = hexl(p["albedo"])
    cs = courses(c, [c.tw], c.s(1), fixed=c.tw / 2, offsets=[0.0])
    warp = nz(c, 0.3, c.s(2), sy=1.2, octaves=4)
    figure = 0.5 + 0.5 * np.sin((c.x[None, :] + 0.25 * warp + 0.6 * cs["rnd"][..., 0]) * 2 * np.pi / 0.05)
    fine = nz(c, 0.05, c.s(3), sy=0.6, octaves=3)
    col = base[None, None, :] * (0.86 + 0.12 * figure + 0.1 * fine)[..., None]
    silver = sstep(0.4, 0.85, nz(c, 0.6, c.s(4), octaves=5))
    col = mix(col, hexl("#8E877C"), silver * 0.7)
    foot = sstep(0.4, 0.0, cs["fy"] * c.tw) * nz(c, 0.15, c.s(5), sy=0.4)
    col = mix(col, hexl("#55504A"), foot * 0.6)
    joint = sstep(0.004, 0.002, cs["dx"])
    col = mix(col, hexl("#2E2A26"), joint)
    ym = (c.y % 0.3)[:, None]
    screws = sstep(0.006, 0.004, np.hypot(cs["dx"] - 0.025, np.minimum(ym, 0.3 - ym)))
    col = mix(col, hexl("#3A3632"), screws)
    h = (0.0003 * figure + 0.0003 * fine - 0.003 * joint - 0.0008 * screws).astype(F)
    sm = (p["smooth"] - 0.05 * silver).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=np.clip(0.3 + 0.5 * foot + 0.3 * silver, 0, 1),
                ao=cavity_ao(c, h, 0.006, 0.002, 0.5))


def r_felt(c, p):
    base = hexl(p["albedo"])
    mineral = p.get("mineral", False)
    n = int(round(c.tw / 1.0))
    cs = courses(c, [1.0] * n, c.s(1), fixed=c.tw, offsets=[0.0] * n)
    yl = cs["fy"] * 1.0
    lap = sstep(0.0, 0.004, yl)                                    # the step at the lap of the roll above
    sel = sstep(0.075, 0.07, 1.0 - yl) if mineral else c.full()      # selvedge strip under the next roll
    grit = speckle(c, 0.0025 if mineral else 0.004, 2)
    col = base[None, None, :] * ((0.75 + 0.5 * grit) if mineral else (0.9 + 0.2 * grit))[..., None]
    wr = nz(c, 0.4, c.s(3), sy=0.08, octaves=4)
    col *= (0.94 + 0.12 * wr)[..., None]
    col = mix(col, hexl("#55524C"), sstep(0.55, 0.9, nz(c, 0.6, c.s(4), octaves=5)) * 0.35)
    col = mix(col, col * 0.6, (1 - lap) * 0.8)
    moss = sstep(0.86, 0.95, nz(c, 0.25, c.s(5), octaves=5)) * (0.5 + 0.5 * sstep(0.2, 0.0, yl))
    col = mix(col, mix(hexl("#3E3F24"), hexl("#6A6438"), grit), moss * 0.6)
    pud, dep = _puddles(c, 6, 0.8, 0.12)
    h = (0.002 * lap + 0.0006 * wr + 0.0004 * grit + 0.002 * moss + dep).astype(F)
    sm = (p["smooth"] + 0.04 * (wr - 0.5) - 0.2 * moss).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=np.clip(np.maximum(pud, moss * 0.5), 0, 1),
                ao=cavity_ao(c, h, 0.01, 0.002, 0.5))


def r_facade(c, p):
    """Far terrace facades: 2.4 m bays, two storeys, origin at the wall's foot (UV v = 0). Tiles in U only."""
    render = p.get("render", False)
    base = hexl(p["albedo"])
    X, Y = np.meshgrid(c.x, c.y)
    if render:
        col = base[None, None, :] * (0.88 + 0.24 * nz(c, 0.8, c.s(1), octaves=5))[..., None]
        col = mix(col, hexl("#6E6860"), sstep(0.5, 0.9, nz(c, 0.3, c.s(2), sy=2.0)) * 0.45)
        h = 0.0005 * nz(c, 0.05, c.s(3))
    else:
        nc = int(round(c.tw / 0.075))
        cs = courses(c, [0.075] * nc, c.s(1), fixed=0.225, offsets=[(i % 2) * 0.1125 for i in range(nc)])
        col = ramp(cs["rnd"][..., 0], [(0.0, base * 0.7), (0.5, base), (1.0, base * 1.15)])
        m = sstep(0.006, 0.004, cs["d"])
        col = mix(col, hexl("#7A7168"), m * 0.7)
        col = mix(col, hexl("#2B2522"), soot_layer(c, 10, 0.4, 2.5, 1.5) * 0.5)
        h = -0.004 * m
    bay = X % 2.4
    inx = (bay > 0.744) & (bay < 1.656)
    win = np.zeros_like(X, dtype=bool)
    for z0, z1 in ((0.9, 2.3), (3.5, 4.8)):
        w = inx & (Y > z0) & (Y < z1)
        win |= w
        sill = (bay > 0.69) & (bay < 1.71) & (Y > z0 - 0.08) & (Y <= z0)
        head = (bay > 0.69) & (bay < 1.71) & (Y >= z1) & (Y < z1 + 0.16)
        col[sill | head] = hexl("#B5A893")
    fu = (bay - 0.744) / 0.912
    glass = mix(hexl("#202528"), hexl("#4A5156"), sstep(0.3, 1.0, ((Y % 2.6) / 2.6)))
    frame = (fu < 0.06) | (fu > 0.94) | (np.abs(fu - 0.5) < 0.02)
    for z0, z1 in ((0.9, 2.3), (3.5, 4.8)):
        mid = (z0 + z1) / 2
        frame |= ((np.abs(Y - z0) < 0.06) | (np.abs(Y - z1) < 0.06) | (np.abs(Y - mid) < 0.03)) & (Y > z0) & (Y < z1)
    wcol = np.where(frame[..., None], hexl("#C9C4B9"), glass)
    col = np.where(win[..., None], wcol, col).astype(F)
    plinth = Y < 0.3
    col[plinth] = col[plinth] * 0.7
    h = np.where(win, -0.06, h).astype(F)
    sm = np.where(win & ~frame, 0.85, p["smooth"]).astype(F)
    wet = np.where(win, 0.0, 0.4).astype(F)
    return dict(alb=col, h=blur(h, 0.7), sm=sm, wet=wet, ao=cavity_ao(c, blur(h, 0.7), 0.05, 0.03, 0.6))


def r_grime(c, p):
    st = soot_layer(c, 10, width=0.25, length=2.5, blotch=1.4)
    drip = sstep(0.6, 0.9, nz(c, 0.06, c.s(3), sy=1.2, octaves=4)) * sstep(0.4, 0.8, nz(c, 1.0, c.s(4)))
    k = np.clip(st * 0.75 + drip * 0.5, 0, 1)
    tint = mix(np.array([1.0, 1.0, 1.0], F), hexl("#5A524A") / hexl("#5A524A").max() * 0.35, k)
    tint = tint * (0.97 + 0.06 * speckle(c, 0.01, 5))[..., None]
    return dict(alb=tint, h=c.full(), sm=c.full(0.0), wet=k, ao=c.full(1.0), linear_albedo=True)


def r_moss(c, p):
    base = hexl(p["albedo"])
    f1, f2, rnd = worley(c, 0.02, c.s(1), jitter=1.0)
    cush = sstep(0.0, 0.5, f2 - f1)
    fine = nz(c, 0.003, c.s(2), octaves=2)
    col = ramp(np.clip(fine * 0.6 + rnd[..., 0] * 0.4, 0, 1),
               [(0.0, hexl("#2E3519")), (0.5, base), (1.0, hexl("#7A7A3E"))])
    col *= (0.7 + 0.3 * cush)[..., None]
    dry = sstep(0.6, 0.9, nz(c, 0.2, c.s(3), octaves=5))
    col = mix(col, hexl("#7E7650"), dry * 0.4)
    cover = sstep(0.35, 0.6, nz(c, 0.15, c.s(4), octaves=5))
    h = (0.004 * cush + 0.001 * fine).astype(F)
    sm = (0.12 - 0.05 * dry).astype(F)
    return dict(alb=col, h=h, sm=sm, wet=cover, ao=cavity_ao(c, h, 0.01, 0.003, 0.6))


# ---------------------------------------------------------------- interior helpers and recipes
def strokes(c, segs, soft=0.0):
    """Periodic line segments: segs = [(x0, y0, x1, y1, half width, strength)] in metres (may run past the tile; they
    wrap). Returns the max coverage (H, W) 0..1, anti-aliased over at least 0.7 px."""
    out = c.full()
    for x0, y0, x1, y1, hw, k in segs:
        pad = hw + soft + 2.0 / c.ppm
        i0, i1 = int(math.floor((min(x0, x1) - pad) * c.ppm)), int(math.ceil((max(x0, x1) + pad) * c.ppm)) + 1
        j0, j1 = int(math.floor((min(y0, y1) - pad) * c.ppm)), int(math.ceil((max(y0, y1) + pad) * c.ppm)) + 1
        i1, j1 = min(i1, i0 + c.W), min(j1, j0 + c.H)
        xs = ((np.arange(i0, i1) + 0.5) / c.ppm).astype(F)[None, :]
        ys = ((np.arange(j0, j1) + 0.5) / c.ppm).astype(F)[:, None]
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
        d = np.hypot(xs - (x0 + t * dx), ys - (y0 + t * dy))
        v = (1.0 - sstep(hw, hw + soft + 0.7 / c.ppm, d)) * k
        if hw < 0.5 / c.ppm:                                   # sub-pixel lines: coverage, not full strength
            v *= max(0.35, 2.0 * hw * c.ppm)
        ix, iy = np.arange(i0, i1) % c.W, np.arange(j0, j1) % c.H
        sel = np.ix_(iy, ix)
        out[sel] = np.maximum(out[sel], v)
    return out


def crack_segs(rng, tw, n, length, hw, k):
    """Hairline cracks: jagged random walks about a slowly turning trend, 6 mm steps, an odd short branch."""
    segs = []
    todo = [(rng.random() * tw, rng.random() * tw, rng.uniform(0, 2 * np.pi), rng.uniform(*length)) for _ in range(n)]
    while todo:
        x, y, a0, L = todo.pop()
        step = 0.006
        for _ in range(int(L / step)):
            a0 += rng.normal(0, 0.08)
            a = a0 + rng.normal(0, 0.45)
            nx_, ny_ = x + math.cos(a) * step, y + math.sin(a) * step
            segs.append((x, y, nx_, ny_, hw, k * rng.uniform(0.6, 1.0)))
            x, y = nx_, ny_
            if rng.random() < 0.025 and L > 0.08:
                todo.append((x, y, a0 + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), L * 0.25))
    return segs


def r_plaster_int(c, p):
    """Painted plaster indoors: emulsion over skim. Soft tonal drift, roller laps and stipple, orange peel in the
    normal. Staff: a few light scuffs (mostly level, as from chairs and trolleys) and hairline cracks; no damp."""
    base = hexl(p["albedo"])
    staff = p.get("staff", False)
    drift = nz(c, 1.2, c.s(1), octaves=3)
    roll = nz(c, 0.23, c.s(2), sy=0.9, octaves=2)
    stip = nz(c, 0.004, c.s(3), octaves=2)
    peel = nz(c, 0.0025, c.s(4), octaves=2)
    wave = nz(c, 0.6, c.s(5), octaves=2)
    shade = 1.0 + (0.045 if staff else 0.03) * (drift - 0.5) + 0.01 * (roll - 0.5) + 0.012 * (stip - 0.5)
    col = base[None, None, :] * shade[..., None]
    h = 0.00004 * peel + 0.00002 * stip + 0.0004 * wave
    sm = p["smooth"] + 0.03 * (roll - 0.5) + 0.02 * (peel - 0.5)
    ao = c.full(1.0)
    if staff:
        rng = np.random.default_rng(c.s(10))
        segs = []
        for _ in range(14):
            x, y = rng.random(2) * c.tw
            a = rng.normal(0, 0.25) + (np.pi if rng.random() < 0.5 else 0.0)
            L = rng.uniform(0.04, 0.25)
            segs.append((x, y, x + L * math.cos(a), y + L * math.sin(a), rng.uniform(0.001, 0.004), rng.uniform(0.35, 1.0)))
        sc = strokes(c, segs, soft=0.003) * (0.35 + 0.65 * nz(c, 0.03, c.s(11), sy=0.002, octaves=2))
        col = mix(col, hexl("#8C877D"), np.clip(sc, 0, 1) * 0.2)
        sm = sm - 0.05 * sc
        cr = strokes(c, crack_segs(rng, c.tw, 4, (0.15, 0.45), 0.0003, 1.0))
        col *= (1.0 - 0.14 * cr)[..., None]
        h = h - 0.00015 * cr
        ao = ao - 0.2 * cr
    return dict(alb=col, h=h.astype(F), sm=sm.astype(F), wet=c.full(0.0), ao=ao.astype(F))


def r_terrazzo(c, p):
    """Polished terrazzo: warm grey cement matrix, marble chips 5 to 15 mm (cream, white, greys, rust; no black),
    a little fine aggregate, brass divider strips 3 mm on a 1.2 m grid (lines at u, v = 0 and 1.2 m)."""
    rng = np.random.default_rng(c.s(1))
    matrix = hexl("#B3AA9B")[None, None, :] * (0.96 + 0.08 * nz(c, 0.4, c.s(2), octaves=4))[..., None]
    matrix = matrix * (0.95 + 0.1 * nz(c, 0.0015, c.s(3), octaves=2))[..., None]
    pal = [(0.36, "#E2D8C6"), (0.16, "#EFEAE1"), (0.22, "#ABA79F"), (0.1, "#8C8781"), (0.16, "#9C6B55")]
    cum = np.cumsum([w for w, _ in pal])
    cols = np.stack([hexl(h) for _, h in pal])
    col = matrix.copy()
    taken = c.full()
    height = c.full()
    for size, keep, thr, k in ((0.016, 0.75, 0.08, 4), (0.009, 0.8, 0.08, 5), (0.005, 0.6, 0.08, 6)):
        f1, f2, rnd = worley(c, size, c.s(k), jitter=0.9)
        rad = 0.42 + 0.2 * rnd[..., 2]
        shape = np.minimum(sstep(thr, thr + 0.08, f2 - f1), sstep(rad, rad - 0.08, f1))
        inside = shape * (rnd[..., 0] < keep) * (1.0 - taken)
        ci = np.clip(np.searchsorted(cum, rnd[..., 1] * cum[-1]), 0, len(pal) - 1)
        cc = cols[ci] * (0.9 + 0.2 * rnd[..., 2])[..., None]
        if size < 0.006:
            cc = mix(cc, matrix, 0.45)                                # fine aggregate: low contrast
        col = mix(col, cc, inside)
        taken = np.maximum(taken, np.minimum(sstep(0.0, thr, f2 - f1), sstep(rad + 0.12, rad, f1)) * (rnd[..., 0] < keep))
        height += 0.00002 * inside
    vein = 1.0 - sstep(0.0, 0.08, np.abs(nz(c, 0.006, c.s(7), octaves=2) - 0.5))
    col *= (1.0 - 0.06 * vein * taken)[..., None]
    gx = np.abs(((c.x + 0.6) % 1.2) - 0.6)[None, :]
    gy = np.abs(((c.y + 0.6) % 1.2) - 0.6)[:, None]
    d = np.minimum(np.broadcast_to(gx, (c.H, c.W)), np.broadcast_to(gy, (c.H, c.W)))
    strip = 1.0 - sstep(0.0015, 0.0015 + 1.0 / c.ppm, d)
    brass = hexl("#C2A060")[None, None, :] * (0.92 + 0.16 * nz(c, 0.05, c.s(8), octaves=2))[..., None]
    col = mix(col, brass, strip)
    wear = sstep(0.5, 0.95, nz(c, 0.6, c.s(9), octaves=3))
    h = height + 0.0003 * nz(c, 0.8, c.s(10), octaves=2) - 0.00002 * sstep(0.9, 1.0, nz(c, 0.002, c.s(11), octaves=1))
    sm = p["smooth"] + 0.03 * (taken - 0.5) - 0.07 * wear + 0.08 * strip
    return dict(alb=col, h=h.astype(F), sm=sm.astype(F), wet=c.full(0.0), ao=c.full(1.0), metal=strip.astype(F))


def r_vinyl(c, p):
    """Worn sheet vinyl: faint marbled print, fine fleck, scuff trails along U, heel marks, light scratches, a welded
    seam every 2 m (at u = 0). Mask B: dirt (scuffs, seam), kept under 0.4 so the shader never makes puddles of it."""
    base = hexl(p["albedo"])
    m = nz(c, 0.3, c.s(1), octaves=5)
    vein = (1.0 - sstep(0.0, 0.03, np.abs(m - 0.5))) * sstep(0.3, 0.7, nz(c, 0.4, c.s(2), octaves=3))
    cloud = nz(c, 0.15, c.s(3), octaves=4)
    col = base[None, None, :] * (0.95 + 0.1 * cloud)[..., None]
    col = mix(col, hexl("#6C675D"), vein * 0.45)
    fleck = nz(c, 0.003, c.s(4), octaves=1)
    col = mix(col, hexl("#A8A397"), sstep(0.88, 1.0, fleck) * 0.4)
    col = mix(col, hexl("#625E56"), sstep(0.12, 0.0, fleck) * 0.3)
    trail = sstep(0.6, 1.0, nz(c, 0.4, c.s(5), sy=0.05, octaves=4)) * (0.6 + 0.4 * nz(c, 0.25, c.s(6), octaves=2))
    col = mix(col, hexl("#5E5A52"), trail * 0.15)
    rng = np.random.default_rng(c.s(7))
    heel, scr = [], []
    for _ in range(10):
        x, y = rng.random(2) * c.tw
        a, L = rng.normal(0, 0.5), rng.uniform(0.01, 0.045)
        heel.append((x, y, x + L * math.cos(a), y + L * math.sin(a), rng.uniform(0.0015, 0.004), rng.uniform(0.4, 0.8)))
    for _ in range(60):
        x, y = rng.random(2) * c.tw
        a, L = rng.normal(0, 0.6) + (np.pi if rng.random() < 0.5 else 0), rng.uniform(0.05, 0.35)
        scr.append((x, y, x + L * math.cos(a), y + L * math.sin(a), 0.0003, rng.uniform(0.4, 1.0)))
    hm = strokes(c, heel, soft=0.002)
    sc = strokes(c, scr)
    col = mix(col, hexl("#2E2C2A"), hm * 0.6)
    col = col * (1.0 + 0.08 * sc)[..., None]
    d = np.minimum(c.x, c.tw - c.x)[None, :].repeat(c.H, 0)
    seam = 1.0 - sstep(0.002, 0.002 + 1.0 / c.ppm, d)
    col = mix(col, hexl("#7C776B"), seam)
    col *= (1.0 - 0.08 * sstep(0.012, 0.002, d))[..., None]
    h = (0.00006 * cloud - 0.0002 * (1.0 - sstep(0.0, 0.0035, np.abs(d - 0.0025))) + 0.00003 * hm - 0.00003 * sc).astype(F)
    h = blur(h, 0.6)
    sm = p["smooth"] - 0.1 * trail - 0.1 * sc - 0.1 * hm + 0.03 * (cloud - 0.5)
    dirt = np.clip(0.35 * trail + 0.35 * hm + 0.2 * sstep(0.012, 0.002, d), 0, 0.38)
    return dict(alb=col, h=h, sm=sm.astype(F), wet=dirt, ao=cavity_ao(c, h, 0.004, 0.0002, 0.4, 0.8))


def _T(r):
    """Swap U and V of a recipe's result (drawn along U, delivered along V)."""
    out = {}
    for k, v in r.items():
        if isinstance(v, np.ndarray) and v.ndim == 3:
            out[k] = np.ascontiguousarray(v.transpose(1, 0, 2))
        elif isinstance(v, np.ndarray) and v.ndim == 2:
            out[k] = np.ascontiguousarray(v.T)
        else:
            out[k] = v
    return out


def r_boards(c, p):
    """Old pine floorboards 140 mm wide (16 per 2.24 m), lengths 0.7 to 2.0 m with butt joints, straight fine grain,
    stained mid-brown, dark gaps, slight cupping, nails at 448 mm joists, worn paler along walking lines. Drawn with
    the boards along U, delivered along V (the boards run up the texture)."""
    n = 16
    bw = c.tw / n
    cs = courses(c, [bw] * n, c.s(1), lengths=(0.7, 2.0))
    rnd = cs["rnd"]
    along = cs["fx"] * cs["L"]
    across = cs["fy"] * bw
    spacing = 0.0035 + 0.003 * rnd[..., 1]
    warp = 0.0015 * nz(c, 0.4, c.s(2), sy=0.05, octaves=3) + (rnd[..., 2] - 0.5) * 0.004 * along
    irreg = 1.6 * nz(c, 0.5, c.s(7), sy=0.012, octaves=2)                  # ring widths vary across the board
    ring = ((across + warp + rnd[..., 3] * 0.05) / spacing + irreg) % 1.0
    late = sstep(0.6, 0.78, ring) * (1.0 - sstep(0.88, 1.0, ring)) * (0.55 + 0.45 * rnd[..., 3])
    fine = nz(c, 0.15, c.s(3), sy=0.0012, octaves=2)
    tone = 0.86 + 0.26 * rnd[..., 0]
    col = mix(hexl("#7E5D3E"), hexl("#4A311F"), late * 0.75)
    col = col * (tone * (0.95 + 0.1 * fine))[..., None]
    col = mix(col, col * np.array([1.08, 0.97, 0.85], F), sstep(0.7, 1.0, rnd[..., 2]))      # ambered boards
    rng = np.random.default_rng(c.s(4))
    kn = c.full()
    for _ in range(10):
        kx, ky = rng.random() * c.tw, (rng.integers(n) + rng.uniform(0.3, 0.7)) * bw
        kn = np.maximum(kn, strokes(c, [(kx - 0.004, ky, kx + 0.004, ky, rng.uniform(0.003, 0.006), 1.0)], soft=0.004))
    col = mix(col, hexl("#3A2414"), kn * 0.8)
    wear = sstep(0.5, 0.95, nz(c, 1.1, c.s(5), sy=0.45, octaves=2))
    col = mix(col, col * np.array([1.25, 1.2, 1.15], F), wear * 0.35)
    gw = 0.0012 + 0.0008 * nz(c, 0.3, c.s(6), sy=0.05, octaves=2)
    gap = np.maximum(1.0 - sstep(gw, gw + 1.0 / c.ppm, cs["dy"]), 1.0 - sstep(0.0006, 0.0006 + 1.0 / c.ppm, cs["dx"]))
    col = mix(col, hexl("#1C140E"), gap)
    edge_dirt = sstep(0.008, 0.0, cs["dy"]) * (1.0 - gap)
    col = col * (1.0 - 0.12 * edge_dirt)[..., None]
    jx = np.abs(((c.x + 0.224) % 0.448) - 0.224)[None, :]
    yb = np.minimum(across, bw - across)
    nail = 1.0 - sstep(0.0018, 0.0028, np.hypot(np.broadcast_to(jx, (c.H, c.W)), yb - 0.02))
    col = mix(col, hexl("#2A2624"), nail * 0.85)
    h = 0.0005 * (2.0 * cs["fy"] - 1.0) ** 2 + 0.00004 * late + 0.00002 * fine - 0.003 * gap - 0.0002 * nail
    h = blur(h.astype(F), 0.6)
    sm = p["smooth"] - 0.1 * wear + 0.03 * (late - 0.5) - 0.2 * gap
    wet = np.clip(0.3 * gap + 0.15 * edge_dirt, 0, 0.38)
    return _T(dict(alb=col, h=h, sm=sm.astype(F), wet=wet, ao=cavity_ao(c, h, 0.004, 0.0015, 0.7, 0.4)))


def r_veneer(c, p):
    """Walnut veneer, grain along V: 8 book-matched leaves of 150 mm per 1.2 m, fine straight grain streaks and
    pores 1 to 3 mm, a subtle cathedral figure (ring contours about 6 mm apart, arches up the leaf's middle)."""
    leaf_px = c.W // 8
    leaf = 0.15
    rng = np.random.default_rng(c.s(1))
    xl = (c.x % leaf)[None, :]
    k = (c.x // leaf).astype(int)
    cx = np.array([0.075 + rng.uniform(-0.025, 0.025) for _ in range(8)], F)[k][None, :]
    ph = np.array([rng.random() for _ in range(8)], F)[k][None, :]
    s = 0.005
    m = 10                                                            # arches every 120 mm up the leaf, tiling
    F_ = 6.0 * (xl - cx) ** 2 + (m * s / c.tw) * (c.y[:, None] + ph * c.tw) + 0.0012 * nz(c, 0.03, c.s(2), sy=0.3, octaves=3)
    ringv = 0.5 + 0.5 * np.cos(2 * np.pi * F_ / s)
    late = sstep(0.5, 1.0, ringv)
    fine = sstep(0.2, 0.8, nz(c, 0.0016, c.s(3), sy=0.3, octaves=1))
    streak = nz(c, 0.006, c.s(4), sy=0.4, octaves=2)
    pores = sstep(0.75, 1.0, nz(c, 0.0012, c.s(5), sy=0.006, octaves=1))
    t = np.clip(0.5 + 0.3 * (fine - 0.5) + 0.2 * (streak - 0.5) - 0.2 * late, 0, 1)
    col = ramp(t, [(0.0, hexl("#3A2518")), (0.5, hexl("#5E4130")), (1.0, hexl("#7A5640"))])
    col = col * (1.0 - 0.2 * pores)[..., None]
    col = col * (0.96 + 0.08 * nz(c, 0.3, c.s(6), octaves=2))[..., None]
    h = (0.00002 * fine - 0.00003 * pores + 0.00001 * late).astype(F)
    sm = p["smooth"] + 0.03 * (fine - 0.5) - 0.08 * pores
    r = dict(alb=col.astype(F), h=h, sm=sm.astype(F), wet=c.full(0.0), ao=c.full(1.0) - 0.05 * pores)
    for kk in (1, 3, 5, 7):                                          # book-match: odd leaves mirror the one before
        dst = slice(kk * leaf_px, (kk + 1) * leaf_px)
        src = slice(kk * leaf_px - 1, (kk - 1) * leaf_px - 1 if kk > 1 else None, -1)
        for key in ("alb", "h", "sm", "ao"):
            r[key][:, dst] = r[key][:, src]
    joint = (np.arange(c.W) % leaf_px == 0)[None, :]
    r["alb"] = np.where(joint[..., None], r["alb"] * 0.93, r["alb"]).astype(F)
    return r


def r_weave(c, p):
    """Plain-weave linen: 128 threads each way per tile (about 2 mm at 0.25 m, 4 px each), slubs, heathered flax."""
    N = 128
    u = (c.x * N / c.tw)[None, :]
    v = (c.y * N / c.tw)[:, None]
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - iu, v - iv
    over = ((iu + iv) % 2 == 0)
    warp_h = np.sin(np.pi * fu) * (0.6 + 0.4 * np.sin(np.pi * fv))
    weft_h = np.sin(np.pi * fv) * (0.6 + 0.4 * np.sin(np.pi * fu))
    hh = np.where(over, warp_h, weft_h)
    rng = np.random.default_rng(c.s(1))
    tw_, tf_ = rng.random(N).astype(F), rng.random(N).astype(F)
    slub_w = nz(c, 0.004, c.s(2), sy=0.03, octaves=2)
    slub_f = nz(c, 0.03, c.s(3), sy=0.004, octaves=2)
    tone = np.where(over, 0.94 + 0.12 * tw_[iu % N] + 0.06 * (slub_w - 0.5), 0.94 + 0.12 * tf_[iv % N] + 0.06 * (slub_f - 0.5))
    base = hexl(p["albedo"])
    col = base[None, None, :] * (tone * (0.9 + 0.1 * hh))[..., None]
    col = col * (0.97 + 0.06 * nz(c, 0.05, c.s(4), octaves=3))[..., None]
    h = (0.00008 * hh + 0.00003 * np.where(over, slub_w, slub_f)).astype(F)
    sm = p["smooth"] + 0.04 * (hh - 0.5)
    return dict(alb=col, h=h, sm=sm.astype(F), wet=c.full(0.0), ao=(0.85 + 0.15 * hh).astype(F))


def r_velvet(c, p):
    """Velvet: dense short pile, no visible weave; soft crush marks change the tone and sheen."""
    base = hexl(p["albedo"])
    pile = nz(c, 0.0012, c.s(1), octaves=2)
    crush = nz(c, 0.03, c.s(2), sy=0.015, octaves=4)
    col = base[None, None, :] * (0.94 + 0.12 * crush + 0.06 * (pile - 0.5))[..., None]
    h = (0.00002 * pile + 0.00003 * crush).astype(F)
    sm = p["smooth"] + 0.06 * (crush - 0.5)
    return dict(alb=col, h=h, sm=sm.astype(F), wet=c.full(0.0), ao=(0.92 + 0.08 * pile).astype(F))


def r_rug(c, p):
    """Short-pile wool rug field: tufts on a 3.9 mm offset grid, heathered yarn, a flattened paler walk patch."""
    N = 128
    u = (c.x * N / c.tw)[None, :]
    v = (c.y * N / c.tw)[:, None]
    iv = np.floor(v).astype(int)
    u = u + 0.5 * (iv % 2)
    iu = np.floor(u).astype(int)
    fu, fv = u - iu, v - iv
    rng = np.random.default_rng(c.s(1))
    rr = rng.random((N, N)).astype(F)
    tr = rr[iv % N, iu % N]
    tuft = np.clip(1.0 - np.hypot(fu - 0.5, fv - 0.5) * 1.6, 0, 1)
    heather = nz(c, 0.002, c.s(2), octaves=2)
    walk = sstep(0.5, 0.95, nz(c, 0.35, c.s(3), octaves=3))
    base = hexl(p["albedo"])
    col = base[None, None, :] * (0.85 + 0.2 * tuft + 0.1 * tr + 0.1 * (heather - 0.5))[..., None]
    col = col * (0.95 + 0.1 * nz(c, 0.12, c.s(4), octaves=3))[..., None]
    col = mix(col, base * 1.15, walk * 0.4)
    h = (0.0004 * tuft * (0.8 + 0.4 * tr) * (1.0 - 0.5 * walk)).astype(F)
    sm = p["smooth"] + 0.03 * walk
    return dict(alb=col, h=h, sm=sm.astype(F), wet=c.full(0.0), ao=(0.7 + 0.3 * tuft).astype(F))


def r_leather(c, p):
    """Upholstery leather: fine pebble grain (about 2.5 mm cells, a coarser 8 mm layer), mottled tone, a few soft
    creases; soft sheen on the tops, duller in the valleys."""
    base = hexl(p["albedo"])
    f1, f2, _ = worley(c, 0.0025, c.s(1), jitter=1.0)
    g1, g2, _ = worley(c, 0.008, c.s(2), jitter=1.0)
    fine = sstep(0.0, 0.3, f2 - f1)
    coarse = sstep(0.0, 0.2, g2 - g1)
    rng = np.random.default_rng(c.s(3))
    segs = []
    for _ in range(6):
        x, y = rng.random(2) * c.tw
        a = rng.uniform(0, np.pi)
        for _ in range(int(rng.uniform(0.03, 0.09) / 0.005)):
            a += rng.normal(0, 0.2)
            segs.append((x, y, x + 0.005 * math.cos(a), y + 0.005 * math.sin(a), 0.0004, 1.0))
            x, y = x + 0.005 * math.cos(a), y + 0.005 * math.sin(a)
    crease = strokes(c, segs, soft=0.0015)
    mott = nz(c, 0.04, c.s(4), octaves=4)
    col = base[None, None, :] * (0.9 + 0.12 * fine + 0.05 * coarse + 0.1 * (mott - 0.5))[..., None]
    col = col * (1.0 - 0.12 * crease)[..., None]
    h = (0.0001 * fine + 0.00006 * coarse - 0.0001 * crease).astype(F)
    sm = p["smooth"] + 0.08 * (fine - 0.7) - 0.05 * crease
    return dict(alb=col, h=h, sm=sm.astype(F), wet=c.full(0.0), ao=(0.8 + 0.2 * fine * coarse).astype(F))


# ---------------------------------------------------------------- the sets
# slot: (recipe, px, tile metres, albedo target (mean, sRGB), smoothness dry, wet, params). Albedo targets: the slot's
# albedo (materials.L1_CLASSES or the zone's), moved where the concept reads darker (flags, asphalt).
SETS = {
    "Brick_RedBrown":        (r_brick, 2048, 2.7, "#765C4F", 0.18, 0.55, {}),
    "Stone_Ashlar_Buff":     (r_ashlar, 2048, 2.4, "#B2A08B", 0.22, 0.55, {}),
    "Stone_Dressed":         (r_dressed, 2048, 2.0, "#C6B6A1", 0.25, 0.55, {}),
    "Render_Buff":           (r_render, 2048, 4.0, "#B6A892", 0.18, 0.50, {}),
    "Render_White":          (r_render, 2048, 4.0, "#C8C1B6", 0.20, 0.50, {"white": True}),
    "Slate_Roof":            (r_slate, 2048, 2.0, "#5A5652", 0.40, 0.75, {}),
    "Stone_Flag":            (r_flags, 2048, 2.1, "#7B6F63", 0.30, 0.70, {}),
    "Granite_Kerb":          (r_granite, 1024, 1.0, "#7A797A", 0.35, 0.70, {}),
    "Stone_Quay":            (r_quay, 2048, 2.2, "#6C655D", 0.25, 0.60, {}),
    "Asphalt":               (r_asphalt, 2048, 4.0, "#4A4845", 0.30, 0.75, {}),
    "Concrete_Slab":         (r_concrete, 2048, 4.8, "#847E75", 0.28, 0.65, {}),
    "Timber_Painted_Dark":   (r_timber, 1024, 1.0, "#2C2E30", 0.50, 0.70, {}),
    "Timber_Painted_Light":  (r_timber, 1024, 1.0, "#D9D5CB", 0.45, 0.70, {}),
    "Boarding_Ply":          (r_ply, 1024, 2.44, "#A88C68", 0.25, 0.55, {}),
    "Roof_Felt":             (r_felt, 1024, 2.0, "#383939", 0.35, 0.75, {}),
    "Stone_Sooted":          (r_stone_sooted, 1024, 2.0, "#9A9286", 0.25, 0.55, {}),
    "Ashlar_Sooted":         (r_ashlar_sooted, 2048, 2.4, "#8E897F", 0.22, 0.55, {}),
    "Setts_Gravel":          (r_setts, 2048, 2.2, "#5C574F", 0.30, 0.70, {}),
    "Gravel_Towpath":        (r_gravel, 1024, 2.0, "#6C675D", 0.30, 0.65, {}),
    "Grass_Wet":             (r_grass, 1024, 2.0, "#4A5332", 0.35, 0.55, {}),
    "Grass_Bank":            (r_grass, 1024, 2.0, "#4C5436", 0.15, 0.45, {}),
    "Ground_Earth":          (r_earth, 1024, 2.0, "#4E4438", 0.30, 0.65, {}),
    "Ballast":               (r_ballast, 1024, 2.0, "#5E5853", 0.25, 0.55, {}),
    "Mud_Wet":               (r_mud, 1024, 2.0, "#45372A", 0.40, 0.80, {}),
    "Asphalt_Patch":         (r_asphalt, 1024, 2.0, "#2A2928", 0.32, 0.75, {"fresh": True}),
    "Facade_Brick_Windowed": (r_facade, 1024, 7.2, "#6E4536", 0.25, 0.55, {}),
    "Facade_Render_Windowed": (r_facade, 1024, 7.2, "#9C9282", 0.22, 0.55, {"render": True}),
    "Roof_Felt_Mineral":     (r_felt, 1024, 2.0, "#6E6C66", 0.18, 0.60, {"mineral": True}),
    "Weather_Grime":         (r_grime, 1024, 4.0, None, 0.0, 0.0, {}),
    "Weather_Moss":          (r_moss, 1024, 1.0, "#5B6034", 0.12, 0.30, {}),
    # interior (Batch29 jeweller, 41 to 43): smoothness wet = dry (no rain indoors)
    "Plaster_Int_White":     (r_plaster_int, 2048, 3.0, "#E9E4D8", 0.15, 0.15, {}),
    "Plaster_Int_Staff":     (r_plaster_int, 2048, 3.0, "#D8D3C4", 0.18, 0.18, {"staff": True}),
    "Floor_Terrazzo":        (r_terrazzo, 2048, 2.4, "#C4BBAB", 0.60, 0.60, {}),
    "Floor_Vinyl":           (r_vinyl, 1024, 2.0, "#8A8578", 0.38, 0.38, {}),
    "Floor_Boards":          (r_boards, 2048, 2.24, "#6E4E33", 0.32, 0.32, {}),
    "Wood_Veneer":           (r_veneer, 1024, 1.2, "#5E4130", 0.45, 0.45, {}),
    "Fabric_Linen":          (r_weave, 512, 0.25, "#D3C7AD", 0.12, 0.12, {}),
    "Fabric_Velvet_Navy":    (r_velvet, 512, 0.25, "#1F2638", 0.14, 0.14, {}),
    "Fabric_Rug":            (r_rug, 512, 0.5, "#7A3B31", 0.05, 0.05, {}),
    "Leather_Brown":         (r_leather, 512, 0.4, "#5C3D2B", 0.42, 0.42, {}),
}
INTERIOR = ["Plaster_Int_White", "Plaster_Int_Staff", "Floor_Terrazzo", "Floor_Vinyl", "Floor_Boards", "Wood_Veneer",
            "Fabric_Linen", "Fabric_Velvet_Navy", "Fabric_Rug", "Leather_Brown"]
PRIORITY = ["Brick_RedBrown", "Stone_Ashlar_Buff", "Stone_Dressed", "Render_Buff", "Render_White", "Slate_Roof",
            "Stone_Flag", "Granite_Kerb", "Stone_Quay", "Asphalt"]
NOTES = {
    "Brick_RedBrown": "stretcher bond 215 x 65 mm bricks on 10 mm recessed mortar (225 x 75 module), 12 x 36 per tile",
    "Stone_Ashlar_Buff": "300 mm courses, blocks 450 to 950 mm, 6 mm dark recessed joints, eroded arrises, stains",
    "Stone_Dressed": "tooled sandstone, no joints (the pieces are single stones)",
    "Slate_Roof": "250 mm gauge courses, slates 220 to 360 mm wide; courses run along U (v up the slope)",
    "Stone_Flag": "flags in 600 and 450 mm courses along U, 480 to 980 mm long",
    "Stone_Quay": "rock-faced blocks, 220 mm courses, 380 to 720 mm long",
    "Concrete_Slab": "1.2 m square slabs on a grid",
    "Setts_Gravel": "worn setts 110 mm courses under gravel",
    "Boarding_Ply": "two 1220 x 2440 sheets side by side, screws at 300 mm",
    "Roof_Felt": "1 m rolls along U, lap steps",
    "Roof_Felt_Mineral": "1 m rolls along U, 75 mm selvedge",
    "Facade_Brick_Windowed": "far facades: 2.4 m bays, sashes 0.9 to 2.3 m and 3.5 to 4.8 m above v = 0; tiles in U only",
    "Facade_Render_Windowed": "as Facade_Brick_Windowed on render; tiles in U only",
    "Weather_Grime": "linear multiply map (white = no change), for the Weather vertex colour R; B = the same mask",
    "Weather_Moss": "moss albedo, normal, mask for the Weather vertex colour G; mask B = coverage at a given strength",
    "Timber_Painted_Dark": "near-black satin paint, brush marks along V; a few rubs to a dark grey-brown undercoat, "
                           "most in v 0 to 0.15 of the tile (1.0 to 1.15 m above a floor at v = 0); no chips",
    "Timber_Painted_Light": "off-white satin paint, brush marks along V, a few soft rubs to a grey undercoat; no chips",
    "Plaster_Int_White": "interior emulsion on plaster: soft drift, roller laps, orange peel; no stains",
    "Plaster_Int_Staff": "as Plaster_Int_White plus sparse light scuffs and hairline cracks; no damp",
    "Floor_Terrazzo": "polished terrazzo, chips 5 to 15 mm; brass strips 3 mm on a 1.2 m grid at u, v = 0 and 1.2 m; "
                      "mask R = the brass (metallic)",
    "Floor_Vinyl": "sheet vinyl, faint marbled print, scuff trails along U, welded seam at u = 0 (every 2 m); "
                   "mask B = dirt (under 0.4)",
    "Floor_Boards": "16 pine boards 140 mm wide across U, running along V, 0.7 to 2.0 m long; joists (nails) every "
                    "448 mm along V; mask B = dirt in the gaps (under 0.4)",
    "Wood_Veneer": "walnut veneer, grain along V, 8 book-matched 150 mm leaves across U, subtle cathedral figure",
    "Fabric_Linen": "plain weave, 128 threads each way per tile",
    "Fabric_Velvet_Navy": "navy velvet, pile and crush marks, no weave",
    "Fabric_Rug": "short-pile rug field, tufts 3.9 mm",
    "Leather_Brown": "pebble-grain upholstery leather, soft sheen",
}


def bake(slot, verbose=True):
    fn, px, tw, target, sm_dry, sm_wet, extra = SETS[slot]
    t0 = time.time()
    c = Canvas(px, tw, seed=zlib.crc32(slot.encode()) % 997 + 1)
    np.random.seed(c.seed)
    p = dict(albedo=target or "#808080", smooth=sm_dry, **extra)
    r = fn(c, p)
    alb = np.clip(r["alb"], 0, None).astype(F)
    if target and not r.get("linear_albedo"):
        mean = alb.reshape(-1, 3).mean(0)
        alb = np.clip(alb * (hexl(target) / np.maximum(mean, 1e-4))[None, None, :], 0, 1)
    os.makedirs(OUT, exist_ok=True)
    name = f"T_L1_{slot}"
    if r.get("linear_albedo"):
        a8 = q8(np.clip(alb, 0, 1))
    else:
        a8 = q8(to_srgb(alb))
    strength = 1.0
    nrm = normal_map(c, r["h"], strength)
    mask = np.stack([np.clip(r.get("metal", c.full(0.0)), 0, 1), np.clip(r["ao"], 0, 1), np.clip(r["wet"], 0, 1),
                     np.clip(r["sm"], 0.02, 0.98)], -1)
    seam = {}
    for key, arr in (("albedo", a8), ("mask", q8(mask))):
        a = arr.astype(np.float32)
        inner = np.abs(np.diff(a, axis=1)).mean() + np.abs(np.diff(a, axis=0)).mean()
        edge = np.abs(a[:, 0] - a[:, -1]).mean() + np.abs(a[0] - a[-1]).mean()
        seam[key] = round(float(edge / max(inner, 1e-6)), 2)
    sizes = {}
    sizes["albedo"] = write_png(os.path.join(OUT, name + "_Albedo.png"), a8)
    sizes["normal"] = write_png(os.path.join(OUT, name + "_Normal.png"), q8(nrm))
    sizes["mask"] = write_png(os.path.join(OUT, name + "_Mask.png"), q8(mask))
    mean_lin = alb.reshape(-1, 3).mean(0)
    info = dict(
        albedo=name + "_Albedo.png", normal=name + "_Normal.png", mask=name + "_Mask.png", size=px,
        tile_m=[tw, tw], tiles_u=True, tiles_v=slot not in ("Facade_Brick_Windowed", "Facade_Render_Windowed"),
        albedo_srgb=not r.get("linear_albedo", False),
        mean_albedo=srgb_hex(mean_lin) if not r.get("linear_albedo") else None,
        smoothness_dry=sm_dry, smoothness_wet=sm_wet,
        mean_smoothness=round(float(mask[..., 3].mean()), 3),
        bytes=sum(sizes.values()), note=NOTES.get(slot, ""))
    if slot in INTERIOR:
        info["interior"] = True
    if verbose:
        print(f"[bake] {slot:24s} {px} px {tw} m  mean {info['mean_albedo']} luma {luma(mean_lin):.0f}  "
              f"{info['bytes'] / 1e6:.1f} MB  {time.time() - t0:.1f} s  seam ratio {seam}", flush=True)
    return info


def write_manifest(entries):
    path = os.path.join(OUT, "manifest.json")
    old = {}
    if os.path.exists(path):
        with open(path) as f:
            old = json.load(f).get("slots", {})
    old.update(entries)
    doc = {
        "about": "Batch20_L1_Kit tileable texture sets (bake_textures.py). Textures in this folder.",
        "channels": {"albedo": "sRGB RGB (the slot's colour: use with _BaseColor white)",
                     "normal": "tangent space, OpenGL Y+ (Unity normal map import)",
                     "mask": "linear RGBA: R metallic (0), G ambient occlusion, B wetness (ground: standing water in "
                             "low spots; walls and roofs: porosity, darkens first in rain), A smoothness dry"},
        "uv": {"note": "The L1 meshes carry box-projected UVs in metres times a constant: architecture and ground "
                       "meshes (kit_l1, every zone build, the streets' and yard's ground) 0.5 UV per metre; props "
                       "('prop' and 'hero' kind, e.g. street furniture, yard bins, the gully) 1.0 UV per metre. "
                       "Material tiling = 1 / (tile_m x uv_per_metre).",
               "architecture_uv_per_metre": 0.5, "prop_uv_per_metre": 1.0},
        "weather": {"grime": "T_L1_Weather_Grime_Albedo.png: multiply albedo by lerp(1, map, Weather.R)",
                    "moss": "T_L1_Weather_Moss_*: blend over the slot by Weather.G x Mask.B"},
        "slots": dict(sorted(old.items())),
    }
    tot = sum(v["bytes"] for v in doc["slots"].values())
    doc["total_bytes"] = tot
    with open(path, "w") as f:
        json.dump(doc, f, indent=1)
    print(f"[bake] manifest: {len(doc['slots'])} sets, {tot / 1e6:.1f} MB", flush=True)


# ---------------------------------------------------------------- proof renders
WALLS = {"Brick_RedBrown", "Stone_Ashlar_Buff", "Stone_Dressed", "Render_Buff", "Render_White", "Stone_Quay",
         "Slate_Roof", "Ashlar_Sooted", "Stone_Sooted", "Timber_Painted_Dark", "Timber_Painted_Light", "Boarding_Ply",
         "Facade_Brick_Windowed", "Facade_Render_Windowed", "Weather_Grime"}
# concept_01.png (2688 x 1520) crops (x, y, w, h) of each surface, for the proof sheets
CROPS = {
    "Brick_RedBrown": (2255, 1375, 130, 130), "Stone_Ashlar_Buff": (1160, 640, 120, 120),
    "Stone_Dressed": (1150, 740, 60, 60), "Render_Buff": (1965, 620, 90, 90), "Render_White": (1965, 620, 90, 90),
    "Slate_Roof": (2440, 1160, 160, 160), "Stone_Flag": (1200, 1020, 120, 120), "Granite_Kerb": (1300, 1075, 60, 60),
    "Stone_Quay": (1500, 1310, 160, 160), "Asphalt": (1450, 1030, 150, 150),
}


def _img_to_np(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[..., :3]


def _resize(a, W, H):
    h, w = a.shape[:2]
    ys = np.clip(((np.arange(H) + 0.5) * h / H).astype(int), 0, h - 1)
    xs = np.clip(((np.arange(W) + 0.5) * w / W).astype(int), 0, w - 1)
    return a[ys][:, xs]


def _save_jpg(a, path):
    h, w = a.shape[:2]
    im = bpy.data.images.new("tmp_out", w, h, alpha=False)
    rgba = np.concatenate([a, np.ones((h, w, 1), np.float32)], -1)
    im.pixels.foreach_set(rgba.astype(np.float32).ravel())
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    im.save_render(path, scene=sc)
    bpy.data.images.remove(im)


def proof(slots, rnd):
    from drylib import materials as MAT
    outdir = os.path.join(REVIEW, f"bake_round{rnd}")
    os.makedirs(outdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = False
    sc.render.resolution_x = sc.render.resolution_y = 512
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.display_settings.display_device = "sRGB"
    world = bpy.data.worlds.new("overcast")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*hexl("#B4B0A8"), 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 0.7
    sun.data.angle = math.radians(25)
    sc.collection.objects.link(sun)
    mats = MAT.build_l1()
    for name, spec in SETS.items():
        if name not in mats and spec[3]:
            mats[name] = MAT.build(name, dict(albedo=spec[3], metallic=0.0, smooth=spec[4], kind="plain"))
    concept = _img_to_np(CONCEPT) if os.path.exists(CONCEPT) else None
    rows = []
    for slot in slots:
        fn, px, tw, target, sm_dry, sm_wet, extra = SETS[slot]
        wall = slot in WALLS
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        pl = bpy.context.active_object
        span = max(4.0, 3 * tw) + 4.0
        pl.scale = (span, span, 1)
        if wall:
            pl.rotation_euler = (math.radians(90), 0, 0)
            pl.location = (span / 2 - 2.0, 0, 1.0 + span / 2 - 0.25)
        else:
            pl.location = (span / 2 - 2.0, span / 2 - 2.0, 0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        me = pl.data
        uvl = me.uv_layers[0].data
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = pl.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                u = co.x
                v = co.z if wall else co.y
                uvl[li].uv = (u / tw, v / tw)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.data.type = "ORTHO"
        sc.collection.objects.link(cam)
        sc.camera = cam
        if wall:
            sun.rotation_euler = (math.radians(55), 0, math.radians(-25))   # from above, front left
        else:
            sun.rotation_euler = (math.radians(40), 0, math.radians(30))
        panels = []
        for mode, scale in (("node", 4.0), ("baked", 4.0), ("baked", 3 * tw)):
            if mode == "node":
                mat = mats.get(slot)
                if mat is None:
                    panels.append(np.zeros((512, 512, 3), np.float32))
                    continue
            else:
                mat = baked_material(slot)
            me.materials.clear()
            me.materials.append(mat)
            cam.data.ortho_scale = scale
            if wall:
                cam.location = (scale / 2, -10, 1.0 + scale / 2)
                cam.rotation_euler = (math.radians(90), 0, 0)
            else:
                cam.location = (scale / 2, scale / 2, 10)
                cam.rotation_euler = (0, 0, 0)
            path = os.path.join(outdir, f"{slot}_{mode}_{scale:.1f}.png")
            sc.render.filepath = path
            sc.render.image_settings.file_format = "PNG"
            bpy.ops.render.render(write_still=True)
            panels.append(_img_to_np(path))
        if concept is not None and slot in CROPS:
            x, y, w, h = CROPS[slot]
            H = concept.shape[0]
            crop = concept[H - (y + h):H - y, x:x + w]
            panels.append(_resize(crop, 512, 512))
        else:
            panels.append(np.zeros((512, 512, 3), np.float32))
        row = np.concatenate(panels, 1)
        _save_jpg(row, os.path.join(outdir, f"proof_{slot}.jpg"))
        rows.append(row)
        bpy.data.objects.remove(pl)
        bpy.data.objects.remove(cam)
        print(f"[proof] {slot}", flush=True)
    if rows:
        sheet = np.concatenate(rows[::-1], 0)
        h, w = sheet.shape[:2]
        k = min(1.0, 1600 / max(h, w))
        sheet = _resize(sheet, int(w * k), int(h * k))
        _save_jpg(sheet, os.path.join(outdir, "sheet.jpg"))
        return os.path.join(outdir, "sheet.jpg")


INT_WALLS = {"Plaster_Int_White", "Plaster_Int_Staff", "Wood_Veneer", "Timber_Painted_Dark", "Timber_Painted_Light"}


def _overlay(img, ppm, wall, close):
    """Scale marks drawn into a proof panel (row 0 = bottom): a 1.75 m figure on 3 m walls, a 1 m ruler in 0.1 m
    black and white on wide floors, a 0.2 m ruler with 10 mm ticks on the close views."""
    H, W = img.shape[:2]
    ys, xs = np.mgrid[0:H, 0:W]
    X, Y = (xs + 0.5) / ppm, (ys + 0.5) / ppm

    def paint(m, col, a=1.0):
        img[m] = img[m] * (1 - a) + np.array(col, np.float32) * a

    if close:
        x0, y0, L, th = 0.03, 0.03, 0.2, 0.012
        bar = (X > x0) & (X < x0 + L) & (Y > y0) & (Y < y0 + th)
        paint(bar, (0.95, 0.95, 0.95))
        seg = ((X - x0) // 0.01).astype(int)
        paint(bar & (seg % 2 == 0) & (Y < y0 + th * 0.5), (0.05, 0.05, 0.05))
        for k in range(0, 21, 5):
            paint((np.abs(X - (x0 + k * 0.01)) < 0.0008) & (Y > y0) & (Y < y0 + th * 1.6), (0.05, 0.05, 0.05))
        return img
    if wall:
        cx, g = 0.5, (0.12, 0.12, 0.13)
        body = (((X - cx) / 0.2) ** 2 + ((Y - 1.18) / 0.3) ** 2 < 1)
        head = np.hypot(X - cx, Y - 1.62) < 0.11
        neck = (np.abs(X - cx) < 0.05) & (Y > 1.42) & (Y < 1.55)
        legs = (np.abs(np.abs(X - cx) - 0.09) < 0.07) & (Y > 0.0) & (Y < 0.95)
        arms = (np.abs(np.abs(X - cx) - 0.24) < 0.045) & (Y > 0.78) & (Y < 1.38)
        paint(body | head | neck | legs | arms, g, 0.75)
        paint((X > 0.85) & (X < 0.87) & (Y < 1.75), (0.9, 0.1, 0.1))
        paint((X > 0.8) & (X < 0.92) & (np.abs(Y - 1.75) < 0.01), (0.9, 0.1, 0.1))
        return img
    x0, y0, L, th = 0.1, 0.1, 1.0, 0.04
    bar = (X > x0) & (X < x0 + L) & (Y > y0) & (Y < y0 + th)
    paint(bar, (0.95, 0.95, 0.95))
    paint(bar & (((X - x0) // 0.1).astype(int) % 2 == 0), (0.05, 0.05, 0.05))
    return img


def proof_int(slots, rnd):
    """Interior proofs from the baked maps only: per set a 3 x 3 m wall or floor, 3 x 3 tiles, and 0.5 m close, soft
    warm-white light from the front left; scale marks drawn in. Builds/art-review/Batch20_L1_Kit/int_round<N>/."""
    outdir = os.path.join(REVIEW, f"int_round{rnd}")
    os.makedirs(outdir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.cycles.use_denoising = False
    R = 560
    sc.render.resolution_x = sc.render.resolution_y = R
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.display_settings.display_device = "sRGB"
    world = bpy.data.worlds.new("room")
    sc.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (*hexl("#D8D2C6"), 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sun = bpy.data.objects.new("key", bpy.data.lights.new("key", "SUN"))
    sun.data.energy = 1.6
    sun.data.angle = math.radians(30)
    sun.data.color = (1.0, 0.96, 0.9)
    sc.collection.objects.link(sun)
    for slot in slots:
        fn, px, tw, target, sm_dry, sm_wet, extra = SETS[slot]
        wall = slot in INT_WALLS
        views = [("3m", 3.0, False), ("tiles", 3 * tw, False), ("close", 0.5, True)]
        span = max(s for _, s, _ in views) + 4.0
        bpy.ops.mesh.primitive_plane_add(size=1.0)
        pl = bpy.context.active_object
        pl.scale = (span, span, 1)
        if wall:
            pl.rotation_euler = (math.radians(90), 0, 0)
            pl.location = (span / 2 - 2.0, 0, span / 2 - 2.0)
        else:
            pl.location = (span / 2 - 2.0, span / 2 - 2.0, 0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        me = pl.data
        uvl = me.uv_layers[0].data
        for poly in me.polygons:
            for li in poly.loop_indices:
                co = pl.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                uvl[li].uv = (co.x / tw, (co.z if wall else co.y) / tw)
        me.materials.clear()
        me.materials.append(baked_material(slot))
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.data.type = "ORTHO"
        sc.collection.objects.link(cam)
        sc.camera = cam
        sun.rotation_euler = (math.radians(60), 0, math.radians(-35)) if wall else (math.radians(50), 0, math.radians(35))
        panels = []
        for tag, scale, close in views:
            cam.data.ortho_scale = scale
            if wall:
                cam.location = (scale / 2, -10, scale / 2)
                cam.rotation_euler = (math.radians(90), 0, 0)
            else:
                cam.location = (scale / 2, scale / 2, 10)
                cam.rotation_euler = (0, 0, 0)
            path = os.path.join(outdir, f"{slot}_{tag}.png")
            sc.render.filepath = path
            sc.render.image_settings.file_format = "PNG"
            bpy.ops.render.render(write_still=True)
            img = _img_to_np(path)
            if tag != "tiles" or not wall:
                img = _overlay(img, R / scale, wall and tag == "3m", close or scale < 1.3)
            panels.append(img)
            panels.append(np.full((R, 8, 3), 0.02, np.float32))
        row = np.concatenate(panels[:-1], 1)
        _save_jpg(row, os.path.join(outdir, f"int_{slot}.jpg"))
        bpy.data.objects.remove(pl)
        bpy.data.objects.remove(cam)
        print(f"[proof] {slot}", flush=True)
    return outdir


def baked_material(slot):
    name = f"BAKED_{slot}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    def tex(kind, cs):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(OUT, f"T_L1_{slot}_{kind}.png"), check_existing=True)
        t.image.colorspace_settings.name = cs
        return t

    a = tex("Albedo", "sRGB" if slot != "Weather_Grime" else "Non-Color")
    n = tex("Normal", "Non-Color")
    k = tex("Mask", "Non-Color")
    k.image.alpha_mode = "CHANNEL_PACKED"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(k.outputs["Color"], sep.inputs["Color"])
    ao = nt.nodes.new("ShaderNodeMix")
    ao.data_type = "RGBA"
    ao.blend_type = "MULTIPLY"
    ao.inputs["Factor"].default_value = 0.6          # Unity applies AO to indirect light only; most of an overcast day
    nt.links.new(a.outputs["Color"], ao.inputs["A"])
    nt.links.new(sep.outputs["Green"], ao.inputs["B"])
    nt.links.new(ao.outputs["Result"], b.inputs["Base Color"])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1.0
    nt.links.new(k.outputs["Alpha"], inv.inputs[1])
    nt.links.new(inv.outputs[0], b.inputs["Roughness"])
    nt.links.new(sep.outputs["Red"], b.inputs["Metallic"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--priority", action="store_true")
    ap.add_argument("--proof", type=int, default=0)
    ap.add_argument("--no-maps", action="store_true")
    ap.add_argument("--proof-int", type=int, default=0)
    ap.add_argument("--interior", action="store_true")
    a = ap.parse_args(argv)
    slots = [s for s in a.only.split(",") if s] or (INTERIOR if a.interior else PRIORITY if a.priority else list(SETS))
    if not a.no_maps:
        entries = {}
        for s in slots:
            entries[s] = bake(s)
        write_manifest(entries)
    if a.proof:
        sheet = proof(slots, a.proof)
        print(f"[proof] sheet {sheet}", flush=True)
    if a.proof_int:
        print(f"[proof] interior proofs in {proof_int(slots, a.proof_int)}", flush=True)


main()
