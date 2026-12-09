"""Rebuild the regional pitch on the official EfxINNOs template (4:3, Open Sans, blue 006699).

Usage: python pitch/build_efx_deck.py [out.pptx]
Needs python-pptx. Reads the template and images from pitch/assets/efx/. The images are cut from the
regional deck (pitch/efxinnos_pitch.pptx) and a screenshot of the viewer.
Team details are placeholders in square brackets until the team sends them.
"""
import copy
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
A = HERE / "assets" / "efx"
TEMPLATE = A / "EfxINNOs_Presentation_Template.pptx"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "efxinnos_pitch_template.pptx"

FONT = "Open Sans"
BLUE = RGBColor(0x00, 0x66, 0x99)     # template titles
RED = RGBColor(0xFF, 0x00, 0x00)      # template meeting line
INK = RGBColor(0x1F, 0x1F, 0x1F)
MUTED = RGBColor(0x59, 0x59, 0x59)
PANEL = RGBColor(0xEC, 0xF4, 0xF8)    # light tint of the template blue
TEAL = RGBColor(0x00, 0x99, 0x8F)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SECTOR = {  # Okabe-Ito-like sector colours used in the regional deck and the viewer
    "Ports": RGBColor(0x3D, 0x6F, 0xB6), "Shipyards": RGBColor(0x7E, 0x4C, 0xA3),
    "Tourism": RGBColor(0xE3, 0x8C, 0x34), "Fishing": RGBColor(0x3F, 0x91, 0x55),
    "Aquaculture": RGBColor(0x37, 0x96, 0x96),
}
STATUS = {"normal": RGBColor(0x2B, 0xB3, 0x8A), "watch": RGBColor(0xF2, 0xB1, 0x34),
          "alert": RGBColor(0xF0, 0x7B, 0x3F), "no data": RGBColor(0x6E, 0x83, 0x92)}
VERDICT = {"good": RGBColor(0xDC, 0xEB, 0xF7), "mid": RGBColor(0xFD, 0xF2, 0xCC), "bad": RGBColor(0xFB, 0xE0, 0xD3)}

TOP = 2.3      # content starts under the slide title
BOTTOM = 5.85  # the wave artwork starts below this


def _runs(p, runs, size, color, bold):
    for r in runs:
        text, o = (r, {}) if isinstance(r, str) else r
        run = p.add_run()
        run.text = text
        f = run.font
        f.name = FONT
        f.size = Pt(o.get("size", size))
        f.bold = o.get("bold", bold)
        f.italic = o.get("italic", False)
        f.color.rgb = o.get("color", color)


def tb(slide, x, y, w, h, paras, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP, space=4, name=None):
    """Text box; paras is a list of paragraphs, each a str or a list of str / (text, opts) runs."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        box.name = name
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        _runs(p, [para] if isinstance(para, (str, tuple)) else para, size, color, bold)
    return box


def card(slide, x, y, w, h, fill=PANEL, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    if name:
        s.name = name
    return s


def dot(slide, x, y, d, color):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def arrow(slide, x, y, w, h, color=BLUE):
    s = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def pic(slide, path, x, y, w=None, h=None, alt=""):
    p = slide.shapes.add_picture(str(path), Inches(x), Inches(y),
                                 Inches(w) if w else None, Inches(h) if h else None)
    if alt:
        p._element.nvPicPr.cNvPr.set("descr", alt)
    return p


def content_slide(prs, title, notes=""):
    """A slide on the template's OBJECT layout (logos, wave, footer), with its title placeholder."""
    s = prs.slides.add_slide(prs.slide_layouts[1])
    for ph in list(s.placeholders):
        if ph.placeholder_format.idx != 0:
            ph._element.getparent().remove(ph._element)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.3), Inches(1.5), Inches(9.4), Inches(0.7)
    tf = t.text_frame
    tf.clear()
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _runs(p, [title], 28, BLUE, True)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def set_runs(shape, texts):
    """Replace the text of a template shape's runs in order, keeping their formatting."""
    runs = [r for p in shape.text_frame.paragraphs for r in p.runs]
    for r, t in zip(runs, texts):
        r.text = t


