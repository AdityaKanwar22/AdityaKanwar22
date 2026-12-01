import argparse
import json
import os
import sys
import urllib.request
from collections import OrderedDict
from datetime import date, datetime, timedelta

from common import AMBER, ASSETS, BG, BORDER, DIM, GREEN, GREEN_DIM, MUTED, PANEL_2, TEXT, Doc, text_width

W = 940
OUT = ASSETS / "generated"
LEVELS = ["#161F27", "#0E4429", "#006D32", "#26A641", "#39D353"]
LANG_COLORS = [GREEN, AMBER, "#7AA2F7", "#FF8A65", "#C792EA", "#4FD6BE", MUTED]

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def summarize(user, today=None):
    cc = user["contributionsCollection"]
    days = [(date.fromisoformat(d["date"]), d["contributionCount"]) for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    today = today or days[-1][0]
    counts = [c for _, c in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    tail = list(days)
    if tail and tail[-1][1] == 0 and tail[-1][0] >= today:
        tail = tail[:-1]
    for _, c in reversed(tail):
        if not c:
            break
        current += 1
    best_day, best = max(days, key=lambda x: x[1])
    active = sum(1 for c in counts if c)
    months = OrderedDict()
    for d, c in days:
        key = (d.year, d.month)
        months[key] = months.get(key, 0) + c
    month_list = list(months.items())[-12:]
    langs = {}
    stars = 0
    for repo in user["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for edge in repo["languages"]["edges"]:
            langs[edge["node"]["name"]] = langs.get(edge["node"]["name"], 0) + edge["size"]
    total_size = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda x: -x[1])
    shown = [(n, s / total_size) for n, s in top[:6]]
    rest = 1 - sum(p for _, p in shown)
    if rest > 0.005:
        shown.append(("Other", rest))
    return {
        "days": [(d.isoformat(), c) for d, c in days],
        "total": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"],
        "prs": cc["totalPullRequestContributions"],
        "issues": cc["totalIssueContributions"],
        "private": cc["restrictedContributionsCount"],
        "current": current,
        "longest": longest,
        "active": active,
        "best": best,
        "best_day": best_day.isoformat(),
        "avg": (sum(counts) / active) if active else 0,
        "months": [(f"{y}-{m:02d}", c) for (y, m), c in month_list],
        "langs": shown,
        "repos": user["repositories"]["totalCount"],
        "followers": user.get("followers", {}).get("totalCount", 0),
        "lang_count": len(langs),
        "stars": stars,
        "updated": datetime.utcnow().strftime("%d %b %Y"),
    }


def frame(height, title, window_title):
    doc = Doc(W, height, title)
    doc.css.append(
        "@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
        "@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
        "@keyframes drop{0%{opacity:0;transform:translateY(-46px)}70%{opacity:1;transform:translateY(2px)}100%{opacity:1;transform:none}}"
        "@keyframes bar{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
        "@keyframes pulse{0%,100%{opacity:.35}50%{opacity:1}}"
        "rect,g,text{transform-box:fill-box}"
    )
    doc.window(10, 10, W - 20, height - 20, window_title)
    return doc


def prompt(doc, y, command):
    doc.spans(36, y, [("aditya@github", GREEN, 700), (":", MUTED), ("~", AMBER), ("$ ", MUTED), (command, TEXT)], size=15)


def fmt_day(iso):
    d = date.fromisoformat(iso)
    return d.strftime("%d %b").lstrip("0")


def shade(color, f):
    c = color.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    if f >= 1:
        r, g, b = (int(v + (255 - v) * (f - 1)) for v in (r, g, b))
    else:
        r, g, b = (int(v * f) for v in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def bar3d(doc, x, base, w, h, d, color, delay):
    dy = d * 0.6
    doc.raw(
        f'<g style="transform-origin:bottom;animation:grow .9s cubic-bezier(.2,.8,.2,1) {delay:.2f}s both">'
        f'<path d="M{x + w} {base - h}L{x + w + d} {base - h - dy}V{base - dy}L{x + w} {base}Z" fill="{shade(color, 0.55)}"/>'
        f'<path d="M{x} {base - h}L{x + d} {base - h - dy}H{x + w + d}L{x + w} {base - h}Z" fill="{shade(color, 1.35)}"/>'
        f'<rect x="{x}" y="{base - h}" width="{w}" height="{h}" fill="url(#bf{color[1:]})"/>'
        "</g>"
    )
    doc.defs.append(
        f'<linearGradient id="bf{color[1:]}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{shade(color, 1.1)}"/><stop offset="1" stop-color="{shade(color, 0.75)}"/></linearGradient>'
    )


def donut(doc, cx, cy, r, langs):
    import math
    circ = 2 * math.pi * r
    layers = []
    for depth in range(14, -1, -1):
        f = 0.45 if depth else 1.0
        segs = []
        start = 0.0
        for i, (name, pct) in enumerate(langs):
            seg = circ * pct
            color = LANG_COLORS[i % len(LANG_COLORS)]
            segs.append(
                f'<circle r="{r}" fill="none" stroke="{shade(color, f)}" stroke-width="30" '
                f'stroke-dasharray="{max(seg - 1.5, 0.1):.2f} {circ:.2f}" stroke-dashoffset="{-start:.2f}"/>'
            )
            start += seg
        layers.append(
            f'<g style="transform-box:view-box;transform-origin:0 0" transform="translate({cx} {cy + depth}) scale(1 .55)"><g style="transform-box:view-box;transform-origin:0 0">'
            + "".join(segs)
            + '<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="24s" repeatCount="indefinite"/>'
            + "</g></g>"
        )
    doc.raw(f'<g style="animation:up .6s ease-out 1s both">{"".join(layers)}</g>')


def dashboard_svg(s):
    h = 470
    doc = frame(h, f"GitHub stats dashboard: {s['commits']} commits, {s['prs']} pull requests, {s['repos']} public repositories, {s['stars']} stars; most used languages " + ", ".join(f"{n} {p * 100:.0f}%" for n, p in s["langs"][:4]) + f"; {s['total']} contributions in the last year, current streak {s['current']} days, longest streak {s['longest']} days.", "github --stats")
    doc.raw(f'<rect x="30" y="62" width="470" height="276" rx="12" fill="{BG}" stroke="{BORDER}"/>')
    doc.text(50, 90, "Aditya's GitHub stats", size=15, kind="sans", weight=600, fill="#FFFFFF")
    items = [("Commits", s["commits"], AMBER), ("PRs", s["prs"], "#FF8A65"), ("Repos", s["repos"], GREEN), ("Issues", s["issues"], "#C792EA"), ("Stars", s["stars"], "#7AA2F7"), ("Followers", s.get("followers", 0), "#4FD6BE")]
    import math
    top = max(math.log10(v + 1) for _, v, _ in items) or 1
    base = 296
    for i, (label, v, color) in enumerate(items):
        x = 62 + i * 72
        hgt = max(6, 160 * math.log10(v + 1) / top)
        bar3d(doc, x, base, 34, hgt, 14, color, 0.5 + i * 0.12)
        doc.text(x + 24, base - hgt - 18, f"{v:,}", size=13, fill="#FFFFFF", weight=700, anchor="middle", extra=f'style="animation:up .4s ease-out {1.2 + i * 0.12:.2f}s both"')
        doc.text(x + 20, base + 22, label, size=11, kind="sans", fill=MUTED, anchor="middle")
    doc.text(480, 90, "log scale", size=10, fill=DIM, anchor="end")
    doc.raw(f'<rect x="516" y="62" width="394" height="276" rx="12" fill="{BG}" stroke="{BORDER}"/>')
    doc.text(536, 90, "Most used languages", size=15, kind="sans", weight=600, fill="#FFFFFF")
    langs = s["langs"]
    donut(doc, 636, 196, 72, langs)
    doc.text(636, 200, f"{s.get('lang_count', len(langs))} langs", size=13, fill="#FFFFFF", weight=700, anchor="middle")
    for i, (name, pct) in enumerate(langs):
        y = 130 + i * 24
        color = LANG_COLORS[i % len(LANG_COLORS)]
        doc.raw(f'<g style="animation:up .35s ease-out {1.2 + i * 0.08:.2f}s both"><rect x="752" y="{y - 9}" width="10" height="10" rx="2" fill="{color}"/>')
        doc.text(770, y, name, size=12, kind="sans", fill=TEXT)
        doc.text(890, y, f"{pct * 100:.1f}%", size=11.5, fill=MUTED, anchor="end")
        doc.raw("</g>")
    row = [
        (f"{s['total']:,}", "Total contributions", "last 12 months", TEXT),
        (str(s["current"]), "Current streak", "days", AMBER),
        (str(s["longest"]), "Longest streak", "days", TEXT),
    ]
    bw = (W - 60 - 2 * 14) / 3
    for i, (val, label, sub, color) in enumerate(row):
        x = 30 + i * (bw + 14)
        y = 354
        doc.raw(f'<g style="animation:up .45s ease-out {1.6 + i * 0.12:.2f}s both"><rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="90" rx="12" fill="{BG}" stroke="{BORDER}"/>')
        cx = x + bw / 2
        if i == 1:
            doc.raw(f'<circle cx="{cx:.1f}" cy="{y + 34}" r="24" fill="none" stroke="#3A2A10" stroke-width="4"/>')
            doc.raw(f'<circle cx="{cx:.1f}" cy="{y + 34}" r="24" fill="none" stroke="{AMBER}" stroke-width="4" stroke-linecap="round" stroke-dasharray="151" stroke-dashoffset="151" transform="rotate(-90 {cx:.1f} {y + 34})" style="animation:ring 1.4s ease-out 2s forwards"/>')
            doc.raw(f'<path d="M{cx:.1f} {y + 6}c4 6 10 9 7 16 -2-4-5-5-5-5 0 4-4 6-4 6s-1-6 2-17z" fill="{AMBER}" style="animation:flick 1.2s ease-in-out infinite;transform-origin:center"/>')
            doc.text(cx, y + 41, val, size=20, fill=color, weight=700, anchor="middle")
        else:
            doc.text(cx, y + 42, val, size=26, fill=color, weight=700, anchor="middle")
        doc.text(cx, y + 68, label, size=12, kind="sans", weight=600, fill=AMBER if i == 1 else TEXT, anchor="middle")
        doc.text(cx, y + 83, sub, size=10, fill=DIM, anchor="middle")
        doc.raw("</g>")
    doc.css.append("@keyframes ring{to{stroke-dashoffset:" + str(int(151 * (1 - min(1, s['current'] / max(s['longest'], 1))))) + "}}@keyframes flick{0%,100%{transform:scale(1)}50%{transform:scale(1.12,.92)}}")
    return doc


def activity_svg(s):
    import math
    days = s["days"]
    weeks = []
    for i in range(0, len(days), 7):
        chunk = days[i:i + 7]
        weeks.append((chunk[0][0], sum(c for _, c in chunk)))
    h = 360
    doc = frame(h, "Contribution activity over the last year as a 3D mountain chart, one point per week. Peak week: " + (f"{max(weeks, key=lambda w: w[1])[1]} contributions in the week of {fmt_day(max(weeks, key=lambda w: w[1])[0])}." if weeks else ""), "contribution-activity")
    x0, x1, base, top = 60, 880, 290, 120
    peak = max((c for _, c in weeks), default=0) or 1
    n = len(weeks)

    def pt(i, c, ox=0, oy=0):
        x = x0 + (x1 - x0) * i / max(n - 1, 1) + ox
        y = base - (base - top) * math.sqrt(c / peak) + oy
        return x, y

    for k in range(6):
        y = base - k * 28
        doc.raw(f'<path d="M{x0 - 20 + k * 6} {y}H{x1 + 24 + k * 6}" stroke="{BORDER}" stroke-width=".7" opacity="{0.9 - k * 0.12:.2f}"/>')
    for i in range(0, n, 4):
        x, _ = pt(i, 0)
        doc.raw(f'<path d="M{x} {base}l24 -140" stroke="{BORDER}" stroke-width=".6" opacity=".45"/>')
    doc.defs.append(
        f'<linearGradient id="mt" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AMBER}"/><stop offset="1" stop-color="{AMBER}" stop-opacity=".05"/></linearGradient>'
        f'<linearGradient id="mtb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#B8650A"/><stop offset="1" stop-color="#B8650A" stop-opacity="0"/></linearGradient>'
        f'<clipPath id="rev"><rect x="0" y="0" width="{W}" height="{h}" style="transform-origin:left;animation:bar 2.4s cubic-bezier(.3,.7,.3,1) .5s both"/></clipPath>'
    )
    back = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, c, 22, -16) for i, (_, c) in enumerate(weeks)))
    front = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, c) for i, (_, c) in enumerate(weeks)))
    doc.raw('<g clip-path="url(#rev)">')
    doc.raw(f'<polygon points="{x0 + 22},{base - 16} {back} {x1 + 22},{base - 16}" fill="url(#mtb)" opacity=".55"/>')
    doc.raw(f'<polygon points="{x0},{base} {front} {x1},{base}" fill="url(#mt)"/>')
    doc.raw(f'<polyline points="{front}" fill="none" stroke="#FFD18A" stroke-width="2" stroke-linejoin="round"/>')
    doc.raw("</g>")
    seen = set()
    for i, (iso, _) in enumerate(weeks):
        d = date.fromisoformat(iso)
        key = (d.year, d.month)
        if key in seen or d.day > 7:
            continue
        seen.add(key)
        x, _ = pt(i, 0)
        doc.text(x, base + 22, d.strftime("%b"), size=10.5, fill=DIM, anchor="middle")
    top_weeks = sorted(range(n), key=lambda i: -weeks[i][1])[:2]
    for rank, i in enumerate(top_weeks):
        c = weeks[i][1]
        if not c:
            continue
        x, y = pt(i, c)
        label = f"{c} · wk of {fmt_day(weeks[i][0])}"
        tw = text_width(label, 11, "mono") + 18
        lx = min(max(x - tw / 2, 40), W - 40 - tw)
        doc.raw(f'<g style="animation:up .4s ease-out {2.9 + rank * 0.2:.2f}s both"><circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="#FFFFFF" stroke="{AMBER}" stroke-width="2"/>')
        doc.raw(f'<rect x="{lx:.1f}" y="{y - 38:.1f}" width="{tw:.1f}" height="24" rx="6" fill="{PANEL_2}" stroke="{AMBER if rank == 0 else BORDER}"/>')
        doc.text(lx + 9, y - 21, label, size=11, fill=TEXT)
        doc.raw("</g>")
    doc.text(36, 76, "Contribution activity", size=15, kind="sans", weight=600, fill="#FFFFFF")
    doc.text(W - 36, 76, "weekly · √ scale", size=10.5, fill=DIM, anchor="end")
    return doc


