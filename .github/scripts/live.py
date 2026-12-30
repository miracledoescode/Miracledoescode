"""Draws the README from public GitHub data, once a day.

The ring around the black hole is spelled out of my latest commit messages and
the launch log shows when each project last shipped. Standard library only. If
GitHub fails, this exits with an error and yesterday's pictures stay up.
"""
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = "miracledoescode"
GLYPHS = json.loads((Path(__file__).parent / "glyphs.json").read_text())
INK, DIM, LINE = "#FFFFFF", "#8A8A8A", "#262626"
PHASES, TURN = 24, 12

# file name, repo, what it does, note
PROJECTS = [
    ("tally", f"{USER}/tally", "finds payouts that went missing", "v1.0.0"),
    ("corridor", f"{USER}/corridor", "tracked 46,220 prediction markets", "paused"),
    ("loopz", f"{USER}/loopz", "brain dump in, one task out", "with dami"),
    ("latch", None, "keeps my books, answers in telegram", "private"),
    ("deck", "dev-dami/deck", "many coding agents, one app", "contributor"),
]


def commits(query, count=100):
    qs = urllib.parse.urlencode({"q": f"author:{USER} is:public {query}", "sort": "author-date",
                                 "order": "desc", "per_page": count})
    req = urllib.request.Request(
        f"https://api.github.com/search/commits?{qs}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "profile-readme",
                 "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("incomplete_results") or not data["items"]:
        raise RuntimeError(f"no usable answer from GitHub for {query}")
    return [(i["commit"]["message"].splitlines()[0],
             datetime.fromisoformat(i["commit"]["author"]["date"]).astimezone(timezone.utc))
            for i in data["items"]]


def letters():
    titles = [t for t, _ in commits(f"user:{USER} -repo:{USER}/{USER}") if " " in t and not re.search(r"^merge|claude", t, re.I)]
    return re.sub(r"[^!-~]", "", "".join(titles)) or USER


def ago(then, today):
    days = (today.date() - then.date()).days
    if days < 1:
        return "today"
    if days < 60:
        return f"{days}d ago"
    return f"{days // 30}mo ago" if days < 365 else f"{days // 365}y ago"


def text(s, x, y, size, fill, weight=400, end=False):
    k, adv = size / GLYPHS["upm"], GLYPHS["adv"]
    if end:
        x -= len(s) * adv * k
    out = "".join(f'<path transform="translate({i * adv})" d="{GLYPHS[str(weight)][c]}"/>'
                  for i, c in enumerate(s) if c in GLYPHS[str(weight)])
    return f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({k:.4f} {-k:.4f})">{out}</g>'


def light(x, y):
    """Brightness and angle at a point, with the hole's edge at radius 1."""
    tilt = math.radians(9)
    dx, dy = x * math.cos(tilt) + y * math.sin(tilt), -x * math.sin(tilt) + y * math.cos(tilt)
    r, flat = math.hypot(x, y), 0.115
    disc = math.hypot(dx, dy / flat)
    front = dy > 0
    glow, angle = 0.0, math.atan2(y, x)
    if r > 1.0:
        glow = math.exp(-((r - 1.12) / 0.07) ** 2)
        reach = 0.3 if y < 0 else 0.17
        if r > 1.12:
            glow = max(glow, 0.8 * math.exp(-(r - 1.12) / reach))
    if 1.3 < disc < 5.2 and (front or r > 1.0):
        d = min(1.0, (1.95 / disc) ** 1.1) * (1 - 0.3 * dx / disc) * min(1, (5.2 - disc) / 1.4)
        if d > glow:
            glow, angle = d, math.atan2(dy / flat, dx)
    return min(1.0, glow), angle


def hole(source, cx, cy, radius, box):
    """Text laid on a grid, each letter lit by where it sits around the hole."""
    x0, y0, x1, y1 = box
    cw, ch = 6.0, 10.4
    k = cw / GLYPHS["adv"]
    groups, used, n = [[] for _ in range(PHASES)], set(), 0
    for row in range(int((y1 - y0) / ch)):
        for col in range(int((x1 - x0) / cw)):
            px, py = x0 + (col + .5) * cw, y0 + (row + .5) * ch
            glow, angle = light((px - cx) / radius, (py - cy) / radius)
            if glow < 0.07:
                continue
            g = source[n % len(source)]
            n += 1
            used.add(g)
            phase = int((angle / math.tau % 1) * PHASES) % PHASES
            groups[phase].append(f'<use href="#g{ord(g)}" x="{(px - cw / 2) / k:.0f}" y="{-(py + 3.6) / k:.0f}" '
                                 f'opacity="{round(glow ** .9, 1) or .1}"/>')
    defs = "".join(f'<path id="g{ord(g)}" d="{GLYPHS["700"][g]}"/>' for g in sorted(used))
    body = "".join(f'<g class="p" style="animation-delay:{-TURN * i / PHASES:.2f}s">'
                   f'<g fill="{INK}" transform="scale({k:.5f} {-k:.5f})">{"".join(cells)}</g></g>'
                   for i, cells in enumerate(groups))
    return f"<defs>{defs}</defs>{body}"


def svg(w, h, label, body, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}">'
            f'<style>{css}</style><rect width="{w}" height="{h}" fill="#000"/>{body}</svg>\n')


