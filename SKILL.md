---
name: svg-diagram
description: Draw a diagram as a hand-laid SVG - every box and arrow placed deliberately, no crossing lines, coloured by kind of thing - using the bundled drawing script and its layout checker, optionally with a step-by-step animated version. Use when the user asks Claude to draw a diagram itself as SVG, wants a presentation-grade figure for a doc, page or slide, or asks for an animated walkthrough of an architecture, flow, state machine or sequence. Not for D2, Mermaid or PlantUML requests (those have their own tools), nor for charts of data.
---

# Hand-laid SVG diagrams

A layout engine places boxes without knowing what the diagram is for. Here you place them, so the picture
can follow the argument: main path on one line, related things adjacent, no line crossing another. That
takes a method, because a diagram drawn in one pass from memory comes out with missing parts, overlapping
labels and arrows through boxes.

`scripts/diagram.py` draws, checks and renders. You supply the content and the positions. The calls
below are all of it, so do not read the script unless something fails; do not write raw SVG by hand.

```python
import sys; sys.path.insert(0, "<this skill>/scripts")
from diagram import Diagram
d = Diagram(900, 600, "One sentence saying what the picture shows")     # size is a start; fit() crops it
d.group(id, x, y, w, h, "title", kind=None)        # container; declare before what is inside it
d.box(id, x, y, w, h, ["Name", "what it is"], kind="service", pill=False, logo=None)
d.store(id, x, y, w, h, [...], logo=None)          # database, queue, bucket
#   w or h = None fits the text. d.size(lines) -> (w, h); for a column of equal boxes: w = max(d.size(l1)[0], d.size(l2)[0])
d.link(id, a, b, "label", shift=0, via=None, dashed=False, thick=False)   # simplest route a -> b, label placed
#   shift=-10 / +10 for two arrows between the same pair (three: -30, 0, +30); a or b may be a group; via="h" or "v" picks the side of a one-bend route
#   at=(x, y), anchor="start|middle|end" override where the label goes (x, y = centre of its first line, before fit())
#   via="v" leaves vertically first, "h" horizontally first; labels of vertical arrows go to the right, so for
#   two side by side move one with at= and anchor="end"
d.edge(id, [(x, y), ...], "label", dashed=False)  # explicit route (and sequence messages); label sits above the line
d.at(id, "t|b|l|r", 0.5)                           # a point on a node's or group's border, for edge()
d.dot(id, x, y, end=False)                         # start / end marker of a state machine; x, y is its centre; link() works on it
d.frame(id, x, y, w, h, "label"); d.lifeline(id, x, y1, y2)    # sequence diagrams: frames, lifelines, then actor boxes
d.note(x, y, ["text"])                             # a footnote inside the figure
d.legend(kinds=["service", ("store", "custom text")], lines=[("text", dashed, thick, None)])   # call last; goes under the drawing and wraps
d.fit(); d.save("out.svg")                         # crops, checks, prints problems, writes out.png to look at
d.save_animated("out-animated.svg", "Title", [("1 · caption", [node ids], [edge ids]), ...])   # also out-animated-frames.png
```

## Method

1. **Inventory, with sources.** Before any coordinates, write the list of nodes and the list of
   connections (from, to, what flows). For each item note where it comes from: the code, a document, the
   user's words. This list decides what the diagram says, and it is where diagrams drawn from prose go
   wrong: a component the text mentions once is forgotten, one it never mentions is invented.
   - If an existing diagram or a precise source exists (a Mermaid block, a schema, a state table), the
     inventory is that source, complete. Do not drop or merge items without saying so.
   - If the only source is prose, read all of it, and say in your answer which items you inferred. When
     the code is available, check the inventory against it rather than guessing.
   - Do not add things the source does not support to make the picture feel complete.
2. **Pick the form**: architecture (groups and boxes), flow, state machine (pills, start and end dots),
   sequence (lifelines, messages, frames). One idea per diagram; past about 20 nodes, split.
3. **Plan the layout on paper** (in your reasoning) using the rules below: which boxes are neighbours,
   then the rows and columns. The canvas size comes out of the layout (`d.fit()`), so start generous.
4. **Write one short Python script** with the calls above that saves the SVG (and the animated one, when
   wanted) next to where the user wants it. Keep the script: it is the source of the diagram.
5. **Run it and fix everything `check()` prints**: text that overflows a box, an arrow through a box, two
   arrows crossing, a label on a line or off the canvas, an arrow end that touches nothing, a detour, a
   sparse or oversized canvas. Fix a layout problem by moving boxes, not by adding bends.
6. **Look**: `save()` has written `out.png` beside the SVG (and `save_animated()` one picture of all
   frames). Read them. The checker does not see everything: balance, a label far from its arrow, a
   cramped corner. Fix and rerun until you would put it in a document as it is; a clean first run
   needs no second one. Do not hand over a diagram you have not looked at.
7. **Caption.** Give one or two sentences to go under the figure: what it shows, and the detail you moved
   out of the labels.

## Layout rules

The goal is the smallest picture in which every arrow is short and nearly every arrow is straight. A
long or bent arrow is a sign that a box is in the wrong place: move the box, do not route around it.

