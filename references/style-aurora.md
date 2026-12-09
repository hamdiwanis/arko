# Aurora style

`Diagram(w, h, label, style="aurora")`, or `style="aurora-dark"` for the same on a dark page. White cards on a white page, each with a gradient icon chip
whose colour says its kind, hairline borders, grey arrows, arrow labels on small white pills. Every call
is the same as in the classic style; only the look and the sizes below differ. The code is in
`scripts/style_aurora.py`; there is no need to read it.

## What changes

- **Kinds** colour the chip: `service` indigo, `screen` violet, `store` amber, `runtime` emerald,
  `external` slate with a dashed border. States (`pill=True`) are tinted pills without a chip: `good`
  green, `bad` orange, `held` amber, `neutral` white.
- **Stores are cards** with a database chip, not cylinders; `store()` and `box(kind="store")` look alike.
- **Logos** go inside the chip, in white. The rule for when to use one is unchanged.
- **Groups**: pass `group(..., kind=)` so the small-caps title takes the colour of what the group holds.
  Keep titles short: an arrow entering a group from above must not pass through the title.
- `thick=True` draws green. Rose is reserved for the animated highlight.

## Sizes (these replace the classic numbers)

- **Card size**: pass `w=None, h=None` and the card fits its text and chip (36px high for one line,
  56px for two). Give the cards of one column the same width with `max(d.size(lines)[0], ...)`. Do not
  work widths out by hand; that is where time goes in this style.
- **Gaps**: a label pill is its text plus 14px wide and 20px high. Leave the label's width plus 40px in
  a gap with a horizontal labelled arrow, and 44 to 52px for a vertical one.
- **Sequence diagrams**: lifelines at least the longest message label plus 50px apart (and no closer
  than the actor cards allow), messages 40px apart, each label 15px above its line. Keep the left edge
  of a frame clear of the first lifeline so the frame's label chip is not crossed.
- A label next to a group border: place it with `at=` in the free gap, not on the border.
