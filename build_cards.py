#!/usr/bin/env python3
"""Renders the profile cards into cards/.

    python build_cards.py            animated cards -> cards/
    STATIC=1 python build_cards.py   final frame, no animation -> cards-static/ (for screenshots)

Data comes from data/contributions.json (refreshed by fetch_data.sh). The projects and the "Building now" line
are in the settings below; their pictures are in data/shots/.

Motion rules (cards are shown through <img>, so CSS keyframes and SMIL are all that runs):
  - Entrances are CSS keyframes whose base style is the final state, so turning them off
    (STATIC=1, or prefers-reduced-motion) leaves the finished card.
  - SMIL loops and count-ups cannot be switched off by CSS, so they live in class="smil"
    elements that are hidden instead. Anything they replace is class="still" and is hidden
    only while motion is allowed.
"""
import base64, calendar, html, json, os, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).parent
STATIC = os.environ.get("STATIC") == "1"
OUT = ROOT / ("cards-static" if STATIC else "cards")

# ---- edit these ----------------------------------------------------------
HANDLE = "ThatPandaBean"
EYEBROW = "ECONOMICS STUDENT"
TAGLINE = "Economics student with a data science minor. I build small tools that run in your browser."
# The proof: finished projects, each with a real screenshot in data/shots/<name>.jpg (820 x 352).
PROJECTS = [  # name, title, what it does, link, what the picture shows
    ("midiblock", "MidiBlock", "Turns a song into a Minecraft note block build", "https://midiblock.vercel.app", "Ode to Joy as a note block build with a minecart track"),
    ("crunchwheel", "Crunchwheel", "Shrinks a video to a size you can send", "https://crunchwheel.vercel.app", "A wheel of target sizes from 10 to 100 MB"),
    ("pointbloom", "Pointbloom", "Turns a photo into fuzzy 3D point art", "https://pointbloom-tau.vercel.app", "A cat photo made of points"),
    ("vocolet", "Vocolet", "Records your voice. Nothing is uploaded", "https://vocolet.vercel.app", "A record button"),
]
NOW = "Plop, a Windows file converter: drag a file, drop it on a wheel, done."
PORTRAIT = ROOT / "data/avatar.jpg"  # set to None for no portrait
# Paper, ink and one flat accent. No gradients, no glow.
PAPER, INK, INK2, MUTED, LINE, STONE = "#f3f3f1", "#111111", "#3a3a3c", "#6e6e73", "#dcdcd7", "#c9c9c4"
ACCENT = "#1f7a4d"  # bamboo green: best month, graph, pills
FONTS = {  # key: (file in fonts/, variable-font axes to pin or None for a static font)
    "head": ("Newsreader[opsz,wght].ttf", {"wght": 500, "opsz": 60}),
    "body": ("Inter[opsz,wght].ttf", {"wght": 400, "opsz": 14}),
    "mono": ("DMMono-Regular.ttf", None),
    "monob": ("DMMono-Medium.ttf", None),
}
# ---------------------------------------------------------------------------

W = 830
FAMILY = {k: f"f-{k},system-ui,sans-serif" for k in FONTS}
FAMILY["head"] = "f-head,Georgia,serif"
FAMILY["mono"] = "f-mono,ui-monospace,monospace"
FAMILY["monob"] = "f-monob,ui-monospace,monospace"


# ---- fonts -----------------------------------------------------------------
_tmp = tempfile.TemporaryDirectory()
_fonts = {}


def font(key):
    """Static instance of the font, kept in memory and saved once for pyftsubset."""
    if key not in _fonts:
        file, axes = FONTS[key]
        t = TTFont(ROOT / "fonts" / file)
        if axes:
            t = instantiateVariableFont(t, axes)
        t.save(Path(_tmp.name) / f"{key}.ttf")
        _fonts[key] = t
    return _fonts[key]


def width(key, s, size):
    t = font(key)
    cmap, hm = t.getBestCmap(), t["hmtx"]
    return sum(hm[cmap.get(ord(c), ".notdef")][0] for c in s) * size / t["head"].unitsPerEm


def wrap(key, s, size, maxw, max_lines=2):
    lines, cur = [], ""
    for w in s.split():
        if cur and width(key, cur + " " + w, size) > maxw:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(" ,.") + "…"
    return lines


