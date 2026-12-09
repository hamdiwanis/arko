<h1><img src="docs/logo.svg" alt="Arko" height="72"></h1>

A Claude skill that draws diagrams as hand-laid SVG: every box and arrow is placed on purpose, a checker
catches crossings and overflow before you see them, and the result fits a document without scrolling.

<img src="docs/assistant.svg" width="100%" alt="Architecture of a support assistant: clients, an API gateway, a conversation service that calls Claude, a tool runner, Redis, PostgreSQL, a worker and an email provider">

![The same diagram in four styles](docs/styles.png)

No layout engine and no dependencies: Claude writes a short spec, one Python script draws it.

## Install

```bash
git clone https://github.com/hamdiwanis/arko ~/.claude/skills/arko
```

Then ask Claude for a diagram: "draw the architecture of this service as an SVG", "an animated walkthrough
of the checkout flow", "the order state machine, in the dark style". Python 3 is all it needs. To let Claude
look at its own drawing it uses `rsvg-convert`, or else any Chrome, Chromium or Edge on the machine.

**Faster previews**: install `rsvg-convert`, part of librsvg. It makes the preview without starting Chrome, so
a drawing takes about a third of the time (565 ms down to 200 ms on a Mac).

| System | Command |
|---|---|
| macOS | `brew install librsvg` |
| Debian, Ubuntu | `sudo apt install librsvg2-bin` |
| Fedora | `sudo dnf install librsvg2-tools` |
| Arch | `sudo pacman -S librsvg` |
| Windows | in [MSYS2](https://www.msys2.org): `pacman -S mingw-w64-ucrt-x86_64-librsvg`, then add `C:\msys64\ucrt64\bin` to `PATH` |

## Update

```bash
git -C ~/.claude/skills/arko pull
```

Diagrams you already have keep their look until they are drawn again. Each SVG holds its spec, so one
command redraws it in place with the new version:

```bash
python3 ~/.claude/skills/arko/scripts/arko.py diagram.svg
```

Each SVG records the version of Arko that drew it (`data-arko-version` on its root). To list the diagrams in
a folder that an older version drew, each with the command that redraws it:

```bash
python3 ~/.claude/skills/arko/scripts/arko.py --version docs
```

If the redraw stops at a line of the spec, that line has a mistake an older version let through. The SVG
is left as it was. Get the spec out with `--spec diagram.svg > diagram.txt`, fix that line, and draw
`diagram.txt`: it writes `diagram.svg` again.

## What it does

### Compact, readable layouts

Claude only decides which things sit next to each other: it names the nodes and puts them in the cells of
a small grid. The script sizes every box to its text, sizes every gap to the label that crosses it, and
draws each arrow by the simplest route. No pixel arithmetic, so a diagram usually comes out right on the
first run, at 900px wide or less.

```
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
out.svg: 1072x310px, 12 nodes, 14 arrows (13 straight, 1 bends in all), boxes cover 13%
  3 problem(s)
  - labels of edge web_rest and edge web_ws overlap
  - edge retry passes through attempt_failed
  - canvas is 1072px wide: in an 800px column the 12px text shows at 9.0px. Aim for 900 or less, or split the diagram
```

It reports text that overflows its box, arrows that cross or pass through a box, two arrows drawn on one
line, arrow ends that touch nothing, overlapping boxes and labels, a node inside a group it is not part of,
needless bends and detours, and a canvas that is too wide or mostly empty. A mistake in the spec itself (a
misspelt kind or option, an id declared twice or never declared) stops the run with its line number and the
closest word it knows.

### State machines and sequence diagrams

![State machine](docs/states.svg)

A sequence diagram is the actors, then the messages in order.

<img src="docs/sequence.svg" width="680" alt="Sequence diagram">

### Animated walkthroughs

When there is an order to follow, the skill also writes an animated SVG: the whole picture first, then
one step at a time with a caption. It is a plain SVG file, so it plays anywhere an image does.

<img src="docs/architecture-animated.svg" width="520" alt="Animated walkthrough">

### One file per diagram

The SVG carries its own source. The spec is stored inside the file, so there is nothing else to keep:
give the SVG back and it can be edited and redrawn.

```bash
python3 scripts/arko.py --spec diagram.svg > diagram.txt   # get the spec out, edit it
python3 scripts/arko.py diagram.txt                        # draw diagram.svg again, the spec back inside
```

### Light and dark in one file, and four styles

By default a diagram is `aurora`, and `aurora-dark` where the reader's system or browser is set to dark: one
SVG holds both. It follows that setting, not a site's own theme switch, so for a page with one, or a light
page read on a dark system, name a fixed style: `aurora`, `aurora-dark`, `classic` or `dark`. A style is one
line of the spec: the guide Claude reads is the same single page whichever you use, and it never opens the
style files.

### Technology logos, only where they are true

A node that *is* PostgreSQL or Redis can carry its logo. Your own services never get one. Four logos are
bundled; others are fetched from [Simple Icons](https://simpleicons.org) when a diagram needs them.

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

```
label "A client calls an API that reads a database"
node app screen "Web app"
node api "API" "REST"
node db store logo=postgresql "PostgreSQL"
grid gap_x="calls","reads"
  app api db
link a app api "calls"
link b api db "reads"
```

```bash
python3 scripts/arko.py spec.txt
```

This writes `spec.svg` with the spec inside it and removes `spec.txt` once the check is clean
(`--keep` leaves it).

The format is described in [SKILL.md](SKILL.md). The specs in `examples/` produce every picture on this
page (`examples/build.sh`).

## Licence

MIT. The bundled logos come from Simple Icons (CC0) and remain trademarks of their owners.
