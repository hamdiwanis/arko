---
name: svg-diagram
description: Draw a diagram as a hand-laid SVG - every box and arrow placed deliberately, no crossing lines, coloured by kind of thing - using the bundled drawing script and its layout checker, optionally with a step-by-step animated version. Use when the user asks Claude to draw a diagram itself as SVG, wants a presentation-grade figure for a doc, page or slide, or asks for an animated walkthrough of an architecture, flow, state machine or sequence. Not for D2, Mermaid or PlantUML requests (those have their own tools), nor for charts of data.
---

# Hand-laid SVG diagrams

You decide what is in the picture and which things sit next to each other; `scripts/diagram.py` sizes,
places, draws, checks and renders. Everything you need is on this page: do not read the script or any
other file of the skill, and do not write SVG or work out pixel positions by hand.

## Steps

1. **List the nodes and the connections** (from, to, what flows) from the source. Draw only what the
   source supports, leave nothing out that it names, and say in your answer what you inferred.
2. **Choose the cells**: a small grid where connected things share a row or a column and sit side by
   side, the busiest node in the middle, stores and outside systems next to the one thing that uses them.
   Two sources that share two targets cross unless a target sits between them.
3. **Write one short script, run it once.** It prints the size, the problems `check()` found, and the
   path of a PNG. Fix what it prints by moving a node to another cell or shortening a label, never by
   bending an arrow. Read the PNG; if it is clean and you would publish it, stop: do not run again.
4. **Answer** with the file paths and a one or two sentence caption for the figure.

## The calls

```python
import sys; sys.path.insert(0, "<this skill>/scripts")
from diagram import Diagram
d = Diagram(label="One sentence saying what the picture shows")      # label is the alt text, not drawn

# architecture, flow, state machine: declare nodes, then give the grid
d.node("api", ["API service", "REST"], kind="service", logo=None)    # kind: service screen store external runtime
d.node("db", ["PostgreSQL", "orders"], shape="store", logo="postgresql")
d.node("paid", ["paid"], kind="good", shape="pill")                  # a state; kind: neutral good bad held
d.node("start", shape="dot"); d.node("end", shape="end")             # start / end markers
d.grid([["web", "api", "db"],                                        # rows of ids; None = empty cell;
        [None, "worker", "db"]],                                     # an id repeated in neighbouring cells spans them (boxes stretch, pills do not)
       gap_x=["REST, events", 30],          # one value or a list per gap: the longest arrow label crossing it, or px; default 40
       gap_y=44,                            # same for rows; 44 is enough for a vertical arrow with a label beside it
       groups=[("ours", "Our cluster", ["api", "worker", "db"], "service")])   # a titled panel around nodes

d.link("a1", "web", "api", "REST")          # arrow by the simplest route, label placed beside it
#   shift=-10 / +10: two arrows between the same pair; dashed=True: a return or optional path;
#   thick=True: the one arrow that creates something; via="v": leave a vertically then turn (one bend), "h" the reverse;
#   two sources into one target: put the target under (or beside) one source, the other arrives with via=;
#   an end may be a group id (means the whole group); at=(x, y), anchor="start|middle|end" moves a label

# sequence diagram: one call
d.sequence([("b", ["Browser"], "screen"), ("api", ["Shop API"]), ("pay", ["Payments"], "external")],
           [("b", "api", "order"), ("api", "pay", "charge"),
            ("charge succeeds", [("pay", "api", "charge id", True), ("api", "b", "confirmation", True)])])
#   (from, to, label) is a request, a 4th item True makes it a dashed answer, ("title", [steps]) boxes a part

d.legend(kinds=[("screen", "client"), ("service", "our code")], lines=[("answer", True, False, None)])   # last; a line is (text, dashed, thick, colour)
d.fit(); d.save("out.svg")                  # crops, checks, writes out.png
d.save_animated("out-animated.svg", "Title", [("1 · caption", ["node ids"], ["arrow ids"]), ...])
```

## Rules that keep it clean

- **Labels are short**: a node is a name plus at most two short lines; an arrow says what flows in one to
  three words. Detail goes in the caption. Never shorten a name the reader will search for.
- **Width**: aim for 900px or less (the printed line tells you). Three columns of two-line nodes is about
  the limit, so prefer more rows to more columns: put stores and outside systems below, not beside. Too
  wide: shorten labels or stack node text on two lines.
- **Group titles** are two or three words, so an arrow entering from above does not run through them.
- **Merge identical arrows**: if every node in a group uses the same store, draw one arrow from the group.
- **Colour means kind of thing.** Add a legend when two or more kinds or line styles appear.
- **Logos** only when a node *is* that third-party technology: `postgresql`, `redis`, `anthropic`,
  `claude` are bundled; another comes from `https://cdn.simpleicons.org/<slug>` saved as
  `assets/logos/<slug>.svg`. No logo is better than a guessed one.
- **Styles**: `aurora` unless the user names another: `aurora-dark`, `classic`, `dark`. Pass it as
  `Diagram(style=...)`; nothing else changes.
- **Animation** only when there is an order to follow (a request through a system, an entity through its
  states), and always beside the still, never instead of it. Four to eight frames, each lighting the
  arrows of one step and the nodes at their ends, with a short numbered caption.
- **Exact positions** are possible when the grid cannot express something: `d.box(id, x, y, w, h, lines)`,
  `d.store(...)`, `d.group(id, x, y, w, h, title)`, `d.edge(id, [(x, y), ...], "label")`, `d.note(x, y, [..])`.
