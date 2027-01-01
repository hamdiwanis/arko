#!/usr/bin/env python3
"""Render an SVG to a PNG so it can be looked at:  render.py in.svg out.png [width]
Uses the first of: rsvg-convert, a Chrome, Chromium or Edge on this machine (headless), macOS Quick Look."""
import glob, os, pathlib, re, shutil, subprocess, sys, tempfile

def render(src, out, width=1400, quick=False):
    """Write out (a PNG) from src (an SVG). Returns out, or None when no renderer is installed.
    quick: for a look at the layout only: rsvg-convert leaves out the cards' soft shadows, which take it half its time."""
    src, out = os.path.abspath(src), os.path.abspath(out); svg = open(src, encoding="utf-8").read()
    m = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', svg); w, h = (float(m.group(1)), float(m.group(2))) if m else (1400, 900)
    height = int(width * h / w) + 1
    if shutil.which("rsvg-convert"):
        flat = re.sub(r' filter="url\(#[^"]*"', "", svg).encode() if quick else None         # given on stdin: an arko SVG names no file beside it
        if subprocess.run(["rsvg-convert", "-w", str(width), "-o", out] + ([] if quick else [src]), input=flat).returncode == 0: return out
    home = os.path.expanduser("~")
    chromes = (["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium"]
               + [os.path.join(os.environ[v], *p) for p in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe"))
                  for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if v in os.environ]     # Windows: Chrome, then Edge, which every Windows has
               + sorted(glob.glob(home + "/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"), reverse=True)
               + sorted(glob.glob(home + "/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"), reverse=True)
               + [p for p in (shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")) if p])
    for c in chromes:
        if not os.path.exists(c): continue
        with tempfile.TemporaryDirectory() as prof:            # a page that stretches the picture to the window, whatever size the SVG gives itself
            page = os.path.join(prof, "page.html")
            with open(page, "w", encoding="utf-8") as f: f.write(f'<!DOCTYPE html><style>html,body{{margin:0}}img{{display:block;width:100%}}</style><img src="{pathlib.Path(src).as_uri()}">')
            r = subprocess.run([c, "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={width},{height}",
                                f"--user-data-dir={prof}", f"--screenshot={out}", pathlib.Path(page).as_uri()], capture_output=True, timeout=90)
        if r.returncode == 0 and os.path.exists(out): return out
    if shutil.which("qlmanage"):
        d = os.path.dirname(out)
        if subprocess.run(["qlmanage", "-t", "-s", str(width), "-o", d, src], capture_output=True).returncode == 0:
            os.replace(os.path.join(d, os.path.basename(src) + ".png"), out); return out
    return None

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    print(render(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1400) or sys.exit("no renderer found: install librsvg (rsvg-convert) or Chrome"))
