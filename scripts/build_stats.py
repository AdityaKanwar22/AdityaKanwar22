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
        "rect,g,text{transform-box:fill-box}"
    )
    doc.window(10, 10, W - 20, height - 20, window_title)
    return doc


def prompt(doc, y, command):
    doc.spans(36, y, [("aditya@github", GREEN, 700), (":", MUTED), ("~", AMBER), ("$ ", MUTED), (command, TEXT)], size=15)


def fmt_day(iso):
    d = date.fromisoformat(iso)
    return d.strftime("%d %b").lstrip("0")


def stats_svg(s):
    h = 420
    doc = frame(h, f"GitHub activity: {s['total']} contributions in the last year, current streak {s['current']} days, longest streak {s['longest']} days, {s['active']} active days.", "activity — last 12 months")
    prompt(doc, 76, "./activity --last 12m")
    tiles = [
        ("contributions", f"{s['total']:,}", "last 12 months", GREEN),
        ("current streak", f"{s['current']}", "days", TEXT),
        ("longest streak", f"{s['longest']}", "days", TEXT),
        ("active days", f"{s['active']}", f"of {len(s['days'])}", TEXT),
        ("best day", f"{s['best']}", fmt_day(s["best_day"]), TEXT),
        ("avg / active day", f"{s['avg']:.1f}", "contributions", TEXT),
    ]
    tw, th, gap = 140, 92, 12
    for i, (label, value, sub, color) in enumerate(tiles):
        x = 36 + (i % 3) * (tw + gap)
        y = 100 + (i // 3) * (th + gap)
        doc.raw(f'<g style="animation:up .4s ease-out {0.4 + i * 0.08:.2f}s both"><rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="10" fill="{PANEL_2}" stroke="{BORDER}"/>')
        doc.text(x + 14, y + 24, f"$ {label}", size=11, fill=MUTED)
        doc.text(x + 14, y + 60, value, size=28, fill=color, weight=700)
        doc.text(x + 14, y + 80, sub, size=10.5, fill=DIM)
        doc.raw("</g>")
    sx = 36
    sy = 100 + 2 * (th + gap) + 14
    doc.spans(sx, sy + 12, [("commits ", MUTED), (str(s["commits"]), TEXT, 700), ("  ·  PRs ", MUTED), (str(s["prs"]), TEXT, 700), ("  ·  issues ", MUTED), (str(s["issues"]), TEXT, 700)], size=12.5)
    doc.spans(sx, sy + 34, [("public repos ", MUTED), (str(s["repos"]), TEXT, 700), ("  ·  stars ", MUTED), (str(s["stars"]), TEXT, 700)], size=12.5)
    cx, cy, cw, ch = 520, 100, 384, 236
    doc.raw(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch + 40}" rx="10" fill="{BG}" stroke="{BORDER}"/>')
    doc.text(cx + 16, cy + 26, "$ contributions / month", size=11.5, fill=MUTED)
    months = s["months"]
    peak = max((c for _, c in months), default=0) or 1
    n = len(months)
    bw = (cw - 32) / max(n, 1)
    base = cy + ch + 4
    top_i = max(range(n), key=lambda i: months[i][1]) if n else -1
    for i, (key, c) in enumerate(months):
        hh = max(2, (ch - 70) * c / peak)
        x = cx + 16 + i * bw + 4
        color = GREEN if i == top_i else ("#1F8F52" if c else BORDER)
        doc.raw(f'<rect x="{x:.1f}" y="{base - hh:.1f}" width="{bw - 8:.1f}" height="{hh:.1f}" rx="3" fill="{color}" style="transform-origin:bottom;animation:grow .7s cubic-bezier(.2,.8,.2,1) {0.8 + i * 0.06:.2f}s both"/>')
        label = datetime.strptime(key, "%Y-%m").strftime("%b")[0]
        doc.text(x + (bw - 8) / 2, base + 18, label, size=10.5, fill=DIM, anchor="middle")
        if i == top_i and c:
            doc.text(x + (bw - 8) / 2, base - hh - 8, str(c), size=11, fill=GREEN, weight=700, anchor="middle", extra=f'style="animation:up .4s ease-out {1.6:.2f}s both"')
    doc.text(W - 36, h - 30, f"updated {s['updated']} · generated by a GitHub Action in this repo", size=10, fill=DIM, anchor="end")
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
        placeholder("activity — last 12 months", "GitHub activity card, waiting for its first update", 170).save("generated/stats.svg")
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
    stats_svg(summary).save("generated/stats.svg")
    grid_svg(summary).save("generated/contributions.svg")


if __name__ == "__main__":
    main()
