#!/usr/bin/env python3
"""Draw a diagram from a spec:  arko.py [--keep] [--no-png] [--style NAME] [--out-dir DIR] spec.txt | diagram.svg
Writes the SVG with the spec stored inside it, prints its size and the problems the checker finds, and
renders a preview PNG in the temp folder. A diagram is one file: when the check is clean the spec file is
removed (--keep leaves it), and the SVG itself can be given back to redraw it.
  arko.py --spec diagram.svg     print the spec stored in an SVG
  arko.py --version [SVG or folder ...]   this arko's version, and the diagrams an older one drew
The format is described in SKILL.md."""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diagram import VERSION, Diagram, logos, styles

SHAPES = ("box", "store", "pill", "dot", "end")
KINDS = ("service", "screen", "store", "external", "runtime", "good", "bad", "held", "neutral")
STATEMENTS = ("label", "out", "style", "node", "grid", "group", "link", "seq", "legend", "animate")


class SpecError(Exception):
    def __init__(self, message, line=None):
        super().__init__(message); self.line = line


def closest(word, choices):
    import difflib                                # only on the way to an error: it costs every clean run 5 ms to load
    return difflib.get_close_matches(word, choices, 1, 0.6)


def unknown(what, word, choices):
    """The error for a word the spec does not know, naming the closest one it does."""
    near = closest(word, choices); some = ", ".join(choices[:12]) + (f" and {len(choices) - 12} more" if len(choices) > 12 else "")   # short, whatever the diagram's size
    return SpecError(f"unknown {what} '{word}'" + (f": did you mean {near[0]}?" if near else f"; expected {some}" if choices else ""))


def tokens(line):
    """Split a line on spaces outside double quotes; drop a # comment. Quotes stay in the tokens."""
    out, cur, q, i = [], "", False, 0
    while i < len(line):
        c = line[i]
        if q:
            cur += c
            if c == "\\" and i + 1 < len(line): cur += line[i + 1]; i += 1
            elif c == '"': q = False
        elif c == '"': cur += c; q = True
        elif c == "#" and not cur: break
        elif c.isspace():
            if cur: out.append(cur); cur = ""
        else: cur += c
        i += 1
    if q: raise SpecError("a quote is not closed")
    if cur: out.append(cur)
    return out


def text(tok):
    return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) == "n" else m.group(1), tok[1:-1])


def items(value):
    """A comma list where commas inside quotes do not split: "a, b",30,- -> ['a, b', 30, None]."""
    out = []
    for part in re.findall(r'"(?:\\.|[^"\\])*"|[^,]+', value):
        if part.startswith('"'): out.append(text(part))
        elif part == "-": out.append(None)
        else:
            try: out.append(int(part) if re.fullmatch(r"-?\d+", part) else float(part))
            except ValueError: out.append(part)
    return out


def split(toks):
    """(bare words, quoted texts, {key: value}) of the tokens after the keyword."""
    words, texts, opts = [], [], {}
    for t in toks:
        if t.startswith('"'): texts.append(text(t))
        elif "=" in t and not t.startswith("="): k, v = t.split("=", 1); opts.setdefault(k, []).append(v)
        else: words.append(t)
    return words, texts, opts


def one(opts, key, default=None):
    return opts[key][-1] if key in opts else default


def allow(opts, *keys):
    for k in opts:
        if k not in keys: raise unknown("option", k, keys) if keys else SpecError(f"this line takes no options, and {k}= is one")


def choice(opts, key, values):
    v = one(opts, key)
    if v is not None and v not in values: raise SpecError(f"{key}={v} is not one of {', '.join(f'{key}={x}' for x in values)}")
    return v


def number(v, what):
    try: return float(v)
    except ValueError: raise SpecError(f"{what} takes a number of pixels, not '{v}'")


def gaps(opts, key):
    if key not in opts: return None
    v = items(opts[key][-1])
    return v[0] if len(v) == 1 else v


TAG = ('<metadata id="arko-spec">', "</metadata>")