def drop_slide(prs, index):
    sld = prs.slides._sldIdLst[index]
    prs.part.drop_rel(sld.rId)
    prs.slides._sldIdLst.remove(sld)


# ------------------------------------------------------------------------------------------ build
prs = Presentation(str(TEMPLATE))
s1, s2 = prs.slides[0], prs.slides[1]

# 1. Title (template slide 1)
shapes = {sh.shape_id: sh for sh in s1.shapes}
set_runs(shapes[95], ["Black Sea Health Viewer",
                      "EfxINNOs Regional Hackathon Romania, Challenge 04: Ecosystem Health"])
set_runs(shapes[96], ["[Team member names] · [Organisation]"])
set_runs(shapes[97], ["Constanța, Romania · 24 November 2026"])
s1.notes_slide.notes_text_frame.text = (
    "A map-first viewer that says, for each place and day on the Romanian coast, whether the water is normal, "
    "whether a change is natural or a likely pressure, how much to trust each number, and what to check next.")

# 2. Outline (template slide 2): keep its style, five items
body = next(sh for sh in s2.shapes if sh.shape_id == 102)
paras = body.text_frame.paragraphs
new_p = copy.deepcopy(paras[-1]._p)
paras[-1]._p.addnext(new_p)
set_runs(body, ["• Background", "• Objectives", "• Methodology", "• Prototype", "• Expected outcomes"])
for r in (r for p in body.text_frame.paragraphs for r in p.runs):
    r.font.size = Pt(24)

# 3. Background
s = content_slide(prs, "Background: five sectors share one coast", (
    "Ports, shipyards, tourism, fishing and aquaculture share the Romanian coast and the Danube Delta. "
    "We mapped how they interact; green arrows help, red arrows harm. These links are hypotheses to be checked "
    "with environmental data, which is what the viewer is for."))
pic(s, A / "interactions.png", 0.3, TOP, w=6.5, alt="Diagram of positive and negative interactions between "
    "ports, shipyards, tourism, fishing and aquaculture on the Romanian coast, with its legend")
tb(s, 7.0, TOP + 0.9, 2.65, 2.0, [
    [("When something changes in the sea, ", {}), ("is it nature or one of these sectors?", {"bold": True})],
    [("Interactions are preliminary hypotheses, to be tested with data.", {"color": MUTED, "size": 10})],
], size=12)

# 4. Objectives
s = content_slide(prs, "Objectives: four questions", (
    "For any place and day on the Romanian coast the viewer answers four questions, in plain words, "
    "for four kinds of users: the public, students, sector managers and researchers."))
qs = [("1", "Is the water normal?", "Compared with the usual range for this place and season."),
      ("2", "Natural change or pressure?", "A rule chain checks natural causes (season, Danube, upwelling, "
                                           "storms) before naming a sector."),
      ("3", "How much can we trust it?", "Every value shows its unit, its origin (measured, satellite or "
                                         "model) and its typical error."),
      ("4", "What should be checked next?", "Where and what to measure, ranked by cost and value.")]
