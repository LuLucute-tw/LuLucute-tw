"""
Generate the animated SVG cards used by README.md.
"""
from __future__ import annotations

import math
import base64
import io
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "assets"

# ───────────────────────── palette / fonts ─────────────────────────
BG = "#151214"
INK = "#f5eef0"
MUTED = "#9a8f93"
LAV = "#ff3b5c"   # scarlet (main accent)
PINK = "#ffffff"  # white
MINT = "#ffc2cc"  # pale rose
GOLD = "#ff8a9e"  # soft red
MONO = "'JetBrains Mono','Cascadia Code','SF Mono',Menlo,Consolas,monospace"
SANS = ("'Inter','Segoe UI','Noto Sans TC','Microsoft JhengHei','PingFang TC',"
        "'Noto Sans CJK TC',system-ui,sans-serif")

# ───────────────────────── CONTENT ─────────────────────────
NAME = "LuLucute"
HANDLE = "LuLucute-tw"
TAGLINE = "學生開發者 · student developer from Taiwan"
# Portrait shown in the hero. Set to None to fall back to the hand-drawn SVG Flandre.
HERO_IMAGE = Path(__file__).resolve().parent.parent / "assets" / "src" / "flandre.webp"
HERO_CROP = (0, 30, 905, 594)  # left, top, right, bottom in the source image
HERO_ART_CREDIT = ""             # e.g. "illust: @artist" — shown bottom-right of the hero

HERO_TAGS = [("frontend", LAV), ("backend", MINT), ("networking", GOLD), ("game dev", PINK)]

ABOUT = [  # key, value-as-tokens [(text, color)]
    ("name", [('"LuLucute"', MINT)]),
    ("role", [('"student developer"', MINT)]),
    ("based_in", [('"Taiwan"', MINT)]),
    ("learning", [("[", MUTED), ('"frontend"', MINT), (", ", MUTED), ('"backend"', MINT),
                  (", ", MUTED), ('"network"', MINT), ("]", MUTED)]),
    ("building", [('"billing"', MINT)]),
    ("motto", [('"turn ideas into projects ✦"', MINT)]),
]
NOW = [
    ("正在做", "billing"),
    ("社團", "還沒有社團"),
    ("探索", "網路架構 · 後端服務 · 部署 · 資安"),
]

STACK = [  # row label, [(name, dot color)]
    ("languages", [("TypeScript", "#3178c6"), ("JavaScript", "#f7df1e"), ("C++", "#659ad2"),
                   ("C#", "#9b4f96"), ("Go", "#00add8"), ("Java", "#f89820"), ("PHP", "#8892bf")]),
    ("frontend", [("React", "#61dafb"), ("Vue", "#42b883"), ("Flutter", "#54c5f8"),
                  ("HTML", "#e34f26"), ("CSS", "#663399")]),
    ("backend", [("Node.js", "#5fa04e"), ("NestJS", "#e0234e"), ("MongoDB", "#47a248"),
                 ("MySQL", "#4479a1"), ("PostgreSQL", "#699eca")]),
    ("infra / ml", [("Docker", "#2496ed"), ("Nginx", "#009639"), ("PyTorch", "#ee4c2c"),
                    ("Linux", "#fcc624"), ("Git", "#f05032")]),
]

# 專案卡：新增 / 刪除 / 調順序都只要改這裡，README 會自動跟著改。
#   title      卡片標題
#   url        點卡片要去的網址
#   icon       左上角的一個字或符號
#   lang       語言（顯示在標題下面）
#   lang_color 語言前面小圓點的顏色
#   lines      兩行說明，第一行白字、第二行灰字
PROJECTS = [
    {
        "title": "weichen-wendao",
        "url": "https://github.com/LuLucute-tw/weichen-wendao",
        "icon": "微",
        "lang": "TypeScript", "lang_color": "#3178c6",
        "lines": ["微塵問道 — 凡人流文字修仙網頁遊戲", "從凡人一步步修煉成仙的放置 / 文字冒險"],
    },
    {
        "title": "GDGoC_CYCU_WebSite",
        "url": "https://github.com/LuLucute-tw/GDGoC_CYCU_WebSite",
        "icon": "G",
        "lang": "TypeScript", "lang_color": "#3178c6",
        "lines": ["GDGoC CYCU 社團官網與網頁小遊戲", "refactored · 中原大學 Google 開發者社群"],
    },
    {
        "title": "Discord-RPG-bot",
        "url": "https://github.com/LuLucute-tw/Discord-RPG-bot",
        "icon": "⚔",
        "lang": "JavaScript", "lang_color": "#f7df1e",
        "lines": ["在 Discord 裡打怪、升級、撿裝備", "一隻文字 RPG 機器人"],
    },
    {
        "title": "lulucute.dev",
        "url": "https://lulucute.dev",
        "icon": "~",
        "lang": "Website", "lang_color": LAV,
        "lines": ["個人作品集與部落格", "more projects & notes over there ↗"],
    },
]