- **Adjacency first.** Before any coordinates, list the pairs that are connected and put each pair next
  to each other, sharing a row or a column, so `d.link(id, a, b, label)` draws a straight line between
  them. Give the busiest box the middle; its neighbours go on its four sides.
- **Group titles** stay short (two or three words) when an arrow enters the group from above, so the
  arrow does not run through the title; the rest goes in the caption.
- **Rows and columns.** Place boxes on a small grid: columns for the actors of the main path (for example
  client, service, runtime), rows for layers or steps. Boxes in a column share x and width; boxes in a row
  share y and height. Stores and externals go at the end of the row or column of the one thing that uses
  them, not in a far corner.
- **Bend budget.** At least half the arrows straight, the rest one bend, none with three. `check()`
  enforces this and prints detours. Use `d.edge()` with explicit points only for the rare route `link()`
  cannot make (around the outside of a group, or a self-loop).
- **Tight gaps.** A gap holds one label and nothing else: about the label's width plus 24px when the
  arrow is horizontal, 36 to 48px when it is vertical, 16 to 20px between boxes with no arrow between
  them. Groups pad their boxes by 14px (30px at the top for the title). Shorten a label, or move its
  detail into the box text, before widening a gap.
- **Size.** Budget the width before choosing labels (columns plus gaps): aim for 900px wide or less so the 12px text stays readable in a document column, and a shape
  near 3:2. Stack box text on two or three short lines rather than making a box wide. Finish with
  `d.fit()`, which crops the canvas to the drawing; the line `save()` prints tells you the size, the
  number of straight arrows and how much of the canvas the boxes cover.
- **Two sources sharing two targets cross unless one target sits between the sources.** Put the shared
  target between them. Work this out before placing boxes.
- **Merge what is identical.** If every box in a group talks to the same store, draw one arrow from the
  group border and label it ("all four outlets"). An arrow that ends on a group border means the whole
  group. Never merge arrows that mean different things.
- **Two-way traffic between two boxes** is two parallel arrows (`link(..., shift=-10)` and `shift=10`),
  each with its own label, or one arrow when the return is obvious from the label.
- **A second end marker is fine** in a state machine when it saves a line from crossing the diagram.
- **Sequence diagrams**: declare frames first, then lifelines, then actor boxes; space lifelines by the
  longest message label plus 40px and messages 32px apart; messages are `edge()` between lifeline x's.

## Style and colour

The default style is `classic`: tinted rounded boxes, slate arrows. `kind=` picks the colour: `service` indigo,
`screen` violet, `store` amber cylinder, `external` slate dashed, `runtime` emerald, and for states
(`pill=True`) `good` emerald, `bad` orange, `held` amber, `neutral` white.

- Colour means kind of thing, never decoration. Use a kind only when the diagram has at least two.
- Arrows are one colour. `dashed=True` for a return or an optional path, `thick=True` for the one arrow
  that creates something; put either in the legend.
- Add `d.legend(...)` when two or more kinds or line styles appear. Rose is reserved for the animated
  highlight.
- **Logos.** `box(..., logo="postgresql")` puts a technology's logo beside the name. Use one only when
  the node *is* that named third-party technology (PostgreSQL, Redis), never for the user's own
  services, generic roles, or decoration. Bundled: `postgresql`, `redis`, `anthropic`, `claude` (`assets/logos/`); a
  missing one comes from `https://cdn.simpleicons.org/<slug>` (fetch only what this diagram needs, save
  as `assets/logos/<slug>.svg`). No logo is better than a guessed one.
- **Other styles.** Only when the user asks for one by name, read `references/style-<name>.md` and pass
  `Diagram(..., style="<name>")`. Available: `aurora`, `aurora-dark` (read `style-aurora.md` for both),
  and `dark` (classic on a dark page: nothing to read, just pass it). Otherwise do not open those files.

## Labels

- Box text: a name, and at most two short lines of what it is. Arrow labels: what flows or happens, in a
  few words (`REST, SSE`, `mirrors`, `cancel`). URLs, header names and conditions go in the caption.
- `link()` places the label beside its arrow: above a horizontal one, to the right of a vertical one.
  Override with `at=` and `anchor=` when that spot is taken (`anchor="end"` puts it on the left).
- Do not shorten a name the reader will search for (a status value, a route, a class).

## Animation

Make one only when the reader has to follow something through the picture over time: a request
through an architecture, an entity through a state machine. A structure with no order to it (a data
model, a list of components) gets no animation. Always deliver the still as the main figure and the
animation as a second file beside it; never the animation alone.

`d.save_animated(path, title, frames)`: the whole diagram shows first, then each frame
dims everything and lights the nodes and arrows you name, with a caption underneath. The layout never
moves, so the eye follows the highlight.

- Four to eight frames, each one step of the story, in the order it happens. A frame lights the arrows
  of that step and the boxes at their ends. Naming a group lights only its border and title.
- Captions are numbered and short enough to read in the frame's four seconds: `3 · The sandbox is forked`.
- The file plays in a browser, in an `<img>` and in GitHub Markdown. It does not play in a PDF or print.
