"""Read a spec, draw it, check it: everything arko.py does. It is a module so that Python keeps it compiled between runs.
The format is described in SKILL.md and REFERENCE.md."""
import os, re, sys
from diagram import VERSION, FORMS, HEADS, Diagram, logos, styles, text_width
import diagram

USAGE = """Draw a diagram from a spec:  arko.py [options] spec.txt | diagram.svg
Writes the SVG with the spec stored inside it, prints its size and the problems the checker finds, and renders
a preview PNG in the temp folder. A diagram is one file: when the check is clean the spec file is removed, and
the SVG itself can be given back to redraw it.
  --keep            leave the spec file        --no-png        no preview
  --style NAME      draw in this style         --out-dir DIR   write the SVG there
  --png FILE        also write a PNG to keep   --strict        exit with 2 when the checker finds a problem
  arko.py --spec diagram.svg               print the spec stored in an SVG
  arko.py --version [SVG or folder ...]    this arko's version, and the diagrams an older one drew
  arko.py --from-mermaid file.mmd          print a spec to start from, for a Mermaid flowchart or sequence diagram"""

SHAPES = ("box", "store", "pill", "dot", "end", "person", "table") + FORMS
KINDS = ("service", "screen", "store", "external", "runtime", "good", "bad", "held", "neutral")
STATEMENTS = ("label", "out", "style", "node", "grid", "group", "link", "seq", "legend", "animate", "class", "set", "direction", "mindmap", "timeline", "kanban", "git")
FLAGS = ("dashed", "thick", "line", "both", "curve")                    # the words a link takes after its ends
CYCLE = ("screen", "runtime", "store", "bad", "service", "external")    # the colours branches, lanes and columns take in turn
LOOKS = ("fill", "stroke", "ink", "opacity")                            # a node's own colours, on its line or from a class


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
        elif c == "#" and (not cur or cur[-1] == '"'): break      # also straight after a closing quote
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


def unq(v):
    return text(v) if v and v.startswith('"') else v


def looks(opts):
    """The fill=, stroke=, ink= and opacity= of a line, checked."""
    out = {}
    for k in LOOKS:
        v = one(opts, k)
        if v is None: continue
        if k == "opacity":
            if not 0 < number(v, "opacity") <= 1: raise SpecError(f"opacity is between 0 and 1, not {v}")
        elif not re.fullmatch(r"#[0-9A-Fa-f]{3,8}|[A-Za-z]+", v): raise SpecError(f"{k}= takes a colour such as #E0E7FF or a colour's name, not '{v}'")
        out[k] = v
    return out


def linked(opts):
    """(href, tooltip) of a line, either None. A link goes to a web page, a mail address, or a path."""
    href, tip = unq(one(opts, "href")), unq(one(opts, "tip"))
    m = re.match(r"\s*([A-Za-z][A-Za-z0-9+.-]*):", href or "")
    if m and m.group(1).lower() not in ("http", "https", "mailto"): raise SpecError(f"href= takes an http, https or mailto address or a path, not {m.group(1)}:")
    return (href, tip) if href or tip else None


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


def temp():
    """This user's own folder for previews, in the temp folder."""
    import tempfile
    d = os.path.join(tempfile.gettempdir(), f"arko-{os.getuid()}" if hasattr(os, "getuid") else "arko"); os.makedirs(d, mode=0o700, exist_ok=True)
    return d


def preview(svg_path, width, to=None):
    try:
        from render import render
        return render(svg_path, to or os.path.join(temp(), os.path.basename(svg_path)[:-4] + ".png"), width)
    except Exception:
        return None


def show(path):
    """A path as it is printed: from the working folder when that is shorter."""
    try: rel = os.path.relpath(path)
    except ValueError: return path
    return rel if len(rel) < len(path) else path


def include(source, base, depth=0):
    """The spec with every `include file` line replaced by that file's lines, so that the SVG stores all of it."""
    if "include" not in source: return source
    out = []
    for raw in source.split("\n"):
        toks = raw.split(None, 1)
        if len(toks) == 2 and toks[0] == "include" and not raw[:1].isspace():
            if depth > 4: raise SpecError("include goes more than five files deep: a file includes itself")
            p = os.path.join(base, unq(toks[1].strip()))
            try: out.append(include(open(p, encoding="utf-8-sig").read().rstrip("\n"), os.path.dirname(p), depth + 1))
            except (OSError, UnicodeDecodeError) as e: raise SpecError(f"include: {e}")
        else: out.append(raw)
    return "\n".join(out)


