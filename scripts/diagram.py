"""Hand-laid SVG diagrams: you choose every position, this draws and checks them.

    from diagram import Diagram
    d = Diagram(900, 420, "What the picture shows, as one sentence")
    d.group("api", 40, 40, 400, 140, "api")
    d.box("http", 60, 80, 160, 56, ["HTTP outlet", "REST + SSE"], kind="service")
    d.store("pg", 560, 76, 150, 64, ["Postgres"])
    d.edge("http-pg", [d.at("http", "r"), d.at("pg", "l")], "read / write", at=(390, 96), anchor="middle")
    d.legend(40, 330, ["service", "store"])
    d.save("out.svg")            # prints the problems check() finds

Coordinates are pixels in the viewBox. See SKILL.md for the method.
"""
import html, importlib, math, os, re, sys

VERSION = "1.1.0"       # stamped in every SVG as data-arko-version. Raise it with every change to how diagrams are drawn: the first part when an old spec may stop drawing
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
INK = "#0F172A"
LINE = "#475569"        # arrows are neutral slate, so colour belongs to the boxes
ACCENT = "#F43F5E"      # the animated highlight; no kind uses it
# kind -> (fill, stroke, dashed, legend text). The house palette: indigo, violet, amber, emerald, slate, orange.
KINDS = {
    "service":  ("#E0E7FF", "#6366F1", False, "Service"),
    "screen":   ("#F3E8FF", "#A855F7", False, "Screen / client"),
    "store":    ("#FEF3C7", "#F59E0B", False, "Data store"),
    "external": ("#F1F5F9", "#94A3B8", True,  "External system"),
    "runtime":  ("#D1FAE5", "#10B981", False, "Workload / runtime"),
    "good":     ("#D1FAE5", "#10B981", False, "Success / final"),
    "bad":      ("#FFEDD5", "#F97316", False, "Failure"),
    "held":     ("#FEF3C7", "#F59E0B", False, "Held / waiting"),
    "neutral":  ("#FFFFFF", "#94A3B8", False, "Other"),
}
GROUP_FILL, GROUP_STROKE = "#F8FAFC", "#CBD5E1"
LOGO_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "logos")


def logos():
    """Names of the technology logos available for box(..., logo=name)."""
    return sorted(f[:-4] for f in os.listdir(LOGO_DIR) if f.endswith(".svg")) if os.path.isdir(LOGO_DIR) else []


def logo_svg(name, x, y, size, color=None):
    """The logo drawn at (x, y), size px square, in its brand colour unless color is given."""
    p = os.path.join(LOGO_DIR, name + ".svg")
    if not os.path.exists(p): raise ValueError(f"no logo named {name}; available: {', '.join(logos())}")
    s = open(p, encoding="utf-8").read(); path = re.search(r'<path d="([^"]+)"', s).group(1); brand = re.search(r'fill="(#[0-9A-Fa-f]+)"', s)
    return f'<g transform="translate({x:.1f},{y:.1f}) scale({size / 24:.3f})"><path d="{path}" fill="{color or (brand.group(1) if brand else INK)}"/></g>'


# Advance widths of the system sans-serif (per 100 px of font size), measured at 12 px in Chrome on macOS (a font's
# display cut, used at large sizes, is narrower: measure at the size drawn).
_CHARS = "0123456789 !\"#$%&'()*+,-./:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~→…·—–“”’×"
_W_REGULAR = bytes([63, 46, 60, 63, 64, 62, 64, 59, 64, 64, 28, 31, 48, 63, 63, 92, 71, 30, 38, 38, 47, 63, 30, 47, 30, 30, 30, 30, 63, 63, 63, 51, 92, 67, 66, 72, 73, 60, 57, 75, 74, 27, 54, 66, 57, 87, 74, 77, 64, 77, 65, 64, 63, 74, 67, 97, 68, 66, 66, 38, 30, 38, 63, 55, 50, 55, 61, 56, 61, 57, 36, 61, 59, 25, 25, 54, 25, 87, 58, 59, 61, 61, 39, 51, 36, 58, 54, 77, 52, 54, 54, 38, 26, 38, 63, 91, 80, 30, 87, 58, 46, 46, 30, 63])
_W_BOLD = bytes([67, 50, 63, 66, 67, 65, 67, 61, 68, 67, 27, 34, 54, 66, 66, 100, 73, 33, 41, 41, 48, 66, 33, 48, 33, 32, 33, 33, 66, 66, 66, 54, 92, 71, 68, 73, 74, 61, 59, 76, 77, 30, 58, 69, 59, 90, 76, 78, 66, 78, 68, 66, 65, 75, 71, 100, 71, 69, 67, 41, 32, 41, 66, 57, 50, 58, 64, 58, 64, 59, 40, 63, 62, 27, 27, 58, 28, 91, 61, 61, 64, 64, 42, 54, 40, 61, 57, 82, 56, 58, 56, 41, 29, 41, 66, 93, 90, 33, 90, 61, 52, 52, 33, 66])
_W_ITALIC = bytes([63, 47, 60, 63, 64, 62, 64, 59, 64, 64, 28, 31, 44, 63, 65, 92, 71, 25, 38, 38, 46, 65, 30, 47, 30, 36, 30, 30, 65, 65, 65, 51, 92, 67, 66, 71, 73, 60, 57, 74, 74, 27, 54, 66, 57, 88, 74, 77, 64, 77, 65, 62, 63, 74, 67, 97, 68, 66, 66, 38, 36, 38, 46, 45, 50, 55, 62, 55, 62, 57, 36, 61, 59, 25, 25, 53, 25, 87, 58, 59, 61, 61, 39, 50, 36, 58, 54, 77, 53, 54, 54, 38, 36, 38, 65, 91, 80, 30, 100, 61, 50, 50, 30, 65])
_WIDTH = {k: (r, b, i) for k, r, b, i in zip(_CHARS, _W_REGULAR, _W_BOLD, _W_ITALIC)}


def text_width(t, size=12, bold=False, italic=False):
    """Width of t in px. Measured per character, with 3% to spare for other platforms' fonts."""
    k = 1 if bold else 2 if italic else 0
    return sum(_WIDTH[c][k] if c in _WIDTH else (100 if ord(c) > 0x2E7F else 62) for c in t) * size / 100 * 1.03


def mix(a, b, t):
    """The colour a with t of b laid over it: #RRGGBB."""
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def styles():
    """Names of the styles: classic is in this file, auto is aurora and aurora-dark in one file (see themed()),
    every other one is scripts/style_<name>.py."""
    here = os.path.dirname(os.path.abspath(__file__))
    return sorted(["auto", "classic"] + [f[6:-3].replace("_", "-") for f in os.listdir(here) if f.startswith("style_") and f.endswith(".py")])


THEMED = {"fill": "f", "stroke": "s", "stop-color": "c", "flood-color": "l", "flood-opacity": "o", "opacity": "p", "fill-opacity": "q", "stroke-opacity": "r"}


def themed(light, dark):
    """One SVG from the same drawing in a light and a dark style: light, and dark where the reader's system asks for
    it. Each colour that differs keeps its light value and gets a class named after its dark one, so two such SVGs
    in one page never disagree, and a tool that ignores CSS shows the light drawing."""
    a, b = re.split(r'="([^"]*)"', light), re.split(r'="([^"]*)"', dark)
    if len(a) != len(b) or a[::2] != b[::2]: raise ValueError("the light and dark drawings differ in more than colour")
    rules, cls, at = {}, {}, None
    for i in range(len(a)):
        if i % 2 == 0:
            tag = None
            for tag in re.finditer(r"<[\w:-]+", a[i]): pass
            if tag: at = (i, tag.end())                           # the element the next values belong to
        elif a[i] != b[i]:
            attr = re.search(r"[\w:-]+$", a[i - 1]).group()
            if attr not in THEMED: raise ValueError(f"the light and dark drawings differ in {attr}")
            c = THEMED[attr] + re.sub(r"\W", "_", b[i]).strip("_"); rules[c] = f"{attr}:{b[i]}"
            if c not in cls.setdefault(at, []): cls[at].append(c)
    for (i, k), cs in cls.items(): a[i] = f'{a[i][:k]} class="{" ".join(cs)}"{a[i][k:]}'
    s = "".join(p if i % 2 == 0 else f'="{p}"' for i, p in enumerate(a)); k = s.index(">") + 1
    return s[:k] + "<style>@media (prefers-color-scheme:dark){" + "".join(f".{c}{{{r}}}" for c, r in sorted(rules.items())) + "}</style>" + s[k:]


