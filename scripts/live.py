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
    """The last thirty days from GraphQL: commits by repo, the day by day, and the
    newest commits across them. (Public push events no longer carry their commits.)"""
    local = dt.timezone(dt.timedelta(hours=-5))
    now = dt.datetime.now(local)
    since = (now - dt.timedelta(days=30)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    q = {"query": """query($u:String!,$from:DateTime!,$since:GitTimestamp!){user(login:$u){contributionsCollection(from:$from){restrictedContributionsCount
        commitContributionsByRepository(maxRepositories:12){contributions{totalCount}
          repository{name isPrivate defaultBranchRef{target{... on Commit{history(first:8,since:$since){
            nodes{oid messageHeadline committedDate author{user{login}}}}}}}}}
        contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}""",
         "variables": {"u": USER, "from": since, "since": since}}
    res = json.loads(http("https://api.github.com/graphql", json.dumps(q).encode()))
    if not res.get("data"):
        raise RuntimeError(f"graphql: {res.get('errors')}")
    cc = res["data"]["user"]["contributionsCollection"]
    by_repo, rows = {}, []
    for r in cc["commitContributionsByRepository"]:
        repo = r["repository"]
        if repo["isPrivate"] or repo["name"] == USER:   # the profile's own redraws aren't news
            continue
        by_repo[repo["name"]] = r["contributions"]["totalCount"]
        hist = ((repo.get("defaultBranchRef") or {}).get("target") or {}).get("history") or {"nodes": []}
        for c in hist["nodes"]:
            who = ((c.get("author") or {}).get("user") or {}).get("login")
            if who and who.lower() != USER.lower():
                continue
            rows.append({"sha": c["oid"][:7], "repo": repo["name"], "msg": c["messageHeadline"],
                         "t": dt.datetime.fromisoformat(c["committedDate"].replace("Z", "+00:00")).astimezone(local).isoformat()})
    rows.sort(key=lambda r: r["t"], reverse=True)
    # private work arrives only as a count: no names, no messages, one block
    private = cc.get("restrictedContributionsCount") or 0
    by_day = {dd["date"]: dd["contributionCount"] for w in cc["contributionCalendar"]["weeks"] for dd in w["contributionDays"] if dd["contributionCount"]}
    return {"commits": sum(by_repo.values()), "repos": sorted(by_repo), "rows": rows[:4], "by_repo": by_repo,
            "private": private, "by_day": by_day, "asof": now.isoformat()}


def revisions_svg(d):
    """The latest commits as a drawing's revision block: each change marked with a
    revision triangle and its number, as drawings mark them, newest at the top;
    a strip of the last thirty days over it, and the month by repo under it."""
    W = 1280
    rows = d["rows"][:4]
    by_day, by_repo = d.get("by_day") or {}, d.get("by_repo") or {}
    asof = dt.datetime.fromisoformat(d["asof"]) if d.get("asof") else dt.datetime.now(dt.timezone(dt.timedelta(hours=-5)))
    head, rh, foot = 58, 54, (46 if (by_repo or d.get("private")) else 0)
    H = 12 + head + rh * len(rows) + foot + 14
    ink, x0, x1 = DECK_INK, 12, W - 12
    y0 = 12
    out = [paper(W, H), f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{H - 24}" fill="none" stroke="{ink}" stroke-width="1.4"/>',
           f'<text x="{x0 + 18}" y="{y0 + 34}" font-size="11" font-weight="600" letter-spacing="2" fill="{ink}" style="{MONO}">REVISIONS</text>']
    priv = d.get("private") or 0
    total = f'{d["commits"] + priv:,} contributions  ·  {len(d["repos"])} public repos' + (" + private" if priv else "") + "  ·  30 days"
    out.append(f'<text x="{x1 - 18}" y="{y0 + 34}" text-anchor="end" font-size="13" fill="#3a3a3a">{total}</text>')
    # the last thirty days, a day to a bar
    if by_day:
        days = [(asof.date() - dt.timedelta(days=29 - i)) for i in range(30)]
        vals = [by_day.get(dd.isoformat(), 0) for dd in days]
        top = max(vals) or 1
        bx0, bw, gap, bh = 190, 13, 4, 26
        base = y0 + 40
        for i, v in enumerate(vals):
            x = bx0 + i * (bw + gap)
            if v:
                hgt = max(2.5, bh * v / top)
                out.append(f'<rect x="{x}" y="{base - hgt:.1f}" width="{bw}" height="{hgt:.1f}" fill="{ink}" fill-opacity="{0.2 + 0.5 * v / top:.2f}"/>')
            else:
                out.append(f'<rect x="{x}" y="{base - 1}" width="{bw}" height="1" fill="{ink}" fill-opacity="0.25"/>')
        out.append(f'<text x="{bx0}" y="{base + 12}" font-size="9" fill="{FAINT}" style="{MONO}">{days[0].strftime("%b %d").lower()}</text>')
        out.append(f'<text x="{bx0 + 30 * (bw + gap) - gap}" y="{base + 12}" text-anchor="end" font-size="9" fill="{FAINT}" style="{MONO}">today</text>')
    y = y0 + head
    out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{ink}" stroke-opacity="0.6"/>')
    def ago(t):
        days_ = (asof.date() - t.astimezone(asof.tzinfo).date()).days
        return "today" if days_ <= 0 else "yesterday" if days_ == 1 else f"{days_} days ago"
    n0 = d["commits"]
    for k, r in enumerate(rows):
        t = dt.datetime.fromisoformat(r["t"])
        if k:
            out.append(f'<line x1="{x0 + 18}" y1="{y}" x2="{x1 - 18}" y2="{y}" stroke="{ink}" stroke-opacity="0.18"/>')
        # the revision triangle, its number
        tx, ty = x0 + 38, y + 29
        out.append(f'<path d="M{tx} {ty - 12}L{tx + 12} {ty + 9}H{tx - 12}Z" fill="none" stroke="{ink}" stroke-width="1.1" stroke-linejoin="round"/>')
        out.append(f'<text x="{tx}" y="{ty + 5.5}" text-anchor="middle" font-size="9" font-weight="600" fill="{ink}" style="{MONO}">{n0 - k}</text>')
        msg = r["msg"]
        if len(msg) > 96:
            msg = msg[:94].rstrip(" ,;:") + "…"
        out.append(f'<text x="{x0 + 74}" y="{y + 25}" font-size="14.5" fill="{ink}">{esc(msg)}</text>')
        out.append(f'<text x="{x0 + 74}" y="{y + 43}" font-size="11" fill="{ink}" fill-opacity="0.55" style="{MONO}">'
                   f'<tspan font-weight="600" fill-opacity="1">{esc(r["repo"])}</tspan>  ·  {esc(r["sha"])}</text>')
        out.append(f'<text x="{x1 - 18}" y="{y + 25}" text-anchor="end" font-size="11.5" fill="{ink}" fill-opacity="0.75" style="{MONO}">{ago(t)}</text>')
        out.append(f'<text x="{x1 - 18}" y="{y + 43}" text-anchor="end" font-size="10.5" fill="{FAINT}" style="{MONO}">{t.strftime("%b %d").lower()}</text>')
        y += rh
    # the month, by repo: one bar cut in proportion
    if by_repo or priv:
        out.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{ink}" stroke-opacity="0.6"/>')
        out.append(f'<text x="{x0 + 18}" y="{y + 28}" font-size="9.5" letter-spacing="1.5" fill="{FAINT}" style="{MONO}">BY REPO</text>')
        items = sorted(by_repo.items(), key=lambda kv: -kv[1])
        if priv:
            items.append(("private", priv))
        tot = sum(v for _, v in items) or 1
        bx, bx_end, by_ = x0 + 120, x1 - 18, y + 14
        span = bx_end - bx
        pats = ["none", "url(#rh1)", "url(#rh2)", "url(#rh3)"]
        out.append('<defs>' + "".join(f'<pattern id="rh{i}" width="{w_}" height="{w_}" patternUnits="userSpaceOnUse" patternTransform="rotate({a_})"><path d="M0 0V{w_}" stroke="{ink}" stroke-width="0.6"/></pattern>'
                                      for i, (w_, a_) in enumerate(((3.2, 45), (2.2, -45), (4.5, 90)), 1))
                   + f'<pattern id="rhp" width="5" height="5" patternUnits="userSpaceOnUse"><circle cx="2.5" cy="2.5" r="0.9" fill="{ink}"/></pattern>' + '</defs>')
        x = bx
        for i, (repo, v) in enumerate(items):
            w_ = span * v / tot
            fill = "url(#rhp)" if repo == "private" and priv else pats[i % len(pats)]
            out.append(f'<rect x="{x:.1f}" y="{by_}" width="{w_:.1f}" height="18" fill="{fill if fill != "none" else "#fbfbfb"}" stroke="{ink}" stroke-width="0.9"/>')
            label = f"{repo}  {v}"
            if w_ > len(label) * 7.2 + 16:
                out.append(f'<rect x="{x + 6:.1f}" y="{by_ + 3}" width="{len(label) * 6.6 + 8:.1f}" height="12" fill="#f6f6f4"/>')
                out.append(f'<text x="{x + 10:.1f}" y="{by_ + 12.5}" font-size="10" fill="{ink}" style="{MONO}">{esc(label)}</text>')
            x += w_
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
           f'<text x="{ox}" y="44" font-size="11.5" fill="{FAINT}" letter-spacing="0.6" style="{MONO}">last 12 months</text>',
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
        body = it.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or ""
        words = len(re.sub(r"<[^>]+>", " ", body).split())
        posts.append({"title": it.findtext("title"), "link": it.findtext("link"), "date": t.date().isoformat(),
                      "sub": (it.findtext("description") or "").strip(), "minutes": max(1, round(words / 230)) if words else None})
    return posts[:6]


def writing_svg(posts):
    """The writing beside a cafe drawn as a blueprint: the posts in a schedule on
    the left, the counter, its shelf and the window seat on the right."""
    import cafe
    n = min(len(posts), 6)
    W, H = cafe.W, cafe.H
    slug = re.sub(r"[^a-z0-9]+", "-", posts[0]["title"].lower()).strip("-")
    art = os.path.join(ROOT, "scripts", "paintings", slug + ".png")
    painting = None
    if os.path.exists(art):
        from PIL import Image
        with Image.open(art) as im:
            aspect = im.width / im.height
        painting = (base64.b64encode(open(art, "rb").read()).decode(), aspect)
    drawing, steam = cafe.scene(n, painting)
    out = [paper(W, H), drawing]
    for sx, sy in steam:                        # steam off the cups, drawn as dashes
        for k, dx in enumerate((-3, 3)):
            out.append(f'<path d="M{sx + dx:.1f} {sy:.1f}c-5 -8 5 -13 0 -21s5 -13 0 -21" stroke="{DECK_INK}" stroke-opacity="0.55" stroke-width="0.6" stroke-linecap="round" stroke-dasharray="3 4" fill="none">'
                       '</path>')
    # the latest essay, given room; the earlier ones listed under it
    def wrap(text, n):
        lines, cur = [], ""
        for w in text.split():
            if len(cur) + len(w) + 1 > n and cur:
                lines.append(cur)
                cur = w
            else:
                cur = (cur + " " + w).strip()
        return lines + [cur] if cur else lines
    def meta(p):
        d = dt.date.fromisoformat(p["date"]).strftime("%b %d %Y").lower()
        return d + (f'  ·  {p["minutes"]} min read' if p.get("minutes") else "")
    # the essay in a top-spiral notebook, written on its ruled lines
    SX, SY, SW = 40, 46, 440
    RULE = 26
    rows = 12
    SH = 20 + RULE * rows
    poly = lambda pts: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
    rect = lambda x0, y0, x1, y1: poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    ink = f'stroke="{DECK_INK}" stroke-linejoin="round"'
    face = cafe.FACE
    # the back cover, a board a little larger than the pages, then the pages' edges under the top one
    out.append(f'<path d="{rect(SX - 4, SY + 6, SX + SW + 5, SY + SH + 9)}" fill="{face}" {ink} stroke-width="1"/>')
    out.append(f'<path d="{rect(SX - 4, SY + 6, SX + SW + 5, SY + SH + 9)}" fill="url(#hc)"/>')
    for d_ in (6, 4, 2):
        out.append(f'<path d="{rect(SX + d_ * 0.3, SY, SX + SW + d_ * 0.5, SY + SH + d_)}" fill="{face}" {ink} stroke-width="0.5"/>')
    out.append(f'<path d="{rect(SX, SY, SX + SW, SY + SH)}" fill="{face}" {ink} stroke-width="1.1"/>')
    # its ruling and the margin
    for i in range(1, rows + 1):
        yy = SY + 14 + RULE * i
        out.append(f'<path d="M{SX + 8} {yy}H{SX + SW - 8}" stroke="{DECK_INK}" stroke-width="0.4" stroke-opacity="0.35"/>')
    out.append(f'<path d="M{SX + 26} {SY + 22}V{SY + SH - 4}M{SX + 29} {SY + 22}V{SY + SH - 4}" stroke="{DECK_INK}" stroke-width="0.4" stroke-opacity="0.45"/>')
    # the punched holes and the wire coiled through them
    for k_ in range(int((SW - 24) / 14) + 1):
        hx = SX + 14 + k_ * 14
        out.append(f'<rect x="{hx - 2.2:.1f}" y="{SY + 6}" width="4.4" height="6" rx="2" fill="#e6e6e6" stroke="{DECK_INK}" stroke-width="0.5"/>')
        out.append(f'<path d="M{hx - 1.6:.1f} {SY + 10}C{hx - 4:.1f} {SY - 12} {hx + 6:.1f} {SY - 12} {hx + 3.6:.1f} {SY + 3}" fill="none" {ink} stroke-width="0.9"/>')
    # what's written on it, each line on a rule
    base = lambda i: SY + 14 + RULE * i - 5
    u0, u1 = SX + 40, SX + SW - 18
    first = posts[0]
    t_ = first["title"]
    if len(t_) <= 30:
        title = [t_]
    else:
        words_ = t_.split()
        best = min(range(1, len(words_)), key=lambda i: abs(len(" ".join(words_[:i])) - len(" ".join(words_[i:]))))
        title = [" ".join(words_[:best]), " ".join(words_[best:])]
    sub = wrap(first.get("sub", ""), 48)[:2]
    out.append(f'<text x="{u0}" y="{base(1)}" font-size="10.5" font-weight="600" letter-spacing="2" fill="{DECK_INK}" style="{MONO}">WRITING</text>')
    out.append(f'<text x="{u1}" y="{base(1)}" text-anchor="end" font-size="11.5" fill="#3a3a3a">itsadarsh.substack.com</text>')
    out.append(f'<text x="{u0}" y="{base(2)}" font-size="10" letter-spacing="0.4" fill="{FAINT}" style="{MONO}">latest  ·  {esc(meta(first))}</text>')
    r = 3
    for ln in title:
        out.append(f'<text x="{u0}" y="{base(r)}" font-size="23" letter-spacing="-0.3" fill="{DECK_INK}">{esc(ln)}</text>')
        r += 1
    for ln in sub:
        out.append(f'<text x="{u0}" y="{base(r)}" font-size="13" fill="#555">{esc(ln)}</text>')
        r += 1
    out.append(f'<text x="{u0}" y="{base(r)}" font-size="10.5" font-weight="600" fill="{DECK_INK}" style="{MONO}">read &#8599;</text>')
    r += 2
    out.append(f'<text x="{u0}" y="{base(r)}" font-size="8.5" letter-spacing="1.6" fill="{FAINT}" style="{MONO}">PINNED</text>')
    r += 1
    out.append(f'<text x="{u0}" y="{base(r)}" font-size="16" fill="{DECK_INK}">Core Values</text>')
    out.append(f'<text x="{u1}" y="{base(r)}" text-anchor="end" font-size="10" fill="{DECK_INK}" fill-opacity="0.7" style="{MONO}">adarshthoduvakkal.com &#8599;</text>')
    r += 1
    out.append(f'<text x="{u0}" y="{base(r)}" font-size="12" fill="#555">some stuff I&#8217;ve picked up over the years that I hold on to</text>')
    # a fountain pen, uncapped, lying across the notebook's corner
    cx, cy, ang, L = 482, 392, math.radians(-26), 164
    ca, sa = math.cos(ang), math.sin(ang)
    P2 = lambda t, w: (cx + (t - L / 2) * ca - w * sa, cy + (t - L / 2) * sa + w * ca)
    f2 = lambda t, w: "{:.1f} {:.1f}".format(*P2(t, w))
    def shape(d_, sw=1.0, fill=None):
        out.append(f'<path d="{d_}" fill="{fill or face}" {ink} stroke-width="{sw}" stroke-linecap="round"/>')
    # the grip section, narrowing to the nib, a ring where it meets
    shape(f"M{f2(104, -5.6)}C{f2(112, -5.4)} {f2(118, -4.6)} {f2(126, -4.6)}L{f2(126, 4.6)}C{f2(118, 4.6)} {f2(112, 5.4)} {f2(104, 5.6)}Z", 1.0)
    grip = f"M{f2(104, -5.6)}C{f2(112, -5.4)} {f2(118, -4.6)} {f2(126, -4.6)}L{f2(126, 4.6)}C{f2(118, 4.6)} {f2(112, 5.4)} {f2(104, 5.6)}Z"
    out.append(f'<path d="{grip}" fill="url(#hd)"/>')
    # the nib: shoulders, a long taper to the tip
    shape(f"M{f2(124, -4.2)}C{f2(130, -6.6)} {f2(140, -6.4)} {f2(148, -4.0)}L{f2(L, -0.3)}L{f2(L, 0.3)}L{f2(148, 4.0)}C{f2(140, 6.4)} {f2(130, 6.6)} {f2(124, 4.2)}Z", 1.0)
    shape(f"M{f2(129, -4.4)}C{f2(134, -5.2)} {f2(139, -4.8)} {f2(142, -3.4)}M{f2(129, 4.4)}C{f2(134, 5.2)} {f2(139, 4.8)} {f2(142, 3.4)}", 0.45, "none")
    h_ = P2(144, 0)
    out.append(f'<circle cx="{h_[0]:.1f}" cy="{h_[1]:.1f}" r="1.4" fill="{face}" stroke="{DECK_INK}" stroke-width="0.6"/>')
    shape(f"M{f2(145.5, 0)}L{f2(L - 0.6, 0)}", 0.55, "none")
    # the barrel, its domed end and trim ring, a highlight along it
    shape(f"M{f2(10, -6.4)}L{f2(104, -6.0)}L{f2(104, 6.0)}L{f2(10, 6.4)}C{f2(-2, 6.4)} {f2(-2, -6.4)} {f2(10, -6.4)}Z", 1.15)
    shape(f"M{f2(96, -6.3)}L{f2(103, -6.2)}L{f2(103, 6.2)}L{f2(96, 6.3)}Z", 0.8)
    shape(f"M{f2(16, -3.4)}L{f2(90, -3.2)}", 0.5, "none")
    shape(f"M{f2(10, -6.4)}L{f2(10, 6.4)}", 0.45, "none")
    out.append(f'<text x="{SX}" y="{H - 16}" text-anchor="start" font-size="10" letter-spacing="0.6" fill="{FAINT}" style="{MONO}">fig. 2 · the cafe</text>')
    css = mono_css() + ".cl{font-family:M,ui-monospace,monospace;font-size:9.5px;font-weight:600;letter-spacing:.4px;fill:#0a0a0b}.dm{font-family:M,ui-monospace,monospace;font-size:10px;fill:#0a0a0b;fill-opacity:.75}"
    return svg_doc(W, H, "".join(out), css=css, title="writing: " + "; ".join(p["title"] for p in posts))


def books(posts):
    with open(os.path.join(A, "writing.svg"), "w") as f:
        f.write(writing_svg(posts))
    return ('<p><a href="https://adarshthoduvakkal.com/thoughts"><img src="assets/writing.svg" width="100%" alt="writing: '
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
