"""Rebuild the regional pitch on the official EfxINNOs template (4:3, Open Sans, blue 006699).

Usage: python pitch/build_efx_deck.py [out.pptx]
Needs python-pptx. Reads the template and images from pitch/assets/efx/. The images are cut from the
regional deck (pitch/efxinnos_pitch.pptx) and a screenshot of the viewer.
Joseph's details are placeholders in square brackets until he sends them.
"""
import copy
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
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




def bullets(slide, x, y, w, h, items, size=13, color=INK, space=6):
    """Plain bullet list. items: (level, runs) pairs; level 0 is a blue dot, level 1 a muted dash."""
    box = tb(slide, x, y, w, h, [runs for _, runs in items], size=size, color=color, space=space)
    for p, (level, _) in zip(box.text_frame.paragraphs, items):
        pPr = p._p.get_or_add_pPr()
        ind = 0.22 if level == 0 else 0.2
        pPr.set("marL", str(Inches(ind + level * 0.25)))
        pPr.set("indent", str(-Inches(ind)))
        for tag in ("buClr", "buSzPct", "buFont", "buChar"):
            for el in pPr.findall(qn("a:" + tag)):
                pPr.remove(el)
        clr = pPr.makeelement(qn("a:buClr"), {})
        srgb = clr.makeelement(qn("a:srgbClr"), {"val": "006699" if level == 0 else "595959"})
        clr.append(srgb)
        font = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
        char = pPr.makeelement(qn("a:buChar"), {"char": "•" if level == 0 else "–"})
        for el in (clr, font, char):
            pPr.append(el)
        if level:
            for r in p.runs:
                r.font.size = Pt(size - 2)
                if r.font.color.rgb == INK:
                    r.font.color.rgb = MUTED
    return box


def head(slide, x, y, w, text, size=14):
    return tb(slide, x, y, w, 0.35, [[(text, {"bold": True, "color": BLUE})]], size=size)


# ------------------------------------------------------------------------------------------ build
prs = Presentation(str(TEMPLATE))
s1, s2 = prs.slides[0], prs.slides[1]
B = lambda t: (t, {"bold": True})                 # noqa: E731
BB = lambda t: (t, {"bold": True, "color": BLUE})  # noqa: E731

# 1. Title (template slide 1)
shapes = {sh.shape_id: sh for sh in s1.shapes}
set_runs(shapes[95], ["Black Sea Health Viewer",
                      "EfxINNOs Regional Hackathon Romania, Challenge 04: Ecosystem Health"])
set_runs(shapes[96], ["Andrei Șelăvîrtea (University of Bucharest), [Joseph's name and organisation]"])
set_runs(shapes[97], ["Constanța, Romania · 24 November 2026"])
s1.notes_slide.notes_text_frame.text = (
    "A map-first viewer that says, for each place and day on the Romanian coast, whether the water is normal, "
    "whether a change is natural or a likely pressure, how much to trust each number, and what to check next.")

# 2. Outline (template slide 2): keep its style, five items
body = next(sh for sh in s2.shapes if sh.shape_id == 102)
paras = body.text_frame.paragraphs
paras[-1]._p.addnext(copy.deepcopy(paras[-1]._p))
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
bullets(s, 7.0, TOP + 0.5, 2.7, 3.0, [
    (0, ["Five blue-economy sectors share the coast and the Danube Delta"]),
    (0, ["They help and harm each other"]),
    (0, [B("When the sea changes: nature, or one of these sectors?")]),
    (1, ["The links are hypotheses, to be tested with data"]),
], size=12, space=8)

# 4. Objectives
s = content_slide(prs, "Objectives", (
    "For any place and day on the Romanian coast the viewer answers four questions, in plain words, "
    "for four kinds of users: the public, students, sector managers and researchers."))