def top(source, small):
    css = (f".p{{animation:turn {TURN}s ease-in-out infinite}}@keyframes turn{{0%,100%{{opacity:1}}50%{{opacity:.38}}}}"
           "@media(prefers-reduced-motion:reduce){.p{animation:none}}")
    label = "Miracle Mathew, applied AI engineer"
    if small:
        art = hole(source, 240, 215, 92, (0, 20, 480, 420))
        words = text("Miracle Mathew", 28, 480, 38, INK, 700) + text("applied AI engineer", 28, 514, 20, DIM)
        return svg(480, 550, label, art + words, css)
    art = hole(source, 540, 212, 126, (0, 10, 900, 470))
    words = text("Miracle", 44, 352, 46, INK, 700) + text("Mathew", 44, 400, 46, INK, 700)
    words += text("applied AI engineer", 44, 436, 18, DIM)
    return svg(900, 480, label, art + words, css)


def head(today, small):
    w, m, s = (480, 28, 17) if small else (900, 44, 15)
    body = text("launch log", m, 42, s, DIM) + text(f"updated {today:%b} {today.day}".lower(), w - m, 42, s, DIM, end=True)
    return svg(w, 62, "Launch log", body)


def row(name, what, note, when, small):
    label = f"{name}: {what}. {note}. {when}"
    if small:
        what = f"{what} / {note}" if when else what
        body = (f'<rect x="28" width="424" height="1" fill="{LINE}"/>' + text(name, 28, 42, 25, INK, 700)
                + text(when or note, 452, 42, 17, INK if when else DIM, end=True) + text(what, 28, 72, 16.5, DIM))
        return svg(480, 94, label, body)
    body = (f'<rect x="44" width="812" height="1" fill="{LINE}"/>' + text(name, 44, 42, 23, INK, 700)
            + text(what, 200, 41, 16, DIM) + (text(note, 735, 41, 16, DIM, end=True) if when else "")
            + text(when or note, 856, 41, 16, INK if when else DIM, end=True))
    return svg(900, 66, label, body)


def main():
    out = Path(sys.argv[1])
    today = datetime.now(timezone.utc)
    source = letters()
    last = {repo: commits(f"repo:{repo}", 1)[0][1] for _, repo, _, _ in PROJECTS if repo}
    files = {}
    for small, tail in ((False, ""), (True, "-small")):
        files[f"top{tail}"] = top(source, small)
        files[f"log{tail}"] = head(today, small)
        for name, repo, what, note in PROJECTS:
            files[f"{name}{tail}"] = row(name, what, note, ago(last[repo], today) if repo else "", small)
    out.mkdir(parents=True, exist_ok=True)
    for name, body in files.items():
        (out / f"{name}.svg").write_text(body)
    print({k: f"{v:%Y-%m-%d}" for k, v in last.items()})


if __name__ == "__main__":
    main()
