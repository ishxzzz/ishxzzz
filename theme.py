"""Shared look for every SVG in this profile: same palette, font and window chrome
as the banner built by build_banner.py. Plain SVG, no JavaScript, no external files."""
import html

W = 1180
MONO = "ui-monospace,SFMono-Regular,Consolas,monospace"
e = html.escape

THEMES = {
    "dark": dict(
        outer="#0A101F", win="#0D1628", panel="#101B30", line="#25344C",
        label="#8291A8", value="#DDE7F5", accent="#22D3EE", dots="#AA9BEF",
        ok="#10B981", live="#FF4D5A", pill="#16223A", pill_line="#2B3D5C",
        shadow_col="#02050B", shadow_op=".28",
        heat=["#16223A", "#3B2F7A", "#5B47B5", "#8A74E6", "#B9A9FF"],
        bars=["#AA9BEF", "#22D3EE", "#8A74E6", "#10B981", "#5B47B5", "#64748B"],
    ),
    "light": dict(
        outer="#E6EEF9", win="#FFFFFF", panel="#F5F8FD", line="#CCD9EA",
        label="#5B6B82", value="#0F172A", accent="#0E7490", dots="#27368F",
        ok="#059669", live="#E11D48", pill="#E8EEF9", pill_line="#BCCBE3",
        shadow_col="#1E3A8A", shadow_op=".16",
        heat=["#E3EAF6", "#C3CDF0", "#8F9FE0", "#5266C4", "#27368F"],
        bars=["#27368F", "#0E7490", "#5266C4", "#059669", "#8F9FE0", "#5B6B82"],
    ),
}


def open_svg(T, H, title, desc, window_title):
    """Header, defs and window chrome. Caller appends content then '</svg>'."""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         f'role="img" aria-labelledby="title desc"><title id="title">{e(title)}</title><desc id="desc">{e(desc)}</desc>',
         f'<defs><filter id="shadow" x="-20%" y="-20%" width="140%" height="150%">'
         f'<feDropShadow dx="0" dy="12" stdDeviation="16" flood-color="{T["shadow_col"]}" flood-opacity="{T["shadow_op"]}"/></filter></defs>',
         f'<rect width="{W}" height="{H}" rx="18" fill="{T["outer"]}"/>',
         f'<rect x="13" y="13" width="{W-26}" height="{H-26}" rx="13" fill="{T["win"]}" stroke="{T["line"]}" filter="url(#shadow)"/>',
         f'<path d="M13 62H{W-13}" stroke="{T["line"]}"/>']
    for cx, col in ((38, "#FF5F57"), (59, "#FEBC2E"), (80, "#28C840")):
        o.append(f'<circle cx="{cx}" cy="38" r="6" fill="{col}"/>')
    o.append(f'<text x="{W/2:g}" y="43" text-anchor="middle" fill="{T["label"]}" font-family="{MONO}" '
             f'font-size="13" letter-spacing=".4">{e(window_title)}</text>')
    return o


def panel(T, x, y, w, h, label, right=None):
    o = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{T["panel"]}" stroke="{T["line"]}"/>',
         f'<path d="M{x} {y+36}H{x+w}" stroke="{T["line"]}"/>',
         f'<text x="{x+16}" y="{y+23}" fill="{T["accent"]}" font-family="{MONO}" font-size="13" '
         f'font-weight="700" letter-spacing="1.2">{e(label)}</text>']
    if right:
        o.append(f'<text x="{x+w-16}" y="{y+23}" text-anchor="end" fill="{T["label"]}" '
                 f'font-family="{MONO}" font-size="11">{e(right)}</text>')
    return o


def fade_in(begin, dur=0.5):
    """Fade-in that leaves the element visible if SMIL is unsupported."""
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;.001;1" begin="0s" '
            f'dur="{begin + dur:.2f}s" fill="freeze"/>')
