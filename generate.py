"""Generate the animated SVGs and README.md for a GitHub profile README.

Usage:  python generate.py      (reads config.json, writes assets/, README.md, preview.html)

Everything is plain SVG with CSS/SMIL animation, which GitHub plays inside <img>
tags (no JavaScript), so preview.html shows what GitHub will show.
The animation replays every time the profile page is loaded.
"""
import base64
import io
import json
import random
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
CACHE = ROOT / ".cache"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))

CARD = "#0b0e13"
BORDER = "#21262d"
DIM = "#6e7681"
TEXT = "#c9d1d9"
ACCENT = CFG.get("accent", "#39d353")
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
CHAR_W = 7.7  # width of one 13.5px monospace character (text is pinned to this with textLength)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


# Red ramp, dark -> accent -> highlight
# Block shades, dark -> accent -> highlight (6 levels). config "ramp" overrides; otherwise derived from the accent.
RAMP = CFG.get("ramp") or [mix("#050806", ACCENT, t) for t in (0.3, 0.5, 0.7, 0.88)] + [ACCENT, mix(ACCENT, "#ffffff", 0.45)]


def fetch(url, cache_name):
    """Download url (cached in .cache/ so the script still works offline)."""
    CACHE.mkdir(exist_ok=True)
    path = CACHE / cache_name
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "readme-generator"})
        with urllib.request.urlopen(req, timeout=15) as r:
            path.write_bytes(r.read())
    except Exception as e:  # offline: fall back to the cached copy
        if not path.exists():
            raise SystemExit(f"Could not download {url}: {e}")
        print(f"(offline, using cached {cache_name})")
    return path.read_bytes()


class Delays:
    """Collects animation delays and turns them into a few shared CSS classes."""

    def __init__(self, step=0.02):
        self.step, self.used = step, set()

    def cls(self, t):
        k = max(0, round(t / self.step))
        self.used.add(k)
        return f"t{k}"

    def css(self):
        return "".join(f".t{k}{{animation-delay:{k * self.step:.2f}s}}" for k in sorted(self.used))


FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "10101", "11001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    ".": ["00000", "00000", "00000", "00000", "00000", "00000", "00100"],
    "_": ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    " ": ["00000"] * 7,
}