# ───────────────────────── shared css ─────────────────────────
CSS = """
@keyframes up{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes pop{from{opacity:0;transform:scale(.8)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes twinkle{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.2;transform:scale(.45)}}
@keyframes breathe{0%,100%{opacity:.35}50%{opacity:.75}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
@keyframes eye{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}
@keyframes float{0%,100%{transform:translateY(0) rotate(1.5deg)}50%{transform:translateY(-6px) rotate(-.5deg)}}
@keyframes sway{0%,100%{transform:rotate(-7deg)}50%{transform:rotate(7deg)}}
@keyframes pulse{0%{opacity:.8;transform:scale(1)}100%{opacity:0;transform:scale(2.8)}}
@keyframes draw{to{stroke-dashoffset:0}}
@keyframes travel{0%{transform:translateX(0);opacity:0}10%,90%{opacity:1}100%{transform:translateX(var(--d));opacity:0}}
@keyframes nudge{0%,60%,100%{transform:none}70%{transform:translate(3px,-3px)}80%{transform:none}}
@keyframes shine{0%{transform:translateX(-300px)}60%,100%{transform:translateX(1300px)}}
.up{animation:up .8s cubic-bezier(.2,.7,.2,1) both}
.pop{transform-box:fill-box;transform-origin:center;animation:pop .6s cubic-bezier(.2,.8,.3,1.3) both}
.fade{animation:fade 1s ease both}
.tw{transform-box:fill-box;transform-origin:center;animation:twinkle 2.8s ease-in-out infinite}
.breathe{animation:breathe 4s ease-in-out infinite}
.blink{animation:blink 1.1s step-end infinite}
.bob{animation:bob 3.4s ease-in-out infinite}
.eye{transform-box:fill-box;transform-origin:center;animation:eye 4.2s infinite}
.float{transform-box:fill-box;transform-origin:center;animation:float 5s ease-in-out infinite}
.sway{transform-box:fill-box;transform-origin:50% 0%;animation:sway 2.6s ease-in-out infinite}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 1.8s ease-out infinite}
.draw{animation:draw 1.4s cubic-bezier(.6,0,.2,1) .2s both}
.travel{animation:travel 4.5s ease-in-out 1.6s infinite}
.nudge{animation:nudge 3s ease-in-out infinite}
.shine{animation:shine 6s ease-in-out 1s infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def svg(w: int, h: int, label: str, body: str) -> str:
    lab = escape(label, {'"': "&quot;"})
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{lab}"><title>{escape(label)}</title>'
            f"<style>{CSS}</style>{body}</svg>\n")


def card(w: int, h: int, extra: str = "") -> str:
    return (f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="22" fill="{BG}" '
            f'stroke="#ffffff" stroke-opacity=".08"{extra}/>')


def text(x, y, s, *, size=14, fill=INK, font=SANS, weight=400, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}"{a}{extra}>{escape(s)}</text>')


def star(cx, cy, r, color, delay):
    p = (f"M{cx},{cy-r} Q{cx},{cy} {cx+r},{cy} Q{cx},{cy} {cx},{cy+r} "
         f"Q{cx},{cy} {cx-r},{cy} Q{cx},{cy} {cx},{cy-r}Z")
    return f'<path class="tw" style="animation-delay:{delay:.2f}s" d="{p}" fill="{color}"/>'


def mono_w(s: str, size: float) -> float:
    """Rough rendered width for monospace text (CJK counts double)."""
    return sum(1.67 if ord(c) > 0x2E80 else 1 for c in s) * size * 0.6


def header(x, y, num, en, zh, width):
    """Section label + drawn line + travelling dot, used inside cards."""
    label = f"{num}  {en.upper()}"
    lw = mono_w(label, 12) + 18
    x1, x2 = x + lw, x + width - 48
    return (f'<g class="up">{text(x, y, label, size=12, fill=MUTED, font=MONO, extra=" letter-spacing=\"2.4\"")}</g>'
            f'<path class="draw" d="M{x1:.0f} {y-4.5}H{x2:.0f}" stroke="{MUTED}" stroke-opacity=".45" '
            f'stroke-dasharray="{x2-x1:.0f}" stroke-dashoffset="{x2-x1:.0f}"/>'
            f'<g class="travel" style="--d:{x2-x1-8:.0f}px"><circle cx="{x1+4:.0f}" cy="{y-4.5}" r="2.4" fill="{LAV}"/>'
            f'<circle cx="{x1+4:.0f}" cy="{y-4.5}" r="6" fill="{LAV}" fill-opacity=".2"/></g>'
            f'<g class="fade" style="animation-delay:1.2s">{text(x + width, y, zh, size=14, fill=MUTED, anchor="end")}</g>')


# ───────────────────────── hero ─────────────────────────
def flandre(x: float, y: float, k: float = 1.0) -> str:
    """Chibi Flandre Scarlet: blonde side ponytail, mob cap, red dress, crystal wings."""
    SKIN, HAIR, HAIR_D, RED, RED_D, LINE = "#ffe6d8", "#ffd970", "#e8b84a", "#d6304a", "#9e1f35", "#3a1a22"
    CRYSTALS = ["#ff6b6b", "#ffa94d", "#ffe066", "#69db7c", "#4dabf7", "#9775fa", "#f783ac"]

    def bez(t, p0, p1, p2, p3):
        u = 1 - t
        return tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d
                     for a, b, c, d in zip(p0, p1, p2, p3))

    wings = []
    for side in (-1, 1):
        p0, p1, p2, p3 = (side * 14, 112), (side * 50, 96), (side * 92, 92), (side * 122, 54)
        wings.append(f'<path d="M{p0[0]} {p0[1]} C{p1[0]} {p1[1]} {p2[0]} {p2[1]} {p3[0]} {p3[1]}" '
                     f'fill="none" stroke="{LINE}" stroke-width="5" stroke-linecap="round"/>')
        for i, c in enumerate(CRYSTALS):
            t = 0.22 + i * 0.13
            cx, cy = bez(t, p0, p1, p2, p3)
            h = 26 - i * 1.2
            wings.append(
                f'<g class="sway" style="animation-delay:{i * .18 + (side > 0) * .4:.2f}s">'
                f'<path d="M{cx:.1f} {cy:.1f} L{cx + 6:.1f} {cy + h * .4:.1f} L{cx:.1f} {cy + h:.1f} '
                f'L{cx - 6:.1f} {cy + h * .4:.1f} Z" fill="{c}" fill-opacity=".92" stroke="#fff" stroke-opacity=".5"/>'
                f'<path d="M{cx:.1f} {cy + 3:.1f} L{cx - 3:.1f} {cy + h * .4:.1f} L{cx:.1f} {cy + h * .75:.1f} Z" '
                f'fill="#fff" fill-opacity=".45"/>'
                f'<circle class="tw" style="animation-delay:{i * .37:.2f}s" cx="{cx:.1f}" cy="{cy + h + 6:.1f}" r="1.6" fill="{c}"/>'
                '</g>')

    frill = "".join(f'<circle cx="{fx}" cy="{48 + abs(fx) * .12:.1f}" r="5.5" fill="#fbf7f9"/>'
                    for fx in range(-40, 41, 8))
    s = (f'<g transform="translate({x},{y}) scale({k})"><g class="bob">'
         f'<g>{"".join(wings)}</g>'
         # back hair + side ponytail (with red ribbon)
         f'<ellipse cx="0" cy="68" rx="40" ry="38" fill="{HAIR_D}"/>'
         f'<ellipse cx="-44" cy="86" rx="11" ry="24" fill="{HAIR}" transform="rotate(18 -44 86)"/>'
         f'<path d="M-44 60 l-10 -7 l1 13 Z M-44 60 l10 -7 l-1 13 Z" fill="{RED}"/><circle cx="-44" cy="60" r="3" fill="{RED_D}"/>'
         # legs + shoes
         f'<rect x="-13" y="166" width="8" height="20" rx="3" fill="#fff"/><rect x="5" y="166" width="8" height="20" rx="3" fill="#fff"/>'
         f'<ellipse cx="-10" cy="188" rx="7" ry="4.5" fill="{RED_D}"/><ellipse cx="10" cy="188" rx="7" ry="4.5" fill="{RED_D}"/>'
         # dress
         f'<path d="M-20 98 L20 98 L42 168 Q0 178 -42 168 Z" fill="{RED}"/>'
         f'<path d="M-42 168 q5.25 6 10.5 0 q5.25 6 10.5 0 q5.25 6 10.5 0 q5.25 6 10.5 0 q5.25 6 10.5 0 q5.25 6 10.5 0 '
         f'q5.25 6 10.5 0 q5.25 6 10.5 0" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
         f'<path d="M-14 98 L0 112 L14 98 Z" fill="#fff"/>'
         f'<path d="M0 104 l6 6 l-6 9 l-6 -9 Z" fill="#ffd43b"/>'
         # arms
         f'<ellipse cx="-27" cy="126" rx="7" ry="15" fill="{RED}" transform="rotate(18 -27 126)"/>'
         f'<ellipse cx="27" cy="126" rx="7" ry="15" fill="{RED}" transform="rotate(-18 27 126)"/>'
         f'<circle cx="-31" cy="140" r="5.5" fill="{SKIN}"/><circle cx="31" cy="140" r="5.5" fill="{SKIN}"/>'
         # head
         f'<circle cx="0" cy="66" r="33" fill="{SKIN}"/>'
         # side locks + bangs
         f'<path d="M-33 58 Q-38 84 -28 98 Q-26 80 -22 66 Z" fill="{HAIR}"/>'
         f'<path d="M33 58 Q38 84 28 98 Q26 80 22 66 Z" fill="{HAIR}"/>'
         f'<path d="M-35 64 Q-32 30 0 30 Q32 30 35 64 L27 52 L19 63 L10 49 L0 61 L-10 49 L-19 63 L-27 52 Z" fill="{HAIR}"/>'
         # mob cap + ribbon
         f'<ellipse cx="0" cy="32" rx="44" ry="22" fill="#fbf7f9"/>{frill}'
         f'<path d="M-38 44 Q0 54 38 44" fill="none" stroke="{RED}" stroke-width="3.5" stroke-linecap="round"/>'
         f'<path d="M30 42 l13 -10 l0 18 Z M30 42 l-2 -14 l-11 9 Z" fill="{RED}"/><circle cx="30" cy="42" r="3.5" fill="{RED_D}"/>'
         # face
         f'<g class="eye"><ellipse cx="-12" cy="72" rx="5.5" ry="7.5" fill="#e03131"/>'
         f'<ellipse cx="12" cy="72" rx="5.5" ry="7.5" fill="#e03131"/>'
         f'<ellipse cx="-12" cy="74" rx="2.6" ry="4" fill="#7a0f1c"/><ellipse cx="12" cy="74" rx="2.6" ry="4" fill="#7a0f1c"/>'
         f'<circle cx="-10" cy="69" r="2" fill="#fff"/><circle cx="14" cy="69" r="2" fill="#fff"/></g>'
         f'<ellipse cx="-21" cy="82" rx="6" ry="3.5" fill="{PINK}" fill-opacity=".85"/>'
         f'<ellipse cx="21" cy="82" rx="6" ry="3.5" fill="{PINK}" fill-opacity=".85"/>'
         f'<path d="M-5 85 Q0 90 5 85" fill="none" stroke="{LINE}" stroke-width="2" stroke-linecap="round"/>'
         f'<path d="M2.2 86.6 L3.6 90 L4.6 86" fill="#fff"/>'
         "</g></g>")
    return s


def portrait(x: float, w: int, h: int) -> str:
    """Embed HERO_IMAGE as a full-height backdrop on the right that fades into the card."""
    from PIL import Image  # pip install pillow
    im = Image.open(HERO_IMAGE).convert("RGB").crop(HERO_CROP)
    im = im.resize((w * 2, h * 2), Image.LANCZOS)  # 2x for retina
    buf = io.BytesIO()
    im.save(buf, "WEBP", quality=80, method=6)
    data = base64.b64encode(buf.getvalue()).decode()
    return (f'<defs><linearGradient id="pfm" x1="0" y1="0" x2="1" y2="0">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".2" stop-color="#fff" stop-opacity=".22"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".9"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="1"/></linearGradient>'
            f'<mask id="pm" maskUnits="userSpaceOnUse" x="{x}" y="0" width="{w}" height="{h}">'
            f'<rect x="{x}" y="0" width="{w}" height="{h}" fill="url(#pfm)"/></mask></defs>'
            f'<g class="fade" style="animation-delay:.2s" mask="url(#pm)">'
            f'<image x="{x}" y="0" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
            f'href="data:image/webp;base64,{data}"/>'
            # dim it a touch so it sits in the dark card instead of glaring
            f'<rect x="{x}" y="0" width="{w}" height="{h}" fill="{BG}" fill-opacity=".22"/></g>')


def hero() -> str:
    W, H = 1000, 330
    rnd = random.Random(7)
    use_img = bool(HERO_IMAGE) and Path(HERO_IMAGE).exists()
    b = [
        '<defs>'
        f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2b0f17"/>'
        f'<stop offset=".55" stop-color="{BG}"/><stop offset="1" stop-color="#1a1114"/></linearGradient>'
        f'<linearGradient id="nm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{LAV}"/>'
        f'<stop offset="1" stop-color="{PINK}"/></linearGradient>'
        f'<radialGradient id="glow"><stop offset="0" stop-color="{LAV}" stop-opacity=".5"/>'
        f'<stop offset="1" stop-color="{LAV}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="glow2"><stop offset="0" stop-color="{PINK}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{PINK}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="sh" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="cc"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
        '</defs>',
        f'<g clip-path="url(#cc)"><rect width="{W}" height="{H}" fill="url(#bg)"/>',
        portrait(470, W - 470, H) if use_img else
        f'<circle class="breathe" cx="800" cy="150" r="210" fill="url(#glow)"/>',
        f'<circle class="breathe" style="animation-delay:2s" cx="120" cy="330" r="200" fill="url(#glow2)"/>',
    ]
    for i in range(26):
        x, y = rnd.uniform(20, W - 20), rnd.uniform(16, H - 16)
        if 40 < x < 600 and 70 < y < 290:  # keep the text area calm
            continue
        b.append(star(round(x, 1), round(y, 1), rnd.choice([2.5, 3.5, 5, 7]),
                      rnd.choice([INK, LAV, PINK, GOLD]), rnd.uniform(0, 2.8)))
    # moon
    if not use_img:
      b.append(f'<g class="fade" style="animation-delay:.4s"><circle cx="628" cy="66" r="30" fill="#ff4d6d" fill-opacity=".18"/><circle cx="628" cy="66" r="19" fill="#ff4d6d" fill-opacity=".9"/>'
             f'<circle cx="638" cy="59" r="17" fill="#24101a"/></g>')
    b.append(f'<rect class="shine" x="0" y="0" width="260" height="{H}" fill="url(#sh)" transform="skewX(-20)"/></g>')
    b.append(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="22" fill="none" stroke="#fff" stroke-opacity=".09"/>')

    # text block
    b.append(f'<g class="up" style="animation-delay:.1s">'
             f'{text(60, 92, "~/" + HANDLE, size=14, fill=MUTED, font=MONO)}'
             f'{text(60 + mono_w("~/" + HANDLE, 14) + 10, 92, "$ whoami", size=14, fill=MINT, font=MONO)}'
             f'<rect class="blink" x="{60 + mono_w("~/" + HANDLE + " $ whoami", 14) + 16:.0f}" y="80" width="8" height="15" fill="{MINT}"/></g>')
    b.append(f'<g class="up" style="animation-delay:.3s">'
             f'{text(56, 168, "Hi, I’m ", size=34, fill=INK, weight=500)}'
             f'{text(172, 168, NAME, size=62, weight=800, fill="url(#nm)", extra=" letter-spacing=\"-1\"")}</g>')
    b.append(f'<g class="up" style="animation-delay:.5s">{text(60, 210, TAGLINE, size=17, fill="#c9c9d6")}</g>')
    x = 60
    for i, (t, c) in enumerate(HERO_TAGS):
        w = mono_w(t, 12.5) + 34
        b.append(f'<g class="pop" style="animation-delay:{.7 + i * .12:.2f}s">'
                 f'<rect x="{x:.0f}" y="238" width="{w:.0f}" height="30" rx="15" fill="{c}" fill-opacity=".12" '
                 f'stroke="{c}" stroke-opacity=".45"/>'
                 f'<circle cx="{x + 15:.0f}" cy="253" r="3.5" fill="{c}"/>'
                 f'{text(x + 25, 257.5, t, size=12.5, fill=c, font=MONO)}</g>')
        x += w + 10
    if not use_img:
        b.append(f'<g class="pop" style="animation-delay:.5s">{flandre(812, 52, 1.12)}</g>')
    if use_img and HERO_ART_CREDIT:
        b.append(f'<g class="fade" style="animation-delay:1.4s">'
                 f'{text(W - 22, H - 16, HERO_ART_CREDIT, size=10.5, fill="#ffffff", font=MONO, anchor="end", extra=' fill-opacity=".7"')}</g>')
    b.append(f'<g class="fade" style="animation-delay:1.4s">'
             f'{text(60, 304, "made with ♡ in Taiwan", size=11.5, fill=MUTED, font=MONO)}</g>')
    return svg(W, H, f"Hi, I'm {NAME} — {TAGLINE}", "".join(b))


# ───────────────────────── about ─────────────────────────
def about() -> str:
    # code box grows with ABOUT; card grows with whichever column is taller
    box_h = (148 + len(ABOUT) * 20) + 18 - 70
    now_bottom = 132 + (len(NOW) - 1) * 46 + 14
    W, H = 1000, max(70 + box_h, now_bottom) + 30
    b = [card(W, H), header(40, 46, "01", "about", "關於我", W - 80)]
    # left: code-ish profile
    b.append(f'<rect x="40" y="70" width="560" height="{box_h}" rx="14" fill="#0f0f15" stroke="#fff" stroke-opacity=".06"/>')
    for i, c in enumerate(["#ff6b81", GOLD, MINT]):
        b.append(f'<circle cx="{60 + i * 16}" cy="90" r="5" fill="{c}" fill-opacity=".85"/>')
    b.append(text(580, 94, "lulucute.ts", size=11.5, fill=MUTED, font=MONO, anchor="end"))
    y = 124
    b.append(f'<g class="up" style="animation-delay:.2s">'
             f'{text(60, y, "const", size=13.5, fill=PINK, font=MONO)}'
             f'{text(60 + mono_w("const ", 13.5), y, "me", size=13.5, fill=LAV, font=MONO)}'
             f'{text(60 + mono_w("const me ", 13.5), y, "= {", size=13.5, fill=MUTED, font=MONO)}</g>')
    for i, (k, toks) in enumerate(ABOUT):
        y = 148 + i * 20
        parts = [text(84, y, f"{k}:", size=13.5, fill=INK, font=MONO)]
        x = 84 + mono_w("building: ", 13.5)
        for t, c in toks:
            parts.append(text(x, y, t, size=13.5, fill=c, font=MONO))
            x += mono_w(t, 13.5)
        parts.append(text(x, y, ",", size=13.5, fill=MUTED, font=MONO))
        b.append(f'<g class="up" style="animation-delay:{.3 + i * .1:.2f}s">{"".join(parts)}</g>')
    b.append(f'<g class="up" style="animation-delay:1s">{text(60, 148 + len(ABOUT) * 20, "};", size=13.5, fill=MUTED, font=MONO)}</g>')

    # right: status + now
    x0 = 630
    b.append(f'<g class="up" style="animation-delay:.3s">'
             f'<circle class="pulse" cx="{x0 + 8}" cy="88" r="5" fill="{MINT}"/>'
             f'<circle cx="{x0 + 8}" cy="88" r="5" fill="{MINT}"/>'
             f'{text(x0 + 24, 93, "currently", size=13, fill=MINT, font=MONO)}</g>')
    for i, (k, v) in enumerate(NOW):
        y = 132 + i * 46
        b.append(f'<g class="up" style="animation-delay:{.45 + i * .15:.2f}s">'
                 f'<rect x="{x0}" y="{y - 20}" width="3" height="34" rx="1.5" fill="{[LAV, PINK, GOLD][i]}"/>'
                 f'{text(x0 + 16, y - 3, k, size=12, fill=MUTED)}'
                 f'{text(x0 + 16, y + 14, v, size=14.5, fill=INK, weight=500)}</g>')
    return svg(W, H, "About me", "".join(b))


# ───────────────────────── stack ─────────────────────────
def stack() -> str:
    W = 1000
    row_h = 46
    H = 84 + row_h * len(STACK) + 10
    b = [card(W, H), header(40, 46, "02", "stack", "技能", W - 80)]
    n = 0
    for r, (label, items) in enumerate(STACK):
        y = 92 + r * row_h
        b.append(f'<g class="up" style="animation-delay:{.15 + r * .1:.2f}s">'
                 f'{text(40, y + 4, label, size=12.5, fill=MUTED, font=MONO)}</g>')
        x = 170
        for name, c in items:
            w = mono_w(name, 13) + 38
            b.append(f'<g class="pop" style="animation-delay:{.3 + n * .04:.2f}s">'
                     f'<rect x="{x:.0f}" y="{y - 15}" width="{w:.0f}" height="30" rx="9" fill="#ffffff" '
                     f'fill-opacity=".04" stroke="#ffffff" stroke-opacity=".09"/>'
                     f'<circle cx="{x + 16:.0f}" cy="{y}" r="4.5" fill="{c}"/>'
                     f'{text(x + 28, y + 4.5, name, size=13, fill=INK, font=MONO)}</g>')
            x += w + 10
            n += 1
    return svg(W, H, "Tech stack", "".join(b))


# ───────────────────────── divider ─────────────────────────
def divider(num: str, en: str, zh: str) -> str:
    return svg(1000, 34, en.upper(), header(6, 22, num, en, zh, 988))


# ───────────────────────── project cards ─────────────────────────
def project(glyph, title, lang, lc, lines, accent) -> str:
    W, H = 490, 186
    b = [card(W, H),
         f'<circle class="breathe" cx="{W - 40}" cy="{H + 10}" r="120" fill="{accent}" fill-opacity=".10"/>',
         f'<g class="pop" style="animation-delay:.1s"><rect x="26" y="26" width="50" height="50" rx="13" '
         f'fill="{accent}" fill-opacity=".14" stroke="{accent}" stroke-opacity=".5"/>'
         f'{text(51, 59, glyph, size=24, fill=accent, weight=700, anchor="middle")}</g>',
         f'<g class="up" style="animation-delay:.2s">{text(94, 48, title, size=19, weight=700)}'
         f'<circle cx="99" cy="67" r="4.5" fill="{lc}"/>{text(110, 71.5, lang, size=12.5, fill=MUTED, font=MONO)}</g>',
         f'<g class="nudge"><path d="M{W - 46} 52 L{W - 30} 36 M{W - 42} 36 H{W - 30} V48" fill="none" '
         f'stroke="{MUTED}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></g>']
    for i, ln in enumerate(lines):
        b.append(f'<g class="up" style="animation-delay:{.35 + i * .1:.2f}s">'
                 f'{text(28, 118 + i * 24, ln, size=14.5 if i == 0 else 13, fill=INK if i == 0 else MUTED)}</g>')
    return svg(W, H, title, "".join(b))


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "project"


README = OUT.parent / "README.md"
START, END = "<!-- projects:start (auto-generated by scripts/gen.py) -->", "<!-- projects:end -->"


def update_readme(entries: list[tuple[str, dict]]) -> None:
    """Rewrite the block between the project markers in README.md."""
    if not README.exists():
        return
    md = README.read_text(encoding="utf-8")
    if START not in md or END not in md:
        print("README markers not found; skipped README update")
        return
    lines = [f'<a href="{escape(p["url"], {chr(34): "&quot;"})}"><img src="./assets/{fn}" width="49%" '
             f'alt="{escape(p["title"], {chr(34): "&quot;"})}" /></a>' for fn, p in entries]
    head, rest = md.split(START, 1)
    _, tail = rest.split(END, 1)
    new = head + START + "\n" + "\n".join(lines) + "\n" + END + tail
    if new != md:
        README.write_text(new, encoding="utf-8")
        print("updated README.md projects")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "hero.svg": hero(),
        "about.svg": about(),
        "stack.svg": stack(),
        "divider-activity.svg": divider("03", "activity", "動態"),
        "divider-projects.svg": divider("04", "projects", "作品"),
    }
    accents = [LAV, PINK, MINT, GOLD]
    entries = []
    for i, p in enumerate(PROJECTS):
        fn = f"project-{slug(p['title'])}.svg"
        files[fn] = project(p["icon"], p["title"], p["lang"], p["lang_color"], p["lines"],
                            accents[i % len(accents)])
        entries.append((fn, p))
    for fn, content in files.items():
        (OUT / fn).write_text(content, encoding="utf-8")
        print("wrote", fn)
    for old in OUT.glob("project-*.svg"):  # drop cards of removed projects
        if old.name not in files:
            old.unlink()
            print("removed", old.name)
    update_readme(entries)


if __name__ == "__main__":
    main()