def woff_b64(key, chars):
    """Subset to just these characters with pyftsubset (fontTools.subset), as a base64 WOFF."""
    font(key)  # make sure the .ttf is saved, even if nothing measured this font
    d = Path(_tmp.name)
    (d / f"{key}.txt").write_text("".join(sorted(chars | {" "})), encoding="utf-8")
    subprocess.run([sys.executable, "-m", "fontTools.subset", str(d / f"{key}.ttf"),
                    f"--text-file={d / f'{key}.txt'}", "--flavor=woff", "--layout-features=kern",
                    "--no-hinting", f"--output-file={d / f'{key}.woff'}"], check=True)
    return base64.b64encode((d / f"{key}.woff").read_bytes()).decode()


# ---- css --------------------------------------------------------------------
ANIM = f"""
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
@keyframes growx{{from{{transform:scaleX(0)}}}}
@keyframes pop{{from{{opacity:0;transform:scale(.6)}}}}
@keyframes swing{{from{{opacity:0;transform:translateY(26px) rotate(-4deg)}}
  60%{{opacity:1;transform:translateY(-5px) rotate(.8deg)}}80%{{transform:translateY(1px) rotate(-.2deg)}}}}
.a{{animation:rise .7s cubic-bezier(.2,.7,.2,1) var(--d,0s) both}}
.p{{transform-box:fill-box;transform-origin:50% 50%;animation:pop .6s cubic-bezier(.3,1.6,.5,1) var(--d,0s) both}}
.g{{transform-box:fill-box;transform-origin:50% 100%;animation:grow .9s cubic-bezier(.2,.7,.2,1) var(--d,0s) both}}
.gx{{transform-box:fill-box;transform-origin:0 50%;animation:growx .8s cubic-bezier(.2,.7,.2,1) var(--d,0s) both}}
.sw{{transform-origin:50% 100%;animation:swing .95s cubic-bezier(.2,.7,.2,1) var(--d,0s) both}}
@media (prefers-reduced-motion:no-preference){{.still{{display:none}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.smil{{display:none}}.shine{{fill:{INK}!important}}}}
"""
STATIC_CSS = f".smil{{display:none}}.shine{{fill:{INK}}}"


class Card:
    def __init__(self, name, h, label, t0=0.0, w=W, fill=PAPER, stroke=LINE, clip=False):
        self.name, self.w, self.h, self.label, self.t0 = name, w, h, label, t0
        self.fill, self.stroke = fill, stroke
        self.body, self.chars = [], {k: set() for k in FONTS}

    def A(self, d=0.0, cls="a"):
        """Class + delay attributes that play an entrance animation (nothing in STATIC mode)."""
        return "" if STATIC else f' class="{cls}" style="--d:{self.t0 + d:.2f}s"'

    def add(self, s):
        self.body.append(s)

    def attrs(self, x, y, key, size, fill, anchor="start", ls=0):
        return (f'x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY[key]}" font-size="{size}" fill="{fill}" '
                f'text-anchor="{anchor}"' + (f' letter-spacing="{ls}"' if ls else ""))

    def text(self, x, y, s, key, size, fill, anchor="start", d=0.0, ls=0, cls="a"):
        self.chars[key].update(s)
        self.add(f'<text {self.attrs(x, y, key, size, fill, anchor, ls)}{self.A(d, cls)}>{html.escape(s)}</text>')

    def count(self, x, y, n, key, size, fill, d=0.0):
        """A number that counts up from 0 (SMIL set frames). The still text is the reduced-motion and STATIC form."""
        self.chars[key].update("0123456789")
        at = self.attrs(x, y, key, size, fill)
        self.add(f'<text {at} class="still">{n}</text>')
        if STATIC:
            return
        steps = list(range(n + 1)) if n <= 18 else [round(n * i / 18) for i in range(19)]
        dt, t = 0.9 / len(steps), self.t0 + d
        for i, v in enumerate(steps):
            last = i == len(steps) - 1
            hold = ' fill="freeze"' if last else f' end="{t + (i + 1) * dt:.2f}s"'  # only the final number stays
            self.add(f'<text {at} class="smil" visibility="hidden">{v}'
                     f'<set attributeName="visibility" to="visible" begin="{t + i * dt:.2f}s"{hold}/></text>')

    def svg(self):
        faces = "".join(
            f"@font-face{{font-family:f-{k};src:url(data:font/woff;base64,{woff_b64(k, c)}) format('woff')}}"
            for k, c in self.chars.items() if c)
        css = faces + (STATIC_CSS if STATIC else ANIM)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{html.escape(self.label)}">'
            f'<title>{html.escape(self.label)}</title><style>{css}</style>'
            f'<defs><clipPath id="card"><rect width="{self.w}" height="{self.h}" rx="14"/></clipPath></defs>'
            f'<rect x=".5" y=".5" width="{self.w - 1}" height="{self.h - 1}" rx="14" fill="{self.fill}" stroke="{self.stroke}"/>'
            + "".join(self.body) + "</svg>")


