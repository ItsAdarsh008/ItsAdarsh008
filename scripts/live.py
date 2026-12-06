"""Everything on the profile that moves on its own, redrawn by .github/workflows/live.yml.

  assets/revisions.svg   the latest commits, as a drawing's revision block
  assets/year.svg        the last year of contributions, one dot a day
  assets/writing.svg     the latest writing, chalked on a cafe's board in dots
  README.md              the cafe, between the WRITING markers

Needs GITHUB_TOKEN (the Action's own is enough). With --seed FILE it draws
from saved data instead of asking anyone, which is how the first copy was made.
"""

import base64
import datetime as dt
import json
import math
import os
import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import DECK_INK, DECK_SURFACE, FAINT, MUTED, esc, svg_doc  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
USER = os.environ.get("PROFILE_USER", "ItsAdarsh008")
REPO = os.environ.get("GITHUB_REPOSITORY", f"{USER}/{USER}")
FEED = "https://itsadarsh.substack.com/feed"
MONO = "font-family:M,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"


def mono_css():
    out = []
    for w in (400, 600):
        with open(os.path.join(ROOT, "scripts", "fonts", f"plex-mono-{w}.woff2"), "rb") as f:
            b = base64.b64encode(f.read()).decode()
        out.append("@font-face{font-family:M;font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2')}" % (w, b))
    return "".join(out)


