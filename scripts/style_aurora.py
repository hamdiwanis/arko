"""The Aurora style: white cards with a gradient icon chip, hairline borders, arrow labels on pills.
Loaded by Diagram(..., style="aurora"); every call is the same as in the classic style."""
import math
from diagram import Diagram, esc, text_width, logo_svg, person_svg, rich

# kind -> (gradient start, gradient end, pale tint for state pills)
KINDS = {
    "service":  ("#6366F1", "#4338CA", "#EEF2FF"),
    "screen":   ("#A855F7", "#7C3AED", "#F5F0FF"),
    "store":    ("#FBBF24", "#F59E0B", "#FFF7E0"),
    "external": ("#94A3B8", "#64748B", "#F1F5F9"),
    "runtime":  ("#34D399", "#059669", "#E8FAF2"),
    "good":     ("#34D399", "#059669", "#E8FAF2"),
    "bad":      ("#FB923C", "#C2410C", "#FFF1E6"),
    "held":     ("#FBBF24", "#F59E0B", "#FFF7E0"),
    "neutral":  ("#94A3B8", "#64748B", "#FFFFFF"),
}
NAMES = {"service": "Service", "screen": "Screen / client", "store": "Data store", "external": "External system", "runtime": "Workload / runtime",
         "good": "Success / final", "bad": "Failure", "held": "Held / waiting", "neutral": "Other"}


def _glyph(kind, cx, cy, s):
    u = s / 24; c = "#FFFFFF"; sw = f'fill="none" stroke="{c}" stroke-width="{1.9 * u:.2f}" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "good": return f'<path d="M{cx - 6 * u:.1f},{cy + 0.5 * u:.1f} l{4 * u:.1f},{4 * u:.1f} l{8 * u:.1f},{-9 * u:.1f}" {sw}/>'       # a state kind on a card:
    if kind == "bad": return f'<path d="M{cx - 5 * u:.1f},{cy - 5 * u:.1f} l{10 * u:.1f},{10 * u:.1f} m0,{-10 * u:.1f} l{-10 * u:.1f},{10 * u:.1f}" {sw}/>'   # done, failed,
    if kind == "held": return f'<path d="M{cx - 3 * u:.1f},{cy - 6 * u:.1f} v{12 * u:.1f} M{cx + 3 * u:.1f},{cy - 6 * u:.1f} v{12 * u:.1f}" {sw}/>'           # waiting,
    if kind == "neutral": return f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{6 * u:.1f}" {sw}/>'                                                              # or just a state
    if kind == "store":
        return "".join(f'<ellipse cx="{cx:.1f}" cy="{cy + dy * u:.1f}" rx="{7 * u:.1f}" ry="{2.6 * u:.1f}" fill="none" stroke="{c}" stroke-width="{1.7 * u:.2f}"/>' for dy in (-5, 0, 5))
    if kind == "screen":
        return (f'<rect x="{cx - 8 * u:.1f}" y="{cy - 6 * u:.1f}" width="{16 * u:.1f}" height="{12 * u:.1f}" rx="{2 * u:.1f}" fill="none" stroke="{c}" stroke-width="{1.7 * u:.2f}"/>'
                f'<line x1="{cx - 8 * u:.1f}" y1="{cy - 2.3 * u:.1f}" x2="{cx + 8 * u:.1f}" y2="{cy - 2.3 * u:.1f}" stroke="{c}" stroke-width="{1.5 * u:.2f}"/>')
    if kind == "runtime":
        return f'<path d="M{cx - 7 * u:.1f},{cy - 5 * u:.1f} l{5 * u:.1f},{5 * u:.1f} l{-5 * u:.1f},{5 * u:.1f} M{cx + 0.5 * u:.1f},{cy + 5 * u:.1f} h{7 * u:.1f}" fill="none" stroke="{c}" stroke-width="{1.9 * u:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
    if kind == "external":
        return f'<path d="M{cx - 5 * u:.1f},{cy + 5 * u:.1f} L{cx + 5 * u:.1f},{cy - 5 * u:.1f} M{cx - 1.5 * u:.1f},{cy - 5 * u:.1f} h{6.5 * u:.1f} v{6.5 * u:.1f}" fill="none" stroke="{c}" stroke-width="{1.9 * u:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
    pts = " ".join(f"{cx + 7.5 * u * math.cos(math.radians(a)):.1f},{cy + 7.5 * u * math.sin(math.radians(a)):.1f}" for a in range(30, 390, 60))
    return f'<polygon points="{pts}" fill="none" stroke="{c}" stroke-width="{1.7 * u:.2f}" stroke-linejoin="round"/><circle cx="{cx:.1f}" cy="{cy:.1f}" r="{2.3 * u:.1f}" fill="{c}"/>'


