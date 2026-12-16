"""Build dist/activity.svg: a red/white contribution curve for the last N days.

Run in CI:  python scripts/activity.py dist --user LuLucute-tw   (needs GITHUB_TOKEN)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

BG, INK, MUTED, RED, WHITE = "#151214", "#f5eef0", "#9a8f93", "#ff3b5c", "#ffffff"
MONO = "'JetBrains Mono','Cascadia Code','SF Mono',Menlo,Consolas,monospace"
SANS = "'Inter','Segoe UI','Noto Sans TC','Microsoft JhengHei',system-ui,sans-serif"

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(user: str, token: str) -> list[tuple[str, int]]:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-activity"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]


def smooth(pts: list[tuple[float, float]], lo: float, hi: float) -> str:
    """Catmull-Rom → cubic Bézier path through pts; control points clamped to [lo, hi] so it never dips below 0."""
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1 = (c1[0], min(max(c1[1], lo), hi))
        c2 = (c2[0], min(max(c2[1], lo), hi))
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


def render(days: list[tuple[str, int]], n: int = 31) -> str:
    days = days[-n:]
    W, H = 1000, 280
    L, R, T, B = 60, 30, 56, 50
    pw, ph = W - L - R, H - T - B
    peak = max(c for _, c in days)
    top = max(4, peak + (-peak % 4))  # nice round y-max, divisible into 4 bands
    xs = [L + pw * i / (len(days) - 1) for i in range(len(days))]
    pts = [(x, T + ph - ph * c / top) for x, (_, c) in zip(xs, days)]
    line = smooth(pts, T, T + ph)
    area = f"{line} L{pts[-1][0]:.1f} {T + ph} L{pts[0][0]:.1f} {T + ph} Z"
    total = sum(c for _, c in days)
    active = sum(1 for _, c in days if c)

    g = []
    for i in range(5):  # grid + y labels
        y = T + ph * i / 4
        g.append(f'<path d="M{L} {y:.1f}H{W - R}" stroke="#fff" stroke-opacity=".06"/>'
                 f'<text x="{L - 12}" y="{y + 4:.1f}" text-anchor="end" font-family="{MONO}" '
                 f'font-size="11" fill="{MUTED}">{round(top * (4 - i) / 4)}</text>')
    for i in range(0, len(days), 5):  # x labels
        d = dt.date.fromisoformat(days[i][0])
        g.append(f'<text x="{xs[i]:.1f}" y="{H - 22}" text-anchor="middle" font-family="{MONO}" '
                 f'font-size="11" fill="{MUTED}">{d.month}/{d.day}</text>')
    dots = "".join(
        f'<circle class="pop" style="animation-delay:{1.2 + i * .03:.2f}s" cx="{x:.1f}" cy="{y:.1f}" '
        f'r="{4 if c else 2.5}" fill="{WHITE if c else BG}" stroke="{RED}" stroke-width="2"/>'
        for i, ((x, y), (_, c)) in enumerate(zip(pts, days)))
    plen = int(pw * 3)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Contributions in the last {n} days"><title>Contributions in the last {n} days</title><style>
@keyframes draw{{to{{stroke-dashoffset:0}}}}
@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes pop{{from{{opacity:0;transform:scale(.3)}}to{{opacity:1;transform:none}}}}
.draw{{animation:draw 1.8s cubic-bezier(.6,0,.2,1) .2s both}}
.fade{{animation:fade 1.2s ease .8s both}}
.pop{{transform-box:fill-box;transform-origin:center;animation:pop .4s cubic-bezier(.2,.8,.3,1.3) both}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style><defs><linearGradient id="ar" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity=".45"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>
<linearGradient id="ln" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{RED}"/><stop offset="1" stop-color="#ff8a9e"/></linearGradient></defs>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="{BG}" stroke="#fff" stroke-opacity=".08"/>
<text x="{L}" y="34" font-family="{SANS}" font-size="15" font-weight="600" fill="{INK}">最近 {n} 天的貢獻</text>
<text x="{W - R}" y="34" text-anchor="end" font-family="{MONO}" font-size="12" fill="{MUTED}"><tspan fill="{RED}">{total}</tspan> contributions · <tspan fill="{WHITE}">{active}</tspan> active days</text>
{''.join(g)}
<path class="fade" d="{area}" fill="url(#ar)"/>
<path class="draw" d="{line}" fill="none" stroke="url(#ln)" stroke-width="3" stroke-linecap="round" stroke-dasharray="{plen}" stroke-dashoffset="{plen}"/>
{dots}
</svg>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--user", required=True)
    ap.add_argument("--days", type=int, default=31)
    a = ap.parse_args()
    days = fetch(a.user, os.environ["GITHUB_TOKEN"])
    today = dt.date.today().isoformat()
    days = [d for d in days if d[0] <= today]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "activity.svg").write_text(render(days, a.days), encoding="utf-8")
    print("wrote", out / "activity.svg")


if __name__ == "__main__":
    main()
