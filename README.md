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
of the checkout flow", "the order state machine, aurora style". Python 3 is all it needs. To let Claude
look at its own drawing it uses `rsvg-convert` or any Chrome on the machine, whichever it finds.

## What it does

### Compact, readable layouts

Claude places boxes in rows and columns so that things which talk sit next to each other, then draws each
arrow by the simplest route. Diagrams aim for 900px wide or less, so they read at full size in a document.

<img src="docs/architecture-classic.svg" width="480" alt="Architecture diagram">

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

<img src="docs/sequence.svg" width="640" alt="Sequence diagram">

### Animated walkthroughs

When there is an order to follow, the skill also writes an animated SVG: the whole picture first, then
one step at a time with a caption. It is a plain SVG file, so it plays anywhere an image does.

<img src="docs/architecture-animated.svg" width="480" alt="Animated walkthrough">

### Four styles, and you only pay for the one you use

`classic` is the default. Ask for `dark`, `aurora` or `aurora-dark` by name. Each extra style is its own
small file that Claude loads only when you ask for it, so the styles you do not use add nothing to the
context.

### Technology logos, only where they are true

A node that *is* PostgreSQL or Redis can carry its logo. Your own services never get one. Four logos are
bundled; others are fetched from [Simple Icons](https://simpleicons.org) when a diagram needs them.

## How it compares

Three short documents (an architecture, a state machine, a checkout sequence), each drawn four ways by a
fresh Claude agent that saw only the document. Sources are in the documents' own words; nothing was
retouched.

![Comparison](docs/comparison.png)

| Way | Time | Tokens | Tool calls | Width |
|---|---|---|---|---|
| Claude alone, raw SVG | 71 s | 56k | 3 | 1,043 px |
| **This skill** | **69 s** | **62k** | **7** | **718 px** |
| D2 (ELK layout) | 23 s | 57k | 6 | 2,089 px |
| Mermaid | 32 s | 59k | 8 | 766 px |

Averages over the three diagrams; tokens are the agent's whole run, most of which is its fixed starting
context. One run each, so treat small differences as noise.

What the numbers say, plainly:

- **It costs about the same as letting Claude draw alone**: the same time and roughly 6k more tokens,
  for a drawing that has been checked and looked at.
- **D2 and Mermaid are two to three times faster**, because a layout engine does the placing. You pay
  in control: two of the three D2 results came out two to three thousand pixels wide, and Mermaid's architecture
  came out 481 by 1,406.
- **The skill's drawings are the most compact** and are the only ones with every arrow checked.

Use D2 or Mermaid when the diagram must live as text in a repo and be re-laid automatically. Use this
when the figure is going into a document, a page or a slide and has to look right.

## Using the script directly

The skill is a thin guide around `scripts/diagram.py`, which you can use without Claude:

```python
import sys; sys.path.insert(0, "scripts")
from diagram import Diagram

d = Diagram(600, 300, "A client calls an API that reads a database")
d.box("app", 40, 40, None, None, ["Web app"], kind="screen")
d.box("api", 240, 34, None, None, ["API", "REST"])
d.store("db", 440, 28, None, None, ["PostgreSQL"], logo="postgresql")
d.link("a", "app", "api", "calls")
d.link("b", "api", "db", "reads")
d.fit(); d.save("out.svg")
```

The scripts in `examples/` produce every picture on this page.

## Licence

MIT. The bundled logos come from Simple Icons (CC0) and remain trademarks of their owners.
