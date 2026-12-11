"""Builds the profile README's cards: a light and a dark SVG of each, with the fonts embedded.

Edit the text in this file, then from the repo root:
    npm i --no-save @fontsource/syne @fontsource/inter
    pip install fonttools brotli
    python3 scripts/build-assets.py assets
"""
import base64, io, math, os, sys
from fontTools.ttLib import TTFont
from fontTools import subset

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
os.makedirs(OUT, exist_ok=True)
FS = os.environ.get("FONTSOURCE_DIR", "node_modules/@fontsource")
FONTS = {
    ("Syne", 800): f"{FS}/syne/files/syne-latin-800-normal.woff2",
    ("Syne", 700): f"{FS}/syne/files/syne-latin-700-normal.woff2",
    ("Inter", 400): f"{FS}/inter/files/inter-latin-400-normal.woff2",
    ("Inter", 500): f"{FS}/inter/files/inter-latin-500-normal.woff2",
    ("Inter", 600): f"{FS}/inter/files/inter-latin-600-normal.woff2",
}
_tt = {}
def tt(key):
    if key not in _tt:
        f = TTFont(FONTS[key]); _tt[key] = (f, f.getBestCmap(), f["hmtx"].metrics, f["head"].unitsPerEm)
    return _tt[key]

def width(s, fam, wt, size, ls=0.0):
    f, cmap, hm, upm = tt((fam, wt))
    w = 0
    for ch in s:
        g = cmap.get(ord(ch)) or cmap.get(ord("?"))
        w += hm[g][0]
    return w * size / upm + ls * size * len(s)

def fit(s, fam, wt, size, maxw):
    while width(s, fam, wt, size) > maxw and size > 8: size -= 0.5
    return size

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

THEMES = {
    "light": dict(page="#ffffff", bg="#f7f6f2", card="#ffffff", ink="#121212", mute="#5f5c57", line="#e4e0d8",
                  acc="#ff5a36", soft="#ffe4dc", inv="#121212", oninv="#f5f4f0", invmute="#b9b5ad", invline="#3a3936",
                  chip="#f1efe9", green="#16a34a", greenbg="#dcfce7", white="#ffffff"),
    "dark": dict(page="#0d1117", bg="#141414", card="#1b1b1b", ink="#f2f0ea", mute="#a29f99", line="#2c2c2c",
                 acc="#ff5a36", soft="#3a1d15", inv="#f2f0ea", oninv="#121212", invmute="#5f5c57", invline="#d6d2c9",
                 chip="#232323", green="#22c55e", greenbg="#12301d", white="#ffffff"),
}

class SVG:
    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.parts, self.css, self.used = [], [], {}
    def add(self, s): self.parts.append(s)
    def text(self, x, y, s, fam="Inter", wt=400, size=16, fill="ink", anchor="start", cls="", extra=""):
        self.used.setdefault((fam, wt), set()).update(s)
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        c = f' class="{cls}"' if cls else ""
        return f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-weight="{wt}" font-size="{size}" fill="var(--{fill})"{a}{c}{extra}>{esc(s)}</text>'
    def t(self, *a, **k): self.add(self.text(*a, **k))
    def missing(self):
        out = {}
        for k, chars in self.used.items():
            cm = tt(k)[1]
            m = [c for c in chars if ord(c) not in cm and c != " "]
            if m: out[k] = m
        return out
    def render(self, theme):
        p = THEMES[theme]
        faces = []
        for (fam, wt), chars in sorted(self.used.items()):
            f = TTFont(FONTS[(fam, wt)])
            o = subset.Options(); o.flavor = "woff2"; o.layout_features = ["kern", "liga"]
            sub = subset.Subsetter(o); sub.populate(text="".join(chars) + " "); sub.subset(f)
            b = io.BytesIO(); f.flavor = "woff2"; f.save(b)
            faces.append(f"@font-face{{font-family:'{fam}';font-weight:{wt};src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format('woff2')}}")
        vars_ = ";".join(f"--{k}:{v}" for k, v in p.items())
        css = "\n".join(faces) + f"\nsvg{{{vars_}}}\n" + "\n".join(self.css) + \
            "\n@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.title)}">'
                f'<title>{esc(self.title)}</title><style>{css}</style>' + "".join(self.parts) + "</svg>")
    def save(self, name):
        if self.missing(): print("MISSING", name, self.missing())
        for th in THEMES:
            open(f"{OUT}/{name}-{th}.svg", "w").write(self.render(th))

