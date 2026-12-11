#!/usr/bin/env python3
"""
Build the data-driven cards, dark and light:
    radar-*.svg   skill radar + language stack (GitHub-style panels)
    stats-*.svg   "at a glance" numbers card
    langs-*.svg   most used languages
    live-*.svg    contribution heatmap + recent commits

Data:
  data/contributions.json   written by fetch_contributions.py (calendar + streaks)
  GitHub REST API           repos, stars, followers, language bytes (GITHUB_TOKEN used if set)

Offline test: LIVE_FIXTURE=path/to/fixture.json python scripts/build_live.py
  fixture = {"user": {...}, "repos": [...], "bytes": {"Python": 12345, ...}}

If the API is unreachable, the numbers it supplies show "n/a" instead of old values.
"""
import collections
import datetime
import json
import math
import os
import sys
import urllib.request

from theme import THEMES, W, MONO, e, open_svg, panel, fade_in

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
USER = os.environ.get("GH_PROFILE_USER", "ishxzzz")

# ---------------------------------------------------------------------------
# SKILL RADAR: this is YOUR self-rating (0-100), not measured data.
# The values below are PLACEHOLDERS. Set your own, then set the flag to False.
# ---------------------------------------------------------------------------
SKILLS_ARE_PLACEHOLDERS = True
SKILLS = [
    ("Generative AI", 62),
    ("Machine Learning", 70),
    ("Deep Learning", 66),
    ("Neural Networks", 60),
    ("Data Science", 58),
    ("MLOps", 40),
    ("DevOps", 38),
]

CELL, GAP = 11, 3
STEP = CELL + GAP


def level(n):
    return 0 if n == 0 else 1 if n <= 3 else 2 if n <= 6 else 3 if n <= 12 else 4


def fmt(n):
    return f"{n:,}"


def ago(iso):
    t = datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    sec = max(0, (datetime.datetime.now(datetime.timezone.utc) - t).total_seconds())
    for unit, n in (("d", 86400), ("h", 3600), ("m", 60)):
        if sec >= n:
            return f"{int(sec // n)}{unit} ago"
    return "just now"


def fmt_bytes(n):
    return f"{n/1_000_000:.2f} MB" if n >= 1_000_000 else f"{n/1000:.0f} kB" if n >= 1000 else f"{n} B"


# ---------------------------------------------------------------------------- data
def api(path):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"User-Agent": "profile-readme-bot", "Accept": "application/vnd.github+json",
                 **({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"} if os.environ.get("GITHUB_TOKEN") else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def recent_commits(repos, limit=8):
    """Newest commits across your most recently pushed repos. Returns a list or None."""
    out = []
    try:
        pushed = sorted((r for r in repos if not r.get("fork") and r.get("pushed_at")),
                        key=lambda r: r["pushed_at"], reverse=True)[:6]
        for r in pushed:
            for c in api(f"/repos/{USER}/{r['name']}/commits?per_page=5"):
                out.append({"sha": c["sha"][:7], "repo": r["name"],
                            "message": c["commit"]["message"].splitlines()[0],
                            "date": c["commit"]["author"]["date"]})
    except Exception as ex:  # noqa: BLE001  (an empty repo returns 409; any failure just hides the list)
        print(f"WARNING: commits unavailable ({ex})", file=sys.stderr)
        return out[:limit] if out else None
    out.sort(key=lambda c: c["date"], reverse=True)
    return out[:limit]


def load_profile():
    """Returns (user, repos, language_bytes, commits). Any part may be None if unavailable."""
    fx = os.environ.get("LIVE_FIXTURE")
    try:
        if fx:
            d = json.load(open(fx, encoding="utf-8"))
            return d["user"], d["repos"], d.get("bytes"), d.get("commits")
        user = api(f"/users/{USER}")
        repos, page = [], 1
        while page <= 5:
            chunk = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
            repos += chunk
            if len(chunk) < 100:
                break
            page += 1
    except Exception as ex:  # noqa: BLE001
        print(f"WARNING: GitHub API unavailable ({ex}); showing n/a", file=sys.stderr)
        return None, None, None, None
    langs = collections.Counter()
    try:
        for r in [r for r in repos if not r.get("fork")][:60]:
            langs.update(api(f"/repos/{USER}/{r['name']}/languages"))
    except Exception as ex:  # noqa: BLE001
        print(f"WARNING: language bytes unavailable ({ex}); using repo counts", file=sys.stderr)
        langs = None
    return user, repos, (dict(langs) if langs else None), recent_commits(repos)


# ---------------------------------------------------------------------------- GitHub-style cards
SANS = MONO  # same monospace font as the banner and content card
GH = {
    "dark": dict(bg="#0D1628", border="#25344C", text="#DDE7F5", muted="#8291A8", ring="#25344C",
                 stroke="#22D3EE", fill="#AA9BEF", fill_op=".18", blue="#22D3EE", g1="#AA9BEF", g2="#22D3EE"),
    "light": dict(bg="#FFFFFF", border="#CCD9EA", text="#0F172A", muted="#5B6B82", ring="#CCD9EA",
                  stroke="#0E7490", fill="#27368F", fill_op=".12", blue="#0E7490", g1="#27368F", g2="#0E7490"),
}
LANG_COLORS = {
    "Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "HTML": "#e34c26", "CSS": "#563d7c",
    "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "Shell": "#89e051", "C": "#555555",
    "C++": "#f34b7d", "Java": "#b07219", "PHP": "#4F5D95", "TeX": "#3D6117", "R": "#198CE7",
    "SQL": "#e38c00", "Go": "#00ADD8", "Rust": "#dea584", "Dockerfile": "#384d54", "Makefile": "#427819",
    "Batchfile": "#C1F12E", "PowerShell": "#012456", "MATLAB": "#e16737", "Kotlin": "#A97BFF",
}
FALLBACK_COLORS = ["#8b949e", "#6e7681", "#a371f7", "#db61a2", "#2dba4e", "#d29922"]


def lang_color(name, i):
    return LANG_COLORS.get(name, FALLBACK_COLORS[i % len(FALLBACK_COLORS)])


def svg_open(w, h, title, desc):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-labelledby="t d" font-family="{SANS}"><title id="t">{e(title)}</title>'
            f'<desc id="d">{e(desc)}</desc>')


def pop(delay):
    """Fade-in that leaves the element visible where SMIL is unsupported."""
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;.001;1" begin="0s" '
            f'dur="{delay + 0.5:.2f}s" fill="freeze"/>')