def write(path, text):
    """Write a UTF-8 file in one step: if anything fails, the old file is left as it was, never half of a new one."""
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f: f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.remove(tmp)


class Diagram:
    ink, line, accent, bg = INK, LINE, ACCENT, "#FFFFFF"
    palette, group_fill, group_stroke, logo_color = KINDS, GROUP_FILL, GROUP_STROKE, None
    label_pad = 0            # extra room a style's arrow labels take
    label_gap = (6, 8)       # distance of a link() label above a horizontal arrow, beside a vertical one

    def __new__(cls, width=0, height=0, label="", style="aurora"):
        if cls is Diagram and style != "classic":      # another style lives in scripts/style_<name>.py, loaded only when asked for
            if style == "auto": raise ValueError('style auto is two drawings: draw it in "aurora" and in "aurora-dark", and set light.twin = dark before save()')
            if style not in styles(): raise ValueError(f"no style named {style}; the styles are {', '.join(styles())}")
            cls = importlib.import_module("style_" + style.replace("-", "_")).Style
        return object.__new__(cls)

    def __init__(self, width=0, height=0, label="", style="aurora"):
        """style: "aurora" (default), "aurora-dark", "classic", "dark". Width and height are only a start: fit() crops."""
        self.W, self.H, self.label = width, height, label
        self.X0 = self.Y0 = 0   # fit() moves the origin
        self.lines_x = {}       # lifeline id -> (x, y1, y2)
        self.groupdraw = {}     # group id -> svg without its fill, for animation frames
        self.draw = {}      # id -> svg of a node
        self.rect = {}      # id -> (x, y, w, h) of boxes, stores, dots
        self.grp = {}       # id -> (x, y, w, h) of groups and frames
        self.edges = {}     # id -> dict
        self.order = []
        self.extra = []     # legend, free text
        self.problems = []
        self.labels = []    # (owner, x0, y0, x1, y1)
        self.members = {}   # group id -> its node ids, for groups placed by grid()
        self.metadata = ""  # written just before </svg>, e.g. the spec the diagram was drawn from
        self.twin = None    # the same diagram drawn in a dark style: save() then writes both in one file, see themed()

    # ---------- text ----------
    def _text(self, x, y, lines, size=12, anchor="middle", bold_first=False, muted=False, lh=None, fill=None, owner=None):
        lh = lh or size + 2; fill = fill or self.ink; pad = self.label_pad if owner and owner.startswith("edge ") else 0
        y0 = y - (len(lines) - 1) * lh / 2
        out = []
        for i, t in enumerate(lines):
            b = bold_first and i == 0
            w = text_width(t, size, b, muted)
            x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
            if owner:
                self.labels.append((owner, x0 - pad, y0 + i * lh - size / 2 - 1 - pad / 2, x0 + w + pad, y0 + i * lh + size / 2 + 1 + pad / 2))
            a = ' font-weight="600"' if b else ''
            m = ' font-style="italic" fill-opacity="0.8"' if muted else ''
            out.append(f'<text x="{x:.1f}" y="{y0 + i * lh:.1f}" font-size="{size}" text-anchor="{anchor}" dominant-baseline="middle" fill="{fill}"{a}{m}>{html.escape(t)}</text>')
        return ''.join(out)

    def _fit(self, id, lines, w, h, bold_first):
        for i, t in enumerate(lines):
            tw = text_width(t, 12, bold_first and i == 0)
            if t and tw > w - 14:
                self.problems.append(f'text overflow: "{t}" in {id} needs about {tw + 16:.0f}px, the box is {w}px wide')
        if len(lines) * 14 > h - 8:
            self.problems.append(f'text overflow: {len(lines)} lines in {id} need about {len(lines) * 14 + 12}px, the box is {h}px high')

    # ---------- nodes ----------
    def size(self, lines, logo=None, pill=False, tall=False):
        """(w, h) that fits these lines. tall: the card will be drawn 52px or taller (a style may need more room then). Pass w=None or h=None to box()/store() to use it; for a column of
        boxes take the largest: w = max(d.size(a)[0], d.size(b)[0])."""
        tw = max(text_width(t, 12, len(lines) > 1 and i == 0) for i, t in enumerate(lines)) * 1.1
        return math.ceil((tw + (28 if not pill else 24) + (24 if logo else 0)) / 10) * 10, 14 * len(lines) + (26 if len(lines) > 1 else 22)

    def _wh(self, w, h, lines, logo=None, pill=False):
        aw, ah = self.size(lines, logo, pill); return (aw if w is None else w), (ah if h is None else h)

    def _logo_text(self, x, cy, w, lines, bold_first, logo):
        """Text centred in a box, with the logo to its left when there is one."""
        if not logo: return self._text(x + w / 2, cy, lines, bold_first=bold_first)
        s = 18 if len(lines) > 1 else 15; tw = max(text_width(t, 12, bold_first and i == 0) for i, t in enumerate(lines))
        return logo_svg(logo, x + (w - tw - s - 6) / 2, cy - s / 2, s, self.logo_color) + self._text(x + (w + s + 6) / 2, cy, lines, bold_first=bold_first)

    def box(self, id, x, y, w, h, lines, kind="service", pill=False, bold_first=None, logo=None):
        """A rectangle. lines: list of strings; the first is bold when there are several. pill=True for states.
        w, h: pixels, or None to fit the text (see size()).
        logo: name of a technology logo (see logos()), only for a node that is that named technology."""
        fill, stroke, dashed, _ = self.palette[kind]; w, h = self._wh(w, h, lines, logo, pill)
        bold_first = len(lines) > 1 if bold_first is None else bold_first
        self._fit(id, lines, w - (24 if logo else 0), h, bold_first)
        d = ' stroke-dasharray="5 4"' if dashed else ''
        rx = h / 2 if pill else 10
        self.draw[id] = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{d}/>'
                         + self._logo_text(x, y + h / 2, w, lines, bold_first, logo))
        self.rect[id] = (x, y, w, h); self.order.append(("n", id)); self._kind(id, kind)

    def store(self, id, x, y, w, h, lines, kind="store", logo=None):
        """A cylinder, for databases, queues with state, buckets. logo: as for box()."""
        fill, stroke, _, _ = self.palette[kind]; r = 9; w, h = self._wh(w, h, lines, logo); h = h + r if h < 50 else h
        self._fit(id, lines, w - (24 if logo else 0), h - r, len(lines) > 1)
        self.draw[id] = (f'<path d="M{x},{y + r} a{w / 2},{r} 0 0 1 {w},0 v{h - 2 * r} a{w / 2},{r} 0 0 1 -{w},0 z" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
                         f'<path d="M{x},{y + r} a{w / 2},{r} 0 0 0 {w},0" fill="none" stroke="{stroke}" stroke-width="1.5"/>'
                         + self._logo_text(x, y + h / 2 + r / 2 + 1, w, lines, len(lines) > 1, logo))
        self.rect[id] = (x, y, w, h); self.order.append(("n", id)); self._kind(id, kind)

    def group(self, id, x, y, w, h, label, kind=None):
        """A container drawn behind what is inside it. Declare it before its children. Label sits top-left."""
        lab = f'<text x="{x + 12}" y="{y + 20}" font-size="13" font-weight="600" fill="{self.ink}">{html.escape(label)}</text>'
        self.draw[id] = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{self.group_fill}" stroke="{self.group_stroke}" stroke-width="1"/>' + lab
        self.groupdraw[id] = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="none" stroke="{self.ink}" stroke-opacity="0.55" stroke-width="1.2"/>' + lab
        self.labels.append((id, x + 12, y + 8, x + 12 + text_width(label, 13, True), y + 26))
        self.grp[id] = (x, y, w, h); self.order.append(("n", id))

    def dot(self, id, x, y, end=False):
        """Start marker of a state machine; end=True draws the ringed end marker."""
        g = f'<circle cx="{x}" cy="{y}" r="6" fill="{self.ink}"/>'
        if end:
            g += f'<circle cx="{x}" cy="{y}" r="10" fill="none" stroke="{self.ink}" stroke-width="1.5"/>'
        r = 10 if end else 6
        self.draw[id] = g; self.rect[id] = (x - r, y - r, 2 * r, 2 * r); self.order.append(("n", id))

    def lifeline(self, id, x, y1, y2):
        """Dashed vertical line under an actor of a sequence diagram. Messages may start and end on it.
        Declare frames first, then lifelines, then the actor boxes, so nothing is painted over."""
        self.lines_x[id] = (x, y1, y2)
        self.draw[id] = f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{self.ink}" stroke-opacity="0.4" stroke-dasharray="4 4"/>'
        self.order.append(("n", id))

    def frame(self, id, x, y, w, h, label):
        """A labelled frame around messages of a sequence diagram (alt, else, loop). Declare frames before lifelines.
        Its title chip is the separate drawing id + "/title", so sequence() can paint it over the lifelines."""
        tw = text_width(label, 11, True) + 16; chip = mix(self.group_fill, self.group_stroke, 0.12)       # opaque, so a lifeline under it is hidden
        self.draw[id] = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{self.group_fill}" stroke="{self.group_stroke}"/>'
        self.draw[id + "/title"] = (f'<path d="M{x},{y + 20} V{y + 8} A8,8 0 0 1 {x + 8},{y} H{x + tw:.0f} V{y + 20} Z" fill="{chip}"/>'
                                    f'<path d="M{x},{y + 20} V{y + 8} A8,8 0 0 1 {x + 8},{y} H{x + tw:.0f}" fill="none" stroke="{self.group_stroke}"/>'
                                    f'<text x="{x + 8}" y="{y + 14}" font-size="11" font-weight="600" fill="{self.ink}">{html.escape(label)}</text>')
        self.labels.append((id, x, y, x + tw, y + 20))
        self.grp[id] = (x, y, w, h); self.order += [("n", id), ("n", id + "/title")]

    def note(self, x, y, lines, anchor="start", size=11):
        """Free text, for a footnote. Prefer the caption outside the SVG for sentences."""
        self.extra.append(self._text(x, y, lines, size=size, anchor=anchor, muted=True, owner="note"))

    # ---------- placement without pixel arithmetic ----------
    def node(self, id, lines=None, kind=None, shape="box", logo=None):
        """Declare a node to be placed by grid(). shape: box, store, pill (a state), dot (start), end."""
        if not hasattr(self, "specs"): self.specs = {}
        self.specs[id] = (lines or [], kind or ("store" if shape == "store" else "neutral" if shape == "pill" else "service"), shape, logo)

    def _gap(self, g, i, default):
        g = g[i] if isinstance(g, (list, tuple)) else g
        if g is None: return default
        if isinstance(g, str): return math.ceil(max(text_width(s, 11, italic=True) for s in g.split("\n")) + 28 + 2 * self.label_pad)
        return g

    def grid(self, rows, gap_x=None, gap_y=None, groups=(), x=20, y=20):
        """Place the declared nodes on a grid and draw them. rows: lists of ids, None for an empty cell; an id
        repeated in neighbouring cells spans them. gap_x / gap_y: one value or a list per gap; a value is px or
        the longest arrow label that has to fit in that gap (as text). Default 40 / 44.
        groups: (id, "title", [node ids], kind) drawn around those nodes; room for them is added."""
        nc = max(len(r) for r in rows); nr = len(rows); cell = {}
        for r, row in enumerate(rows):
            for c, i in enumerate(row):
                if i is not None: cell.setdefault(i, []).append((r, c))
        for i, ps in cell.items():                           # a span covers a whole rectangle of cells, or boxes would overlap
            rs, cs = {p[0] for p in ps}, {p[1] for p in ps}
            if len(ps) != (max(rs) - min(rs) + 1) * (max(cs) - min(cs) + 1):
                raise ValueError(f"{i} is in cells that are not one rectangle ({', '.join(f'row {r + 1} column {c + 1}' for r, c in ps)}): "
                                 "an id repeated in the grid must fill neighbouring cells, across or down")
        for name, g, n, between in (("gap_x", gap_x, nc - 1, "columns"), ("gap_y", gap_y, nr - 1, "rows")):
            if isinstance(g, (list, tuple)) and len(g) != n:
                raise ValueError(f"{name} has {len(g)} values but the grid has {n} gap{'' if n == 1 else 's'} between {between}: give one value per gap, or a single value for all")
        own = {}
        for i, (lines, kind, shape, logo) in self.specs.items():
            if i not in cell: continue
            own[i] = (20, 20) if shape in ("dot", "end") else self.size(lines, logo, shape == "pill")
            if shape == "store" and own[i][1] < 50: own[i] = (own[i][0], own[i][1] + 14)
        single = lambda i, k: len({p[k] for p in cell[i]}) == 1
        rh = [max([own[i][1] for i in own if single(i, 0) and cell[i][0][0] == r] or [30]) for r in range(nr)]
        for i in own:                                        # a short card in a tall row is drawn tall: size it as one
            lines, kind, shape, logo = self.specs[i]
            if shape in ("box", "store") and own[i][1] < 52 and (not single(i, 0) or rh[cell[i][0][0]] >= 52):
                own[i] = (self.size(lines, logo, tall=True)[0], own[i][1])
        cw = [max([own[i][0] for i in own if single(i, 1) and cell[i][0][1] == c] or [60]) for c in range(nc)]
        gx = [self._gap(gap_x, c, 40) for c in range(nc - 1)]; gy = [44 if isinstance(g, str) else g for g in (self._gap(gap_y, r, 44) if not isinstance((gap_y[r] if isinstance(gap_y, (list, tuple)) else gap_y), str) else "x" for r in range(nr - 1))]   # a label sits beside a vertical arrow: 44 holds it
        for i in own:                                        # a spanning node wider than its columns widens the last one
            cs = sorted({p[1] for p in cell[i]})
            if len(cs) > 1: cw[cs[-1]] += max(0, own[i][0] - sum(cw[c] for c in cs) - sum(gx[c] for c in cs[:-1]))
        px = [0.0] * (nc + 1); py = [0.0] * (nr + 1)        # extra room before each column / row, for group borders
        box = {}; mem = {g[0]: set(g[2]) for g in groups}; level = {}; self.members.update(mem)
        def lvl(g):                                         # how many groups are nested inside g, one in another
            if g not in level: level[g] = max([lvl(h) + 1 for h in mem if h != g and mem[h] < mem[g]] or [0])
            return level[g]
        for gid, title, members, *k in groups:
            rs = [p[0] for m in members for p in cell[m]]; cs = [p[1] for m in members for p in cell[m]]; L = lvl(gid)
            box[gid] = (min(rs), max(rs), min(cs), max(cs), title, k[0] if k else None, L)
            py[min(rs)] = max(py[min(rs)], 34 + 30 * L); py[max(rs) + 1] = max(py[max(rs) + 1], 16 + 14 * L)
            px[min(cs)] = max(px[min(cs)], 16 + 14 * L); px[max(cs) + 1] = max(px[max(cs) + 1], 16 + 14 * L)
        X = []; cur = x
        for c in range(nc): cur += px[c]; X.append(cur); cur += cw[c] + (gx[c] if c < nc - 1 else 0)
        Y = []; cur = y
        for r in range(nr): cur += py[r]; Y.append(cur); cur += rh[r] + (gy[r] if r < nr - 1 else 0)
        for gid, (r0, r1, c0, c1, title, k, L) in sorted(box.items(), key=lambda b: -b[1][6]):     # outer groups first, so inner ones are painted on top
            self.group(gid, X[c0] - 14 - 14 * L, Y[r0] - 30 - 30 * L, X[c1] + cw[c1] - X[c0] + 28 + 28 * L, Y[r1] + rh[r1] - Y[r0] + 44 + 44 * L, title, kind=k)
        for i in own:
            lines, kind, shape, logo = self.specs[i]
            r0, r1 = min(p[0] for p in cell[i]), max(p[0] for p in cell[i]); c0, c1 = min(p[1] for p in cell[i]), max(p[1] for p in cell[i])
            bx, by, bw, bh = X[c0], Y[r0], X[c1] + cw[c1] - X[c0], Y[r1] + rh[r1] - Y[r0]
            if shape in ("dot", "end"): self.dot(i, bx + bw / 2, by + bh / 2, end=shape == "end")
            elif shape == "pill": self.box(i, bx + (bw - own[i][0]) / 2, by + (bh - own[i][1]) / 2, own[i][0], own[i][1], lines, kind=kind, pill=True)
            elif shape == "store": self.store(i, bx, by, bw, bh, lines, kind=kind, logo=logo)
            else: self.box(i, bx, by, bw, bh, lines, kind=kind, logo=logo)

    def sequence(self, actors, steps, x=20, y=20):
        """A whole sequence diagram. actors: (id, lines, kind[, logo]). steps: (from, to, "label") for a request,
        (from, to, "label", True) for a dashed answer, or ("frame title", [steps]) for a boxed part.
        Every label sits over one gap between lifelines, so none covers a lifeline: a message that skips lanes takes
        the widest gap it passes. A label wraps onto two lines when that saves widening a gap of a picture wider
        than about 900px, or of the gap a lane-skipping message takes."""
        flat = lambda ss: [s for st in ss for s in (flat(st[1]) if isinstance(st[1], list) else [st])]
        ids = [a[0] for a in actors]; pos = {i: n for n, i in enumerate(ids)}; logo = lambda a: a[3] if len(a) > 3 else None
        sizes = [self.size(a[1], logo(a)) for a in actors]; ah = max(s[1] for s in sizes)
        if ah >= 52: sizes = [self.size(a[1], logo(a), tall=True) for a in actors]          # every actor is drawn as tall as the tallest
        ws = [max(s[0], 96) for s in sizes]
        LOOP, pad, lp, one = 26, 40 + 2 * self.label_pad, 2 * self.label_pad, len(ids) == 1
        msgs = flat(steps); base = [(ws[n] + ws[n + 1]) / 2 + 24 for n in range(len(ids) - 1)]
        tw = lambda ls: max(text_width(t, 11, italic=True) for t in ls)
        def geo(s):                                            # (first gap, last gap + 1, px its label needs besides the text), or None
            a, b = pos[s[0]], pos[s[1]]
            if a != b: return min(a, b), max(a, b), pad
            if a < len(ids) - 1: return a, a + 1, LOOP + 8 + lp + 24     # a loop's label sits right of the loop,
            if a > 0: return a - 1, a, 8 + lp + 24                       # or left of the last actor's lifeline
        def wrap(t):                                           # two lines, broken at the space nearest the middle
            i = min((i for i, c in enumerate(t) if c == " "), key=lambda i: abs(i - len(t) / 2)); return [t[:i], t[i + 1:]]
        G = [geo(s) for s in msgs]; order = sorted((k for k in range(len(msgs)) if G[k]), key=lambda k: G[k][1] - G[k][0])
        lines = [[s[2]] for s in msgs]; W = [tw(l) if s[2] else 0 for s, l in zip(msgs, lines)]
        def layout(skip=None):                                 # widen only the gap each label sits over
            gaps = list(base)
            for k in order:
                if k == skip: continue
                lo, hi, extra = G[k]; g = max(range(lo, hi), key=lambda g: (gaps[g], -abs(g - (lo + hi - 1) / 2)))   # the widest it passes, the middle one on a tie
                gaps[g] = max(gaps[g], W[k] + extra)
            return gaps
        gaps = layout(); wide = sum(gaps) + (ws[0] + ws[-1]) / 2 > 860
        for k in order:                                        # wrap what widens a gap of a wide picture, and what two lines keep in the room others made
            lo, hi, extra = G[k]
            if " " not in msgs[k][2] or W[k] + extra <= max(base[lo:hi]): continue
            two = wrap(msgs[k][2]); w2 = tw(two)
            if wide or (hi - lo > 1 and W[k] + extra > max(layout(k)[lo:hi]) >= w2 + extra): lines[k], W[k] = two, w2
        if any(len(l) > 1 for l in lines): gaps = layout()
        cx = {ids[0]: x + ws[0] / 2}
        for n in range(1, len(ids)): cx[ids[n]] = cx[ids[n - 1]] + gaps[n - 1]
        step = 32 + self.label_pad; plan = []; frames = []; nl = iter(len(l) for l in lines)
        def walk(ss, cur, depth):
            for st in ss:
                if isinstance(st[1], list):
                    k = len(frames); frames.append(None); top = cur + 14
                    cur = walk(st[1], top + 22, depth + 1) + 10; frames[k] = (st[0], top, cur - top, depth); cur += 8      # outer frames first, so they are painted under inner ones
                else:
                    cur += step + 13 * (next(nl) - 1); plan.append((st, cur)); cur += 18 if st[0] == st[1] else 0
            return cur
        end = walk(steps, y + ah + 8, 0) + 24
        inset, deep = 12, max([f[3] for f in frames] or [0])
        loop_w = max([tw(l) for s, l in zip(msgs, lines) if s[0] == s[1] and s[2]] or [0]) if one else 0
        left = x - 12 - deep * inset                           # title chips are painted over the lifelines, so they need no room of their own
        last = ids[-1]; right = max(cx[last] + ws[-1] / 2, cx[last] + LOOP + 20 + loop_w + lp if loop_w else 0) + 12 + deep * inset
        for n, (title, top, h, depth) in enumerate(frames):
            self.frame(f"frame{n}", left + depth * inset, top, right - left - 2 * depth * inset, h, title)
        for i in ids: self.lifeline("life_" + i, cx[i], y + ah, end)
        chips = [("n", f"frame{n}/title") for n in range(len(frames))]
        self.order = [o for o in self.order if o not in chips] + chips
        for n, a in enumerate(actors): self.box(a[0], cx[a[0]] - ws[n] / 2, y, ws[n], ah, a[1], kind=a[2] if len(a) > 2 else "service", logo=logo(a))
        for n, (st, yy) in enumerate(plan):
            a, b = cx[st[0]], cx[st[1]]; dashed = len(st) > 3 and st[3]; ls = lines[n]; label = (ls if len(ls) > 1 else ls[0]) if st[2] else None
            if a == b:
                left_of = pos[st[0]] == len(ids) - 1 and not one
                self.edge(f"m{n + 1}", [(a, yy), (a + LOOP, yy), (a + LOOP, yy + 18), (a, yy + 18)], label,
                          at=(a - 8 - self.label_pad if left_of else a + LOOP + 8 + self.label_pad, yy + 9), anchor="end" if left_of else "start", dashed=dashed)
                self.edges[f"m{n + 1}"]["loop"] = True
            else:
                lo, hi = sorted((pos[st[0]], pos[st[1]])); mid = (a + b) / 2; gm = lambda g: (cx[ids[g]] + cx[ids[g + 1]]) / 2
                fits = [g for g in range(lo, hi) if gaps[g] >= tw(ls) + pad] if hi - lo > 1 and st[2] else []
                if fits:                                       # one gap holds it, so it covers no lifeline: the widest, then the sender's side
                    mid = gm(min(fits, key=lambda g: (round(abs(gm(g) - mid)), abs(gm(g) - a))))
                self.edge(f"m{n + 1}", [(a, yy), (b, yy)], label, at=(mid, yy - self.label_gap[0] - 3 - 6.5 * (len(ls) - 1)), anchor="middle", dashed=dashed)

    def _kind(self, id, kind):
        self.kinds = getattr(self, "kinds", {}); self.kinds[id] = kind

    # ---------- anchors ----------
    def at(self, id, side, t=0.5):
        """A point on the border of a node or group. side: t, b, l, r. t: 0..1 along that side (left to right, top to bottom)."""
        x, y, w, h = self.rect.get(id) or self.grp[id]
        return {"t": (x + w * t, y), "b": (x + w * t, y + h), "l": (x, y + h * t), "r": (x + w, y + h * t)}[side]

    # ---------- edges ----------
    def edge(self, id, pts, label=None, at=None, anchor=None, dashed=False, thick=False, color=None, head=True):
        """An arrow along pts (list of (x, y), horizontal and vertical segments), head at the last point.
        label: string or list of lines. Left alone it sits centred above the longest horizontal segment (or
        beside the longest vertical one); at=(x, y) is the centre of its first line, anchor start|middle|end."""
        if label and at is None:
            n = len(label) if isinstance(label, list) else 1
            (x1, y1), (x2, y2) = max(zip(pts, pts[1:]), key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]))
            if abs(x2 - x1) >= abs(y2 - y1): at, anchor = ((x1 + x2) / 2, y1 - self.label_gap[0] - 6.5 * n), anchor or "middle"
            else: at, anchor = (x1 + self.label_gap[1], (y1 + y2) / 2), anchor or "start"
        anchor = anchor or "start"
        self.edges[id] = dict(pts=[(float(a), float(b)) for a, b in pts], label=label, at=at, anchor=anchor, dashed=dashed, thick=thick, color=color or self.line, head=head)
        self.order.append(("e", id))
        if label:
            lines = label if isinstance(label, list) else [label]
            self._text(at[0], at[1], lines, size=11, anchor=anchor, lh=13, owner="edge " + id)

    def _edge(self, id, color=None, flow=False):
        e = self.edges[id]; pts = e["pts"]; color = color or e["color"]
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        ang = math.atan2(yb - ya, xb - xa); L, Wd = (9, 4.2) if e.get("head", True) else (0, 0)
        bx, by = xb - L * math.cos(ang), yb - L * math.sin(ang)
        p1 = (bx - Wd * math.sin(ang), by + Wd * math.cos(ang)); p2 = (bx + Wd * math.sin(ang), by - Wd * math.cos(ang))
        body = pts[:-1] + [(bx, by)]
        d = f'M{body[0][0]:.1f},{body[0][1]:.1f}'
        for i in range(1, len(body)):
            x, y = body[i]
            if i < len(body) - 1:
                px, py = body[i - 1]; nx, ny = body[i + 1]
                l1 = math.hypot(x - px, y - py) or 1; l2 = math.hypot(nx - x, ny - y) or 1; r = min(7, l1 / 2, l2 / 2)
                d += f' L{x - (x - px) / l1 * r:.1f},{y - (y - py) / l1 * r:.1f} Q{x:.1f},{y:.1f} {x + (nx - x) / l2 * r:.1f},{y + (ny - y) / l2 * r:.1f}'
            else:
                d += f' L{x:.1f},{y:.1f}'
        sw = 3 if e["thick"] else (2.4 if flow else 1.5)
        da = ' stroke-dasharray="7 5"' if flow else (' stroke-dasharray="5 4"' if e["dashed"] else '')
        an = '<animate attributeName="stroke-dashoffset" from="24" to="0" dur="0.9s" repeatCount="indefinite"/>' if flow else ''
        g = f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{da}>{an}</path>'
        if L: g += f'<polygon points="{xb:.1f},{yb:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>'
        if e["label"]:
            lines = e["label"] if isinstance(e["label"], list) else [e["label"]]
            tw = max(text_width(t, 11, italic=True) for t in lines) + 4; th = len(lines) * 13 + 2; ax, ay = e["at"]
            lx = ax - 2 if e["anchor"] == "start" else ax - tw + 2 if e["anchor"] == "end" else ax - tw / 2
            g += f'<rect x="{lx:.1f}" y="{ay - (len(lines) - 1) * 6.5 - 7.5:.1f}" width="{tw:.1f}" height="{th}" fill="{self._under(lx + tw / 2, ay)}" fill-opacity="0.85"/>'
            g += self._text(ax, ay, lines, size=11, anchor=e["anchor"], muted=True, lh=13)
        return g

    def _under(self, x, y):
        """The fill a label box at (x, y) takes: a group's or frame's panel when it sits on one, so it does not show as a darker patch."""
        return self.group_fill if any(r[0] < x < r[0] + r[2] and r[1] < y < r[1] + r[3] for r in self.grp.values()) else self.bg

    # ---------- legend ----------
    def legend(self, x=None, y=None, kinds=(), lines=()):
        """A horizontal legend. Leave x and y out to put it under everything drawn so far, left-aligned (call it last). kinds: node kinds used, each a name or (name, "text to show"). lines: [(text, dashed, thick, color)] for line styles that carry meaning."""
        x, y = self._below(x, y); g = []
        kinds = [(k, None) if isinstance(k, str) else k for k in kinds]
        at = iter(self._rows([24 + text_width(c or self.palette[k][3], 11) for k, c in kinds] + [32 + text_width(l[0], 11) for l in lines], x, y))
        for k, custom in kinds:
            fill, stroke, dashed, name = self.palette[k]
            name = custom or name; cx, y = next(at)
            d = ' stroke-dasharray="4 3"' if dashed else ''
            g.append(f'<rect x="{cx}" y="{y - 7}" width="18" height="14" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.3"{d}/>')
            g.append(self._text(cx + 24, y, [name], size=11, anchor="start", owner="legend"))
        for name, dashed, thick, color in lines:
            cx, y = next(at); d = ' stroke-dasharray="5 4"' if dashed else ''
            g.append(f'<line x1="{cx}" y1="{y}" x2="{cx + 26}" y2="{y}" stroke="{color or self.line}" stroke-width="{3 if thick else 1.5}"{d}/>')
            g.append(self._text(cx + 32, y, [name], size=11, anchor="start", owner="legend"))
        self.extra.append(''.join(g))

    def _rows(self, widths, x, y):
        """(x, y) for each legend entry of these widths, wrapping at the drawing's right edge. A last line never
        holds one entry alone while the line above can give it a neighbour."""
        right = max([x + 420] + [r[0] + r[2] for r in list(self.rect.values()) + list(self.grp.values())])
        rows = [[]]; cx = x
        for n, w in enumerate(widths):
            if rows[-1] and cx + w > right: rows.append([]); cx = x
            rows[-1].append(n); cx += w + 22
        while len(rows) > 1 and len(rows[-1]) == 1 and len(rows[-2]) > 2: rows[-1].insert(0, rows[-2].pop())
        at = {}
        for r, row in enumerate(rows):
            cx = x
            for n in row: at[n] = (cx, y + 22 * r); cx += widths[n] + 22
        return [at[n] for n in range(len(widths))]

    def _boxed(self, kind):
        """Whether a declared node of this kind is drawn as a card, not as a state pill."""
        return any(k == kind and s in ("box", "store") for _, k, s, _ in self.specs.values())

    def _below(self, x, y):
        if x is not None and y is not None: return x, y
        rs = list(self.rect.values()) + list(self.grp.values())
        ys = [r[1] + r[3] for r in rs] + [p[1] for e in self.edges.values() for p in e["pts"]] + [l[4] for l in self.labels] + [l[2] for l in self.lines_x.values()]
        return (min(r[0] for r in rs) if x is None else x), (max(ys) + 30 if y is None else y)

    # ---------- checks ----------
    def check(self):
        """Problems a reader would see: overflowing text, arrows through boxes, crossings, labels on lines."""
        P = list(self.problems)
        def inside(px, py, r, pad=0):
            x, y, w, h = r; return x + pad < px < x + w - pad and y + pad < py < y + h - pad
        def on_border(p, r, tol=2.5):
            x, y, w, h = r; px, py = p
            return (x - tol <= px <= x + w + tol and y - tol <= py <= y + h + tol) and not inside(px, py, r, tol)
        def seg_rect(a, b, r):
            x, y, w, h = r; x0, x1 = sorted((a[0], b[0])); y0, y1 = sorted((a[1], b[1]))
            return x0 < x + w - 1 and x1 > x + 1 and y0 < y + h - 1 and y1 > y + 1
        segs = []
        for id, e in self.edges.items():
            pts = e["pts"]; ends = set()
            for p in (pts[0], pts[-1]):
                hit = [n for n, r in list(self.rect.items()) + list(self.grp.items()) if on_border(p, r)]
                hit += [n for n, (lx, y1, y2) in self.lines_x.items() if abs(p[0] - lx) < 2.5 and y1 - 2 <= p[1] <= y2 + 2]
                if not hit: P.append(f"edge {id}: end ({p[0]:.0f},{p[1]:.0f}) is not on the border of any node")
                ends.update(hit)
            for a, b in zip(pts, pts[1:]):
                if abs(a[0] - b[0]) > 0.5 and abs(a[1] - b[1]) > 0.5:
                    P.append(f"edge {id}: segment ({a[0]:.0f},{a[1]:.0f})-({b[0]:.0f},{b[1]:.0f}) is diagonal")
                for n, r in self.rect.items():
                    if n not in ends and seg_rect(a, b, r): P.append(f"edge {id} passes through {n}")
                segs.append((id, a, b))
        for i, (e1, a, b) in enumerate(segs):
            for e2, c, d in segs[i + 1:]:
                if e1 == e2: continue
                h, v =((a, b), (c, d)) if abs(a[1] - b[1]) < 0.5 else ((c, d), (a, b))
                if abs(h[0][1] - h[1][1]) < 0.5 and abs(v[0][0] - v[1][0]) < 0.5:
                    hx0, hx1 = sorted((h[0][0], h[1][0])); vy0, vy1 = sorted((v[0][1], v[1][1]))
                    if hx0 + 1 < v[0][0] < hx1 - 1 and vy0 + 1 < h[0][1] < vy1 - 1:
                        P.append(f"edges {e1} and {e2} cross at ({v[0][0]:.0f},{h[0][1]:.0f})")
        for k in (0, 1):                                     # two vertical (k=0) or two horizontal (k=1) segments on one line, sorted so only near ones meet
            on = sorted((a[k], min(a[1 - k], b[1 - k]), max(a[1 - k], b[1 - k]), e) for e, a, b in segs if abs(a[k] - b[k]) < 0.5)
            for i, (p, lo, hi, e1) in enumerate(on):
                for q, lo2, hi2, e2 in on[i + 1:]:
                    if q - p >= 4: break
                    if e1 != e2 and min(hi, hi2) - max(lo, lo2) > 4: P.append(f"edges {e1} and {e2} are drawn on top of each other: give two arrows between the same boxes shift=-10 and shift=10, or move a box")
        for i, (owner, x0, y0, x1, y1) in enumerate(self.labels):
            if owner in self.grp:                                # a group's title says what the panel is: an arrow through it hides it
                for e, a, b in segs:
                    if seg_rect(a, b, (x0, y0 + 2, x1 - x0, y1 - y0 - 4)): P.append(f"edge {e} runs through the title of group {owner}: shorten the title, or move the boxes so the arrow misses it")
            elif owner.startswith("edge "):
                for g, (gx, gy, gw, gh) in self.grp.items():   # half in a panel and half out reads as part of neither
                    if x0 < gx + gw - 1 and gx < x1 - 1 and y0 < gy + gh - 1 and gy < y1 - 1 and not (gx <= x0 and gy <= y0 and x1 <= gx + gw and y1 <= gy + gh):
                        P.append(f"label of {owner} sits on the border of group {g}: give the gap it is in more room (gap_x or gap_y), or shorten the label")
            if x0 < self.X0 + 2 or y0 < self.Y0 + 2 or x1 > self.X0 + self.W - 2 or y1 > self.Y0 + self.H - 2:
                P.append(f"label of {owner} leaves the canvas (x {x0:.0f}..{x1:.0f}, y {y0:.0f}..{y1:.0f})")
            if owner.startswith("edge ") or owner in ("legend", "note"):
                for n, r in self.rect.items():
                    if x0 < r[0] + r[2] and x1 > r[0] and y0 < r[1] + r[3] and y1 > r[1]: P.append(f"label of {owner} overlaps {n}")
                for e, a, b in segs:
                    if seg_rect(a, b, (x0, y0 + 2, x1 - x0, y1 - y0 - 4)): P.append(f"label of {owner} is crossed by edge {e}")
                for n, (lx, ly0, ly1) in self.lines_x.items():      # a label hiding a lifeline hides which lanes its arrow skips
                    if owner.startswith("edge ") and x0 + 2 < lx < x1 - 2 and y0 < ly1 and ly0 < y1:
                        P.append(f"label of {owner} covers the lifeline of {n[5:]}: put the actors it passes over elsewhere in the order, or shorten the label")
                for o2, a0, b0, a1, b1 in self.labels[i + 1:]:
                    if o2 != owner and x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0: P.append(f"labels of {owner} and {o2} overlap")
        for n, r in self.rect.items():
            if r[0] < self.X0 or r[1] < self.Y0 or r[0] + r[2] > self.X0 + self.W or r[1] + r[3] > self.Y0 + self.H: P.append(f"{n} leaves the canvas")
        meet = lambda r, s: r[0] < s[0] + s[2] - 1 and s[0] < r[0] + r[2] - 1 and r[1] < s[1] + s[3] - 1 and s[1] < r[1] + r[3] - 1
        holds = lambda r, s: r[0] <= s[0] + 0.5 and r[1] <= s[1] + 0.5 and s[0] + s[2] <= r[0] + r[2] + 0.5 and s[1] + s[3] <= r[1] + r[3] + 0.5
        R = list(self.rect.items())
        for i, (n1, r) in enumerate(R):
            for n2, s in R[i + 1:]:
                if meet(r, s): P.append(f"{n1} and {n2} overlap")
        G = [(g, self.grp[g]) for g in self.members if g in self.grp]; boxes = {}
        for l in self.labels if G else (): boxes.setdefault(l[0], []).append((l[1], l[2], l[3] - l[1], l[4] - l[2]))
        for i, (g, r) in enumerate(G):                       # a group's panel says what belongs together: it must not take in others
            for n, s in R:
                if n not in self.members[g] and meet(r, s): P.append(f"{n} is drawn inside group {g} but is not one of its members: add it to the group, or move it out of the group's rows and columns")
            for e, ed in self.edges.items():                   # an arrow between two members stays inside the panel, label included
                a, b = ed.get("ends", (None, None))
                if a in self.members[g] and b in self.members[g]:
                    if not all(holds(r, (px, py, 0, 0)) for px, py in ed["pts"]):
                        P.append(f"the loop {e} on {a} sticks out of group {g}: give it a side that faces into the group (side=t, b, l or r)" if a == b
                                 else f"edge {e} between {a} and {b} leaves group {g}: move one of them so the arrow stays inside")
                    elif not all(holds(r, q) for q in boxes.get("edge " + e, ())):
                        P.append(f"the label of {'loop' if a == b else 'edge'} {e} sticks out of group {g}: shorten it" + (", or give the loop another side" if a == b else ""))
            for g2, s in G[i + 1:]:
                if all(abs(u - v) < 0.5 for u, v in zip(r, s)): P.append(f"groups {g} and {g2} are drawn in the same place: they have the same members")
                elif meet(r, s) and not holds(r, s) and not holds(s, r): P.append(f"groups {g} and {g2} overlap: make one group's members part of the other, or move them apart")
        # compactness and simplicity
        n_e = len(self.edges)
        if n_e:
            straight = 0
            for id, e in self.edges.items():
                pts = e["pts"]; bends = len(pts) - 2
                straight += bends == 0
                length = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:]))
                direct = abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1])
                if e.get("loop"): continue
                if bends >= 3: P.append(f"edge {id} has {bends} bends: move a box so it becomes a straight line or a single bend")
                elif direct > 0 and length > 1.6 * direct + 40: P.append(f"edge {id} takes a detour ({length:.0f}px for ends {direct:.0f}px apart): put its two boxes next to each other")
            if n_e >= 4 and straight / n_e < 0.5:
                P.append(f"only {straight} of {n_e} arrows are straight: line connected boxes up on one row or column and use link()")
        if self.W > 900:
            P.append(f"canvas is {self.W}px wide: in an 800px column the 12px text shows at {12 * 800 / self.W:.1f}px. Aim for 900 or less, or split the diagram")
        area = sum(r[2] * r[3] for n, r in self.rect.items())
        area += sum((x1 - x0) * (y1 - y0) for _, x0, y0, x1, y1 in self.labels)   # labels fill space too
        if self.rect and not self.lines_x and area / (self.W * self.H) < (0.10 if any(r[2] <= 20 for r in self.rect.values()) else 0.16):   # state machines are airy
            P.append(f"sparse: boxes and labels cover only {100 * area / (self.W * self.H):.0f}% of the canvas. Close the gaps (a gap needs only its label plus 24px) and call fit()")
        return sorted(set(P))

    def stats(self):
        """One line on how compact and simple the layout is."""
        n = len(self.edges); bends = sum(len(e["pts"]) - 2 for e in self.edges.values())
        straight = sum(len(e["pts"]) == 2 for e in self.edges.values())
        area = sum(r[2] * r[3] for r in self.rect.values()) / max(self.W * self.H, 1)
        return f"{self.W:.0f}x{self.H:.0f}px, {len(self.rect)} nodes, {n} arrows ({straight} straight, {bends} bends in all), boxes cover {100 * area:.0f}%"

    # ---------- compact layout helpers ----------
    def link(self, id, a, b, label=None, shift=0, via=None, at=None, anchor=None, dashed=False, thick=False, color=None, side=None, line=False):
        """An arrow from node a to node b by the simplest route, with the label placed beside it.
        Aligned boxes (sharing a stretch of x or of y) get a straight line; others get one bend.
        shift: move a straight line sideways (px) when two arrows share the same pair of boxes; a negative
        shift puts the label above the line, a positive one below.
        via: for a one-bend route, "h" leaves a horizontally and enters b vertically, "v" the reverse.
        side: for a == b, the side the loop leaves from: t (default), b, l or r.
        line: no arrowhead, for a link without a direction.
        Prefer this to edge(); use edge() only for a route link() cannot make."""
        if a == b: return self._loop(id, a, label, side or "t", shift, at, anchor, dashed, thick, color, line)
        ax, ay, aw, ah = self.rect.get(a) or self.grp[a]; bx, by, bw, bh = self.rect.get(b) or self.grp[b]
        ox0, ox1 = max(ax, bx), min(ax + aw, bx + bw); oy0, oy1 = max(ay, by), min(ay + ah, by + bh)
        lines = (label if isinstance(label, list) else [label]) if label else []
        up = self.label_gap[0] + 6.5 * len(lines); side = self.label_gap[1]
        if ox1 - ox0 >= min(16, aw, bw) and (by >= ay + ah or by + bh <= ay):      # stacked: straight vertical
            x = (ox0 + ox1) / 2 + shift
            if not shift:                                               # clear of a group title it would run through
                y0, y1 = min(ay, by), max(ay + ah, by + bh)
                for g, tx0, ty0, tx1, ty1 in self.labels:
                    if g in self.grp and tx0 - 2 < x < tx1 + 2 and y0 < ty1 and ty0 < y1 and tx1 + 12 <= ox1 - 12: x = tx1 + 12
            pts = [(x, ay + ah), (x, by)] if by >= ay + ah else [(x, ay), (x, by + bh)]
            lat, lanchor = ((x - side, (pts[0][1] + pts[1][1]) / 2), "end") if shift < 0 else ((x + side, (pts[0][1] + pts[1][1]) / 2), "start")
        elif oy1 - oy0 >= min(12, ah, bh) and (bx >= ax + aw or bx + bw <= ax):    # side by side: straight horizontal
            y = (oy0 + oy1) / 2 + shift
            pts = [(ax + aw, y), (bx, y)] if bx >= ax + aw else [(ax, y), (bx + bw, y)]
            lat, lanchor = ((pts[0][0] + pts[1][0]) / 2, (y + up) if shift > 0 else (y - up)), "middle"
        else:                                                           # one bend
            acx, acy, bcx, bcy = ax + aw / 2, ay + ah / 2, bx + bw / 2, by + bh / 2
            if (via or "h") == "h":
                start = (ax + aw, acy + shift) if bcx > acx else (ax, acy + shift)
                end = (bcx, by) if bcy > acy else (bcx, by + bh)
                pts = [start, (bcx, acy + shift), end]
                lat, lanchor = ((start[0] + bcx) / 2, acy + shift - up), "middle"
            else:
                start = (acx + shift, ay + ah) if bcy > acy else (acx + shift, ay)
                end = (bx, bcy) if bcx > acx else (bx + bw, bcy)
                pts = [start, (acx + shift, bcy), end]
                lat, lanchor = ((acx + shift + end[0]) / 2, bcy - up), "middle"
        if label and not at and len(pts) == 2: lat = self._off_borders(lat, lanchor, lines, pts)
        self.edge(id, pts, label, at=at or (lat if label else None), anchor=anchor or lanchor, dashed=dashed, thick=thick, color=color, head=not line)
        self.edges[id]["ends"] = (a, b)

    def _off_borders(self, at, anchor, lines, pts):
        """Where a straight arrow's label goes: at the middle, or, when a group's border runs through it there,
        in the middle of the longest stretch of the arrow that no border crosses (if the label fits in it)."""
        if not self.grp: return at
        w = max(text_width(t, 11) for t in lines) + 2 * self.label_pad + 8; h = 13 * len(lines) + 8
        k = 1 if abs(pts[0][0] - pts[1][0]) < 0.5 else 0               # 1: the arrow runs down, 0: across
        x0 = at[0] - (0 if anchor == "start" else w if anchor == "end" else w / 2); y0 = at[1] - h / 2
        cuts = [c for gx, gy, gw, gh in self.grp.values() for c in
                ((gy, gy + gh) if k and x0 < gx + gw and x0 + w > gx else (gx, gx + gw) if not k and y0 < gy + gh and y0 + h > gy else ())]
        a0, a1 = (y0, y0 + h) if k else (x0, x0 + w)
        if not any(a0 - 3 < c < a1 + 3 for c in cuts): return at
        lo, hi = sorted((pts[0][k], pts[1][k])); stops = sorted({lo, hi} | {c for c in cuts if lo < c < hi})
        s0, s1 = max(zip(stops, stops[1:]), key=lambda s: s[1] - s[0])
        if s1 - s0 < a1 - a0 + 8: return at                             # nowhere it fits: check() reports it
        return (at[0], (s0 + s1) / 2) if k else ((s0 + s1) / 2, at[1])

    def _loop(self, id, a, label, side, shift, at, anchor, dashed, thick, color, line=False):
        """An arrow from a node back to itself: a small loop on one side, the label beside it."""
        x, y, w, h = self.rect.get(a) or self.grp[a]; L, s = 28, 12; cx, cy = x + w / 2 + shift, y + h / 2 + shift
        pad = self.label_pad
        if side in ("t", "b"):
            e = y if side == "t" else y + h; o = e - L if side == "t" else e + L
            up = self.label_gap[0] + 6.5 * (len(label) if isinstance(label, list) else 1)    # centred above a top loop, below a bottom one: clear of arrows leaving sideways
            pts = [(cx - s, e), (cx - s, o), (cx + s, o), (cx + s, e)]; lat, lanchor = (cx, o - up if side == "t" else o + up), "middle"
        else:
            e = x + w if side == "r" else x; o = e + L if side == "r" else e - L
            pts = [(e, cy - s), (o, cy - s), (o, cy + s), (e, cy + s)]; lat, lanchor = (o + (8 + pad if side == "r" else -8 - pad), cy), ("start" if side == "r" else "end")
        self.edge(id, pts, label, at=at or (lat if label else None), anchor=anchor or lanchor, dashed=dashed, thick=thick, color=color, head=not line)
        self.edges[id].update(loop=True, ends=(a, a))

    def fit(self, margin=24):
        """Crop the canvas to what is drawn plus a margin. Call it last, before save(), so no space is wasted."""
        xs, ys = [], []
        for x, y, w, h in list(self.rect.values()) + list(self.grp.values()): xs += [x, x + w]; ys += [y, y + h]
        for e in self.edges.values():
            for x, y in e["pts"]: xs.append(x); ys.append(y)
        for _, x0, y0, x1, y1 in self.labels: xs += [x0, x1]; ys += [y0, y1]
        for x, y1, y2 in self.lines_x.values(): xs.append(x); ys += [y1, y2]
        self.X0, self.Y0 = math.floor(min(xs) - margin), math.floor(min(ys) - margin)
        self.W, self.H = math.ceil(max(xs) + margin) - self.X0, math.ceil(max(ys) + margin) - self.Y0

    # ---------- output ----------
    def _body(self):
        return ''.join(self.draw[i] if k == "n" else self._edge(i) for k, i in self.order) + ''.join(self.extra)

    def _open(self, H, extra=""):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.W}" height="{H}" viewBox="{self.X0} {self.Y0} {self.W} {H}" data-arko-version="{VERSION}" role="img" aria-label="{html.escape(self.label + extra)}" '
                f'font-family="{FONT}" style="max-width:100%;height:auto"><rect x="{self.X0}" y="{self.Y0}" width="{self.W}" height="{H}" fill="{self.bg}"/>' + self._defs())

    def _defs(self):
        return ""

    def svg(self):
        return self._open(self.H) + self._body() + self.metadata + '</svg>'

    def _png(self, svg_path, width=None):
        try:
            from render import render
            return render(svg_path, svg_path[:-4] + ".png", width or min(1600, int(self.W * 1.6)))
        except Exception:
            return None

    def save(self, path, quiet=False, png=True):
        """Write the SVG, print what check() finds, and render path-with-.png beside it to look at."""
        write(path, (themed(self.svg(), self.twin.svg()) if self.twin else self.svg()) + "\n")
        P = self.check()
        if not quiet:
            shot = self._png(path) if png else None
            print(f"{path}: {self.stats()}" + (f"\n  look at {shot}" if shot else ""), file=sys.stderr)
            print(f"  {len(P)} problem(s)" if P else "  no problems found by check()", file=sys.stderr)
            for p in P: print("  - " + p, file=sys.stderr)
        return P

    def _frame(self, nodes, edges, caption):
        for n in nodes:
            if n not in self.draw: raise KeyError(f"frame names unknown node {n}")
        ordered = [i for k, i in self.order if k == "n" and i in set(nodes)]      # drawing order, whatever order was given
        return (''.join(self.groupdraw.get(n, self.draw[n]) for n in ordered) + ''.join(self._edge(e, self.accent, True) for e in edges)
                + f'<text x="{self.X0 + self.W / 2}" y="{self.Y0 + self.H + 24}" font-size="16" font-weight="600" text-anchor="middle" fill="{self.ink}">{html.escape(caption)}</text>')

    def save_animated(self, path, title, frames, seconds=4.0, stills=None, png=True, sheet_dir=None):
        """An animated copy: the whole diagram first, then one frame per entry of frames, looping.
        frames: [(caption, [node ids to keep lit], [edge ids to highlight])]. In a frame everything else is dimmed.
        A group named in a frame keeps its border and label but shows the dimmed things inside it.
        Also writes <path>-frames.png: every frame side by side in one picture, to look at once.
        stills: optional path prefix; also writes prefix-1.svg, prefix-2.svg ... (one static SVG per frame)."""
        text, sheet = self._animation(title, frames, seconds); H = self.H + 44; files = sheet
        if self.twin: dark = self.twin._animation(title, frames, seconds); text = themed(text, dark[0]); files = [themed(*s) for s in zip(sheet, dark[1])]
        for i, (cap, _, _) in enumerate(frames, 1):
            if stills: write(f"{stills}-{i}.svg", files[i - 1])
            if text_width(cap, 16, True) > self.W - 20:
                print(f"  - caption of frame {i} is wider than the canvas: shorten it", file=sys.stderr)
        write(path, text)
        cols = 2 if len(sheet) > 1 else 1; rows = -(-len(sheet) // cols); sp = (os.path.join(sheet_dir, os.path.basename(path)[:-4]) if sheet_dir else path[:-4]) + "-frames.svg"
        cells = ''.join(s.replace('<svg xmlns="http://www.w3.org/2000/svg" ', f'<svg x="{(i % cols) * (self.W + 12)}" y="{(i // cols) * (H + 12)}" ', 1) for i, s in enumerate(sheet))
        write(sp, f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols * (self.W + 12) - 12} {rows * (H + 12) - 12}">{cells}</svg>')
        shot = self._png(sp, 1900) if png else None; os.remove(sp) if shot or not png else None
        print(f"{path}: {len(frames)} frames, {(len(frames) + 1) * seconds:.0f}s loop" + (f"\n  look at {shot} (all frames)" if shot else ""), file=sys.stderr)

    def _animation(self, title, frames, seconds):
        """The animated SVG, and one still SVG per frame."""
        N = len(frames) + 1; T = N * seconds; f = 0.35 / T; H = self.H + 44
        def anim(i):
            a, b = i / N, (i + 1) / N
            if i == 0: return f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{b - f:.4f};{b:.4f};{1 - f:.4f};1" dur="{T}s" repeatCount="indefinite"/>'
            if i == N - 1: return f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{a:.4f};{a + f:.4f};{1 - f:.4f};1" dur="{T}s" repeatCount="indefinite"/>'
            return f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{a:.4f};{a + f:.4f};{b - f:.4f};{b:.4f};1" dur="{T}s" repeatCount="indefinite"/>'
        cap0 = f'<text x="{self.X0 + self.W / 2}" y="{self.Y0 + self.H + 24}" font-size="16" font-weight="600" text-anchor="middle" fill="{self.ink}">{html.escape(title)}</text>'
        o = [self._open(H, ", animated")]; sheet = []
        o.append(f'<g>{self._body()}<animate attributeName="opacity" values="1;1;0.16;0.16;1" keyTimes="0;{1 / N - f:.4f};{1 / N:.4f};{1 - f:.4f};1" dur="{T}s" repeatCount="indefinite"/></g>')
        o.append(f'<g>{cap0}{anim(0)}</g>')
        for i, (cap, nodes, edges) in enumerate(frames, 1):
            g = self._frame(nodes, edges, cap)
            o.append(f'<g opacity="0">{g}{anim(i)}</g>')
            still = self._open(H) + f'<g opacity="0.16">{self._body()}</g>' + g.replace("<animate", "<!-- ").replace('repeatCount="indefinite"/>', "-->") + '</svg>'
            sheet.append(still)
        o.append('</svg>')
        return ''.join(o), sheet