TIERS = [("BRONZE", "#CD7F32"), ("SILVER", "#C0C7D0"), ("GOLD", "#FFC94D"), ("PLATINUM", "#9FE7FF")]


def tier(value, cuts):
    level = sum(value >= c for c in cuts)
    return level - 1


def trophy(doc, x, y, color, delay):
    doc.raw(
        f'<g style="animation:up .5s ease-out {delay:.2f}s both">'
        f'<ellipse cx="{x}" cy="{y + 78}" rx="34" ry="7" fill="#000" opacity=".35"/>'
        f'<path d="M{x - 34} {y - 14}L{x - 14} {y + 70}H{x + 14}L{x + 34} {y - 14}Z" fill="{color}" opacity=".07"/>'
        f'<path d="M{x - 22} {y}h44v10c0 16-10 26-22 26s-22-10-22-26z" fill="url(#tg{color[1:]})"/>'
        f'<path d="M{x - 22} {y + 6}h-8c0 10 6 16 12 16M{x + 22} {y + 6}h8c0 10-6 16-12 16" fill="none" stroke="{color}" stroke-width="3"/>'
        f'<rect x="{x - 4}" y="{y + 36}" width="8" height="14" fill="{shade(color, 0.7)}"/>'
        f'<rect x="{x - 16}" y="{y + 50}" width="32" height="10" rx="2" fill="{shade(color, 0.6)}"/>'
        f'<rect x="{x - 20}" y="{y + 60}" width="40" height="8" rx="2" fill="{shade(color, 0.45)}"/>'
        f'<path d="M{x - 14} {y + 4}q2 18 10 24" stroke="#FFFFFF" stroke-opacity=".5" stroke-width="2.5" fill="none" stroke-linecap="round"/>'
        "</g>"
    )
    doc.defs.append(
        f'<linearGradient id="tg{color[1:]}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{shade(color, 1.4)}"/>'
        f'<stop offset=".6" stop-color="{color}"/><stop offset="1" stop-color="{shade(color, 0.6)}"/></linearGradient>'
    )


