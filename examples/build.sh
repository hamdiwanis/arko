#!/bin/sh
# Regenerate every picture in docs/ from the specs in this folder.
cd "$(dirname "$0")" || exit 1
for spec in assistant architecture states sequence flow shapes model c4 job highlight mindmap timeline kanban git; do python3 ../scripts/arko.py --keep --no-png $spec.txt; done
for spec in gallery/*.txt; do python3 ../scripts/arko.py --keep --no-png "$spec"; done     # the README's gallery
for style in aurora-dark classic dark mono sketch; do
  { echo "style $style"; sed -e "s|architecture-aurora.svg|architecture-$style.svg|" -e '/^animate/,$d' architecture.txt; } > .tmp.txt
  python3 ../scripts/arko.py --no-png .tmp.txt; rm -f .tmp.txt
done
# docs/styles.png, the README's picture of the four styles: the four architecture SVGs side by side, each under its style's name.
python3 - <<'EOF'
import base64, re, sys
sys.path.insert(0, "../scripts"); from render import render
from diagram import FONT
styles = [("aurora", "aurora (default, light)"), ("aurora-dark", "aurora-dark (default, dark)"), ("classic", "classic"), ("dark", "dark")]
svgs = [open(f"../docs/architecture-{s}.svg", encoding="utf-8").read() for s, _ in styles]
size = [tuple(float(v) for v in re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', s).groups()) for s in svgs]
col, gap, top = max(w for w, _ in size), 40, 52
cells = "".join(f'<text x="{i * (col + gap)}" y="30" font-size="24" fill="#0F172A">{name}</text>'
                f'<image x="{i * (col + gap)}" y="{top}" width="{w}" height="{h}" href="data:image/svg+xml;base64,{base64.b64encode(s.encode()).decode()}"/>'
                for i, ((_, name), s, (w, h)) in enumerate(zip(styles, svgs, size)))
W, H = 4 * col + 3 * gap, top + max(h for _, h in size)
open("../docs/.styles.svg", "w", encoding="utf-8").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-16 0 {W + 32} {H + 16}" font-family="{FONT}"><rect x="-16" width="{W + 32}" height="{H + 16}" fill="#FFFFFF"/>{cells}</svg>')
print("docs/styles.png" if render("../docs/.styles.svg", "../docs/styles.png", 2660) else "docs/styles.png not made: no renderer (rsvg-convert or Chrome)", file=sys.stderr)
EOF
rm -f ../docs/.styles.svg