def stored(svg_text):
    """The spec stored in an SVG written by this script, or None."""
    a = svg_text.find(TAG[0]); b = svg_text.find(TAG[1], a)
    if a < 0 or b < 0: return None
    return svg_text[a + len(TAG[0]):b].strip("\n").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def metadata(spec):
    """The spec as the SVG stores it, just before </svg>."""
    return f"\n{TAG[0]}\n{spec.strip(chr(10)).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}\n{TAG[1]}\n"


def with_style(source, style):
    """The spec with its style line set to style (added at the top when it has none), so a redraw keeps it."""
    lines = source.split("\n")
    for i, raw in enumerate(lines):
        try: toks = tokens(raw)
        except SpecError: continue
        if toks and toks[0] == "style" and not raw[:1].isspace(): lines[i] = f"style {style}"; return "\n".join(lines)
    return f"style {style}\n{source}"


def preview(svg_path, width):
    try:
        from render import render
        d = os.path.join(tempfile.gettempdir(), "arko"); os.makedirs(d, exist_ok=True)
        return render(svg_path, os.path.join(d, os.path.basename(svg_path)[:-4] + ".png"), width)
    except Exception:
        return None


def parse(source):
    """The statements of a spec. Raises SpecError, with its line, for a word, option or id it does not know."""
    S = dict(label="", style=None, out=None, nodes=[], rows=[], grid={}, groups=[], links=[], actors=[], steps=None, legend=None, anim=None)
    seen, refs, lines_of = {}, [], {}        # seen: (namespace, id) -> (what, line); refs: (line, id, what it must be, statement)
    block, stack, opened = None, [], []      # opened: (title, line) of the frames not yet closed by `end`

    def declare(id, what, n, space="node"):
        if (space, id) in seen:
            w, m = seen[(space, id)]; raise SpecError(f"{id} is declared twice: as {'an' if w[0] in 'aeiou' else 'a'} {w} on line {m}, and again here")
        seen[(space, id)] = (what, n)

    def check_logo(opts):
        logo = one(opts, "logo")
        if logo is not None and logo not in logos():
            raise SpecError(f"no logo named {logo}; bundled: {', '.join(logos())}. Save another from https://cdn.simpleicons.org/{logo} as assets/logos/{logo}.svg")
        return logo

    def close(n):
        if opened: raise SpecError(f'frame "{opened[-1][0]}" on line {opened[-1][1]} has no `end`', opened[-1][1])

    for n, raw in enumerate(source.splitlines(), 1):
        try:
            toks = tokens(raw)
            if not toks: continue
            indented = raw[:1].isspace(); key, rest = toks[0], toks[1:]
            if block == "grid" and indented:
                if any(t.startswith('"') or "=" in t for t in toks): raise SpecError("a grid row holds node ids and - for an empty cell, nothing else")
                S["rows"].append([None if t == "-" else t for t in toks]); lines_of.setdefault("rows", []).append(n); continue
            if block == "seq" and indented:
                words, texts, opts = split(rest)
                if key == "actor":
                    allow(opts, "logo")
                    if not words or not texts: raise SpecError('actor needs an ID, then its name in quotes: actor b screen "Browser"')
                    for w in words[1:]:
                        if w not in KINDS: raise unknown("kind", w, KINDS)
                    declare(words[0], "actor", n)
                    S["actors"].append((words[0], texts, next((w for w in words[1:]), "service"), check_logo(opts)))
                elif key == "msg":
                    allow(opts)
                    if len(words) < 2: raise SpecError('msg needs FROM TO "label"')
                    for w in words[2:]:
                        if w != "dashed": raise unknown("word in a msg line", w, ("dashed",))
                    if len(texts) > 1: raise SpecError("a message has one label: write \\n inside it for a second line")
                    refs += [(n, words[0], "actor", "msg"), (n, words[1], "actor", "msg")]
                    stack[-1].append((words[0], words[1], texts[0] if texts else "") + ((True,) if "dashed" in words[2:] else ()))
                elif key == "frame":
                    allow(opts)
                    if words or len(texts) != 1: raise SpecError('frame needs its title in quotes, and nothing else: frame "charge declined"')
                    inner = []; stack[-1].append((texts[0], inner)); stack.append(inner); opened.append((texts[0], n))
                elif key == "end":
                    if not opened: raise SpecError("end closes a frame, and no frame is open")
                    stack.pop(); opened.pop()
                else: raise unknown("statement in a seq block", key, ("actor", "msg", "frame", "end"))
                continue
            if block == "animate" and indented:
                if key != "frame": raise unknown("statement in an animate block", key, ("frame",))
                words, texts, opts = split(rest); allow(opts, "nodes", "edges")
                if words or len(texts) != 1: raise SpecError('an animation frame needs its caption in quotes: frame "1 · The browser asks" nodes=web,api edges=a1')
                nodes = [x for x in one(opts, "nodes", "").split(",") if x]; edges = [x for x in one(opts, "edges", "").split(",") if x]
                refs += [(n, x, "node", "frame") for x in nodes] + [(n, x, "edge", "frame") for x in edges]
                S["anim"][3].append((texts[0], nodes, edges)); continue
            if block == "seq": close(n)
            block = None; words, texts, opts = split(rest)
            if key == "label": S["label"] = texts[0] if texts else " ".join(words)
            elif key == "style":
                if len(words) != 1: raise SpecError(f"style needs one name: {', '.join(styles())}")
                if words[0] not in styles(): raise unknown("style", words[0], styles())
                S["style"] = words[0]
            elif key == "out":
                S["out"] = words[0] if words else texts[0]
                if not S["out"].lower().endswith(".svg"): raise SpecError("out names the SVG to write: it ends in .svg")
            elif key == "node":
                allow(opts, "kind", "logo")
                if not words: raise SpecError('node needs an ID, then its name in quotes: node api service "API"')
                for w in words[1:]:
                    if w not in SHAPES and w not in KINDS: raise unknown("word in a node line", w, SHAPES + KINDS)
                shape = next((w for w in words[1:] if w in SHAPES), "box")
                kind = choice(opts, "kind", KINDS) or next((w for w in words[1:] if w in KINDS and w != "store"), None)
                if shape in ("dot", "end") and texts: raise SpecError(f"a {shape} marker has no text: node {words[0]} {shape}")
                if shape not in ("dot", "end") and not texts: raise SpecError(f'node {words[0]} needs its name in quotes: node {words[0]} "Name"')
                declare(words[0], "node", n)
                S["nodes"].append((words[0], texts, kind, shape, check_logo(opts)))
            elif key == "grid":
                allow(opts, "gap_x", "gap_y")
                if words or texts: raise SpecError("grid takes only gap_x= and gap_y=; its rows go on the indented lines under it")
                if "grid" in lines_of: raise SpecError(f"a spec has one grid, and there is one on line {lines_of['grid']}")
                block = "grid"; lines_of["grid"] = n; S["grid"] = dict(gap_x=gaps(opts, "gap_x"), gap_y=gaps(opts, "gap_y"))
            elif key == "group":
                allow(opts)
                if not words: raise SpecError('group needs an ID, a title and its nodes: group ours service "Our cluster" api worker')
                if len(texts) > 1: raise SpecError("a group has one title")
                kind = words[1] if len(words) > 1 and words[1] in KINDS and texts else None
                members = words[2 if kind else 1:]
                if not members: raise SpecError(f"group {words[0]} needs the ids of its nodes after its title")
                declare(words[0], "group", n)
                refs += [(n, m, "member", "group") for m in members]
                S["groups"].append((words[0], texts[0] if texts else "", members, kind))
            elif key == "link":
                allow(opts, "shift", "via", "side", "at", "anchor", "color")
                if len(words) < 3: raise SpecError('link needs ID FROM TO ["label"]')
                for w in words[3:]:
                    if w not in ("dashed", "thick", "line"): raise unknown("word in a link line", w, ("dashed", "thick", "line"))
                if len(texts) > 1: raise SpecError("a link has one label: write \\n inside it for a second line")
                at = one(opts, "at"); shift = one(opts, "shift")
                if at is not None and not re.fullmatch(r"-?[\d.]+,-?[\d.]+", at): raise SpecError(f"at= takes X,Y in pixels, not '{at}'")
                declare(words[0], "link", n, space="edge")
                refs += [(n, words[1], "end", "link"), (n, words[2], "end", "link")]
                S["links"].append((words[0], words[1], words[2], (texts[0].split("\n") if "\n" in texts[0] else texts[0]) if texts and texts[0] else None,
                                   dict(shift=number(shift, "shift") if shift else 0, via=choice(opts, "via", ("h", "v")), side=choice(opts, "side", ("t", "b", "l", "r")),
                                        anchor=choice(opts, "anchor", ("start", "middle", "end")), color=one(opts, "color"),
                                        at=tuple(float(v) for v in at.split(",")) if at else None, dashed="dashed" in words[3:], thick="thick" in words[3:], line="line" in words[3:])))
            elif key == "seq":
                if words or texts or opts: raise SpecError("seq stands alone; its actors and messages go on the indented lines under it")
                if "seq" in lines_of: raise SpecError(f"a spec has one seq block, and there is one on line {lines_of['seq']}")
                block = "seq"; lines_of["seq"] = n; S["steps"] = []; stack = [S["steps"]]
            elif key == "legend":
                kinds, lines = [], []
                for t in rest:
                    if t.startswith("line="):
                        v = items(t[5:])
                        if not v or not isinstance(v[0], str): raise SpecError('line= starts with the text to show: line="answer",dashed')
                        for x in v[1:]:
                            if x not in ("dashed", "thick") and not (isinstance(x, str) and x.startswith("#")): raise unknown("line style", str(x), ("dashed", "thick"))
                        lines.append((v[0], "dashed" in v[1:], "thick" in v[1:], next((x for x in v[1:] if isinstance(x, str) and x.startswith("#")), None)))
                    elif t.startswith('"'): raise SpecError('legend text goes after a kind: service="our code"')
                    else:
                        k, v = t.split("=", 1) if "=" in t else (t, None)
                        if k not in KINDS: raise unknown("kind", k, KINDS)
                        kinds.append((k, text(v) if v.startswith('"') else v) if v else k)
                S["legend"] = (kinds, lines)
            elif key == "animate":
                allow(opts, "seconds")
                if words and not words[0].lower().endswith(".svg"): raise SpecError("animate names the SVG to write first: it ends in .svg")
                block = "animate"; S["anim"] = [words[0] if words else "out-animated.svg", texts[0] if texts else "", number(one(opts, "seconds", 4), "seconds"), []]
            else: raise unknown("statement", key, STATEMENTS)
        except SpecError as e:
            if e.line is None: e.line = n
            raise
        except IndexError:
            raise SpecError(f"'{raw.strip()}' is missing something", n)
    if block == "seq": close(None)

    # every id a line names must be declared, and placed where it is used
    nodes = {x[0] for x in S["nodes"]}; placed = {c for r in S["rows"] for c in r if c}; groups = {g[0] for g in S["groups"]}
    actors = {a[0] for a in S["actors"]}; flat = lambda ss: [s for st in ss for s in (flat(st[1]) if isinstance(st[1], list) else [st])]
    edges = {l[0] for l in S["links"]} | {f"m{i + 1}" for i in range(len(flat(S["steps"] or [])))}
    if "grid" in lines_of and "seq" in lines_of: raise SpecError("a spec draws either a grid (with links) or a seq block, not both", lines_of["seq"])
    if "grid" in lines_of and not S["rows"]: raise SpecError("the grid has no rows: put node ids on indented lines under it", lines_of["grid"])
    if "grid" not in lines_of and "seq" not in lines_of: raise SpecError("nothing to draw: place the nodes in a grid, or write a seq block")
    for row, n in zip(S["rows"], lines_of.get("rows", [])):
        for c in row:
            if c and c not in nodes: raise SpecError(f"the grid names {c}, which no node line declares" + ("".join(f": did you mean {m}?" for m in closest(c, list(nodes)))), n)
    cells = {}
    for r, (row, n) in enumerate(zip(S["rows"], lines_of.get("rows", []))):
        for c, i in enumerate(row):
            if i: cells.setdefault(i, []).append((r, c, n))
    for i, ps in cells.items():                    # an id repeated in the grid spans a rectangle, or boxes would overlap
        rs, cs = {p[0] for p in ps}, {p[1] for p in ps}
        if len(ps) != (max(rs) - min(rs) + 1) * (max(cs) - min(cs) + 1):
            raise SpecError(f"{i} is in cells that are not one rectangle (row {', row '.join(f'{r + 1} column {c + 1}' for r, c, _ in ps)}): "
                            "an id repeated in the grid fills neighbouring cells, across or down", ps[0][2])
    for name, n, between in (("gap_x", max([len(r) for r in S["rows"]] or [1]) - 1, "columns"), ("gap_y", len(S["rows"]) - 1, "rows")):
        g = S["grid"].get(name)
        if isinstance(g, list) and len(g) != n:
            raise SpecError(f"{name} has {len(g)} values but the grid has {n} gap{'' if n == 1 else 's'} between {between}: give one value per gap, or a single value for all", lines_of["grid"])
    if S["links"] and "seq" in lines_of: raise SpecError("link joins nodes of a grid; in a seq block, use msg", seen[("edge", S["links"][0][0])][1])
    for n, id, what, statement in refs:
        if what == "actor": ok, known = id in actors, actors
        elif what == "edge": ok, known = id in edges, edges
        elif what == "member": ok, known = id in placed, placed
        elif what == "end": ok, known = id in placed or id in groups, placed | groups
        else: ok, known = id in placed or id in groups or id in actors, placed | groups | actors
        if ok: continue
        if what in ("member", "end", "node") and id in nodes: raise SpecError(f"{id} is declared on line {seen[('node', id)][1]} but not placed in the grid", n)
        e = unknown({"member": "node", "end": "node or group", "node": "node, group or actor"}.get(what, what), id, sorted(known)); e.line = n; raise e
    if nodes - placed and S["rows"]: print(f"note: {', '.join(sorted(nodes - placed))} declared but not in the grid", file=sys.stderr)
    return S


