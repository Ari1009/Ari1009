"""Draws every picture in the profile README.

    pip install fonttools && GITHUB_TOKEN=... python persona/build.py

The contribution city, the open-source names and the latest projects come from GitHub, so they stay up to date.
Text is drawn as shapes, because GitHub does not load fonts inside pictures.
"""

import base64
import json
import math
import os
import random
import re
import time
import urllib.request
from collections import Counter
from datetime import date
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
RED, DARK, BLACK, WHITE, GREY = "#e60012", "#a3000d", "#0d0d0d", "#ffffff", "#b9b9b9"


class Font:
    def __init__(self, name):
        f = TTFont(HERE / "fonts" / f"{name}.ttf")
        self.glyphs, self.cmap, self.em, self.advance = f.getGlyphSet(), f.getBestCmap(), f["head"].unitsPerEm, f["hmtx"]
        self.cap = getattr(f["OS/2"], "sCapHeight", 0) or self.em * 0.7

    def name(self, ch):
        return self.cmap.get(ord(ch)) or self.cmap[ord("?")]

    def width(self, text, size):
        return sum(self.advance[self.name(c)][0] for c in text) * size / self.em

    def path(self, text, x, y, size):
        pen, s = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip(".")), size / self.em
        for c in text:
            self.glyphs[self.name(c)].draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
            x += self.advance[self.name(c)][0] * s
        return pen.getCommands()


F = {p.stem: Font(p.stem) for p in (HERE / "fonts").glob("*.ttf")}


def text(s, x, y, size, fill=WHITE, font="Body", anchor="start", extra=""):
    w = F[font].width(s, size)
    x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
    return f'<path fill="{fill}" d="{F[font].path(s, x, y, size)}" {extra}/>'


def fit(s, size, width, font="Body"):
    if F[font].width(s, size) <= width:
        return s
    while F[font].width(s + "...", size) > width:
        s = s[:-1]
    return s.rstrip() + "..."


def poly(points, fill, extra=""):
    return f'<polygon fill="{fill}" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in points)}" {extra}/>'


def star(cx, cy, r, inner=0.45, n=5, turn=-90):
    return [(cx + math.cos(math.radians(turn + i * 180 / n)) * (r if i % 2 == 0 else r * inner), cy + math.sin(math.radians(turn + i * 180 / n)) * (r if i % 2 == 0 else r * inner)) for i in range(2 * n)]


def burst(cx, cy, r, n, seed, rough=0.35):
    rnd = random.Random(seed)
    return [(cx + math.cos(i * math.pi / n) * (d := r * (rnd.uniform(1 - rough / 2, 1) if i % 2 == 0 else rnd.uniform(0.62, 0.72))), cy + math.sin(i * math.pi / n) * d) for i in range(2 * n)]


def dots(x, y, w, h, fill, step=13, left=True):
    """Comic dots that shrink towards one side."""
    out = []
    for j in range(int(h / step) + 1):
        for i in range(int(w / step) + 1):
            t = i * step / w
            r = step * 0.52 * ((1 - t) if left else t)
            if r > 0.7:
                out.append(f'<circle cx="{x + i * step + (j % 2) * step / 2:.1f}" cy="{y + j * step:.1f}" r="{r:.1f}"/>')
    return f'<g fill="{fill}">{"".join(out)}</g>'


def ransom(word, x, y, size, seed, looks, wait=None, gap=5):
    """Letters cut out of different magazines."""
    rnd, out = random.Random(seed), []
    faces = ["Anton", "Alfa", "Bowlby", "Abril"]
    for i, ch in enumerate(word):
        if ch == " ":
            x += size * 0.35
            continue
        f = F[faces[(i * 3 + seed) % 4]]
        s = size * rnd.uniform(0.9, 1.12)
        cap = f.cap / f.em * s
        w, pad = f.width(ch, s), size * 0.11
        back, ink = looks[i % len(looks)]
        j = lambda: rnd.uniform(-size * 0.05, size * 0.05)
        cx, cy = x + pad + w / 2, y - cap / 2 + rnd.uniform(-size * 0.06, size * 0.06)
        l, r, t, b = cx - w / 2 - pad, cx + w / 2 + pad, cy - cap / 2 - pad, cy + cap / 2 + pad
        box = [(l + j(), t + j()), (r + j(), t + j()), (r + j(), b + j()), (l + j(), b + j())]
        shadow = [(a + size * 0.06, c + size * 0.07) for a, c in box]
        turn = rnd.uniform(-8, 8)
        out.append(f'<g transform="rotate({turn:.1f} {cx:.1f} {cy:.1f})"><g{"" if wait is None else f' class="pop" style="animation-delay:{wait + i * 0.07:.2f}s"'}>{poly(shadow, "#000", "opacity=\'.55\'")}{poly(box, back)}{text(ch, cx, cy + cap / 2, s, ink, faces[(i * 3 + seed) % 4], "middle")}</g></g>')
        x += w + pad * 2 + gap
    return "".join(out), x