def trophies_svg(s):
    items = [
        ("Commits", s["commits"], [10, 100, 500, 1000]),
        ("Repositories", s["repos"], [1, 5, 10, 25]),
        ("Pull requests", s["prs"], [1, 10, 50, 100]),
        ("Active days", s["active"], [7, 30, 100, 200]),
        ("Longest streak", s["longest"], [3, 7, 30, 100]),
        ("Languages", s.get("lang_count", len(s["langs"])), [2, 4, 8, 12]),
    ]
    items = [it for it in items if tier(it[1], it[2]) >= 0]
    h = 262
    doc = frame(h, "Trophy cabinet: " + ", ".join(f"{n} {v} ({TIERS[tier(v, c)][0].lower()})" for n, v, c in items) + ".", "trophy-cabinet")
    doc.text(36, 76, "Trophy cabinet", size=15, kind="sans", weight=600, fill="#FFFFFF")
    doc.text(W - 36, 76, "tiers from real counts", size=10.5, fill=DIM, anchor="end")
    gap = (W - 72) / max(len(items), 1)
    for i, (label, value, cuts) in enumerate(items):
        name, color = TIERS[tier(value, cuts)]
        x = 36 + gap * (i + 0.5)
        trophy(doc, x, 116, color, 0.5 + i * 0.15)
        doc.text(x, 214, label, size=12, kind="sans", weight=600, fill=TEXT, anchor="middle", extra=f'style="animation:up .4s ease-out {0.7 + i * 0.15:.2f}s both"')
        doc.spans(x - text_width(f"{value:,} · {name}", 10.5, "mono") / 2, 232, [(f"{value:,}", "#FFFFFF", 700), (f" · {name}", color, 700)], size=10.5, extra=f'style="animation:up .4s ease-out {0.8 + i * 0.15:.2f}s both"')
    return doc