for i, (n, q, d) in enumerate(qs):
    x, y = 0.5 + (i % 2) * 4.6, TOP + (i // 2) * 1.72
    card(s, x, y, 4.4, 1.55)
    dot(s, x + 0.2, y + 0.22, 0.5, BLUE)
    tb(s, x + 0.2, y + 0.22, 0.5, 0.5, [n], size=18, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + 0.9, y + 0.2, 3.3, 0.5, [q], size=15, color=BLUE, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + 0.9, y + 0.75, 3.3, 0.75, [d], size=11, color=INK)

# 5. Methodology 1: pressure map
s = content_slide(prs, "Methodology 1: where the five sectors meet", (
    "We mapped 330 features of the five sectors, each with a confidence. The map counts how many sectors "
    "meet in each 250 m cell, with no weights. In summer 76 cells have four sectors, along the resort coast; "
    "in winter only 2. No cell has all five. It shows where sectors overlap, not how much harm they do."))
pic(s, A.parent / "pressure_soft_map.png", 0.4, TOP + 0.05, w=6.0, alt="Soft-edged map of how many of the "
    "five sectors overlap in each 250 m cell, summer and winter, Romanian coast")
tb(s, 0.4, TOP + 2.9, 6.0, 0.6, [
    "Plain count of sectors per 250 m cell (0-5), no weights. Zone edges are approximate, so they fade "
    "over 1-3 km; tourism counts only from 1 June to 15 September."], size=10, color=MUTED)
stats = [("330", "features mapped, each marked official, mapped or assumed"),
         ("76 to 2", "cells with 4 sectors, summer to winter: tourism drives the summer overlap"),
         ("0", "cells with all 5 sectors: the mussel farms sit away from the ports")]
for i, (big, small) in enumerate(stats):
    y = TOP + i * 1.17
    tb(s, 6.75, y, 2.9, 0.5, [big], size=26, color=BLUE, bold=True)
    tb(s, 6.75, y + 0.5, 2.9, 0.6, [small], size=10, color=INK)

# 6. Methodology 2: data hub
s = content_slide(prs, "Methodology 2: one checked data hub", (
    "Five kinds of source feed one data hub. It puts them on the same units and grid, checks quality, "
    "gives every sensor and variable a trust flag, and caches everything, so the tool runs offline. "
    "From there come the indicators and the pressure zones, and the viewer shows both."))
sources = [("Offshore buoys", "EMODnet Physics"), ("Bottle samples", "EMODnet Chemistry, 1963-2021"),
           ("Satellite", "Copernicus Marine"), ("Models, reanalysis", "Copernicus Marine, GloFAS"),
           ("Sector layers", "EMODnet, OpenStreetMap, AIS")]
for i, (a, b) in enumerate(sources):
    y = TOP + i * 0.66
    card(s, 0.4, y, 2.6, 0.58)
    tb(s, 0.55, y + 0.06, 2.35, 0.5, [[(a, {"bold": True, "color": BLUE})], [(b, {"size": 9, "color": MUTED})]],
       size=11, space=0)
arrow(s, 3.1, TOP + 1.45, 0.45, 0.4)
hub = card(s, 3.65, TOP + 0.35, 2.4, 2.6, fill=BLUE)
tb(s, 3.85, TOP + 0.5, 2.0, 2.4, [
    [("Data hub", {"size": 15, "bold": True})],
    "Same units and grid",
    "Quality control",
    "A trust flag per sensor and variable",
    "Local cache: runs offline"], size=11, color=WHITE, space=6)
arrow(s, 6.15, TOP + 1.45, 0.45, 0.4)
for i, (a, b) in enumerate([("Indicators", "9 health cards, anomaly against the usual range"),
                            ("Pressure zones", "5 sectors, one buffer per activity, overlap count")]):
    y = TOP + 0.35 + i * 1.35
    card(s, 6.7, y, 2.9, 1.2)
    tb(s, 6.85, y + 0.12, 2.6, 1.0, [[(a, {"bold": True, "color": BLUE, "size": 12})], b], size=10, space=2)
tb(s, 0.4, TOP + 3.32, 9.2, 0.3, [[("Viewer: ", {"bold": True, "color": BLUE}),
                                   ("map, cards and charts for 4 user profiles.  ", {}),
                                   ("Every value is labelled measured, satellite or model.", {"color": MUTED})]],
   size=11)

# 7. Methodology 3: how far apart are the sources
s = content_slide(prs, "Methodology 3: how far apart are the sources?", (
    "Before any indicator we check how far apart the sources are, on the same day at the same place. "
    "Left: sea temperature at buoy OB01 against the Copernicus model, every dot one day; typical gap under "
    "half a degree. Right: salinity at the same buoy scatters, because the buoy sensor is fouled. "
    "So each variable gets its own verdict and its own trusted source."))
tb(s, 0.4, TOP - 0.08, 9.2, 0.3, ["Same day, same place: buoy EUXRoOB01 against the Copernicus model, "
                                  "April 2024 to November 2026"], size=10, color=MUTED, align=PP_ALIGN.CENTER)
pic(s, A / "agree_temperature.png", 0.5, TOP + 0.25, w=4.35, alt="Scatter of model against buoy sea "
    "temperature, 823 days: R squared 0.996, bias -0.08 degrees C, RMSE 0.46 degrees C")
pic(s, A / "agree_salinity.png", 5.15, TOP + 0.25, w=4.35, alt="Scatter of model against buoy salinity, "
    "819 days: R squared 0.17, bias +0.81 PSU, RMSE 1.95 PSU; the buoy sensor is fouled")
tb(s, 0.4, TOP + 2.92, 9.2, 0.25, [[("Each variable gets its own verdict", {"bold": True})]], size=10)
chips = [("Temperature: reliable", "good"), ("Oxygen: seasons only", "mid"),
         ("Salinity: model, about 1 PSU", "bad"), ("Chlorophyll: buoy too high", "bad"),
         ("Nutrients: model not usable", "bad")]
for i, (txt, k) in enumerate(chips):
    x = 0.4 + i * 1.86
    card(s, x, TOP + 3.18, 1.76, 0.42, fill=VERDICT[k])
    tb(s, x + 0.05, TOP + 3.18, 1.66, 0.42, [txt], size=8, bold=True, align=PP_ALIGN.CENTER,
       anchor=MSO_ANCHOR.MIDDLE)

# 8. Methodology 4: record length
s = content_slide(prs, "Methodology 4: why record length matters", (
    "Each dot is one year of satellite sea temperature at buoy EUXRo03. Over 44 years the trend is +0.56 "
    "degrees per decade, and its likely range stays well above zero: real warming. Ten-year windows give "
    "+0.49 or +1.07 depending on which decade you pick. So the viewer shows a trend only with 8 or more "
    "years, and calls it a climate trend from 20 years (thresholds OURS)."))
pic(s, A / "trend_44_vs_10.png", 0.4, TOP, h=3.4, alt="Yearly average satellite sea temperature at buoy "
    "EUXRo03, 1982-2025, with trend lines for 1982-2025, 2014-2023 and 2016-2025")
trends = [("1982-2025 · 44 years", "+0.56 °C per decade", "likely +0.46 to +0.66: real warming", BLUE),
          ("2014-2023 · 10 years", "+0.49 °C per decade", "likely -0.46 to +1.44: could be zero",
           RGBColor(0xA0, 0x52, 0x2D)),
          ("2016-2025 · 10 years", "+1.07 °C per decade", "likely +0.05 to +2.09: very wide",
           RGBColor(0x9B, 0x4F, 0x96))]
for i, (a, b, c, col) in enumerate(trends):
    y = TOP + i * 0.86
    card(s, 5.95, y, 3.65, 0.78)
    tb(s, 6.08, y + 0.06, 3.4, 0.7, [[(a, {"size": 9, "color": MUTED})], [(b, {"bold": True, "color": col,
                                                                              "size": 14})],
                                     [(c, {"size": 9})]], size=10, space=0)
tb(s, 5.95, TOP + 2.65, 3.65, 0.8, [[("So what: ", {"bold": True}),
                                     ("pick another decade, get another answer. The viewer shows a trend only "
                                      "with 8+ years (thresholds OURS).", {})]], size=10)

# 9. Prototype
s = content_slide(prs, "Prototype: the Black Sea Health Viewer", (
    "A working prototype built on free open data. It runs offline, in English and Romanian. "
    "Each of the four user profiles sees the same data at a different depth."))
pic(s, A / "viewer_overview.jpg", 0.4, TOP, w=5.6, alt="Screenshot of the viewer: map of sea surface "
    "temperature on the Romanian coast with the health cards for Constanța offshore")
tb(s, 0.4, TOP + 3.55, 5.6, 0.25, ["Overview at Constanța offshore: 9 health cards, each with its unit and "
                                   "origin"], size=9, color=MUTED)
users = [("Public", "Is the water fine today? One sentence and 9 status squares."),
         ("Student", "How the sea works: seasons, upwelling, the Danube."),
         ("Sector manager", "My sites, what overlaps them, what to check."),
         ("Researcher", "Sources, errors, model against observation, downloads.")]
for i, (a, b) in enumerate(users):
    y = TOP + i * 0.72
    card(s, 6.2, y, 3.4, 0.64)
    tb(s, 6.33, y + 0.06, 3.15, 0.56, [[(a, {"bold": True, "color": BLUE})], [(b, {"size": 9})]], size=11,
       space=0)
x = 6.2
for k in ("normal", "watch", "alert", "no data"):
    dot(s, x, TOP + 2.98, 0.14, STATUS[k])
    tb(s, x + 0.19, TOP + 2.93, 0.75, 0.25, [k], size=9)
    x += 0.86
tb(s, 6.2, TOP + 3.22, 3.4, 0.4, ["Status words, never colour alone. English and Romanian. Runs offline."],
   size=9, color=MUTED)

# 10. Expected outcomes: users and benefit
s = content_slide(prs, "Expected outcomes: one shared view", (
    "Each sector gets the signals that matter to it. Samples go where and when they matter, natural events "
    "stop raising false alarms, and NIMRD, agencies and the five sectors share one view."))
uses = [("Ports", "Dredging plumes, water clarity, new species from ballast water"),
        ("Shipyards", "Footprint of coastal works"),
        ("Tourism", "Bathing water, algal blooms, jellyfish"),
        ("Fishing", "Oxygen and heat on the fishing grounds"),
        ("Aquaculture", "Seabed oxygen and algal toxins at the farms")]
for i, (k, d) in enumerate(uses):
    y = TOP + i * 0.56
    dot(s, 0.5, y + 0.1, 0.3, SECTOR[k])
    tb(s, 0.95, y + 0.05, 4.4, 0.45, [[(k + "  ", {"bold": True, "color": SECTOR[k]}), (d, {})]], size=11)
card(s, 5.6, TOP, 4.0, 2.65, fill=BLUE)
tb(s, 5.8, TOP + 0.18, 3.6, 2.5, [
    [("Benefit", {"bold": True, "size": 15})],
    "Samples go where and when they matter.",
    "Natural events stop raising false alarms.",
    "One shared view for NIMRD, agencies and the five sectors."], size=12, color=WHITE, space=8)
tb(s, 0.5, TOP + 2.95, 9.1, 0.5, [[("Built on free open data ", {"bold": True, "color": BLUE}),
                                   ("(Copernicus Marine, EMODnet, OpenStreetMap, GloFAS), so the same method "
                                    "carries over to the other Black Sea coasts.", {})]], size=11)

# 11. Expected outcomes: roadmap and what to measure next
s = content_slide(prs, "From prototype to pilot", (
    "A 3-month pilot with NIMRD makes it operational. The tool also ranks what to measure next: most of it is "
    "cheap, such as bottle samples at existing buoy visits. Then the same method for Bulgaria and Ukraine."))
phases = [("Now", ["Working prototype", "Free open data", "Runs offline"]),
          ("Pilot, 3 months", ["Confirm thresholds with NIMRD", "Add monitoring data after 2021",
                               "Check the coastal buoys", "Host on a server"]),
          ("Scale", ["Bulgarian and Ukrainian coasts", "Same Copernicus and EMODnet data"])]
for i, (h, items) in enumerate(phases):
    x = 0.4 + i * 3.1
    card(s, x, TOP, 2.95, 1.6, fill=BLUE if i == 1 else PANEL)
    col = WHITE if i == 1 else INK
    tb(s, x + 0.15, TOP + 0.12, 2.65, 1.6, [[(h, {"bold": True, "size": 13,
                                                  "color": WHITE if i == 1 else BLUE})]] + items,
       size=10, color=col, space=3)
tb(s, 0.4, TOP + 1.9, 9.2, 0.3, [[("Measure next, ranked by the tool", {"bold": True, "color": BLUE})]], size=12)
needs = [("1", "Chlorophyll bottle samples at buoy visits", "low cost"),
         ("2", "A checked coastal oxygen sensor", "low cost"),
         ("3", "Nutrient samples after 2021 (NIMRD)", "medium"),
         ("4", "Seabed oxygen at the mussel farms, May-Sep", "high")]
for i, (n, a, c) in enumerate(needs):
    x, y = 0.4 + (i % 2) * 4.65, TOP + 2.3 + (i // 2) * 0.62
    card(s, x, y, 4.55, 0.52)
    tb(s, x + 0.15, y, 3.3, 0.52, [[(n + ".  ", {"bold": True, "color": BLUE}), (a, {})]], size=10,
       anchor=MSO_ANCHOR.MIDDLE)
    tb(s, x + 3.45, y, 1.0, 0.52, [c], size=9, color=MUTED, align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)

# 12. What we claim, and what we do not
s = content_slide(prs, "What we claim, and what we do not", (
    "The claim is narrow on purpose: for each place and day, is the water normal, is a change natural or a "
    "likely pressure, how much to trust each number, and what to check next. The limits on the right are "
    "shown in the tool as well."))
card(s, 0.4, TOP, 3.9, 3.45, fill=BLUE)
tb(s, 0.6, TOP + 0.18, 3.5, 3.2, [
    [("For each place and day on the Romanian coast:", {"bold": True})],
    "Is the water normal?", "Is a change natural or a likely pressure?", "How much to trust each number?",
    "What to check next, for five blue-economy sectors?"], size=13, color=WHITE, space=12)
limits = [("Nutrients: ", "Copernicus model nitrate and phosphate are unreliable, so nutrients come from "
                          "historical samples and climatology."),
          ("Seabed oxygen: ", "model only (no seabed sensor), so its confidence is low."),
          ("Coastal buoys: ", "EUXRoCB0x are not quality-controlled; station 15480 is on shore."),
          ("Assumed features: ", "some fishing and shipyard features are assumed and drawn dashed."),
          ("Overlap is not impact: ", "the pressure count shows where sectors meet, not how much harm.")]
tb(s, 4.6, TOP, 5.0, 0.3, [[("Limits we state openly", {"bold": True, "color": BLUE})]], size=13)
tb(s, 4.6, TOP + 0.4, 5.0, 3.05, [[(a, {"bold": True}), (b, {})] for a, b in limits], size=10, space=7)

# 13. Team (placeholders until the team sends its details)
s = content_slide(prs, "Team", "Names, background, skills and contact details, as requested for team formation.")
for i in range(2):
    x = 0.4 + i * 4.7
    card(s, x, TOP, 4.5, 2.6)
    tb(s, x + 0.2, TOP + 0.15, 4.1, 2.8, [
        [("[Full name]", {"bold": True, "color": BLUE, "size": 15})],
        [("[Role in the project]", {"color": MUTED})],
        [("Background: ", {"bold": True}), ("[studies, organisation, country]", {})],
        [("Key skills: ", {"bold": True}), ("[for example GIS, data analysis, web apps, marine science]", {})],
        [("Contact: ", {"bold": True}), ("[email], [phone]", {})]], size=11, space=8)
tb(s, 0.4, TOP + 2.85, 9.2, 0.4, [[("Thank you. ", {"bold": True, "color": BLUE}),
                                   ("Questions and ideas for the Final Hackathon in Varna are welcome.", {})]],
   size=12, align=PP_ALIGN.CENTER)

drop_slide(prs, 2)  # the template's empty "Title of the slide" example
prs.save(str(OUT))
print("wrote", OUT, len(prs.slides), "slides")