def http(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36" if "substack" in url else "profile-live"), "Accept": ("application/rss+xml, application/xml;q=0.9, */*;q=0.8" if "substack" in url else "application/vnd.github+json")})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok and "github.com" in url:
        req.add_header("Authorization", f"Bearer {tok}")
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def paper(W, H, r=14):
    return (f'<rect width="{W}" height="{H}" rx="{r}" fill="{DECK_SURFACE}"/>'
            f'<defs><pattern id="pg" width="12" height="12" patternUnits="userSpaceOnUse"><path d="M12 0H0V12" fill="none" stroke="#0a0a0b" stroke-opacity="0.055" stroke-width="0.7"/></pattern></defs>'
            f'<rect width="{W}" height="{H}" rx="{r}" fill="url(#pg)"/>'
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="{r}" fill="none" stroke="#000" stroke-opacity="0.08"/>')


# ---------------------------------------------------------------- revisions
def fetch_pushes():
    since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)
    commits, repos, rows = 0, set(), []
    for page in (1, 2, 3):
        evs = json.loads(http(f"https://api.github.com/users/{USER}/events/public?per_page=100&page={page}"))
        if not evs:
            break
        for e in evs:
            t = dt.datetime.fromisoformat(e["created_at"].replace("Z", "+00:00"))
            if t < since or e["type"] != "PushEvent":
                continue
            repo = e["repo"]["name"].split("/")[-1]
            if repo == USER:  # the profile's own redraws aren't news
                continue
            commits += e["payload"].get("size") or len(e["payload"].get("commits", []))
            repos.add(repo)
            for c in reversed(e["payload"].get("commits", [])):
                rows.append({"sha": c["sha"][:7], "repo": repo, "msg": c["message"].splitlines()[0], "t": t.isoformat()})
    return {"commits": commits, "repos": sorted(repos), "rows": rows[:4]}


def revisions_svg(d):
    """The latest commits as a drawing's revision block: the same ruled table as
    the title block in the footer, newest at the top."""
    W = 1280
    rows = d["rows"][:4]
    head, rh = 46, 36
    H = 12 + head + rh * (len(rows) + 1) + 12
    ink, x0, x1 = DECK_INK, 12, W - 12
    cols = [x0, 136, 262, 470, x1]  # rev · date · repo · description
    y0 = 12
    out = [paper(W, H), f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{H - 24}" fill="none" stroke="{ink}" stroke-width="1.4"/>',
           f'<text x="{x0 + 16}" y="{y0 + 29}" font-size="11" font-weight="600" letter-spacing="2" fill="{ink}" style="{MONO}">REVISIONS</text>']
    total = f'{d["commits"]:,} commits · last 30 days · {len(d["repos"])} public repos'
    out.append(f'<text x="{x1 - 16}" y="{y0 + 29}" text-anchor="end" font-size="13" fill="#3a3a3a">{total}</text>')
    # the one saturated colour, blinking the way the site's commit counter does
    out.append(f'<circle cx="{x1 - 16 - len(total) * 6.75 - 12:.0f}" cy="{y0 + 24.5}" r="4.5" fill="#1f8a4c">'
               '<animate attributeName="opacity" values="1;.3;1" dur="2.4s" repeatCount="indefinite"/></circle>')
    y = y0 + head
    out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{ink}" stroke-opacity="0.6"/>')
    for i, lab in enumerate(["REV", "DATE", "REPO", "DESCRIPTION"]):
        out.append(f'<text x="{cols[i] + 16}" y="{y + 23}" font-size="9.5" letter-spacing="1.5" fill="{FAINT}" style="{MONO}">{lab}</text>')
    for c in cols[1:-1]:
        out.append(f'<line x1="{c}" y1="{y}" x2="{c}" y2="{H - 12}" stroke="{ink}" stroke-opacity="0.6"/>')
    for k, r in enumerate(rows):
        y += rh
        out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{ink}" stroke-opacity="{0.6 if k == 0 else 0.22}"/>')
        msg = r["msg"]
        if len(msg) > 80:
            msg = msg[:78].rstrip(" ,;:") + "…"
        when = dt.datetime.fromisoformat(r["t"]).strftime("%b %d").lower()
        out.append(f'<text x="{cols[0] + 16}" y="{y + 23}" font-size="12.5" fill="{ink}" fill-opacity="0.7" style="{MONO}">{esc(r["sha"])}</text>')
        out.append(f'<text x="{cols[1] + 16}" y="{y + 23}" font-size="12.5" fill="{ink}" fill-opacity="0.7" style="{MONO}">{when}</text>')
        out.append(f'<text x="{cols[2] + 16}" y="{y + 23}" font-size="13.5" font-weight="600" fill="{ink}">{esc(r["repo"])}</text>')
        out.append(f'<text x="{cols[3] + 16}" y="{y + 23}" font-size="13.5" fill="{ink}">{esc(msg)}</text>')
    return svg_doc(W, H, "".join(out), css=mono_css(), title=f'{d["commits"]} commits in the last 30 days')


# ---------------------------------------------------------------- the year, in dots
def fetch_year():
    q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}",
         "variables": {"u": USER}}
    cal = json.loads(http("https://api.github.com/graphql", json.dumps(q).encode()))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [dd for w in cal["weeks"] for dd in w["contributionDays"]]
    return {"start": days[0]["date"], "counts": [dd["contributionCount"] for dd in days], "total": cal["totalContributions"]}


def year_svg(d):
    """Each day a bot. Empty days stay as faint marks on the grid; the rest fly in
    from the left and settle, bigger the more was pushed that day."""
    W, H = 1280, 250
    start = dt.date.fromisoformat(d["start"])
    counts = d["counts"]
    weeks = math.ceil(len(counts) / 7)
    cell = min(21, (W - 120) / weeks)
    ox = (W - weeks * cell) / 2
    oy = 74
    peak = max(counts) or 1
    rng = random.Random(5)
    out = [paper(W, H, 18),
           f'<text x="{ox}" y="44" font-size="11.5" fill="{FAINT}" letter-spacing="0.6" style="{MONO}">last 12 months · one bot a day</text>',
           f'<text x="{W - ox}" y="46" text-anchor="end" font-size="26" fill="{DECK_INK}">{d["total"]:,}<tspan font-size="12" fill="{MUTED}" dx="8">contributions</tspan></text>']
    marks, bots = [], []
    last_month = None
    for i, n in enumerate(counts):
        day = start + dt.timedelta(days=i)
        w, wd = divmod(i, 7)
        cx, cy = ox + (w + .5) * cell, oy + (wd + .5) * cell
        if wd == 0 and day.month != last_month and day.day <= 7:
            last_month = day.month
            out.append(f'<text x="{cx - cell / 2}" y="{oy + 7 * cell + 22}" font-size="10.5" fill="{FAINT}" style="{MONO}">{day.strftime("%b").lower()}</text>')
        if n == 0:
            marks.append(f"M{cx:.1f} {cy:.1f}h0")
            continue
        r = 2.6 + 5.2 * math.sqrt(n / peak)
        sx, sy = rng.uniform(-260, -40), rng.uniform(-60, 60)
        begin = 0.2 + (w / weeks) * 1.8 + rng.uniform(0, 0.25)
        # drawn where it belongs by default; the animation only adds the flight in,
        # so anything that doesn't run SMIL still shows the finished year
        total = begin + 1.1
        k = begin / total
        bots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}">'
                    f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{k:.3f};{k + 0.05 * (1 - k):.3f};1" dur="{total:.2f}s" fill="freeze"/>'
                    f'<animateTransform attributeName="transform" type="translate" values="{sx:.0f} {sy:.0f};{sx:.0f} {sy:.0f};0 0" '
                    f'keyTimes="0;{k:.3f};1" dur="{total:.2f}s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1"/></circle>')
    out.append(f'<path d="{"".join(marks)}" stroke="{DECK_INK}" stroke-opacity="0.16" stroke-width="2.4" stroke-linecap="round" fill="none"/>')
    out.append(f'<g fill="{DECK_INK}">{"".join(bots)}</g>')
    return svg_doc(W, H, "".join(out), css=mono_css(), title=f'{d["total"]} contributions in the last year')


# ---------------------------------------------------------------- writing, as a stack of books
def fetch_writing():
    root = ET.fromstring(http(FEED))
    posts = []
    for it in root.iter("item"):
        t = dt.datetime.strptime(it.findtext("pubDate"), "%a, %d %b %Y %H:%M:%S %Z")
        posts.append({"title": it.findtext("title"), "link": it.findtext("link"), "date": t.date().isoformat()})
    return posts[:6]


def writing_svg(posts):
    """The writing as a cafe in dots: the posts chalked on the board as the menu,
    the counter, the machine and the window around it. Steam rises from the cups."""
    import cafe
    n = min(len(posts), 5)
    W, H = cafe.W, cafe.H
    out = [paper(W, H), cafe.scene(n)]
    oy = 0
    # steam off the cups: dashed strokes whose dashes drift upward
    for sx, sy in cafe.STEAM:
        for k, dx in enumerate((-5, 5)):
            x, y = sx + dx, sy
            out.append(f'<path d="M{x} {y}c-6 -10 6 -16 0 -26s6 -16 0 -26" stroke="{DECK_INK}" stroke-opacity="0.5" stroke-width="0.8" stroke-linecap="round" stroke-dasharray="4 5" fill="none">'
                       f'<animate attributeName="stroke-dashoffset" values="0;18" dur="{1.8 + k * 0.5}s" repeatCount="indefinite"/></path>')
    # the menu on the board
    x0, y0, x1, y1 = cafe.board(n)
    cx = (x0 + x1) / 2
    out.append(f'<text x="{cx}" y="{y0 + 38}" text-anchor="middle" font-size="11" letter-spacing="3.2" fill="{DECK_INK}" style="{MONO}">TODAY&#8217;S READS</text>')
    out.append(f'<path d="M{cx - 64} {y0 + 52}h50m28 0h50" stroke="{DECK_INK}" stroke-width="0.7"/><path d="M{cx} {y0 + 48}l4 4l-4 4l-4 -4z" fill="none" stroke="{DECK_INK}" stroke-width="0.7"/>')
    y = y0 + 92
    for p in posts[:n]:
        t = p["title"]
        if len(t) > 46:
            t = t[:45].rstrip() + "…"
        when = dt.date.fromisoformat(p["date"]).strftime("%b %Y").lower()
        out.append(f'<text x="{x0 + 26}" y="{y}" font-size="15" fill="{DECK_INK}">{esc(t)}</text>')
        out.append(f'<text x="{x0 + 26}" y="{y + 16}" font-size="10.5" fill="{DECK_INK}" fill-opacity="0.55" style="{MONO}">{when}  ·  read &#8599;</text>')
        y += 52
    out.append(f'<text x="{cx}" y="{y1 - 20}" text-anchor="middle" font-size="10.5" fill="{DECK_INK}" fill-opacity="0.55" style="{MONO}">itsadarsh.substack.com</text>')
    return svg_doc(W, H, "".join(out), css=mono_css(), title="writing: " + "; ".join(p["title"] for p in posts))


def books(posts):
    with open(os.path.join(A, "writing.svg"), "w") as f:
        f.write(writing_svg(posts))
    return ('<p><a href="https://itsadarsh.substack.com"><img src="assets/writing.svg" width="100%" alt="writing: '
            + esc("; ".join(p["title"] for p in posts)) + '"></a></p>')


def put_readme(marker, block):
    path = os.path.join(ROOT, "README.md")
    with open(path) as f:
        text = f.read()
    text = re.sub(rf"(<!-- {marker}:START -->)(.*?)(<!-- {marker}:END -->)", lambda m: f"{m.group(1)}\n{block}\n{m.group(3)}", text, flags=re.S)
    with open(path, "w") as f:
        f.write(text)


def main():
    if "--seed" in sys.argv:
        with open(sys.argv[sys.argv.index("--seed") + 1]) as f:
            data = json.load(f)
    else:
        data = {}
        for key, fn in (("pushes", fetch_pushes), ("year", fetch_year), ("writing", fetch_writing)):
            try:
                data[key] = fn()
            except Exception as e:  # one feed down shouldn't stop the others
                print(f"{key}: {e}")
    if data.get("pushes") and data["pushes"]["rows"]:
        open(os.path.join(A, "revisions.svg"), "w").write(revisions_svg(data["pushes"]))
    if data.get("year"):
        open(os.path.join(A, "year.svg"), "w").write(year_svg(data["year"]))
    if data.get("writing"):
        put_readme("WRITING", books(data["writing"]))
    print("live:", ", ".join(k for k in data if data[k]))


if __name__ == "__main__":
    main()
