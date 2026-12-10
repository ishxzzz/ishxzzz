#!/usr/bin/env python3
"""
Build dark.svg and light.svg: VISUAL.MAP (dithered portrait) + SYSTEM.INFO banner.

Run from the repo root:
    python scripts/build_banner.py

Inputs (in assets/):
    source-photo.png   your photo
    mask.png           optional subject mask (white = you). Made once by
                       scripts/make_mask.py; if missing the whole frame is used.

The portrait is a 300x340 1-bit Floyd-Steinberg (serpentine) dither drawn as
1px dots in plain SVG paths. No raster image is embedded, no JavaScript, no
external files. Animation is SMIL only: dots fade in, hold, drift away, language icons fade in and out, dots reform.
Without SMIL support the portrait simply shows as a still image.

Only facts in PROFILE below are shown. Edit it and re-run.
"""
import html
import os
import random

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PHOTO = os.path.join(ROOT, "assets", "source-photo.png")
MASK = os.path.join(ROOT, "assets", "mask.png")

PROFILE = {
    "handle": "ishxzzz",
    "window_title": "profile.sh --live",
    "rows": [
        ("Subject", "Ishani"),
        ("Role", "BCA Student"),
        ("Origin", "Kolkata · India"),
        ("Education", "BCA · 3rd Year"),
        ("Status", "Studying + Building"),
        ("Focus", "GenAI · ML · Deep Learning"),
        ("Ops", "MLOps · DevOps"),
        ("Data", "Data Science"),
        ("Core.Lang", "Python"),
        ("Core.ML", "TensorFlow · Keras · OpenCV"),
        ("Grid.GitHub", "ishxzzz"),
    ],
    "footer_left": "ALL SYSTEMS NOMINAL",
    "footer_right": "UTC+5:30 · KOLKATA NODE",
    "aria": ("Animated terminal profile for Ishani (ishxzzz), a third-year BCA student "
             "in Kolkata focused on generative AI, machine learning, deep learning, "
             "MLOps and data science, with a dithered portrait."),
}

W, H = 1180, 610
PW, PH = 300, 340                 # portrait size in dots
CROP = (150, 0, 900, 1020)        # x, y, w, h in source pixels (face centred)
MONO = "ui-monospace,SFMono-Regular,Consolas,monospace"
CW = 8.47                          # glyph advance used for textLength
LOOP = 31.0                        # seconds: photo in, hold, dissolve, then the icons one at a time
EASE = "0.4 0 0.2 1"               # smooth in/out for every transition

# Symbols shown one at a time in VISUAL.MAP after the photo dissolves, built from dots: (key, label).
# "python" and "jupyter" are drawn marks; any other key is printed as the symbol text itself.
# Edit, reorder or remove any you don't want.
ICONS = [("jupyter", "Jupyter"), ("python", "Python"), ("TF", "TensorFlow"), ("K", "Keras"),
         ("CV", "OpenCV"), ("JS", "JavaScript"), ("<>", "HTML"), ("{}", "CSS"), ("SQL", "SQL")]

THEMES = {
    "dark": dict(
        outer="#0A101F", win="#0D1628", panel="#101B30", line="#25344C",
        label="#8291A8", value="#DDE7F5", accent="#22D3EE", dots="#AA9BEF",
        ok="#10B981", live="#FF4D5A", pill_op=".16", shadow_op=".28",
        shadow_col="#02050B", invert=False, dot_op=".94", leader=".45",
    ),
    "light": dict(
        outer="#E6EEF9", win="#FFFFFF", panel="#F5F8FD", line="#CCD9EA",
        label="#5B6B82", value="#0F172A", accent="#0E7490", dots="#27368F",
        ok="#059669", live="#E11D48", pill_op=".12", shadow_op=".16",
        shadow_col="#1E3A8A", invert=True, dot_op=".92", leader=".7",
    ),
}