def run(path, style=None, out_dir=None, png=True, keep=False):
    base = out_dir or os.path.dirname(os.path.abspath(path))
    if style and style not in styles(): sys.exit(f"arko: no style named {style}; the styles are {', '.join(styles())}")
    try: source = open(path, encoding="utf-8").read()
    except OSError as e: sys.exit(f"arko: {e}")
    from_svg = path.lower().endswith(".svg")
    if from_svg:
        source = stored(source)
        if source is None: sys.exit(f"arko: {path} holds no spec (it was not written by arko, or the spec was removed)")
    if style: source = with_style(source, style)      # stored with the drawing, so the next redraw keeps the style
    try: S = parse(source)
    except SpecError as e: sys.exit(f"arko: {path}" + (f", line {e.line}" if e.line else "") + f": {e}")

    try:
        def draw(style):
            d = Diagram(label=S["label"], style=style)
            for id, lines, kind, shape, logo in S["nodes"]: d.node(id, lines, kind, shape, logo)
            if S["rows"]: d.grid(S["rows"], groups=S["groups"], **S["grid"])
            if S["steps"] is not None: d.sequence(S["actors"], S["steps"])
            for id, a, b, label, o in S["links"]: d.link(id, a, b, label, **o)
            if S["legend"]: d.legend(kinds=S["legend"][0], lines=S["legend"][1])
            return d
        auto = S["style"] in (None, "auto"); d = draw("aurora" if auto else S["style"])      # auto, the default: aurora, dark where the reader's system is
        out = os.path.abspath(path) if from_svg and not out_dir else os.path.join(base, S["out"] or os.path.splitext(os.path.basename(path))[0] + ".svg")
        d.metadata = metadata(source)                  # written with the drawing in one step: a failed redraw leaves the old file whole
        d.fit()
        if auto: d.twin = draw("aurora-dark"); d.twin.metadata = d.metadata; d.twin.fit()     # one file, light or dark as the reader's system asks
        P = d.save(out, png=False)
        shot = preview(out, min(1600, int(d.W * 1.6))) if png else None
        if shot: print(f"  look at {shot}", file=sys.stderr)
        if S["anim"]:
            name, title, seconds, frames = S["anim"]; anim = os.path.join(os.path.dirname(out) if from_svg else base, name)
            tmp = os.path.join(tempfile.gettempdir(), "arko"); os.makedirs(tmp, exist_ok=True)
            d.save_animated(anim, title, frames, seconds=seconds, png=png, sheet_dir=tmp)
        if not from_svg and not keep and not P:
            os.remove(path); print(f"  the spec is stored in {os.path.basename(out)}; {os.path.basename(path)} removed", file=sys.stderr)
    except (SpecError, ValueError, OSError) as e:
        sys.exit(f"arko: {path}: {e}")
    except KeyError as e:
        sys.exit(f"arko: {path}: {e} is not a node, group or kind in this spec")