def wrap(s, fam, wt, size, maxw):
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if width(t, fam, wt, size) <= maxw: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def chips(svg, x, y, items, maxw, size=14, h=30, gap=8, style="outline", dark=None):
    """Lays out pill chips; returns the y below the last row."""
    cx, cy = x, y
    dark = dark or set()
    for it in items:
        tw = width(it, "Inter", 500, size) + 26
        if cx + tw > x + maxw and cx > x:
            cx, cy = x, cy + h + gap
        if style == "outline":
            svg.add(f'<rect x="{cx:.1f}" y="{cy}" width="{tw:.1f}" height="{h}" rx="{h/2}" fill="none" stroke="var(--line)"/>')
            svg.t(cx + 13, cy + h / 2 + size * 0.36, it, wt=500, size=size, fill="mute")
        elif style == "inv":
            svg.add(f'<rect x="{cx:.1f}" y="{cy}" width="{tw:.1f}" height="{h}" rx="{h/2}" fill="none" stroke="var(--invline)"/>')
            svg.t(cx + 13, cy + h / 2 + size * 0.36, it, wt=500, size=size, fill="oninv")
        else:  # skill chip
            d = it in dark
            svg.add(f'<rect x="{cx:.1f}" y="{cy}" width="{tw:.1f}" height="{h}" rx="9" fill="var(--{"inv" if d else "chip"})" stroke="var(--{"inv" if d else "line"})"/>')
            svg.t(cx + 13, cy + h / 2 + size * 0.36, it, wt=500, size=size, fill="oninv" if d else "ink")
        cx += tw + gap
    return cy + h

def blob_path(cx, cy, r, seed, n=8):
    import random
    rnd = random.Random(seed)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r * (0.82 + 0.3 * rnd.random())
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d + "Z"

def car(x, y, w, color):
    s = w / 120
    return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})">'
            f'<path d="M14 42c0-6 4-10 10-11l14-10c4-3 8-4 13-4h22c6 0 10 2 14 6l9 8c8 1 12 5 12 11v4H14z" fill="{color}"/>'
            '<path d="M44 24l8-5h18l8 8H40z" fill="#ffffff66"/><circle cx="36" cy="46" r="8" fill="#222"/><circle cx="36" cy="46" r="3" fill="#bbb"/>'
            '<circle cx="92" cy="46" r="8" fill="#222"/><circle cx="92" cy="46" r="3" fill="#bbb"/></g>')

ACC = "#ff5a36"