def parse(source):
    """The statements of a spec. Raises SpecError, with its line, for a word, option or id it does not know."""
    S = dict(label="", style=None, out=None, nodes=[], rows=[], grid={}, groups=[], links=[], actors=[], steps=None, legend=None, anim=None,
             info={}, look={}, images={}, numbered=False, boxes=[], rtl=False, airy=False)
    seen, refs, lines_of = {}, [], {}        # seen: (namespace, id) -> (what, line); refs: (line, id, what it must be, statement)
    block, stack, opened = None, [], []      # opened: (title, line) of the frames not yet closed by `end`
    names, classes, own, wears, busy, held = {}, {}, {}, {}, {}, []     # set names; class -> (looks, patterns); a node's own looks; its classes; open activations; lines of a block drawn at its end

    def declare(id, what, n, space="node"):
        if (space, id) in seen:
            w, m = seen[(space, id)]; raise SpecError(f"{id} is declared twice: as {'an' if w[0] in 'aeiou' else 'a'} {w} on line {m}, and again here")
        seen[(space, id)] = (what, n)

    def check_logo(opts):
        logo = one(opts, "logo")
        if logo is not None and logo not in logos():
            raise SpecError(f"no logo named {logo}; bundled: {', '.join(logos())}. Save another from https://cdn.simpleicons.org/{logo} as logos/{logo}.svg beside the spec")
        return logo

    def dress(id, opts, n):
        """Keep the link, tooltip, colours and classes a node or actor line gives."""
        if linked(opts): S["info"][id] = linked(opts)
        if looks(opts): own[id] = looks(opts)
        if "class" in opts: wears[id] = (one(opts, "class").split(","), n)

    def close(n):
        if opened: raise SpecError(f'frame "{opened[-1][0]}" on line {opened[-1][1]} has no `end`', opened[-1][1])

    def node(id, lines, kind, shape, n, logo=None):
        declare(id, "node", n); S["nodes"].append((id, lines, kind, shape, logo))

    def link(a, b, label=None, id=None, n=None, **o):
        id = id or f"l{len(S['links']) + 1}"; declare(id, "link", n, space="edge"); S["links"].append((id, a, b, label, o))

    def grid(rows, n, **gaps):
        w = max(len(r) for r in rows); S["rows"] = [r + [None] * (w - len(r)) for r in rows]; lines_of["rows"] = [n] * len(rows); S["grid"] = gaps

    def built(kind, n):
        """Draw a mindmap, timeline, kanban or git block: each becomes nodes on a grid, with their links and groups."""
        S["airy"] = True; lead = kind != "mindmap"                               # every line but a mind map's starts with a word that says what it is
        items = [(m, len(raw) - len(raw.lstrip()), *split(tokens(raw)[lead:]), tokens(raw)[0]) for m, raw in held]; held.clear()
        if not items: raise SpecError(f"the {kind} block is empty: its lines go indented under it", n)
        if kind == "mindmap":                                  # depth is the column; a topic spans the rows of its sub-topics
            tree, path = [], []                                # tree: [id, lines, kind, children]; path: (indent, index) of the open topics
            for m, ind, words, texts, opts, key in items:
                if len(texts) != 1 or opts: raise SpecError('a mind map line is one topic in quotes, indented under the topic it belongs to: "Topic"', m)
                bad = [w for w in words if w not in KINDS]
                if len(bad) > 1: raise unknown("kind", bad[1], KINDS)
                while path and path[-1][0] >= ind: path.pop()
                if not path and tree: raise SpecError("a mind map has one central topic: indent this line under it", m)
                tree.append([bad[0] if bad else f"n{len(tree) + 1}", texts[0].split("\n"), next((w for w in words if w in KINDS), None), []])
                if path: tree[path[-1][1]][3].append(len(tree) - 1)
                path.append((ind, len(tree) - 1))
            rows = []
            def place(i, depth, kind):
                id, lines, _, kids = tree[i]; top = len(rows)
                if not kids: rows.append({})
                for j, c in enumerate(kids): place(c, depth + 1, tree[c][2] or (CYCLE[j % len(CYCLE)] if depth == 0 else kind))
                for r in rows[top:]: r[depth] = id
                node(id, lines, kind, "pill", n)
                for c in kids: link(id, tree[c][0], n=n, curve=True, head="none")
            place(0, 0, tree[0][2] or "service"); w = max(max(r) for r in rows) + 1
            grid([[r.get(c) for c in range(w)] for r in rows], n, gap_x=36, gap_y=10)
        elif kind == "timeline":                               # a row of dates, what happened at each one under it
            cols = []
            for k, (m, ind, words, texts, opts, key) in enumerate(items, 1):
                if key != "at" or not texts or opts: raise SpecError('a timeline line is a date, then what happened: at "2024" "First release" "Second office"', m)
                for w in words:
                    if w not in KINDS: raise unknown("kind", w, KINDS)
                node(f"t{k}", texts[0].split("\n"), words[0] if words else "service", "pill", n); cols.append([f"t{k}"])
                for j, t in enumerate(texts[1:], 1): node(f"t{k}_{j}", t.split("\n"), "neutral", "box", n); link(cols[-1][-1], f"t{k}_{j}", n=n, head="none"); cols[-1].append(f"t{k}_{j}")
                if k > 1: link(f"t{k - 1}", f"t{k}", n=n, head="none")
            grid([[c[r] if r < len(c) else None for c in cols] for r in range(max(map(len, cols)))], n, gap_x=28, gap_y=16)
        elif kind == "kanban":                                 # a column is a group, its cards the nodes in it
            cols = []
            for k, (m, ind, words, texts, opts, key) in enumerate(items, 1):
                if key != "col" or len(texts) < 2 or opts: raise SpecError('a kanban line is a column\'s title, then its cards: col "Doing" "Write the guide" "Fix the build"', m)
                for w in words:
                    if w not in KINDS: raise unknown("kind", w, KINDS)
                kd = words[0] if words else CYCLE[(k - 1) % len(CYCLE)]; cols.append([f"k{k}_{j}" for j in range(1, len(texts))])
                for j, t in enumerate(texts[1:], 1): node(f"k{k}_{j}", t.split("\n"), kd, "box", n)
                declare(f"col{k}", "group", n); S["groups"].append((f"col{k}", texts[0], cols[-1], kd))
            grid([[c[r] if r < len(c) else None for c in cols] for r in range(max(map(len, cols)))], n, gap_x=None, gap_y=12)
        else:                                                  # git: a lane per branch, a column per commit
            lanes, tip, lane_of, cur, cells = ["main"], {}, {}, "main", []
            def commit(text, m):
                id = f"c{len(cells) + 1}"; node(id, (text or id).split("\n"), CYCLE[(lanes.index(cur) + 4) % len(CYCLE)], "pill", m)
                if tip.get(cur): link(tip[cur], id, n=m, **({} if lane_of[tip[cur]] == cur else {"via": "v", "shift": 12}))     # a branch leaves beside where a merge arrives
                cells.append((id, cur)); lane_of[id] = cur; tip[cur] = id
                return id
            for m, ind, words, texts, opts, key in items:
                if opts or len(texts) > 1 or len(words) > 1: raise SpecError('a git line is one of: commit "text", branch NAME, checkout NAME, merge NAME "text"', m)
                if key == "commit" and not words: commit(texts[0] if texts else None, m)
                elif key == "branch" and words and not texts:
                    if words[0] in lanes: raise SpecError(f"branch {words[0]} exists already", m)
                    lanes.append(words[0]); tip[words[0]] = tip.get(cur); cur = words[0]
                elif key in ("checkout", "switch") and words and not texts:
                    if words[0] not in lanes: raise unknown("branch", words[0], lanes)
                    cur = words[0]
                elif key == "merge" and words:
                    if words[0] not in lanes: raise unknown("branch", words[0], lanes)
                    if words[0] == cur or not tip.get(words[0]): raise SpecError(f"merge takes another branch that has a commit, not {words[0]}", m)
                    other = tip[words[0]]; id = commit(texts[0] if texts else f"merge {words[0]}", m); link(other, id, n=m, via="h")
                else: raise SpecError('a git line is one of: commit "text", branch NAME, checkout NAME, merge NAME "text"', m)
            for name in lanes: node(f"lane_{name}", [f"**{name}**"], "neutral", "text", n)
            grid([[f"lane_{name}"] + [id if lane == name else None for id, lane in cells] for name in lanes], n, gap_x=24, gap_y=26)

    for n, raw in enumerate(source.splitlines(), 1):
        try:
            if names and "$" in raw: raw = re.sub(r"\$\{(\w+)\}|\$(\w+)", lambda m: names.get(m.group(1) or m.group(2), m.group(0)), raw)
            toks = tokens(raw)
            if not toks: continue
            indented = raw[:1].isspace(); key, rest = toks[0], toks[1:]
            if block in ("mindmap", "timeline", "kanban", "git") and indented: held.append((n, raw)); continue
            if block == "grid" and indented:
                if any(t.startswith('"') or "=" in t for t in toks): raise SpecError("a grid row holds node ids and - for an empty cell, nothing else")
                S["rows"].append([None if t == "-" else t for t in toks]); lines_of.setdefault("rows", []).append(n); continue
            if block == "seq" and indented:
                words, texts, opts = split(rest)
                if key == "actor":
                    allow(opts, "logo", "href", "tip", "class", *LOOKS)
                    if not words or not texts: raise SpecError('actor needs an ID, then its name in quotes: actor b screen "Browser"')
                    for w in words[1:]:
                        if w not in KINDS and w != "person": raise unknown("kind", w, KINDS + ("person",))
                    declare(words[0], "actor", n); dress(words[0], opts, n)
                    S["actors"].append((words[0], texts, next((w for w in words[1:] if w in KINDS), "service"), check_logo(opts), "person" in words[1:]))
                elif key == "msg":
                    allow(opts)
                    if len(words) < 2: raise SpecError('msg needs FROM TO "label"')
                    flags = tuple(words[2:])
                    for w in flags:
                        if w not in ("dashed", "+", "-", "create", "destroy", "async"): raise unknown("word in a msg line", w, ("dashed", "create", "destroy", "async"))
                    if len(texts) > 1: raise SpecError("a message has one label: write \\n inside it for a second line")
                    if "+" in flags: busy[words[1]] = busy.get(words[1], 0) + 1
                    if "-" in flags:
                        if not busy.get(words[0]): raise SpecError(f"- ends the busy bar of {words[0]}, and none is open: an earlier message to {words[0]} takes +")
                        busy[words[0]] -= 1
                    refs += [(n, words[0], "actor", "msg"), (n, words[1], "actor", "msg")]
                    flags = tuple(w for w in flags if w != "dashed")
                    stack[-1].append((words[0], words[1], texts[0] if texts else "") + ((True,) if "dashed" in words[2:] and not flags else ()) + (("dashed" in words[2:], flags) if flags else ()))
                elif key == "note":
                    allow(opts)
                    if not 1 <= len(words) <= 2 or len(texts) != 1: raise SpecError('note needs one actor, or the first and last of several, then its text: note pay "retries twice"')
                    refs += [(n, w, "actor", "note") for w in words]; stack[-1].append(("note", (words[0], words[-1]), texts[0]))
                elif key == "frame":
                    allow(opts)
                    if words or len(texts) != 1: raise SpecError('frame needs its title in quotes, and nothing else: frame "charge declined"')
                    inner = []; stack[-1].append((texts[0], inner)); stack.append(inner); opened.append((texts[0], n))
                elif key == "else":
                    if not opened: raise SpecError("else divides a frame in two, and no frame is open")
                    if words or opts or len(texts) != 1: raise SpecError('else needs the title of the other case in quotes: else "charge declined"')
                    stack[-1].append(("else", (), texts[0]))
                elif key == "end":
                    if not opened: raise SpecError("end closes a frame, and no frame is open")
                    stack.pop(); opened.pop()
                elif key == "box":
                    allow(opts)
                    if len(texts) != 1 or not words: raise SpecError('box needs a title, then the actors it holds: box "Our side" api db')
                    refs += [(n, w, "actor", "box") for w in words]; S["boxes"].append((texts[0], words)); lines_of.setdefault("boxes", []).append(n)
                else: raise unknown("statement in a seq block", key, ("actor", "msg", "note", "frame", "else", "end", "box"))
                continue
            if block == "animate" and indented:
                if key != "frame": raise unknown("statement in an animate block", key, ("frame",))
                words, texts, opts = split(rest); allow(opts, "nodes", "edges")
                if words or len(texts) != 1: raise SpecError('an animation frame needs its caption in quotes: frame "1 · The browser asks" nodes=web,api edges=a1')
                nodes = [x for x in one(opts, "nodes", "").split(",") if x]; edges = [x for x in one(opts, "edges", "").split(",") if x]
                refs += [(n, x, "node", "frame") for x in nodes] + [(n, x, "edge", "frame") for x in edges]
                S["anim"][3].append((texts[0], nodes, edges)); continue
            if block == "seq": close(n)
            if block in ("mindmap", "timeline", "kanban", "git"): built(block, lines_of[block])
            block = None; words, texts, opts = split(rest)
            if key == "label": S["label"] = texts[0] if texts else " ".join(rest)
            elif key == "set":
                if len(rest) < 2 or not re.fullmatch(r"\w+", rest[0]): raise SpecError("set needs a name, then what it stands for: set db PostgreSQL. Write $db where it should appear")
                names[rest[0]] = " ".join(unq(t) for t in rest[1:])
            elif key == "direction":
                if words not in (["rtl"], ["ltr"]): raise SpecError("direction is rtl or ltr")
                S["rtl"] = words == ["rtl"]
            elif key == "style":
                if len(words) != 1: raise SpecError(f"style needs one name: {', '.join(styles())}")
                if words[0] not in styles(): raise unknown("style", words[0], styles())
                S["style"] = words[0]
            elif key == "out":
                S["out"] = words[0] if words else texts[0]
                if not S["out"].lower().endswith(".svg"): raise SpecError("out names the SVG to write: it ends in .svg")
            elif key == "class":
                allow(opts, *LOOKS)
                if not words or texts or not looks(opts): raise SpecError("class needs a name and colours, then the nodes that wear it: class hot fill=#FEE2E2 stroke=#DC2626 api db*")
                classes[words[0]] = (looks(opts), words[1:])
            elif key == "node":
                allow(opts, "kind", "logo", "href", "tip", "class", "image", *LOOKS)
                if not words: raise SpecError('node needs an ID, then its name in quotes: node api service "API"')
                for w in words[1:]:
                    if w not in SHAPES and w not in KINDS: raise unknown("word in a node line", w, SHAPES + KINDS)
                shape = next((w for w in words[1:] if w in SHAPES), "box")
                kind = choice(opts, "kind", KINDS) or next((w for w in words[1:] if w in KINDS and w != "store"), None)
                bare = shape in ("dot", "end", "choice", "bar")
                if bare and texts: raise SpecError(f"a {shape} has no text: node {words[0]} {shape}")
                if not bare and not texts and shape != "image": raise SpecError(f'node {words[0]} needs its name in quotes: node {words[0]} "Name"')
                if one(opts, "logo") and shape not in ("box", "store"): raise SpecError(f"only a box or a store carries a logo, not a {shape}")
                if (shape == "image") != ("image" in opts): raise SpecError('an image node names its picture, and only an image node does: node pic image image=photo.png "Caption"')
                if shape == "image": S["images"][words[0]] = unq(one(opts, "image"))
                if shape in ("note", "code", "table"): texts = [l for t in texts for l in t.split("\n")]
                dress(words[0], opts, n); node(words[0], texts, kind, shape, n, check_logo(opts))
            elif key == "grid":
                allow(opts, "gap_x", "gap_y")
                if words or texts: raise SpecError("grid takes only gap_x= and gap_y=; its rows go on the indented lines under it")
                if "grid" in lines_of: raise SpecError(f"a spec has one grid, and there is one on line {lines_of['grid']}")
                block = "grid"; lines_of["grid"] = n; S["grid"] = dict(gap_x=gaps(opts, "gap_x"), gap_y=gaps(opts, "gap_y"))
            elif key in ("mindmap", "timeline", "kanban", "git"):
                if rest: raise SpecError(f"{key} stands alone; its lines go indented under it")
                if "grid" in lines_of: raise SpecError(f"a spec has one grid, mindmap, timeline, kanban or git block, and there is one on line {lines_of['grid']}")
                block = key; lines_of["grid"] = lines_of[key] = n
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
                allow(opts, "shift", "via", "side", "at", "anchor", "color", "head", "tail", "from", "to")
                ends = [w for w in words if w not in FLAGS]; flags = [w for w in words if w in FLAGS]
                if len(ends) < 2: raise SpecError('link needs FROM TO ["label"], with an ID first when an animation names it')
                if len(ends) > 3: raise unknown("word in a link line", ends[3], FLAGS)
                if len(texts) > 1: raise SpecError("a link has one label: write \\n inside it for a second line")
                at = one(opts, "at"); shift = one(opts, "shift"); color = one(opts, "color")
                if at is not None and not re.fullmatch(r"-?[\d.]+,-?[\d.]+", at): raise SpecError(f"at= takes X,Y in pixels, not '{at}'")
                if color and not re.fullmatch(r"#[0-9A-Fa-f]{3,8}|[A-Za-z]+", color): raise SpecError(f"color= takes a colour such as #6366F1, not '{color}'")
                if ("line" in flags) + ("both" in flags) + ("head" in opts or "tail" in opts) > 1: raise SpecError("a link's ends are given once: by line, by both, or by head= and tail=")
                refs += [(n, ends[-2], "end", "link"), (n, ends[-1], "end", "link")]; near = (unq(one(opts, "from")), unq(one(opts, "to")))
                link(ends[-2], ends[-1], (texts[0].split("\n") if "\n" in texts[0] else texts[0]) if texts and texts[0] else None, ends[0] if len(ends) == 3 else None, n,
                     shift=number(shift, "shift") if shift else 0, via=choice(opts, "via", ("h", "v")), side=choice(opts, "side", ("t", "b", "l", "r")),
                     anchor=choice(opts, "anchor", ("start", "middle", "end")), color=color, at=tuple(float(v) for v in at.split(",")) if at else None,
                     dashed="dashed" in flags, thick="thick" in flags, line="line" in flags, both="both" in flags, curve="curve" in flags,
                     head=choice(opts, "head", HEADS), tail=choice(opts, "tail", HEADS), near=near if any(near) else None)
            elif key == "seq":
                if texts or opts or words not in ([], ["numbered"]): raise SpecError("seq stands alone, or with numbered; its actors and messages go on the indented lines under it")
                if "seq" in lines_of: raise SpecError(f"a spec has one seq block, and there is one on line {lines_of['seq']}")
                block = "seq"; lines_of["seq"] = n; S["steps"] = []; stack = [S["steps"]]; S["numbered"] = bool(words)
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
                    elif t == "auto": kinds = "auto"
                    else:
                        k, v = t.split("=", 1) if "=" in t else (t, None)
                        if k not in KINDS: raise unknown("kind", k, KINDS + ("auto",))
                        if kinds != "auto": kinds.append((k, text(v) if v.startswith('"') else v) if v else k)
                S["legend"] = (kinds, lines)
            elif key == "animate":
                allow(opts, "seconds")
                if words and not words[0].lower().endswith(".svg"): raise SpecError("animate names the SVG to write first: it ends in .svg")
                seconds = number(one(opts, "seconds", 4), "seconds")
                if seconds <= 0: raise SpecError("seconds is how long each frame shows: more than 0")
                block = "animate"; S["anim"] = [words[0] if words else "out-animated.svg", texts[0] if texts else "", seconds, []]
            else: raise unknown("statement", key, STATEMENTS)
        except SpecError as e:
            if e.line is None: e.line = n
            raise
        except IndexError:
            raise SpecError(f"'{raw.strip()}' is missing something", n)
    if block == "seq": close(None)
    if block in ("mindmap", "timeline", "kanban", "git"): built(block, lines_of[block])

    # every id a line names must be declared, and placed where it is used
    nodes = {x[0] for x in S["nodes"]}; placed = {c for r in S["rows"] for c in r if c}; groups = {g[0] for g in S["groups"]}
    actors = {a[0] for a in S["actors"]}; flat = lambda ss: [s for st in ss for s in (flat(st[1]) if isinstance(st[1], list) else [st])]
    edges = {l[0] for l in S["links"]} | {f"m{i + 1}" for i in range(sum(not isinstance(s[1], tuple) for s in flat(S["steps"] or [])))}
    if "grid" in lines_of and "seq" in lines_of: raise SpecError("a spec draws either a grid (with links) or a seq block, not both", lines_of["seq"])
    if "grid" in lines_of and not S["rows"]: raise SpecError("the grid has no rows: put node ids on indented lines under it", lines_of["grid"])
    if "grid" not in lines_of and "seq" not in lines_of: raise SpecError("nothing to draw: place the nodes in a grid, or write a seq block")
    if "seq" in lines_of and not S["actors"]: raise SpecError('the seq block has no actors: actor b screen "Browser"', lines_of["seq"])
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
    width = max([len(r) for r in S["rows"]] or [1])
    for name, n, between in (("gap_x", width - 1, "columns"), ("gap_y", len(S["rows"]) - 1, "rows")):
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
    order = [a[0] for a in S["actors"]]
    for (title, members), n in zip(S["boxes"], lines_of.get("boxes", [])):
        at = sorted(order.index(m) for m in members)
        if at != list(range(at[0], at[0] + len(at))): raise SpecError(f'the actors of box "{title}" are not neighbours: declare them one after another', n)
    if nodes - placed and S["rows"]: print(f"note: {', '.join(sorted(nodes - placed))} declared but not in the grid", file=sys.stderr)

    if S["rows"] and S["grid"].get("gap_x") is None and width > 1:       # no gaps given: each takes the longest label of an arrow between its two columns
        span = {i: ({p[0] for p in ps}, min(p[1] for p in ps), max(p[1] for p in ps)) for i, ps in cells.items()}; auto = [None] * (width - 1)
        for id, a, b, label, o in S["links"]:
            if a not in span or b not in span or not span[a][0] & span[b][0]: continue
            (_, a0, a1), (_, b0, b1) = span[a], span[b]; c = a1 if b0 == a1 + 1 else b1 if a0 == b1 + 1 else None
            if c is None: continue
            for t in (label if isinstance(label, list) else [label]) + ["  ".join(x or "" for x in o["near"]) + "      " if o.get("near") else None]:
                if t and (auto[c] is None or text_width(t, 11) > text_width(auto[c], 11)): auto[c] = t
        if any(auto): S["grid"]["gap_x"] = auto
    if S["rtl"]:                                   # right to left: the grid and the actors mirrored
        S["rows"] = [r[::-1] + [] for r in ([row + [None] * (width - len(row)) for row in S["rows"]])]; S["actors"].reverse()
        if isinstance(S["grid"].get("gap_x"), list): S["grid"]["gap_x"].reverse()
    if classes or own or wears:                    # a node's colours: its classes in the order they were declared, then its own
        import fnmatch
        for name, (attrs, pats) in classes.items():
            for p in pats:
                if "*" not in p and "?" not in p and p not in nodes and p not in actors: raise unknown(f"node for class {name}", p, sorted(list(nodes) + list(actors)))
        for id in list(nodes) + list(actors):
            look = {}
            for name, (attrs, pats) in classes.items():
                if any(fnmatch.fnmatchcase(id, p) for p in pats): look.update(attrs)
            for name in wears.get(id, ((), 0))[0]:
                if name not in classes: e = unknown("class", name, sorted(classes)); e.line = wears[id][1]; raise e
                look.update(classes[name][0])
            look.update(own.get(id, {}))
            if look: S["look"][id] = look
    return S


