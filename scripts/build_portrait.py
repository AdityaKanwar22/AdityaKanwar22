import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import ASSETS, AMBER, BG, BORDER, DIM, Doc, FONTS, GREEN, MUTED, TEXT, esc

RAMP = " .,:;i1tfLCG08@"
SHADES = ["#0E3B25", "#145A36", "#1C7D4A", "#25A35F", "#31C774", "#3DF58C", "#A6FFD0"]
CROP = (330, 80, 960, 860)
AVATAR_CROP = (205, 95, 1075, 965)


def cutout(source, cache):
    if cache.exists():
        return Image.open(cache).convert("RGBA")
    from rembg import new_session, remove

    image = Image.open(source).convert("RGB")
    result = remove(image, session=new_session("u2net_human_seg"))
    result.save(cache)
    return result


def tone_map(rgba):
    a = np.asarray(rgba).astype(np.float32)
    alpha = a[..., 3] / 255
    gray = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255
    mask = alpha > 0.5
    mu = cv2.GaussianBlur(gray, (0, 0), 18)
    sd = np.sqrt(cv2.GaussianBlur((gray - mu) ** 2, (0, 0), 18)) + 0.04
    mixed = 0.55 * gray + 0.45 * (0.5 + 0.22 * (gray - mu) / sd)
    lo, hi = np.percentile(mixed[mask], [3, 99])
    return np.clip((mixed - lo) / (hi - lo), 0, 1), alpha


def ascii_grid(rgba, cols, gamma=1.12):
    tone, alpha = tone_map(rgba)
    h, w = tone.shape
    rows = int(cols * h / w * 0.6 / 1.1)
    values = cv2.resize(tone, (cols, rows), interpolation=cv2.INTER_AREA) ** gamma
    coverage = cv2.resize(alpha, (cols, rows), interpolation=cv2.INTER_AREA)
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            if coverage[r, c] < 0.4:
                row.append((" ", -1))
                continue
            t = float(values[r, c])
            char = RAMP[min(len(RAMP) - 1, int(t * (len(RAMP) - 1)))]
            shade = min(len(SHADES) - 1, int((t ** 0.7) * len(SHADES)))
            row.append((char, shade if char != " " else -1))
        grid.append(row)
    return grid


def grid_text(grid):
    return "\n".join("".join(ch for ch, _ in row).rstrip() for row in grid)


def row_runs(row):
    runs, current, buf = [], None, ""
    for ch, shade in row:
        key = shade if ch != " " else -1
        if key != current and buf:
            runs.append((buf, current))
            buf = ""
        current = key
        buf += ch
    if buf:
        runs.append((buf, current))
    while runs and runs[-1][1] == -1:
        runs.pop()
    return runs


INFO = [
    ("role", "MarTech & Full-Stack Developer"),
    ("now", "Growth Marketing Intern @ Pazcare"),
    ("automating", "MarTech with Claude + MCP"),
    ("study", "B.E. CSE · Chitkara University"),
    ("batch", "2023 – 2027"),
    ("stack", "Java · MERN · Spring Boot · FastAPI"),
    ("learning", "Google Ads · Performance marketing"),
    ("interests", "Full-stack · DSA · System design"),
]


