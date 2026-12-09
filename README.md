# Arko

A Claude skill that draws diagrams as hand-laid SVG: every box and arrow is placed on purpose, a checker
catches crossings and overflow before you see them, and the result fits a document without scrolling.

![The same diagram in four styles](docs/styles.png)

No layout engine and no dependencies: one Python file writes the SVG, and Claude decides where things go.

## Install

```bash
git clone https://github.com/hamdiwanis/arko ~/.claude/skills/arko
```

Then ask Claude for a diagram: "draw the architecture of this service as an SVG", "an animated walkthrough
of the checkout flow", "the order state machine, in the dark style". Python 3 is all it needs. To let Claude
look at its own drawing it uses `rsvg-convert` or any Chrome on the machine, whichever it finds.

## What it does

### Compact, readable layouts

Claude only decides which things sit next to each other: it names the nodes and puts them in the cells of
a small grid. The script sizes every box to its text, sizes every gap to the label that crosses it, and
draws each arrow by the simplest route. No pixel arithmetic, so a diagram usually comes out right on the
first run, at 900px wide or less.

```python
d.grid([["web",    "mobile"],
        ["api",    "api"],        # the same id in two cells spans them
        ["redis",  "pg"],
        ["worker", "worker"],
        ["notify", "maps"]],
       groups=[("cluster", "Cluster", ["api", "redis", "pg", "worker"], "service")])
```

<img src="docs/architecture-aurora.svg" width="520" alt="Architecture diagram">

### A checker instead of hope

Every save runs `check()` and prints what it finds, so Claude fixes the drawing before handing it over:

```text
out.svg: 1072x310px, 12 nodes, 14 arrows (13 straight, 1 bends in all), boxes cover 13%
  3 problem(s)
  - labels of edge web_rest and edge web_ws overlap
  - edge retry passes through attempt_failed
  - canvas is 1072px wide: in an 800px column the 12px text shows at 9.0px. Aim for 900 or less, or split the diagram
```

It reports text that overflows its box, arrows that cross or pass through a box, arrow ends that touch
nothing, overlapping labels, needless bends and detours, and a canvas that is too wide or mostly empty.

### State machines and sequence diagrams

![State machine](docs/states.svg)

A sequence diagram is one call: the actors, then the messages in order.

<img src="docs/sequence.svg" width="680" alt="Sequence diagram">

### Animated walkthroughs

When there is an order to follow, the skill also writes an animated SVG: the whole picture first, then
one step at a time with a caption. It is a plain SVG file, so it plays anywhere an image does.

<img src="docs/architecture-animated.svg" width="520" alt="Animated walkthrough">

### Four styles at no extra cost

`aurora` is the default. Ask for `aurora-dark`, `classic` or `dark` by name. A style is one argument:
the guide Claude reads is the same 78 lines whichever you use, and it never has to open the style files.

### Technology logos, only where they are true

A node that *is* PostgreSQL or Redis can carry its logo. Your own services never get one. Four logos are
bundled; others are fetched from [Simple Icons](https://simpleicons.org) when a diagram needs them.

## Using the script directly

The skill is a thin guide around `scripts/diagram.py`, which you can use without Claude:

```python
import sys; sys.path.insert(0, "scripts")
from diagram import Diagram

d = Diagram(label="A client calls an API that reads a database")
d.node("app", ["Web app"], kind="screen")
d.node("api", ["API", "REST"])
d.node("db", ["PostgreSQL"], shape="store", logo="postgresql")
d.grid([["app", "api", "db"]], gap_x=["calls", "reads"])
d.link("a", "app", "api", "calls")
d.link("b", "api", "db", "reads")
d.fit(); d.save("out.svg")
```

The scripts in `examples/` produce every picture on this page.

## Licence

MIT. The bundled logos come from Simple Icons (CC0) and remain trademarks of their owners.