QUIET = ("dot", "end", "choice", "bar", "text", "image", "code", "note")     # shapes a legend made by `legend auto` leaves out
LOGOS = ('<metadata id="arko-logos">', "</metadata>")


def kept_logos(svg_text):
    """The logos an SVG carries for its own redraw: name -> (path, brand colour)."""
    a = svg_text.find(LOGOS[0]); b = svg_text.find(LOGOS[1], a)
    return {} if a < 0 or b < 0 else {n: (p, c if c != "-" else None) for n, c, p in (l.split(" ", 2) for l in svg_text[a + len(LOGOS[0]):b].strip().split("\n") if l.count(" ") > 1)}


def picture(path, here):
    """An image node's picture as it goes into the SVG: a web address as it is, a file as a data: URL, so the SVG stays one file."""
    if re.match(r"https?://|data:image/", path): return path
    kinds = {"png": "png", "jpg": "jpeg", "jpeg": "jpeg", "gif": "gif", "webp": "webp", "svg": "svg+xml"}; ext = path.rsplit(".", 1)[-1].lower()
    if ext not in kinds: raise SpecError(f"image= takes a png, jpg, gif, webp or svg file, or an https address, not {path}")
    import base64
    return f"data:image/{kinds[ext]};base64," + base64.b64encode(open(os.path.join(here, path), "rb").read()).decode()


