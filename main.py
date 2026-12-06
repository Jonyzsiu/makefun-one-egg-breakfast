#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast.

Paints a legendary one-egg breakfast as a 1024x1024 PNG and writes it to
/output/entry.png: a golden cloud-egg dome rising from a crispy potato-rosti
nest on a sage-green plate, with roasted tomato halves, chives, chilli oil
and steam, on a wooden table with a linen napkin and a fork.

Only the Python standard library is used, so the program runs anywhere
python3 runs. The picture is fully deterministic: same bytes every run.
"""

import math
import os
import random
import struct
import zlib

W = H = 1024
OUT = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
RNG = random.Random(20261206)

buf = bytearray(W * H * 3)


def _clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def fill_span(y, x0, x1, rgb, alpha=1.0):
    """Fill a horizontal span of row y with rgb (alpha 0..1 over the buffer)."""
    if y < 0 or y >= H:
        return
    x0 = _clip(int(x0), 0, W - 1)
    x1 = _clip(int(x1), 0, W - 1)
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        buf[base:base + n * 3] = bytes(rgb) * n
    else:
        r, g, b = rgb
        for i in range(n):
            o = base + i * 3
            buf[o] = int(buf[o] * (1 - alpha) + r * alpha)
            buf[o + 1] = int(buf[o + 1] * (1 - alpha) + g * alpha)
            buf[o + 2] = int(buf[o + 2] * (1 - alpha) + b * alpha)


def disc(cx, cy, r, rgb, alpha=1.0):
    """Filled disc with a soft 1px rim."""
    r = int(r)
    for y in range(cy - r - 1, cy + r + 2):
        dy = y - cy
        if abs(dy) > r + 1:
            continue
        dx = int(math.sqrt(max(0, (r + 0.5) ** 2 - dy * dy)))
        a = alpha if abs(dy) <= r else alpha * 0.4
        fill_span(y, cx - dx, cx + dx, rgb, a)


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0, y0=None, y1=None):
    """Filled ellipse; optional vertical colour handled by the caller."""
    for y in range(max(0, cy - ry) if y0 is None else y0,
                   min(H, cy + ry + 1) if y1 is None else y1):
        t = (y - cy) / float(ry)
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        fill_span(y, cx - dx, cx + dx, rgb, alpha)


def vgrad_ellipse(cx, cy, rx, ry, top, bottom, alpha=1.0):
    """Ellipse shaded top colour -> bottom colour, row by row."""
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        t = (y - (cy - ry)) / float(2 * ry)
        t = _clip(t, 0.0, 1.0)
        rgb = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        tt = (y - cy) / float(ry)
        if abs(tt) > 1:
            continue
        dx = int(rx * math.sqrt(1 - tt * tt))
        fill_span(y, cx - dx, cx + dx, rgb, alpha)


def thick_line(x0, y0, x1, y1, width, rgb, alpha=1.0):
    """Short thick line stamped as a row of discs."""
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) / 2) + 1)
    for i in range(steps + 1):
        t = i / float(steps)
        disc(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t),
             max(1, width // 2), rgb, alpha)


def ring(cx, cy, r_out, r_in, rgb, alpha=1.0):
    ellipse(cx, cy, r_out, r_out, rgb, alpha)
    ellipse(cx, cy, r_in, r_in, (243, 234, 214), alpha)


# ---------------------------------------------------------------- table
for y in range(H):
    t = y / float(H)
    rgb = tuple(int((185 + (138 - 185) * t) if i == 0 else
                    (138 + (95 - 138) * t) if i == 1 else
                    (90 + (56 - 90) * t)) for i in range(3))
    fill_span(y, 0, W - 1, rgb)

# plank seams + grain
for py in (170, 341, 512, 683, 854):
    fill_span(py, 0, W - 1, (110, 76, 44), 0.55)
    fill_span(py + 1, 0, W - 1, (210, 165, 115), 0.35)
for _ in range(46):
    gy = RNG.randrange(20, H - 20)
    phase = RNG.uniform(0, 6.28)
    amp = RNG.uniform(2, 6)
    shade = RNG.choice([(120, 84, 48), (200, 155, 105)])
    for x in range(0, W, 4):
        yy = int(gy + amp * math.sin(x / 90.0 + phase))
        fill_span(yy, x, x + 3, shade, 0.22)

# ---------------------------------------------------------------- napkin
# linen napkin, bottom-left, drawn before the plate so the plate overlaps it
for y in range(800, 1024):
    fill_span(y, 24, 372, (168, 182, 196))
for y in range(800, 1024, 12):
    fill_span(y, 24, 372, (140, 156, 172), 0.5)
ellipse(96, 872, 34, 20, (196, 206, 216), 0.8)  # folded corner highlight

# ---------------------------------------------------------------- plate
ellipse(526, 522, 402, 402, (58, 40, 24), 0.38)          # plate shadow
ellipse(512, 500, 398, 398, (111, 127, 94))              # sage rim
ellipse(512, 500, 362, 362, (243, 234, 214))             # cream well
ring(512, 500, 366, 358, (190, 164, 96))                 # thin gold ring
ellipse(400, 392, 200, 90, (255, 255, 255), 0.10)        # rim light

# ---------------------------------------------------------------- rosti nest
# a ring of crispy golden shreds around the dome
SHRED_COLORS = [(201, 143, 61), (168, 111, 36), (224, 170, 82),
                (138, 90, 30), (214, 154, 66)]
for _ in range(240):
    ang = RNG.uniform(0, 6.283)
    rad = RNG.uniform(238, 302)
    sx = 512 + int(rad * math.cos(ang))
    sy = 500 + int(rad * math.sin(ang)) - 8
    leng = RNG.uniform(24, 46)
    tang = ang + math.pi / 2 + RNG.uniform(-0.5, 0.5)
    ex = sx + int(leng * math.cos(tang))
    ey = sy + int(leng * math.sin(tang))
    thick_line(sx, sy, ex, ey, RNG.choice((5, 6, 7)),
               RNG.choice(SHRED_COLORS), 0.95)
    if RNG.random() < 0.3:  # darker crisp tip
        disc(ex, ey, 3, (120, 78, 26), 0.8)

# ---------------------------------------------------------------- cloud dome
vgrad_ellipse(512, 498, 236, 204, (250, 216, 122), (232, 168, 62))
ellipse(452, 428, 150, 110, (255, 232, 160), 0.28)       # sunny top-left
# browned freckles where the cloud caught the heat
for _ in range(38):
    ang = RNG.uniform(0, 6.283)
    rad = RNG.uniform(0, 0.92)
    fx = 512 + int(236 * rad * math.cos(ang))
    fy = 498 + int(204 * rad * math.sin(ang))
    disc(fx, fy, RNG.choice((4, 6, 8, 11)),
         RNG.choice([(185, 122, 30), (160, 100, 26), (205, 140, 44)]), 0.32)
# flaky-salt sparkle
for _ in range(26):
    ang = RNG.uniform(0, 6.283)
    rad = RNG.uniform(0, 0.85)
    sx = 512 + int(236 * rad * math.cos(ang))
    sy = 498 + int(204 * rad * math.sin(ang))
    disc(sx, sy, 2, (255, 250, 235), 0.85)

# ---------------------------------------------------------------- yolk drizzle
# glossy deep-gold ribbon poured across the dome in one slow zigzag
for x in range(330, 696, 8):
    y = 462 + int(30 * math.sin((x - 330) / 366.0 * math.pi * 1.7))
    disc(x, y, 13, (232, 138, 4), 0.95)
    disc(x - 3, y - 4, 5, (255, 196, 64), 0.9)
for x in range(360, 660, 10):
    y = 548 + int(16 * math.sin((x - 360) / 300.0 * math.pi * 2.0))
    disc(x, y, 8, (232, 138, 4), 0.9)
    disc(x - 2, y - 3, 3, (255, 196, 64), 0.85)

# ---------------------------------------------------------------- tomatoes
for (tx, ty) in ((332, 700), (700, 688)):
    ellipse(tx + 6, ty + 10, 64, 60, (58, 40, 24), 0.30)
    disc(tx, ty, 62, (178, 52, 40))
    disc(tx, ty, 48, (226, 82, 58))
    disc(tx, ty, 34, (240, 133, 118))
    for k in range(5):
        ang = k * 1.256 + 0.4
        disc(tx + int(20 * math.cos(ang)), ty + int(20 * math.sin(ang)),
             5, (250, 214, 178), 0.9)
    ellipse(tx - 18, ty - 22, 22, 12, (255, 255, 255), 0.45)

# ---------------------------------------------------------------- chives + chilli
for _ in range(46):
    ang = RNG.uniform(0, 6.283)
    rad = RNG.uniform(0, 0.95)
    cx = 512 + int(236 * rad * math.cos(ang))
    cy = 498 + int(204 * rad * math.sin(ang))
    a2 = RNG.uniform(0, 3.14)
    thick_line(cx, cy, cx + int(11 * math.cos(a2)), cy + int(11 * math.sin(a2)),
               3, RNG.choice([(63, 122, 46), (93, 162, 68)]), 0.95)
for _ in range(12):
    ang = RNG.uniform(0, 6.283)
    rad = RNG.uniform(0.55, 0.95)
    cx = 512 + int(236 * rad * math.cos(ang))
    cy = 498 + int(204 * rad * math.sin(ang))
    disc(cx, cy, 7, (211, 84, 0), 0.95)
    disc(cx - 2, cy - 2, 2, (255, 150, 60), 0.9)

# ---------------------------------------------------------------- fork
ellipse(912, 540, 30, 260, (58, 40, 24), 0.25)           # fork shadow
for y in range(268, 800):
    t = (y - 268) / 532.0
    grey = int(201 - 40 * t)
    fill_span(y, 900, 926, (grey, grey + 5, grey + 10))
for tx in (884, 900, 916, 932):
    for y in range(180, 268):
        fill_span(y, tx, tx + 9, (188, 194, 200))
fill_span(262, 880, 946, (170, 176, 182))
for y in range(180, 196):
    fill_span(y, 880, 946, (225, 230, 235), 0.7)

# ---------------------------------------------------------------- steam
for base, ph in ((432, 0.0), (512, 2.1), (596, 4.2)):
    for y in range(120, 300, 6):
        cx = int(base + 18 * math.sin(y / 42.0 + ph))
        disc(cx, y, 13, (255, 255, 255), 0.10)

# ---------------------------------------------------------------- caption
FONT = {
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "·": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def draw_text(text, x0, y0, scale, rgb):
    x = x0
    for ch in text:
        glyph = FONT.get(ch, FONT[" "])
        for row, bits in enumerate(glyph):
            for col, bit in enumerate(bits):
                if bit == "1":
                    for dy in range(scale):
                        fill_span(y0 + row * scale + dy,
                                  x + col * scale,
                                  x + col * scale + scale - 1, rgb)
        x += 6 * scale


CAPTION = "ONE EGG · ONE LEGEND"
draw_text(CAPTION, (W - len(CAPTION) * 18) // 2, 952, 3, (74, 47, 24))


# ---------------------------------------------------------------- png out
def _chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data +
            struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def main():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n" +
           _chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           _chunk(b"IEND", b""))
    outdir = os.path.dirname(OUT)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes)" % (OUT, len(png)))


if __name__ == "__main__":
    main()