def outdated(paths):
    """Print this arko's version, then each diagram under paths that an older one drew, with the command that redraws it."""
    print(f"arko {VERSION}")
    def svgs(p):
        if not os.path.isdir(p): yield p, True; return
        for d, dirs, files in os.walk(p):
            dirs[:] = sorted(x for x in dirs if not x.startswith("."))
            yield from ((os.path.join(d, f), False) for f in sorted(files) if f.lower().endswith(".svg"))
    num = lambda v: tuple(int(x) for x in v.split(".")) if re.fullmatch(r"\d+(\.\d+)*", v or "") else ()
    n = same = 0
    for p, named in (s for p in paths for s in svgs(p)):
        try: text = open(p, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError) as e:
            if named: print(f"  {p}: {e}")
            continue
        m = re.search(r'\sdata-arko-version="([^"]*)"', text[:text.find(">", text.find("<svg")) + 1])
        spec = stored(text) is not None
        if not (m or spec):
            if named: print(f"  {p}: not drawn by arko")
            continue
        n += 1; v = m.group(1) if m else None
        if num(v) == num(VERSION): same += 1; continue
        if num(v) > num(VERSION): print(f"  {p}: drawn by arko {v}, newer than this one: update the skill"); continue
        print(f"  {p}: drawn " + (f"by arko {v}" if v else "before arko had versions") + ": " +
              (f"redraw it with arko.py {p}" if spec else "redraw the diagram it was made from"))
    if paths: print(f"  {same} of {n} diagrams drawn by this version")


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):           # labels may be in any script, whatever the console's own encoding
        try: stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError): pass
    args = sys.argv[1:]; kw = {}
    if "--spec" in args:
        args.remove("--spec")
        if len(args) != 1: sys.exit(__doc__)
        try: s = stored(open(args[0], encoding="utf-8").read())
        except OSError as e: sys.exit(f"arko: {e}")
        if s is None: sys.exit(f"arko: {args[0]} holds no spec")
        print(s); sys.exit(0)
    if "--version" in args:
        args.remove("--version"); outdated(args); sys.exit(0)
    if "--no-png" in args: args.remove("--no-png"); kw["png"] = False
    if "--keep" in args: args.remove("--keep"); kw["keep"] = True
    for flag, key in (("--style", "style"), ("--out-dir", "out_dir")):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args): sys.exit(f"arko: {flag} needs a value")
            kw[key] = args[i + 1]; del args[i:i + 2]
    if len(args) != 1: sys.exit(__doc__)
    run(args[0], **kw)