# ---------------------------------------------------------------- portrait
def load_density(invert):
    """Return float array PHxPW in 0..1 = probability of a dot, and a bool mask."""
    img = cv2.imread(PHOTO)
    if img is None:
        raise SystemExit(f"missing {PHOTO}")
    ih, iw = img.shape[:2]
    mask = cv2.imread(MASK, 0) if os.path.exists(MASK) else np.full((ih, iw), 255, np.uint8)
    x, y, w, h = CROP
    img, mask = img[y:y + h, x:x + w], mask[y:y + h, x:x + w]

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # local contrast so a flatly lit face gets real highlights and shadows
    clahe = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(6, 6))
    gray = clahe.apply(gray)
    gray = cv2.resize(gray, (PW, PH), interpolation=cv2.INTER_AREA)
    m = cv2.resize(mask, (PW, PH), interpolation=cv2.INTER_AREA) > 127

    g = gray.astype(np.float32) / 255.0
    g = np.clip((g - 0.04) / 0.92, 0, 1)
    g = np.power(g, 0.85)
    if invert:
        d = 1.0 - g
        d = 0.05 + 0.95 * d          # light theme: shadows carry the ink
    else:
        d = 0.10 + 0.90 * g          # dark theme: highlights carry the ink
    # soft oval vignette: hides leftover background and the cut edges
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    r = np.sqrt(((xx / PW - 0.50) / 0.50) ** 2 + ((yy / PH - 0.47) / 0.53) ** 2)
    t = np.clip((r - 0.62) / 0.38, 0, 1)
    vig = 1.0 - t * t * (3 - 2 * t)
    m = m & (vig > 0.03)
    d = np.where(m, d * vig, 0.0)
    return d, m