def grid_svg(s):
    days = s["days"]
    first = date.fromisoformat(days[0][0])
    offset = (first.weekday() + 1) % 7
    cell, gap = 13, 3
    weeks = (len(days) + offset + 6) // 7
    gw = weeks * (cell + gap)
    h = 92 + 7 * (cell + gap) + 120
    doc = frame(h, f"Contribution calendar for the last year with {s['total']} contributions, and most-used languages: " + ", ".join(f"{n} {p * 100:.0f}%" for n, p in s["langs"]) + ".", "contributions.sh")
    prompt(doc, 76, "./contributions.sh --drop")
    gx = (W - gw) / 2 + 10
    gy = 104
    nonzero = sorted(c for _, c in days if c)
    cuts = [nonzero[int(len(nonzero) * f)] for f in (0.25, 0.5, 0.75)] if nonzero else []
    month_seen = set()
    for i, (iso, c) in enumerate(days):
        k = i + offset
        wk, dow = divmod(k, 7)
        d = date.fromisoformat(iso)
        if d.day <= 7 and dow == 0 and (d.year, d.month) not in month_seen:
            month_seen.add((d.year, d.month))
            doc.text(gx + wk * (cell + gap), gy - 8, d.strftime("%b"), size=10, fill=DIM)
        lvl = 0 if c == 0 else 1 + sum(c > q for q in cuts)
        delay = 0.5 + wk * 0.045 + (6 - dow) * 0.015
        doc.raw(f'<rect x="{gx + wk * (cell + gap)}" y="{gy + dow * (cell + gap)}" width="{cell}" height="{cell}" rx="3" fill="{LEVELS[lvl]}" style="animation:drop .5s cubic-bezier(.3,1.4,.5,1) {delay:.2f}s both"/>')
    ly = gy + 7 * (cell + gap) + 18
    doc.text(gx, ly, f"{s['total']:,} contributions in the last year", size=11.5, fill=MUTED)
    lx = gx + gw - 5 * (cell + gap) - 40
    doc.text(lx - 8, ly, "less", size=10, fill=DIM, anchor="end")
    for i, c in enumerate(LEVELS):
        doc.raw(f'<rect x="{lx + i * (cell + gap)}" y="{ly - 11}" width="{cell}" height="{cell}" rx="3" fill="{c}"/>')
    doc.text(lx + 5 * (cell + gap) + 4, ly, "more", size=10, fill=DIM)
    by = ly + 30
    doc.text(36, by, "$ languages --by-size", size=11.5, fill=MUTED)
    bx, bwid = 36, W - 72
    x = bx
    for i, (name, pct) in enumerate(s["langs"]):
        w = bwid * pct
        doc.raw(f'<rect x="{x:.1f}" y="{by + 12}" width="{max(w - 2, 1):.1f}" height="10" rx="3" fill="{LANG_COLORS[i % len(LANG_COLORS)]}" style="transform-origin:left;animation:bar .8s ease-out {2.6 + i * 0.1:.2f}s both"/>')
        x += w
    lx, ry = bx, by + 46
    for i, (name, pct) in enumerate(s["langs"]):
        label = f"{name} {pct * 100:.1f}%"
        step = text_width(label, 11.5, "mono") + 36
        if lx + step > W - 36:
            lx, ry = bx, ry + 22
        doc.raw(f'<circle cx="{lx + 5}" cy="{ry - 4}" r="4.5" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>')
        doc.text(lx + 16, ry, label, size=11.5, fill=TEXT)
        lx += step
    return doc