tb(s, 0.6, TOP, 8.8, 0.4, ["For each place and day on the Romanian coast, answer four questions:"], size=15)
bullets(s, 0.6, TOP + 0.55, 8.8, 3.0, [
    (0, [BB("Is the water normal?")]),
    (1, ["Compared with the usual range for this place and season"]),
    (0, [BB("Is a change natural or a likely pressure?")]),
    (1, ["Natural causes (season, Danube, upwelling, storms) are checked before naming a sector"]),
    (0, [BB("How much can we trust each number?")]),
    (1, ["Every value shows its unit, its origin (measured, satellite or model) and its typical error"]),
    (0, [BB("What should be checked next?")]),
    (1, ["Where and what to measure, ranked by cost and value"]),
], size=17, space=4)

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
cols = [("Sources", [("Offshore buoys", "EMODnet Physics"), ("Bottle samples", "EMODnet Chemistry, 1963-2021"),
                     ("Satellite", "Copernicus Marine"), ("Models", "Copernicus Marine, GloFAS"),
                     ("Sector layers", "EMODnet, OpenStreetMap, AIS")]),
        ("Data hub", [("Same units and grid", ""), ("Quality control", ""),
                      ("A trust flag", "per sensor and variable"), ("Local cache", "runs offline")]),
        ("Outputs", [("9 health cards", "anomaly against the usual range"),
                     ("Pressure zones", "5 sectors, overlap count"),
                     ("Viewer", "map, cards and charts, 4 user profiles")])]
for i, (h, items) in enumerate(cols):
    x = 0.45 + i * 3.15
    head(s, x, TOP, 2.7, h, size=16)
    rows = []
    for a, b in items:
        rows.append((0, [B(a)]))
        if b:
            rows.append((1, [b]))
    bullets(s, x, TOP + 0.45, 2.75, 3.0, rows, size=12, space=2)
    if i < 2:
        arrow(s, x + 2.8, TOP + 0.06, 0.28, 0.24)
tb(s, 0.45, TOP + 3.3, 9.1, 0.3, ["Every value in the viewer is labelled measured, satellite or model."],
   size=11, color=MUTED)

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
tb(s, 0.5, TOP + 2.92, 9.0, 0.3, [[B("Each variable gets its own verdict:")]], size=11)
bullets(s, 0.5, TOP + 3.2, 4.4, 0.5, [(0, ["Temperature: reliable"]), (0, ["Oxygen: seasons only"])],
        size=10, space=0)
bullets(s, 3.5, TOP + 3.2, 3.2, 0.5, [(0, ["Salinity: model, about 1 PSU"]), (0, ["Chlorophyll: buoy too high"])],
        size=10, space=0)
bullets(s, 6.6, TOP + 3.2, 3.0, 0.5, [(0, ["Nutrients: model not usable"])], size=10, space=0)

# 8. Methodology 4: record length
s = content_slide(prs, "Methodology 4: why record length matters", (
    "Each dot is one year of satellite sea temperature at buoy EUXRo03. Over 44 years the trend is +0.56 "
    "degrees per decade, and its likely range stays well above zero: real warming. Ten-year windows give "
    "+0.49 or +1.07 depending on which decade you pick. So the viewer shows a trend only with 8 or more "
    "years, and calls it a climate trend from 20 years (thresholds OURS)."))
pic(s, A / "trend_44_vs_10.png", 0.4, TOP, h=3.4, alt="Yearly average satellite sea temperature at buoy "
    "EUXRo03, 1982-2025, with trend lines for 1982-2025, 2014-2023 and 2016-2025")
BROWN, PLUM = RGBColor(0xA0, 0x52, 0x2D), RGBColor(0x9B, 0x4F, 0x96)
bullets(s, 6.0, TOP, 3.65, 3.4, [
    (0, [B("1982-2025, 44 years: "), ("+0.56 °C per decade", {"bold": True, "color": BLUE})]),
    (1, ["likely +0.46 to +0.66: real warming"]),
    (0, [B("2014-2023, 10 years: "), ("+0.49 °C per decade", {"bold": True, "color": BROWN})]),
    (1, ["likely -0.46 to +1.44: could be zero"]),
    (0, [B("2016-2025, 10 years: "), ("+1.07 °C per decade", {"bold": True, "color": PLUM})]),
    (1, ["likely +0.05 to +2.09: very wide"]),
    (0, [B("So: "), ("another decade gives another answer. The viewer shows a trend only with 8+ years "
                     "(thresholds OURS).", {})]),
], size=11, space=4)