def run(path, style=None, out_dir=None, png=True, keep=False, strict=False, png_to=None):
    here = os.path.dirname(os.path.abspath(path)); base = out_dir or here
    if style and style not in styles(): sys.exit(f"arko: no style named {style}; the styles are {', '.join(styles())}")
    try: source = open(path, encoding="utf-8-sig").read()
    except OSError as e: sys.exit(f"arko: {e}")
    except UnicodeDecodeError: sys.exit(f"arko: {path} is not UTF-8 text: save the spec as UTF-8")
    from_svg = path.lower().endswith(".svg")
    if from_svg:
        diagram.EXTRA.update(kept_logos(source)); source = stored(source)
        if source is None: sys.exit(f"arko: {path} holds no spec (it was not written by arko, or the spec was removed)")
    source = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", source)     # characters no XML file may hold
    diagram.LOGO_DIRS.insert(0, os.path.join(here, "logos"))
    try:
        if not from_svg: source = include(source, here)               # a redrawn SVG reads no other file
        if style: source = with_style(source, style)                  # stored with the drawing, so the next redraw keeps the style
        S = parse(source); images = {i: picture(p, here) for i, p in S["images"].items()}
    except SpecError as e: sys.exit(f"arko: {path}" + (f", line {e.line}" if e.line else "") + f": {e}")
    except OSError as e: sys.exit(f"arko: {path}: {e}")

    try:
        def draw(style):
            d = Diagram(label=S["label"], style=style); d.info, d.look, d.airy = S["info"], S["look"], S["airy"]
            for id, lines, kind, shape, logo in S["nodes"]: d.node(id, lines, kind, shape, logo, images.get(id))
            if S["rows"]: d.grid(S["rows"], groups=S["groups"], **S["grid"])
            if S["steps"] is not None: d.sequence(S["actors"], S["steps"], numbered=S["numbered"], boxes=S["boxes"])
            for id, a, b, label, o in S["links"]: d.link(id, a, b, label, **o)
            if S["legend"]:
                kinds, lines = S["legend"]
                if kinds == "auto": kinds = list(dict.fromkeys([v[1] for i, v in getattr(d, "specs", {}).items() if i in d.rect and v[2] not in QUIET] + [a[2] for a in S["actors"]]))
                d.legend(kinds=kinds, lines=lines)
            return d
        auto = S["style"] in (None, "auto", "switch"); d = draw("aurora" if auto else S["style"])      # auto, the default: aurora, dark where the reader's system is
        if from_svg: out = os.path.join(out_dir, os.path.basename(path)) if out_dir else os.path.abspath(path)     # an SVG is redrawn where it is, whatever its spec says
        else: out = os.path.join(base, S["out"] or os.path.splitext(os.path.basename(path))[0] + ".svg")
        own = [n for n in dict.fromkeys([x[4] for x in S["nodes"]] + [a[3] for a in S["actors"]]) if n and not os.path.exists(os.path.join(diagram.LOGO_DIR, n + ".svg"))]
        carried = "".join(f"{n} {diagram.logo_data(n)[1] or '-'} {diagram.logo_data(n)[0]}\n" for n in own)          # logos that are not arko's own travel with the SVG
        d.metadata = metadata(source) + (f"{LOGOS[0]}\n{carried}{LOGOS[1]}\n" if carried else "")                  # written with the drawing in one step: a failed redraw leaves the old file whole
        d.fit()
        if auto: d.twin = draw("aurora-dark"); d.twin.metadata = d.metadata; d.twin.fit(); d.switch = S["style"] == "switch"     # one file, light or dark
        P = d.save(out, quiet=True)
        shot = preview(out, min(1600, int(d.W * 1.25))) if png else None
        print(f"{show(out)}: {d.W}x{d.H}px, {len(d.rect)} nodes, {len(d.edges)} arrows ({sum(len(e['pts']) == 2 for e in d.edges.values())} straight)", file=sys.stderr)
        seen = f"look at {shot}" if shot else "no preview: install rsvg-convert or Chrome to see the drawing" if png else ""
        print("  " + (f"{len(P)} problem{'s' * (len(P) > 1)}" if P else "no problems") + (f"; {seen}" if seen else ""), file=sys.stderr)
        for p in P[:10]: print("  - " + p, file=sys.stderr)
        if len(P) > 10: print(f"  - and {len(P) - 10} more: fix these first", file=sys.stderr)
        if png_to:
            kept = preview(out, min(3200, int(d.W * 2)), os.path.abspath(png_to))
            print(f"  wrote {show(kept)}" if kept else f"  {png_to} not written: no renderer (install rsvg-convert or Chrome)", file=sys.stderr)
        if S["anim"]:
            name, title, seconds, frames = S["anim"]; anim = os.path.join(os.path.dirname(out), os.path.basename(name)) if from_svg else os.path.join(base, name)
            d.save_animated(anim, title, frames, seconds=seconds, png=png, sheet_dir=temp() if png else None, name=show(anim))
        if not from_svg and not keep and not P:
            os.remove(path); print(f"  spec stored in {os.path.basename(out)}; {os.path.basename(path)} removed", file=sys.stderr)
        if strict and P: sys.exit(2)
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


