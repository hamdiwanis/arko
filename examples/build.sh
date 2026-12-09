#!/bin/sh
# Regenerate every picture in docs/ from the specs in this folder.
cd "$(dirname "$0")" || exit 1
for spec in architecture states sequence; do python3 ../scripts/arko.py --no-png $spec.txt; done
for style in aurora-dark classic dark; do
  sed -e "s|architecture-aurora.svg|architecture-$style.svg|" -e '/^animate/,$d' architecture.txt > .tmp.txt
  python3 ../scripts/arko.py --no-png --style $style .tmp.txt; rm -f .tmp.txt
done
