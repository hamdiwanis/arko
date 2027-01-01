"""Tests for arko:  python3 -m unittest discover tests   (no dependencies; about ten seconds)

- every picture in docs/ is still what its spec draws, byte for byte, so a change to the drawing code shows up as a diff
- the examples in SKILL.md run as written
- each part of the spec language draws a well-formed SVG
- mistakes in a spec are answered with a message that says what to write instead
"""
import glob, os, re, shutil, subprocess, sys, tempfile, unittest
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARKO = os.path.join(ROOT, "scripts", "arko.py")
DOCS = os.path.join(ROOT, "docs")


def arko(*args, cwd=None):
    return subprocess.run([sys.executable, ARKO, *args], capture_output=True, text=True, cwd=cwd)


def read(path, mode="r"):
    with open(path, mode, **({} if "b" in mode else {"encoding": "utf-8"})) as f: return f.read()


def same(a, b): return read(a, "rb") == read(b, "rb")


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="arko-test-"); self.addCleanup(shutil.rmtree, self.dir, True)

    def path(self, name): return os.path.join(self.dir, name)

    def write(self, name, text, mode="w", **kw):
        with open(self.path(name), mode, **({} if "b" in mode else {"encoding": "utf-8"}), **kw) as f: f.write(text)
        return self.path(name)

    def draw(self, spec, *flags, name="d", ok=True):
        """Draw a spec that writes NAME.svg; returns (the run, the SVG text)."""
        p = self.write(name + ".txt", f"out {name}.svg\n" + spec)
        r = arko("--keep", "--no-png", *flags, p)
        if ok: self.assertEqual(r.returncode, 0, r.stderr)
        svg = read(self.path(name + ".svg")) if os.path.exists(self.path(name + ".svg")) else ""
        if svg: xml.dom.minidom.parseString(svg)                    # raises when the file is not well-formed XML
        return r, svg

    def clean(self, spec, *flags, **kw):
        r, svg = self.draw(spec, *flags, **kw); self.assertIn("no problems", r.stderr, r.stderr); return svg

    def refused(self, spec, *words):
        r, _ = self.draw(spec, ok=False); self.assertEqual(r.returncode, 1, r.stderr)
        for w in words: self.assertIn(w, r.stderr)
        self.assertNotIn("Traceback", r.stderr)


FLOW = 'node a "A"\nnode b store "B"\ngrid\n  a b\n'


class Docs(Case):
    def test_examples_draw_the_committed_pictures(self):
        specs = [os.path.join(ROOT, "examples", n + ".txt") for n in "assistant architecture states sequence flow shapes model c4 job highlight mindmap timeline kanban git".split()]
        specs += sorted(glob.glob(os.path.join(ROOT, "examples", "gallery", "*.txt")))
        self.assertGreaterEqual(len(specs), 22)
        for spec in specs:
            out = os.path.join(self.dir, "gallery" if "gallery" in spec else "examples"); os.makedirs(out, exist_ok=True)
            r = arko("--keep", "--no-png", "--out-dir", out, spec)
            self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("no problems", r.stderr, spec + "\n" + r.stderr)
            target = re.search(r"^out (\S+)", read(spec), re.M).group(1)        # ../docs/x.svg, ../../docs/gallery/x.svg
            made = os.path.normpath(os.path.join(out, target)); kept = os.path.normpath(os.path.join(os.path.dirname(spec), target))
            self.assertTrue(same(made, kept), f"{os.path.relpath(kept, ROOT)} is not what {os.path.relpath(spec, ROOT)} draws now: run examples/build.sh, and raise VERSION if the drawing changed")

    def test_every_picture_redraws_to_itself(self):
        svgs = [p for p in glob.glob(os.path.join(DOCS, "**", "*.svg"), recursive=True) if 'id="arko-spec"' in read(p)]
        self.assertGreaterEqual(len(svgs), 25)
        for svg in svgs:
            r = arko("--no-png", "--out-dir", self.dir, svg); self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue(same(svg, self.path(os.path.basename(svg))), os.path.relpath(svg, ROOT))
        self.assertTrue(same(os.path.join(DOCS, "architecture-animated.svg"), self.path("architecture-animated.svg")))

    def test_pictures_are_current(self):
        r = arko("--version", DOCS); n = re.search(r"(\d+) of (\d+) diagrams drawn by this version", r.stdout)
        self.assertTrue(n and n.group(1) == n.group(2), r.stdout)

    def test_spec_comes_back(self):
        r = arko("--spec", os.path.join(DOCS, "states.svg")); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, read(os.path.join(ROOT, "examples", "states.txt")))


