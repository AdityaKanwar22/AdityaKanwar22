import base64
import json
from pathlib import Path

from common import (
    AMBER, ASSETS, BG, BORDER, DIM, GREEN, GREEN_DIM, MUTED, PANEL, PANEL_2, TEXT,
    Doc, esc, text_width, wrap,
)

W = 940
ICONS = json.loads((Path(__file__).resolve().parent / "icons.json").read_text())


def fade(delay, dur=0.45):
    return f'style="animation:up {dur}s ease-out {delay:.2f}s both"'


BASE_CSS = (
    "@keyframes up{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}"
    "@keyframes in{from{opacity:0}to{opacity:1}}"
    "@keyframes blink{50%{opacity:0}}"
    "@keyframes type{from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}"
    "@keyframes dash{to{stroke-dashoffset:-24}}"
    "@keyframes pulse{0%,100%{opacity:.25}50%{opacity:1}}"
    "text,g,rect,path,circle{transform-box:fill-box}"
)


def new(height, title, window_title, width=W):
    doc = Doc(width, height, title)
    doc.css.append(BASE_CSS)
    doc.window(10, 10, width - 20, height - 20, window_title)
    return doc


def prompt(doc, x, y, command, delay=0.2, size=15, chars=None):
    runs = [("aditya@github", GREEN, 700), (":", MUTED), ("~", AMBER), ("$ ", MUTED), (command, TEXT)]
    n = chars or len("aditya@github:~$ " + command)
    doc.spans(x, y, runs, size=size, extra=f'style="animation:type {0.04 * n:.2f}s steps({n}) {delay:.2f}s both"')


def icon(doc, key, x, y, size, fill):
    data = ICONS[key]
    scale = size / 24
    doc.raw(f'<path transform="translate({x} {y}) scale({scale:.4f})" d="{data["path"]}" fill="{fill}"/>')


def monogram(doc, label, x, y, size, fill):
    doc.text(x + size / 2, y + size * 0.68, label, size=size * 0.5, fill=fill, kind="mono", weight=700, anchor="middle")


