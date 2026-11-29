"""Pinhole camera maths for the L1 comparison camera (no dependencies).

World: Unity axes, metres: x east, y up, z north. Image: pixels, origin top left, 2688 x 1520.
A camera is a dict: pos [x, y, z], yaw_deg (about +y, 0 looks along +z, 90 along +x), pitch_deg (positive looks
down, Unity euler x), focal_px, cx, cy (principal point), width, height.
"""
import math


def basis(cam):
    yaw, pitch = math.radians(cam["yaw_deg"]), math.radians(cam["pitch_deg"])
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    f = (sy * cp, -sp, cy * cp)
    r = (cy, 0.0, -sy)
    u = (f[1] * r[2] - f[2] * r[1], f[2] * r[0] - f[0] * r[2], f[0] * r[1] - f[1] * r[0])
    return f, r, u


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def project(cam, p):
    """World point to (u, v, depth). depth <= 0 means behind the camera."""
    f, r, u = basis(cam)
    d = (p[0] - cam["pos"][0], p[1] - cam["pos"][1], p[2] - cam["pos"][2])
    w = dot(d, f)
    if w <= 1e-6:
        return None
    return (cam["cx"] + cam["focal_px"] * dot(d, r) / w, cam["cy"] - cam["focal_px"] * dot(d, u) / w, w)


def ray(cam, px):
    f, r, u = basis(cam)
    a, b = px[0] - cam["cx"], px[1] - cam["cy"]
    k = cam["focal_px"]
    return tuple(f[i] * k + r[i] * a - u[i] * b for i in range(3))


def on_height(cam, px, y=0.0):
    """Back-project a pixel onto the horizontal plane at height y."""
    d = ray(cam, px)
    t = (y - cam["pos"][1]) / d[1]
    return tuple(cam["pos"][i] + t * d[i] for i in range(3))


def on_plane_x(cam, px, x):
    d = ray(cam, px)
    t = (x - cam["pos"][0]) / d[0]
    return tuple(cam["pos"][i] + t * d[i] for i in range(3))


def on_plane_z(cam, px, z):
    d = ray(cam, px)
    t = (z - cam["pos"][2]) / d[2]
    return tuple(cam["pos"][i] + t * d[i] for i in range(3))


def height_above(cam, base_px, top_px, y0=0.0):
    """Height of the point seen at top_px that stands vertically above the ground point seen at base_px."""
    p = on_height(cam, base_px, y0)
    lo, hi = y0, y0 + 80.0
    for _ in range(60):
        mid = (lo + hi) / 2
        q = project(cam, (p[0], mid, p[2]))
        if q is None or q[1] > top_px[1]:
            lo = mid
        else:
            hi = mid
    return p, lo - y0


def fov_deg(cam):
    """(horizontal, vertical) field of view of the full frame, for a principal point at the image centre."""
    return (2 * math.degrees(math.atan(cam["width"] / 2 / cam["focal_px"])),
            2 * math.degrees(math.atan(cam["height"] / 2 / cam["focal_px"])))