# 9. Prototype
s = content_slide(prs, "Prototype: the Black Sea Health Viewer", (
    "A working prototype built on free open data. It runs offline, in English and Romanian. "
    "Each of the four user profiles sees the same data at a different depth."))
pic(s, A / "viewer_overview.jpg", 0.4, TOP, w=5.6, alt="Screenshot of the viewer: map of sea surface "
    "temperature on the Romanian coast with the health cards for Constanța offshore")
tb(s, 0.4, TOP + 3.55, 5.6, 0.25, ["Overview at Constanța offshore: 9 health cards, each with its unit and "
                                   "origin"], size=9, color=MUTED)
head(s, 6.25, TOP, 3.4, "One tool, four users", size=13)
bullets(s, 6.25, TOP + 0.4, 3.4, 2.4, [
    (0, [B("Public: "), ("is the water fine today?", {})]),
    (0, [B("Student: "), ("how the sea works", {})]),
    (0, [B("Sector manager: "), ("my sites and what to check", {})]),
    (0, [B("Researcher: "), ("sources, errors, downloads", {})]),
    (0, ["English and Romanian, runs offline"]),
    (0, ["Status words (normal, watch, alert, no data), never colour alone"]),
], size=12, space=6)

# 10. Expected outcomes
s = content_slide(prs, "Expected outcomes", (
    "Each sector gets the signals that matter to it. Samples go where and when they matter, natural events "
    "stop raising false alarms, and NIMRD, agencies and the five sectors share one view."))
head(s, 0.5, TOP, 4.5, "What each sector gets")
bullets(s, 0.5, TOP + 0.42, 4.6, 3.0, [
    (0, [("Ports: ", {"bold": True, "color": SECTOR["Ports"]}), ("dredging plumes, water clarity, new species", {})]),
    (0, [("Shipyards: ", {"bold": True, "color": SECTOR["Shipyards"]}), ("footprint of coastal works", {})]),
    (0, [("Tourism: ", {"bold": True, "color": SECTOR["Tourism"]}), ("bathing water, blooms, jellyfish", {})]),
    (0, [("Fishing: ", {"bold": True, "color": SECTOR["Fishing"]}), ("oxygen and heat on fishing grounds", {})]),
    (0, [("Aquaculture: ", {"bold": True, "color": SECTOR["Aquaculture"]}),
         ("seabed oxygen and algal toxins at the farms", {})]),
], size=13, space=8)
head(s, 5.4, TOP, 4.2, "Benefit")
bullets(s, 5.4, TOP + 0.42, 4.2, 3.0, [
    (0, ["Samples go where and when they matter"]),
    (0, ["Natural events stop raising false alarms"]),
    (0, ["One shared view for NIMRD, agencies and the five sectors"]),
    (0, ["Free open data (Copernicus Marine, EMODnet, OpenStreetMap), so it scales to the whole Black Sea"]),
], size=13, space=8)

# 11. From prototype to pilot
s = content_slide(prs, "From prototype to pilot", (
    "A 3-month pilot with NIMRD makes it operational. The tool also ranks what to measure next: most of it is "
    "cheap, such as bottle samples at existing buoy visits. Then the same method scales up to the whole "
    "Black Sea, since the Copernicus and EMODnet data cover all of it."))
phases = [("Now", ["Working prototype", "Free open data", "Runs offline"]),
          ("Pilot, 3 months", ["Confirm thresholds with NIMRD", "Add monitoring data after 2021",
                               "Check the coastal buoys", "Host on a server"]),
          ("Scale up", ["The whole Black Sea", "Same Copernicus and EMODnet data",
                        "Partners from the five countries"])]
for i, (h, items) in enumerate(phases):
    x = 0.45 + i * 3.1
    head(s, x, TOP, 2.9, h)
    bullets(s, x, TOP + 0.4, 2.85, 1.4, [(0, [t]) for t in items], size=12, space=3)
    if i < 2:
        arrow(s, x + 2.6, TOP + 0.06, 0.3, 0.24)
