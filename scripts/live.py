"""Everything on the profile that moves on its own, redrawn by .github/workflows/live.yml.

  assets/revisions.svg   the latest commits, as a drawing's revision block
  assets/year.svg        the last year of contributions, one dot a day
  assets/book-N.svg      the latest writing, as a stack of books in ASCII
  README.md              the stack, between the WRITING markers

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
    """The writing as a bookshelf drawn in small characters, the thoughts page's
    ASCII hand: two shelves of books, every spine its own pattern and height, a
    lean, a lying-down stack, bookends, a plant and a mug. The real posts are the
    bold books, and a leader runs from each up to its title. Full width."""
    W = 1280
    FS = 7.2                  # small characters: the shelf reads as a picture
    CWm = FS * 0.6
    LH = FS * 1.02
    COLS = int((W - 60) / CWm)
    ROWS = 42
    rng = random.Random(42)
    grid = [[" "] * COLS for _ in range(ROWS)]
    ink = [[" "] * COLS for _ in range(ROWS)]

    def put(r, c, text, k):
        for i, ch in enumerate(text):
            if 0 <= r < ROWS and 0 <= c + i < COLS and ch != "\0":
                grid[r][c + i] = ch
                ink[r][c + i] = k

    FILL = [":", "|", "=", "#", ".", "~", "+", "/"]
    SHELVES = [19, 40]            # the rows the boards sit on
    real_spots = []

    def book(c, base, w, h, k, fill, band=True):
        top = base - h
        put(top, c + 1, "_" * (w - 2), k)
        for r in range(top + 1, base):
            put(r, c, "|", k)
            put(r, c + w - 1, "|", k)
            if w > 2:
                inner = ""
                for i in range(w - 2):
                    inner += fill if (r + i) % 2 == 0 or fill in "|:=" else " "
                put(r, c + 1, inner, "0" if k != "3" else "1")
        if band and h > 5 and w > 2:
            for rb in (top + 2, base - 2):
                put(rb, c + 1, "=" * (w - 2), k)

    def plant(c, base):
        art = ["  \\ | /  ", " -\\|/- ", "  .-'-.  ", " (     ) ", "  \\___/  "]
        for i, ln in enumerate(art):
            put(base - len(art) + i, c, ln, "1")

    def mug(c, base):
        art = ["  ) )  ", " ( (   ", " ._____.", " |     |]", " \\_____/"]
        for i, ln in enumerate(art):
            put(base - len(art) + i, c, ln, "1")

    def stack(c, base, n):
        for i in range(n):
            w = 22 + rng.randint(-4, 4)
            off = rng.randint(0, 3)
            r = base - 1 - i * 2
            put(r - 1, c + off + 1, "_" * (w - 2), "2")
            put(r, c + off, "|" + "=" * 2 + "_" * (w - 6) + "=" * 2 + "|", "2")
        return c + 30

    # the posts go on the top shelf, spaced across it so their titles have room
    slots = [int(COLS * (0.18 + 0.42 * i / max(1, len(posts) - 1 if len(posts) > 1 else 1))) for i in range(len(posts))] if len(posts) > 1 else [int(COLS * 0.3)]
    placed = set()
    for si, base in enumerate(SHELVES):
        c = 3
        put(base, 0, "=" * COLS, "3")
        put(base + 1, 2, "||", "2") if base + 1 < ROWS else None
        put(base + 1, COLS - 4, "||", "2") if base + 1 < ROWS else None
        put(base - 1, 1, "[", "2")
        while c < COLS - 8:
            if si == 0:
                hit = [s for s in slots if c <= s < c + 6]
                if hit:
                    idx = slots.index(hit[0])
                    w, h = 7, 15
                    book(c, base, w, h, "3", "#", band=True)
                    real_spots.append((idx, c + w // 2, base - h))
                    c += w + 1
                    continue
            roll = rng.random()
            if si == 0 and "plant" not in placed and c >= int(COLS * 0.8):
                placed.add("plant"); plant(c + 1, base); c += 12; continue
            if si == 1 and "stack" not in placed and c >= int(COLS * 0.55):
                placed.add("stack"); c = stack(c + 1, base, 4); continue
            if si == 1 and "mug" not in placed and c >= int(COLS * 0.88):
                placed.add("mug"); mug(c + 1, base); c += 12; continue
            if roll < 0.05 and c < COLS - 20:
                # a book leaning on the next
                for i in range(10):
                    put(base - 1 - i, c + i // 2, "/", "2")
                    put(base - 1 - i, c + 3 + i // 2, "/", "2")
                c += 9
                continue
            w = rng.choice([3, 3, 4, 4, 4, 5, 5, 6])
            h = rng.randint(9, 16)
            book(c, base, w, h, rng.choice(["1", "1", "2"]), rng.choice(FILL))
            c += w + (1 if rng.random() < 0.15 else 0)
        put(base - 1, COLS - 2, "]", "2")

    op = {"0": 0.32, "1": 0.5, "2": 0.75, "3": 1}
    top_pad = 96
    H = round(top_pad + ROWS * LH + 34)
    ox = 30
    out = [paper(W, H, 18),
           f'<text x="40" y="38" font-size="11" font-weight="600" letter-spacing="2" fill="{DECK_INK}" style="{MONO}">WRITING</text>',
           f'<text x="{W - 40}" y="38" text-anchor="end" font-size="13" fill="#3a3a3a">itsadarsh.substack.com</text>']
    rows = []
    for r in range(ROWS):
        spans, c = [], 0
        while c < COLS:
            if grid[r][c] == " ":
                c += 1
                continue
            k = ink[r][c]
            c0 = c
            while c < COLS and ink[r][c] == k and grid[r][c] != " ":
                c += 1
            spans.append(f'<tspan x="{ox + c0 * CWm:.1f}" fill-opacity="{op[k]}" font-weight="{600 if k == "3" else 400}">{esc("".join(grid[r][c0:c]))}</tspan>')
        if spans:
            rows.append(f'<text y="{top_pad + (r + 0.8) * LH:.1f}" xml:space="preserve" style="{MONO}">{"".join(spans)}</text>')
    out.append(f'<g font-size="{FS}" fill="{DECK_INK}">{"".join(rows)}</g>')
    # each post's title above the shelf, a leader down to its book
    for idx, col, toprow in real_spots:
        p = posts[idx]
        bx = ox + col * CWm
        by = top_pad + toprow * LH
        tx, ty = bx - 6, 66
        when = dt.date.fromisoformat(p["date"]).strftime("%b %Y").lower()
        out.append(f'<path d="M{bx:.1f} {by - 2:.1f}V{ty + 18}" fill="none" stroke="{DECK_INK}" stroke-width="0.9" stroke-opacity="0.7"/>')
        out.append(f'<circle cx="{bx:.1f}" cy="{by - 2:.1f}" r="2" fill="{DECK_INK}"/>')
        out.append(f'<text x="{bx + 8:.1f}" y="{ty}" font-size="17" fill="{DECK_INK}">{esc(p["title"].lower())}</text>')
        out.append(f'<text x="{bx + 8:.1f}" y="{ty + 18}" font-size="11" fill="{FAINT}" letter-spacing="0.4" style="{MONO}">{when} · read ↗</text>')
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
