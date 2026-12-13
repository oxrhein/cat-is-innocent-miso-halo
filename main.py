#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

Miso the orange tabby sits in perfect angel pose -- eyes closed, front
paws pressed together, tail curled neatly -- beside an empty plate with
nothing left but crumbs. The single giveaway floats right over her head:
her halo is a pink-frosted donut, sprinkles and all, with one clear bite
taken out of it. Drawn with the standard library only (a tiny rasterizer
plus a zlib PNG encoder), rendered at 2x and box-downsampled to
1024x1024 so every edge stays smooth at thumbnail size.
"""
import math
import os
import struct
import zlib

OUT = 1024
SS = 2
W = OUT * SS
H = OUT * SS
buf = bytearray(W * H * 3)

INK = (43, 36, 54)
WALL = (31, 122, 128)
WALL_DARK = (24, 100, 108)
CREAM = (255, 243, 214)
ORANGE = (244, 150, 58)
ORANGE_DARK = (214, 110, 38)
CREAM_FUR = (255, 236, 204)
PINK = (244, 114, 164)
PINK_DARK = (222, 84, 138)
DOUGH = (232, 178, 102)
WOOD = (146, 94, 58)
WOOD_DARK = (120, 74, 44)


def span(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    r, g, b = color
    base = y * W * 3
    if alpha >= 1.0:
        buf[base + x0 * 3: base + (x1 + 1) * 3] = bytes((r, g, b)) * (x1 - x0 + 1)
    else:
        ia = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = base + x * 3
            buf[i] = int(r * alpha + buf[i] * ia)
            buf[i + 1] = int(g * alpha + buf[i + 1] * ia)
            buf[i + 2] = int(b * alpha + buf[i + 2] * ia)


def rect(x, y, w, h, color, alpha=1.0):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, x * SS, (x + w) * SS - 1, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(yy, (cx - dx) * SS, (cx + dx) * SS, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def poly(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, nodes[i] * SS, nodes[i + 1] * SS, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = 90
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def outlined_ellipse(cx, cy, rx, ry, fill, lw=8):
    ellipse(cx, cy, rx + lw, ry + lw, INK)
    ellipse(cx, cy, rx, ry, fill)


def sparkle(cx, cy, r, color):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], color)


def sprinkle(cx, cy, angle, color):
    dx = 13 * math.cos(angle)
    dy = 13 * math.sin(angle)
    line(cx - dx, cy - dy, cx + dx, cy + dy, 9, color)


def donut_halo(cx, cy):
    # The halo: a frosted donut seen at a slight tilt, bite and all.
    # Dough ring with an ink outline, then the hole punched back out.
    outlined_ellipse(cx, cy, 178, 58, DOUGH, lw=9)
    # Pink frosting covering the top of the ring, dripping at the edges.
    ellipse(cx, cy - 10, 168, 50, PINK)
    for dx, drip in ((-150, 26), (-104, 38), (-52, 24), (6, 40),
                     (62, 26), (116, 36), (154, 22)):
        yy = cy + 16
        ellipse(cx + dx, yy + drip * 0.4, 20, drip, PINK)
    ellipse(cx, cy - 16, 160, 42, (248, 138, 182))
    # The hole: spotlight colour with its own outline, so the ring reads.
    outlined_ellipse(cx, cy - 4, 88, 26, CREAM, lw=7)
    ellipse(cx, cy - 8, 80, 20, (255, 238, 198))
    # Sprinkles scattered over the frosting.
    spots = [(-138, -22, 0.6, (255, 255, 255)), (-96, -38, -0.4, (84, 200, 220)),
             (-58, -18, 1.1, (255, 220, 84)), (-18, -44, 0.2, (140, 230, 150)),
             (26, -22, -0.9, (255, 255, 255)), (70, -40, 0.7, (255, 220, 84)),
             (108, -20, -0.3, (84, 200, 220)), (-118, 8, 1.3, (255, 220, 84)),
             (132, 6, 0.9, (140, 230, 150)), (-30, 14, 0.5, (84, 200, 220)),
             (44, 12, -1.2, (255, 255, 255))]
    for dx, dy, ang, col in spots:
        sprinkle(cx + dx, cy + dy, ang, col)
    # One clear bite out of the right side: wall-coloured scallops
    # eating into the ring, with a pale crumb edge left behind.
    for bx, by, br in ((150, -32, 34), (168, -2, 38), (148, 28, 32)):
        circle(cx + bx, cy + by, br, CREAM)
    for bx, by in ((138, -36), (146, 20), (132, -6)):
        circle(cx + bx, cy + by, 6, DOUGH)


def cat(cx):
    # Tail curled neatly around the base, tip resting by the plate.
    arc(cx - 6, 858, 252, 74, math.pi * 0.92, math.pi * 2.02, 64, INK)
    arc(cx - 6, 858, 252, 74, math.pi * 0.92, math.pi * 2.02, 48, ORANGE)
    for a in (1.25, 1.55, 1.85):
        x = cx - 6 + 252 * math.cos(a * math.pi)
        y = 858 + 74 * math.sin(a * math.pi)
        line(x - 8, y - 20, x + 8, y + 20, 15, ORANGE_DARK)
    circle(cx - 258, 872, 34, INK)
    circle(cx - 258, 872, 27, CREAM_FUR)

    # Sitting body: a wide pear with a cream chest.
    outlined_ellipse(cx, 700, 218, 228, ORANGE, lw=9)
    ellipse(cx, 742, 128, 168, CREAM_FUR)
    # Haunches and neat front feet.
    outlined_ellipse(cx - 178, 856, 86, 62, ORANGE, lw=8)
    outlined_ellipse(cx + 178, 856, 86, 62, ORANGE, lw=8)
    for sgn in (-1, 1):
        outlined_ellipse(cx + sgn * 92, 908, 62, 30, CREAM_FUR, lw=7)
        for toe in (-22, 0, 22):
            line(cx + sgn * 92 + toe, 892, cx + sgn * 92 + toe, 912, 6, INK)

    # Ears, tall and blameless, with pink insides.
    for sgn in (-1, 1):
        poly([(cx + sgn * 150, 392), (cx + sgn * 196, 218),
              (cx + sgn * 58, 302)], INK)
        poly([(cx + sgn * 142, 378), (cx + sgn * 180, 244),
              (cx + sgn * 72, 308)], ORANGE)
        poly([(cx + sgn * 138, 356), (cx + sgn * 162, 272),
              (cx + sgn * 92, 314)], (248, 168, 178))

    # Head: big, round, far too calm.
    outlined_ellipse(cx, 428, 196, 168, ORANGE, lw=9)
    ellipse(cx, 486, 118, 92, CREAM_FUR)
    # Forehead stripes.
    for dx, tilt in ((-64, -14), (0, 0), (64, 14)):
        line(cx + dx, 282, cx + dx + tilt, 330, 17, ORANGE_DARK)
    for sgn in (-1, 1):
        line(cx + sgn * 168, 420, cx + sgn * 196, 438, 15, ORANGE_DARK)
        line(cx + sgn * 164, 470, cx + sgn * 192, 482, 15, ORANGE_DARK)

    # Closed, serene eyes: two downward arcs, lashes and all.
    for sgn in (-1, 1):
        ex = cx + sgn * 82
        arc(ex, 424, 42, 30, math.pi * 0.08, math.pi * 0.92, 13, INK)
        line(ex + sgn * 40, 438, ex + sgn * 58, 428, 9, INK)
        # Raised innocent brows.
        arc(ex, 382, 40, 22, math.pi * 1.12, math.pi * 1.88, 9, ORANGE_DARK)
        # Blush.
        ellipse(cx + sgn * 132, 492, 34, 18, (248, 150, 150), alpha=0.75)

    # Tiny nose and the smallest possible smile.
    poly([(cx - 20, 478), (cx + 20, 478), (cx, 502)], INK)
    poly([(cx - 14, 480), (cx + 14, 480), (cx, 497)], (232, 96, 122))
    arc(cx - 24, 506, 26, 20, math.pi * 0.05, math.pi * 0.85, 9, INK)
    arc(cx + 24, 506, 26, 20, math.pi * 0.15, math.pi * 0.95, 9, INK)

    # Whiskers, perfectly level. Nothing to see here.
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -14), (4, 0), (24, 14)):
            line(cx + sgn * 108, 486 + dy, cx + sgn * 232, 486 + dy + tilt,
                 6, (255, 250, 238))

    # Front paws pressed together in prayer at her chest.
    for sgn in (-1, 1):
        # Forearm rising from the belly to the joined paws.
        line(cx + sgn * 96, 826, cx + sgn * 26, 640, 66, INK)
        line(cx + sgn * 96, 826, cx + sgn * 26, 640, 50, ORANGE)
        # The paw itself, tall and flat against its twin.
        outlined_ellipse(cx + sgn * 24, 612, 34, 76, CREAM_FUR, lw=7)
        for toe in (-14, 8):
            line(cx + sgn * 24 + toe, 556, cx + sgn * 24 + toe, 586, 6, INK)
    # A seam where the paws meet.
    line(cx, 548, cx, 676, 7, INK)


def empty_plate(cx, cy):
    # The plate the donut came from: empty but for crumbs.
    ellipse(cx, cy + 16, 150, 40, (0, 0, 0), alpha=0.18)
    outlined_ellipse(cx, cy, 148, 46, (250, 250, 246), lw=8)
    ellipse(cx, cy - 4, 108, 30, (232, 238, 240))
    ellipse(cx, cy - 6, 104, 27, (244, 247, 248))
    # Crumbs and two escaped sprinkles: all that remains.
    crumbs = [(-62, -8, 9), (-30, 4, 7), (6, -12, 10), (42, 2, 7),
              (70, -8, 8), (-8, 8, 6), (24, -2, 6)]
    for dx, dy, r in crumbs:
        circle(cx + dx, cy + dy, r, DOUGH)
        circle(cx + dx - 2, cy + dy - 2, max(2, r - 4), (246, 204, 140))
    sprinkle(cx - 44, cy - 14, 0.7, PINK_DARK)
    sprinkle(cx + 56, cy + 8, -0.5, (84, 200, 220))
    # A smear of pink frosting where the donut sat.
    arc(cx + 2, cy - 8, 58, 15, math.pi * 0.15, math.pi * 0.75, 11, PINK)


def scene():
    # Teal wall with a soft cream spotlight behind the saint.
    rect(0, 0, OUT, OUT, WALL)
    for y in range(0, 800, 4):
        t = y / 800
        rect(0, y, OUT, 4, (int(36 - 10 * t), int(134 - 22 * t),
                            int(140 - 24 * t)))
    circle(512, 552, 452, CREAM)
    # Wainscot line and wooden table she sits on.
    rect(0, 792, OUT, 10, WALL_DARK)
    rect(0, 802, OUT, 222, WOOD)
    for y in (852, 916, 976):
        rect(0, y, OUT, 7, WOOD_DARK)
    for x in (140, 420, 700, 920):
        rect(x, 802, 6, 50, WOOD_DARK)
    # A round rug under her, because angels sit properly.
    ellipse(512, 922, 340, 74, (196, 74, 84))
    ellipse(512, 922, 308, 62, (214, 96, 104))
    ellipse(512, 922, 262, 48, (196, 74, 84))

    # Angel sparkles around the halo.
    for sx, sy, sr in ((176, 150, 30), (852, 128, 36), (128, 300, 22),
                       (896, 292, 24), (258, 66, 20), (776, 58, 18)):
        sparkle(sx, sy, sr, (255, 226, 140))

    # Shadow, then the cat, then her halo, then the evidence plate.
    ellipse(512, 928, 268, 40, (0, 0, 0), alpha=0.20)
    cat(512)
    # Halo floats just clear of her ear tips, tilted by its own bite.
    donut_halo(512, 176)
    empty_plate(196, 884)
    # One last crumb on the table, halfway to the rug.
    circle(392, 946, 8, DOUGH)
    circle(420, 962, 6, DOUGH)


def downsample():
    out = bytearray(OUT * OUT * 3)
    n = SS * SS
    for y in range(OUT):
        for x in range(OUT):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * W + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * OUT + x) * 3
            out[o] = r // n
            out[o + 1] = g // n
            out[o + 2] = b // n
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = OUT * 3
    for y in range(OUT):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    scene()
    pixels = downsample()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, pixels)
    with open(path, "rb") as fh:
        head = fh.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    width, height = struct.unpack(">II", head[16:24])
    assert (width, height) == (1024, 1024), (width, height)
    assert size <= 1024 * 1024, size
    print(f"entry.png {width}x{height} {size} bytes -> {path}")


if __name__ == "__main__":
    main()
