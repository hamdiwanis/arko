#!/usr/bin/env python3
"""Draw a diagram from a spec:  arko.py [--keep] [--no-png] [--style NAME] [--out-dir DIR] spec.txt | diagram.svg
Writes the SVG with the spec stored inside it, prints its size and the problems the checker finds, and
renders a preview PNG in the temp folder. A diagram is one file: when the check is clean the spec file is
removed (--keep leaves it), and the SVG itself can be given back to redraw it.
  arko.py --spec diagram.svg     print the spec stored in an SVG
The format is described in SKILL.md."""
import os, re, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from diagram import Diagram

SHAPES = ("box", "store", "pill", "dot", "end")
KINDS = ("service", "screen", "store", "external", "runtime", "good", "bad", "held", "neutral")


class SpecError(Exception):
    pass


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


def embed(svg_path, spec):
    s = open(svg_path, encoding="utf-8").read(); i = s.rfind("</svg>")
    safe = spec.strip("\n").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    open(svg_path, "w", encoding="utf-8").write(f"{s[:i]}\n{TAG[0]}\n{safe}\n{TAG[1]}\n</svg>\n")


def preview(svg_path, width):
    try:
        from render import render
        d = os.path.join(tempfile.gettempdir(), "arko"); os.makedirs(d, exist_ok=True)
        return render(svg_path, os.path.join(d, os.path.basename(svg_path)[:-4] + ".png"), width)
    except Exception:
        return None