def placeholder(name, title, height):
    doc = frame(height, title, name)
    prompt(doc, 76, "./sync-stats")
    doc.spans(36, 112, [("[ .. ] ", AMBER, 700), ("waiting for the first run of the profile-stats workflow", MUTED)], size=13)
    doc.text(36, 136, "this card fills in automatically once GitHub Actions runs", size=12, fill=DIM)
    return doc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--placeholder", action="store_true")
    parser.add_argument("--sample", help="render from a saved JSON summary instead of the API")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.placeholder:
        placeholder("github --stats", "GitHub stats card, waiting for its first update", 170).save("generated/dashboard.svg")
        placeholder("contribution-activity", "Contribution activity card, waiting for its first update", 170).save("generated/activity.svg")
        placeholder("trophy-cabinet", "Trophy cabinet, waiting for its first update", 170).save("generated/trophies.svg")
        placeholder("contributions.sh", "Contribution calendar card, waiting for its first update", 170).save("generated/contributions.svg")
        return
    if args.sample:
        summary = json.loads(open(args.sample).read())
    else:
        token = os.environ.get("GH_TOKEN")
        login = os.environ.get("GH_LOGIN", "AdityaKanwar22")
        if not token:
            sys.exit("GH_TOKEN is not set")
        try:
            summary = summarize(fetch(login, token))
        except Exception as exc:
            print(f"stats fetch failed, keeping the previous cards: {exc}")
            return
        (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    dashboard_svg(summary).save("generated/dashboard.svg")
    activity_svg(summary).save("generated/activity.svg")
    grid_svg(summary).save("generated/contributions.svg")
    trophies_svg(summary).save("generated/trophies.svg")


if __name__ == "__main__":
    main()