def radar_group(C, cx, cy, R, title, axes, note=""):
    """One radar: faint rings, a green polygon that grows from the centre, labels with values."""
    o = []
    a = o.append
    a(f'<text x="{cx}" y="{cy - R - 66}" text-anchor="middle" fill="{C["text"]}" font-size="13" '
      f'font-weight="700">{e(title)}</text>')
    if note:
        a(f'<text x="{cx}" y="{cy - R - 50}" text-anchor="middle" fill="{C["muted"]}" font-size="10">{e(note)}</text>')
    n = len(axes)
    if n < 3:
        a(f'<text x="{cx}" y="{cy}" text-anchor="middle" fill="{C["muted"]}" font-size="12">'
          f'{n} language detected so far; a radar needs 3 or more</text>' if n == 1 else
          f'{n} languages detected so far; a radar needs 3 or more</text>')
        return o

    def pt(k, f):
        ang = math.radians(-90 + k * 360 / n)
        return cx + R * f * math.cos(ang), cy + R * f * math.sin(ang)

    for f in (.25, .5, .75, 1.0):
        pts = " ".join(f"{pt(k, f)[0]:.1f},{pt(k, f)[1]:.1f}" for k in range(n))
        a(f'<polygon points="{pts}" fill="none" stroke="{C["ring"]}" stroke-width="1"/>')
    for k in range(n):
        x, y = pt(k, 1)
        a(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{C["ring"]}"/>')
    rel = [(pt(k, max(0.04, min(1, v / 100)))[0] - cx, pt(k, max(0.04, min(1, v / 100)))[1] - cy)
           for k, (_, v, _s) in enumerate(axes)]
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in rel)
    a(f'<g transform="translate({cx} {cy})"><g>'
      f'<animateTransform attributeName="transform" type="scale" values="0.05;1" dur="1.2s" begin="0.2s" '
      f'calcMode="spline" keySplines="0.4 0 0.2 1" fill="freeze"/>'
      f'<polygon points="{poly}" fill="{C["fill"]}" fill-opacity="{C["fill_op"]}" stroke="{C["stroke"]}" '
      f'stroke-width="1.6" stroke-linejoin="round"/>'
      + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{C["stroke"]}"/>' for x, y in rel)
      + '</g></g>')
    for k, (label, v, sub) in enumerate(axes):
        x, y = pt(k, 1)
        ang = math.radians(-90 + k * 360 / n)
        lx, ly = x + math.cos(ang) * 12, y + math.sin(ang) * 12
        anchor = "middle" if abs(math.cos(ang)) < 0.2 else ("start" if math.cos(ang) > 0 else "end")
        ty = ly + (4 if abs(math.sin(ang)) < 0.5 else (-12 if math.sin(ang) < 0 else 10))
        a(f'<g><text x="{lx:.1f}" y="{ty:.1f}" text-anchor="{anchor}" fill="{C["text"]}" font-size="11">{e(label)}</text>'
          f'<text x="{lx:.1f}" y="{ty + 12:.1f}" text-anchor="{anchor}" fill="{C["muted"]}" font-size="10">{e(sub)}</text>'
          f'{pop(0.6 + k * 0.08)}</g>')
    return o