# ---------------------------------------------------------------- banner
def banner():
    W, H = 1000, 440
    s = SVG(W, H, "Albion Hakiu, full-stack developer. PERN stack, Software Systems Engineering student at UBT in Ferizaj, Kosovo. Open to internships and junior roles.")
    s.css += [
        ".up{animation:up 1s cubic-bezier(.2,.8,.2,1)}.d2{animation-duration:1.15s}",
        "@keyframes up{from{transform:translateY(110px)}}",
        ".fade{animation:fade 1s ease}@keyframes fade{from{opacity:0;transform:translateY(10px)}}",
        ".rot{animation:rot 9s infinite both}.r2,.r3{opacity:0}.r2{animation-delay:3s}.r3{animation-delay:6s}",
        "@keyframes rot{0%{opacity:0;transform:translateY(16px)}4%,30%{opacity:1;transform:none}34%,100%{opacity:0;transform:translateY(-16px)}}",
        ".float{animation:float 7s ease-in-out infinite}.f2{animation-delay:-3.5s}@keyframes float{50%{transform:translateY(-12px)}}",
        ".ping{animation:ping 2s infinite;transform-box:fill-box;transform-origin:center}@keyframes ping{0%{opacity:.6;transform:scale(1)}80%,100%{opacity:0;transform:scale(2.6)}}",
        ".bk{animation:bk 7.8s infinite both}.av{animation:av 7.8s infinite both}.dim{animation:dim 7.8s infinite both}",
        "@keyframes bk{0%,4%{opacity:0}6%,31%{opacity:1}33%,100%{opacity:0}}@keyframes av{0%,4%{opacity:1}6%,31%{opacity:0}33%,100%{opacity:1}}",
        "@keyframes dim{0%,4%{opacity:1}6%,31%{opacity:.55}33%,100%{opacity:1}}",
    ]
    s.add(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="24" fill="var(--bg)" stroke="var(--line)"/>')
    # status pill
    pill = "Open to internships and junior roles"
    pw = width(pill, "Inter", 600, 15) + 52
    s.add(f'<rect x="48" y="44" width="{pw:.1f}" height="36" rx="18" fill="var(--card)" stroke="var(--line)"/>')
    s.add('<circle cx="68" cy="62" r="5" fill="var(--green)"/><circle cx="68" cy="62" r="5" fill="var(--green)" class="ping"/>')
    s.t(84, 67.5, pill, wt=600, size=15)
    # name
    s.add('<clipPath id="c1"><rect x="40" y="96" width="560" height="104"/></clipPath><clipPath id="c2"><rect x="40" y="196" width="560" height="104"/></clipPath>')
    s.add(f'<g clip-path="url(#c1)"><g class="up">{s.text(46, 182, "Albion", "Syne", 800, 100)}</g></g>')
    s.add(f'<g clip-path="url(#c2)"><g class="up d2">{s.text(46, 282, "Hakiu", "Syne", 800, 100, fill="acc")}</g></g>')
    # role with rotating phrase
    lead = "Full-stack developer building"
    lw = width(lead + " ", "Inter", 500, 21)
    g = '<g class="fade">' + s.text(48, 336, lead, wt=500, size=21)
    for i, ph in enumerate(["APIs that scale", "interfaces people use", "apps that ship"]):
        g += f'<g class="rot r{i+1}">' + s.text(48 + lw, 336, ph, wt=600, size=21, fill="acc") + "</g>"
    g += s.text(48, 372, "PERN stack · Software Systems Engineering at UBT · Kosovo", size=15.5, fill="mute") + "</g>"
    s.add(g)
    # right: blob + windows
    bl = [blob_path(800, 215, 150, k) for k in (3, 11, 27)]
    s.add(f'<path d="{bl[0]}" fill="var(--acc)"><animate attributeName="d" values="{bl[0]};{bl[1]};{bl[2]};{bl[0]}" dur="16s" repeatCount="indefinite" calcMode="spline" keySplines=".45 0 .55 1;.45 0 .55 1;.45 0 .55 1"/></path>')
    wx, wy, ww, wh = 600, 92, 318, 224
    win = f'<g class="float"><rect x="{wx+4}" y="{wy+10}" width="{ww}" height="{wh}" rx="16" fill="#000" opacity=".18"/>'
    win += f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="16" fill="var(--card)" stroke="var(--line)"/>'
    win += f'<path d="M{wx} {wy+34}h{ww}" stroke="var(--line)"/>'
    for i in range(3):
        win += f'<circle cx="{wx+18+i*13}" cy="{wy+17}" r="4.5" fill="var(--line)"/>'
    win += s.text(wx + 66, wy + 21.5, "qirapro.com", size=12, fill="mute")
    win += f'<rect x="{wx+14}" y="{wy+46}" width="104" height="26" rx="8" fill="var(--bg)"/>' + s.text(wx + 22, wy + 63, "Prishtina Airport", size=11.5, fill="mute")
    win += f'<rect x="{wx+124}" y="{wy+46}" width="98" height="26" rx="8" fill="var(--bg)"/>' + s.text(wx + 132, wy + 63, "Fri to Mon", size=11.5, fill="mute")
    win += f'<rect x="{wx+228}" y="{wy+46}" width="76" height="26" rx="8" fill="var(--acc)"/>' + s.text(wx + 266, wy + 63, "Search", wt=600, size=11.5, fill="white", anchor="middle")
    cars = [("VW Golf 8", "€38/day", ACC), ("Octavia", "€42/day", "#4b6bfb"), ("Clio", "€29/day", "#9aa3ad")]
    cw = 92
    for i, (n, pr, col) in enumerate(cars):
        cx, cy = wx + 14 + i * (cw + 8), wy + 84
        dly = f' style="animation-delay:{i*2.6}s"'
        win += f'<g class="dim"{dly}><rect x="{cx}" y="{cy}" width="{cw}" height="126" rx="11" fill="none" stroke="var(--line)"/>'
        win += f'<rect x="{cx+7}" y="{cy+7}" width="{cw-14}" height="44" rx="7" fill="var(--bg)"/>' + car(cx + 9, cy + 9, cw - 18, col)
        win += s.text(cx + 8, cy + 70, n, wt=600, size=12) + s.text(cx + 8, cy + 87, pr, size=11.5, fill="mute") + "</g>"
        win += f'<g class="av"{dly}><rect x="{cx+8}" y="{cy+97}" width="60" height="19" rx="9.5" fill="var(--greenbg)"/>' + s.text(cx + 38, cy + 110.5, "Available", wt=600, size=10.5, fill="green", anchor="middle") + "</g>"
        win += f'<g class="bk"{dly}><rect x="{cx+8}" y="{cy+97}" width="72" height="19" rx="9.5" fill="var(--soft)"/>' + s.text(cx + 44, cy + 110.5, "Just booked", wt=600, size=10.5, fill="acc", anchor="middle") + "</g>"
    s.add(win + "</g>")
    px, py, pw2, ph = 868, 250, 112, 164
    ph_ = f'<g class="float f2"><rect x="{px+4}" y="{py+10}" width="{pw2}" height="{ph}" rx="24" fill="#000" opacity=".2"/>'
    ph_ += f'<rect x="{px}" y="{py}" width="{pw2}" height="{ph}" rx="24" fill="var(--inv)"/><rect x="{px+6}" y="{py+6}" width="{pw2-12}" height="{ph-12}" rx="19" fill="var(--card)"/>'
    ph_ += s.text(px + 15, py + 32, "My bookings", "Syne", 800, fit("My bookings", "Syne", 800, 13, pw2 - 30))
    ph_ += f'<circle cx="{px+20}" cy="{py+50}" r="3.5" fill="var(--green)"/><circle cx="{px+20}" cy="{py+50}" r="3.5" fill="var(--green)" class="ping"/>' + s.text(px + 29, py + 54, "Live availability", size=10, fill="mute")
    for i, (a, b) in enumerate([("Golf 8", "Confirmed"), ("Octavia", "Pickup Fri")]):
        ry = py + 66 + i * 40
        ph_ += f'<rect x="{px+14}" y="{ry}" width="{pw2-28}" height="32" rx="9" fill="var(--bg)"/>' + s.text(px + 22, ry + 14, a, wt=600, size=10.5) + s.text(px + 22, ry + 26.5, b, size=9.5, fill="mute")
    s.add(ph_ + "</g>")
    s.save("banner")

# ---------------------------------------------------------------- marquee
def marquee():
    W, H = 1000, 72
    s = SVG(W, H, "Tech I use: PostgreSQL, Express, React, Node.js, Prisma, Redis, Tailwind, Next.js, Cloudflare, Docker, Expo, TypeScript")
    items = ["PostgreSQL", "Express", "React", "Node.js", "Prisma", "Redis", "Tailwind", "Next.js", "Cloudflare", "Docker", "Expo", "TypeScript"]
    x, row = 0, ""
    for it in items:
        row += s.text(x, 46, it, "Syne", 700, 27)
        x += width(it, "Syne", 700, 27) + 26
        row += f'<circle cx="{x:.1f}" cy="37" r="5" fill="var(--acc)"/>'
        x += 26
    L = x
    s.css.append(f".mq{{animation:mq 36s linear infinite}}@keyframes mq{{to{{transform:translateX(-{L:.1f}px)}}}}")
    s.add(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="18" fill="var(--bg)" stroke="var(--line)"/>')
    s.add(f'<clipPath id="mc"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17"/></clipPath><g clip-path="url(#mc)"><g class="mq"><g transform="translate(28 0)">{row}<g transform="translate({L:.1f} 0)">{row}</g><g transform="translate({2*L:.1f} 0)">{row}</g></g></g></g>')
    s.save("marquee")

# ---------------------------------------------------------------- headers
def header(name, title, sub):
    W = 1000
    lines = wrap(sub, "Inter", 400, 18, 900) if sub else []
    H = 70 + 28 * len(lines) + 8
    s = SVG(W, H, f"{title}. {sub}")
    s.css.append(".dot{animation:pulse 2.4s ease-in-out infinite;transform-box:fill-box;transform-origin:center}@keyframes pulse{50%{transform:scale(1.35)}}")
    s.t(2, 50, title, "Syne", 800, 46)
    tw = width(title, "Syne", 800, 46)
    s.add(f'<circle cx="{tw+16:.1f}" cy="42" r="7" fill="var(--acc)" class="dot"/>')
    for i, l in enumerate(lines):
        s.t(3, 86 + i * 28, l, size=18, fill="mute")
    s.save(name)

# ---------------------------------------------------------------- QiraPro feature
def qirapro():
    W = 1000
    LW = 630
    pad = 44
    s = SVG(W, 10, "")
    paras = ["Every car rental company in Kosovo in one place, plus cars for sale from dealerships. Customers search, compare and book, with an airport section, saved-search alerts, reviews and messaging. Companies get a dashboard for fleet, bookings, offers and analytics.",
             "Express and PostgreSQL through Prisma, live availability over server-sent events with Redis pub/sub, BullMQ jobs, 2FA for staff, Google sign-in, WebP photos on Cloudflare R2, deployed on Railway."]
    y = pad + 18
    body = []
    body.append(s.text(pad, y, "Lead developer · in active development", wt=600, size=15, fill="acc"))
    body.append(f'<circle cx="{pad + width("Lead developer · in active development", "Inter", 600, 15) + 14:.1f}" cy="{y-5}" r="4.5" fill="var(--acc)" class="ping"/>')
    y += 62
    body.append(s.text(pad - 2, y, "QiraPro", "Syne", 800, 58, fill="oninv"))
    y += 22
    for p in paras:
        for l in wrap(p, "Inter", 400, 17, LW - 2 * pad):
            y += 27; body.append(s.text(pad, y, l, size=17, fill="oninv"))
        y += 10
    s.parts = body
    y = chips(s, pad, y + 8, ["React", "Node.js", "Express", "PostgreSQL", "Prisma", "Redis", "BullMQ", "Expo", "Cloudflare", "Railway", "Docker"], LW - 2 * pad, style="inv")
    # objectives
    steps = [("Booking API", 1), ("Railway deploy", 1), ("R2 storage", 1), ("Admin dashboards", 1), ("Live updates", 1), ("Dealer sales", 1), ("Mobile app, Android testing", 0), ("Public launch", 0)]
    cx, cy, h, gap = pad, y + 18, 32, 8
    for i, (st, done) in enumerate(steps):
        tw = width(st, "Inter", 500, 14) + (46 if done else 26)
        if cx + tw > LW - pad: cx, cy = pad, cy + h + gap
        if done:
            s.add(f'<rect x="{cx:.1f}" y="{cy}" width="{tw:.1f}" height="{h}" rx="16" fill="var(--oninv)" opacity=".1"/>')
            s.add(f'<path d="M{cx+14:.1f} {cy+16}l4 4 8-8" fill="none" stroke="var(--acc)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" class="tick" style="animation-delay:{0.5+i*0.18:.2f}s"/>')
            s.t(cx + 34, cy + 21, st, wt=500, size=14, fill="oninv")
        else:
            s.add(f'<rect x="{cx+.75:.1f}" y="{cy+.75}" width="{tw-1.5:.1f}" height="{h-1.5}" rx="16" fill="none" stroke="var(--acc)" stroke-width="1.5" stroke-dasharray="5 4"/>')
            s.t(cx + 13, cy + 21, st, wt=500, size=14, fill="oninv")
        cx += tw + gap
    H = cy + h + pad
    s.h = H
    s.title = "QiraPro, my main project as lead developer: a car rental and car sales marketplace for Kosovo with a website and a mobile app. 40+ API route modules, 100+ backend test files, 3 languages."
    s.css += [".tick{stroke-dasharray:20;animation:tick .6s ease backwards}@keyframes tick{from{stroke-dashoffset:20}}",
              ".ping{animation:ping 2s infinite;transform-box:fill-box;transform-origin:center}@keyframes ping{0%,100%{opacity:1}50%{opacity:.25}}",
              ".fig{animation:fig .9s cubic-bezier(.2,.8,.2,1)}@keyframes fig{from{transform:translateY(18px)}}"]
    bg = (f'<clipPath id="qc"><rect width="{W}" height="{H}" rx="24"/></clipPath><g clip-path="url(#qc)">'
          f'<rect width="{W}" height="{H}" fill="var(--inv)"/><rect x="{LW}" width="{W-LW}" height="{H}" fill="var(--acc)"/>')
    blob = blob_path(W - 40, H - 30, 120, 5)
    bg += f'<path d="{blob}" fill="#ffffff" opacity=".09"/></g>'
    figs = [("40+", "API route modules"), ("100+", "backend test files"), ("3", "languages: sq, en, de"), ("2", "clients: web and mobile")]
    fg = ""
    rh = 96
    top = (H - 4 * rh) / 2 + 50
    x = LW + 40
    for i, (n, l) in enumerate(figs):
        yy = top + i * rh
        fg += '<g class="fig">' + s.text(x, yy, n, "Syne", 800, 46, fill="white")
        for j, ln in enumerate(wrap(l, "Inter", 500, 15, W - x - 40 - 175)):
            fg += s.text(x + 175, yy - 22 + j * 20, ln, wt=500, size=15, fill="white")
        fg += f'<path d="M{x} {yy+22}h{W-x-40}" stroke="#ffffff" stroke-opacity=".25"/>' if i < 3 else ""
        fg += "</g>"
    s.parts = [bg] + s.parts + [fg]
    s.save("qirapro")

# ---------------------------------------------------------------- cards
def card_layout(c, s=None, W=600, pad=36):
    """Returns height; draws into s when given."""
    y = pad + 14
    if s: s.t(pad, y, c["tag"], wt=600, size=15, fill="acc")
    y += 46
    if s: s.t(pad - 1, y, c["title"], "Syne", 800, fit(c["title"], "Syne", 800, 32, W - 2 * pad))
    y += 8
    for l in wrap(c["body"], "Inter", 400, 17, W - 2 * pad):
        y += 26
        if s: s.t(pad, y, l, size=17)
    y += 20
    if s: y = chips(s, pad, y, c["chips"], W - 2 * pad)
    else:
        dummy = SVG(1, 1, ""); y = chips(dummy, pad, y, c["chips"], W - 2 * pad)
    return y, pad

def cards(name_pairs):
    for row in name_pairs:
        hs = [card_layout(c)[0] for c in row]
        H = max(hs) + 36 + 56
        for c in row:
            W = 600
            s = SVG(W, H, f'{c["title"]}: {c["alt"]}')
            s.add(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="22" fill="var(--card)" stroke="var(--line)"/>')
            card_layout(c, s)
            mx = 36
            for m in c["meta"]:
                link = m.endswith("↗")
                m = m.rstrip(" ↗")
                s.t(mx, H - 36, m, wt=600 if link else 500, size=15.5, fill="ink" if link else "mute")
                mw = width(m, "Inter", 600 if link else 500, 15.5)
                if link:
                    ax, ay = mx + mw + 6, H - 47
                    s.add(f'<path d="M{ax:.1f} {ay+10}l9-9M{ax+2:.1f} {ay+1}h7v7" fill="none" stroke="var(--acc)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
                    mw += 17
                    s.add(f'<rect x="{mx}" y="{H-29}" width="{mw:.1f}" height="2.5" rx="1" fill="var(--acc)"/>')
                mx += mw + 22
            s.save(c["file"])

# ---------------------------------------------------------------- skills
def skills():
    W = 1000
    s = SVG(W, 10, "")
    groups = [("Languages", ["JavaScript", "SQL", "TypeScript", "HTML", "CSS", "PHP"], {"JavaScript", "SQL"}),
              ("Frontend", ["React", "Tailwind CSS", "Vite", "Next.js", "React Router", "Expo / React Native", "i18next"], {"React", "Tailwind CSS"}),
              ("Backend", ["Node.js", "Express", "Prisma", "REST APIs", "Auth, JWT, 2FA", "Hono", "Drizzle", "Zod / Joi"], {"Node.js", "Express", "Prisma"}),
              ("Data and real-time", ["PostgreSQL", "MySQL", "Redis", "Cloudflare D1", "Supabase", "SSE", "Socket.IO", "BullMQ"], {"PostgreSQL"}),
              ("Cloud and ops", ["Cloudflare", "Railway", "Docker", "Vercel", "Render", "Sentry", "Resend", "Linux"], {"Cloudflare", "Railway"}),
              ("Tools and craft", ["Git / GitHub", "VS Code", "Postman", "Claude Code", "Blender", "Layered architecture", "Design patterns"], {"Git / GitHub"})]
    pad = 40
    # bars, left
    bars = [("Backend", "Node, Express, REST, auth", 74), ("Databases", "PostgreSQL, MySQL, Prisma", 70), ("Frontend", "React, Tailwind, Vite", 66),
            ("Cloud and ops", "Railway, Cloudflare, Docker", 48), ("Real-time", "SSE, WebSockets, Redis", 30)]
    BW = 320
    y = pad + 6
    s.t(pad, y, "Where I'm strongest", "Syne", 800, 20)
    y += 16
    for i, (n, d, v) in enumerate(bars):
        y += 30
        s.t(pad, y, n, wt=600, size=15.5)
        s.t(pad + BW, y, d, size=13, fill="mute", anchor="end")
        y += 12
        s.add(f'<rect x="{pad}" y="{y}" width="{BW}" height="10" rx="5" fill="var(--chip)"/>')
        s.add(f'<rect x="{pad}" y="{y}" width="{BW*v/100:.1f}" height="10" rx="5" fill="var(--acc)" class="bar" style="animation-duration:{1.2+i*0.15:.2f}s"/>')
        y += 14
    left_bottom = y
    y += 26
    for l in wrap("Dark chips are what I use every day. The rest I've shipped in at least one project.", "Inter", 400, 14.5, BW):
        s.t(pad, y, l, size=14.5, fill="mute"); y += 21
    y += 6
    s.add(f'<rect x="{pad}" y="{y}" width="{BW}" height="58" rx="14" fill="var(--soft)"/>')
    s.t(pad + 16, y + 24, "Leveling up", "Syne", 800, 15, fill="acc")
    s.t(pad + 16, y + 44, "Docker, Redis, TypeScript", wt=500, size=14.5)
    left_bottom = y + 58
    # groups right, two columns
    gx0 = pad + BW + 50
    colw = (W - pad - gx0 - 30) / 2
    col_y = [pad + 6, pad + 6]
    for i, (gname, items, dark) in enumerate(groups):
        c = i % 2
        x = gx0 + c * (colw + 30)
        yy = col_y[c]
        s.t(x, yy, gname, wt=600, size=14.5, fill="mute")
        yy = chips(s, x, yy + 12, items, colw, size=13.5, h=30, gap=7, style="skill", dark=dark)
        col_y[c] = yy + 30
    H = max(left_bottom, max(col_y) - 30) + pad
    s.parts.insert(0, f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="22" fill="var(--bg)" stroke="var(--line)"/>')
    s.h = H
    s.title = "Skills. Strongest in backend (Node.js, Express, Prisma), databases (PostgreSQL) and frontend (React, Tailwind). Also TypeScript, Next.js, Expo, Redis, Docker, Cloudflare, Railway and more."
    s.css.append(".bar{transform-box:fill-box;transform-origin:left;animation:grow 1.4s cubic-bezier(.2,.8,.2,1)}@keyframes grow{from{transform:scaleX(.05)}}")
    s.save("skills")

# ---------------------------------------------------------------- contact
def contact():
    W, H = 1000, 318
    s = SVG(W, H, "Let's build something good. Open to internships, junior roles and interesting collaborations. albionhakiu@gmail.com")
    s.css.append(".up{animation:up .9s cubic-bezier(.2,.8,.2,1)}.d2{animation-duration:1.05s}@keyframes up{from{transform:translateY(30px)}}")
    s.add(f'<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="24" fill="var(--bg)" stroke="var(--line)"/>')
    s.add(f'<g class="up">{s.text(W/2, 102, "Let’s build", "Syne", 800, 62, anchor="middle")}</g>')
    l2a, l2b = "something ", "good"
    tw = width(l2a + l2b, "Syne", 800, 62)
    x0 = W / 2 - tw / 2
    s.add(f'<g class="up d2">{s.text(x0, 168, l2a, "Syne", 800, 62)}{s.text(x0 + width(l2a, "Syne", 800, 62), 168, l2b, "Syne", 800, 62, fill="acc")}</g>')
    sub = "Open to internships, junior roles and interesting collaborations."
    s.t(W / 2, 226, sub, size=17, fill="mute", anchor="middle")
    em = "albionhakiu@gmail.com"
    ew = width(em, "Inter", 600, 18) + 48
    s.add(f'<rect x="{W/2-ew/2:.1f}" y="250" width="{ew:.1f}" height="44" rx="22" fill="var(--card)" stroke="var(--line)"/>')
    s.t(W / 2, 278, em, wt=600, size=18, anchor="middle")
    s.save("contact")

banner(); marquee(); qirapro(); skills(); contact()
header("h-work", "Selected work", "One product I'm building from the ground up, client sites in production, and team projects from university.")
header("h-client", "Client work", "Under the name ItsEasy Studio I build websites for local businesses, on a CMS I wrote myself.")
header("h-team", "Team projects", "University projects built in teams, with equal commits from every member.")
header("h-skills", "Skills", "")
header("h-stats", "On GitHub", "")
CARDS = [
    [dict(file="card-mobileria", tag="Live · paid client", title="Mobileria Erina", alt="furniture factory website, live at mobileriaerina.com",
          body="Website for a furniture factory: a filterable collection, a numbered photo gallery with pinch-zoom, offers and a price list, and WhatsApp buttons with a prefilled message. Static Next.js export with build-time AVIF, WebP and JPEG photos, and hero renders I made in Blender.",
          chips=["Next.js", "TypeScript", "Tailwind v4", "Cloudflare", "Blender"], meta=["mobileriaerina.com ↗"]),
     dict(file="card-sitefoundation", tag="Own product", title="site-foundation", alt="my own CMS for local business websites on Cloudflare Workers",
          body="A small, secure CMS for local business sites. One Cloudflare Worker per client with its own D1 database and R2 bucket, and a phone-friendly Albanian admin behind Cloudflare Access. The build stops on purpose if the CMS is unreachable, so a half-empty site never goes live.",
          chips=["TypeScript", "Workers, D1, R2", "Hono", "Drizzle", "Zod", "React", "Vitest"], meta=["Private repository", "Powers Mobileria Erina"])],
    [dict(file="card-attendly", tag="In progress", title="Attendly", alt="QR attendance system for UBT, team project",
          body="QR attendance for UBT: professors open a session with a rotating QR code, students scan it to be marked present. Layered architecture enforced by ESLint rules. I own the attendance module, where each scan passes a set of rules built with the Strategy pattern.",
          chips=["PostgreSQL", "Express", "React", "Node.js", "Prisma"], meta=["Repository ↗"]),
     dict(file="card-tournament", tag="Live demo", title="Tournament Manager", alt="sports tournament platform, team project with a live demo",
          body="Run sports tournaments with panels for admins, organizers and referees: knockout brackets with seeding, public standings and live match events over Socket.IO. JWTs with persistent sessions and email password reset.",
          chips=["React", "Express", "Prisma", "PostgreSQL", "Socket.IO"], meta=["Live demo ↗", "Repository ↗"])],
    [dict(file="card-school", tag="Complete", title="School Management", alt="Moodle-style school portal, team project",
          body="A Moodle-style school portal. Admins manage users, groups, lessons, assignments and grades; students see attendance, grades and submissions; an analytics dashboard flags students at risk. Eleven-table MySQL schema.",
          chips=["PHP", "MySQL", "JavaScript", "HTML/CSS"], meta=["Repository ↗"]),
     dict(file="card-beyond", tag="Beyond code", title="Renders and stories", alt="3D kitchen renders in Blender and fiction writing",
          body="I model and render kitchens in Blender for real customers of a furniture factory, so they can see their kitchen before ordering it. When I'm away from the keyboard, I write fiction.",
          chips=["Blender", "3D rendering", "Fiction writing"], meta=["Ferizaj, Kosovo"])],
]
cards(CARDS)
print("done")
