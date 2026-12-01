"""Build deliverables/final-video/reproscout-final.pptx from the instructor template.

Not part of the package; needs python-pptx, lxml and Pillow in any environment, e.g.

    uv run --with python-pptx --with pillow python deliverables/final-video/build_deck.py \
        . deliverable3-template.pptx <unzipped-template>/ppt/media

The third argument is the template's media folder (no longer used: no slide shows a stock photo).
Slides 1 and 10 draw their own background with shapes (navy gradient, faint grid and code lines);
slide 1 has no title bar. Slide 7's images are crops of the screen captures of the same run.
A previously built reproscout-final.pptx also works as the template argument: its second slide
keeps the template's title placeholder and layout, and all existing slides are dropped.
Speaker notes hold the narration from docs/final-video-script.md.
"""

import copy
import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

REPO = Path(sys.argv[1])
TEMPLATE = Path(sys.argv[2])
TPL_MEDIA = Path(sys.argv[3])
OUT = REPO / "deliverables/final-video/reproscout-final.pptx"

BG = RGBColor(0x14, 0x1E, 0x29)
CARD = RGBColor(0x21, 0x30, 0x40)
CARD2 = RGBColor(0x1A, 0x27, 0x35)
LINE = RGBColor(0x3A, 0x4D, 0x60)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0xB8, 0xC4, 0xD0)
TEAL = RGBColor(0x3F, 0xD0, 0xB5)
AMBER = RGBColor(0xF4, 0xB9, 0x42)
CORAL = RGBColor(0xF2, 0x6B, 0x5B)
CODEBG = RGBColor(0x0D, 0x14, 0x1C)
SANS = "Calibri"
MONO = "Courier New"

prs = Presentation(str(TEMPLATE))
tpl_slides = list(prs.slides)
layout = tpl_slides[1].slide_layout
TITLE_SP = None
for shp in tpl_slides[1].shapes:
    if shp.is_placeholder:
        TITLE_SP = copy.deepcopy(shp._element)


def drop_template_slides():
    sld_ids = prs.slides._sldIdLst
    for sld_id in list(sld_ids)[: len(tpl_slides)]:
        prs.part.drop_rel(sld_id.rId)
        sld_ids.remove(sld_id)


def set_title(slide, text):
    sp = copy.deepcopy(TITLE_SP)
    slide.shapes._spTree.append(sp)
    # remove autofit scale, set explicit Calibri 26pt white
    body = sp.find(qn("p:txBody"))
    bodypr = body.find(qn("a:bodyPr"))
    for child in list(bodypr):
        bodypr.remove(child)
    etree.SubElement(bodypr, qn("a:normAutofit"))
    p = body.find(qn("a:p"))
    r = p.find(qn("a:r"))
    rpr = r.find(qn("a:rPr"))
    rpr.set("sz", "2600")
    for tag in ("a:latin", "a:cs"):
        el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", SANS)
    r.find(qn("a:t")).text = text


def new_slide(title, notes, bg_photo=None, dim=82):
    slide = prs.slides.add_slide(layout)
    for ph in list(slide.placeholders):
        ph._element.getparent().remove(ph._element)
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    fill(bg, BG)
    bg.name = "Background"
    if bg_photo:
        pic = slide.shapes.add_picture(str(bg_photo), 0, 0, prs.slide_width, prs.slide_height)
        crop_to_fill(pic, bg_photo)
        ov = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
        fill(ov, BG, transparency=100 - dim)
        ov.name = "Dim overlay"
    slide._title_text = title
    slide.notes_slide.notes_text_frame.text = notes
    return slide


def finish(slide):
    set_title(slide, slide._title_text)


def crop_to_fill(pic, path):
    from PIL import Image

    w, h = Image.open(path).size
    target = prs.slide_width / prs.slide_height
    ratio = w / h
    if ratio > target:
        extra = 1 - target / ratio
        pic.crop_left = pic.crop_right = extra / 2
    else:
        extra = 1 - ratio / target
        pic.crop_top = pic.crop_bottom = extra / 2


def fill(shape, color, transparency=0, line=None):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    if transparency:
        sf = shape.fill._xPr.find(qn("a:solidFill"))
        clr = sf[0]
        a = etree.SubElement(clr, qn("a:alpha"))
        a.set("val", str(int((100 - transparency) * 1000)))
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(1.25)
    shape.shadow.inherit = False


