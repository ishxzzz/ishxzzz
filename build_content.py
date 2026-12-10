#!/usr/bin/env python3
"""
Build content-dark.svg and content-light.svg: the ABOUT / SELECTED.WORK / STACK
sections as terminal cards, so the README body uses the same font and colours as
the banner instead of GitHub's default markdown text.

    python scripts/build_content.py

Edit the CONTENT block, then re-run. Only put facts you can stand behind here.
"""
import os

from theme import THEMES, W, MONO, e, open_svg, panel, fade_in

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

CONTENT = {
    "about": [
        ("Hi, I'm Ishani. Third-year BCA student in Kolkata.", True),
        ("Focus: Generative AI · Machine Learning · Deep Learning · Neural Networks", False),
        ("Also: MLOps · DevOps · Data Science", False),
    ],
    "work": [
        ("ChildGuard", "Explainable, age-aware multimodal harmful-content detection for children"),
        ("CrossHate", "Cross-lingual and multimodal hate speech detection (mini reproduction)"),
        ("Face detection", "Custom face detection model built with VGG16 and OpenCV"),
        ("Image classifier", "Binary CNN image classifier"),
    ],
    "stack": ["Python", "TensorFlow", "Keras", "OpenCV", "CUDA", "DirectML", "Git"],
    "aria": ("About Ishani, a third-year BCA student in Kolkata: focus areas, four selected "
             "projects (ChildGuard, CrossHate, face detection, image classifier) and her "
             "tools (Python, TensorFlow, Keras, OpenCV, CUDA, DirectML, Git)."),
}

H = 590
PX, PW = 35, 1110


def build(T):
    o = open_svg(T, H, "About Ishani", CONTENT["aria"], "about.sh · work.sh · stack.sh")
    a = o.append

    # ---- ABOUT
    y = 88
    a(f'<g>')
    o.extend(panel(T, PX, y, PW, 130, "ABOUT", "~/about.md"))
    for i, (line, strong) in enumerate(CONTENT["about"]):
        ly = y + 66 + i * 26
        a(f'<text x="{PX+20}" y="{ly}" fill="{T["accent"]}" font-family="{MONO}" font-size="14">&gt;</text>')
        a(f'<text x="{PX+42}" y="{ly}" fill="{T["value"]}" font-family="{MONO}" font-size="14" '
          f'font-weight="{700 if strong else 400}">{e(line)}</text>')
    a(fade_in(0.2) + '</g>')

    # ---- SELECTED.WORK
    y = 234
    a('<g>')
    o.extend(panel(T, PX, y, PW, 186, "SELECTED.WORK", f"{len(CONTENT['work'])} projects"))
    for i, (name, desc) in enumerate(CONTENT["work"]):
        ly = y + 70 + i * 32
        a(f'<text x="{PX+20}" y="{ly}" fill="{T["accent"]}" font-family="{MONO}" font-size="14" '
          f'font-weight="700">{e(name)}</text>')
        a(f'<path d="M{PX+210} {ly-4}H{PX+232}" stroke="{T["label"]}" stroke-opacity=".6" '
          f'stroke-width="1.4" stroke-dasharray="1 5" stroke-linecap="round"/>')
        a(f'<text x="{PX+246}" y="{ly}" fill="{T["value"]}" font-family="{MONO}" font-size="14">{e(desc)}</text>')
    a(fade_in(0.5) + '</g>')

    # ---- STACK
    y = 436
    a('<g>')
    o.extend(panel(T, PX, y, PW, 110, "STACK", "tools in use"))
    x = PX + 20
    for i, name in enumerate(CONTENT["stack"]):
        w = len(name) * 8.6 + 40
        py = y + 56
        a(f'<g>')
        a(f'<rect x="{x:.1f}" y="{py}" width="{w:.1f}" height="32" rx="16" fill="{T["pill"]}" stroke="{T["pill_line"]}"/>')
        a(f'<circle cx="{x+16:.1f}" cy="{py+16}" r="3.5" fill="{T["ok"]}"/>')
        a(f'<text x="{x+28:.1f}" y="{py+21}" fill="{T["value"]}" font-family="{MONO}" font-size="13">{e(name)}</text>')
        a(f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -2;0 0" '
          f'dur="{4 + (i % 3)}s" begin="{i * 0.4:.1f}s" repeatCount="indefinite"/></g>')
        x += w + 12
    a(fade_in(0.8) + '</g>')

    a('</svg>')
    return "".join(o)


if __name__ == "__main__":
    for name, T in THEMES.items():
        svg = build(T)
        path = os.path.join(ROOT, f"content-{name}.svg")
        with open(path, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"wrote {path}: {len(svg)//1024} KB")