def hero():
    h = 330
    doc = new(h, "Aditya Kanwar — MarTech and full-stack developer. Animated terminal introduction.", "~/AdityaKanwar22 — zsh")
    doc.defs.append(
        '<linearGradient id="name" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{TEXT}"/><stop offset=".45" stop-color="#FFFFFF"/>'
        f'<stop offset=".5" stop-color="{GREEN}"/><stop offset=".55" stop-color="#FFFFFF"/>'
        f'<stop offset="1" stop-color="{TEXT}"/>'
        '<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0;1 0" keyTimes="0;.45;1" dur="7s" begin="2.2s" repeatCount="indefinite"/>'
        "</linearGradient>"
        '<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<path d="M24 0H0V24" fill="none" stroke="{BORDER}" stroke-width=".6"/></pattern>'
        '<radialGradient id="glow" cx=".78" cy=".55" r=".5">'
        f'<stop offset="0" stop-color="{GREEN}" stop-opacity=".10"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>'
    )
    doc.raw(f'<rect x="11" y="49" width="{W - 22}" height="{h - 60}" fill="url(#grid)" opacity=".55"/>')
    doc.raw(f'<rect x="11" y="49" width="{W - 22}" height="{h - 60}" fill="url(#glow)"/>')
    prompt(doc, 36, 80, "./hello --from aditya")
    boot = [
        ("profile loaded", ""),
        ("projects mounted", "ventrio · shopsphere · algotracker"),
        ("stats pipeline online", "refreshes daily"),
    ]
    for i, (a, b) in enumerate(boot):
        runs = [("[ ", DIM), ("ok", GREEN, 700), (" ] ", DIM), (a, MUTED)]
        if b:
            runs.append(("  " + b, DIM))
        doc.spans(36, 110 + i * 21, runs, size=13, extra=f'style="animation:in .2s linear {1.25 + i * 0.22:.2f}s both"')
    doc.text(34, 228, "Aditya Kanwar", size=60, kind="sans", weight=700, fill="url(#name)", extra=fade(2.0, 0.7))
    phrases = [
        "Growth Marketing Intern @ Pazcare",
        "Full-stack: MERN · Spring Boot · FastAPI",
        "Automating MarTech with Claude + MCP",
        "Building Ventrio: startup diligence on evidence",
    ]
    slot = 3.6
    cycle = slot * len(phrases)
    p = slot / cycle * 100
    doc.css.append(
        "@keyframes rot{"
        "0%{clip-path:inset(0 100% 0 0);animation-timing-function:steps(34)}"
        f"{p * 0.32:.2f}%{{clip-path:inset(0 0 0 0)}}"
        f"{p * 0.86:.2f}%{{clip-path:inset(0 0 0 0);animation-timing-function:steps(1)}}"
        f"{p:.2f}%{{clip-path:inset(0 100% 0 0)}}"
        "100%{clip-path:inset(0 100% 0 0)}}"
    )
    doc.text(36, 270, ">", size=18, fill=GREEN, weight=700, extra=fade(2.4))
    for i, phrase in enumerate(phrases):
        doc.text(58, 270, phrase, size=18, fill=TEXT, extra=f'style="animation:rot {cycle}s {2.6 + i * slot:.2f}s infinite both"')
    doc.css.append("@keyframes gp{0%,100%{opacity:1}50%{opacity:.6}}")
    cols, rows, cell, gap = 14, 7, 15, 4
    gx = W - 36 - cols * (cell + gap)
    gy = 104
    levels = ["#0F1E17", "#0E4429", "#006D32", "#26A641", "#39D353"]
    pattern = [
        "..##..#...#...",
        ".#..#.#..#....",
        ".#..#.#.#.....",
        ".####.##......",
        ".#..#.#.#.....",
        ".#..#.#..#....",
        ".#..#.#...#...",
    ]
    for r in range(rows):
        for c in range(cols):
            on = pattern[r][c] == "#"
            seed = (r * 31 + c * 17) % 7
            fill = levels[4] if on else ("#121B16" if seed % 3 else "#0E2A1B")
            delay = 1.5 + c * 0.06 + r * 0.02
            pulse = f";animation:up .4s ease-out {delay:.2f}s both" if not on else f";animation:up .4s ease-out {delay:.2f}s both,gp 3s ease-in-out {3 + c * 0.1:.2f}s infinite"
            doc.raw(f'<rect x="{gx + c * (cell + gap)}" y="{gy + r * (cell + gap)}" width="{cell}" height="{cell}" rx="3" fill="{fill}" style="opacity:1{pulse}"/>')
    doc.text(gx, gy + rows * (cell + gap) + 18, "commits, drawn as initials", size=11.5, fill=DIM, extra=fade(2.6))
    return doc


CHAT = [
    ("q", "Hey Aditya 👋 mind giving me a quick intro?"),
    ("a", "Hey! 😊 I'm a final-year B.E. CSE student at Chitkara University. I like working right where marketing meets engineering."),
    ("q", "Nice! What are you working on these days?"),
    ("a", "I'm a Growth Marketing Intern at Pazcare 💼 Most of my time goes into automating marketing work with Claude and MCP.", "❤️"),
    ("q", "Love that. Anything you've built on the engineering side?"),
    ("a", "Ventrio is the big one 🚀 a startup due-diligence platform on Next.js and FastAPI. Before that, ShopSphere (MERN e-commerce) and AlgoTracker (Java benchmarking).", "🔥"),
    ("q", "How do you usually approach your work?"),
    ("a", "Data first 📊 then I automate whatever repeats and ship in small steps, so feedback comes early."),
    ("q", "And what's next for you?"),
    ("a", "Getting sharper at Google Ads and performance marketing 📈 and I'm open to MarTech and full-stack roles!", "👏"),
    ("q", "Sounds great, let's talk soon! 🙌", "❤️"),
]


def window_keys(name, spans, cycle, pop=False):
    hide = "opacity:0;transform:scale(.3)" if pop else "opacity:0;transform:translateY(10px)"
    show = "opacity:1;transform:none"
    frames = ["0%{" + hide + "}"]
    for start, end in spans:
        a = start / cycle * 100
        b = min(a + (1.4 if pop else 2.0), 99.9)
        c = end / cycle * 100
        d = min(c + 1.2, 100)
        frames.append(f"{a:.2f}%{{{hide}}}")
        if pop:
            frames.append(f"{min(a + 0.8, 99.9):.2f}%{{opacity:1;transform:scale(1.3)}}")
        frames.append(f"{b:.2f}%{{{show}}}")
        frames.append(f"{c:.2f}%{{{show}}}")
        frames.append(f"{d:.2f}%{{{hide.replace('scale(.3)', 'scale(1)')}}}")
    frames.append("100%{" + hide + "}")
    return f"@keyframes {name}{{{''.join(frames)}}}"