class Guide(Case):
    """The spec in SKILL.md is one listing of two diagrams; drawn here with only the lines it leaves to the reader added."""
    def setUp(self):
        super().setUp()
        text = read(os.path.join(ROOT, "SKILL.md"))
        block = re.search(r"## The spec\n\n```\n(.*?)```", text, re.S).group(1)
        self.flow, self.seq = block.split("# sequence diagram: instead of grid and links\n")
        self.tail = self.seq[self.seq.index("legend"):]; self.seq = self.seq[:self.seq.index("legend")]

    def test_flow(self):
        flow = self.flow.replace("grid ", 'node web screen "Web"\nnode worker "Worker"\ngrid ', 1).replace("group ours", "  ok  paid   start\n  -   done   -\ngroup ours", 1)
        flow = "\n".join(l for l in flow.splitlines() if not l.startswith("out ")) + "\nnode done end\n" + self.tail.replace("out-animated.svg", "d-animated.svg")
        r, svg = self.draw(flow)
        for words in ("API service", "PostgreSQL", "In stock?", "Our cluster", "retry"): self.assertIn(words, svg)
        self.assertTrue(os.path.exists(self.path("d-animated.svg")))

    def test_sequence(self):
        seq = self.flow.split("\n")[0] + "\n" + self.seq + self.tail.split("\n")[0]
        svg = self.clean(seq)
        for words in ("Browser", "check the card", "retries twice", "charge succeeds"): self.assertIn(words, svg)

    def test_guide_is_small(self):
        guide = read(os.path.join(ROOT, "SKILL.md"))
        self.assertLessEqual(len(guide), 7100, "SKILL.md is read in full on every use: move detail to REFERENCE.md")
        self.assertLessEqual(len(re.search(r"^description: (.*)$", guide, re.M).group(1)), 400)

    def test_listed_logos_exist(self):
        guide = read(os.path.join(ROOT, "SKILL.md"))
        for name in re.findall(r"`(\w+)`", guide[guide.index("**Logos**"):guide.index("**Styles**")]):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "logos", name + ".svg")), name)