# ---- data -------------------------------------------------------------------
days = [(date.fromisoformat(d["date"]), d["count"])
        for d in json.loads((ROOT / "data/contributions.json").read_text(encoding="utf-8-sig"))["days"]]


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


# ---- cards ------------------------------------------------------------------
def hero():
    c = Card("hero", 250, f"{HANDLE}: {TAGLINE}")
    text_w = 560 if PORTRAIT else 700
    c.add(f'<rect x="48" y="54" width="9" height="9" fill="{ACCENT}"{c.A(0.0, "p")}/>')
    c.text(66, 63, EYEBROW, "mono", 12, MUTED, d=0.05, ls=1.6)
    # a green shine crosses the name every few seconds; the gradient starts off to the left of the text
    nw = width("head", HANDLE, 64)
    if not STATIC:
        c.add(f'<defs><linearGradient id="shine" x1="0" x2="1" y1="0" y2="0" gradientTransform="translate(-1 0)">'
              f'<stop offset="0" stop-color="{INK}"/><stop offset=".42" stop-color="{INK}"/>'
              f'<stop offset=".5" stop-color="{ACCENT}"/><stop offset=".58" stop-color="{INK}"/>'
              f'<stop offset="1" stop-color="{INK}"/>'
              f'<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;-1 0;1 0;1 0" '
              f'keyTimes="0;.15;.4;1" dur="7s" begin="1.2s" repeatCount="indefinite"/></linearGradient></defs>')
    c.chars["head"].update(HANDLE)
    c.add(f'<text {c.attrs(46, 132, "head", 64, "url(#shine)" if not STATIC else INK)}{c.A(0.15, "a shine")}>{HANDLE}</text>')
    for i, line in enumerate(wrap("body", TAGLINE, 20, text_w)):
        c.text(48, 172 + i * 27, line, "body", 20, INK2, d=0.35 + i * 0.1)
    c.add(f'<rect x="48" y="218" width="56" height="4" rx="2" fill="{ACCENT}"{c.A(0.7, "gx")}/>')
    if PORTRAIT and PORTRAIT.exists():
        cx, cy, r = W - 48 - 78, 125, 68
        img = base64.b64encode(PORTRAIT.read_bytes()).decode()
        c.add(f'<g{c.A(0.2, "p")}><clipPath id="av"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
              f'<circle cx="{cx}" cy="{cy}" r="{r + 9}" fill="none" stroke="{INK}" stroke-width="1.5"/>'
              f'<image href="data:image/jpeg;base64,{img}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" '
              f'clip-path="url(#av)" preserveAspectRatio="xMidYMid slice"/></g>'
              f'<circle class="smil" cx="{cx}" cy="{cy}" r="{r + 9}" fill="none" stroke="{ACCENT}" stroke-width="3.5" '
              f'stroke-dasharray="16 340" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" '
              f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="8s" repeatCount="indefinite"/></circle>')
    return c


def monthly():
    last = days[-1][0]
    months, (y, m) = [], (last.year, last.month)
    for _ in range(12):
        months.append((y, m))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    months.reverse()
    window = [(d, n) for d, n in days if (d.year, d.month) in months]
    sums = {ym: sum(n for d, n in window if (d.year, d.month) == ym) for ym in months}
    return window, sums


def activity():
    window, sums = monthly()
    total, ymax = sum(sums.values()), max(max(sums.values()), 1)
    vals = list(sums.values())
    best = max(range(12), key=lambda i: (vals[i], i)) if total else -1  # latest month wins ties
    c = Card("activity", 346, f"Contributions per month, {total} in the last 12 months", t0=1.0)
    c.text(48, 60, "Contributions per month", "head", 28, INK)
    c.text(48, 82, f"{plural(total, 'contribution')} in the last 12 months", "body", 13, MUTED, d=0.05)
    x0, x1, base, top = 48, 782, 214, 122
    slot, bw = (x1 - x0) / 12, 34
    c.add(f'<line x1="{x0}" x2="{x1}" y1="{base}" y2="{base}" stroke="{LINE}"/>')
    for i, ((y, m), v) in enumerate(sums.items()):
        cx, h, d = x0 + slot * (i + 0.5), max(3, (base - top) * v / ymax) if v else 3, 0.25 + i * 0.06
        colour = ACCENT if i == best else (STONE if v else LINE)
        c.add(f'<rect x="{cx - bw / 2:.1f}" y="{base - h:.1f}" width="{bw}" height="{h:.1f}" rx="4" fill="{colour}"{c.A(d, "g")}/>')
        if v and i == best:  # the best month's number pops in once its bar has grown
            c.text(cx, base - h - 9, str(v), "monob", 15, ACCENT, "middle", 1.2, cls="p")
        elif v:
            c.text(cx, base - h - 9, str(v), "mono", 11, MUTED, "middle", d + 0.5)
        c.text(cx, base + 22, calendar.month_abbr[m].upper(), "monob" if i == best else "mono", 11,
               INK if i == best else MUTED, "middle", d, ls=0.8)
    c.add(f'<line x1="{x0}" x2="{x1}" y1="262" y2="262" stroke="{LINE}"/>')

    active = sum(1 for _, n in window if n)
    best_d, best_n = max(reversed(window), key=lambda t: t[1])  # latest day wins ties
    for k, (label, num, unit, text, note) in enumerate([
            ("LIVE TOOLS", len(PROJECTS), "you can open now", None, ""),
            ("ACTIVE DAYS", active, "", None, "in 12 months"),
            ("BUSIEST DAY", None, "", f"{calendar.month_abbr[best_d.month]} {best_d.day}" if best_n else "None yet",
             plural(best_n, "contribution") if best_n else "")]):
        x, d = 48 + k * 252, 0.9 + k * 0.12
        c.text(x, 288, label, "mono", 11, MUTED, d=d, ls=1.5)
        if num is not None:
            c.count(x, 324, num, "head", 36, INK, d=d + 0.1)
            vw = width("head", str(num), 36)
        else:
            c.text(x, 324, text, "head", 36, INK, d=d + 0.1)
            vw = width("head", text, 36)
        tail = unit or note
        if tail:
            c.text(x + vw + 9, 324, tail, "body", 14, MUTED, d=d + 0.15)
    return c


def project(i, name, title, line, url, alt):
    w, h = 410, 262
    c = Card(f"project-{name}", h, f"{title}: {line}", t0=0.4 + 0.12 * i, w=w)
    img = base64.b64encode((ROOT / f"data/shots/{name}.jpg").read_bytes()).decode()
    c.add(f'<g clip-path="url(#card)"><image href="data:image/jpeg;base64,{img}" width="{w}" height="176"/></g>')
    c.text(22, 213, title, "head", 26, INK, d=0.05)
    c.text(22, 240, line, "body", 14, INK2, d=0.1)
    c.add(f'<circle cx="{w - 34}" cy="205" r="15" fill="{ACCENT}"/><path d="M{w - 38} 209L{w - 30} 201M{w - 36.5} 201H{w - 30}V207.5" '
          f'fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    return c


def write_readme():
    """README.md is generated: intro, proof (projects with pictures), what is next, real numbers."""
    esc = html.escape
    # Loaded through jsDelivr, a mirror of this repo: raw.githubusercontent.com kept answering 503 (Dec 2026).
    # ?v= changes with the data, so the stats card is fetched again instead of staying in a cache for a week.
    cdn = f"https://cdn.jsdelivr.net/gh/{HANDLE}/{HANDLE}@main/cards"
    img = lambda n, alt, w="100%": f'<img src="{cdn}/{n}.svg?v={days[-1][0]:%Y%m%d}" width="{w}" alt="{esc(alt)}">'
    row = lambda ps: '<p align="center">\n  ' + "\n  ".join(f'<a href="{u}">{img("project-" + n, f"{t}: {l}. Picture: {alt}.", "49%")}</a>' for n, t, l, u, alt in ps) + "\n</p>\n"
    (ROOT / "README.md").write_text("\n".join([
        "<!-- Generated by build_cards.py. Edit the script, not this file. -->\n",
        f'<p align="center">\n  {img("hero", f"{HANDLE}. {TAGLINE}")}\n</p>\n',
        "### Built and live\n\nClick a picture to use it. All four run in your browser, and your files stay on your device.\n",
        row(PROJECTS[:2]), row(PROJECTS[2:]),
        "Source: " + " · ".join(f"[{n}](https://github.com/{HANDLE}/{n})" for n, *_ in PROJECTS) + f" · [everything else](https://github.com/{HANDLE}?tab=repositories)\n",
        f"### Building now\n\n{NOW}\n",
        f'<p align="center">\n  {img("activity", "Contributions per month, live tools, active days and busiest day")}\n</p>\n']), encoding="utf-8", newline="\n")


def main():
    OUT.mkdir(exist_ok=True)
    write_readme()
    for c in [hero(), *(project(i, *p) for i, p in enumerate(PROJECTS)), activity()]:
        s = c.svg()
        (OUT / f"{c.name}.svg").write_text(s, encoding="utf-8")
        print(f"{c.name}.svg  {len(s) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
