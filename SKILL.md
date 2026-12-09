---
name: svg-diagram
description: Draw a diagram as a hand-laid SVG - every box and arrow placed deliberately, no crossing lines, coloured by kind of thing - using the bundled drawing script and its layout checker, optionally with a step-by-step animated version. Use when the user asks Claude to draw a diagram itself as SVG, wants a presentation-grade figure for a doc, page or slide, or asks for an animated walkthrough of an architecture, flow, state machine or sequence. Not for D2, Mermaid or PlantUML requests (those have their own tools), nor for charts of data.
---

# Hand-laid SVG diagrams

You decide what is in the picture and which things sit next to each other; `scripts/arko.py` sizes,
places, draws, checks and renders. Everything you need is on this page: do not read any other file of the
skill, and do not write SVG or work out pixel positions by hand.

## Steps

1. **List the nodes and the connections** (from, to, what flows) from the source. Draw only what the
   source supports, leave nothing out that it names, and say in your answer what you inferred.
2. **Choose the cells**: a small grid where connected things share a row or a column and sit side by
   side, the busiest node in the middle, stores and outside systems next to the one thing that uses them.
   Two sources that share two targets cross unless a target sits between them.
3. **Write one spec file, run it once**: `python3 <this skill>/scripts/arko.py spec.txt`. It prints the
   size, the problems found, and the path of a preview PNG. Fix what it prints by moving a node to
   another cell or shortening a label, never by bending an arrow. Read the PNG; if it is clean and you
   would publish it, stop: do not run again.
4. **Answer** with the SVG's path and a one or two sentence caption for the figure. The SVG is the whole
   diagram: it carries its spec, and a clean run removes the spec file.

**Changing a diagram later**: `arko.py --spec diagram.svg > spec.txt`, edit, run the spec again. To
redraw one unchanged (for instance after an update of the skill): `arko.py diagram.svg`.

## The spec

```
label "One sentence saying what the picture shows"     # alt text, not drawn
out out.svg                                            # relative to the spec file
# architecture, flow, state machine: declare nodes, then give the grid
node api service "API service" "REST"                  # id, kind, name, up to two more short lines
node db store logo=postgresql "PostgreSQL" "orders"    # a data store
node paid pill good "paid"                             # a state
node start dot                                         # start marker; `node done end` is an end marker (several allowed)
grid gap_x="REST, events",30 gap_y=44                  # optional; one value per gap, in order
  web api    db                                        # rows of ids, indented;  - = empty cell
  -   worker db                                        # an id repeated in neighbouring cells spans them
group ours service "Our cluster" api worker db         # a titled panel around nodes; groups may nest
link a1 web api "REST"                                 # an arrow by the simplest route; the label is optional
link a2 api web "events" shift=10 dashed               # options go after the label
link a3 paid paid "retry" side=r                       # a node back to itself: a loop on side t (default), b, l or r

# sequence diagram: instead of grid and links
seq
  actor b screen "Browser"
  actor pay external "Payments"
  actor db store logo=postgresql "PostgreSQL"          # actors take logos too
  msg b pay "charge"
  msg pay pay "check the card"                         # an actor's own step: a loop on its lifeline
  frame "charge succeeds"                              # boxes the steps until `end`; alternatives are two frames
    msg pay b "charge id" dashed                       # dashed = an answer
    frame "first order"                                # frames nest
      msg pay db "save"
    end
  end

legend screen="client" service="our code" line="answer",dashed line="creates",thick
animate out-animated.svg "Title"                       # only when wanted, see below
  frame "1 · The browser asks" nodes=web,api edges=a1
```

- **Kinds**: `service` `screen` `store` `external` `runtime` for things; `neutral` `good` `bad` `held` for
  states. Actors and legends use the same kinds.
- **Gaps**: a value is the longest arrow label crossing that gap, in quotes, or a number of pixels, or
  `-` for the default (40 across, 44 down, which holds a vertical arrow with its label beside it).
- **Link options**: `shift=-10` and `shift=10` for two arrows between the same pair (merge a third into
  one of them); `dashed` for a
  return or optional path; `thick` for the one arrow that creates something; `via=v` leaves vertically
  then turns once, `via=h` the reverse; `at=X,Y anchor=start|middle|end` moves a label (last resort).
  An end may be a group id, meaning the whole group.
- **Two sources into one target**: put the target under or beside one source; the other arrives with `via=`.
- **Spanning**: a box stretches over its cells, across or down; a pill stays its size.
- **State machines**: `neutral` an ordinary state, `held` waiting or paused, `good` the successful end,
  `bad` an end without success. Show final states by colour and legend; one `end` marker is enough.
- **Sequences**: the only layout choice is the order of the actors: put those that talk most side by side.
  Each gap between lifelines is as wide as the labels that cross it, so a long message between neighbours
  widens one gap, not the whole picture.

## Rules that keep it clean

- **Labels are short**: a node is a name plus at most two short lines; an arrow says what flows in one to
  three words. Detail goes in the caption. Never shorten a name the reader will search for.
- **Width**: aim for 900px or less (the printed line tells you). Three columns of two-line nodes is about
  the limit, so prefer more rows to more columns: put stores and outside systems below, not beside.
- **Group titles** are one or two words: the title sits at the group's top left, and the checker reports
  an arrow that runs through it (shorten the title then).
- **Merge identical arrows**: if every node in a group uses the same store, draw one arrow from the group.
- **Colour means kind of thing.** Add a legend when two or more kinds or line styles appear.
- **Logos** only when a node *is* that third-party technology: `postgresql`, `redis`, `anthropic`,
  `claude` are bundled; another comes from `https://cdn.simpleicons.org/<slug>` saved as
  `assets/logos/<slug>.svg`. No logo is better than a guessed one.
- **Styles**: `aurora` unless the user names another: add a line `style aurora-dark`, `style classic` or
  `style dark`. Nothing else changes.
- **Animation** only when there is an order to follow (a request through a system, an entity through its
  states), and always beside the still, never instead of it. Four to eight frames, each lighting the
  arrows of one step and the nodes at their ends, with a short numbered caption.
