import base64
import io
from html import escape
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = Path(__file__).resolve().parent / "fonts"

BG = "#0A0E13"
PANEL = "#0E141B"
PANEL_2 = "#121A22"
BORDER = "#1E2A35"
TEXT = "#D6DEE6"
MUTED = "#7D8B98"
DIM = "#4A5866"
GREEN = "#3DF58C"
GREEN_DIM = "#1F8F52"
AMBER = "#FFB547"
RED = "#FF5F57"
YELLOW = "#FEBC2E"
TEAL = "#28C840"

FONT_FILES = {
    ("mono", 400): "jetbrains-mono-latin-400-normal.woff2",
    ("mono", 700): "jetbrains-mono-latin-700-normal.woff2",
}

FAMILY = {"mono": "JBM", "sans": "GS"}
FALLBACK = {"mono": "monospace", "sans": "sans-serif"}

GS_CACHE = Path(__file__).resolve().parent / ".cache" / "generalsans"
GS_FILES = {400: "GeneralSans-Regular.woff2", 600: "GeneralSans-Semibold.woff2", 700: "GeneralSans-Bold.woff2"}
GS_API = "https://api.fontshare.com/v2/css?f[]=general-sans@400,600,700&display=swap"


def sans_weight(weight):
    return 400 if weight < 500 else (600 if weight < 700 else 700)


def general_sans(weight):
    path = GS_CACHE / GS_FILES[sans_weight(weight)]
    if not path.exists():
        import re
        import urllib.request

        GS_CACHE.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(GS_API, headers={"User-Agent": "Mozilla/5.0"})
        css = urllib.request.urlopen(req, timeout=30).read().decode()
        for block in css.split("@font-face")[1:]:
            w = int(re.search(r"font-weight:\s*(\d+)", block).group(1))
            url = re.search(r"url\('?([^')]+\.woff2)'?\)", block).group(1)
            url = "https:" + url if url.startswith("//") else url
            if w in GS_FILES:
                data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
                (GS_CACHE / GS_FILES[w]).write_bytes(data)
    return path


def esc(text):
    return escape(str(text), quote=True)


def subset_font(path, text):
    font = TTFont(path, recalcTimestamp=False)
    options = Options()
    options.flavor = "woff2"
    options.layout_features = ["*"]
    options.name_IDs = []
    options.notdef_outline = True
    options.recalc_timestamp = False
    subsetter = Subsetter(options=options)
    subsetter.populate(text=text + " ")
    subsetter.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff2"
    font["head"].modified = font["head"].created
    font.save(buf)
    return base64.b64encode(buf.getvalue()).decode()


def font_css(text_by_face):
    rules = []
    done = set()
    for (kind, weight), text in text_by_face.items():
        if not text:
            continue
        if kind == "sans":
            weight = sans_weight(weight)
            if weight in done:
                continue
            done.add(weight)
            data = base64.b64encode(general_sans(weight).read_bytes()).decode()
        else:
            data = subset_font(FONTS / FONT_FILES[(kind, weight)], text)
        rules.append(
            f"@font-face{{font-family:{FAMILY[kind]};font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
        )
    return "\n".join(rules)


_METRICS = {}


def _metrics(kind, weight):
    key = (kind, sans_weight(weight) if kind == "sans" else weight)
    if key not in _METRICS:
        font = TTFont(general_sans(weight) if kind == "sans" else FONTS / FONT_FILES[key])
        _METRICS[key] = (font.getBestCmap(), font["hmtx"].metrics, font["head"].unitsPerEm)
    return _METRICS[key]


def text_width(text, size, kind="sans", weight=400):
    cmap, hmtx, upm = _metrics(kind, weight)
    total = 0
    for ch in str(text):
        glyph = cmap.get(ord(ch))
        if glyph in hmtx:
            total += hmtx[glyph][0]
        elif ch in "\ufe0f\u200d":
            continue
        else:
            total += upm * (1.25 if ord(ch) >= 0x2190 else 0.6)
    return total * size / upm


def wrap(text, max_width, size, kind="sans", weight=400):
    lines, line = [], ""
    for word in str(text).split():
        trial = f"{line} {word}".strip()
        if text_width(trial, size, kind, weight) <= max_width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


class Doc:
    def __init__(self, width, height, title):
        self.width = width
        self.height = height
        self.title = title
        self.parts = []
        self.css = []
        self.defs = []
        self.used = {}

    def note(self, kind, weight, text):
        key = (kind, weight)
        self.used[key] = self.used.get(key, "") + str(text)

    def text(self, x, y, content, size=16, fill=TEXT, kind="mono", weight=400, anchor="start", cls="", extra=""):
        self.note(kind, weight, content)
        c = f' class="{cls}"' if cls else ""
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="{FAMILY[kind]}, {FALLBACK[kind]}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{c} {extra}>{esc(content)}</text>'
        )

    def spans(self, x, y, runs, size=16, kind="mono", cls="", extra=""):
        inner = []
        for run in runs:
            content, fill = run[0], run[1]
            weight = run[2] if len(run) > 2 else 400
            self.note(kind, weight, content)
            inner.append(f'<tspan fill="{fill}" font-weight="{weight}">{esc(content)}</tspan>')
        c = f' class="{cls}"' if cls else ""
        self.parts.append(
            f'<text x="{x}" y="{y}" font-family="{FAMILY[kind]}, {FALLBACK[kind]}" font-size="{size}" '
            f'xml:space="preserve"{c} {extra}>{"".join(inner)}</text>'
        )

    def raw(self, svg):
        self.parts.append(svg)

    def window(self, x, y, w, h, title="", radius=14):
        self.raw(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{PANEL}" stroke="{BORDER}"/>'
            f'<path d="M{x} {y + 38}h{w}" stroke="{BORDER}"/>'
            f'<circle cx="{x + 22}" cy="{y + 19}" r="6" fill="{RED}"/>'
            f'<circle cx="{x + 42}" cy="{y + 19}" r="6" fill="{YELLOW}"/>'
            f'<circle cx="{x + 62}" cy="{y + 19}" r="6" fill="{TEAL}"/>'
        )
        if title:
            self.text(x + w / 2, y + 24, title, size=13, fill=MUTED, anchor="middle")

    def render(self):
        css = font_css(self.used)
        style = "\n".join(self.css)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.width}" height="{self.height}" '
            f'viewBox="0 0 {self.width} {self.height}" role="img" aria-label="{esc(self.title)}">'
            f"<title>{esc(self.title)}</title>"
            f"<style>{css}\n{style}</style>"
            f'<defs>{"".join(self.defs)}</defs>'
            f'{"".join(self.parts)}</svg>'
        )

    def save(self, rel):
        path = ASSETS / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.render(), encoding="utf-8")
        return path
