"""
Generate SWOT_Johari_3_Students_Final.pptx
Based on demo: SWOT_Johari_Group_Presentation.pptx

Slide order (after user-requested swap):
  Slides 2-3: Yash Taneja (B328)       [was Student 3 -> now Student 1]
  Slides 4-5: Harshit Jain (B309)      [was Student 1 -> now Student 2]
  Slides 6-7: Shobhit Vasaniya (B229)  [was Student 2 -> now Student 3]
"""

import copy
import lxml.etree as etree
from pptx import Presentation
from pptx.shapes.shapetree import SlideShapes

# ── Namespace constants ────────────────────────────────────────────────────────
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"

DEMO_PATH   = r"C:\Users\ASUS\Downloads\SWOT_Johari_Group_Presentation.pptx"
OUTPUT_PATH = r"D:\Capstone Project\SWOT_Johari_3_Students_Final.pptx"

# ── Student content data (output order: Yash, Harshit, Shobhit) ──────────────
STUDENTS = [
    # ── 1st: Yash Taneja (B328) ───────────────────────────────────────────────
    {
        "swot_title":   "SWOT Analysis - Yash Taneja (B328)",
        "johari_title": "Johari Window - Yash Taneja (B328)",
        "swot": {
            "Strengths":     ["Problem-solving",
                              "Helpful & supportive",
                              "Independent",
                              "Good at execution"],
            "Weaknesses":    ["Procrastination",
                              "Overthinking",
                              "Communication difficulties",
                              "Time management"],
            "Opportunities": ["Technical skill development",
                              "Projects & competitions",
                              "Communication opportunities"],
            "Threats":       ["Procrastination affecting quality",
                              "Overthinking under pressure",
                              "Lack of consistency"],
        },
        "johari": {
            "OpenArena":    ("Open (Arena)",    ["Problem solver",
                                                 "Helpful & supportive",
                                                 "Independent",
                                                 "Humorous when comfortable"]),
            "HiddenFacade": ("Hidden (Facade)", ["Deep thinker",
                                                 "Caring & helpful",
                                                 "Reserved initially"]),
            "BlindSpot":    ("Blind Spot",      ["Tendency to overthink",
                                                 "Expression can be difficult"]),
            "UnknownArea":  ("Unknown Area",    ["Leadership potential",
                                                 "Ability in unfamiliar situations"]),
        },
        "swot_sz":   1600,
        "johari_sz": 1600,
    },
    # ── 2nd: Harshit Jain (B309) ──────────────────────────────────────────────
    {
        "swot_title":   "SWOT Analysis - Harshit Jain (B309)",
        "johari_title": "Johari Window - Harshit Jain (B309)",
        "swot": {
            "Strengths":     ["Empathetic and kind towards others",
                              "Good listener and observer",
                              "Loyal to close friends and family",
                              "Self-aware and willing to improve"],
            "Weaknesses":    ["Overthinking situations and past decisions",
                              "Fear of failure and making mistakes",
                              "Difficulty opening up to others",
                              "Relying too much on emotions"],
            "Opportunities": ["Improve communication and self-expression",
                              "Build confidence in social situations",
                              "Learn from mistakes and failures",
                              "Improve decision-making and emotional maturity"],
            "Threats":       ["Fear of judgment from others",
                              "Missing opportunities due to hesitation",
                              "Stress caused by overthinking",
                              "Self-doubt affecting personal growth"],
        },
        "johari": {
            "OpenArena":    ("Open (Arena)",    ["Quiet and reserved personality",
                                                 "Empathetic and kind nature",
                                                 "Prefers a small circle of close friends",
                                                 "More expressive around familiar people"]),
            "HiddenFacade": ("Hidden (Facade)", ["Overthinking and regretting past mistakes",
                                                 "Fear of failure and wrong decisions",
                                                 "Desire to become more confident"]),
            "BlindSpot":    ("Blind Spot",      ["Others may perceive me as less communicative",
                                                 "Silence may be misunderstood as disinterest",
                                                 "Body language may reveal hidden feelings"]),
            "UnknownArea":  ("Unknown Area",    ["Undiscovered leadership abilities",
                                                 "Potential to become a confident communicator",
                                                 "Hidden talents and strengths"]),
        },
        "swot_sz":   1400,
        "johari_sz": 1400,
    },
    # ── 3rd: Shobhit Vasaniya (B229) ──────────────────────────────────────────
    {
        "swot_title":   "SWOT Analysis - Shobhit Vasaniya (B229)",
        "johari_title": "Johari Window - Shobhit Vasaniya (B229)",
        "swot": {
            "Strengths":     ["Teamwork and collaboration",
                              "Problem-solving ability",
                              "Adaptability"],
            "Weaknesses":    ["Time management",
                              "Public speaking confidence",
                              "Procrastination"],
            "Opportunities": ["College projects and competitions",
                              "Technical competitions",
                              "Networking & communication"],
            "Threats":       ["High competition",
                              "Rapidly changing technology",
                              "Academic workload"],
        },
        "johari": {
            "OpenArena":    ("Open (Arena)",    ["Hardworking",
                                                 "Team-oriented",
                                                 "Willing to learn"]),
            "HiddenFacade": ("Hidden (Facade)", ["Pressure to perform well",
                                                 "Personal self-doubt"]),
            "BlindSpot":    ("Blind Spot",      ["May rush work near deadlines",
                                                 "May take on too much at once"]),
            "UnknownArea":  ("Unknown Area",    ["Leadership potential",
                                                 "Ability to handle new challenges"]),
        },
        "swot_sz":   1600,
        "johari_sz": 1600,
    },
]

