"""Puts today's pull request count into the README pictures, once a day.

The pictures are finished drawings in pictures/, all but one line. Standard
library only. If GitHub fails, this exits with an error and yesterday's
pictures stay up.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).parent
USER = "miracledoescode"
FONT = json.loads((HERE / "letters.json").read_text())
MARKS = {"moveTo": "M", "lineTo": "L", "curveTo": "C", "qCurveTo": "Q", "closePath": "Z", "endPath": ""}


def count(extra=""):
    """My public pull requests to repos that aren't mine."""
    query = urllib.parse.urlencode({"q": f"author:{USER} -user:{USER} type:pr is:public {extra}".strip(), "per_page": 1})
    req = urllib.request.Request(f"https://api.github.com/search/issues?{query}", headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-readme",
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
    problem = None
    for wait in (0, 5, 20, 65):  # GitHub's search now and then times out or rate-limits
        time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                data = json.load(res)
        except urllib.error.URLError as error:
            problem = error
            continue
        if data["total_count"] and not data.get("incomplete_results"):
            return data["total_count"]
        problem = "incomplete answer"
    raise RuntimeError(f"no usable answer from GitHub: {problem}")


def outline(words, x, y, size):
    k, out = size / FONT["upm"], []
    for c in words:
        glyph = FONT["glyphs"][c]
        for op, points in glyph["ops"]:
            out.append(MARKS[op] + " ".join(f"{x + px * k:.2f} {y - py * k:.2f}" for px, py in points))
        x += glyph["w"] * k
    return "".join(out)


def main():
    out = Path(sys.argv[1])
    opened, merged = count(), count("is:merged")
    line = f"{opened} pull requests, {merged} merged"
    done = {}
    for picture in sorted((HERE / "pictures").glob("*.svg")):
        body = re.sub(r"\{\{COUNT (\S+) (\S+) (\S+)\}\}", lambda m: outline(line, *map(float, m.groups())), picture.read_text())
        done[picture.name] = body.replace("{{LABEL}}", line)
    if len(done) != 4 or any("{{" in body for body in done.values()):
        raise RuntimeError("a picture is missing or half filled in")
    out.mkdir(parents=True, exist_ok=True)
    for name, body in done.items():
        (out / name).write_text(body)
    print(line)


if __name__ == "__main__":
    main()
