---
name: arko
description: Draw a diagram as a hand-laid SVG with the bundled script and its layout checker - architecture, flow, state machine, sequence, data model, mind map or timeline, optionally animated step by step. Use when the user wants Claude to draw a diagram as SVG or a presentation-grade figure. Not for D2, Mermaid or PlantUML output, nor charts of data.
---

# Hand-laid SVG diagrams

You decide what is in the picture and which things sit next to each other; `scripts/arko.py` sizes,
places, draws, checks and renders. Read `REFERENCE.md` beside this page only for a part listed at the
end, and no other file of the skill. Do not write SVG or work out pixel positions by hand.

## Steps

1. **List the nodes and the connections** (from, to, what flows) from the source. Draw only what the
   source supports, leave nothing out that it names, and say in your answer what you inferred.
2. **Choose the cells**: a small grid where connected things share a row or a column and sit side by
   side, the busiest node in the middle, stores and outside systems next to the one thing that uses them.
   Two sources that share two targets cross unless a target sits between them.
3. **Write one spec file, run it once**: `python3 <this skill>/scripts/arko.py spec.txt`. It prints the
   size, the problems found, and the path of a preview PNG. Fix problems by moving a node to another
   cell or shortening a label, never by bending an arrow. Read the PNG; if it is clean and you would
   publish it, stop: do not run again.
4. **Answer** with the SVG's path and a one or two sentence caption. The SVG is the whole diagram: it
   carries its spec, and a clean run removes the spec file.

**Changing a diagram later**: `arko.py --spec diagram.svg > spec.txt`, edit, run the spec again. To
redraw one unchanged (after an update of the skill): `arko.py diagram.svg`.

## The spec

```
label "One sentence saying what the picture shows" # alt text, not drawn
out out.svg                                        # relative to the spec file
# architecture, flow, state machine: nodes, then the grid
node api service "API service" "REST"              # id, kind, name, up to two more short lines
node db store logo=postgresql "PostgreSQL" "orders"  # a data store
node ok diamond "In stock?"                        # a decision; `node u person "Customer"` is a human
node paid pill good "paid"                         # a state
node start dot                                     # start marker; `node done end` is an end marker
grid                                               # gaps fit the arrow labels by themselves
  web api    db                                    # rows of ids, indented;  - = empty cell
  -   worker db                                    # an id repeated in neighbouring cells spans them
group ours service "Our cluster" api worker db     # a panel around nodes; groups may nest
link a1 web api "REST"                             # an arrow; the id (a1) and the label are optional
link api web "events" shift=10 dashed              # options go after the label
link paid paid "retry" side=r                      # a node back to itself: a loop on side t (default), b, l or r

# sequence diagram: instead of grid and links
seq
  actor b screen "Browser"                         # actors take `person` and `logo=` as nodes do
  actor pay external "Payments"
  msg b pay "charge" +                             # + : pay is busy from here, a bar on its lifeline
  msg pay pay "check the card"                     # an actor's own step: a loop on its lifeline
  note pay "retries twice"                         # over one actor; `note b pay "..."` from b to pay
  frame "charge succeeds"                          # boxes the steps until `end`; frames nest
    msg pay b "charge id" dashed -                 # dashed = an answer; - : pay's bar ends here
  end

legend auto line="answer",dashed                   # auto: the kinds drawn; or name them: screen="client"
animate out-animated.svg "Title"                   # only when wanted, see below
  frame "1 · The browser asks" nodes=web,api edges=a1  # a link without an id is l1, l2 ...; messages m1, m2 ...
```

- **Kinds**: `service` `screen` `store` `external` `runtime` (queues, topics, schedulers) for things;
  `neutral` `good` `bad` `held` for states.
- **Gaps**: only to override: `grid gap_x=60 gap_y=50`, or one value per gap, `-` for the default.
- **Link options**: `shift=-10` and `shift=10` for two arrows between the same pair (merge a third into
  one of them); `dashed` for a return or optional path; `thick` for the one arrow that creates something;
  `both` for a head at each end, `line` for none; `via=v` leaves vertically then turns once, `via=h` the
  reverse. An end may be a group id.
- **Two sources, one target**: put the target under or beside one source; the other arrives with `via=`.
- **Spanning**: a box stretches over its cells, across or down; a pill or diamond stays its size.
- **State machines**: `neutral` an ordinary state, `held` waiting, `good` the successful end, `bad` an
  end without success. Show final states by colour and legend; one `end` marker is enough.
- **Sequences**: the only layout choice is the order of the actors: put those that talk most side by side.

## Rules that keep it clean

- **Labels are short**: a node is a name plus at most two short lines; an arrow says what flows in one to
  three words; a group title is one or two. Detail goes in the caption. Never shorten a name the reader
  will search for.
- **Width**: 900px or less (the printed line tells you). Three columns of two-line nodes is about the
  limit, so prefer more rows to more columns: stores and outside systems below, not beside.
- **Merge identical arrows**: if every node in a group uses one store, draw one arrow from the group.
- **Colour means kind of thing.** Add a legend when two or more kinds or line styles appear.
- **Logos** only when a node *is* that third-party technology: `postgresql` `mysql` `mongodb` `redis`
  `elasticsearch` `kafka` `rabbitmq` `nginx` `docker` `kubernetes` `github` `anthropic` `claude`; another
  from `https://cdn.simpleicons.org/<slug>` saved as `logos/<slug>.svg` beside the spec. Never guess one.
- **Styles**: light, and dark where the reader's system is. Only for a style the user names, add a line
  `style aurora` (light only), `style aurora-dark`, `style classic` or `style dark`.
- **Animation** only when there is an order to follow, and beside the still, never instead of it. Four
  to eight frames, each lighting one step's arrows and the nodes at their ends, with a numbered caption.

## In REFERENCE.md

Data models and classes; mind map, timeline, kanban, git graph; other shapes (hexagon, circle, cloud,
queue, document, note, code, image, choice, fork); sequence numbering, `else`, created actors; arrow
heads, end texts, moved labels; links, tooltips and own colours on nodes; bold text; variables;
`sketch`, `mono` and `switch` styles; right-to-left; PNG export; Mermaid import.
