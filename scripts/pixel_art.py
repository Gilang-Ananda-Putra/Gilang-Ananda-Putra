#!/usr/bin/env python3
"""
Generator SVG animasi pixel untuk profil GitHub.

  text  : tulisan yang tersusun dari pixel satu per satu (terbang lalu menyatu)
  image : foto yang tersusun dari pixel (mode scan / random / center)

Contoh:
  python scripts/pixel_art.py text --out dist/pixel-text.svg
  python scripts/pixel_art.py image --src "assets/foto.*" --out dist/pixel-photo.svg
"""
import argparse, glob, os, random, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

BG = "#0d1117"
GREEN = "#61D365"
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
    "/usr/share/fonts/dejavu/DejaVuSansMono-Bold.ttf",
]


def load_font(size):
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp(c1, c2, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def rgb_hex(c):
    return "#%02x%02x%02x" % c


def gradient(stops, t):
    n = len(stops) - 1
    i = min(int(t * n), n - 1)
    return lerp(stops[i], stops[i + 1], t * n - i)


def delay_for(mode, x, y, cols, rows, spread):
    if mode == "scan":
        base = (y * cols + x) / (cols * rows)
        return spread * min(1.0, base + random.uniform(0, 0.012))
    if mode == "ltr":
        return spread * min(1.0, (x + random.uniform(0, 3.5)) / (cols + 3.5))
    if mode == "center":
        cx, cy = cols / 2, rows / 2
        d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
        m = (cx ** 2 + cy ** 2) ** 0.5
        return spread * min(1.0, d / m + random.uniform(0, 0.05))
    return random.uniform(0, spread)


def build_svg(pix, cols, rows, cell, W, H, ox, oy, mode, spread, scatter,
              gap=0.5, extra_defs="", extra_body="", cursor=None):
    T = round(spread / 0.4, 2)
    random.seed(7)
    rects = []
    for (x, y, col) in pix:
        d = delay_for(mode, x, y, cols, rows, spread)
        dx = random.randint(-scatter, scatter)
        dy = random.randint(-scatter, scatter)
        rects.append(
            f'<rect class="p" x="{ox + x * cell}" y="{oy + y * cell}" '
            f'width="{cell - gap}" height="{cell - gap}" rx="{min(1.5, cell / 4)}" '
            f'fill="{col}" style="--x:{dx}px;--y:{dy}px;animation-delay:{d:.2f}s"/>'
        )
    cur = ""
    if cursor:
        cx, cy, cw, ch = cursor
        cur = (f'<rect class="cur" x="{cx}" y="{cy}" width="{cw}" height="{ch}" '
               f'fill="{GREEN}"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
.p{{transform-box:fill-box;transform-origin:center;animation:fly {T}s cubic-bezier(.22,.8,.25,1) infinite backwards}}
@keyframes fly{{
0%{{opacity:0;transform:translate(var(--x),var(--y)) scale(.1)}}
6%{{opacity:1;transform:translate(0,0) scale(1)}}
90%{{opacity:1;transform:translate(0,0) scale(1)}}
100%{{opacity:0;transform:translate(0,0) scale(0)}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{0%,50%{{opacity:1}}50.1%,100%{{opacity:0}}}}
.bar{{transform-box:fill-box;transform-origin:left center;animation:load {T}s linear infinite}}
@keyframes load{{0%{{transform:scaleX(0);opacity:1}}{round(spread / T * 100, 1)}%{{transform:scaleX(1);opacity:1}}90%{{transform:scaleX(1);opacity:1}}100%{{transform:scaleX(1);opacity:0}}}}
</style>
<defs>{extra_defs}</defs>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{BG}" stroke="{GREEN}" stroke-opacity=".55" stroke-width="2"/>
<g stroke="{GREEN}" stroke-width="3" fill="none" stroke-linecap="round">
<path d="M14 34V14h20"/><path d="M{W - 34} 14h20v20"/><path d="M14 {H - 34}v20h20"/><path d="M{W - 34} {H - 14}h20v-20"/></g>
{''.join(rects)}
{cur}
{extra_body}
</svg>'''
    return svg


def cmd_text(a):
    lines = a.lines
    sizes = [a.size] + [max(10, a.size // 2)] * (len(lines) - 1)
    stops = [hex_to_rgb(c) for c in ("#2ea043", "#61D365", "#d2ffd6")]
    blocks = []
    for txt, sz in zip(lines, sizes):
        font = load_font(sz)
        im = Image.new("L", (sz * len(txt) + 20, sz * 2), 0)
        dr = ImageDraw.Draw(im)
        dr.fontmode = "1"
        dr.text((4, 2), txt, font=font, fill=255)
        bbox = im.getbbox()
        blocks.append(im.crop(bbox))
    gap_rows = 5
    cols = max(b.width for b in blocks)
    rows = sum(b.height for b in blocks) + gap_rows * (len(blocks) - 1)
    pad_x, pad_y = 44, 44
    cell = max(2, (a.width - 2 * pad_x) // cols)
    W = cols * cell + 2 * pad_x
    H = rows * cell + 2 * pad_y
    pix = []
    y0 = 0
    last = None
    for bi, b in enumerate(blocks):
        xo = (cols - b.width) // 2
        for y in range(b.height):
            for x in range(b.width):
                if b.getpixel((x, y)) > 127:
                    gx = x + xo
                    if bi == 0:
                        col = rgb_hex(gradient(stops, gx / cols))
                    else:
                        col = "#8b949e"
                    pix.append((gx, y0 + y, col))
                    last = (gx, y0 + y)
        y0 += b.height + gap_rows
    cur = None
    if last:
        h_last = blocks[-1].height
        right = max(x for (x, y, c) in pix if y >= y0 - gap_rows - h_last)
        cur = (pad_x + (right + 2) * cell, pad_y + (y0 - gap_rows - h_last) * cell,
               cell * 2, h_last * cell)
    svg = build_svg(pix, cols, rows, cell, W, H, pad_x, pad_y, "ltr",
                    a.spread, 160, cursor=cur)
    write(a.out, svg, len(pix))


def cmd_image(a):
    files = sorted(glob.glob(a.src))
    if not files:
        print(f"[skip] foto tidak ditemukan: {a.src}")
        return
    im = Image.open(files[0]).convert("RGBA")
    if a.circle:
        s = min(im.size)
        l, t = (im.width - s) // 2, (im.height - s) // 2
        im = im.crop((l, t, l + s, t + s))
    im.thumbnail((a.grid, a.grid), Image.LANCZOS)
    im = im.resize((max(1, round(im.width)), max(1, round(im.height))))
    rgb = ImageEnhance.Color(im.convert("RGB")).enhance(1.25)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.1)
    alpha = im.split()[3]
    cols, rows = im.size
    if a.circle:
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).ellipse((0, 0, cols - 1, rows - 1), fill=255)
    pix = []
    for y in range(rows):
        for x in range(cols):
            if alpha.getpixel((x, y)) < 40:
                continue
            if a.circle and mask.getpixel((x, y)) == 0:
                continue
            pix.append((x, y, rgb_hex(rgb.getpixel((x, y)))))
    cell = max(3, a.size // max(cols, rows))
    pad = 40
    bar_h = 26
    W = cols * cell + 2 * pad
    H = rows * cell + 2 * pad + bar_h
    bw = W - 2 * pad
    by = pad + rows * cell + 12
    body = (f'<rect x="{pad}" y="{by}" width="{bw}" height="8" rx="4" fill="#21262d"/>'
            f'<rect class="bar" x="{pad}" y="{by}" width="{bw}" height="8" rx="4" fill="{GREEN}"/>')
    svg = build_svg(pix, cols, rows, cell, W, H, pad, pad, a.mode, a.spread, 220,
                    gap=0.6, extra_body=body)
    write(a.out, svg, len(pix))


def cmd_rpg(a):
    """Kartu stat ala RPG: bar skill terisi animasi."""
    skills = []
    for it in a.skills:
        name, val = it.rsplit("=", 1)
        skills.append((name.strip().upper(), max(0, min(100, int(val)))))
    W = 640
    row_h = 38
    H = 120 + row_h * len(skills)
    bar_x, bar_w = 190, 380
    T = 9
    parts = []
    for i, (name, val) in enumerate(skills):
        y = 96 + i * row_h
        segs = 20
        on = round(val / 100 * segs)
        sw = bar_w / segs
        for k in range(segs):
            fill = GREEN if k < on else "#21262d"
            anim = ""
            if k < on:
                dly = 0.25 * i + 0.05 * k
                anim = f' class="seg" style="animation-delay:{dly:.2f}s"'
            parts.append(f'<rect{anim} x="{bar_x + k * sw:.1f}" y="{y}" width="{sw - 3:.1f}" height="16" rx="2" fill="{fill}"/>')
        parts.append(f'<text x="40" y="{y + 13}" class="lb">{name}</text>')
        parts.append(f'<text x="{bar_x + bar_w + 14}" y="{y + 13}" class="lb dim">{val}</text>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
.lb{{font:700 14px "JetBrains Mono","DejaVu Sans Mono",Consolas,monospace;fill:#c9d1d9;letter-spacing:1px}}
.dim{{fill:#8b949e}}
.ti{{font:700 18px "JetBrains Mono","DejaVu Sans Mono",Consolas,monospace;fill:{GREEN};letter-spacing:3px}}
.seg{{transform-box:fill-box;transform-origin:left center;animation:fill {T}s ease-out infinite backwards}}
@keyframes fill{{0%{{opacity:0;transform:scaleX(0)}}5%{{opacity:1;transform:scaleX(1)}}88%{{opacity:1;transform:scaleX(1)}}100%{{opacity:0;transform:scaleX(1)}}}}
.cur{{animation:blink 1s steps(1) infinite}}
@keyframes blink{{0%,50%{{opacity:1}}50.1%,100%{{opacity:0}}}}
</style>
<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{BG}" stroke="{GREEN}" stroke-opacity=".55" stroke-width="2"/>
<g stroke="{GREEN}" stroke-width="3" fill="none" stroke-linecap="round">
<path d="M14 34V14h20"/><path d="M{W - 34} 14h20v20"/><path d="M14 {H - 34}v20h20"/><path d="M{W - 34} {H - 14}h20v-20"/></g>
<text x="40" y="52" class="ti">PLAYER STATS</text>
<rect class="cur" x="{40 + 12 * 14 + 8}" y="36" width="10" height="18" fill="{GREEN}"/>
<text x="{W - 40}" y="52" class="lb dim" text-anchor="end">{a.title}</text>
<line x1="40" y1="68" x2="{W - 40}" y2="68" stroke="#21262d" stroke-width="2"/>
{''.join(parts)}
</svg>'''
    write(a.out, svg, len(skills))


def write(path, svg, n):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"[ok] {path}  pixel={n}  ukuran={len(svg) / 1024:.0f} KB")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("text")
    t.add_argument("--lines", nargs="+",
                   default=["GILANG ANANDA PUTRA", "COMPUTER SCIENCE STUDENT"])
    t.add_argument("--size", type=int, default=22)
    t.add_argument("--width", type=int, default=900)
    t.add_argument("--spread", type=float, default=5)
    t.add_argument("--out", default="dist/pixel-text.svg")
    t.set_defaults(fn=cmd_text)
    i = sp.add_parser("image")
    i.add_argument("--src", default="assets/foto.*")
    i.add_argument("--grid", type=int, default=56, help="jumlah pixel sisi terpanjang")
    i.add_argument("--size", type=int, default=420, help="lebar gambar (px)")
    i.add_argument("--mode", choices=["scan", "random", "center"], default="scan")
    i.add_argument("--spread", type=float, default=6)
    i.add_argument("--circle", action="store_true", help="potong jadi lingkaran")
    i.add_argument("--out", default="dist/pixel-photo.svg")
    i.set_defaults(fn=cmd_image)
    r = sp.add_parser("rpg")
    r.add_argument("--skills", nargs="+", default=["PHP=75", "PYTHON=70", "HTML/CSS=85", "JAVASCRIPT=65", "MYSQL=70", "LINUX=55"])
    r.add_argument("--title", default="LEVEL: STUDENT")
    r.add_argument("--out", default="dist/rpg-stats.svg")
    r.set_defaults(fn=cmd_rpg)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
