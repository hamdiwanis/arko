"""A spec to start from, made from a Mermaid flowchart or sequence diagram:  arko.py --from-mermaid file.mmd > spec.txt
It carries over the nodes, their shapes, the links and the groups, and puts the nodes on a first grid: a node goes one
row (or column) after the last node that points at it. That is a start, not a layout: move the cells until the check
is clean. Styling, classes and click handlers of the Mermaid source are left out."""
import re

SHAPES = (("([", "])", "pill"), ("[[", "]]", "box"), ("[(", ")]", "store"), ("((", "))", "circle"), ("{{", "}}", "hexagon"), ("[/", "/]", "parallelogram"),
          ("[\\", "\\]", "parallelogram"), ("[", "]", "box"), ("(", ")", "box"), ("{", "}", "diamond"), (">", "]", "box"))
ARROW = re.compile(r"\s*(<)?(--+|-\.+-|==+)([>ox])?\s*(?:\|([^|]*)\|)?\s*")


def q(t):
    """A Mermaid text as the quoted lines of a spec: <br> starts a new line."""
    t = t.strip().strip('"').replace("&amp;", "&").replace("#quot;", "'")
    return " ".join('"' + l.strip().replace("\\", "\\\\").replace('"', '\\"') + '"' for l in re.split(r"<br\s*/?>|\\n", t)[:3] if l.strip()) or '""'


def convert(text):
    lines = [l.split("%%")[0].strip() for l in text.replace("\r", "").split("\n")]; lines = [l for l in lines if l and not l.startswith("---")]
    if not lines: raise ValueError("the file is empty")
    head = lines[0].split()
    if head[0] in ("graph", "flowchart"): return flowchart(lines[1:], head[1] if len(head) > 1 else "TD")
    if head[0] == "sequenceDiagram": return sequence(lines[1:])
    raise ValueError(f"only flowcharts (graph, flowchart) and sequenceDiagram can be read, not {head[0]}")


def flowchart(lines, way):
    nodes, links, groups, open_groups = {}, [], [], []      # nodes: id -> (shape, text)
    def node(part):
        m = re.match(r"([\w.-]+)\s*(.*)$", part.strip(), re.S)
        if not m: raise ValueError(f"cannot read the node '{part.strip()}'")
        id, rest = m.group(1), m.group(2).split(":::")[0].strip(); id = re.sub(r"\W", "_", id)
        for a, b, shape in SHAPES:
            if rest.startswith(a) and rest.endswith(b): nodes[id] = (shape, rest[len(a):-len(b)]); break
        else: nodes.setdefault(id, ("box", id))
        for g in open_groups:
            if id not in g[2]: g[2].append(id)
        return id
    for stmt in (s.strip() for l in lines for s in l.split(";")):
        if not stmt or stmt.split()[0] in ("classDef", "class", "style", "linkStyle", "click", "direction"): continue
        if stmt.startswith("subgraph"):
            m = re.match(r"subgraph\s+([\w.-]+)?\s*(?:\[(.*)\])?(.*)", stmt); id = re.sub(r"\W", "_", m.group(1) or f"g{len(groups) + 1}")
            g = (id, (m.group(2) or m.group(3) or m.group(1) or "").strip(), []); groups.append(g); open_groups.append(g); continue
        if stmt == "end":
            if open_groups: open_groups.pop()
            continue
        stmt = re.sub(r"--\s+([^-|>][^|>]*?)\s+(--+[>ox]?)", r"\2|\1|", stmt); stmt = re.sub(r"-\.\s+(.+?)\s+(\.+-[>ox]?)", r"-\2|\1|", stmt)
        stmt = re.sub(r"==\s+([^=|>][^|>]*?)\s+(==+[>ox]?)", r"\2|\1|", stmt)
        parts = ARROW.split(stmt); prev = [node(p) for p in parts[0].split(" & ")]
        for i in range(1, len(parts), 5):
            back, line, tip, label = parts[i:i + 4]; here = [node(p) for p in parts[i + 4].split(" & ")]
            words = (["dashed"] if "." in line else []) + (["thick"] if "=" in line else []) + (["both"] if back and tip else ["line"] if not tip else [])
            links += [(a, b, label, words) for a in prev for b in here]; prev = here
    seen, done, back = set(), set(), set()                   # a link that closes a circle does not push its target further on
    def visit(n):
        seen.add(n)
        for i, (a, b, _, _) in enumerate(links):
            if a != n or a == b: continue
            if b in seen and b not in done: back.add(i)
            elif b not in seen: visit(b)
        done.add(n)
    for n in list(nodes):
        if n not in seen: visit(n)
    rank = {n: 0 for n in nodes}                             # a node comes one step after the last node that points at it
    for _ in nodes:
        for i, (a, b, _, _) in enumerate(links):
            if i not in back and a != b: rank[b] = max(rank[b], rank[a] + 1)
    tiers = [[n for n in nodes if rank[n] == r] for r in range(max(rank.values(), default=0) + 1)]; tiers = [t for t in tiers if t]
    if way in ("BT", "RL"): tiers.reverse()
    width = max(map(len, tiers))
    rows = [t + ["-"] * (width - len(t)) for t in tiers] if way in ("TD", "TB", "BT") else [[t[r] if r < len(t) else "-" for t in tiers] for r in range(width)]
    out = ['label "From a Mermaid flowchart"            # say what the picture shows; the grid below is a first guess, move the cells']
    out += [f"node {id}{'' if shape == 'box' else ' ' + shape} {q(text)}" for id, (shape, text) in nodes.items()]
    w = max(len(c) for r in rows for c in r); out += ["grid"] + ["  " + " ".join(c.ljust(w) for c in r).rstrip() for r in rows]
    out += [f"group {id} {q(title or id)} {' '.join(members)}" for id, title, members in groups if members]
    out += [f"link {a} {b}" + (f" {q(label)}" if label and label.strip() else "") + "".join(" " + w for w in words) for a, b, label, words in links]
    return "\n".join(out)


