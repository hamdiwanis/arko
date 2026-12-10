# Arko reference: the rarer parts

Read only the section the diagram needs. Everything here goes in the same spec file as SKILL.md describes.

## Data models and classes

```
node users table "users" "id | uuid | PK" "email | text"      # a title, then rows of one to three cells: name | type | key
node shape table service "Shape" "+area(): float" "--" "+draw()"   # a class: "--" is a rule between fields and methods
grid
  users orders
link orders users "placed by" head=one tail=many              # crow's feet: one, many
link items orders from="*" to="1"                             # or small texts at the two ends
link circle shape head=triangle                               # inheritance
```

A table is as wide as its column and as tall as its rows. Kind `store` (default) for tables, `service` for classes.

## Arrow heads and end texts

`head=` (at the target) and `tail=` (at the source) take `arrow` `none` `triangle` (inheritance) `diamond`
(composition) `odiamond` (aggregation) `circle` `open` `one` `many` `cross`. `from="1" to="*"` puts a small text
at each end. `curve` joins the facing sides with one smooth curve. `color=#6366F1` colours one link.
`at=X,Y anchor=start|middle|end` moves a label: a last resort. A legend names a line style: `line="creates",thick`.

## Mind map, timeline, kanban, git graph

Each replaces `grid`; nodes, links and groups are made for you (ids below), and `link`, `legend`, `class` may follow.

```
mindmap                          # indent a topic under the one it belongs to; one central topic
  "Arko"                         # ids n1, n2 ... in order, or write one first: `shapes "Shapes"`
    "Shapes"
      "diamond"
    "Checks"

timeline                         # a date, then what happened; ids t1, t1_1, t1_2, t2 ...
  at "2024" "First release" "Aurora style"
  at "2025" "Spec files"

kanban                           # a column's title, then its cards; ids k1_1 ..., groups col1 ...
  col "To do" "Write the guide" "Fix the build"
  col "Done" "Parser"

git                              # ids c1, c2 ... in order; lanes are main, then each branch
  commit "init"
  branch shapes
  commit "diamond"
  checkout main
  commit "fix"
  merge shapes "v1.2"
```

A C4 diagram needs nothing new: `person` nodes, a box with a second line for each system or container, a `group`
for each boundary, kind `external` for systems that are not yours.

## More shapes

`node id SHAPE [kind] "text"`: `hexagon` `circle` `parallelogram` (input, output) `cloud` `queue` `document`
`note` (a sticky note; join it with `link n x line dashed`) `code` (monospace, `\n` between lines) `text`
(words alone) and `image image=photo.png "Caption"` (png, jpg, gif, webp or svg, stored inside the SVG).
State machines: `node c choice` (a small diamond, no text) and `node f bar` (a fork or join; repeat its id down
a column of cells to stand it upright). A composite state is a `group` of states; concurrent regions are two
groups inside one.

## Sequence extras

```
seq numbered                     # numbers the messages
  box "Our side" api db          # an outline round neighbouring actors
  msg api job "start" create     # job's box appears at this message
  msg api job "stop" destroy     # job's lifeline ends here, with a cross
  msg api log "event" async      # an open head: the sender does not wait
  frame "charge succeeds"
    msg pay api "id" dashed
  else "charge declined"         # the other case, in the same frame
    msg pay api "reason" dashed
  end
```

## Links, tooltips and own colours

On any node or actor: `href=https://example.com/api` and `tip="Owned by payments"` (they work where the SVG is
inline in a page or opened by itself, not through `<img>`); `fill=#FEE2E2 stroke=#DC2626 ink=#7F1D1D opacity=0.5`
for its own colours. Colour still means kind: use own colours for one thing to point out, with a legend line.

```
class hot fill=#FEE2E2 stroke=#DC2626 api db*     # a named look, then the ids it dresses (* matches any run of letters)
node cache store "Cache" class=hot                # or name the class on the node
```

## Text

Inside any text: `**bold**`, `*italic*`, `` `code` ``. `\n` starts a line in a label, note or code node.

## Variables and shared files

```
set db PostgreSQL                # then $db anywhere below
include common.txt               # that file's lines, as if written here; the SVG stores the result
```

## Styles and direction

`style sketch` (hand-drawn), `style mono` (greys, for print), `style switch` (light and dark like the default,
but dark when the page has `class="dark"` or `data-theme="dark"` around an inline SVG, not when the system is).
`direction rtl` mirrors the grid and the actors for right-to-left readers.

## Command line

`--png FILE` also writes a PNG to keep. `--strict` exits with 2 when the checker finds a problem. `--keep` leaves
the spec file. `--no-png` skips the preview. `--out-dir DIR`. `--style NAME`.
`arko.py --from-mermaid file.mmd > spec.txt` turns a Mermaid flowchart or sequence diagram into a spec to start
from: nodes, shapes, links and groups carry over, the grid is a first guess to rearrange.