def dither(d, m):
    """Floyd-Steinberg, serpentine. Returns list of (x, y) dots."""
    a = d.astype(np.float64).copy()
    out = []
    ph, pw = d.shape
    for y in range(ph):
        xs = range(pw) if y % 2 == 0 else range(pw - 1, -1, -1)
        sgn = 1 if y % 2 == 0 else -1
        for x in xs:
            if not m[y, x]:
                continue
            old = a[y, x]
            new = 1.0 if old >= 0.5 else 0.0
            if new:
                out.append((x, y))
            err = old - new
            for dx, dy, wgt in ((sgn, 0, 7 / 16), (-sgn, 1, 3 / 16), (0, 1, 5 / 16), (sgn, 1, 1 / 16)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < pw and 0 <= ny < ph and m[ny, nx]:
                    a[ny, nx] += err * wgt
    return out


def portrait_paths(dots, T, ox, oy, seed=11):
    """Split dots into random chunks; each chunk is one animated <path>."""
    rnd = random.Random(seed)
    N = 220
    D = LOOP                                   # loop length in seconds
    chunks = [[] for _ in range(N)]
    for p in dots:
        chunks[rnd.randrange(N)].append(p)
    out = []
    for c in chunks:
        if not c:
            continue
        c.sort(key=lambda p: (p[1], p[0]))
        d = "".join(f"M{ox + x} {oy + y}h1" for x, y in c)
        # fade in (staggered), hold, drift away, reform on loop
        r = rnd.uniform(0.05, 1.6)
        k = rnd.uniform(8.5, 10.0)
        dx, dy = rnd.uniform(-14, 14), rnd.uniform(-24, -8)
        kt = [0, r, r + 1.2, k, k + 1.6, k + 1.7, D]
        kts = ";".join(f"{t / D:.4f}" for t in kt)
        op = T["dot_op"]
        ov = ";".join(["0", "0", op, op, "0", "0", "0"])
        tv = ";".join(["0 0", "0 0", "0 0", "0 0", f"{dx:.1f} {dy:.1f}", "0 0", "0 0"])
        sp = ";".join([EASE] * 6)
        out.append(
            f'<path d="{d}" fill="none" stroke="{T["dots"]}" stroke-width="1" opacity="{op}">'
            f'<animateTransform attributeName="transform" type="translate" begin="0s" dur="{D:g}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="{sp}" keyTimes="{kts}" values="{tv}"/>'
            f'<animate attributeName="opacity" begin="0s" dur="{D:g}s" repeatCount="indefinite" '
            f'calcMode="spline" keySplines="{sp}" keyTimes="{kts}" values="{ov}"/></path>'
        )
    return "".join(out)



def _font(size):
    for name in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", "DejaVuSansMono-Bold.ttf",
                 "consolab.ttf", "Consolas Bold.ttf", "/System/Library/Fonts/Menlo.ttc", "Menlo.ttc"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    raise SystemExit("no monospace TTF found for the symbols; set a path in _font()")


def _python_mark(d, u):
    """Simplified two-hook Python mark. Second hook is the first rotated 180 degrees, dimmer."""
    hook = [(62, 14), (30, 14), (30, 43), (68, 43)]
    for pts, val, eye in ((hook, 255, (55, 14)), ([(100 - x, 100 - y) for x, y in hook], 160, (45, 86))):
        P = [(x * u, y * u) for x, y in pts]
        d.line(P, fill=val, width=int(15 * u), joint="curve")
        for x, y in (P[0], P[-1]):
            d.ellipse([x - 7.5 * u, y - 7.5 * u, x + 7.5 * u, y + 7.5 * u], fill=val)
        ex, ey = eye
        d.ellipse([(ex - 2.6) * u, (ey - 2.6) * u, (ex + 2.6) * u, (ey + 2.6) * u], fill=0)


def _jupyter_mark(d, u):
    """Simplified Jupyter mark: two arcs around the middle plus three small dots."""
    box = [14 * u, 24 * u, 86 * u, 76 * u]
    d.arc(box, 200, 340, fill=255, width=int(9 * u))
    d.arc(box, 20, 160, fill=255, width=int(9 * u))
    for cx, cy, r, val in ((84, 14, 5.5, 200), (17, 86, 4.5, 200), (13, 20, 3.2, 200)):
        d.ellipse([(cx - r) * u, (cy - r) * u, (cx + r) * u, (cy + r) * u], fill=val)


def icon_dots(key, tile):
    """Dither one symbol (no frame) into 1px dots, same style as the photo."""
    SS = 4                                            # draw large, shrink for smooth edges
    big = tile * SS
    img = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(img)
    if key == "python":
        _python_mark(d, big / 100)
    elif key == "jupyter":
        _jupyter_mark(d, big / 100)
    else:
        scale = {1: 0.78, 2: 0.52, 3: 0.40}.get(len(key), 0.34)
        d.text((big / 2, big / 2), key, fill=255, font=_font(int(big * scale)), anchor="mm")
    img = img.resize((tile, tile), Image.LANCZOS)
    dens = np.asarray(img, dtype=np.float32) / 255.0
    dens = np.where(dens > 0.04, 0.15 + 0.85 * dens, 0.0)
    return dither(dens, dens > 0)


def icons_svg(T):
    """One language symbol at a time, in the middle of the frame. Each is built from dots like the
    photo: it assembles from scattered dots, holds briefly, drifts away as the next one forms."""
    D = LOOP
    TILE = 150
    x = int(round(49 + (390 - TILE) / 2))
    y = int(round(124 + (414 - TILE - 30) / 2))
    SLOT = 2.0                                   # seconds between one symbol starting and the next
    rnd = random.Random(21)
    out = []
    for n, (glyph, label) in enumerate(ICONS):
        col = T["dots"] if n % 2 == 0 else T["accent"]
        dots = icon_dots(glyph, TILE)
        t0 = 10.2 + n * SLOT
        NCH = 24
        chunks = [[] for _ in range(NCH)]
        for p in dots:
            chunks[rnd.randrange(NCH)].append(p)
        for c in chunks:
            if not c:
                continue
            c.sort(key=lambda p: (p[1], p[0]))
            dpath = "".join(f"M{x + px} {y + py}h1" for px, py in c)
            r = t0 + rnd.uniform(0.0, 0.8)           # dots arrive in scattered order
            k = t0 + rnd.uniform(2.0, 2.4)           # then leave together, like the photo
            dx, dy = rnd.uniform(-12, 12), rnd.uniform(-22, -8)
            sx, sy = rnd.uniform(-10, 10), rnd.uniform(6, 16)       # dots arrive from below
            kt = [0, r, r + 0.9, k, k + 1.0, k + 1.1, D]
            kts = ";".join(f"{t / D:.4f}" for t in kt)
            sp = ";".join([EASE] * 6)
            ov = "0;0;.94;.94;0;0;0"
            tv = ";".join([f"{sx:.1f} {sy:.1f}", f"{sx:.1f} {sy:.1f}", "0 0", "0 0",
                           f"{dx:.1f} {dy:.1f}", f"{sx:.1f} {sy:.1f}", f"{sx:.1f} {sy:.1f}"])
            out.append(
                f'<path d="{dpath}" fill="none" stroke="{col}" stroke-width="1" opacity="0">'
                f'<animate attributeName="opacity" begin="0s" dur="{D:g}s" repeatCount="indefinite" '
                f'calcMode="spline" keySplines="{sp}" keyTimes="{kts}" values="{ov}"/>'
                f'<animateTransform attributeName="transform" type="translate" begin="0s" dur="{D:g}s" '
                f'repeatCount="indefinite" calcMode="spline" keySplines="{sp}" keyTimes="{kts}" values="{tv}"/></path>'
            )
        lt = [0, t0 + 0.9, t0 + 1.7, t0 + 2.0, t0 + 2.8, D]
        lkts = ";".join(f"{t / D:.4f}" for t in lt)
        out.append(
            f'<text x="{x + TILE / 2:.1f}" y="{y + TILE + 28}" text-anchor="middle" fill="{T["label"]}" '
            f'font-family="{MONO}" font-size="13" letter-spacing="1" opacity="0">{html.escape(label)}'
            f'<animate attributeName="opacity" begin="0s" dur="{D:g}s" repeatCount="indefinite" '
            f'calcMode="spline" keySplines="{";".join([EASE] * 5)}" keyTimes="{lkts}" values="0;0;1;1;0;0"/></text>'
        )
    return "".join(out)


# ---------------------------------------------------------------- svg
def build(name, T):
    e = html.escape
    density, mask = load_density(T["invert"])
    dots = dither(density, mask)
    ox, oy = 49 + (390 - PW) // 2, 124 + (414 - PH) // 2

    o = []
    a = o.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
      f'role="img" aria-labelledby="title desc"><title id="title">Ishani\'s live system profile</title>'
      f'<desc id="desc">{e(PROFILE["aria"])}</desc>')
    a(f'<defs><filter id="shadow" x="-20%" y="-20%" width="140%" height="150%">'
      f'<feDropShadow dx="0" dy="12" stdDeviation="16" flood-color="{T["shadow_col"]}" flood-opacity="{T["shadow_op"]}"/></filter>'
      f'<filter id="glow" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="3" result="b"/>'
      f'<feFlood flood-color="{T["live"]}" flood-opacity=".35"/><feComposite in2="b" operator="in"/>'
      f'<feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
      f'<clipPath id="visualClip"><rect x="49" y="124" width="390" height="414" rx="3"/></clipPath></defs>')

    a(f'<rect width="{W}" height="{H}" rx="18" fill="{T["outer"]}"/>')
    a(f'<rect x="13" y="13" width="1154" height="584" rx="13" fill="{T["win"]}" stroke="{T["line"]}" filter="url(#shadow)"/>')
    a(f'<path d="M13 62H1167" stroke="{T["line"]}"/>')
    for cx, col in ((38, "#FF5F57"), (59, "#FEBC2E"), (80, "#28C840")):
        a(f'<circle cx="{cx}" cy="38" r="6" fill="{col}"/>')
    a(f'<text x="590" y="43" text-anchor="middle" fill="{T["label"]}" font-family="{MONO}" font-size="13" '
      f'letter-spacing=".4">{e(PROFILE["window_title"])}</text>')

    # ---- left: VISUAL.MAP
    a(f'<rect x="35" y="88" width="418" height="472" rx="6" fill="{T["panel"]}" stroke="{T["line"]}"/>')
    a(f'<path d="M35 124H453" stroke="{T["line"]}"/>')
    a(f'<text x="49" y="111" fill="{T["accent"]}" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="1.2">VISUAL.MAP</text>')
    a(f'<text x="438" y="111" text-anchor="end" fill="{T["label"]}" font-family="{MONO}" font-size="11">{PW}×{PH} / 1-BIT</text>')
    a(f'<path d="M49 141h12M49 141v12M439 141h-12M439 141v12M49 539h12M49 539v-12M439 539h-12M439 539v-12" '
      f'fill="none" stroke="{T["accent"]}" opacity=".55"/>')
    a(f'<g clip-path="url(#visualClip)" shape-rendering="crispEdges">{portrait_paths(dots, T, ox, oy)}</g>')
    a(f'<g clip-path="url(#visualClip)">{icons_svg(T)}</g>')
    a(f'<text x="58" y="551" fill="{T["label"]}" font-family="{MONO}" font-size="10">PTS {len(dots)} · FS/SERPENTINE</text>')

    # ---- right: SYSTEM.INFO
    a(f'<rect x="474" y="88" width="672" height="472" rx="6" fill="{T["panel"]}" stroke="{T["line"]}"/>')
    a(f'<path d="M474 124H1146" stroke="{T["line"]}"/>')
    a(f'<text x="490" y="111" fill="{T["accent"]}" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="1.2">SYSTEM.INFO</text>')
    a(f'<g filter="url(#glow)"><circle cx="915" cy="106" r="4" fill="{T["live"]}">'
      f'<animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></circle></g>')
    a(f'<text x="927" y="111" fill="{T["live"]}" font-family="{MONO}" font-size="12" font-weight="700">LIVE</text>')
    a(f'<rect x="982" y="94" width="146" height="24" rx="12" fill="{T["accent"]}" opacity="{T["pill_op"]}" stroke="{T["accent"]}"/>')
    a(f'<text x="1055" y="111" text-anchor="middle" fill="{T["accent"]}" font-family="{MONO}" font-size="14" '
      f'font-weight="700">@{e(PROFILE["handle"])}</text>')

    rows = [(k, v) for k, v in PROFILE["rows"] if v]
    y0, step = 160, 30
    for i, (k, v) in enumerate(rows):
        y = y0 + i * step
        lw, vw = len(k) * CW, len(v) * CW
        begin = 0.9 + i * 0.12
        a(f'<g opacity="1">')
        a(f'<text x="491" y="{y}" fill="{T["label"]}" font-family="{MONO}" font-size="14" '
          f'textLength="{lw:.1f}" lengthAdjust="spacingAndGlyphs">{e(k)}</text>')
        x1, x2 = 491 + lw + 14, 1127 - vw - 14
        if x2 > x1:
            a(f'<path d="M{x1:.1f} {y-4}H{x2:.1f}" stroke="{T["label"]}" stroke-opacity="{T["leader"]}" '
              f'stroke-width="1.4" stroke-dasharray="1 5" stroke-linecap="round"/>')
        a(f'<text x="1127" y="{y}" text-anchor="end" fill="{T["value"]}" font-family="{MONO}" font-size="14" '
          f'textLength="{vw:.1f}" lengthAdjust="spacingAndGlyphs">{e(v)}</text>')
        a(f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;.001;1" begin="0s" '
          f'dur="{begin + 0.5:.2f}s" fill="freeze"/></g>')

    # prompt + blinking cursor
    py = y0 + len(rows) * step + 14
    prompt = f'{PROFILE["handle"]}@github:~$ ./profile.sh'
    a(f'<text x="491" y="{py}" fill="{T["label"]}" font-family="{MONO}" font-size="13" '
      f'textLength="{len(prompt) * 7.8:.1f}" lengthAdjust="spacingAndGlyphs">{e(prompt)}</text>')
    a(f'<rect x="{491 + len(prompt) * 7.8 + 6:.1f}" y="{py - 12}" width="8" height="15" fill="{T["accent"]}">'
      f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.51;1" dur="1s" repeatCount="indefinite"/></rect>')

    a(f'<path d="M490 526H1130" stroke="{T["line"]}"/>')
    a(f'<text x="491" y="548" fill="{T["ok"]}" font-family="{MONO}" font-size="11">● {e(PROFILE["footer_left"])}</text>')
    a(f'<text x="1128" y="548" text-anchor="end" fill="{T["label"]}" font-family="{MONO}" font-size="11">{e(PROFILE["footer_right"])}</text>')
    a('</svg>')
    return "".join(o), len(dots)


if __name__ == "__main__":
    for name, T in THEMES.items():
        svg, n = build(name, T)
        out = os.path.join(ROOT, f"{name}.svg")
        with open(out, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {out}: {n} dots, {len(svg) // 1024} KB")