def intro():
    size = 15
    lh = size * 1.45
    head_h = 64
    q_max, a_max = 440, 520
    msgs = []
    for item in CHAT:
        side, text = item[0], item[1]
        react = item[2] if len(item) > 2 else None
        weight = 600 if side == "a" else 400
        msgs.append((side, wrap(text, a_max if side == "a" else q_max, size, weight=weight), react, len(text)))
    body = sum(len(lines) * lh + 20 + (26 if react else 14) for _, lines, react, _ in msgs)
    height = int(48 + head_h + 26 + body + 70)
    doc = Doc(W, height, "Animated chat between a hiring manager and Aditya. He introduces himself as a final-year B.E. CSE student at Chitkara University working where marketing meets engineering; a Growth Marketing Intern at Pazcare automating marketing work with Claude and MCP; builder of Ventrio, ShopSphere and AlgoTracker; who works data first and ships in small steps; now sharpening Google Ads and performance marketing and open to MarTech and full-stack roles.")
    doc.css.append(BASE_CSS)
    doc.window(10, 10, W - 20, height - 20, "messages — aditya")
    from PIL import Image
    import io
    img = Image.open(ASSETS / "avatar" / "avatar.png").convert("RGB").resize((96, 96), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    data = base64.b64encode(buf.getvalue()).decode()
    hy = 48
    doc.raw(f'<rect x="11" y="{hy}" width="{W - 22}" height="{head_h}" fill="{PANEL_2}"/><path d="M11 {hy + head_h}H{W - 11}" stroke="{BORDER}"/>')
    doc.raw(f'<clipPath id="avc"><circle cx="58" cy="{hy + head_h / 2}" r="21"/></clipPath>')
    doc.raw(f'<image clip-path="url(#avc)" x="37" y="{hy + head_h / 2 - 21}" width="42" height="42" href="data:image/jpeg;base64,{data}"/>')
    doc.raw(f'<circle cx="58" cy="{hy + head_h / 2}" r="21" fill="none" stroke="{GREEN_DIM}"/>')
    doc.raw(f'<circle cx="74" cy="{hy + head_h / 2 + 15}" r="5" fill="{GREEN}" stroke="{PANEL_2}" stroke-width="2"/>')
    doc.text(92, hy + 28, "Aditya Kanwar", size=15, kind="sans", weight=600, fill="#FFFFFF")

    t = 1.0
    y = hy + head_h + 26
    timeline = []
    typing_spans = []
    for side, lines, react, n in msgs:
        type_time = min(3.2, max(1.1, 0.7 + n * (0.016 if side == "a" else 0.022)))
        timeline.append(("dots", side, t, t + type_time, y))
        if side == "a":
            typing_spans.append((t, t + type_time))
        t += type_time
        timeline.append(("msg", side, t, lines, y, react))
        bh = len(lines) * lh + 20
        if react:
            timeline.append(("react", side, t + 1.1, react, y, lines))
        y += bh + (26 if react else 14)
        t += 1.3 if side == "a" else 0.6
    cycle = round(t + 6.0, 1)
    end = cycle - 0.9

    online_spans = []
    cur = 0.0
    for a, b in typing_spans:
        online_spans.append((cur, a))
        cur = b
    online_spans.append((cur, cycle - 0.01))
    doc.css.append(window_keys("st_on", [(max(a, 0.01), b) for a, b in online_spans], cycle).replace("translateY(10px)", "none"))
    doc.css.append(window_keys("st_ty", typing_spans, cycle).replace("translateY(10px)", "none"))
    doc.spans(92, hy + 47, [("online", GREEN), (" · replies between builds", MUTED)], size=11.5, extra=f'style="animation:st_on {cycle}s linear infinite"')
    doc.spans(92, hy + 47, [("typing", AMBER), ("…", AMBER)], size=11.5, extra=f'style="opacity:0;animation:st_ty {cycle}s linear infinite"')

    for i, ev in enumerate(timeline):
        name = f"k{i}"
        if ev[0] == "dots":
            _, side, a, b, by = ev
            doc.css.append(window_keys(name, [(a, b - 0.45)], cycle).replace("translateY(10px)", "none"))
            if side == "a":
                bx, fill, stroke, dot = W - 36 - 66, "#2A2010", "#5C4317", AMBER
            else:
                bx, fill, stroke, dot = 36, "#16202A", BORDER, MUTED
            doc.raw(f'<g style="opacity:0;animation:{name} {cycle}s linear infinite"><rect x="{bx}" y="{by}" width="66" height="36" rx="18" fill="{fill}" stroke="{stroke}"/>')
            for j in range(3):
                doc.raw(f'<circle cx="{bx + 19 + j * 14}" cy="{by + 18}" r="3.6" fill="{dot}" style="animation:pulse .9s ease-in-out {j * 0.15:.2f}s infinite"/>')
            doc.raw("</g>")
        elif ev[0] == "msg":
            _, side, a, lines, by, react = ev
            doc.css.append(window_keys(name, [(a, end)], cycle))
            weight = 600 if side == "a" else 400
            bw = max(text_width(l, size, weight=weight) for l in lines) + 34
            bh = len(lines) * lh + 20
            if side == "q":
                bx, fill, stroke, color = 36, "#16202A", BORDER, TEXT
            else:
                bx, fill, stroke, color = W - 36 - bw, "url(#amb)", "none", "#1B1305"
            doc.raw(f'<g style="opacity:0;animation:{name} {cycle}s linear infinite"><rect x="{bx:.1f}" y="{by}" width="{bw:.1f}" height="{bh:.1f}" rx="16" fill="{fill}" stroke="{stroke}"/>')
            for k, line in enumerate(lines):
                doc.text(bx + 17, by + 10 + size + k * lh, line, size=size, kind="sans", weight=weight, fill=color)
            doc.raw("</g>")
        else:
            _, side, a, emoji, by, lines = ev
            doc.css.append(window_keys(name, [(a, end)], cycle, pop=True))
            weight = 600 if side == "a" else 400
            bw = max(text_width(l, size, weight=weight) for l in lines) + 34
            bh = len(lines) * lh + 20
            cx = (W - 36 - bw + 22) if side == "a" else (36 + bw - 22)
            cy = by + bh + 4
            doc.raw(
                f'<g style="opacity:0;transform-origin:center;animation:{name} {cycle}s linear infinite">'
                f'<rect x="{cx - 20}" y="{cy - 14}" width="40" height="28" rx="14" fill="#1E2A35" stroke="{BG}" stroke-width="3"/>'
                f'<text x="{cx}" y="{cy + 6}" font-size="15" text-anchor="middle" font-family="Apple Color Emoji, Segoe UI Emoji, Noto Color Emoji, sans-serif">{emoji}</text></g>'
            )
    doc.defs.append(f'<linearGradient id="amb" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFC266"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>')
    iy = height - 62
    doc.raw(f'<path d="M11 {iy - 12}H{W - 11}" stroke="{BORDER}"/>')
    doc.raw(f'<rect x="36" y="{iy}" width="{W - 120}" height="38" rx="19" fill="{PANEL_2}" stroke="{BORDER}"/>')
    doc.text(58, iy + 24, "Message Aditya…", size=13.5, kind="sans", fill=DIM)
    doc.raw(f'<rect x="57" y="{iy + 11}" width="1.6" height="17" fill="{AMBER}" style="animation:blink 1s steps(1) infinite"/>')
    doc.raw(f'<circle cx="{W - 55}" cy="{iy + 19}" r="19" fill="{AMBER}"/>')
    doc.raw(f'<path d="M{W - 62} {iy + 19}h13m-5-6 6 6-6 6" fill="none" stroke="#1B1305" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
    return doc


STACK = [
    ("languages/", [("openjdk", "Java"), ("cplusplus", "C++"), ("python", "Python"), ("javascript", "JavaScript")]),
    ("frontend/", [("react", "React"), ("redux", "Redux"), ("nextdotjs", "Next.js"), ("tailwindcss", "Tailwind"), ("html5", "HTML"), ("css", "CSS")]),
    ("backend/", [("nodedotjs", "Node.js"), ("express", "Express"), ("springboot", "Spring Boot"), ("fastapi", "FastAPI")]),
    ("databases/", [("mongodb", "MongoDB"), ("mysql", "MySQL"), ("postgresql", "PostgreSQL")]),
    ("cloud-and-tools/", [("@aws", "AWS"), ("@az", "Azure"), ("docker", "Docker"), ("git", "Git"), ("github", "GitHub"), ("postman", "Postman")]),
    ("martech-and-ai/", [("claude", "Claude"), ("modelcontextprotocol", "MCP"), ("@lm", "Listmonk"), ("zoho", "Zoho CRM"), ("googleanalytics", "Analytics"), ("googleads", "Google Ads")]),
]
MONO = {"@aws": "aws", "@az": "az", "@lm": "lm"}


def stack():
    tile, gap = 52, 18
    col_w = 430
    row_h = 128
    height = 70 + 3 * row_h + 44
    doc = new(height, "Tech stack: Java, C++, Python, JavaScript; React, Redux, Next.js, Tailwind, HTML, CSS; Node.js, Express, Spring Boot, FastAPI; MongoDB, MySQL, PostgreSQL; AWS, Azure, Docker, Git, GitHub, Postman; Claude, MCP, Listmonk, Zoho CRM, Google Analytics, Google Ads.", "ls ~/stack")
    prompt(doc, 36, 76, "ls ~/stack")
    for i, (label, items) in enumerate(STACK):
        cx = 36 + (i % 2) * (col_w + 24)
        cy = 112 + (i // 2) * row_h
        d = 0.8 + i * 0.18
        doc.spans(cx, cy, [("▸ ", DIM), (label, GREEN, 700)], size=14, extra=fade(d))
        for j, (key, name) in enumerate(items):
            x = cx + j * (tile + gap + 2)
            y = cy + 14
            doc.raw(f'<g style="animation:up .4s ease-out {d + 0.1 + j * 0.06:.2f}s both">')
            doc.raw(f'<rect x="{x}" y="{y}" width="{tile}" height="{tile}" rx="12" fill="{PANEL_2}" stroke="{BORDER}"/>')
            if key.startswith("@"):
                monogram(doc, MONO[key], x + 13, y + 13, 26, TEXT)
            else:
                icon(doc, key, x + 14, y + 14, 24, TEXT)
            doc.text(x + tile / 2, y + tile + 17, name, size=11.5, fill=MUTED, kind="sans", anchor="middle")
            doc.raw("</g>")
    return doc


def chips(doc, x, y, items, delay):
    cx = x
    for i, item in enumerate(items):
        w = text_width(item, 12, "mono") + 20
        doc.raw(f'<g style="animation:up .35s ease-out {delay + i * 0.05:.2f}s both"><rect x="{cx}" y="{y - 16}" width="{w:.1f}" height="24" rx="6" fill="{PANEL_2}" stroke="{BORDER}"/>')
        doc.text(cx + 10, y, item, size=12, fill=TEXT)
        doc.raw("</g>")
        cx += w + 8


def card_text(doc, name, tag, tagline, bullets, tech):
    doc.text(36, 96, name, size=30, kind="sans", weight=700, fill="#FFFFFF", extra=fade(0.5))
    tw = text_width(name, 30, "sans", 700)
    tagw = text_width(tag, 11, "mono", 700) + 18
    doc.raw(f'<g style="animation:up .4s ease-out .7s both"><rect x="{36 + tw + 14}" y="76" width="{tagw:.1f}" height="22" rx="11" fill="none" stroke="{GREEN_DIM}"/>')
    doc.text(36 + tw + 14 + 9, 91, tag, size=11, fill=GREEN, weight=700)
    doc.raw("</g>")
    y = 128
    for line in wrap(tagline, 470, 16):
        doc.text(36, y, line, size=16, kind="sans", fill=TEXT, extra=fade(0.8))
        y += 23
    y += 8
    for i, b in enumerate(bullets):
        lines = wrap(b, 450, 13.5)
        for k, line in enumerate(lines):
            if k == 0:
                doc.text(40, y, "›", size=14, fill=GREEN, weight=700, extra=fade(1.0 + i * 0.12))
            doc.text(58, y, line, size=13.5, kind="sans", fill=MUTED, extra=fade(1.0 + i * 0.12))
            y += 20
        y += 4
    return y


def ventrio():
    h = 420
    doc = new(h, "Ventrio: startup discovery, AI-assisted diligence and security platform built with Next.js, FastAPI and PostgreSQL. Shows a screenshot of a diligence report.", "~/projects/ventrio")
    y = card_text(
        doc, "Ventrio", "LIVE DEMO",
        "Invest on evidence: startup discovery, AI-assisted diligence and security in one platform.",
        [
            "Every figure carries a proof mark: reported, flagged, verified or estimated",
            "Verify: SHA-256 fingerprints in an append-only Merkle log with Ed25519-signed checkpoints",
            "Deal rooms with per-recipient watermarks; AI findings held for admin review",
        ],
        [],
    )
    chips(doc, 36, h - 40, ["Next.js 16", "FastAPI", "PostgreSQL 17", "OpenRouter", "Azure"], 1.5)
    shot = base64.b64encode((ASSETS / "projects" / "ventrio-diligence.jpg").read_bytes()).decode()
    bx, by, bw = 540, 64, 370
    bh = bw * 450 / 720 + 30
    doc.raw(f'<g style="animation:up .6s ease-out .9s both">')
    doc.raw(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh:.1f}" rx="10" fill="#F4F2EE" stroke="{BORDER}"/>')
    doc.raw(f'<rect x="{bx}" y="{by}" width="{bw}" height="26" rx="10" fill="#E6E2DB"/><rect x="{bx}" y="{by + 16}" width="{bw}" height="10" fill="#E6E2DB"/>')
    for i, c in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        doc.raw(f'<circle cx="{bx + 14 + i * 13}" cy="{by + 13}" r="4" fill="{c}"/>')
    doc.raw(f'<rect x="{bx + 60}" y="{by + 6}" width="{bw - 80}" height="14" rx="7" fill="#F7F5F1"/>')
    doc.text(bx + 70, by + 17, "ventrio-demo.vercel.app", size=9.5, fill="#6B6B6B")
    doc.raw(f'<clipPath id="sc"><rect x="{bx}" y="{by + 26}" width="{bw}" height="{bh - 26:.1f}" rx="0"/></clipPath>')
    doc.raw(f'<image clip-path="url(#sc)" x="{bx}" y="{by + 26}" width="{bw}" height="{bw * 450 / 720:.1f}" href="data:image/jpeg;base64,{shot}"/>')
    doc.raw("</g>")
    marks = [("[ ]", "Reported", MUTED), ("[!]", "Flagged", AMBER), ("[✓]", "Verified", GREEN), ("[~]", "Estimated", "#9AA9FF")]
    my = by + bh + 32
    n = len(marks)
    cyc = 6.0
    doc.css.append(
        f"@keyframes hl{{0%,{100 / n:.1f}%{{opacity:1}}{100 / n + 4:.1f}%,100%{{opacity:.35}}}}"
    )
    for i, (sym, label, color) in enumerate(marks):
        x = bx + i * 94
        doc.raw(f'<g style="animation:hl {cyc}s linear {1.6 + i * cyc / n:.2f}s infinite both;opacity:.35">')
        doc.text(x, my, sym, size=13, fill=color, weight=700)
        doc.text(x + 30, my, label, size=12, kind="sans", fill=TEXT)
        doc.raw("</g>")
    doc.text(bx, my + 24, "proof marks · fictional demo data", size=10.5, fill=DIM, extra=fade(2))
    return doc


def node(doc, x, y, w, label, sub, delay, accent=False):
    stroke = GREEN_DIM if accent else BORDER
    doc.raw(f'<g style="animation:up .4s ease-out {delay:.2f}s both"><rect x="{x}" y="{y}" width="{w}" height="46" rx="9" fill="{PANEL_2}" stroke="{stroke}"/>')
    doc.text(x + w / 2, y + 20, label, size=12.5, fill=TEXT, weight=700, anchor="middle")
    doc.text(x + w / 2, y + 36, sub, size=10.5, fill=MUTED, anchor="middle")
    doc.raw("</g>")


def flow(doc, d, delay):
    doc.raw(f'<path d="{d}" fill="none" stroke="{BORDER}" stroke-width="1.5" style="animation:in .3s {delay:.2f}s both"/>')
    doc.raw(f'<path d="{d}" fill="none" stroke="{GREEN}" stroke-width="1.6" stroke-dasharray="3 9" style="animation:in .3s {delay:.2f}s both,dash 1.2s linear infinite"/>')


def shopsphere():
    h = 420
    doc = new(h, "ShopSphere: MERN e-commerce platform with a customer storefront, an admin panel and an Express API with Stripe, Razorpay and Cloudinary.", "~/projects/shopsphere")
    card_text(
        doc, "ShopSphere", "MERN",
        "A full-stack store with a customer storefront and a separate admin panel.",
        [
            "Stripe and Razorpay payments, Cloudinary product images, order tracking",
            "Argon2 password hashing, JWT auth, CSRF tokens and rate limiting",
            "Request validation and NoSQL-injection sanitising",
        ],
        [],
    )
    chips(doc, 36, h - 40, ["MongoDB", "Express", "React", "Node.js", "Tailwind"], 1.5)
    x0 = 560
    node(doc, x0, 84, 150, "storefront", "React · Vite", 0.9)
    node(doc, x0 + 200, 80, 150, "admin panel", "React · Vite", 1.0)
    node(doc, x0 + 85, 178, 180, "REST API", "Node · Express", 1.2, accent=True)
    node(doc, x0, 286, 110, "MongoDB", "Mongoose", 1.4)
    node(doc, x0 + 120, 286, 110, "payments", "Stripe · Razorpay", 1.5)
    node(doc, x0 + 240, 286, 110, "media", "Cloudinary", 1.6)
    flow(doc, f"M{x0 + 75} 126 V150 H{x0 + 150} V178", 1.3)
    flow(doc, f"M{x0 + 275} 126 V150 H{x0 + 200} V178", 1.3)
    flow(doc, f"M{x0 + 120} 224 V255 H{x0 + 55} V286", 1.6)
    flow(doc, f"M{x0 + 175} 224 V286", 1.6)
    flow(doc, f"M{x0 + 230} 224 V255 H{x0 + 295} V286", 1.6)
    doc.text(x0 + 175, 358, "JWT · Argon2 · CSRF · rate limit · sanitise", size=10.5, fill=DIM, anchor="middle", extra=fade(1.9))
    return doc


def algotracker():
    h = 420
    doc = new(h, "AlgoTracker: Java console app that benchmarks sorting, searching and graph algorithms. Shows a real comparison run where Quick Sort was fastest on 5,000 random integers.", "~/projects/algotracker")
    card_text(
        doc, "AlgoTracker", "JAVA",
        "A modular Java console app that runs, times and compares algorithms on generated data.",
        [
            "Five sorts, linear and binary search, BFS, DFS and Dijkstra",
            "Runtimes measured with System.nanoTime() after a warm-up run",
            "User accounts, saved results and export",
        ],
        [],
    )
    chips(doc, 36, h - 40, ["Java", "OOP", "DSA", "Console UI"], 1.5)
    results = [("Quick Sort", 0.295), ("Merge Sort", 0.970), ("Insertion Sort", 2.259), ("Selection Sort", 6.420), ("Bubble Sort", 14.724)]
    x0, y0 = 548, 70
    doc.raw(f'<rect x="{x0}" y="{y0}" width="366" height="286" rx="10" fill="{BG}" stroke="{BORDER}"/>')
    doc.text(x0 + 16, y0 + 26, "COMPARISON RESULTS", size=12, fill=GREEN, weight=700, extra=fade(0.9))
    doc.text(x0 + 16, y0 + 44, "5 sorts · 5,000 random ints", size=11, fill=MUTED, extra=fade(1.0))
    maxv = results[-1][1]
    for i, (name, ms) in enumerate(results):
        y = y0 + 78 + i * 38
        doc.text(x0 + 16, y, name, size=12, fill=TEXT, extra=fade(1.1 + i * 0.1))
        bw = max(4, 200 * ms / maxv)
        color = GREEN if i == 0 else ("#2C6E4B" if i < 3 else "#3A4A57")
        doc.raw(f'<rect x="{x0 + 16}" y="{y + 7}" width="{bw:.1f}" height="9" rx="3" fill="{color}" style="transform-origin:left;animation:grow .9s cubic-bezier(.2,.8,.2,1) {1.3 + i * 0.12:.2f}s both"/>')
        doc.text(x0 + 350, y, f"{ms:.3f} ms", size=12, fill=GREEN if i == 0 else MUTED, anchor="end", extra=fade(1.3 + i * 0.12))
    doc.css.append("@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}")
    doc.spans(x0 + 16, y0 + 268, [("fastest: ", MUTED), ("Quick Sort", GREEN, 700), (" · 49.84× vs slowest", MUTED)], size=11.5, extra=fade(2.2))
    doc.text(x0 + 366, y0 + 304, "real run of the app; timings vary by machine", size=10, fill=DIM, anchor="end", extra=fade(2.3))
    return doc


def learning():
    items = [
        ("Google Ads & performance marketing", "self-study"),
        ("Social Media Marketing in Practice", "Coursera · in progress"),
        ("AI workflows with Claude + MCP", "on the job at Pazcare"),
    ]
    h = 76 + len(items) * 34 + 34
    doc = new(h, "Currently learning: Google Ads and performance marketing, Social Media Marketing in Practice on Coursera, and AI workflows with Claude and MCP.", "tail -f ~/learning.log")
    prompt(doc, 36, 76, "tail -f ~/learning.log")
    frames = ["|", "/", "–", "\\"]
    doc.css.append(
        "@keyframes sp{0%,24.9%{opacity:1}25%,100%{opacity:0}}"
    )
    for i, (name, note) in enumerate(items):
        y = 116 + i * 34
        d = 1.0 + i * 0.25
        doc.raw(f'<g style="animation:up .4s ease-out {d:.2f}s both">')
        doc.text(36, y, "[", size=14, fill=DIM)
        for k, f in enumerate(frames):
            doc.text(46, y, f, size=14, fill=AMBER, weight=700, extra=f'style="opacity:0;animation:sp .8s steps(1) {k * 0.2 + i * 0.1:.2f}s infinite"')
        doc.text(56, y, "]", size=14, fill=DIM)
        doc.text(80, y, name, size=14, fill=TEXT)
        doc.text(W - 40, y, note, size=12.5, fill=MUTED, anchor="end")
        doc.raw("</g>")
    return doc


def divider():
    h = 22
    doc = Doc(W, h, "divider")
    doc.css.append("@keyframes run{from{transform:translateX(-200px)}to{transform:translateX(" + str(W + 200) + "px)}}")
    doc.defs.append(
        '<linearGradient id="d" x1="0" x2="1"><stop offset="0" stop-color="#3DF58C" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#3DF58C"/><stop offset="1" stop-color="#3DF58C" stop-opacity="0"/></linearGradient>'
    )
    doc.raw(f'<path d="M20 11H{W - 20}" stroke="{BORDER}" stroke-width="1"/>')
    doc.raw(f'<rect x="0" y="10" width="160" height="2" fill="url(#d)" style="animation:run 5s linear infinite"/>')
    doc.raw(f'<rect x="{W / 2 - 4}" y="7" width="8" height="8" rx="2" transform="rotate(45 {W / 2} 11)" fill="{BG}" stroke="{GREEN_DIM}"/>')
    return doc


def button(key, label, glyph):
    w = 214
    h = 52
    doc = Doc(w, h, label)
    doc.raw(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>')
    if glyph == "icon":
        icon(doc, key, 18, 14, 22, GREEN)
    else:
        doc.raw(f'<rect x="18" y="14" width="22" height="22" rx="5" fill="{GREEN}"/>')
        doc.text(29, 30, glyph, size=12, fill=BG, weight=700, anchor="middle")
    doc.text(54, 31, label, size=14, fill=TEXT, weight=700)
    doc.text(w - 18, 31, "↗", size=14, fill=MUTED, anchor="end")
    return doc


def footer():
    h = 120
    doc = new(h, "Terminal closing line: thanks for stopping by.", "exit")
    prompt(doc, 36, 80, "exit", delay=0.3)
    doc.spans(36, 104, [("logout · ", DIM), ("thanks for stopping by. the inbox is always open.", MUTED)], size=13, extra='style="animation:in .4s linear 1.4s both"')
    return doc


def main():
    hero().save("hero.svg")
    intro().save("intro.svg")
    stack().save("stack.svg")
    ventrio().save("projects/ventrio.svg")
    shopsphere().save("projects/shopsphere.svg")
    algotracker().save("projects/algotracker.svg")
    learning().save("learning.svg")
    divider().save("divider.svg")
    footer().save("footer.svg")
    button("@in", "linkedin", "in").save("links/linkedin.svg")
    button("gmail", "email", "icon").save("links/email.svg")
    button("github", "github", "icon").save("links/github.svg")


if __name__ == "__main__":
    main()