def run(path, style=None, out_dir=None, png=True, keep=False):
    base = out_dir or os.path.dirname(os.path.abspath(path))
    source = open(path, encoding="utf-8").read(); from_svg = path.lower().endswith(".svg")
    if from_svg:
        source = stored(source)
        if source is None: sys.exit(f"arko: {path} holds no spec (it was not written by arko, or the spec was removed)")
    S = dict(label="", style="aurora", out=os.path.splitext(os.path.basename(path))[0] + ".svg", nodes=[], rows=[], grid={},
             groups=[], links=[], actors=[], steps=None, legend=None, anim=None)
    block, stack = None, []
    for n, raw in enumerate(source.splitlines(), 1):
        try:
            toks = tokens(raw)
            if not toks: continue
            indented = raw[:1].isspace(); key, rest = toks[0], toks[1:]
            if block == "grid" and indented:
                S["rows"].append([None if t == "-" else t for t in toks]); continue
            if block == "seq" and indented and key in ("actor", "msg", "frame", "end"):
                words, texts, opts = split(rest)
                if key == "actor":
                    kind = next((w for w in words[1:] if w in KINDS), "service"); S["actors"].append((words[0], texts, kind, one(opts, "logo")))
                elif key == "msg":
                    if len(words) < 2: raise SpecError("msg needs FROM TO \"label\"")
                    stack[-1].append((words[0], words[1], texts[0] if texts else "") + ((True,) if "dashed" in words[2:] else ()))
                elif key == "frame":
                    inner = []; stack[-1].append((texts[0] if texts else "", inner)); stack.append(inner)
                elif len(stack) > 1: stack.pop()
                continue
            if block == "animate" and indented and key == "frame":
                words, texts, opts = split(rest)
                S["anim"][3].append((texts[0] if texts else "", [x for x in one(opts, "nodes", "").split(",") if x], [x for x in one(opts, "edges", "").split(",") if x]))
                continue
            block = None; words, texts, opts = split(rest)
            if key == "label": S["label"] = texts[0] if texts else " ".join(words)
            elif key == "style": S["style"] = words[0]
            elif key == "out": S["out"] = words[0] if words else texts[0]
            elif key == "node":
                shape = next((w for w in words[1:] if w in SHAPES), "box"); kind = one(opts, "kind") or next((w for w in words[1:] if w in KINDS and w != "store"), None)
                S["nodes"].append((words[0], texts, kind, shape, one(opts, "logo")))
            elif key == "grid": block = "grid"; S["grid"] = dict(gap_x=gaps(opts, "gap_x"), gap_y=gaps(opts, "gap_y"))
            elif key == "group":
                kind = words[1] if len(words) > 1 and words[1] in KINDS and texts else None
                S["groups"].append((words[0], texts[0] if texts else "", words[2 if kind else 1:], kind))
            elif key == "link":
                if len(words) < 3: raise SpecError('link needs ID FROM TO ["label"]')
                at = one(opts, "at"); shift = one(opts, "shift")
                S["links"].append((words[0], words[1], words[2], (texts[0].split("\n") if "\n" in texts[0] else texts[0]) if texts and texts[0] else None,
                                   dict(shift=float(shift) if shift else 0, via=one(opts, "via"), side=one(opts, "side"), anchor=one(opts, "anchor"), color=one(opts, "color"),
                                        at=tuple(float(v) for v in at.split(",")) if at else None, dashed="dashed" in words[3:], thick="thick" in words[3:])))
            elif key == "seq": block = "seq"; S["steps"] = []; stack = [S["steps"]]
            elif key == "legend":
                kinds, lines = [], []
                for t in rest:
                    if t.startswith("line="):
                        v = items(t[5:]); lines.append((v[0], "dashed" in v[1:], "thick" in v[1:], next((x for x in v[1:] if isinstance(x, str) and x.startswith("#")), None)))
                    elif "=" in t: k, v = t.split("=", 1); kinds.append((k, text(v) if v.startswith('"') else v))
                    else: kinds.append(t)
                S["legend"] = (kinds, lines)
            elif key == "animate":
                block = "animate"; S["anim"] = [words[0] if words else "out-animated.svg", texts[0] if texts else "", float(one(opts, "seconds", 4)), []]
            else: raise SpecError(f"unknown statement '{key}'")
        except SpecError as e:
            sys.exit(f"arko: {path}, line {n}: {e}")
        except IndexError:
            sys.exit(f"arko: {path}, line {n}: '{raw.strip()}' is missing something")

    d = Diagram(label=S["label"], style=style or S["style"])
    try:
        for id, lines, kind, shape, logo in S["nodes"]: d.node(id, lines, kind, shape, logo)
        if S["rows"]:
            placed = {c for r in S["rows"] for c in r if c}; known = {n[0] for n in S["nodes"]}
            if placed - known: raise SpecError(f"the grid names {', '.join(sorted(placed - known))}, which no node line declares")
            if known - placed: print(f"note: {', '.join(sorted(known - placed))} declared but not in the grid", file=sys.stderr)
            d.grid(S["rows"], groups=S["groups"], **S["grid"])
        if S["steps"] is not None: d.sequence(S["actors"], S["steps"])
        for id, a, b, label, o in S["links"]: d.link(id, a, b, label, **o)
        if S["legend"]: d.legend(kinds=S["legend"][0], lines=S["legend"][1])
        out = os.path.abspath(path) if from_svg and not out_dir else os.path.join(base, S["out"])
        d.fit(); d.save(out, png=False); embed(out, source)
        shot = preview(out, min(1600, int(d.W * 1.6))) if png else None
        if shot: print(f"  look at {shot}", file=sys.stderr)
        if S["anim"]:
            name, title, seconds, frames = S["anim"]; anim = os.path.join(os.path.dirname(out) if from_svg else base, name)
            tmp = os.path.join(tempfile.gettempdir(), "arko"); os.makedirs(tmp, exist_ok=True)
            d.save_animated(anim, title, frames, seconds=seconds, png=png, sheet_dir=tmp)
        if not from_svg and not keep and not d.check():
            os.remove(path); print(f"  the spec is stored in {os.path.basename(out)}; {os.path.basename(path)} removed", file=sys.stderr)
    except (SpecError, KeyError, ValueError) as e:
        sys.exit(f"arko: {path}: {e if isinstance(e, (SpecError, ValueError)) else f'{e} is not a node, group or kind in this spec'}")


if __name__ == "__main__":
    args = sys.argv[1:]; kw = {}
    if "--spec" in args:
        args.remove("--spec"); s = stored(open(args[0], encoding="utf-8").read()) if len(args) == 1 else None
        sys.exit(f"arko: no spec found" if s is None else print(s))
    if "--no-png" in args: args.remove("--no-png"); kw["png"] = False
    if "--keep" in args: args.remove("--keep"); kw["keep"] = True
    for flag, key in (("--style", "style"), ("--out-dir", "out_dir")):
        if flag in args: i = args.index(flag); kw[key] = args[i + 1]; del args[i:i + 2]
    if len(args) != 1: sys.exit(__doc__)
    run(args[0], **kw)