STYLE = """<style>
.pop{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.2,1.6,.4,1) both}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 60s linear infinite}
.bob{animation:bob 2.4s ease-in-out infinite}
.tail{transform-box:fill-box;transform-origin:0% 100%;animation:tail 3s ease-in-out infinite}
.blink{animation:blink 5s steps(1) infinite}
@keyframes pop{from{transform:scale(0) rotate(-40deg)}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes bob{50%{transform:translateY(-6px)}}
@keyframes tail{50%{transform:rotate(16deg)}}
.cursor{animation:cursor 1.1s steps(1) infinite}
@keyframes cursor{50%{opacity:0}}
@keyframes blink{94%{opacity:0}98%{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>"""


def save(name, w, h, body, title, style=""):
    (HERE / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{escape(title, quote=True)}"><title>{escape(title)}</title>{STYLE}{style}{body}</svg>\n')


def windows(x, y, w, h, rnd, lit=0.3):
    out = []
    for b in range(int((h - 8) // 12)):
        for a in range(int((w - 6) // 9)):
            if rnd.random() < lit:
                out.append(f'<rect x="{x + 5 + a * 9:.1f}" y="{y + 9 + b * 12:.1f}" width="4.5" height="6" fill="{RED if rnd.random() < .45 else WHITE}"/>')
    return "".join(out)


def cat(x, y, k):
    return (f'<g transform="translate({x} {y}) scale({k})" fill="{BLACK}"><path class="tail" fill="none" stroke="{BLACK}" stroke-width="10" stroke-linecap="round" d="M30-6C62-2 74-26 62-48 58-56 62-64 70-66"/>'
            f'<path d="M-30 0C-32-22-27-40-22-62H14C34-46 42-22 38 0Z"/><path d="M-32-76C-32-90-24-97-8-97S16-90 16-76-8-54-10-54-32-62-32-76Z"/><path d="M-31-82-29-114-12-96ZM-4-96 14-113 15-80Z"/>'
            f'<g class="blink" fill="{RED}"><path d="M-25-79-13-75-15-71-24-73ZM9-79-3-75-1-71 8-73Z"/></g></g>')


def header():
    rnd = random.Random(9)
    b = f'<rect width="900" height="400" fill="{RED}"/>'
    b += f'<g class="spin">{poly(burst(690, 170, 640, 16, 4, 0.1), DARK, "opacity=\'.75\'")}</g>' + dots(0, 0, 330, 400, DARK)
    b += f'<circle cx="699" cy="172" r="137" fill="{BLACK}"/><circle cx="690" cy="164" r="137" fill="{WHITE}"/><clipPath id="m"><circle cx="690" cy="164" r="137"/></clipPath><g clip-path="url(#m)">{dots(553, 27, 274, 274, "#ffc9cd", 14, left=False)}</g>'
    for x, y, w in ((470, 292, 52), (520, 262, 44), (566, 280, 50), (612, 236, 150), (760, 274, 40), (798, 214, 52), (848, 252, 56)):
        b += f'<rect x="{x}" y="{y}" width="{w}" height="{400 - y}" fill="{BLACK}"/>' + windows(x, y, w, 330 - y, rnd)
    b += f'<path stroke="{BLACK}" stroke-width="4" d="M824 214V176M812 190H836M542 262V236"/><rect x="606" y="231" width="162" height="9" fill="{BLACK}"/>' + cat(684, 232, 1.12)
    b += poly([(0, 352), (900, 300), (900, 400), (0, 400)], BLACK) + poly([(0, 343), (900, 291), (900, 299), (0, 351)], WHITE)
    b += poly(star(40, 44, 26), WHITE, 'transform="rotate(12 40 44)"')
    b += ransom("ARIHANT", 30, 158, 74, 2, [(BLACK, WHITE), (WHITE, BLACK), (BLACK, RED), (WHITE, RED), (BLACK, WHITE), (WHITE, BLACK), (BLACK, WHITE)], 0.1)[0]
    b += ransom("PAL", 52, 278, 92, 7, [(WHITE, BLACK), (BLACK, RED), (WHITE, RED)], 0.6)[0]
    b += f'<g transform="rotate(-3.3 30 385)">{text("SOFTWARE DEVELOPMENT ENGINEER", 30, 385, 31, WHITE, "Anton")}</g>'
    b += f'<g transform="rotate(-3.3 884 370)">{text("Backends in Go and PostgreSQL", 884, 374, 27, WHITE, "BodyI", "end")}</g>'
    save("header", 900, 400, b, "Arihant Pal, software development engineer. Backends in Go and PostgreSQL.")


def heading(file, title, note=""):
    letters, end = ransom(title, 34, 62, 44, len(title) + 1, [(RED, WHITE), (WHITE, BLACK), (BLACK, WHITE), (WHITE, RED)], gap=2)
    b = poly([(6, 30), (894, 12), (880, 78), (20, 88)], RED) + poly([(14, 24), (886, 8), (872, 70), (26, 80)], BLACK)
    b += dots(700, 16, 160, 52, DARK, 10, left=False) + letters
    b += text(note, end + 20, 53, 25, WHITE, "BodyI")
    save(file, 900, 92, b, title.title())


STATUS = [
    ("Name", "Arihant Pal (he/him)"),
    ("Role", "SDE"),
    ("Based in", "Mumbai, India"),
    ("Main", "Go, Python, TypeScript"),
    ("Learning", "OCaml, Rust"),
    ("Setup", "Arch Linux, Hyprland, zsh"),
    ("Off duty", "Drawing, anime, games, gym"),
    ("On repeat", "Odoriko by Vaundy"),
    ("Equation", "Schrödinger's"),
]


def desk(h):
    """Late at night: a window, two screens' worth of light, and the cat."""
    rnd, b = random.Random(21), ""
    b += f'<rect x="14" y="30" width="270" height="286" fill="{BLACK}"/><rect x="24" y="40" width="250" height="266" fill="{DARK}"/>'
    b += f'<clipPath id="w"><rect x="24" y="40" width="250" height="266"/></clipPath><g clip-path="url(#w)">{dots(24, 40, 250, 266, "#7d000a", 13)}<circle cx="206" cy="102" r="42" fill="{WHITE}"/>'
    for x, y, w in ((24, 214, 34), (58, 178, 30), (88, 232, 40), (128, 196, 28), (156, 224, 40), (196, 184, 32), (228, 214, 50)):
        b += f'<rect x="{x}" y="{y}" width="{w}" height="140" fill="{BLACK}"/>' + windows(x, y, w, 130, rnd, 0.35)
    b += f'</g><path stroke="{BLACK}" stroke-width="7" d="M149 40V306M24 142H274"/><rect x="6" y="306" width="286" height="12" fill="{BLACK}"/>'
    # the desk and the screen
    b += f'<rect x="0" y="388" width="330" height="14" fill="{BLACK}"/><path fill="{BLACK}" d="M14 402H30V{h}H14Z"/>'
    b += f'<path fill="{BLACK}" stroke="{WHITE}" stroke-width="3" d="M42 236H234V362H42Z"/><path fill="{BLACK}" d="M126 362H150V380H172V389H104V380H126Z"/><rect x="50" y="244" width="176" height="110" fill="#1d1d1d"/>'
    for i, (dent, a, c) in enumerate(((0, 34, 40), (12, 52, 0), (12, 26, 58), (24, 44, 30), (24, 70, 0), (12, 20, 0), (0, 16, 0))):
        y = 254 + i * 13
        b += f'<rect x="{58 + dent}" y="{y}" width="{a}" height="5" fill="{RED}"/>' + (f'<rect x="{64 + dent + a}" y="{y}" width="{c}" height="5" fill="{WHITE}"/>' if c else "")
    b += f'<rect class="cursor" x="80" y="331" width="7" height="9" fill="{WHITE}"/>'
    b += f'<path fill="{WHITE}" d="M20 364H40V388H20Z"/><path fill="none" stroke="{WHITE}" stroke-width="4" d="M20 369H12V381H20"/><path class="bob" fill="none" stroke="{WHITE}" stroke-width="3" stroke-linecap="round" d="M26 356q-5-7 0-13M34 356q-5-7 0-13"/>'
    b += f'<g transform="translate(0 0)">{cat(244, 388, 0.62)}</g>'
    # someone at work, seen from behind
    b += f'<g fill="{BLACK}" stroke="{WHITE}" stroke-width="4" stroke-linejoin="round"><path d="M74 {h + 6}C70 442 84 410 122 402V384H154V402C192 410 206 442 202 {h + 6}Z"/>'
    b += '<path d="M104 350 98 332 106 334 104 314 114 320 118 302 130 312 140 298 148 311 162 303 163 319 174 316 170 334 179 334 172 352C172 376 158 392 138 392S104 376 104 350Z"/></g>'
    b += f'<path fill="none" stroke="{RED}" stroke-width="7" d="M103 352C98 304 178 304 173 352"/><rect x="94" y="342" width="15" height="29" rx="6" fill="{RED}"/><rect x="167" y="342" width="15" height="29" rx="6" fill="{RED}"/>'
    b += f'<rect x="88" y="446" width="100" height="{h - 440}" rx="16" fill="#242424" stroke="{RED}" stroke-width="4"/><path stroke="{RED}" stroke-width="3" d="M104 466H172M104 480H172M104 494H172"/>'
    return b


def status():
    h = 520
    edge = f"0,0 330,0 250,{h} 0,{h}"
    b = f'<rect width="900" height="{h}" fill="{BLACK}"/><polygon fill="{RED}" points="{edge}"/>' + dots(0, 0, 250, h, DARK)
    b += f'<clipPath id="d"><polygon points="{edge}"/></clipPath><g clip-path="url(#d)">{desk(h)}</g>' + poly([(330, 0), (341, 0), (261, h), (250, h)], WHITE)
    b += text("七転び八起き", 368, 62, 42, WHITE, "Reggae")
    b += text("Fall seven times, get up eight.", 384 + F["Reggae"].width("七転び八起き", 42), 58, 24, GREY)
    for i, (label, value) in enumerate(STATUS):
        y = 132 + i * 43
        x = 366 - i * 5.5
        b += poly([(x, y - 27), (x + 124, y - 29), (x + 118, y + 6), (x - 5, y + 8)], RED if i % 2 == 0 else WHITE)
        b += text(label.upper(), x + 59, y, 24, WHITE if i % 2 == 0 else BLACK, "Anton", "middle") + text(value, x + 142, y, 30, WHITE)
    save("status", 900, h, b, ". ".join(f"{a}: {v}" for a, v in STATUS))


TOOLS = {
    "Languages": ["Go", "Python", "TypeScript", "JavaScript", "SQL", "C", "C++", "Dart", "Bash"],
    "Backend": ["Gin", "GORM", "FastAPI", "Node.js", "REST APIs", "Webhooks", "OAuth2"],
    "Data": ["PostgreSQL", "PostGIS", "Redis", "MongoDB", "SQLite", "Elasticsearch", "Qdrant"],
    "Cloud": ["AWS", "Google Cloud", "Docker", "Linux", "Nginx", "GitHub Actions"],
    "Frontend": ["React", "Next.js", "Tailwind CSS", "Flutter"],
    "AI": ["LLM pipelines", "Embeddings", "Semantic search", "Voice agents", "LiveKit", "Ollama", "TensorFlow", "scikit-learn"],
}


def tools():
    b, y, size = "", 22, 26
    for i, (group, names) in enumerate(TOOLS.items()):
        x, top = 212, y
        chips = ""
        for n, name in enumerate(names):
            w = F["Body"].width(name, size) + 28
            if x + w > 882:
                x, y = 212, y + 50
            lean = 2 if n % 2 else -2
            chips += poly([(x + 3, y + 4), (x + w + 4, y + 4 + lean), (x + w + 1, y + 43), (x, y + 43 - lean)], DARK) + poly([(x, y), (x + w, y + lean), (x + w - 3, y + 38), (x + 2, y + 38 - lean)], WHITE)
            chips += text(name, x + w / 2 - 1, y + 28, size, BLACK, "Body", "middle")
            x += w + 12
        b += poly([(18, top - 2), (190, top - 5), (182, top + 39), (12, top + 42)], RED) + text(group.upper(), 100, top + 30, 28, WHITE, "Anton", "middle") + chips
        y += 66
    save("tools", 900, y, f'<rect width="900" height="{y}" fill="{BLACK}"/>' + b, ". ".join(f"{g}: {', '.join(n)}" for g, n in TOOLS.items()))


# What a project is, when GitHub's own description is missing.
ABOUT = {
    "PortfolioAri09": ("Portfolio", "A pixel tower you explore by lift"),
    "rowlaw": ("rowlaw", "Stops AI agents from breaking your data"),
    "Frontdesk": ("Frontdesk", "An AI receptionist that asks a person when unsure"),
    "Sumistration": ("Sumistration", "My drawings, laid out like a manga"),
    "LexiSort": ("LexiSort", "An AI inbox you can search by meaning"),
    "courseflow": ("CourseFlow", "Courses that adapt to your answers"),
    "DevTab": ("DevTab", "A new tab page for developers"),
    "Gitit": ("Gitit", "Finds GitHub issues for your first pull request"),
    "yorozuya": ("Yorozuya", "My blog"),
    "Gamitar": ("Unicode Grid", "A live board that many people share"),
    "Dotfiles": ("Dotfiles", "My Linux setup"),
}
# This page itself, and old exercises.
SKIP = {"Ari1009", "Test_ramp", "Cognito_role", "structuredLab_assesment", "Cloudvisual", "CloudGO"}


def building(repos):
    rows = []
    for r in repos:
        name, line = ABOUT.get(r["name"], (r["name"], r["description"]))
        if r["name"] not in SKIP and line:
            rows.append((name, line, (r["primaryLanguage"] or {}).get("name", ""), date.fromisoformat(r["pushedAt"][:10])))
    # Only the last six months count as now, but the section is never empty.
    rows = [r for r in rows if (date.today() - r[3]).days < 183][:4] or rows[:1]
    h = 26 + len(rows) * 84
    b = f'<rect width="900" height="{h}" fill="{BLACK}"/>' + poly([(640, 0), (900, 0), (900, h), (560, h)], RED) + dots(640, 0, 260, h, DARK, left=False) + poly([(630, 0), (640, 0), (560, h), (550, h)], WHITE)
    for i, (name, line, language, when) in enumerate(rows):
        y = 26 + i * 84
        b += poly(star(42, y + 31, 20), RED if i else WHITE) + text(name, 78, y + 30, 36, WHITE, "Anton") + text(fit(line, 24, 475), 78, y + 60, 24, GREY)
        b += text(language, 872, y + 30, 30, WHITE, "BodyI", "end") + text(f"{when:%b %Y}", 872, y + 58, 24, WHITE, "Body", "end")
    save("building", 900, h, b, "Latest projects I worked on: " + "; ".join(f"{n}, {l}" for n, l, _, _ in rows))
    return [r[0] for r in rows]


def pixels(name, x, y, w, h, extra=""):
    data = base64.b64encode((HERE / "game" / f"{name}.png").read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" style="image-rendering:pixelated" href="data:image/png;base64,{data}" {extra}/>'


# Ten seconds: I run in, my car pulls up, I hop in and drive off.
RIDE = """<style>
.me{animation:me 10s linear infinite}.hop{animation:hop 10s linear infinite}.legs{animation:legs .6s steps(8) infinite}
.running{animation:sprint 10s steps(1) infinite}.standing{animation:standing 10s steps(1) infinite}.jumping{animation:jumping 10s steps(1) infinite}
.car{animation:car 10s infinite}.wheels{animation:wheels .16s steps(2) infinite}.dip{animation:dip 10s linear infinite}
.empty{animation:empty 10s steps(1) infinite}.driver{animation:driver 10s steps(1) infinite}.parked{animation:parked 10s steps(1) infinite}.rolling{animation:rolling 10s steps(1) infinite}
@keyframes me{0%{transform:translateX(-400px)}32%,44%{transform:translateX(0)}52%,100%{transform:translateX(98px)}}
@keyframes hop{0%,44%{transform:translateY(0)}46%{transform:translateY(-34px)}48%{transform:translateY(-50px)}50%{transform:translateY(-38px)}52%,100%{transform:translateY(-8px)}}
@keyframes legs{to{transform:translateX(-576px)}}
@keyframes sprint{0%{opacity:1}32%,100%{opacity:0}}
@keyframes standing{0%{opacity:0}32%{opacity:1}44%,100%{opacity:0}}
@keyframes jumping{0%{opacity:0}44%{opacity:1}52%,100%{opacity:0}}
@keyframes car{0%,20%{transform:translateX(-640px);animation-timing-function:cubic-bezier(.1,.7,.3,1)}40%,57%{transform:translateX(0);animation-timing-function:cubic-bezier(.6,0,.9,.5)}76%,100%{transform:translateX(760px)}}
@keyframes wheels{to{transform:translateX(-432px)}}
@keyframes dip{0%,51%{transform:translateY(0)}53%{transform:translateY(4px)}55%,100%{transform:translateY(0)}}
@keyframes empty{0%{opacity:1}52%,100%{opacity:0}}
@keyframes driver{0%{opacity:0}52%,100%{opacity:1}}
@keyframes parked{0%{opacity:0}40%{opacity:1}57%,100%{opacity:0}}
@keyframes rolling{0%{opacity:1}40%{opacity:0}57%,100%{opacity:1}}
</style>"""


def play():
    h, ground, rnd = 270, 226, random.Random(12)
    b = f'<rect width="900" height="{h}" fill="{RED}"/>' + poly(burst(690, 60, 620, 16, 8, 0.1), DARK, "opacity='.7'") + dots(0, 0, 420, ground, DARK)
    x = -10
    while x < 900:
        w, t = rnd.randint(44, 84), rnd.randint(46, 128)
        b += f'<rect x="{x}" y="{ground - t}" width="{w + 1}" height="{t}" fill="#5c0008"/>'
        for a in range(int((w - 14) // 14)):
            for c in range(int((t - 40) // 17)):
                if rnd.random() < 0.3:
                    b += f'<rect x="{x + 10 + a * 14}" y="{ground - t + 11 + c * 17}" width="6" height="9" fill="{RED}"/>'
        x += w
    b += f'<rect y="{ground}" width="900" height="{h - ground}" fill="{BLACK}"/><rect y="{ground}" width="900" height="4" fill="{WHITE}"/>'
    b += "".join(poly([(x, ground + 22), (x + 44, ground + 22), (x + 40, ground + 27), (x - 4, ground + 27)], WHITE) for x in range(18, 900, 88))
    # The button sits behind the action, like a billboard.
    b += f'<path stroke="{BLACK}" stroke-width="9" d="M664 110V{ground}M836 104V{ground}"/>' + poly([(606, 32), (886, 22), (880, 122), (614, 128)], BLACK) + poly([(614, 40), (878, 31), (873, 114), (621, 120)], WHITE)
    b += f'<g transform="rotate(-1.6 746 78)">{text("PLAY THE GAME", 746, 82, 41, BLACK, "Anton", "middle")}{text("my story as a side-scroller", 746, 108, 22, RED, "BodyI", "middle")}</g>'
    # Without animation this shows me standing next to the car.
    top = ground - 86
    man = f'<g class="me"><g class="hop"><g class="running" opacity="0"><clipPath id="one"><rect x="292" y="{top}" width="72" height="90"/></clipPath><g clip-path="url(#one)"><g class="legs">{pixels("run", 292, top, 576, 90)}</g></g></g>'
    man += f'<g class="standing"><clipPath id="still"><rect x="292" y="{top}" width="72" height="90"/></clipPath><g clip-path="url(#still)">{pixels("idle", 292, top, 144, 90)}</g></g><g class="jumping" opacity="0">{pixels("jump", 292, top, 72, 90)}</g></g></g>'
    cy = ground - 68
    b += man + f'<clipPath id="cab"><rect x="372" y="{cy - 10}" width="216" height="100"/></clipPath>'
    b += '<g class="car"><g class="dip"><g clip-path="url(#cab)">'
    for who, name, extra in (("empty", "car", ""), ("driver", "drive", ' opacity="0"')):
        b += f'<g class="{who}"{extra}><g class="parked">{pixels(name, 372, cy, 432, 78)}</g><g class="rolling" opacity="0"><g class="wheels">{pixels(name, 372, cy, 432, 78)}</g></g></g>'
    b += "</g></g></g>"
    save("play", 900, h, b, "Play the game: my story as a side-scroller", RIDE)


def currently():
    """What I listen to and play, from now.json."""
    now = json.loads((HERE / "now.json").read_text())
    spin = "<style>.disc{transform-box:fill-box;transform-origin:center;animation:spin 4s linear infinite}.bar{transform-box:fill-box;transform-origin:bottom;animation:bar .9s ease-in-out infinite alternate}@keyframes bar{from{transform:scaleY(.2)}}</style>"
    for file, label, seed in (("song", "NOW PLAYING", 5), ("game", "GAME", 8)):
        title, by = now[file]["title"], now[file]["by"]
        b = poly([(10, 12), (428, 6), (432, 196), (4, 204)], RED) + poly([(4, 6), (422, 2), (425, 188), (2, 195)], WHITE) + poly([(11, 13), (416, 9), (418, 181), (9, 187)], BLACK)
        b += f'<clipPath id="k"><polygon points="11,13 416,9 418,181 9,187"/></clipPath><g clip-path="url(#k)">{poly(burst(84, 98, 118, 13, seed), RED)}</g>'
        if file == "song":
            b += f'<g class="disc"><circle cx="84" cy="98" r="60" fill="{BLACK}" stroke="{WHITE}" stroke-width="4"/>' + "".join(f'<circle cx="84" cy="98" r="{q}" fill="none" stroke="#4a4a4a" stroke-width="1.6"/>' for q in (50, 42, 34)) + f'<path fill="none" stroke="{GREY}" stroke-width="3" d="M84 52A46 46 0 0 1 124 75M84 144A46 46 0 0 1 44 121"/><circle cx="84" cy="98" r="23" fill="{RED}"/>{poly(star(84, 98, 15), WHITE)}</g>'
            for i in range(17):
                b += f'<rect class="bar" x="{182 + i * 13}" y="146" width="8" height="26" fill="{RED if i % 3 else WHITE}" style="animation-delay:-{(i * 37 % 90) / 50:.2f}s;animation-duration:{0.55 + (i * 53 % 40) / 100:.2f}s"/>'
        else:
            sword = f'<path fill="{WHITE}" stroke="{BLACK}" stroke-width="3" d="M-6 24V-62L0-76 6-62V24Z"/><path stroke="{BLACK}" stroke-width="2" d="M0 20V-62"/><path fill="{BLACK}" stroke="{WHITE}" stroke-width="3" d="M-20 24H20V33H-20ZM-5 33H5V58H-5Z"/><circle cy="62" r="6" fill="{WHITE}"/>'
            b += f'<g transform="translate(84 104)"><circle cy="-6" r="62" fill="{BLACK}"/><g transform="rotate(38) scale(.88)">{sword}</g><g transform="rotate(-38) scale(.88)">{sword}</g></g>'
            b += text("Open on Steam", 182, 166, 24, GREY)
        w = F["Anton"].width(label, 24)
        b += poly([(178, 26), (202 + w, 23), (198 + w, 56), (174, 59)], RED if file == "song" else WHITE) + text(label, 188, 51, 24, WHITE if file == "song" else BLACK, "Anton")
        b += text(title, 180, 99, min(38, 38 * 222 / F["Anton"].width(title, 38)), WHITE, "Anton") + text(fit(by, 25, 224), 181, 128, 25, GREY)
        save(f"now-{file}", 436, 208, b, f"{label.title()}: {title}, {by}", spin if file == "song" else "")


ICONS = {
    "cup": f'<path fill="{WHITE}" d="M-44-14H30V14Q30 44 0 44H-14Q-44 44-44 14Z"/><path fill="none" stroke="{WHITE}" stroke-width="10" d="M30-4H42Q54-4 54 8T42 20H28"/><path fill="none" stroke="{RED}" stroke-width="8" stroke-linecap="round" d="M-26-28q-8-10 0-18t0-18M-6-28q-8-10 0-18t0-18M14-28q-8-10 0-18t0-18"/>',
    "mail": f'<path fill="{WHITE}" d="M-54-34H54V38H-54Z"/><path fill="none" stroke="{BLACK}" stroke-width="7" d="M-52-30 0 12 52-30"/>' + poly(star(0, 14, 20), RED),
    "book": f'<path fill="{WHITE}" d="M-56-34Q-26-46 0-28 26-46 56-34V38Q26 26 0 44-26 26-56 38Z"/><path stroke="{BLACK}" stroke-width="6" d="M0-28V42"/><path stroke="{RED}" stroke-width="6" d="M-42-14-16-8M-42 4-16 10M42-14 16-8M42 4 16 10"/>',
    "phone": f'<g transform="rotate(-14)"><path fill="{WHITE}" d="M-60-10Q-60-40 0-40T60-10V6H28V-10Q0-18-28-10V6H-60Z"/><path fill="{WHITE}" d="M-34 46 -22 4H22L34 46Z"/></g>' + poly(star(0, 26, 17), RED),
    "brush": f'<g transform="rotate(38)"><path fill="{WHITE}" d="M-9-66H9L13 6H-13Z"/><path fill="{GREY}" d="M-15 6H15V18H-15Z"/><path fill="{RED}" d="M-15 18H15Q18 44 0 66-18 44-15 18Z"/></g>',
    "scales": f'<path fill="none" stroke="{WHITE}" stroke-width="9" stroke-linecap="round" d="M0-52V44M-46-34 46-46"/><path fill="none" stroke="{GREY}" stroke-width="4" d="M-46-34-64 8M-46-34-28 8M46-46 28-4M46-46 64-4"/><path fill="{WHITE}" d="M-70 6H-22Q-26 30-46 30T-70 6ZM22-6H70Q66 18 46 18T22-6ZM-30 42H30V54H-30Z"/>' + poly(star(0, -52, 17), RED),
}

# The arcana follow the game: the coffee shop owner, the hacker, the teacher, the one who passes on requests, the artist. Justice is the one with the rules.
CARDS = [
    ("caffeinosine", "V", "Hierophant", "cup", "Caffeinosine", "A coffee brand's online shop", "Built alone, for a client"),
    ("rowlaw", "VIII", "Justice", "scales", "rowlaw", "Guards your database from AI", "Learns the rules, then holds them"),
    ("lexisort", "IX", "Hermit", "mail", "LexiSort", "An inbox that reads itself", "AI summaries, search by meaning"),
    ("courseflow", "XIV", "Temperance", "book", "CourseFlow", "Learn anything", "The course adapts to your answers"),
    ("frontdesk", "XVIII", "Moon", "phone", "Frontdesk", "An AI that picks up the phone", "Asks a person when unsure"),
    ("sumistration", "IV", "Emperor", "brush", "Sumistration", "My drawings, as a manga", "With a pen that leaves ink"),
]


def card(file, number, arcana, icon, name, line, more):
    seed = len(name) * 7
    b = poly([(12, 14), (282, 6), (290, 372), (6, 384)], RED) + poly([(6, 8), (276, 2), (282, 364), (2, 374)], WHITE) + poly([(14, 17), (268, 11), (273, 355), (11, 364)], BLACK)
    b += f'<clipPath id="c"><polygon points="14,17 268,11 273,355 11,364"/></clipPath><g clip-path="url(#c)">{poly(burst(142, 162, 150, 12, seed), RED)}{poly(burst(142, 162, 98, 12, seed + 1), BLACK)}</g>'
    b += text(number, 28, 52, 30, WHITE, "Abril") + text(arcana.upper(), 258, 50, 29, WHITE, "Anton", "end")
    b += f'<g transform="translate(142 164)"><g class="bob">{ICONS[icon]}</g></g>'
    b += poly([(4, 254), (284, 238), (286, 292), (2, 304)], WHITE)
    size = min(43, 43 * 250 / F["Anton"].width(name, 43))
    b += f'<g transform="rotate(-2.8 142 288)">{text(name, 142, 288, size, BLACK, "Anton", "middle")}</g>'
    b += text(line, 142, 325, 22, WHITE, "BodyI", "middle") + text(more, 142, 347, 19, GREY, "Body", "middle")
    save(f"card-{file}", 292, 388, b, f"{name}: {line}. {more}. {arcana} arcana")


def button(file, label):
    b = poly([(8, 12), (212, 6), (206, 54), (4, 58)], RED) + poly([(4, 6), (208, 2), (201, 47), (10, 51)], BLACK)
    b += poly(star(29, 27, 13), RED) + text(label, 122, 35, min(27, 27 * 146 / F["BodyI"].width(label, 27)), WHITE, "BodyI", "middle")
    save(f"go-{file}", 214, 60, b, label)


# --- from GitHub --------------------------------------------------------------

# Practice repositories from my first months on GitHub.
PRACTICE = {"zero-to-mastery", "GDSC-SGGSCC", "ossamamehmood", "WeBeginners-Community", "fineanmol", "EddieHubCommunity", "Decoders-explore", "sulakshanachetry", "tsparticles"}
YEARS = 5


def github():
    """Contributions per month, the open-source projects that merged my work, and my latest projects."""
    today = date.today()
    years = " ".join(f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z") {{ contributionCalendar {{ weeks {{ contributionDays {{ date contributionCount }} }} }} }}' for y in range(today.year - YEARS, today.year + 1))
    query = f'{{ user(login: "Ari1009") {{ {years} repositories(first: 20, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false, orderBy: {{field: PUSHED_AT, direction: DESC}}) {{ nodes {{ name description pushedAt primaryLanguage {{ name }} }} }} }} search(query: "author:Ari1009 type:pr is:merged -user:Ari1009 sort:created-desc", type: ISSUE, first: 100) {{ nodes {{ ... on PullRequest {{ repository {{ name owner {{ login }} }} }} }} }} }}'
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(), {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    for wait in (2, 8, 20, 0):
        try:
            answer = json.load(urllib.request.urlopen(req, timeout=15))
            break
        except OSError:
            if not wait:
                raise
            time.sleep(wait)
    if answer.get("errors"):
        raise SystemExit(answer["errors"])
    days = Counter()
    repos = answer["data"]["user"].pop("repositories")["nodes"]
    for year in answer["data"]["user"].values():
        for week in year["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[d["date"][:7]] += d["contributionCount"]
    now = today.year * 12 + today.month - 1
    months = [(m // 12, m % 12 + 1) for m in range(now - YEARS * 12 + 1, now + 1)]
    homes = []
    for p in answer["data"]["search"]["nodes"]:
        name, owner = p["repository"]["name"], p["repository"]["owner"]["login"]
        if owner not in PRACTICE and name != "website" and name not in homes:
            homes.append(name)
    return [(y, m, days[f"{y}-{m:02}"]) for y, m in months], homes, repos


def city(months, homes):
    """A night skyline. Every building is one month, and a busier month is taller."""
    h, ground, rnd = 470, 352, random.Random(4)
    b = f'<rect width="900" height="{h}" fill="{RED}"/>' + poly(burst(690, 150, 620, 16, 8, 0.1), DARK, "opacity='.7'") + dots(0, 0, 420, 350, DARK)
    b += f'<circle cx="734" cy="92" r="56" fill="{BLACK}"/><circle cx="729" cy="88" r="56" fill="{WHITE}"/>'
    # Far away houses, so quiet months still stand in a city.
    x = 0
    while x < 900:
        w, t = rnd.randint(22, 46), rnd.randint(28, 74)
        b += f'<rect x="{x}" y="{ground - t}" width="{w + 1}" height="{t}" fill="#5c0008"/>'
        x += w
    step, most = 852 / len(months), max(1, *(n for _, _, n in months))
    for i, (y, m, n) in enumerate(months):
        x = 24 + i * step
        tall = 12 + (230 * math.sqrt(n / most) if n else 0)
        b += f'<g><title>{date(y, m, 1):%B %Y}: {n} contributions</title><rect x="{x:.1f}" y="{ground - tall:.1f}" width="{step - 1.6:.1f}" height="{tall:.1f}" fill="{BLACK}"/>'
        if tall > 60 and i % 2 == 0:
            b += f'<rect x="{x + step / 2 - 2:.1f}" y="{ground - tall - 14:.1f}" width="2.4" height="15" fill="{BLACK}"/>'
        for r in range(int((tall - 8) // 13)):
            for c in (0, 1):
                if rnd.random() < 0.55:
                    b += f'<rect x="{x + 2.4 + c * 5.2:.1f}" y="{ground - tall + 7 + r * 13:.1f}" width="3.6" height="6" fill="{RED if rnd.random() < .35 else WHITE}"/>'
        b += "</g>"
    b += f'<rect y="{ground}" width="900" height="{h - ground}" fill="{BLACK}"/><rect y="{ground}" width="900" height="4" fill="{WHITE}"/>'
    for i, (y, m, _) in enumerate(months):
        if m == 1:
            # Centred under its mark, so a year that has just begun still fits at the right edge.
            mark, half = 24 + i * step, F["Anton"].width(str(y), 25) / 2
            b += f'<rect x="{mark:.1f}" y="{ground}" width="3" height="12" fill="{WHITE}"/>' + text(str(y), min(max(mark + 1.5, half + 10), 890 - half), ground + 39, 25, WHITE, "Anton", "middle")
    names, x = "", 24
    b += text("Merged into", x, h - 34, 27, RED, "BodyI")
    x += F["BodyI"].width("Merged into", 27) + 16
    for name in homes:
        w = F["Body"].width(name, 25)
        if x + w > 880:
            break
        b += text(name, x, h - 34, 25, WHITE)
        names += f" {name}"
        x += w + 20
    save("city", 900, h, b, f"My GitHub contributions as a city, one building for each month of the last {YEARS} years. Work merged into:{names}.")


if __name__ == "__main__":
    months, homes, repos = github()
    header()
    heading("h-status", "STATUS")
    heading("h-github", "GITHUB", "each building is a month of contributions")
    heading("h-building", "NOW BUILDING")
    heading("h-projects", "PROJECTS")
    heading("h-into", "CURRENTLY INTO")
    heading("h-tools", "TOOLS")
    heading("h-contact", "CONTACT")
    status()
    play()
    currently()
    tools()
    print("now building:", ", ".join(building(repos)))
    city(months, homes)
    for c in CARDS:
        card(*c)
    for file, label in {"portfolio": "Portfolio", "resume": "Résumé", "linkedin": "LinkedIn", "email": "Email", "leetcode": "LeetCode", "blog": "Blog", "discord": "Discord", "stackoverflow": "Stack Overflow"}.items():
        button(file, label)
    print("busiest month:", max(months, key=lambda m: m[2]), "| merged into:", ", ".join(homes))
