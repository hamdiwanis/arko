#!/usr/bin/env python3
"""Render an SVG to a PNG so it can be looked at:  render.py in.svg out.png [width]
Uses the first of: rsvg-convert, a Chrome or Chromium on this machine (headless), macOS Quick Look."""
import glob, os, re, shutil, subprocess, sys, tempfile

def render(src, out, width=1400):
    """Write out (a PNG) from src (an SVG). Returns out, or None when no renderer is installed."""
    src, out = os.path.abspath(src), os.path.abspath(out)
    m = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', open(src, encoding="utf-8").read()); w, h = (float(m.group(1)), float(m.group(2))) if m else (1400, 900)
    height = int(width * h / w) + 1
    if shutil.which("rsvg-convert"):
        if subprocess.run(["rsvg-convert", "-w", str(width), "-o", out, src]).returncode == 0: return out
    home = os.path.expanduser("~")
    chromes = (["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium"]
               + sorted(glob.glob(home + "/Library/Caches/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"), reverse=True)
               + sorted(glob.glob(home + "/.cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell"), reverse=True)
               + [p for p in (shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("chromium-browser")) if p])
    for c in chromes:
        if not os.path.exists(c): continue
        with tempfile.TemporaryDirectory() as prof:
            r = subprocess.run([c, "--headless", "--disable-gpu", "--hide-scrollbars", f"--window-size={width},{height}",
                                f"--user-data-dir={prof}", f"--screenshot={out}", "file://" + src], capture_output=True, timeout=90)
        if r.returncode == 0 and os.path.exists(out): return out
    if shutil.which("qlmanage"):
        d = os.path.dirname(out)
        if subprocess.run(["qlmanage", "-t", "-s", str(width), "-o", d, src], capture_output=True).returncode == 0:
            os.replace(os.path.join(d, os.path.basename(src) + ".png"), out); return out
    return None

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    print(render(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1400) or sys.exit("no renderer found: install librsvg (rsvg-convert) or Chrome"))