SWOT_SECTIONS = ["Strengths", "Weaknesses", "Opportunities", "Threats"]
JOHARI_KEYS   = ["OpenArena", "HiddenFacade", "BlindSpot", "UnknownArea"]


# ── XML helpers ────────────────────────────────────────────────────────────────
def _esc(text):
    return (text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace('"', "&quot;"))


def make_bullet_para(text, sz=1600):
    xml = (
        f'<a:p xmlns:a="{NS_A}">'
        f'  <a:pPr marL="177800" indent="-177800">'
        f'    <a:spcAft><a:spcPts val="300"/></a:spcAft>'
        f'    <a:buSzPct val="100000"/>'
        f'    <a:buChar char="\u2022"/>'
        f'  </a:pPr>'
        f'  <a:r>'
        f'    <a:rPr lang="en-US" sz="{sz}" dirty="0">'
        f'      <a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
        f'    </a:rPr>'
        f'    <a:t>{_esc(text)}</a:t>'
        f'  </a:r>'
        f'  <a:endParaRPr lang="en-US" sz="{sz}" dirty="0"/>'
        f'</a:p>'
    )
    return etree.fromstring(xml)


def make_heading_para(text, sz=2200):
    xml = (
        f'<a:p xmlns:a="{NS_A}">'
        f'  <a:pPr marL="0" indent="0"><a:buNone/></a:pPr>'
        f'  <a:r>'
        f'    <a:rPr lang="en-US" sz="{sz}" b="1" dirty="0">'
        f'      <a:solidFill><a:schemeClr val="bg1"/></a:solidFill>'
        f'    </a:rPr>'
        f'    <a:t>{_esc(text)}</a:t>'
        f'  </a:r>'
        f'  <a:endParaRPr lang="en-US" sz="{sz}" dirty="0"/>'
        f'</a:p>'
    )
    return etree.fromstring(xml)


def make_title_para(text, sz=2800):
    xml = (
        f'<a:p xmlns:a="{NS_A}">'
        f'  <a:pPr marL="0" indent="0" algn="l"><a:buNone/></a:pPr>'
        f'  <a:r>'
        f'    <a:rPr lang="en-US" sz="{sz}" b="1" dirty="0">'
        f'      <a:solidFill><a:schemeClr val="tx2"/></a:solidFill>'
        f'    </a:rPr>'
        f'    <a:t>{_esc(text)}</a:t>'
        f'  </a:r>'
        f'  <a:endParaRPr lang="en-US" sz="{sz}" dirty="0"/>'
        f'</a:p>'
    )
    return etree.fromstring(xml)


def set_txbody(txBody, new_paras):
    tag_p = f'{{{NS_A}}}p'
    for old in txBody.findall(tag_p):
        txBody.remove(old)
    for p in new_paras:
        txBody.append(p)


# ── Get shape tree directly from element (avoids cached proxy) ────────────────
def get_spTree(slide):
    cSld   = slide._element.find(f'{{{NS_P}}}cSld')
    spTree = cSld.find(f'{{{NS_P}}}spTree')
    return spTree


def iter_shapes(slide):
    """Iterate over shapes via live element without caching."""
    spTree = get_spTree(slide)
    return SlideShapes(spTree, slide)


def find_shape(slide, name):
    for s in iter_shapes(slide):
        if s.name == name:
            return s
    return None


def get_txBody(shape):
    """Get txBody from a shape element regardless of type."""
    txBody = shape._element.find(f'{{{NS_P}}}txBody')
    if txBody is None:
        try:
            txBody = shape._element.txBody
        except AttributeError:
            pass
    return txBody


# ── Populate functions ────────────────────────────────────────────────────────
def populate_swot(slide, student):
    sz = student["swot_sz"]

    s = find_shape(slide, "Text 1")
    if s:
        set_txbody(get_txBody(s), [make_title_para(student["swot_title"])])

    for section in SWOT_SECTIONS:
        hs = find_shape(slide, f"Heading {section}")
        if hs:
            set_txbody(get_txBody(hs), [make_heading_para(section)])

        is_ = find_shape(slide, f"Items {section}")
        if is_:
            set_txbody(get_txBody(is_),
                       [make_bullet_para(item, sz)
                        for item in student["swot"][section]])