def text(slide, x, y, w, h, runs, size=20, color=WHITE, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=SANS, line_spacing=None, margin=0.05, name=None):
    """runs: str, or list of paragraphs; a paragraph is str or list of (text, opts)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("left", "right", "top", "bottom"):
        setattr(tf, f"margin_{side}", Inches(margin))
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if line_spacing:
            p.line_spacing = line_spacing
        segs = para if isinstance(para, list) else [(para, {})]
        for seg, opts in segs:
            r = p.add_run()
            r.text = seg
            f = r.font
            f.name = opts.get("font", font)
            f.size = Pt(opts.get("size", size))
            f.bold = opts.get("bold", bold)
            f.italic = opts.get("italic", False)
            f.color.rgb = opts.get("color", color)
    return tb


def box(slide, x, y, w, h, color=CARD, radius=0.08, line=None, transparency=0, name=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.adjustments[0] = radius
    fill(shp, color, transparency, line)
    if name:
        shp.name = name
    return shp


def arrow(slide, x1, y1, x2, y2, color=MUTED, both=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(2.25)
    ln = c.line._get_or_add_ln()
    tail = etree.SubElement(ln, qn("a:tailEnd"))
    tail.set("type", "triangle")
    if both:
        head = etree.SubElement(ln, qn("a:headEnd"))
        head.set("type", "triangle")
    return c


def code_block(slide, x, y, w, lines, highlight, caption, size=15, ls=16.5):
    """Draw a code panel; highlight = set of 0-based line indexes."""
    lh = ls / 72
    pad = 0.08
    h = len(lines) * lh + 2 * pad
    box(slide, x, y, w, h, CODEBG, radius=0.03, line=LINE, name="Code panel")
    for i in highlight:
        hl = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.04), Inches(y + pad + i * lh),
                                    Inches(w - 0.08), Inches(lh))
        fill(hl, AMBER, transparency=74)
        hl.name = "Highlight"
    paras = []
    for i, ln in enumerate(lines):
        c = AMBER if i in highlight else (MUTED if ln.strip() in ("...", "…") else RGBColor(0xE6, 0xED, 0xF3))
        paras.append([(ln if ln else " ", {"color": c, "bold": i in highlight})])
    text(slide, x + 0.15, y + pad, w - 0.3, len(lines) * lh, paras, size=size, font=MONO,
         line_spacing=Pt(ls), margin=0, name="Code")
    text(slide, x, y + h + 0.02, w, 0.3, caption, size=12, color=MUTED, name="Caption")
    return y + h + 0.36


# ---------------------------------------------------------------- narration
N = {}
N["intro"] = ("Hi, I'm Weibing Wang, and this is ReproScout. It makes an AI agent's claim that it "
              "reproduced a paper's result something you can check.")
N["pitch"] = ("More and more people ask AI agents to rerun a paper's code and check its results. But an "
              "agent usually hands back one line: \"Reproduced. The answer is 0.83.\" In our runs, agents "
              "quietly changed the author's code, cited the wrong statistic, and still got marked correct. "
              "ReproScout makes those claims checkable: every answer links to the exact output behind it, "
              "and the report shows whether the author's code was changed.")
N["tech"] = ("Each project runs in an offline Docker sandbox, from an image pinned by its digest. The agent "
             "is built on Inspect AI, using GPT-5.4 mini through MIT's Parley gateway. The controller hashes "
             "the author's files before and after every run, and every model call has a hard budget. People "
             "review results in a React web app, or open a portable report offline.")
N["code1"] = ("Three pieces of code do most of the work. First, the agent can't run code it wrote itself. If the "
              "file it names isn't in the inventory, or its hash no longer matches, execution is refused.")
N["code2"] = ("Second, every answer must cite output from a successful run of the author's script. "
              "Otherwise, the submission is refused.")
N["code3"] = ("Third, the source audit. When the sandbox shuts down, it re-hashes every input file and records "
              "which ones changed, so any change to the author's code shows up in the report.")
N["demo1"] = ("Here's a real run on a scikit-learn regression example. Asked for the test mean squared error, "
              "the agent answers 2548.07 and cites line 3 of the output. One click opens that exact line, saved "
              "by the controller, so the agent can't edit it. The source audit shows all four input files "
              "unchanged, and the whole report exports as a folder that opens offline.")
N["demo2"] = ("Now a run that gets stuck: the script needs a data file that isn't in the release. ReproScout "
              "keeps the partial output, points to the exact error line, and suggests the next step: supply "
              "the data and rerun the original code. On a fresh install inside MIT's network, this whole path "
              "passed all 41 end-to-end checks, including the blocked run.")
N["results"] = ("Across 368 runs on twenty published research projects from the CORE-Bench benchmark, every "
                "run kept its evidence: 4,448 files, each hash-checked. In the strictest runs, ReproScout refused "
                "four answers it couldn't trace. Then two participants tried the guided review mode. The automatic "
                "scorer had marked two of the cases correct. But one answer came from code the AI had quietly "
                "changed, and the other cited a regression coefficient as a median. The scorer alone would have "
                "passed both. With ReproScout, both participants caught both.")
N["close"] = ("So here's what ReproScout delivers. Every answer opens the exact output behind it. Every change to "
              "the author's code is flagged. And every failure keeps its evidence. That's why participants caught "
              "problems the automatic scorer missed. Today it needs a prepared project, and it's open source: "
              "browse real reports on our website, or run it yourself. Thanks for watching.")

drop_template_slides()

# 1 ---------------------------------------------------------------- title


def title_background(slide, code_lines=True):
    """Navy gradient with a faint grid and (optionally) abstract code lines, all drawn with shapes."""
    sw, sh = prs.slide_width, prs.slide_height
    g = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, sw, sh)
    g.name = "Gradient"
    g.fill.gradient()
    g.fill.gradient_angle = 45
    stops = g.fill.gradient_stops
    stops[0].position, stops[0].color.rgb = 0.0, RGBColor(0x0B, 0x13, 0x22)
    stops[1].position, stops[1].color.rgb = 1.0, RGBColor(0x17, 0x2F, 0x4A)
    g.line.fill.background()
    g.shadow.inherit = False
    step = Inches(0.5)
    grid = RGBColor(0x1F, 0x36, 0x50)
    for i in range(1, int(sw / step) + 1):
        ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, i * step, 0, i * step, sh)
        ln.line.color.rgb = grid
        ln.line.width = Pt(0.5)
    for j in range(1, int(sh / step) + 1):
        ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, 0, j * step, sw, j * step)
        ln.line.color.rgb = grid
        ln.line.width = Pt(0.5)
    # abstract "code lines" at the left and right edges: (indent, length) in grid units
    # kept inside the outer 1.3 in on each side so they never touch the centred text
    if not code_lines:  # slide 10: grid only, so the wide strength lines stay clear
        return
    rows = [(0, 1.0), (1, 0.7), (1, 0.85), (2, 0.5), (1, 0.75), (0, 0.4), (0, 0.9), (1, 0.6)]
    for side, x0 in (("L", 0.3), ("R", 8.45)):
        for k, (ind, length) in enumerate(rows if side == "L" else rows[::-1]):
            y = 1.5 + k * 0.42
            col = TEAL if (k % 3 == 1) else RGBColor(0x3A, 0x5A, 0x7C)
            box(slide, x0 + ind * 0.15, y, length, 0.07, col, radius=0.5,
                transparency=60 if col == TEAL else 45, name="Code line")

s = new_slide("ReproScout", N["intro"])
title_background(s)
text(s, 0.7, 1.75, 8.6, 1.5,
     [[("ReproScout", {"size": 54, "bold": True, "color": WHITE})],
      [("making AI reproduction claims checkable", {"size": 30, "color": TEAL})]],
     align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.7, 3.55, 8.6, 0.5, "Weibing Wang  ·  MIT 1.125  ·  Final", size=22, color=MUTED,
     align=PP_ALIGN.CENTER)
text(s, 0.7, 4.55, 8.6, 0.4, "Video – Deliverable #3 (final cut)", size=14, color=MUTED,
     align=PP_ALIGN.CENTER)
# no title bar on slide 1: the large centred "ReproScout" is the title

# 2 ---------------------------------------------------------------- pitch
s = new_slide("The problem", N["pitch"])
text(s, 0.5, 1.28, 9.0, 0.5,
     [[("Agent: ", {"color": MUTED}), ("“Reproduced. The answer is 0.83.”", {"italic": True})]],
     size=22)
text(s, 0.5, 1.78, 9.0, 0.4, "What actually happened in our runs:", size=18, color=MUTED)
cards = [("✗", "Changed the author’s code", "then reported a number from the modified run", CORAL),
         ("✗", "Cited the wrong statistic", "a regression coefficient given as a group median", CORAL),
         ("!", "Marked correct anyway", "the automatic scorer passed both", AMBER)]
cw, gap, cx, cy = 2.85, 0.225, 0.5, 2.25
for i, (sym, head, sub, col) in enumerate(cards):
    x = cx + i * (cw + gap)
    box(s, x, cy, cw, 1.75, CARD, name=f"Problem card {i+1}")
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.2), Inches(cy + 0.2), Inches(0.5), Inches(0.5))
    fill(circ, col)
    circ.text_frame.text = sym
    p = circ.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.runs[0].font.size = Pt(20)
    p.runs[0].font.bold = True
    p.runs[0].font.name = SANS
    p.runs[0].font.color.rgb = BG
    circ.text_frame.margin_left = circ.text_frame.margin_right = 0
    text(s, x + 0.8, cy + 0.17, cw - 0.9, 0.6, head, size=19, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.2, cy + 0.85, cw - 0.4, 0.85, sub, size=16, color=MUTED)
box(s, 0.5, 4.25, 9.0, 0.85, CARD2, line=TEAL, name="Value proposition")
text(s, 0.7, 4.25, 8.6, 0.85,
     [[("ReproScout: ", {"bold": True, "color": TEAL}),
       ("every answer links to the exact output behind it, and the report shows whether the author’s code "
        "was changed.", {})]], size=19, anchor=MSO_ANCHOR.MIDDLE)
finish(s)

# 3 ---------------------------------------------------------------- technology
s = new_slide("How it’s built", N["tech"])


def node(x, y, w, h, head, sub, col=CARD, line=None):
    box(s, x, y, w, h, col, line=line, name=head)
    text(s, x + 0.1, y + 0.08, w - 0.2, h - 0.16,
         [[(head, {"size": 18, "bold": True})], [(sub, {"size": 14, "color": MUTED})]],
         anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)


r1, r2, nh = 1.35, 3.2, 1.2
node(0.4, r1, 2.4, nh, "Prepared project", "author code, data, questions, pinned image")
node(3.35, r1, 2.75, nh, "Offline Docker sandbox", "no network · pinned image", line=TEAL)
node(6.85, r1, 2.75, nh, "Inspect AI agent", "GPT-5.4 mini via MIT Parley · per-call budget")
node(0.4, r2, 3.0, nh, "Controller", "evidence snapshots + SHA-256 audit of author files", line=TEAL)
node(3.85, r2, 2.4, nh, "Scorer / review", "automatic score + attributed review")
node(6.7, r2, 2.9, nh, "React web app", "+ portable offline report")
arrow(s, 2.8, r1 + nh / 2, 3.35, r1 + nh / 2)
arrow(s, 6.1, r1 + nh / 2, 6.85, r1 + nh / 2, both=True)
text(s, 6.1, r1 + nh / 2 - 0.42, 0.75, 0.3, "tools", size=12, color=MUTED, align=PP_ALIGN.CENTER)
arrow(s, 4.72, r1 + nh, 1.9, r2)
text(s, 4.85, 2.62, 2.2, 0.3, "outputs, hashes", size=12, color=MUTED)
arrow(s, 3.4, r2 + nh / 2, 3.85, r2 + nh / 2)
arrow(s, 6.25, r2 + nh / 2, 6.7, r2 + nh / 2)
text(s, 0.4, 4.6, 9.2, 0.4,
     [[("CI: ", {"bold": True, "color": TEAL}),
       ("GitHub Actions runs pytest, ruff and the frontend check on every change", {"color": MUTED})]],
     size=16, align=PP_ALIGN.CENTER)
finish(s)

# 4 ---------------------------------------------------------------- code 1
s = new_slide("Code · Only hash-verified author files run", N["code1"])
y = code_block(s, 0.4, 1.3, 9.2, [
    'def author_command(path: str, mode: str, inventory: dict) -> str:',
    '    path = valid_path(path)',
    '    if path not in inventory or not path.startswith("/code/"):',
    '        raise ValueError(',
    '            "Only inventoried original author files can execute")',
], {2, 3, 4}, "src/reproscout/controlled.py:54-57  ·  the agent names a file; it cannot supply code or arguments")
code_block(s, 0.4, y, 9.2, [
    'async def verify(self):',
    '    result = await sandbox().exec(',
    '        ["sha256sum", *self.inventory], timeout=30)',
    '    ...',
    '    if result.returncode or any(',
    '            actual.get(p) != h for p, h in self.inventory.items()):',
    '        raise ValueError(',
    '            "Original input changed or missing; execution refused")',
], {4, 5, 6, 7}, "src/reproscout/controlled.py:143-151  ·  runs before every execution (execute_author, :196-197)")
finish(s)

# 5 ---------------------------------------------------------------- code 2
s = new_slide("Code · Answers must cite a successful run", N["code2"])
y = code_block(s, 0.4, 1.3, 9.2, [
    'success = result.startswith("Exit code: 0\\n")',
    'for key in set(self.artifacts) - old:',
    '    self.artifacts[key].update(',
    '        execution_id=execution_id, verified_execution=success',
    '    )',
], {0, 3}, "src/reproscout/controlled.py:228-232  ·  an output is verified only if the author’s script exited 0")
code_block(s, 0.4, y, 9.2, [
    'def validate_provenance(answers: dict, artifacts: dict) -> None:',
    '    for qid, answer in answers.items():',
    '        if answer["value"] is not None and not all(',
    '            artifacts[ref["artifact"]].get("verified_execution")',
    '            for ref in answer["evidence"]',
    '        ):',
    '            raise ValueError(f"{qid}: non-null values must cite "',
    '                             "successful original execution outputs")',
], {2, 3, 6, 7}, "src/reproscout/controlled.py:104-111 (lines wrapped)  ·  agent.py:255-268 logs the refusal and rejects the submission")
finish(s)

# 6 ---------------------------------------------------------------- code 3
s = new_slide("Code · The source audit", N["code3"])
y = code_block(s, 0.4, 1.3, 9.2, [
    'expected = {"/" + item["path"]: item["sha256"]',
    '            for item in manifest["input_inventory"]}',
    'result = await sandbox().exec(["sha256sum", *expected], timeout=30)',
    '...',
    'changed = [path for path, sha in expected.items()',
    '           if actual.get(path) != sha]',
    'write_json(output / "source-audit.json", {',
    '    "checked_files": len(expected),',
    '    "unchanged": not changed and result.returncode == 0,',
    '    "changed_or_missing": changed,',
], {4, 5, 8, 9}, "src/reproscout/validation.py:82-95 (lines wrapped)  ·  source_audit() runs when the sandbox shuts down")
box(s, 0.4, y + 0.05, 9.2, 0.62, CARD2, line=TEAL, name="Audit result")
text(s, 0.6, y + 0.05, 8.8, 0.62,
     [[("Diabetes run → ", {"bold": True, "color": TEAL}),
       ('checked_files: 4, unchanged: true', {"font": MONO, "size": 17}), ("   (no file changed)", {"color": MUTED})]],
     size=18, anchor=MSO_ANCHOR.MIDDLE)
finish(s)

# 7 ---------------------------------------------------------------- demo 1
s = new_slide("Demo · A completed run", N["demo1"])
# Both images are crops of the screen captures of this same run (scripts/video/capture_demo.py).
shots = [(REPO / "deliverables/final-video/capture-stdout-line3.png",
          "Cited output: line 3 shows the mean squared error"),
         (REPO / "deliverables/final-video/capture-inspector-q2.png",
          "The same run in the web app’s evidence inspector")]

for i, (img, cap) in enumerate(shots):
    x, pw = ((0.4, 4.1), (4.7, 4.9))[i]
    w0, h0 = Image.open(img).size
    ph = pw * h0 / w0
    py = 1.4
    pic = s.shapes.add_picture(str(img), Inches(x), Inches(py), Inches(pw), Inches(ph))
    pic.line.color.rgb = LINE
    pic.line.width = Pt(1)
    text(s, x, py + ph + 0.06, pw, 0.5, cap, size=12, color=MUTED)
# facts under the small left crop
text(s, 0.4, 3.0, 4.1, 2.0,
     [[("Q: ", {"color": MUTED}), ("test mean squared error", {})],
      [("Answer: ", {"color": MUTED}), ("2548.07 → cites line 3", {"bold": True, "color": TEAL})],
      [("Source audit: ", {"color": MUTED}), ("4 files, unchanged", {})],
      [("Export: ", {"color": MUTED}), ("folder that opens offline", {})]], size=20, line_spacing=1.1)
finish(s)

# 8 ---------------------------------------------------------------- demo 2
s = new_slide("Demo · A blocked run and guided review", N["demo2"])
box(s, 0.4, 1.4, 5.3, 3.4, CARD, name="Blocker card")
text(s, 0.6, 1.5, 4.9, 3.2,
     [[("blocker.json", {"font": MONO, "bold": True, "color": TEAL, "size": 22})],
      [("kind: ", {"color": MUTED}), ("offline_dependency", {"font": MONO, "size": 17})],
      [("evidence: ", {"color": MUTED}), ("stderr line 43 (URL error)", {})],
      [("kept: ", {"color": MUTED}), ("partial output, traceback", {})],
      [("next step: ", {"color": MUTED}), ("supply the data, rerun the original code", {"bold": True})]],
     size=21, line_spacing=1.15, anchor=MSO_ANCHOR.MIDDLE)
box(s, 5.95, 1.4, 3.65, 1.62, CARD2, line=TEAL, name="Acceptance card")
text(s, 6.05, 1.42, 3.45, 1.58,
     [[("41 / 41", {"size": 40, "bold": True, "color": TEAL})],
      [("end-to-end checks, fresh install, MIT network", {"size": 16, "color": MUTED})]],
     anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
box(s, 5.95, 3.18, 3.65, 1.62, CARD2, name="Guided card")
text(s, 6.05, 3.2, 3.45, 1.58,
     [[("Guided review mode", {"size": 21, "bold": True})],
      [("same checklist on every case · automatic score hidden", {"size": 16, "color": MUTED})]],
     anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER)
text(s, 0.4, 4.92, 9.2, 0.35, "Blocked project: synthetic acceptance fixture; the blocker is intentional.  41/41: one attempt on a Mac mini, not the documented Linux target.",
     size=11, color=MUTED)
finish(s)

# 9 ---------------------------------------------------------------- results
s = new_slide("Results", N["results"])
# 368, 4,448, 20: reports/run-index.json (368 records; split counts 309 official_test, 59 official_train;
# 20 distinct capsules, 15 test + 5 train); audits/aris/EXPERIMENT_AUDIT.md (4,448 artifact hashes match).
# 2 of 2: docs/independent-review-study.md "Web-guided results".
stats = [("368", "runs, each with a portable evidence report"),
         ("4,448", "evidence files, each hash-recorded and re-verified"),
         ("20", "published research capsules from the CORE-Bench benchmark"),
         ("2 of 2", "participants caught both traps the automatic scorer passed")]
cw, gap = 2.15, 0.2
for i, (big, sub) in enumerate(stats):
    x = 0.4 + i * (cw + gap)
    box(s, x, 1.4, cw, 3.0, CARD, name=f"Stat {i+1}")
    text(s, x + 0.05, 1.55, cw - 0.1, 1.0, big, size=46, bold=True, color=TEAL, align=PP_ALIGN.CENTER,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.08, 2.65, cw - 0.16, 1.6, sub, size=17, align=PP_ALIGN.CENTER)
text(s, 0.4, 4.62, 9.2, 0.35,
     "368, 4,448 and 20 cover all retained CORE-Bench experiment runs (15 test, 5 training capsules).  "
     "2 of 2: small study, scored by the author.",
     size=11, color=MUTED, align=PP_ALIGN.CENTER)
finish(s)

# 10 --------------------------------------------------------------- close
s = new_slide("What ReproScout delivers", N["close"])
title_background(s, code_lines=False)
for k, line in enumerate(["Every answer opens the exact output behind it",
                          "Every change to the author’s code is flagged",
                          "Every failure keeps its evidence"]):
    y = 1.45 + k * 0.72
    circ = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.9), Inches(y + 0.06), Inches(0.48), Inches(0.48))
    fill(circ, TEAL)
    circ.name = "Check"
    circ.text_frame.text = "✓"
    p = circ.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.runs[0].font.size = Pt(20)
    p.runs[0].font.bold = True
    p.runs[0].font.name = SANS
    p.runs[0].font.color.rgb = BG
    circ.text_frame.margin_left = circ.text_frame.margin_right = 0
    text(s, 1.6, y, 7.9, 0.6, line, size=28, bold=True, anchor=MSO_ANCHOR.MIDDLE, name="Strength")
text(s, 0.9, 3.72, 8.6, 0.4,
     [[("Limit: ", {"bold": True, "color": AMBER}),
       ("needs a prepared project (code, data, questions, environment).", {"color": MUTED})]],
     size=16, name="Limitation")
text(s, 0.4, 4.2, 9.2, 0.95,
     [[("https://wuhubing.github.io/reproscout/", {"size": 20, "bold": True, "color": TEAL})],
      [("https://github.com/Wuhubing/reproscout", {"size": 20, "bold": True, "color": TEAL})]],
     align=PP_ALIGN.CENTER)
finish(s)

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("saved", OUT, len(prs.slides))