def sequence(lines):
    actors, out, depth, numbered, box, boxes = {}, [], 1, False, None, []      # actors: id -> (person, name)
    def actor(id, person=False, name=None):
        id = re.sub(r"\W", "_", id.strip())
        if id not in actors: actors[id] = (person, name or id)
        if box is not None and id not in box[1]: box[1].append(id)
        return id
    for l in lines:
        word = l.split()[0]; rest = l[len(word):].strip(); pad = "  " * depth
        if word == "autonumber": numbered = True
        elif word in ("participant", "actor"):
            m = re.match(r"(\S+)(?:\s+as\s+(.*))?$", rest); actor(m.group(1), word == "actor", m.group(2))
        elif word == "box": box = (re.sub(r"^(?:rgb\S+|\w+\s)\s*", "", rest) if " " in rest else rest, []); boxes.append(box)
        elif word.lower() == "note":
            m = re.match(r"(?:over|right of|left of)\s+([^:]+):\s*(.*)$", rest, re.I)
            if m: out.append(f"{pad}note {' '.join(actor(a) for a in m.group(1).split(',')[:2])} {q(m.group(2)).replace(chr(34) + ' ' + chr(34), chr(92) + 'n')}")
        elif word in ("alt", "opt", "loop", "par", "critical", "break", "rect"): out.append(f"{pad}frame {q((word + ' ' + rest).strip() if word not in ('alt', 'rect') else rest or word)}"); depth += 1
        elif word in ("else", "and", "option"): out.append(f"{'  ' * (depth - 1)}else {q(rest or word)}")
        elif word == "end":
            if box is not None and depth == 1: box = None
            elif depth > 1: depth -= 1; out.append(f"{'  ' * depth}end")
        elif word in ("activate", "deactivate", "create", "destroy", "link", "links", "title"): continue
        else:
            m = re.match(r"([\w.]+(?:-[\w.]+)*)\s*(--?>>|--?>|--?\)|--?x)\s*([+-])?\s*([\w.]+(?:-[\w.]+)*)\s*:?\s*(.*)$", l)
            if not m: raise ValueError(f"cannot read the line '{l}'")
            a, arrow, act, b, label = m.groups(); a, b = actor(a), actor(b)
            out.append(f"{pad}msg {a} {b} {q(label).replace(chr(34) + ' ' + chr(34), chr(92) + 'n')}" + (" dashed" if arrow.startswith("--") else "") + (" async" if arrow.endswith(")") else "") + (f" {act}" if act else ""))
    head = ['label "From a Mermaid sequence diagram"     # say what the picture shows', "seq numbered" if numbered else "seq"]
    head += [f"  actor {id}{' person' if person else ''} {q(name)}" for id, (person, name) in actors.items()]
    head += [f"  box {q(title)} {' '.join(ids)}" for title, ids in boxes if ids]
    return "\n".join(head + out)