def build_whoami(grid):
    cols = len(grid[0])
    font = 456 / cols / 0.6
    cw = font * 0.6
    lh = font * 1.1
    cols = len(grid[0])
    pad_top = 92
    portrait_w = cols * cw
    width = 940
    height = int(pad_top + len(grid) * lh + 36)
    doc = Doc(width, height, "Terminal window running whoami: an ASCII portrait of Aditya Kanwar beside a profile summary")
    doc.window(10, 10, width - 20, height - 20, "aditya@github: ~ — whoami")
    doc.spans(36, 70, [("aditya@github", GREEN, 700), (":", MUTED), ("~", AMBER), ("$ ", MUTED), ("whoami", TEXT)], size=15, cls="cmd")
    doc.css.append(
        ".cmd{clip-path:inset(0 100% 0 0);animation:type 1s steps(30) .2s forwards}"
        "@keyframes type{to{clip-path:inset(0 0 0 0)}}"
        "@keyframes fade{to{opacity:1}}"
        ".i{opacity:0;animation:fade .4s ease-out forwards}"
        ".cur{animation:blink 1s steps(1) infinite}"
        "@keyframes blink{50%{opacity:0}}"
        + "".join(f".s{i}{{fill:{c}}}" for i, c in enumerate(SHADES))
    )
    x0 = 36
    top = pad_top - font
    ph = len(grid) * lh + font * 0.4
    shaded, mono = [], []
    for r, row in enumerate(grid):
        runs = row_runs(row)
        if not runs:
            continue
        inner = []
        for text, shade in runs:
            doc.note("mono", 400, text)
            cls = f' class="s{shade}"' if shade >= 0 else ""
            inner.append(f"<tspan{cls}>{esc(text)}</tspan>")
        attrs = f'x="{x0}" y="{pad_top + r * lh:.1f}" font-family="JBM, monospace" font-size="{font}" xml:space="preserve"'
        shaded.append(f'<text {attrs}>{"".join(inner)}</text>')
        mono.append(f'<text {attrs}>{esc("".join(ch for ch, _ in row).rstrip())}</text>')
    doc.defs.append(f'<g id="p">{"".join(shaded)}</g><g id="pm">{"".join(mono)}</g>')

    cycle = 7.0
    g0, g1 = 1.2, 2.4
    k0, k1 = g0 / cycle, g1 / cycle
    kt = f"0;{k0:.4f};{k1:.4f};1"
    doc.defs.append(
        f'<clipPath id="clean"><rect x="0" y="{top:.1f}" width="{width}" height="0">'
        f'<animate attributeName="height" values="0;0;{ph:.1f};{ph:.1f}" keyTimes="{kt}" dur="{cycle}s" repeatCount="indefinite"/></rect></clipPath>'
        f'<clipPath id="dirty"><rect x="0" y="{top:.1f}" width="{width}" height="{ph + 40:.1f}">'
        f'<animate attributeName="y" values="{top:.1f};{top:.1f};{top + ph:.1f};{top + ph:.1f}" keyTimes="{kt}" dur="{cycle}s" repeatCount="indefinite"/></rect></clipPath>'
        '<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{GREEN}" stop-opacity="0"/>'
        f'<stop offset=".8" stop-color="{GREEN}" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="#E4FFF0" stop-opacity=".9"/></linearGradient>'
    )
    import random
    rng = random.Random(22)
    bands = 14
    bh = ph / bands
    for b in range(bands):
        doc.defs.append(f'<clipPath id="b{b}"><rect x="0" y="{top + b * bh:.1f}" width="{width}" height="{bh + 0.5:.1f}"/></clipPath>')

    def jitter(n, amp):
        vals = []
        for _ in range(n):
            vals.append(f"{rng.choice([0, 0, rng.uniform(-amp, amp), rng.uniform(-amp, amp) * 0.4]):.1f} 0")
        vals.append("0 0")
        return ";".join(vals)

    glitch = ['<g clip-path="url(#dirty)"><g>']
    glitch.append(
        '<animate attributeName="opacity" values="1;.55;1;.85;.3;1;1;.7;1" dur="0.6s" calcMode="discrete" repeatCount="indefinite"/>'
    )
    glitch.append(
        f'<use href="#pm" fill="#FF3B6B" opacity=".6" x="-5"><animateTransform attributeName="transform" type="translate" values="{jitter(10, 14)}" dur="0.45s" calcMode="discrete" repeatCount="indefinite" additive="sum"/></use>'
        f'<use href="#pm" fill="#29E6FF" opacity=".55" x="5"><animateTransform attributeName="transform" type="translate" values="{jitter(10, 14)}" dur="0.55s" calcMode="discrete" repeatCount="indefinite"/></use>'
    )
    for b in range(bands):
        dur = rng.uniform(0.3, 0.7)
        glitch.append(
            f'<g clip-path="url(#b{b})"><use href="#p">'
            f'<animateTransform attributeName="transform" type="translate" values="{jitter(12, 42)}" dur="{dur:.2f}s" calcMode="discrete" repeatCount="indefinite"/></use></g>'
        )
    noise_chars = "#@%$&*+=<>/\\|01"
    for n in range(12):
        y = top + rng.uniform(0.05, 0.95) * ph
        length = rng.randint(18, 60)
        start_c = rng.randint(0, max(1, len(grid[0]) - length))
        txt = "".join(rng.choice(noise_chars) for _ in range(length))
        doc.note("mono", 400, txt)
        frames = ";".join(rng.choice(["0", "0", "1", ".6"]) for _ in range(8)) + ";0"
        glitch.append(
            f'<text x="{x0 + start_c * cw:.1f}" y="{y:.1f}" font-family="JBM, monospace" font-size="{font}" fill="#C8FFE2" xml:space="preserve" opacity="0">{esc(txt)}'
            f'<animate attributeName="opacity" values="{frames}" dur="{rng.uniform(0.3, 0.6):.2f}s" calcMode="discrete" repeatCount="indefinite"/></text>'
        )
    glitch.append("</g></g>")
    doc.raw("".join(glitch))
    doc.raw('<g clip-path="url(#clean)"><use href="#p"/></g>')
    so = 0.0
    doc.raw(
        f'<rect x="{x0 - 8}" y="{top - 30:.1f}" width="{portrait_w + 16:.1f}" height="34" fill="url(#scan)" opacity="0">'
        f'<animate attributeName="y" values="{top - 30:.1f};{top - 30:.1f};{top + ph - 30:.1f};{top + ph - 30:.1f}" keyTimes="{kt}" dur="{cycle}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k0 - 0.002:.4f};{k0:.4f};{k1:.4f};{k1 + 0.004:.4f};1" dur="{cycle}s" repeatCount="indefinite"/></rect>'
        f'<rect x="{x0 - 8}" y="{top:.1f}" width="{portrait_w + 16:.1f}" height="1.6" fill="#E4FFF0" opacity="0">'
        f'<animate attributeName="y" values="{top:.1f};{top:.1f};{top + ph:.1f};{top + ph:.1f}" keyTimes="{kt}" dur="{cycle}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{k0 - 0.002:.4f};{k0:.4f};{k1:.4f};{k1 + 0.004:.4f};1" dur="{cycle}s" repeatCount="indefinite"/></rect>'
    )
    del so

    px = x0 + portrait_w + 34
    base = 2.5
    y = pad_top + 40
    doc.spans(px, y, [("aditya", GREEN, 700), ("@", MUTED), ("kanwar", GREEN, 700)], size=20, cls="i", extra=f'style="animation-delay:{base}s"')
    doc.raw(f'<path class="i" style="animation-delay:{base + 0.1}s" d="M{px} {y + 14}h{width - px - 46}" stroke="{BORDER}" stroke-dasharray="4 4"/>')
    y += 50
    for i, (key, value) in enumerate(INFO):
        doc.spans(px, y, [(f"{key:<11}", AMBER), (value, TEXT)], size=14, cls="i", extra=f'style="animation-delay:{base + 0.25 + i * 0.16:.2f}s"')
        y += 31
    y += 12
    sw_delay = base + 0.3 + len(INFO) * 0.16
    swatches = [BG, "#1C7D4A", GREEN, "#A6FFD0", AMBER, "#FF8A65", MUTED, TEXT]
    for i, c in enumerate(swatches):
        doc.raw(f'<rect class="i" style="animation-delay:{sw_delay:.2f}s" x="{px + i * 30}" y="{y - 14}" width="26" height="16" rx="3" fill="{c}" stroke="{BORDER}"/>')
    y += 46
    doc.raw(f'<circle class="i" style="animation-delay:{sw_delay + 0.2:.2f}s" cx="{px + 6}" cy="{y - 5}" r="5" fill="{GREEN}"/>')
    doc.spans(px + 20, y, [("open to opportunities", TEXT)], size=14.5, cls="i", extra=f'style="animation-delay:{sw_delay + 0.2:.2f}s"')
    y += 34
    doc.spans(px, y, [("aditya@github", GREEN, 700), (":", MUTED), ("~", AMBER), ("$ ", MUTED)], size=14.5, cls="i", extra=f'style="animation-delay:{sw_delay + 0.4:.2f}s"')
    doc.raw(f'<g class="i" style="animation-delay:{sw_delay + 0.4:.2f}s"><rect class="cur" x="{px + 148}" y="{y - 13}" width="9" height="17" fill="{GREEN}"/></g>')
    return doc


