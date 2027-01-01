<h1><img src="docs/logo.svg" alt="Arko" height="72"></h1>

A Claude skill that draws diagrams as hand-laid SVG: every box and arrow is placed on purpose, a checker
catches crossings and overflow before you see them, and the result fits a document without scrolling.
No layout engine and no dependencies: Claude writes a short spec, one Python script draws it.

<img src="docs/assistant.svg" width="100%" alt="Architecture of a support assistant: clients, an API gateway, a conversation service that calls Claude, a tool runner, Redis, PostgreSQL, a worker and an email provider">

| It draws | With |
|---|---|
| [Architecture](#compact-readable-layouts) and [C4](#c4-views) | cards, groups, logos, people, outside systems |
| [Flows](#flows-and-every-shape) | decisions, queues, documents, clouds, notes: twenty shapes in all |
| [State machines](#state-machines) | states, start and end markers, choices, forks and joins |
| [Sequence diagrams](#sequence-diagrams) | notes, busy bars, alternatives, numbering, created and destroyed actors |
| [Data models and classes](#data-models-and-classes) | tables, crow's feet, inheritance, composition, texts at each end |
| [Mind maps, timelines, boards, git graphs](#mind-maps-timelines-boards-and-git-graphs) | a few indented lines each |
| [Animated walkthroughs](#animated-walkthroughs) | one step at a time, with a caption |
| [Four styles](#light-and-dark-in-one-file-and-four-styles) | light and dark in one file, or with the page's theme switch |

## Quick start

```bash
git clone https://github.com/hamdiwanis/arko ~/.claude/skills/arko
```

Then ask Claude for a diagram: "draw the architecture of this service as an SVG", "an animated walkthrough
of the checkout flow", "the order state machine, in the dark style", "the data model of these tables".
Python 3.9 or newer is all it needs. To let Claude look at its own drawing it uses `rsvg-convert`, or else any
Chrome, Chromium or Edge on the machine.

<details>
<summary><b>Faster previews</b>: install <code>rsvg-convert</code></summary>

It is part of librsvg and makes the preview without starting Chrome, so a drawing takes about a third of the
time (565 ms down to 200 ms on a Mac).

| System | Command |
|---|---|
| macOS | `brew install librsvg` |
| Debian, Ubuntu | `sudo apt install librsvg2-bin` |
| Fedora | `sudo dnf install librsvg2-tools` |
| Arch | `sudo pacman -S librsvg` |
| Windows | in [MSYS2](https://www.msys2.org): `pacman -S mingw-w64-ucrt-x86_64-librsvg`, then add `C:\msys64\ucrt64\bin` to `PATH` |

</details>

To update, pull. Diagrams drawn before keep their look until you [redraw them](#redrawing-older-diagrams).

```bash
git -C ~/.claude/skills/arko pull
```

## How it works

Claude writes a short spec, the script lays it out and checks it, and the spec travels inside the SVG.

### Compact, readable layouts

Claude only decides which things sit next to each other: it names the nodes and puts them in the cells of
a small grid. The script sizes every box to its text, sizes every gap to the label that crosses it, and
draws each arrow by the simplest route. No pixel arithmetic, so a diagram usually comes out right on the
first run, at 900px wide or less. A link's id is optional: give one only to an arrow an animation lights.

```coffee
node web screen "Web app" "customer, in the browser"
node api "API service" "one or more instances"
node redis store logo=redis "Redis" "queue and channel"
...
grid gap_x=60
  web    mobile
  api    api          # the same id in two cells spans them
  redis  pg
  worker worker
  notify maps
group cluster service "Cluster" api redis pg worker

link web_rest web api "REST" shift=-10
link web_ws   api web "live positions" shift=10
```

<img src="docs/architecture-aurora.svg" width="520" alt="Architecture diagram">

### A checker instead of hope

Every save runs `check()` and prints what it finds, so Claude fixes the drawing before handing it over:

```text
out.svg: 1072x310px, 12 nodes, 14 arrows (13 straight)
  3 problems; look at /tmp/arko-501/5d41402a/out.png
  - labels of edge web_rest and edge web_ws overlap
  - edge retry passes through attempt_failed
  - canvas is 1072px wide: in an 800px column the 12px text shows at 9.0px. Aim for 900 or less, or split the diagram
```

It reports text that overflows its box, arrows (curved ones too) that cross or pass through a box, two arrows drawn on one
line, arrow ends that touch nothing, overlapping boxes and labels, a label over a group's title, a node inside
a group it is not part of, needless bends and detours, and a canvas that is too wide or mostly empty. A mistake
in the spec itself (a misspelt kind or option, an id declared twice or never declared) stops the run with its
line number and the closest word it knows. `--strict` makes a problem a failing exit code, for a build.

### One file per diagram

The SVG carries its own source. The spec is stored inside the file, so there is nothing else to keep:
give the SVG back and it can be edited and redrawn.

```bash
python3 scripts/arko.py --spec diagram.svg > diagram.txt   # get the spec out, edit it
python3 scripts/arko.py diagram.txt                        # draw diagram.svg again, the spec back inside
```

## Diagram kinds

Every kind is a few lines of the same spec, drawn and checked the same way.

### C4 views

A C4 diagram needs nothing of its own: `person` nodes, a second line on each container, a group for the
boundary, kind `external` for what is not yours.

<img src="docs/c4.svg" width="700" alt="C4 container view of an online shop">

### Flows, and every shape

A flow has decisions, people, queues, documents and outside systems, each with its own shape. Shapes are
cards cut to another outline: the same surface, border and shadow, so they sit with the cards beside them.

<img src="docs/flow.svg" width="100%" alt="Order flow with a decision, a person, a queue, a document and a cloud">

```coffee
node ok diamond "In stock?"
node hold hexagon held "Back order"
node q queue runtime "orders"
node inv document "Invoice"
node bank cloud external "Card network"
link ok pay "yes"
link pay bank "charge" both
```

<img src="docs/shapes.svg" width="620" alt="Every shape: box, store, person, diamond, pill, hexagon, circle, parallelogram, cloud, queue, document, note, code, table, text and the four markers">

### State machines

Pills for states, coloured by how they end, with a start marker, an end marker, and `choice` and `bar`
nodes for branches, forks and joins.

![State machine](docs/states.svg)

### Sequence diagrams

A sequence diagram is the actors, then the messages in order.

<img src="docs/sequence.svg" width="680" alt="Sequence diagram with a busy bar, a note and two alternatives">

Messages can be numbered, an actor can be a person, appear when it is created and end when it is destroyed,
a bar shows when an actor is busy, and a box gathers the actors on one side.

```coffee
seq numbered
  box "Our side" api w s
  msg u api "ask for a report" +          # + : the API is busy from here
  msg api w "start" create                # the worker appears here
  note w s "kept for 30 days"
  msg api w "stop" destroy                # and ends here
  msg api bus "report.ready" async        # the sender does not wait
  msg api u "link to the file" dashed -   # - : the API's bar ends
```

<img src="docs/job.svg" width="690" alt="Numbered sequence diagram: a worker is created for a job and destroyed after it">

### Data models and classes

A table is a title and rows of name, type and key; a class is the same with a rule between fields and
methods. Arrows take crow's feet, inheritance triangles, composition diamonds and a small text at each end.

<img src="docs/model.svg" width="660" alt="Data model of three tables, and a class with two subclasses">

### Mind maps, timelines, boards and git graphs

Each is a few indented lines; the script turns them into nodes, a grid and links, so the same checker runs.

```coffee
mindmap                 timeline                              git
  "Arko"                  at "2024" "First release"             commit "init"
    "Flows"               at "2025" "Spec files"                branch shapes
      "decisions"                                               commit "diamond"
    "Checks"            kanban                                  checkout main
                          col "To do" "Write the guide"         merge shapes "v1.2"
```

<table>
  <tr>
    <td width="42%" valign="top"><a href="docs/mindmap.svg"><img src="docs/mindmap.svg" alt="Mind map"></a></td>
    <td width="58%" valign="top"><a href="docs/timeline.svg"><img src="docs/timeline.svg" alt="Timeline"></a><br><a href="docs/kanban.svg"><img src="docs/kanban.svg" alt="Kanban board"></a></td>
  </tr>
</table>

<img src="docs/git.svg" width="100%" alt="Git graph: two branches off main, one merged back">

Their nodes have ids (`n1`, `t1_2`, `k2_1`, `c4` ...), so a `link`, a `class` or a `legend` can follow the block.

### Animated walkthroughs

When there is an order to follow, the skill also writes an animated SVG: the whole picture first, then
one step at a time with a caption. It is a plain SVG file, so it plays anywhere an image does.

<img src="docs/architecture-animated.svg" width="520" alt="Animated walkthrough">

## Styles, colours and logos

### Light and dark in one file, and four styles

By default a diagram is `aurora`, and `aurora-dark` where the reader's system or browser is set to dark: one
SVG holds both. It follows that setting, not a site's own theme switch. For a page with a switch, `style switch`
turns dark when the page has `class="dark"` or `data-theme="dark"` around the inline SVG; for a light page read
on a dark system, name a fixed style: `aurora`, `aurora-dark`, `classic` or `dark`. A style is one line of the
spec: the guide Claude reads is the same whichever you use, and it never opens the style files. `direction rtl`
mirrors a diagram for right-to-left readers.

![The same diagram in four styles](docs/styles.png)

### Links, tooltips and a colour of its own

A node takes `href=` and `tip=`, which work where the SVG is inline in a page or opened by itself (not through
`<img>`), and `fill=`, `stroke=`, `ink=` or `opacity=` to point one thing out. `class hot fill=#FEE2E2 api db*`
names a look and the nodes that wear it, `db*` being every id that starts with db. Text takes `**bold**`,
`*italic*` and `` `code` ``. Without `ink=`, text on a `fill=` turns dark or light when that is what it takes to read it. `set` and `include` share a name or a file of lines between specs.

```coffee
class down fill="#FEE2E2" stroke="#DC2626" ink="#7F1D1D"
class slow fill="#FEF3C7" stroke="#D97706" orders billing    # then the ids that wear it
node q queue "events" class=down tip="Down since 09:12" href="https://example.com/queue"
node orders "Orders" "**degraded**" tip="Publishes order.placed"
node search "Search" "not affected" opacity=0.45
```

<img src="docs/highlight.svg" width="546" alt="An outage: the queue in red, two degraded services in amber, an unaffected one faded">

### Technology logos, only where they are true

A node that *is* PostgreSQL or Redis can carry its logo. Your own services never get one. Thirteen logos are
bundled; any other from [Simple Icons](https://simpleicons.org) goes in a `logos` folder beside the spec and
then travels inside the SVG, so the diagram still redraws anywhere.

## Gallery

Twelve kinds of architecture, each drawn by Claude from a short spec, following SKILL.md. Click one to see it
full size; its spec is in [examples/gallery](examples/gallery).

<table>
  <tr>
    <td width="50%" valign="top"><b>Microservices</b><br><a href="docs/gallery/microservices.svg"><img src="docs/gallery/microservices.svg" alt="Microservices architecture diagram"></a></td>
    <td width="50%" valign="top"><b>Event-driven</b><br><a href="docs/gallery/event-driven.svg"><img src="docs/gallery/event-driven.svg" alt="Event-driven architecture diagram"></a></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>Serverless</b><br><a href="docs/gallery/serverless.svg"><img src="docs/gallery/serverless.svg" alt="Serverless architecture diagram"></a></td>
    <td width="50%" valign="top"><b>Layered (n-tier)</b><br><a href="docs/gallery/layered.svg"><img src="docs/gallery/layered.svg" alt="Layered (n-tier) architecture diagram"></a></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>Hexagonal (ports and adapters)</b><br><a href="docs/gallery/hexagonal.svg"><img src="docs/gallery/hexagonal.svg" alt="Hexagonal (ports and adapters) architecture diagram"></a></td>
    <td width="50%" valign="top"><b>CQRS</b><br><a href="docs/gallery/cqrs.svg"><img src="docs/gallery/cqrs.svg" alt="CQRS architecture diagram"></a></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>Data pipeline</b><br><a href="docs/gallery/data-pipeline.svg"><img src="docs/gallery/data-pipeline.svg" alt="Data pipeline architecture diagram"></a></td>
    <td width="50%" valign="top"><b>ML platform</b><br><a href="docs/gallery/ml-platform.svg"><img src="docs/gallery/ml-platform.svg" alt="ML platform architecture diagram"></a></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>Kubernetes</b><br><a href="docs/gallery/kubernetes.svg"><img src="docs/gallery/kubernetes.svg" alt="Kubernetes architecture diagram"></a></td>
    <td width="50%" valign="top"><b>Cloud network</b><br><a href="docs/gallery/cloud-network.svg"><img src="docs/gallery/cloud-network.svg" alt="Cloud network architecture diagram"></a></td>
  </tr>
  <tr>
    <td width="50%" valign="top"><b>CI/CD</b><br><a href="docs/gallery/cicd.svg"><img src="docs/gallery/cicd.svg" alt="CI/CD architecture diagram"></a></td>
    <td width="50%" valign="top"><b>Retrieval with an LLM</b><br><a href="docs/gallery/rag-llm.svg"><img src="docs/gallery/rag-llm.svg" alt="Retrieval with an LLM architecture diagram"></a></td>
  </tr>
</table>

## Using it without Claude

Write a spec and run it:

```coffee
label "A client calls an API that reads a database"
node app screen "Web app"
node api "API" "REST"
node db store logo=postgresql "PostgreSQL"
grid
  app api db
link app api "calls"
link api db "reads"
```

```bash
python3 scripts/arko.py spec.txt
```

This writes `spec.svg` with the spec inside it and removes `spec.txt` once the check is clean
(`--keep` leaves it). It writes over an SVG only when Arko drew it. `--png out.png` also writes a PNG to keep;
the preview is for checking the layout, and with `rsvg-convert` it leaves out the cards' soft shadows to be quick.

The format is described in [SKILL.md](SKILL.md), the page Claude reads every time, and
[REFERENCE.md](REFERENCE.md), which it opens only for the rarer parts. The specs in `examples/` produce every
picture on this page (`examples/build.sh`).

## Redrawing older diagrams

Diagrams you already have keep their look until they are drawn again. Each SVG holds its spec, so one
command redraws it in place with the new version:

```bash
python3 ~/.claude/skills/arko/scripts/arko.py diagram.svg
python3 ~/.claude/skills/arko/scripts/arko.py docs/*.svg      # or many at once, which is quicker
```

With several, a mistake in one is reported and the others are still drawn; an SVG without a spec is passed over.

Each SVG records the version of Arko that drew it (`data-arko-version` on its root). To list the diagrams in
a folder that an older version drew, each with the command that redraws it:

```bash
python3 ~/.claude/skills/arko/scripts/arko.py --version docs
```

If the redraw stops at a line of the spec, that line has a mistake an older version let through. The SVG
is left as it was. Get the spec out with `--spec diagram.svg > diagram.txt`, fix that line, and draw
`diagram.txt`: it writes `diagram.svg` again. A diagram in the `sketch` or `mono` style, which Arko no longer
has, is redrawn in the default one.

## What it leaves out

Arko places nothing by itself: there is no automatic layout, so a diagram of fifty nodes is the wrong job for
it. It draws no charts of data (pie, Gantt, Sankey, XY), no LaTeX, and its links are plain `href`s, not
scripts.

## Tests

```bash
python3 -m unittest discover tests
```

The tests redraw every picture in `docs/` and compare it byte for byte, run the examples in SKILL.md, and
draw each part of the spec language. A change to how diagrams are drawn needs a new `VERSION` in
`scripts/diagram.py` and `examples/build.sh` run again.

## Licence

MIT. The bundled logos come from Simple Icons (CC0) and remain trademarks of their owners.