def main(args):
    for stream in (sys.stdout, sys.stderr):           # labels may be in any script, whatever the console's own encoding
        try: stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError): pass
    kw = {}
    for flag in ("--spec", "--from-mermaid"):
        if flag in args:
            args.remove(flag)
            if len(args) != 1: sys.exit(USAGE)
            try: s = open(args[0], encoding="utf-8-sig").read()
            except (OSError, UnicodeDecodeError) as e: sys.exit(f"arko: {args[0]}: {e}")
            if flag == "--spec":
                s = stored(s)
                if s is None: sys.exit(f"arko: {args[0]} holds no spec")
            else:
                import mermaid
                try: s = mermaid.convert(s)
                except ValueError as e: sys.exit(f"arko: {args[0]}: {e}")
            print(s); return
    if "--version" in args:
        args.remove("--version"); outdated(args); return
    for flag, key, value in (("--no-png", "png", False), ("--keep", "keep", True), ("--strict", "strict", True)):
        if flag in args: args.remove(flag); kw[key] = value
    for flag, key in (("--style", "style"), ("--out-dir", "out_dir"), ("--png", "png_to")):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args): sys.exit(f"arko: {flag} needs a value")
            kw[key] = args[i + 1]; del args[i:i + 2]
    if len(args) != 1 or args[0].startswith("--"): sys.exit(USAGE)
    run(args[0], **kw)