class Features(Case):
    def test_shapes(self):
        spec = "\n".join(f'node {s[:3]}{i} {s} "{s}"' for i, s in enumerate("diamond hexagon circle parallelogram cloud document queue note text person pill".split()))
        ids = re.findall(r"^node (\w+)", spec, re.M)
        svg = self.clean(spec + '\nnode c choice\nnode f bar\nnode code code "a = 1\\n  b = 2"\nnode s dot\nnode e end\n'
                         f'grid\n  {" ".join(ids[:4])}\n  {" ".join(ids[4:8])}\n  {" ".join(ids[8:])} c\n  f code s e\n'
                         f'link {ids[0]} {ids[1]} "yes"\nlink {ids[0]} {ids[4]} "no"\nlink {ids[5]} {ids[6]} both\nlink {ids[2]} {ids[3]} line dashed\n')
        self.assertIn('xml:space="preserve"', svg)

    def test_image_node(self):
        shutil.copy(os.path.join(DOCS, "logo.svg"), self.path("pic.svg"))
        svg = self.clean('node p image image=pic.svg "The logo"\nnode a "A"\ngrid\n  p a\nlink a p\n')
        self.assertIn("data:image/svg+xml;base64,", svg)
        self.refused('node p image image=missing.png "x"\ngrid\n  p\n', "missing.png")

    def test_data_model(self):
        svg = self.clean('node users table "users" "id | uuid | PK" "email | text"\nnode orders table "orders" "id | uuid | PK" "--" "user_id | uuid | FK"\n'
                         'node shape table service "Shape" "+area(): float" "--" "+draw()"\nnode circle table service "Circle" "-r: float"\n'
                         'grid gap_x=90\n  users orders\n  shape circle\nlink orders users "placed by" head=one tail=many\nlink circle shape head=triangle from="1" to="*"\n')
        for word in ("users", "uuid", "+area(): float"): self.assertIn(word, svg)

    def test_arrow_heads(self):
        heads = "arrow none triangle diamond odiamond circle open one many cross".split()
        spec = "".join(f'node a{i} "A"\nnode b{i} "B"\n' for i in range(len(heads))) + "grid gap_x=70\n" + "".join(f"  a{i} b{i}\n" for i in range(len(heads)))
        self.clean(spec + "".join(f"link a{i} b{i} head={h} tail={heads[-1 - i]}\n" for i, h in enumerate(heads)))
        self.refused(FLOW + "link a b head=fork\n", "fork", "triangle")
        r, svg = self.draw('node a "A"\nnode b "B"\ngrid\n  a -\n  - b\nlink a b curve color=#6366F1\n')
        self.assertRegex(svg, r'<path d="M[-\d., ]+C'); self.assertIn("#6366F1", svg)

    def test_mindmap_timeline_kanban_git(self):
        mark = "class hot fill=#FEE2E2 "                         # the ids each block makes are the ones REFERENCE.md names
        self.assertIn("#FEE2E2", self.clean('mindmap\n  "Arko"\n    "Shapes"\n      "diamond"\n    "Checks"\n' + mark + "n4\n", name="m"))
        self.assertIn("#FEE2E2", self.clean('timeline\n  at "2024" "First release" "Aurora style"\n  at "2025" "Spec files"\n' + mark + "t1_2\n", name="t"))
        self.assertIn("#FEE2E2", self.clean('kanban\n  col "To do" "Write the guide" "Fix the build"\n  col "Done" "Parser"\n' + mark + "k2_1\n", name="k"))
        self.assertIn("#FEE2E2", self.clean('git\n  commit "init"\n  branch shapes\n  commit "diamond"\n  checkout main\n  commit "fix"\n  merge shapes "v1.2"\n' + mark + "c4\n", name="g"))
        self.refused('mindmap\n  "Arko"\n    "Shapes"\n' + mark + "n9\n", "n9")
        self.refused('git\n  commit "a"\n  checkout nowhere\n', "nowhere")
        self.refused('mindmap\n  "One"\n  "Two"\n', "one central topic")

    def test_sequence(self):
        svg = self.clean('seq numbered\n  actor u person "User"\n  actor api "API"\n  actor db store "DB"\n  actor job runtime "Job"\n  actor log external "Log"\n'
                         '  box "Our side" api db\n  msg u api "ask" +\n  msg api db "read" +\n  msg db api "rows" dashed -\n  note api db "cached for a minute"\n'
                         '  msg api job "start" create\n  msg api log "event" async\n  frame "it works"\n    msg job api "done" dashed\n  else "it fails"\n'
                         '    msg job api "error" dashed\n  end\n  msg api job "stop" destroy\n  msg api api "tidy up"\n  msg api u "answer" dashed -\nlegend auto\n')
        self.assertIn("cached for a minute", svg); self.assertIn("it fails", svg)
        self.refused('seq\n  actor a "A"\n  actor b "B"\n  msg a b "x" -\n', "+")
        self.refused("seq\n", "no actors")

    def test_links_tips_colours_classes(self):
        svg = self.clean('class hot fill=#FEE2E2 stroke=#DC2626 ap*\nnode api "API" href=https://example.com/api tip="Owned by payments"\n'
                         'node db store "DB" opacity=0.5 ink=#7F1D1D\nnode c store "Cache" class=hot\ngrid\n  api db c\nlink api db\n')
        for part in ('<a href="https://example.com/api"', "<title>Owned by payments</title>", "#FEE2E2", "#7F1D1D", 'opacity="0.5"'): self.assertIn(part, svg)
        self.assertEqual(svg.count("#DC2626") > 1, True)             # the class reached api (by pattern) and c (by name)
        self.refused('node a "A" href=javascript:alert(1)\ngrid\n  a\n', "http")
        self.refused('node a "A" class=nope\ngrid\n  a\n', "nope")
        svg = self.clean('class hot fill="#FEE2E2" a\nnode a "A"\nnode b "B" stroke="#DC2626" opacity="0.5"\ngrid\n  a b\nlink a b color="#0EA5E9"\n', name="quoted")
        for part in ('fill="#FEE2E2"', 'stroke="#DC2626"', 'opacity="0.5"', '"#0EA5E9"'): self.assertIn(part, svg)   # quoted colours, as in the README
        self.refused('node a "A" fill="#ZZZ"\ngrid\n  a\n', "#ZZZ")

    def test_text_markup(self):
        svg = self.clean('node a "**Bold** and *soft*" "`code` & <tag>"\ngrid\n  a\n')
        for part in ('font-weight="700">Bold', 'font-style="italic">soft', "&amp;", "&lt;tag&gt;"): self.assertIn(part, svg)
        self.assertNotIn("**", svg.split("</metadata>")[-1])

    def test_variables_and_includes(self):
        self.write("common.txt", 'set db PostgreSQL\nnode d store "$db"\n')
        svg = self.clean('include common.txt\nnode a "Uses $db"\ngrid\n  a d\nlink a d\n')
        self.assertIn("Uses PostgreSQL", svg)
        os.remove(self.path("common.txt")); os.remove(self.path("d.txt"))
        r = arko("--no-png", self.path("d.svg")); self.assertEqual(r.returncode, 0, r.stderr)      # the SVG stores the included lines
        self.refused("include nothing.txt\n" + FLOW, "nothing.txt")

    def test_styles(self):
        spec = FLOW + 'link a b "reads"\nlegend auto\n'
        for style in ("aurora", "aurora-dark", "classic", "dark", "switch", "auto"):
            svg = self.clean(f"style {style}\n" + spec, name=style)
            self.assertEqual("prefers-color-scheme" in svg, style == "auto", style)
        self.assertIn("[data-theme=dark]", read(self.path("switch.svg")))
        self.refused("style neon\n" + FLOW, "neon", "aurora")
        self.clean(spec, "--style", "dark", name="flag"); self.assertIn("style dark", arko("--spec", self.path("flag.svg")).stdout)

    def test_right_to_left(self):
        def x(svg, name): return float(re.search(rf'<text x="([-\d.]+)"[^>]*>{name}</text>', svg).group(1))
        ltr = self.clean("style classic\n" + FLOW, name="l"); rtl = self.clean("style classic\ndirection rtl\n" + FLOW, name="r")
        self.assertLess(x(ltr, "A"), x(ltr, "B")); self.assertGreater(x(rtl, "A"), x(rtl, "B"))

    def test_automatic_gaps_and_ids(self):
        self.clean('node a "A"\nnode b "B"\ngrid\n  a b\nlink a b "a label much longer than the usual gap"\nanimate d-steps.svg "Steps"\n  frame "1 · it flows" nodes=a,b edges=l1\n')
        self.assertTrue(os.path.exists(self.path("d-steps.svg")))
        self.refused(FLOW + 'link a b\nanimate x.svg "T"\n  frame "1" nodes=a edges=l2\n', "l2")

    def test_own_logo_travels_with_the_svg(self):
        os.makedirs(self.path("logos"))
        self.write("logos/acme.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M2 2h20v20H2z"/></svg>')
        svg = self.clean('node a logo=acme "Acme"\ngrid\n  a\n'); self.assertIn("M2 2h20v20H2z", svg)
        shutil.rmtree(self.path("logos"))
        r = arko("--no-png", self.path("d.svg")); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("M2 2h20v20H2z", read(self.path("d.svg")))
        self.write("logos/bad.svg", "<svg/>") if os.makedirs(self.path("logos")) is None else None
        self.refused('node a logo=bad "Bad"\ngrid\n  a\n', "path")


    def test_text_stays_readable_on_a_fill(self):
        svg = self.clean('node a "Pale" "second" fill=#FEE2E2\nnode b "Deep" fill=navy\nnode c "Own" fill=#FEE2E2 ink=#7F1D1D\ngrid\n  a b c\n')
        ink = lambda t: re.search(rf'<text [^>]*?fill="([^"]*)"[^>]*>{t}</text>', svg).group(0)
        self.assertNotIn("class=", ink("Pale")); self.assertIn('fill="#0F172A"', ink("Pale"))      # dark in the light drawing and in the dark one
        self.assertIn("f0F172A", ink("second"))                                                    # grey in the light one, dark in the dark one
        self.assertIn('fill="#F8FAFC"', ink("Deep")); self.assertIn('fill="#7F1D1D"', ink("Own"))
        svg = self.clean('style dark\nnode t table "orders" "id | uuid" fill=#FEE2E2\ngrid\n  t\n', name="t")
        self.assertIn('fill="#E6EDF3"', ink("orders")); self.assertIn('fill="#0F172A"', ink("id"))     # the title is on its own band

    def test_ids_do_not_clash_in_one_page(self):
        ids = lambda svg: set(re.findall(r'<(?:linearGradient|filter) id="([^"]+)"', svg))
        anim = 'animate a-steps.svg "T"\n  frame "1" nodes=a\n'
        a, b = self.clean(FLOW + anim, name="a"), self.clean(FLOW + "link a b\n", name="b"); steps = read(self.path("a-steps.svg"))
        for x, y in ((a, b), (a, steps)): self.assertTrue(ids(x)); self.assertFalse(ids(x) & ids(y))
        for svg in (a, b, steps): self.assertEqual(set(re.findall(r'"url\(#([^)]+)\)"', svg)) - ids(svg), set())
        self.assertEqual(a, self.clean(FLOW + anim, name="a"))

    def test_group_title_and_tall_spans_have_room(self):
        for style in ("aurora", "classic"):
            svg = self.clean(f'style {style}\nnode a "A"\nnode b "B"\ngrid\n  a b\ngroup g "A title much wider than the box under it" a\n')
            self.assertGreater(float(re.search(r'<rect x="[^"]*" y="[^"]*" width="([^"]*)"[^>]*rx="1[46]"', svg).group(1)), 240)
        self.clean('node t table "t" ' + " ".join(f'"row {i}"' for i in range(12)) + '\nnode a "A"\nnode b "B"\nnode c "C"\nnode d "D"\ngrid\n  t a\n  t b\n  c d\n')
        self.clean('seq\n  actor a "A"\n  actor b "B"\n  frame "a title a good deal wider than the two actors under it are"\n    msg a b "x"\n  end\n')

    def test_only_used_gradients_are_stored(self):
        svg = self.clean(FLOW); self.assertEqual(len(re.findall("<linearGradient ", svg)), 2); self.assertIn("<filter ", svg)
        self.assertNotIn("<defs>", self.clean('node t text "only words"\nnode u text "more words"\ngrid\n  t u\n', name="w"))

    def test_actor_ids_are_free(self):
        svg = self.clean('seq\n  actor note1 "Notes"\n  actor frame0 "Frames"\n  msg note1 frame0 "hi"\n  note note1 "a note"\n  frame "case"\n    msg frame0 note1 "yo"\n  end\n')
        for word in ("Notes", "Frames", "a note", "case"): self.assertEqual(svg.count(f">{word}<"), 1, word)

    def test_link_ids(self):
        three = 'node a "A"\nnode b "B"\nnode c "C"\ngrid\n  a b c\n'
        self.clean(three + 'link l2 a b\nlink b c\nanimate d-s.svg "T"\n  frame "1" edges=l2,l3\n')
        self.clean(three + "link a b\nlink l1 b c\n")
        self.refused(three + "link x a b\nlink x b c\n", "declared twice")

    def test_quoted_values(self):
        svg = self.clean('node a logo="redis" class="hot" tip="says \\"hi\\"" "A"\nnode b "B"\nclass hot fill="#FEE2E2"\ngrid gap_x="a, b"\n  a b\nlink a b head="one" shift="4"\n')
        self.assertIn("#FEE2E2", svg); self.assertIn("says &quot;hi&quot;", svg)

    def test_options_that_do_nothing_are_told(self):
        r, _ = self.draw(FLOW + "link a b via=v side=t\n"); self.assertIn("via=v does nothing", r.stderr); self.assertIn("side=t does nothing", r.stderr)
        self.assertIn("no problems", r.stderr)

    def test_retired_styles(self):
        r, svg = self.draw("style sketch\n" + FLOW); self.assertIn("no longer has the style sketch", r.stderr); self.assertIn("prefers-color-scheme", svg)
        r = arko("--no-png", self.path("d.svg")); self.assertNotIn("sketch", r.stderr)             # told once: the SVG stores the style it was drawn in
        r, _ = self.draw(FLOW, "--style", "sketch", ok=False); self.assertEqual(r.returncode, 1)


class Mistakes(Case):
    def test_no_script_in_a_link(self):
        for href in ("javascript:alert(1)", "java\\nscript:alert(1)", " JavaScript:alert(1)", "java\tscript:alert(1)", "data:text/html,x"):
            self.refused(f'node a "A" href="{href}"\ngrid\n  a\n', "http")
        for href in ("https://example.com/a?b=c:d", "mailto:a@example.com", "docs/a.html#x:y", "/a b"): self.clean(f'node a "A" href="{href}"\ngrid\n  a\n')

    def test_curves_are_checked(self):
        r, _ = self.draw('node a "A"\nnode b "B"\nnode c "C"\ngrid\n  a b c\nlink a c curve\n'); self.assertIn("edge l1 passes through b", r.stderr)
        r, _ = self.draw('node a "A"\nnode b "B"\nnode c "C"\nnode d "D"\ngrid\n  a b\n  c d\nlink a d curve\nlink c b curve\n'); self.assertIn("edges l1 and l2 cross", r.stderr)
        self.clean('node a "A"\nnode b "B"\nnode c "C"\ngrid\n  a b\n  - c\nlink a b curve\nlink a c curve\n')

    def test_only_arko_drawings_are_written_over(self):
        mine = '<svg xmlns="http://www.w3.org/2000/svg"><!-- by hand --></svg>'
        self.write("d.svg", mine); r = arko("--no-png", self.write("s.txt", "out d.svg\n" + FLOW))
        self.assertEqual(r.returncode, 1); self.assertIn("arko did not draw it", r.stderr); self.assertEqual(read(self.path("d.svg")), mine); self.assertTrue(os.path.exists(self.path("s.txt")))
        self.write("s.txt", FLOW + 'animate d.svg "T"\n  frame "1" nodes=a\n'); r = arko("--no-png", self.path("s.txt"))
        self.assertEqual(r.returncode, 1); self.assertEqual(read(self.path("d.svg")), mine); self.assertFalse(os.path.exists(self.path("s.svg")))
        os.remove(self.path("d.svg")); self.clean(FLOW); self.clean(FLOW + "link a b\n")                # its own, again

    def test_previews_do_not_share_a_file(self):
        sys.path.insert(0, os.path.join(ROOT, "scripts")); self.addCleanup(sys.path.pop, 0)
        from spec import temp
        a, b = (temp(os.path.join(self.dir, d, "d.svg")) for d in ("one", "two")); self.addCleanup(os.rmdir, a); self.addCleanup(os.rmdir, b)
        self.assertNotEqual(a, b); self.assertEqual(a, temp(os.path.join(self.dir, "one", "other.svg")))

    def test_lines_are_counted_in_their_own_file(self):
        self.write("common.txt", 'node x "X"\nnode y "Y"\n\n')
        self.refused("include common.txt  # shared\ngrid\n  x y\nlink x nope\n", "line 5: ")           # the out line draw() adds is line 1
        self.write("common.txt", 'node x "X"\nnode y servce "Y"\n'); self.refused('include "common.txt"\ngrid\n  x y\n', "line 2 of common.txt")
        r, _ = self.draw('node a "A"\nlink a\n', "--style", "dark", ok=False); self.assertIn("line 3:", r.stderr)

    def test_animations(self):
        self.refused(FLOW + 'animate x.svg "T"\n', "no frames")
        self.clean(FLOW + 'animate d-s.svg "T" seconds=0.2\n  frame "1" nodes=a\n')
        for times in re.findall(r'keyTimes="([^"]*)"', read(self.path("d-s.svg"))):
            t = [float(x) for x in times.split(";")]; self.assertEqual(t, sorted(t)); self.assertGreaterEqual(t[0], 0)
        r, _ = self.draw(FLOW + 'animate d-s.svg "T"\n  frame "' + "wide " * 30 + '" nodes=a\n', "--strict", ok=False)
        self.assertEqual(r.returncode, 2); self.assertIn("caption of frame 1", r.stderr)

    def test_numbers_and_colours(self):
        for bad in ("link a b shift=nan", "link a b shift=inf", "link a b at=1.2.3,4", "link a b color=#12345", 'legend line="x",#zz'): self.refused(FLOW + bad + "\n", "line 6")
        self.refused('node a "A" fill=#12345\ngrid\n  a\n', "#12345"); self.refused('node a "A"\nnode b "B"\ngrid gap_x=nan\n  a b\n', "gap_x")

    def test_comment_after_a_quote(self):
        svg = self.clean('node a "A"# the first\nnode b "B" # the second\ngrid\n  a b\n')
        self.assertNotIn("&quot;", svg.split("</metadata>")[-1])

    def test_messages(self):
        self.refused('node a servce "A"\ngrid\n  a\n', "servce", "service")
        self.refused('node a "A"\ngrid\n  a b\n', "b")
        self.refused(FLOW + "link a c\n", "c")
        self.refused(FLOW + 'animate x.svg "T" seconds=0\n  frame "1" nodes=a\n', "more than 0")
        self.refused(FLOW + "link a b head=\n", "head")
        self.refused("nonsense here\n", "nonsense")
        self.refused("", "node")

    def test_files(self):
        r = arko("--no-png", "--keep", self.write("bom.txt", "\ufeff" + FLOW)); self.assertIn("no problems", r.stderr, r.stderr)
        self.write("latin.txt", "node a \"Caf\xe9\"\ngrid\n  a\n".encode("latin-1"), "wb")
        r = arko("--no-png", self.path("latin.txt")); self.assertEqual(r.returncode, 1); self.assertIn("UTF-8", r.stderr)
        self.clean('node a "A\x07\x1b"\ngrid\n  a\n', name="ctl")
        r = arko("--no-png", self.path("absent.txt")); self.assertEqual(r.returncode, 1); self.assertNotIn("Traceback", r.stderr)
        r = arko("--no-png", os.path.join(DOCS, "logo.svg")); self.assertEqual(r.returncode, 1); self.assertIn("holds no spec", r.stderr)

    def test_checker_and_strict(self):
        crossed = 'node a "A"\nnode b "B"\nnode c "C"\nnode d "D"\ngrid\n  a b\n  c d\nlink a d\nlink b c\n'
        r, _ = self.draw(crossed); self.assertIn("problem", r.stderr); self.assertTrue(os.path.exists(self.path("d.txt")))
        r, _ = self.draw(crossed, "--strict", ok=False); self.assertEqual(r.returncode, 2)
        r, _ = self.draw('node a "A"\nnode b "B"\ngrid gap_y=60\n  a\n  b\ngroup g "A long group title" b\nlink a b "covers the title here"\n')
        self.assertIn("title of group g", r.stderr)

    def test_clean_run_removes_the_spec_and_keeps_it_in_the_svg(self):
        p = self.write("d.txt", "out sub/d.svg\n" + FLOW); r = arko("--no-png", p)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertFalse(os.path.exists(p))
        back = arko("--spec", self.path("sub/d.svg")); self.assertEqual(back.stdout, "out sub/d.svg\n" + FLOW)
        moved = self.path("moved.svg"); shutil.move(self.path("sub/d.svg"), moved)
        before = read(moved, "rb"); r = arko("--no-png", moved); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read(moved, "rb"), before)

    def test_many_files_at_once(self):
        os.makedirs(self.path("one/logos")); logo = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M2 2h20v20H2z"/></svg>'
        self.write("one/logos/acme.svg", logo); own = 'node a logo=acme "A"\ngrid\n  a\n'
        a, bad, b = self.write("one/a.txt", own), self.write("bad.txt", own), self.write("b.txt", FLOW)
        r = arko("--no-png", a, bad, b); self.assertEqual(r.returncode, 1); self.assertIn("no logo named acme", r.stderr)          # one file's logos are not the next one's
        svgs = [self.path("one/a.svg"), self.path("b.svg")]; before = [read(p, "rb") for p in svgs]
        for p in svgs: self.assertTrue(os.path.exists(p))
        r = arko("--no-png", svgs[0], self.path("one/logos/acme.svg"), svgs[1]); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("passed over", r.stderr); self.assertEqual([read(p, "rb") for p in svgs], before); self.assertEqual(read(self.path("one/logos/acme.svg")), logo)
        r = arko("--no-png", *svgs, self.path("absent.svg")); self.assertEqual(r.returncode, 1); self.assertNotIn("Traceback", r.stderr)
        self.assertEqual(arko("--png", "x.png", *svgs).returncode, 1)

    @unittest.skipUnless(shutil.which("rsvg-convert"), "needs rsvg-convert")
    def test_quick_preview_leaves_the_drawing_whole(self):
        p = self.write("d.txt", FLOW); r = arko("--keep", "--png", self.path("kept.png"), p); self.assertEqual(r.returncode, 0, r.stderr)
        shot = re.search(r"look at (.*)", r.stderr).group(1); self.addCleanup(shutil.rmtree, os.path.dirname(shot), True)
        for png in (shot, self.path("kept.png")): self.assertEqual(read(png, "rb")[:8], b"\x89PNG\r\n\x1a\n")
        self.assertIn('filter="url(#', read(self.path("d.svg")))

    def test_version_and_usage(self):
        r = arko("--version"); self.assertRegex(r.stdout.strip(), r"^arko \d+\.\d+\.\d+$")
        r = arko(); self.assertIn("--strict", r.stdout + r.stderr)
        r = arko("--from-mermaid", "x.mmd"); self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main()