# ---------------------------------------------------------------- avatar pixels
def avatar_pixels(n):
    """Return {(x, y): (r, g, b)} for the visible (non-background) cells of the avatar."""
    from PIL import Image, ImageOps

    photo = CFG.get("photo", "github")
    if photo == "github":
        data = fetch(f"https://github.com/{CFG['username']}.png?size=460", "avatar.png")
        img = Image.open(io.BytesIO(data))
    else:
        img = Image.open(ROOT / photo)
    img = ImageOps.exif_transpose(img).convert("RGBA")
    w, h = img.size
    s = min(w, h)
    img = img.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    small = img.resize((n, n), Image.BOX)
    px = small.load()

    # Remove a flat background: flood-fill from the border through cells close to the border colour.
    border = [px[x, y] for x in range(n) for y in (0, n - 1)] + [px[x, y] for y in range(n) for x in (0, n - 1)]
    bg = tuple(sorted(c[i] for c in border)[len(border) // 2] for i in range(3))
    tol = CFG.get("background_tolerance", 70)

    def is_bg(x, y):
        r, g, b, a = px[x, y]
        return a < 40 or ((r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (b - bg[2]) ** 2) ** 0.5 < tol

    removed, stack = set(), [(x, y) for x in range(n) for y in (0, n - 1)] + [(x, y) for y in range(n) for x in (0, n - 1)]
    while CFG.get("remove_background", True) and stack:
        x, y = stack.pop()
        if (x, y) in removed or not (0 <= x < n and 0 <= y < n) or not is_bg(x, y):
            continue
        removed.add((x, y))
        stack += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return {(x, y): px[x, y][:3] for y in range(n) for x in range(n) if (x, y) not in removed}


# ---------------------------------------------------------------- header.svg
DROP_CSS = (
    "@keyframes drop{0%{opacity:0;transform:translateX(-26px) scale(.4)}65%{opacity:1;transform:translateX(2px) scale(1.1)}100%{opacity:1;transform:none}}"
    ".b{opacity:0;transform-box:fill-box;transform-origin:center;animation:drop .32s cubic-bezier(.3,.7,.4,1) forwards}"
)


SCRAMBLE_CSS = (
    # every block starts at a random spot with a borrowed colour, flickers, then glides home
    ".s{transform:translate(var(--x),var(--y));fill:var(--c);"
    "animation:home .95s cubic-bezier(.7,0,.2,1) var(--t) forwards,flk .16s steps(1) 0s var(--n),in .3s ease-out var(--a) backwards}"
    "@keyframes home{0%{transform:translate(var(--x),var(--y));fill:var(--c)}100%{transform:translate(0,0);fill:var(--f)}}"
    "@keyframes flk{0%{opacity:1}50%{opacity:.35}}"
    "@keyframes in{0%{opacity:0}100%{opacity:1}}"
    ".lock{animation:lock .5s ease-out var(--t)}"
    "@keyframes lock{0%{filter:brightness(1)}35%{filter:brightness(1.9)}100%{filter:brightness(1)}}"
)


def block_rect(cx, cy, unit, fill, start_fill, sx, sy, appear_at, home_at):
    """One block: shows up at (sx, sy) with a borrowed colour at appear_at, flickers, glides home at home_at."""
    n = max(1, int(home_at / 0.16))
    return (
        f'<rect class="s" x="{cx * unit}" y="{cy * unit}" width="{unit - 1}" height="{unit - 1}" '
        f'style="--x:{(sx - cx) * unit}px;--y:{(sy - cy) * unit}px;--c:{start_fill};--f:{fill};'
        f'--t:{home_at:.2f}s;--n:{n};--a:{appear_at:.2f}s"/>'
    )


def build_header():
    """Timeline (like the reference): static sweeps in left to right across the whole card,
    the avatar assembles first, then the name resolves one letter at a time while the
    letters still to come stay scrambled in place."""
    rnd = random.Random(7)
    W, H, pad = 840, 300, 22
    parts = []
    style_mode = CFG.get("avatar_style", "mono")
    T = CFG.get("timing", {})
    sweep = T.get("static_sweep", 0.9)        # seconds for the static to fill in across the card
    av_start = T.get("avatar_start", 0.9)     # avatar starts assembling
    av_spread = T.get("avatar_spread", 1.4)   # ...over this many seconds
    letter_gap = T.get("letter_gap", 0.6)     # seconds between one letter resolving and the next
    w = max(0.0, min(1.0, CFG.get("randomness", 7) / 10))  # 0 = clean left-to-right, 10 = fully random
    HOME = 0.95  # duration of the glide home (matches SCRAMBLE_CSS)

    def appear_time(px):  # px = x position on the card -> when the static reaches it
        return 0.05 + sweep * 0.85 * px / W + rnd.uniform(0, sweep * 0.15)

    # ---- avatar (left)
    n, cell = 36, 7
    size = n * cell
    ox, oy = pad + 2, (H - size) // 2
    cells = avatar_pixels(n)
    lum = {k: (0.299 * r + 0.587 * g + 0.114 * b) / 255 for k, (r, g, b) in cells.items()}
    lo, hi = min(lum.values()), max(lum.values())
    fills = {}
    for (x, y), rgb in cells.items():
        if style_mode == "color":
            fills[(x, y)] = "#%02x%02x%02x" % rgb
        else:
            v = (lum[(x, y)] - lo) / max(1e-6, hi - lo)
            fills[(x, y)] = RAMP[min(len(RAMP) - 1, int(v * len(RAMP)))]
    palette = list(fills.values())
    rects, av_end = [], 0
    for (x, y), fill in fills.items():
        sx, sy = rnd.randrange(n), rnd.randrange(n)
        t = av_start + av_spread * ((1 - w) * x / (n - 1) + w * rnd.random())
        av_end = max(av_end, t + HOME)
        rects.append(block_rect(x, y, cell, fill, rnd.choice(palette), sx, sy, appear_time(ox + sx * cell), t))
    parts.append(f'<g transform="translate({ox},{oy})"><g class="lock" style="--t:{av_end - .1:.2f}s">{"".join(rects)}</g>'
                 f'<g clip-path="url(#pc)"><rect class="scan" style="animation-delay:{av_end + .3:.2f}s" y="-40" width="{size}" height="26" fill="url(#sg)"/></g></g>')

    # ---- pixel name (right): each letter scrambled inside its own slot, resolved one by one
    name = "".join(ch if ch in FONT else " " for ch in CFG["display_name"].upper())
    area_x = ox + size + 30
    area_w = W - area_x - pad
    cols = len(name) * 6 - 1
    sub = 2  # each font pixel = 2x2 textured blocks
    blk = max(4, min(14, area_w // (cols * sub)))
    text_w, text_h = cols * sub * blk, 7 * sub * blk
    nx = area_x + (area_w - text_w) // 2
    ny = (H - text_h) // 2 - 14
    shades = [RAMP[k] for k in (2, 3, 3, 4, 4, 4, 5)]
    parts.append(f'<g transform="translate({nx},{ny})">')
    first_letter = av_end - 0.35
    letter_idx, done = 0, av_end
    for i, ch in enumerate(name):
        if ch == " ":
            continue
        x0, x1 = i * 6 * sub, (i * 6 + 5) * sub - 1   # this letter's slot, in blocks
        t0 = first_letter + letter_idx * letter_gap
        letter_end, lrects = t0, []
        for gy, row in enumerate(FONT[ch]):
            for gx, bit in enumerate(row):
                if bit != "1":
                    continue
                for ssy in range(sub):
                    for ssx in range(sub):
                        cx, cy = (i * 6 + gx) * sub + ssx, gy * sub + ssy
                        sx = rnd.randint(max(0, x0 - 1), min(cols * sub - 1, x1 + 1))
                        sy = rnd.randrange(7 * sub)
                        t = t0 + rnd.uniform(0, 0.3)
                        letter_end = max(letter_end, t + HOME)
                        lrects.append(block_rect(cx, cy, blk, rnd.choice(shades), rnd.choice(shades), sx, sy,
                                                 appear_time(nx + sx * blk), t))
        parts.append(f'<g class="lock" style="--t:{letter_end - .1:.2f}s">{"".join(lrects)}</g>')
        done = max(done, letter_end)
        letter_idx += 1
    parts.append("</g>")

    # ---- prompt line, typed after everything has locked in
    done += 0.2
    handle = f"@{CFG['username']}"
    line = f"~ $ whoami {handle}"
    ty = ny + text_h + 40
    tw = len(line) * 8.0
    parts.append(f'<clipPath id="tc"><rect x="{nx}" y="{ty - 16}" width="0" height="24">'
                 f'<animate attributeName="width" to="{tw + 4:.0f}" begin="{done:.2f}s" dur="{len(line) * .045:.2f}s" fill="freeze"/></rect></clipPath>')
    parts.append(
        f'<text clip-path="url(#tc)" x="{nx}" y="{ty}" textLength="{tw:.1f}" lengthAdjust="spacing" font-family="{MONO}" font-size="14" fill="{DIM}" xml:space="preserve">'
        f'<tspan fill="{ACCENT}">~</tspan> $ whoami <tspan fill="{TEXT}">{escape(handle)}</tspan></text>'
    )
    parts.append(f'<rect x="{nx}" y="{ty - 12}" width="8" height="15" fill="{ACCENT}" opacity="0">'
                 f'<set attributeName="opacity" to="1" begin="{done:.2f}s"/>'
                 f'<animate attributeName="x" from="{nx}" to="{nx + tw + 4:.0f}" begin="{done:.2f}s" dur="{len(line) * .045:.2f}s" fill="freeze"/>'
                 f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" begin="{done + len(line) * .045:.2f}s" repeatCount="indefinite"/></rect>')

    style = (
        SCRAMBLE_CSS
        + "@keyframes scan{0%{transform:translateY(0)}100%{transform:translateY(" + str(size + 60) + "px)}}"
        + ".scan{animation:scan 4.5s linear infinite}"
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
<clipPath id="pc"><rect width="{size}" height="{size}"/></clipPath>
<linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity="0"/><stop offset=".8" stop-color="{ACCENT}" stop-opacity=".15"/><stop offset="1" stop-color="#fff" stop-opacity=".3"/></linearGradient>
</defs>
<style>{style}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{CARD}" stroke="{BORDER}"/>
{"".join(parts)}
</svg>'''
    (ASSETS / "header.svg").write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------- section label
def label(x, y, title, cmd):
    return (
        f'<rect x="{x}" y="{y - 10}" width="10" height="10" rx="2" fill="{ACCENT}"/>'
        f'<text x="{x + 18}" y="{y}" font-family="{MONO}" font-size="14" font-weight="700" fill="{TEXT}" xml:space="preserve">{escape(title)}'
        f'<tspan font-weight="400" fill="{DIM}">  {escape(cmd)}</tspan></text>'
    )


# ---------------------------------------------------------------- gitlog.svg
def build_gitlog():
    """Commits appear one at a time: the dot lands, the line types out with a moving
    cursor, the date fades in, then the graph line grows down to the next commit."""
    commits = CFG["commits"]
    W, top, row, gx = 840, 66, 36, 40
    H = top + row * len(commits) + 14
    start, per = 0.5, 1.15
    tx = gx + 22
    parts = [label(24, 34, "about", "git log --graph")]
    edge = mix(CARD, ACCENT, .5)

    for i, c in enumerate(commits):
        y = top + row * i + 4
        t = start + per * i
        head = c.get("head")
        msg = c["message"]
        n_chars = len(c["hash"]) + 1 + (15 if head else 0) + len(msg)
        tw = n_chars * CHAR_W
        type_dur = min(0.75, max(0.35, n_chars * 0.011))
        t_type = t + 0.18

        # graph edge down to the next commit, drawn once this commit is in
        if i < len(commits) - 1:
            L = row
            parts.append(f'<line x1="{gx}" y1="{y}" x2="{gx}" y2="{y + L}" stroke="{edge}" stroke-width="2" stroke-dasharray="{L}" stroke-dashoffset="{L}">'
                         f'<animate attributeName="stroke-dashoffset" to="0" begin="{t + per - .3:.2f}s" dur=".3s" fill="freeze"/></line>')
        # dot
        if head:
            parts.append(f'<circle cx="{gx}" cy="{y}" r="7" fill="none" stroke="{ACCENT}" stroke-width="1.5" opacity="0">'
                         f'<animate attributeName="r" values="7;17" dur="1.8s" begin="{t + .4:.2f}s" repeatCount="indefinite"/>'
                         f'<animate attributeName="opacity" values=".9;0" dur="1.8s" begin="{t + .4:.2f}s" repeatCount="indefinite"/></circle>')
        r, fill, stroke = (6, CARD, f' stroke="{ACCENT}" stroke-width="2.5"') if head else (5, ACCENT, "")
        parts.append(f'<circle cx="{gx}" cy="{y}" r="0" fill="{fill}"{stroke}>'
                     f'<animate attributeName="r" values="0;{r * 1.6};{r}" dur=".3s" begin="{t:.2f}s" fill="freeze"/></circle>')
        # typed line
        parts.append(f'<clipPath id="c{i}"><rect x="{tx}" y="{y - 14}" width="0" height="26">'
                     f'<animate attributeName="width" to="{tw + 6:.0f}" begin="{t_type:.2f}s" dur="{type_dur:.2f}s" fill="freeze"/></rect></clipPath>')
        parts.append(
            f'<text clip-path="url(#c{i})" x="{tx}" y="{y + 5}" textLength="{tw:.1f}" lengthAdjust="spacing" font-family="{MONO}" font-size="13.5" fill="{TEXT}" xml:space="preserve">'
            f'<tspan fill="{mix(ACCENT, "#ffffff", .25)}">{escape(c["hash"])}</tspan> '
            + (f'<tspan fill="{ACCENT}" font-weight="700">(HEAD -&gt; main)</tspan> ' if head else "")
            + f'{escape(msg)}</text>'
        )
        # cursor that follows the typing; it stays blinking on the last commit
        last = i == len(commits) - 1
        cur = (f'<rect x="{tx}" y="{y - 9}" width="8" height="15" fill="{ACCENT}" opacity="0">'
               f'<set attributeName="opacity" to="1" begin="{t_type:.2f}s"/>'
               f'<animate attributeName="x" to="{tx + tw + 4:.0f}" begin="{t_type:.2f}s" dur="{type_dur:.2f}s" fill="freeze"/>')
        if last:
            cur += (f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" '
                    f'begin="{t_type + type_dur:.2f}s" repeatCount="indefinite"/>')
        else:
            cur += f'<set attributeName="opacity" to="0" begin="{t + per:.2f}s"/>'
        parts.append(cur + "</rect>")
        # date
        if c.get("when"):
            parts.append(f'<text x="{W - 24}" y="{y + 5}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{DIM}" opacity="0">{escape(c["when"])}'
                         f'<animate attributeName="opacity" to="1" begin="{t_type + type_dur:.2f}s" dur=".3s" fill="freeze"/></text>')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{CARD}" stroke="{BORDER}"/>
{"".join(parts)}
</svg>'''
    (ASSETS / "gitlog.svg").write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------- stack.svg
def build_stack():
    """Tech icons (from skillicons.dev, embedded so nothing loads at view time) drop in one by one."""
    ids = [s.strip() for s in CFG["stack"].split(",") if s.strip()]
    W, size, gap = 840, 48, 14
    per_line = (W - 48 + gap) // (size + gap)
    rows = (len(ids) + per_line - 1) // per_line
    H = 64 + rows * (size + gap) + 8
    delays = Delays()
    parts = [label(24, 34, "stack", f"ls ~/stack | wc -l   {len(ids)}")]
    i = 0
    for ident in ids:
        data = fetch(f"https://skillicons.dev/icons?i={ident}&theme=dark", f"icon-{ident}.svg")
        if len(data) < 400:
            print(f"Skipping '{ident}': skillicons.dev has no icon with that name (see skillicons.dev for the list)")
            continue
        uri = "data:image/svg+xml;base64," + base64.b64encode(data).decode()
        r, c = divmod(i, per_line)
        in_row = min(per_line, len(ids) - r * per_line)
        x0 = (W - (in_row * (size + gap) - gap)) // 2
        x, y = x0 + c * (size + gap), 58 + r * (size + gap)
        parts.append(f'<image class="b {delays.cls(0.4 + i * 0.16)}" x="{x}" y="{y}" width="{size}" height="{size}" href="{uri}"/>')
        i += 1
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>{DROP_CSS}{delays.css()}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{CARD}" stroke="{BORDER}"/>
{"".join(parts)}
</svg>'''
    (ASSETS / "stack.svg").write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------- stats.svg
PIXEL_ICONS = {
    "stars": ["0001000", "0011100", "1111111", "0111110", "0011100", "0110110", "1100011"],
    "repos": ["1110000", "1111111", "1000001", "1000001", "1000001", "1000001", "1111111"],
    "followers": ["0011100", "0111110", "0111110", "0011100", "0000000", "0111110", "1111111"],
    "commits": ["0001000", "0001000", "0011100", "1110111", "0011100", "0001000", "0001000"],
}


def github_json(path):
    """GitHub REST call. Uses GITHUB_TOKEN when set (as in the GitHub Action), anonymous otherwise."""
    import os
    headers = {"User-Agent": "readme-generator", "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def fetch_stats():
    """Live numbers from GitHub, cached in .cache/stats.json for offline runs."""
    from datetime import date
    user = CFG["username"]
    cache = CACHE / "stats.json"
    try:
        profile = github_json(f"/users/{user}")
        stars, page = 0, 1
        while True:
            repos = github_json(f"/users/{user}/repos?per_page=100&type=owner&page={page}")
            stars += sum(r["stargazers_count"] for r in repos if not r["fork"])
            if len(repos) < 100:
                break
            page += 1
        year = date.today().year
        # Same number as the "N contributions in YEAR" heading on the profile graph
        # (commits, PRs, issues, reviews; private ones too if shown on the profile).
        import re
        req = urllib.request.Request(f"https://github.com/users/{user}/contributions?from={year}-01-01&to={year}-12-31",
                                     headers={"User-Agent": "readme-generator"})
        with urllib.request.urlopen(req, timeout=20) as r:
            page_html = r.read().decode("utf-8", "replace")
        m = re.search(r"([\d,]+)\s+contributions?\s+in\s+" + str(year), page_html)
        if not m:
            raise ValueError("contribution total not found on the profile graph page")
        commits = int(m.group(1).replace(",", ""))
        stats = {"stars": stars, "repos": profile["public_repos"], "followers": profile["followers"],
                 "commits": commits, "year": year}
        CACHE.mkdir(exist_ok=True)
        cache.write_text(json.dumps(stats), encoding="utf-8")
    except Exception as e:
        if not cache.exists():
            raise SystemExit(f"Could not fetch GitHub stats: {e}")
        print(f"(offline, using cached stats: {e})")
        stats = json.loads(cache.read_text(encoding="utf-8"))
    return stats


def build_stats():
    """Stat tiles in the terminal style: a pixel icon that assembles block by block,
    and a number that rolls up like an odometer."""
    stats = fetch_stats()
    keys = [k for k in CFG.get("stats", ["stars", "repos", "followers", "commits"]) if k in PIXEL_ICONS]
    labels = {"stars": "stars earned", "repos": "public repos", "followers": "followers",
              "commits": "contributions"}
    suffix = {"commits": f"in {stats.get('year', '')}"}   # small dim text after the number
    W, gap, side = 840, 14, 24
    tile_w = (W - 2 * side - gap * (len(keys) - 1)) / len(keys)
    tile_h, top = 104, 54
    H = top + tile_h + 20
    fs, lh = 34, 42            # number font size and odometer line height
    dw = fs * 0.6              # monospace digit width
    px = 4                     # icon pixel size
    rnd = random.Random(3)

    style = (
        "@keyframes pop{0%{opacity:0;transform:scale(.2)}70%{opacity:1;transform:scale(1.3)}100%{opacity:1;transform:none}}"
        ".px{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .3s ease-out forwards}"
        ".roll{animation:roll 1.8s cubic-bezier(.15,.85,.25,1) forwards}"
        "@keyframes roll{from{transform:translateY(0)}to{transform:translateY(var(--to))}}"
        "@keyframes fade{from{opacity:0}to{opacity:1}}"
        ".lbl{opacity:0;animation:fade .4s ease-out forwards}"
    )
    parts = [label(24, 34, "stats", f"gh api users/{CFG['username']}"), "<defs>"]
    body = []
    for i, k in enumerate(keys):
        x = side + i * (tile_w + gap)
        y = top
        t0 = 0.3 + i * 0.25
        body.append(f'<rect x="{x:.1f}" y="{y}" width="{tile_w:.1f}" height="{tile_h}" rx="8" fill="{mix(CARD, ACCENT, .04)}" stroke="{BORDER}"/>')
        # pixel icon, top-left of the tile
        ix, iy = x + 16, y + 16
        for gy, row in enumerate(PIXEL_ICONS[k]):
            for gx, bit in enumerate(row):
                if bit == "1":
                    d = t0 + (gx + rnd.random() * 3) * 0.04
                    body.append(f'<rect class="px" style="animation-delay:{d:.2f}s" x="{ix + gx * px}" y="{iy + gy * px}" '
                                f'width="{px - .6}" height="{px - .6}" fill="{RAMP[rnd.choice([3, 4, 4, 5])]}"/>')
        body.append(f'<text class="lbl" style="animation-delay:{t0 + .3:.2f}s" x="{ix + 7 * px + 10}" y="{iy + 21}" '
                    f'font-family="{MONO}" font-size="12" fill="{DIM}">{escape(labels[k])}</text>')
        # odometer number, bottom-left of the tile
        digits = str(stats.get(k, 0))
        nx, ny = x + 16, y + 56           # top of the number window
        parts.append(f'<clipPath id="w{i}"><rect x="{nx}" y="{ny}" width="{dw * len(digits) + 4:.1f}" height="{lh}"/></clipPath>')
        body.append(f'<g clip-path="url(#w{i})">')
        for j, ch in enumerate(digits):
            spins = 1 + j                               # right-most digits spin more, like a real counter
            stop = spins * 10 + int(ch)
            col = "".join(
                f'<text x="{nx + j * dw:.1f}" y="{ny + lh * (n + 1) - 10}" font-family="{MONO}" font-size="{fs}" '
                f'font-weight="700" fill="{ACCENT}">{n % 10}</text>'
                for n in range(stop + 1)
            )
            delay = t0 + 0.2 + j * 0.08
            body.append(f'<g class="roll" style="--to:{-stop * lh}px;animation-delay:{delay:.2f}s">{col}</g>')
        body.append("</g>")
        if k in suffix:
            body.append(f'<text class="lbl" style="animation-delay:{t0 + 1.6:.2f}s" x="{nx + dw * len(digits) + 10:.1f}" y="{ny + lh - 10}" '
                        f'font-family="{MONO}" font-size="12" fill="{DIM}">{escape(suffix[k])}</text>')
    parts.append("</defs>")
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>{style}</style>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{CARD}" stroke="{BORDER}"/>
{"".join(parts)}{"".join(body)}
</svg>'''
    (ASSETS / "stats.svg").write_text(svg, encoding="utf-8")


# ---------------------------------------------------------------- README.md + preview
def build_readme():
    readme = f'''<p align="center">
  <img src="./assets/header.svg" width="100%" alt="{escape(CFG["display_name"])}" />
</p>

<p align="center">
  <img src="./assets/gitlog.svg" width="100%" alt="Recent activity" />
</p>

<p align="center">
  <img src="./assets/stats.svg" width="100%" alt="GitHub stats" />
</p>

<p align="center">
  <img src="./assets/stack.svg" width="100%" alt="Tech stack" />
</p>
'''
    (ROOT / "README.md").write_text(readme, encoding="utf-8")

    preview = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>README preview</title>
<style>
  body{{margin:0;background:#010409;color:#e6edf3;font:14px -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif}}
  .frame{{max-width:896px;margin:32px auto 12px;border:1px solid #30363d;border-radius:6px;background:#0d1117}}
  .bar{{padding:12px 16px;border-bottom:1px solid #30363d;font:12px ui-monospace,Consolas,monospace;color:#8b949e}}
  .md{{padding:24px 32px}} .md p{{margin:0 0 16px}} img{{max-width:100%}}
  .tip{{max-width:896px;margin:0 auto 32px;color:#8b949e;font-size:12px}}
</style></head><body>
<div class="frame"><div class="bar">{escape(CFG["username"])} / README.md</div><div class="md">
{readme}
</div></div>
<p class="tip">Reload the page (Ctrl+R) to replay the animations.</p>
</body></html>'''
    (ROOT / "preview.html").write_text(preview, encoding="utf-8")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    old = ASSETS / "stack-title.svg"
    if old.exists():
        old.unlink()
    build_header()
    build_gitlog()
    build_stats()
    build_stack()
    build_readme()
    print("Generated assets/header.svg, assets/gitlog.svg, assets/stats.svg, assets/stack.svg, README.md, preview.html")