class Style(Diagram):
    ink, line, accent = "#0F172A", "#7C869B", "#F43F5E"
    label_pad = 6
    label_gap = (9, 15)
    pal = KINDS
    thick_c = "#059669"
    # surfaces: card, card border, external border, panel, panel border, second-line text, pill text, group title, frame chip, frame chip text, shadow
    card, edge_c, ext_c, panel, panel_c, sub, pill_ink, title_c, chip, chip_ink, shadow = (
        "#FFFFFF", "#E2E8F0", "#CBD5E1", "#F8FAFC", "#E2E8F0", "#5B6478", "#334155", "#475569", "#E0E7FF", "#3730A3", ("#1E1B4B", 0.10))

    group_fill = property(lambda self: self.panel); group_stroke = property(lambda self: self.panel_c)      # the names the shared drawing code asks for
    table_head = (36, 49)

    def _tone(self, kind):
        a, b, tint = self.pal[kind]; return tint, b

    shape_bold = True
    corner = 5

    def _paint(self, form, kind):
        """A shape is a card cut to its outline: the card's surface, border and shadow, the kind's colour on the border."""
        a, b, tint = self.pal[kind]; soft = 'stroke-linejoin="round" filter="url(#card)"'
        if form == "note": return f'fill="{tint}" stroke="{b}" stroke-width="1.2" {soft}', b
        if kind == "external": return f'fill="{self.card}" stroke="{self.ext_c}" stroke-width="1.2" stroke-dasharray="5 4" {soft}', self.ext_c
        stroke = self.ext_c if kind == "neutral" else f"url(#g-{kind})"      # no chip to hold the eye, so a border a shade firmer than a card's
        return f'fill="{self.card}" stroke="{stroke}" stroke-width="{1.2 if kind == "neutral" else 1.5}" {soft}', stroke

    def _shape_text(self, x, y, lines):
        return self._lines(x, y, lines, anchor="middle")

    def _lines(self, x, y, lines, size=12, anchor="start", lh=15, bold_first=True, fill=None, sub=True):
        sub = self.sub if sub is True else sub
        y0 = y - (len(lines) - 1) * lh / 2; out = []
        for i, t in enumerate(lines):
            col = (fill or self.ink) if i == 0 or not sub else sub
            w = ' font-weight="600"' if bold_first and i == 0 else ''
            out.append(f'<text x="{x:.1f}" y="{y0 + i * lh:.1f}" font-size="{size}" text-anchor="{anchor}" dominant-baseline="middle" fill="{col}"{w}>{rich(t)}</text>')
        return "".join(out)

    def size(self, lines, logo=None, pill=False, tall=False):
        if pill: return math.ceil((max(text_width(t, 12, len(lines) > 1 and i == 0) for i, t in enumerate(lines)) + 40) / 10) * 10, 14 * len(lines) + 24
        h = {1: 36, 2: 56}.get(len(lines), 15 * len(lines) + 26); big = tall or h >= 52      # a card 52px or taller carries the big icon chip
        return math.ceil((max(text_width(t, 12, i == 0) for i, t in enumerate(lines)) + (58 if big else 42)) / 2) * 2, h

    def _card(self, id, x, y, w, h, lines, kind, logo, person=False):
        w, h = self._wh(w, h, lines); cy = y + h / 2; need = max(text_width(t, 12, i == 0) for i, t in enumerate(lines))
        cs = 30 if h >= 52 and w >= need + 57 else 20; cx0 = x + (10 if cs == 30 else 7); tx = cx0 + cs + (9 if cs == 30 else 7)   # the big chip only where the text still fits
        for i, t in enumerate(lines):
            tw = text_width(t, 12, i == 0)
            if t and tw > x + w - tx - 8:
                self.problems.append(f'text overflow: "{t}" in {id} needs a card about {tx - x + tw + 10:.0f}px wide (icon chip included), it is {w}px')
        if len(lines) * 15 > h - 8:
            self.problems.append(f"text overflow: {len(lines)} lines in {id} need about {len(lines) * 15 + 12}px, the card is {h}px high")
        ext = kind == "external"; dash = ' stroke-dasharray="5 4"' if ext else ''
        g = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{min(12, h / 2.6):.0f}" fill="{self.card}" stroke="{self.ext_c if ext else self.edge_c}" stroke-width="1.2"{dash} filter="url(#card)"/>'
             f'<rect x="{cx0}" y="{cy - cs / 2}" width="{cs}" height="{cs}" rx="{cs * (0.5 if person else 0.3):.0f}" fill="url(#g-{kind})"/>')
        if person: g += person_svg(cx0 + cs * 0.14, cy - cs * 0.36, cs * 0.72, "#FFFFFF")                 # a person's chip is round
        else: g += logo_svg(logo, cx0 + cs * 0.2, cy - cs * 0.3, cs * 0.6, "#FFFFFF") if logo else _glyph(kind, cx0 + cs / 2, cy, cs * 0.8)
        self.draw[id] = g + self._lines(tx, cy, lines)
        self.rect[id] = (x, y, w, h); self.order.append(("n", id)); self._kind(id, kind)

    def box(self, id, x, y, w, h, lines, kind="service", pill=False, bold_first=None, logo=None, person=False):
        if not pill: return self._card(id, x, y, w, h, lines, kind, logo, person)
        a, b, tint = self.pal[kind]; w, h = self._wh(w, h, lines, pill=True)
        self._fit(id, lines, w, h, False)
        self.draw[id] = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="{tint}" stroke="{b}" stroke-width="1.5"/>'
                         + self._lines(x + w / 2, y + h / 2, lines, anchor="middle", bold_first=len(lines) > 1))
        self.rect[id] = (x, y, w, h); self.order.append(("n", id)); self._kind(id, kind)

    def store(self, id, x, y, w, h, lines, kind="store", logo=None):
        self._card(id, x, y, w, h, lines, kind, logo)

    def table(self, id, x, y, w, h, lines, kind="store"):
        rows, cols, tw, h = self._table(lines); w = max(w or 0, tw); H = self.table_head[0]
        self.draw[id] = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{self.card}" stroke="{self.edge_c}" stroke-width="1.2" filter="url(#card)"/>'
                         f'<rect x="{x + 8}" y="{y + H / 2 - 10}" width="20" height="20" rx="6" fill="url(#g-{kind})"/>' + _glyph(kind, x + 18, y + H / 2, 16)
                         + self._lines(x + 35, y + H / 2, [lines[0]]) + f'<line x1="{x}" y1="{y + H}" x2="{x + w}" y2="{y + H}" stroke="{self.edge_c}"/>'
                         + self._table_rows(x, y + H, w, rows, cols, self.edge_c))
        self.rect[id] = (x, y, w, h); self.order.append(("n", id)); self._kind(id, kind)

    def group(self, id, x, y, w, h, label, kind=None):
        col = self.pal[kind][0 if self.card != "#FFFFFF" else 1] if kind else self.title_c
        lab = f'<text x="{x + 14}" y="{y + 20}" font-size="11.5" font-weight="700" letter-spacing="0.2" fill="{col}">{esc(label)}</text>'
        self.draw[id] = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{self.panel}" stroke="{self.panel_c}" stroke-width="1"/>' + lab
        self.groupdraw[id] = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="none" stroke="#94A3B8" stroke-width="1.2"/>' + lab
        self.labels.append((id, x + 8, y + 9, x + 24 + text_width(label, 11.5, True), y + 26))      # a little wider, so an arrow brushing the title is reported
        self.grp[id] = (x, y, w, h); self.order.append(("n", id))

    def title_width(self, label):
        return text_width(label, 11.5, True) + 30

    def _band(self, id):
        return None                                           # a table's title stands on the card itself

    def frame(self, id, x, y, w, h, label):
        tw = text_width(label, 11, True) + 16
        self.draw[id] = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{self.panel}" stroke="{self.panel_c}"/>'
        self.draw[id + "/title"] = (f'<rect x="{x + 8}" y="{y + 7}" width="{tw:.0f}" height="20" rx="10" fill="{self.chip}"/>'
                                    f'<text x="{x + 16}" y="{y + 21}" font-size="11" font-weight="600" fill="{self.chip_ink}">{esc(label)}</text>')
        self.labels.append((id, x + 8, y + 7, x + 8 + tw, y + 27))
        self.grp[id] = (x, y, w, h); self.order += [("n", id), ("n", id + "/title")]

    def _edge(self, id, color=None, flow=False):
        e = self.edges[id]; pts = e["pts"]; color = color or e["color"]
        if e["thick"] and not flow and color == self.line: color = self.thick_c
        d, heads = self._arrow(e, color, 12)
        sw = 3 if e["thick"] else (2.4 if flow else 1.6)
        da = ' stroke-dasharray="7 5"' if flow else (' stroke-dasharray="5 4"' if e["dashed"] else "")
        an = '<animate attributeName="stroke-dashoffset" from="24" to="0" dur="0.9s" repeatCount="indefinite"/>' if flow else ""
        g = f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"{da}>{an}</path>' + heads
        if not flow:                                          # a port at each end that carries no head
            bare = lambda h: not h or h == "none"
            g += "".join(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="2.8" fill="{self.card}" stroke="{color}" stroke-width="1.4"/>'
                         for p, h in ((pts[0], e.get("tail")), (pts[-1], e.get("head", True))) if bare(h))
        if e["label"]:
            lines = e["label"] if isinstance(e["label"], list) else [e["label"]]
            tw = max(text_width(s, 11, True) for s in lines) + 14; th = len(lines) * 13 + 7; ax, ay = e["at"]
            px = ax - 7 if e["anchor"] == "start" else ax - tw + 7 if e["anchor"] == "end" else ax - tw / 2
            g += f'<rect x="{px:.1f}" y="{ay - th / 2:.1f}" width="{tw:.1f}" height="{th}" rx="{th / 2 if len(lines) == 1 else 7}" fill="{self.card}" stroke="{self.edge_c}"/>'
            g += self._lines(ax, ay, lines, size=11, anchor=e["anchor"], lh=13, bold_first=False, fill=self.pill_ink, sub=None)
        return g + self._near(e)

    def legend(self, x=None, y=None, kinds=(), lines=()):
        x, y = self._below(x, y); g = []
        kinds = [(k, None) if isinstance(k, str) else k for k in kinds]
        at = iter(self._rows([24 + text_width(c or NAMES[k], 11) for k, c in kinds] + [32 + text_width(l[0], 11) for l in lines], x, y))
        for k, custom in kinds:
            name = custom or NAMES[k]; a, b, tint = self.pal[k]; cx, y = next(at)
            if k == "neutral" and not self._boxed(k):
                g.append(f'<rect x="{cx + 2}" y="{y - 7}" width="14" height="14" rx="7" fill="{self.card}" stroke="{b}" stroke-width="1.4"/>')
            else:
                g.append(f'<rect x="{cx + 2}" y="{y - 7}" width="14" height="14" rx="4.5" fill="url(#g-{k})"/>')
            g.append(self._text(cx + 24, y, [name], size=11, anchor="start", owner="legend"))
        for name, dashed, thick, color in lines:
            cx, y = next(at); d = ' stroke-dasharray="5 4"' if dashed else ""
            g.append(f'<line x1="{cx}" y1="{y}" x2="{cx + 26}" y2="{y}" stroke="{color or (self.thick_c if thick else self.line)}" stroke-width="{3 if thick else 1.6}"{d}/>')
            g.append(self._text(cx + 32, y, [name], size=11, anchor="start", owner="legend"))
        self.extra.append("".join(g))

    def _defs(self):
        return ("<defs>" + "".join(f'<linearGradient id="g-{k}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>' for k, (a, b, _) in self.pal.items())
                + '<filter id="card" x="-10%" y="-25%" width="120%" height="160%"><feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="' + self.shadow[0] + f'" flood-opacity="{self.shadow[1]}"/></filter></defs>')