head(s, 0.45, TOP + 1.85, 9.0, "Measure next, ranked by the tool")
bullets(s, 0.45, TOP + 2.25, 9.1, 1.3, [
    (0, [B("1. "), ("Chlorophyll bottle samples at buoy visits", {}), ("  (low cost)", {"color": MUTED})]),
    (0, [B("2. "), ("A checked coastal oxygen sensor", {}), ("  (low cost)", {"color": MUTED})]),
    (0, [B("3. "), ("Nutrient samples after 2021, with NIMRD", {}), ("  (medium)", {"color": MUTED})]),
    (0, [B("4. "), ("Seabed oxygen at the mussel farms, May to September", {}), ("  (high)", {"color": MUTED})]),
], size=12, space=3)

# 12. What we claim, and what we do not
s = content_slide(prs, "What we claim, and what we do not", (
    "The claim is narrow on purpose: for each place and day, is the water normal, is a change natural or a "
    "likely pressure, how much to trust each number, and what to check next. The limits on the right are "
    "shown in the tool as well."))
head(s, 0.45, TOP, 4.0, "What we claim")
bullets(s, 0.45, TOP + 0.42, 4.0, 3.0, [
    (0, ["For each place and day on the Romanian coast:"]),
    (1, ["Is the water normal?"]),
    (1, ["Is a change natural or a likely pressure?"]),
    (1, ["How much can we trust each number?"]),
    (1, ["What to check next, for five sectors?"]),
], size=13, space=5)
head(s, 4.8, TOP, 4.8, "Limits we state openly")
bullets(s, 4.8, TOP + 0.42, 4.8, 3.1, [
    (0, [B("Nutrients: "), ("model nitrate and phosphate are unreliable, so we use samples and climatology", {})]),
    (0, [B("Seabed oxygen: "), ("model only, so low confidence", {})]),
    (0, [B("Coastal buoys: "), ("EUXRoCB0x not quality-controlled; station 15480 is on shore", {})]),
    (0, [B("Assumed features: "), ("drawn dashed", {})]),
    (0, [B("Overlap is not impact: "), ("the count shows where sectors meet, not harm", {})]),
], size=12, space=6)

# 13. Team. Contact details stay out of git: they come from pitch/team_private.json (ignored), if present.
PRIVATE = json.loads((HERE / "team_private.json").read_text()) if (HERE / "team_private.json").exists() else {}
s = content_slide(prs, "Team", "Names, background, skills and contact details, as requested for team formation.")
head(s, 0.45, TOP, 4.4, "Andrei Șelăvîrtea", size=16)
bullets(s, 0.45, TOP + 0.42, 4.4, 3.2, [
    (0, [B("PhD student, "), ("Coastal Dynamics and Geomorphology, University of Bucharest, Faculty of Geography "
                             "(since 2026)", {})]),
    (0, [B("MSc, "), ("Climatology and Water Resources (2024-2026): wave dynamics in the western Black Sea", {})]),
    (0, [B("BSc, "), ("Meteorology and Hydrology (2021-2024)", {})]),
    (0, [B("Projects: "), ("Erasmus+ BIP CIVIS (Naxos 2025, Sion 2026), Copernicus Marine Essentials 2025, "
                          "TRACE Erasmus+ workshops 2026", {})]),
    (0, [B("Key skills: "), ("Python, GIS, remote sensing, Copernicus data processing, LiDAR scanning, "
                            "climate data visualisation", {})]),
    (0, [B("Contact: "), (PRIVATE.get("andrei_contact", "[email], [phone]"), {})]),
], size=12, space=5)
head(s, 5.15, TOP, 4.4, "[Joseph's full name]", size=16)
bullets(s, 5.15, TOP + 0.42, 4.4, 3.2, [
    (0, [B("Background: "), ("[studies, organisation, country]", {})]),
    (0, [B("Key skills: "), ("[...]", {})]),
    (0, [B("Contact: "), ("[email], [phone]", {})]),
], size=12, space=5)

drop_slide(prs, 2)  # the template's empty "Title of the slide" example
prs.save(str(OUT))
print("wrote", OUT, len(prs.slides), "slides")