def populate_johari(slide, student):
    sz = student["johari_sz"]

    s = find_shape(slide, "Text 1")
    if s:
        set_txbody(get_txBody(s), [make_title_para(student["johari_title"])])

    for key in JOHARI_KEYS:
        heading_text, items = student["johari"][key]

        hs = find_shape(slide, f"Heading {key}")
        if hs:
            set_txbody(get_txBody(hs), [make_heading_para(heading_text)])

        is_ = find_shape(slide, f"Items {key}")
        if is_:
            set_txbody(get_txBody(is_),
                       [make_bullet_para(item, sz) for item in items])


# ── Delete a slide by 0-based index ──────────────────────────────────────────
def delete_slide(prs, idx):
    """Remove slide at given 0-based index from presentation."""
    sldIdLst = prs.slides._sldIdLst
    # sldIdLst children correspond to slides in order
    slide_ids = list(sldIdLst)
    slide_id  = slide_ids[idx]
    prs.part.drop_rel(slide_id.rId)
    sldIdLst.remove(slide_id)


# ── Clone a slide and append at end ──────────────────────────────────────────
def clone_slide(prs, source_idx):
    """
    Clones the slide at source_idx (0-based) and appends it at the end.
    Returns the new slide object via get_shapes_from_element.
    """
    src = prs.slides[source_idx]
    new_slide = prs.slides.add_slide(src.slide_layout)

    # Deep copy the source cSld and replace the new slide's cSld
    src_cSld  = copy.deepcopy(src._element.find(f'{{{NS_P}}}cSld'))
    new_cSld  = new_slide._element.find(f'{{{NS_P}}}cSld')
    new_slide._element.remove(new_cSld)
    new_slide._element.insert(0, src_cSld)

    return prs.slides[-1]


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    prs = Presentation(DEMO_PATH)

    print(f"Loaded demo: {len(prs.slides)} slides")

    # ── Step 1: Keep only slides 1, 2, 3 (title + SWOT template + Johari template)
    # Delete slides 4..13 (indices 3..12) from the end to avoid index shifting
    while len(prs.slides) > 3:
        delete_slide(prs, len(prs.slides) - 1)

    print(f"After trim to 3: {len(prs.slides)} slides")

    # ── Step 2: Update slide 1 (title) ───────────────────────────────────────
    slide1 = prs.slides[0]
    s = find_shape(slide1, "Presenters")
    if s:
        presenters = (
            "Harshit Jain (B309)   |   "
            "Shobhit Vasaniya (B229)   |   "
            "Yash Taneja (B328)"
        )
        xml = (
            f'<a:p xmlns:a="{NS_A}">'
            f'  <a:pPr marL="0" indent="0"><a:buNone/></a:pPr>'
            f'  <a:r>'
            f'    <a:rPr lang="en-US" sz="1400" dirty="0">'
            f'      <a:solidFill><a:schemeClr val="bg2"/></a:solidFill>'
            f'    </a:rPr>'
            f'    <a:t>{_esc(presenters)}</a:t>'
            f'  </a:r>'
            f'  <a:endParaRPr lang="en-US" sz="1400" dirty="0"/>'
            f'</a:p>'
        )
        set_txbody(get_txBody(s), [etree.fromstring(xml)])

    # ── Step 3: Populate STUDENT 1 — Yash on slides 2 & 3 (idx 1, 2) ─────────
    populate_swot(prs.slides[1],  STUDENTS[0])
    populate_johari(prs.slides[2], STUDENTS[0])

    print(f"After Yash population: {len(prs.slides)} slides")

    # ── Step 4: Clone slides 2 & 3 for STUDENT 2 — Harshit, then populate ────
    clone_slide(prs, 1)   # SWOT template → slide 4 (idx 3)
    clone_slide(prs, 2)   # Johari template → slide 5 (idx 4)
    populate_swot(prs.slides[3],  STUDENTS[1])
    populate_johari(prs.slides[4], STUDENTS[1])

    print(f"After Harshit population: {len(prs.slides)} slides")

    # ── Step 5: Clone slides 2 & 3 again for STUDENT 3 — Shobhit, then populate
    clone_slide(prs, 1)   # SWOT template → slide 6 (idx 5)
    clone_slide(prs, 2)   # Johari template → slide 7 (idx 6)
    populate_swot(prs.slides[5],  STUDENTS[2])
    populate_johari(prs.slides[6], STUDENTS[2])

    print(f"After Shobhit population: {len(prs.slides)} slides")

    # ── Step 6: Update slide number field text ────────────────────────────────
    for idx, slide in enumerate(prs.slides):
        s = find_shape(slide, "Slide Number Placeholder 0")
        if s:
            txBody = get_txBody(s)
            if txBody is not None:
                fld = txBody.find(f'.//{{{NS_A}}}fld')
                if fld is not None:
                    t = fld.find(f'{{{NS_A}}}t')
                    if t is not None:
                        t.text = str(idx + 1)

    # ── Verify & Save ─────────────────────────────────────────────────────────
    print(f"\nFinal: {len(prs.slides)} slides")
    for i, slide in enumerate(prs.slides):
        titles = [s.text_frame.text for s in iter_shapes(slide)
                  if s.has_text_frame and s.name == "Text 1"]
        print(f"  Slide {i+1}: {titles}")

    prs.save(OUTPUT_PATH)
    print(f"\nSaved: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