def cartoon(rgb):
    smooth = rgb.copy()
    for _ in range(5):
        smooth = cv2.bilateralFilter(smooth, 9, 40, 9)
    hsv = cv2.cvtColor(smooth, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.15, 0, 255)
    warm = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32)
    warm[..., 0] += 8
    warm[..., 2] -= 5
    warm = np.clip(warm, 0, 255)
    z = warm.reshape(-1, 3).astype(np.float32)
    cv2.setRNGSeed(7)
    _, labels, centers = cv2.kmeans(z, 14, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 4, cv2.KMEANS_PP_CENTERS)
    cel = centers[labels.flatten()].reshape(warm.shape)
    gray = cv2.medianBlur(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), 7)
    edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 4)
    edges = cv2.morphologyEx(edges, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    edges = cv2.GaussianBlur(edges, (3, 3), 0).astype(np.float32)[..., None] / 255
    return cel * (0.25 + 0.75 * edges)


def avatar_base(rgba_full, size):
    crop = rgba_full.crop(AVATAR_CROP).resize((size, size), Image.LANCZOS)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    glow = np.exp(-(((xx - 0.5) ** 2) / 0.09 + ((yy - 0.38) ** 2) / 0.07))
    bg = np.zeros((size, size, 3), np.float32)
    bg[...] = np.array([10, 14, 19], np.float32)
    bg += glow[..., None] * np.array([18, 60, 38], np.float32)
    grid = ((np.mod(np.arange(size), size // 16) == 0).astype(np.float32))
    lines = np.maximum(grid[None, :], grid[:, None]) * 0.06
    bg += lines[..., None] * np.array([61, 245, 140], np.float32)
    person = np.asarray(crop).astype(np.float32)
    alpha = person[..., 3:4] / 255
    big = rgba_full.crop(AVATAR_CROP).resize((800, 800), Image.LANCZOS)
    graded = cv2.resize(cartoon(np.asarray(big)[..., :3]), (size, size), interpolation=cv2.INTER_AREA)
    edge = np.clip(alpha[..., 0] - cv2.erode(alpha[..., 0], np.ones((5, 5), np.uint8)), 0, 1)
    edge = cv2.GaussianBlur(edge, (0, 0), size / 260)[..., None]
    out = bg * (1 - alpha) + graded * alpha
    out += edge * np.array([40, 170, 100], np.float32) * 0.6
    return np.clip(out, 0, 255).astype(np.uint8)


def mono_ttf():
    from fontTools.ttLib import TTFont

    path = Path(__file__).resolve().parent / ".cache" / "mono.ttf"
    if not path.exists():
        font = TTFont(FONTS / "jetbrains-mono-latin-400-normal.woff2")
        font.flavor = None
        font.save(path)
    return path


def ascii_layer(rgba_full, size):
    crop = rgba_full.crop(AVATAR_CROP)
    cols = 84
    grid = ascii_grid(crop, cols, gamma=1.15)
    img = Image.new("RGB", (size, size), (10, 14, 19))
    draw = ImageDraw.Draw(img)
    cw = size / cols
    lh = size / len(grid)
    fsize = int(lh * 1.05)
    font = ImageFont.truetype(str(mono_ttf()), fsize)
    rgb_shades = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in SHADES]
    for r, row in enumerate(grid):
        for c, (ch, shade) in enumerate(row):
            if ch != " ":
                draw.text((c * cw, r * lh), ch, fill=rgb_shades[shade], font=font)
    return np.asarray(img)


def build_avatar(rgba_full, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    big = avatar_base(rgba_full, 800)
    Image.fromarray(big).save(out_dir / "avatar.png", optimize=True)
    size = 320
    photo = avatar_base(rgba_full, size).astype(np.float32)
    code = ascii_layer(rgba_full, size).astype(np.float32)
    frames, durations = [], []
    band = 26
    steps = 26

    def frame_at(pos, down):
        yy = np.arange(size)[:, None]
        if down:
            mix = (yy < pos).astype(np.float32)
        else:
            mix = (yy > pos).astype(np.float32)
            mix = 1 - mix
        img = photo * (1 - mix[..., None]) + code * mix[..., None]
        glow = np.exp(-((yy - pos) ** 2) / (2 * (band / 3) ** 2)).astype(np.float32)
        img = img + glow[..., None] * np.array([61, 245, 140], np.float32) * 0.55
        return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

    for _ in range(1):
        frames.append(Image.fromarray(photo.astype(np.uint8)))
        durations.append(1800)
    for i in range(steps + 1):
        frames.append(frame_at(i * size / steps, True))
        durations.append(55)
    frames.append(Image.fromarray(code.astype(np.uint8)))
    durations.append(1600)
    for i in range(steps + 1):
        frames.append(frame_at(size - i * size / steps, False))
        durations.append(55)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=size // 7, fill=255)
    rounded = []
    for f in frames:
        f = f.convert("RGBA")
        f.putalpha(mask)
        rounded.append(f)
    rounded[0].save(out_dir / "avatar-animated.webp", save_all=True, append_images=rounded[1:], duration=durations, loop=0, quality=80, method=6)
    pal = [f.convert("P", palette=Image.ADAPTIVE, colors=128) for f in frames]
    pal[0].save(out_dir / "avatar-animated.gif", save_all=True, append_images=pal[1:], duration=durations, loop=0, optimize=True, disposal=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--photo", default=str(ASSETS / "portrait" / "source.jpg"))
    parser.add_argument("--cols", type=int, default=124)
    args = parser.parse_args()
    cache = Path(__file__).resolve().parent / ".cache" / "cutout.png"
    cache.parent.mkdir(exist_ok=True)
    rgba = cutout(Path(args.photo), cache)
    grid = ascii_grid(rgba.crop(CROP), args.cols)
    (ASSETS / "portrait").mkdir(parents=True, exist_ok=True)
    (ASSETS / "portrait" / "ascii.txt").write_text(grid_text(grid) + "\n", encoding="utf-8")
    build_whoami(grid).save("portrait/whoami.svg")
    build_avatar(rgba, ASSETS / "avatar")


if __name__ == "__main__":
    main()