def radar_card(C, langs, total, unit):
    """Two bordered panels side by side: Skill Radar and Language Stack."""
    w, h = 1030, 470
    o = [svg_open(w, h, "Skill radar and language stack",
                  f"Self-rated skill radar and a radar of the most used languages for {USER}.")]
    a = o.append
    a(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="{C["bg"]}" stroke="{C["border"]}"/>')
    a(f'<line x1="{w / 2}" y1="0" x2="{w / 2}" y2="{h}" stroke="{C["border"]}"/>')
    note = "self-rated · placeholder scores" if SKILLS_ARE_PLACEHOLDERS else "self-rated"
    o.extend(radar_group(C, w // 4, 262, 140, "Skill Radar", [(n, v, str(v)) for n, v in SKILLS], note))
    top = langs.most_common(6)
    mx = top[0][1] if top else 1
    o.extend(radar_group(C, 3 * w // 4, 262, 140, "Language Stack",
                         [(n, 100 * c / mx, f"{round(100 * c / total)}%") for n, c in top] if total else [],
                         f"top {len(top)} by {unit}" if top else ""))
    a('</svg>')
    return "".join(o)


def stats_card(C, cal, user, repos):
    w, h = 600, 214
    o = [svg_open(w, h, f"{USER} at a glance",
                  f"Stars, public repos, followers, contributions and streaks for {USER}.")]
    a = o.append
    a(f'<defs><linearGradient id="hg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{C["g1"]}"/>'
      f'<stop offset="1" stop-color="{C["g2"]}"/></linearGradient></defs>')
    a(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{C["bg"]}" stroke="{C["border"]}"/>')
    a(f'<text x="28" y="42" fill="url(#hg)" font-size="19" font-weight="700">{e(USER)}</text>')
    a(f'<text x="{w - 28}" y="42" text-anchor="end" fill="{C["muted"]}" font-size="13">at a glance</text>')
    a(f'<line x1="28" y1="58" x2="{w - 28}" y2="58" stroke="{C["border"]}"/>')
    stars = sum(r.get("stargazers_count", 0) for r in repos) if repos is not None else None
    cells = [("Total stars", fmt(stars) if stars is not None else "n/a"),
             ("Public repos", fmt(user["public_repos"]) if user else "n/a"),
             ("Followers", fmt(user["followers"]) if user else "n/a"),
             ("Contributions (1y)", fmt(cal["total_contributions"])),
             ("Current streak", "n/a" if cal.get("seed") else str(cal["current_streak"]["length"])),
             ("Longest streak", "n/a" if cal.get("seed") else str(cal["longest_streak"]["length"]))]
    for i, (label, val) in enumerate(cells):
        x, y = 28 + (i % 3) * 180, 102 + (i // 3) * 62
        a(f'<g><text x="{x}" y="{y}" fill="{C["text"]}" font-size="30" font-weight="700">{e(val)}</text>'
          f'<text x="{x}" y="{y + 20}" fill="{C["muted"]}" font-size="13">{e(label)}</text>{pop(0.3 + i * 0.1)}</g>')
    a('</svg>')
    return "".join(o)


def langs_card(C, langs, total, unit, repos):
    w = 600
    ranked = langs.most_common()
    rows = min(8, len(ranked))
    h = 150 + ((rows + 1) // 2) * 30 + 14 if total else 150
    o = [svg_open(w, h, "Most used languages",
                  f"Languages used across the public repositories of {USER}, by {unit}.")]
    a = o.append
    a(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{C["bg"]}" stroke="{C["border"]}"/>')
    # speech-bubble-with-code icon + headline
    a(f'<g transform="translate(28 14)" fill="none" stroke="{C["muted"]}" stroke-width="1.6" stroke-linecap="round" '
      f'stroke-linejoin="round"><path d="M3 4h18a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1h-8l-4 4v-4H3a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z"/>'
      f'<path d="M9.5 8.5 7 10.5l2.5 2M14.5 8.5 17 10.5l-2.5 2"/></g>')
    a(f'<text x="64" y="36" fill="{C["blue"]}" font-size="20">{len(ranked)} Languages</text>' if total else
      f'<text x="64" y="36" fill="{C["blue"]}" font-size="20">Languages</text>')
    a(f'<text x="{w / 2}" y="84" text-anchor="middle" fill="{C["blue"]}" font-size="16">Most used languages</text>')
    if not total:
        msg = "no public repos with a detected language yet" if repos is not None else "n/a (GitHub API unavailable)"
        a(f'<text x="{w / 2}" y="120" text-anchor="middle" fill="{C["muted"]}" font-size="13">{msg}</text></svg>')
        return "".join(o)
    bx, bw, by = 14, w - 28, 100
    a(f'<clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">')
    x = bx
    for i, (name, c) in enumerate(ranked):
        wd = bw * c / total
        a(f'<rect x="{x:.1f}" y="{by}" width="{wd + 0.5:.1f}" height="10" fill="{lang_color(name, i)}">'
          f'<animate attributeName="opacity" values="0;1" dur="0.6s" begin="{i * 0.08:.2f}s" fill="freeze"/></rect>')
        x += wd
    a('</g>')
    for i, (name, c) in enumerate(ranked[:rows]):
        cx = 28 + (i % 2) * 290
        cy = by + 52 + (i // 2) * 30
        size = fmt_bytes(c) if unit == "bytes" else f"{c} repos"
        a(f'<g><circle cx="{cx + 5}" cy="{cy - 5}" r="5" fill="{lang_color(name, i)}"/>'
          f'<text x="{cx + 22}" y="{cy}" fill="{C["muted"]}" font-size="14">{e(name)}</text>'
          f'<text x="{cx + 214}" y="{cy}" text-anchor="end" fill="{C["muted"]}" font-size="11">{e(size)}</text>'
          f'<text x="{cx + 272}" y="{cy}" text-anchor="end" fill="{C["muted"]}" font-size="11">{100 * c / total:.2f}%</text>'
          f'{pop(0.4 + i * 0.08)}</g>')
    a('</svg>')
    return "".join(o)


# ---------------------------------------------------------------------------- heatmap card
def heat_card(T, cal, commits):
    days = cal["days"]
    first = datetime.date.fromisoformat(days[0]["date"])
    off = (first.weekday() + 1) % 7
    ncols = (len(days) + off + 6) // 7
    grid_w = ncols * STEP - GAP
    H = 606
    o = open_svg(T, H, f"{USER} contribution calendar",
                 f"Contribution calendar for the last year with {fmt(cal['total_contributions'])} contributions "
                 f"for GitHub user {USER}.", "activity.sh --live")
    a = o.append
    py, ph = 88, 220
    o.extend(panel(T, 35, py, 1110, ph, "ACTIVITY.LOG", f"{cal['range']['start']} → {cal['range']['end']}"))
    gx = 35 + (1110 - grid_w) // 2 + 14
    gy = py + 36 + 36
    last_m = None
    for c in range(ncols):
        d = first + datetime.timedelta(days=c * 7 - off)
        if d.month != last_m and c * STEP + 30 < grid_w:
            last_m = d.month
            a(f'<text x="{gx + c * STEP}" y="{gy - 10}" fill="{T["label"]}" font-family="{MONO}" font-size="10">'
              f'{d.strftime("%b")}</text>')
    for name, r in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        a(f'<text x="{gx - 34}" y="{gy + r * STEP + CELL - 1}" fill="{T["label"]}" font-family="{MONO}" font-size="10">{name}</text>')
    cols = collections.defaultdict(list)
    for i, d in enumerate(days):
        cols[(i + off) // 7].append(((i + off) % 7, d))
    for c in range(ncols):
        a('<g>')
        for r, d in cols[c]:
            a(f'<rect x="{gx + c * STEP}" y="{gy + r * STEP}" width="{CELL}" height="{CELL}" rx="2.5" '
              f'fill="{T["heat"][level(d["count"])]}"><title>{d["date"]}: {d["count"]}</title></rect>')
        a(f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;.001;1" begin="0s" '
          f'dur="{c * 0.025 + 0.4:.2f}s" fill="freeze"/></g>')
    li = len(days) - 1
    lc, lr = (li + off) // 7, (li + off) % 7
    a(f'<rect x="{gx + lc * STEP - 2}" y="{gy + lr * STEP - 2}" width="{CELL + 4}" height="{CELL + 4}" rx="4" fill="none" '
      f'stroke="{T["accent"]}" stroke-width="1.4"><animate attributeName="opacity" values="1;.15;1" dur="1.8s" '
      f'repeatCount="indefinite"/></rect>')
    ty = py + ph - 20
    n_txt = fmt(cal["total_contributions"])
    a(f'<text x="55" y="{ty}" fill="{T["value"]}" font-family="{MONO}" font-size="13" font-weight="700">{n_txt}</text>')
    a(f'<text x="{55 + len(n_txt) * 8.1 + 8:.0f}" y="{ty}" fill="{T["label"]}" font-family="{MONO}" font-size="12">'
      f'contributions in the last year</text>')
    lx = 35 + 1110 - 20
    x0 = lx - 26 - 8 - 5 * 14
    a(f'<text x="{x0 - 8}" y="{ty}" text-anchor="end" fill="{T["label"]}" font-family="{MONO}" font-size="10">Less</text>')
    for i in range(5):
        a(f'<rect x="{x0 + i * 14}" y="{ty - 10}" width="11" height="11" rx="2.5" fill="{T["heat"][i]}"/>')
    a(f'<text x="{lx}" y="{ty}" text-anchor="end" fill="{T["label"]}" font-family="{MONO}" font-size="10">More</text>')

    # ---- recent commits
    cy0 = py + ph + 16
    o.extend(panel(T, 35, cy0, 1110, 250, "RECENT.COMMITS", "newest first · public repos"))
    if commits:
        for i, c in enumerate(commits[:7]):
            ry = cy0 + 36 + 30 + i * 28
            msg = c["message"] if len(c["message"]) <= 62 else c["message"][:61] + "…"
            a(f'<g><text x="55" y="{ry}" fill="{T["accent"]}" font-family="{MONO}" font-size="13">{e(c["sha"])}</text>'
              f'<text x="150" y="{ry}" fill="{T["value"]}" font-family="{MONO}" font-size="13">{e(msg)}</text>'
              f'<text x="1000" y="{ry}" text-anchor="end" fill="{T["dots"]}" font-family="{MONO}" font-size="12">{e(c["repo"])}</text>'
              f'<text x="1125" y="{ry}" text-anchor="end" fill="{T["label"]}" font-family="{MONO}" font-size="12">{e(ago(c["date"]))}</text>'
              f'{fade_in(0.8 + i * 0.12)}</g>')
    else:
        msg = "no commits found on public repos yet" if commits is not None else "n/a (GitHub API unavailable)"
        a(f'<text x="55" y="{cy0 + 80}" fill="{T["label"]}" font-family="{MONO}" font-size="13">{msg}</text>')
    a('</svg>')
    return "".join(o)


if __name__ == "__main__":
    cal_path = os.path.join(ROOT, "data", "contributions.json")
    if not os.path.exists(cal_path):
        sys.exit(f"missing {cal_path}: run scripts/fetch_contributions.py first")
    if SKILLS_ARE_PLACEHOLDERS:
        print("NOTE: SKILLS in build_live.py are placeholder self-ratings. Edit them and set "
              "SKILLS_ARE_PLACEHOLDERS = False.", file=sys.stderr)
    cal = json.load(open(cal_path, encoding="utf-8"))
    user, repos, lang_bytes, commits = load_profile()
    if lang_bytes:
        langs, unit = collections.Counter(lang_bytes), "bytes"
    elif repos:
        langs, unit = collections.Counter(r["language"] for r in repos if r.get("language")), "repos"
    else:
        langs, unit = collections.Counter(), "repos"
    total = sum(langs.values())
    for name, T in THEMES.items():
        C = GH[name]
        for fname, svg in ((f"radar-{name}.svg", radar_card(C, langs, total, unit)),
                           (f"stats-{name}.svg", stats_card(C, cal, user, repos)),
                           (f"langs-{name}.svg", langs_card(C, langs, total, unit, repos)),
                           (f"live-{name}.svg", heat_card(T, cal, commits))):
            open(os.path.join(ROOT, fname), "w", encoding="utf-8").write(svg)
            print(f"wrote {fname}: {len(svg) // 1024} KB")
