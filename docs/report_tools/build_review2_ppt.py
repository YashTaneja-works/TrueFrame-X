import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# Initialize Presentation with 10 x 7.5 inches (standard 4:3 format matching template)
prs = Presentation()
prs.slide_width = Inches(10.0)
prs.slide_height = Inches(7.5)
blank_layout = prs.slide_layouts[6]

# Color Palette Definitions
COLOR_BG = RGBColor(250, 249, 246)        # Off-white / Cream
COLOR_WHITE = RGBColor(255, 255, 255)
COLOR_PRIMARY = RGBColor(15, 23, 42)      # Deep Navy / Charcoal
COLOR_ACCENT = RGBColor(185, 28, 28)      # NMIMS Crimson / Deep Red
COLOR_BLUE = RGBColor(37, 99, 235)        # Tech Blue
COLOR_CARD_BG = RGBColor(255, 255, 255)
COLOR_BORDER = RGBColor(203, 213, 225)    # Light Slate
COLOR_BORDER_RED = RGBColor(185, 28, 28)
COLOR_TEXT_DARK = RGBColor(30, 41, 59)
COLOR_TEXT_MUTED = RGBColor(100, 116, 139)
COLOR_GREEN = RGBColor(16, 185, 129)
COLOR_AMBER = RGBColor(217, 119, 6)

def set_slide_background(slide, color=COLOR_BG):
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = color

def add_header(slide, title_text, slide_num=None):
    # Header Title
    tx_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(8.4), Inches(0.8))
    tf = tx_box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.name = 'Arial'
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY
    p.alignment = PP_ALIGN.LEFT
    
    # Bottom page number
    if slide_num is not None:
        num_box = slide.shapes.add_textbox(Inches(9.0), Inches(7.0), Inches(0.6), Inches(0.4))
        ntf = num_box.text_frame
        np = ntf.paragraphs[0]
        np.text = str(slide_num)
        np.font.name = 'Arial'
        np.font.size = Pt(11)
        np.font.color.rgb = COLOR_TEXT_MUTED
        np.alignment = PP_ALIGN.RIGHT

# Helper to style table cells
def style_table_header(row, titles, bg_color=COLOR_PRIMARY, text_color=COLOR_WHITE):
    for idx, cell in enumerate(row.cells):
        cell.text = titles[idx]
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in cell.text_frame.paragraphs:
            p.font.name = 'Arial'
            p.font.size = Pt(11)
            p.font.bold = True
            p.font.color.rgb = text_color
            p.alignment = PP_ALIGN.CENTER

def style_table_data(row, values, font_size=9.5, is_even=False):
    bg = RGBColor(248, 250, 252) if is_even else COLOR_WHITE
    for idx, cell in enumerate(row.cells):
        cell.text = str(values[idx])
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in cell.text_frame.paragraphs:
            p.font.name = 'Arial'
            p.font.size = Pt(font_size)
            p.font.color.rgb = COLOR_TEXT_DARK
            p.alignment = PP_ALIGN.LEFT if idx > 0 else PP_ALIGN.CENTER

# ==========================================
# SLIDE 1: TITLE SLIDE
# ==========================================
s1 = prs.slides.add_slide(blank_layout)
set_slide_background(s1, COLOR_BG)

# Title Box
t_box = s1.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(8.4), Inches(2.2))
tf1 = t_box.text_frame
tf1.word_wrap = True
p = tf1.paragraphs[0]
p.text = "A\nPresentation\non"
p.font.name = 'Arial'
p.font.size = Pt(18)
p.font.bold = True
p.alignment = PP_ALIGN.CENTER
p.font.color.rgb = COLOR_PRIMARY

p2 = tf1.add_paragraph()
p2.text = "“TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms”"
p2.font.name = 'Arial'
p2.font.size = Pt(22)
p2.font.bold = True
p2.font.color.rgb = COLOR_ACCENT
p2.alignment = PP_ALIGN.CENTER

# Authors Box
auth_box = s1.shapes.add_textbox(Inches(0.8), Inches(2.9), Inches(8.4), Inches(1.3))
atf = auth_box.text_frame
atf.word_wrap = True
ap = atf.paragraphs[0]
ap.text = "By"
ap.font.name = 'Arial'
ap.font.size = Pt(14)
ap.font.bold = True
ap.alignment = PP_ALIGN.CENTER

ap2 = atf.add_paragraph()
ap2.text = "Yash Taneja (70022300516) - B328\nPravesh Jain (70022300529) - B329\nHarshit Jain (70022300445) - B309"
ap2.font.name = 'Arial'
ap2.font.size = Pt(13)
ap2.font.bold = True
ap2.alignment = PP_ALIGN.CENTER
ap2.font.color.rgb = COLOR_PRIMARY

# Guide Box
g_box = s1.shapes.add_textbox(Inches(0.8), Inches(4.3), Inches(8.4), Inches(0.8))
gtf = g_box.text_frame
gp = gtf.paragraphs[0]
gp.text = "Under the Guidance of"
gp.font.name = 'Arial'
gp.font.size = Pt(14)
gp.font.bold = True
gp.alignment = PP_ALIGN.CENTER
gp2 = gtf.add_paragraph()
gp2.text = "Dr. Naziya Hussain"
gp2.font.name = 'Arial'
gp2.font.size = Pt(14)
gp2.font.bold = True
gp2.font.color.rgb = COLOR_ACCENT
gp2.alignment = PP_ALIGN.CENTER

# Insert NMIMS Logo
logo_path = 'extracted_img_0_2.png'
if os.path.exists(logo_path):
    s1.shapes.add_picture(logo_path, Inches(4.35), Inches(5.15), width=Inches(1.3))

# Footer details
foot_box = s1.shapes.add_textbox(Inches(0.8), Inches(6.45), Inches(8.4), Inches(0.8))
ftf = foot_box.text_frame
fp = ftf.paragraphs[0]
fp.text = "Department of Computer Engineering\nMPSTME, Shirpur Campus\n2026-27"
fp.font.name = 'Arial'
fp.font.size = Pt(13)
fp.font.bold = True
fp.alignment = PP_ALIGN.CENTER
fp.font.color.rgb = COLOR_PRIMARY

# ==========================================
# SLIDE 2: OUTLINE (REVIEW-II)
# ==========================================
s2 = prs.slides.add_slide(blank_layout)
set_slide_background(s2, COLOR_BG)
add_header(s2, "Outline (Review-II)", 2)

outline_items = [
    "Objective of Project",
    "Literature Survey (Findings, Gaps & Comprehensive Paper Matrix)",
    "Problem Statement & Limitations of Existing Solutions",
    "Design / System Architecture (Layered Model & Process Flow)",
    "Partial Implementation / Results (Mobile App, Backend & XAI)",
    "Project Development Timeline (Gantt Chart)",
    "References"
]

out_box = s2.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(8.0), Inches(4.8))
otf = out_box.text_frame
otf.word_wrap = True
for idx, item in enumerate(outline_items):
    p = otf.paragraphs[0] if idx == 0 else otf.add_paragraph()
    p.text = f"•  {item}"
    p.font.name = 'Arial'
    p.font.size = Pt(18)
    p.font.bold = True if idx in [3, 4, 5] else False
    p.font.color.rgb = COLOR_PRIMARY if idx not in [3, 4, 5] else COLOR_ACCENT
    p.space_before = Pt(16)

# ==========================================
# SLIDE 3: OBJECTIVE OF PROJECT
# ==========================================
s3 = prs.slides.add_slide(blank_layout)
set_slide_background(s3, COLOR_BG)
add_header(s3, "Objective of Project", 3)

# Red border frame card (matching example style)
card = s3.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.5), Inches(8.4), Inches(5.2))
card.fill.solid()
card.fill.fore_color.rgb = COLOR_WHITE
card.line.color.rgb = COLOR_ACCENT
card.line.width = Pt(2.5)

c_box = s3.shapes.add_textbox(Inches(1.1), Inches(1.7), Inches(7.8), Inches(4.8))
ctf = c_box.text_frame
ctf.word_wrap = True

objs = [
    "To develop TrueFrame-X, an explainable, multi-modal AI media authenticity verification system capable of detecting deepfakes in real-time.",
    "To integrate spatial, frequency, and audio modalities to identify visual blending seams, GAN upsampling artifacts, and synthetic voice cloning.",
    "To provide transparent Explainable AI (XAI) using Grad-CAM heatmaps, highlighting forged facial regions to establish forensic trust.",
    "To optimize deep learning models for on-device edge execution using TFLite, ensuring ultra-low latency (<50ms) on smartphones.",
    "To build an integrated end-to-end ecosystem comprising an Android monitoring client, a high-throughput FastAPI backend, and a research analytics dashboard."
]

for idx, obj in enumerate(objs):
    p = ctf.paragraphs[0] if idx == 0 else ctf.add_paragraph()
    p.text = f"•   {obj}"
    p.font.name = 'Arial'
    p.font.size = Pt(15.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(14)
    p.line_spacing = 1.15

# ==========================================
# SLIDE 4: LITERATURE SURVEY (FINDINGS & GAPS)
# ==========================================
s4 = prs.slides.add_slide(blank_layout)
set_slide_background(s4, COLOR_BG)
add_header(s4, "Literature Survey", 4)

# Top Box: Key Research Findings
f_card = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.3), Inches(8.4), Inches(2.6))
f_card.fill.solid()
f_card.fill.fore_color.rgb = COLOR_WHITE
f_card.line.color.rgb = COLOR_BORDER
f_card.line.width = Pt(1)

f_box = s4.shapes.add_textbox(Inches(1.0), Inches(1.4), Inches(8.0), Inches(2.4))
ftf = f_box.text_frame
ftf.word_wrap = True
fp = ftf.paragraphs[0]
fp.text = "Key Research Findings:"
fp.font.bold = True
fp.font.size = Pt(15)
fp.font.color.rgb = COLOR_PRIMARY

findings = [
    "Spatial CNNs & Vision Transformers achieve >95% accuracy on benchmark datasets by capturing local boundary anomalies.",
    "Frequency-domain representations (2D-FFT & DCT) expose periodic checkerboard artifacts caused by transposed convolutions in GANs.",
    "Audio deepfake detectors leveraging Mel-spectrograms effectively uncover phase and acoustic discontinuities in cloned speech.",
    "Explainability tools (Grad-CAM) transform black-box classifiers into transparent diagnostic tools for visual evidence."
]
for f in findings:
    p = ftf.add_paragraph()
    p.text = f"•  {f}"
    p.font.size = Pt(11.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(4)

# Bottom Box: Identified Research Gaps
g_card = s4.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(4.1), Inches(8.4), Inches(2.7))
g_card.fill.solid()
g_card.fill.fore_color.rgb = COLOR_WHITE
g_card.line.color.rgb = COLOR_ACCENT
g_card.line.width = Pt(1.5)

g_box = s4.shapes.add_textbox(Inches(1.0), Inches(4.2), Inches(8.0), Inches(2.5))
gtf = g_box.text_frame
gtf.word_wrap = True
gp = gtf.paragraphs[0]
gp.text = "Identified Research Gaps:"
gp.font.bold = True
gp.font.size = Pt(15)
gp.font.color.rgb = COLOR_ACCENT

gaps = [
    "Visual-Only Vulnerability: Existing tools ignore audio tracks, allowing voice-cloned & lip-synced fakes to bypass detection entirely.",
    "Lack of Explainable Evidence: Binary 'Real/Fake' classifications offer zero visual proof, rendering predictions legally inadmissible.",
    "Cloud-GPU Dependency: State-of-the-art models require heavy server clusters, introducing severe latency and privacy concerns.",
    "Social Media Fragility: Aggressive compression (WhatsApp, Telegram) easily removes delicate spatial cues in existing single-domain systems.",
    "Isolated Tooling: Absence of a unified ecosystem connecting mobile edge monitoring, backend verification, and forensic analytics."
]
for g in gaps:
    p = gtf.add_paragraph()
    p.text = f"•  {g}"
    p.font.size = Pt(11)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(3)

# ==========================================
# SLIDE 5: LITERATURE SURVEY MATRIX - PART 1
# ==========================================
s5 = prs.slides.add_slide(blank_layout)
set_slide_background(s5, COLOR_BG)
add_header(s5, "Literature Survey (Paper Matrix - Part 1)", 5)

t5_shape = s5.shapes.add_table(7, 8, Inches(0.5), Inches(1.3), Inches(9.0), Inches(5.6))
t5 = t5_shape.table
t5.columns[0].width = Inches(0.6)  # Ref
t5.columns[1].width = Inches(1.2)  # Author(s)
t5.columns[2].width = Inches(0.9)  # Year/Pub
t5.columns[3].width = Inches(1.3)  # Paper
t5.columns[4].width = Inches(1.1)  # Objective
t5.columns[5].width = Inches(1.1)  # Methodology
t5.columns[6].width = Inches(1.4)  # Findings & Contribution
t5.columns[7].width = Inches(1.4)  # Limitations

headers_s5 = ["Ref.", "Author(s)", "Year & Pub.", "Paper", "Objective", "Methodology", "Key Contribution", "Limitations"]
style_table_header(t5.rows[0], headers_s5)

data_s5 = [
    ["[1]", "Y. Li et al.", "2020\nCVPR", "Celeb-DF: DeepFake Forensics", "Challenging real-world benchmark", "Standardized forensic evaluation", "High visual quality dataset (5.6k videos)", "Visual only, no audio track"],
    ["[2]", "D. Coccomini et al.", "2022\nElsevier", "Combining EfficientNet & ViT", "Detect video face manipulation", "Hybrid CNN + Vision Transformer", "95.1% AUC on FF++ by fusing local/global cues", "Heavy compute; high inference latency"],
    ["[3]", "H. Khalid et al.", "2021\nNeurIPS", "FakeAVCeleb Multimodal Dataset", "Audio-visual forgery dataset", "Multimodal synchronization", "21k+ video-audio clips with cloned voices", "Evaluates multimodal, lacks mobile runtime"],
    ["[4]", "Q. Bammey et al.", "2023\nIEEE Access", "Explainable Deepfake Detection", "Visual interpretability in forensics", "Grad-CAM spatial localization", "Generates pixel heatmaps on forged regions", "Focuses on static images, not live streams"],
    ["[5]", "K. Patel et al.", "2024\nIEEE Access", "Edge-based Deepfake Detection", "Smartphone deepfake inference", "Quantized INT8 EfficientNet", "Real-time edge execution with 4x speedup", "Single modality; lacks frequency analysis"],
    ["[6]", "J. Frank et al.", "2020\nICML", "Frequency Analysis for DeepFakes", "Expose generative artifacts", "2D Discrete Cosine Transform (DCT)", "Proves GANs leave spectral grid signatures", "Vulnerable to social media compression"]
]

for row_idx, rdata in enumerate(data_s5):
    style_table_data(t5.rows[row_idx+1], rdata, font_size=8.5, is_even=(row_idx%2==1))

# ==========================================
# SLIDE 6: LITERATURE SURVEY MATRIX - PART 2
# ==========================================
s6 = prs.slides.add_slide(blank_layout)
set_slide_background(s6, COLOR_BG)
add_header(s6, "Literature Survey (Paper Matrix - Part 2)", 6)

t6_shape = s6.shapes.add_table(7, 8, Inches(0.5), Inches(1.3), Inches(9.0), Inches(5.6))
t6 = t6_shape.table
t6.columns[0].width = Inches(0.6)
t6.columns[1].width = Inches(1.2)
t6.columns[2].width = Inches(0.9)
t6.columns[3].width = Inches(1.3)
t6.columns[4].width = Inches(1.1)
t6.columns[5].width = Inches(1.1)
t6.columns[6].width = Inches(1.4)
t6.columns[7].width = Inches(1.4)

style_table_header(t6.rows[0], headers_s5)

data_s6 = [
    ["[7]", "P. Zhou et al.", "2021\nCVPR", "Face X-Ray for Forgery Detection", "Generalizable boundary detection", "Boundary blending artifact mining", "Generalizes without knowing synthesis GAN", "Fails on completely synthetic diffusion faces"],
    ["[8]", "Y. Qian et al.", "2020\nECCV", "Thinking in Frequency (F3-Net)", "Multi-frequency forgery mining", "Dual-stream DCT Frequency Filter", "Captures low/high frequency discrepancies", "Requires complex dual-stream training"],
    ["[9]", "T. Mittal et al.", "2020\nWACV", "Emotions Don't Lie: AV Detection", "Cross-modal affect inconsistency", "Audio-visual emotion matching", "Exposes emotion mismatch between voice & face", "Fails on neutral expression video clips"],
    ["[10]", "S. Ilyas et al.", "2023\nSpringer", "AVoiD-DF Joint Audio-Visual", "Joint multimodal deepfake defense", "Late fusion of audio & face streams", "High resistance against voice-cloned fakes", "High latency; requires heavy server GPU"],
    ["[11]", "Y. Wang et al.", "2022\nACM MM", "M2TR: Multimodal Multi-scale", "Multi-scale transformer forgery", "Cross-scale patch attention", "Robust to varying manipulation resolutions", "Quadratic complexity; high GPU memory"],
    ["[12]", "L. Guarnera et al.", "2020\nIEEE T-IFS", "Analyzing Convolutional Traces", "Forensic attribution of GAN engines", "Expectation-Maximization (EM) traces", "Identifies specific GAN architectures used", "Cannot handle unseen modern diffusion models"]
]

for row_idx, rdata in enumerate(data_s6):
    style_table_data(t6.rows[row_idx+1], rdata, font_size=8.5, is_even=(row_idx%2==1))

# ==========================================
# SLIDE 7: PROBLEM STATEMENT & LIMITATIONS
# ==========================================
s7 = prs.slides.add_slide(blank_layout)
set_slide_background(s7, COLOR_BG)
add_header(s7, "Problem Statement: Limitations of Existing Solutions", 7)

# Summary intro text
intro_box = s7.shapes.add_textbox(Inches(0.8), Inches(1.2), Inches(8.4), Inches(0.7))
itf = intro_box.text_frame
itf.word_wrap = True
ip = itf.paragraphs[0]
ip.text = "Digital media manipulation is accelerating at unprecedented scale. Existing deepfake detection frameworks operate in silos, lack transparency, and fail in real-world mobile environments:"
ip.font.size = Pt(13)
ip.font.color.rgb = COLOR_TEXT_DARK

# 6 Styled Cards Grid (2 rows of 3 columns)
card_data = [
    ("1. Visual-Only Blindspot", "Detectors exclusively inspect faces, completely ignoring audio tracks. Dubbed or cloned audio bypasses visual filters easily.", COLOR_ACCENT),
    ("2. Black-Box Untrustworthiness", "Systems output opaque binary scores (Real/Fake) without visual evidence, rendering predictions useless for legal or forensic verification.", COLOR_PRIMARY),
    ("3. Cloud-GPU Bottleneck", "State-of-the-art models depend on server-side GPUs, incurring significant network latency and compromising personal video privacy.", COLOR_ACCENT),
    ("4. Social Media Compression", "Standard recompression algorithms (WhatsApp, Instagram) obliterate fine spatial boundaries and high-frequency textures.", COLOR_PRIMARY),
    ("5. Disconnected Ecosystem", "Lack of an integrated architecture combining continuous background monitoring on mobile with centralized administrative oversight.", COLOR_ACCENT),
    ("6. Poor Cross-Model Generalization", "Models overfit to specific training datasets (e.g. FF++) and drop drastically in accuracy when exposed to modern diffusion media.", COLOR_PRIMARY),
]

col_w = Inches(2.65)
row_h = Inches(2.2)
x_offsets = [Inches(0.8), Inches(3.65), Inches(6.55)]
y_offsets = [Inches(2.1), Inches(4.6)]

for idx, (title, desc, border_col) in enumerate(card_data):
    r = idx // 3
    c = idx % 3
    bx = x_offsets[c]
    by = y_offsets[r]
    
    cd = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, col_w, row_h)
    cd.fill.solid()
    cd.fill.fore_color.rgb = COLOR_WHITE
    cd.line.color.rgb = border_col
    cd.line.width = Pt(1.5)
    
    tb = s7.shapes.add_textbox(bx + Inches(0.12), by + Inches(0.12), col_w - Inches(0.24), row_h - Inches(0.24))
    tbf = tb.text_frame
    tbf.word_wrap = True
    tp = tbf.paragraphs[0]
    tp.text = title
    tp.font.name = 'Arial'
    tp.font.bold = True
    tp.font.size = Pt(12)
    tp.font.color.rgb = border_col
    
    tp2 = tbf.add_paragraph()
    tp2.text = desc
    tp2.font.name = 'Arial'
    tp2.font.size = Pt(10)
    tp2.font.color.rgb = COLOR_TEXT_DARK
    tp2.space_before = Pt(6)

# ==========================================
# SLIDE 8: PROPOSED SOLUTIONS (INNOVATIONS)
# ==========================================
s8 = prs.slides.add_slide(blank_layout)
set_slide_background(s8, COLOR_BG)
add_header(s8, "Proposed Solution: TrueFrame-X", 8)

# Left Column: Key Features & Innovations
l_box = s8.shapes.add_textbox(Inches(0.8), Inches(1.2), Inches(5.2), Inches(3.2))
ltf = l_box.text_frame
ltf.word_wrap = True
lp = ltf.paragraphs[0]
lp.text = "Comprehensive Multi-Modal Architecture:"
lp.font.bold = True
lp.font.size = Pt(14)
lp.font.color.rgb = COLOR_PRIMARY

features = [
    "✔ 3-Way Multi-Modal Inspection: Synchronized analysis across Spatial (EfficientNet-B4), Frequency (2D-FFT), and Audio (Mel-CNN) domains.",
    "✔ Real-Time Mobile Background Monitoring: Autonomous Android foreground service continuously checking active screen projection.",
    "✔ Explainable Visual Heatmaps: Grad-CAM gradient mapping highlights exact manipulated regions (eyes, mouth, facial boundary).",
    "✔ Lightweight Edge AI: Quantized INT8/TFLite models achieving sub-50ms frame inference on smartphones.",
    "✔ Forensic Command Center: Interactive web dashboard for detailed authenticity analytics and audit trails."
]
for f in features:
    p = ltf.add_paragraph()
    p.text = f
    p.font.size = Pt(11)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(5)

# Right Column: Key Innovations Card
r_card = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.2), Inches(1.2), Inches(3.0), Inches(3.2))
r_card.fill.solid()
r_card.fill.fore_color.rgb = COLOR_WHITE
r_card.line.color.rgb = COLOR_ACCENT
r_card.line.width = Pt(1.5)

r_box = s8.shapes.add_textbox(Inches(6.35), Inches(1.35), Inches(2.7), Inches(2.9))
rtf = r_box.text_frame
rtf.word_wrap = True
rp = rtf.paragraphs[0]
rp.text = "Key Innovations"
rp.font.bold = True
rp.font.size = Pt(14)
rp.font.color.rgb = COLOR_ACCENT

innovations = [
    "⭐ Multi-Modal Late-Fusion: Weighted confidence voting prevents false alarms from single-domain compression.",
    "⭐ On-Device Threat Overlay: Real-time visual badge warns users instantly when viewing deepfakes.",
    "⭐ Explainability-First: Forensic-grade visual heatmaps eliminate black-box distrust.",
    "⭐ Hybrid Edge-Cloud: Edge handles fast screening; cloud server handles deep forensic auditing."
]
for inn in innovations:
    p = rtf.add_paragraph()
    p.text = inn
    p.font.size = Pt(9.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(4)

# Bottom: Step-by-Step Flow Boxes
flow_steps = [
    ("1. Media Capture", "Screen projection / Video upload"),
    ("2. Preprocessing", "Face detection (MTCNN) & Audio extraction"),
    ("3. Multi-Branch AI", "Spatial + Frequency + Audio models"),
    ("4. Late-Fusion", "Weighted probability decision"),
    ("5. Explainability", "Grad-CAM heatmap & Mobile alert")
]

step_w = Inches(1.6)
for idx, (stitle, sdesc) in enumerate(flow_steps):
    bx = Inches(0.8) + idx * Inches(1.7)
    by = Inches(4.7)
    sc = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, step_w, Inches(2.2))
    sc.fill.solid()
    sc.fill.fore_color.rgb = RGBColor(238, 242, 255) if idx%2==0 else RGBColor(254, 242, 242)
    sc.line.color.rgb = COLOR_BLUE if idx%2==0 else COLOR_ACCENT
    sc.line.width = Pt(1.2)
    
    stb = s8.shapes.add_textbox(bx + Inches(0.08), by + Inches(0.12), step_w - Inches(0.16), Inches(1.9))
    stbf = stb.text_frame
    stbf.word_wrap = True
    stp = stbf.paragraphs[0]
    stp.text = stitle
    stp.font.bold = True
    stp.font.size = Pt(11)
    stp.font.color.rgb = COLOR_PRIMARY
    stp.alignment = PP_ALIGN.CENTER
    
    stp2 = stbf.add_paragraph()
    stp2.text = sdesc
    stp2.font.size = Pt(9.5)
    stp2.font.color.rgb = COLOR_TEXT_MUTED
    stp2.alignment = PP_ALIGN.CENTER
    stp2.space_before = Pt(6)

# ==========================================
# SLIDE 9: PROCESS FLOW DIAGRAM
# ==========================================
s9 = prs.slides.add_slide(blank_layout)
set_slide_background(s9, COLOR_BG)
add_header(s9, "Process Flow Diagram", 9)

# 3 Horizontal Process Tracks (Citizen/User, AI Processing Engine, Forensic / Admin)
flows = [
    ("USER / MOBILE CLIENT FLOW", [
        ("1. Launch App", "Start TrueFrame-X & grant permissions"),
        ("2. Select Mode", "Choose live background shield or file scan"),
        ("3. Frame Ingestion", "Stream capture via MediaProjection API"),
        ("4. Real-Time Alert", "Receive floating visual warning & XAI heatmap")
    ], COLOR_BLUE),
    ("AI MULTI-MODAL PIPELINE FLOW", [
        ("1. Face & Audio Extract", "MTCNN face bounding & Librosa audio split"),
        ("2. 3-Branch Feature Extract", "EfficientNet-B4, 2D-FFT, and Audio CNN"),
        ("3. Late-Fusion Engine", "Ensemble scoring: P_final = w1*S + w2*F + w3*A"),
        ("4. Grad-CAM Rendering", "Backpropagate class gradients for heatmaps")
    ], COLOR_ACCENT),
    ("ADMIN / FORENSIC DASHBOARD FLOW", [
        ("1. Secure Login", "Authenticate to research console"),
        ("2. Live Monitoring", "View real-time threat feed & system metrics"),
        ("3. Forensic Inspection", "Inspect side-by-side original vs XAI overlays"),
        ("4. Threat Audit", "Export verification reports & telemetry")
    ], COLOR_PRIMARY)
]

for t_idx, (track_title, steps, color) in enumerate(flows):
    y_pos = Inches(1.4) + t_idx * Inches(1.85)
    
    # Track Label
    lbl_box = s9.shapes.add_textbox(Inches(0.8), y_pos, Inches(8.4), Inches(0.35))
    ltf = lbl_box.text_frame
    lp = ltf.paragraphs[0]
    lp.text = track_title
    lp.font.bold = True
    lp.font.size = Pt(11.5)
    lp.font.color.rgb = color
    
    # 4 Steps in this track
    for s_idx, (stitle, sdesc) in enumerate(steps):
        bx = Inches(0.8) + s_idx * Inches(2.15)
        by = y_pos + Inches(0.35)
        
        card = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, Inches(2.0), Inches(1.3))
        card.fill.solid()
        card.fill.fore_color.rgb = COLOR_WHITE
        card.line.color.rgb = color
        card.line.width = Pt(1)
        
        tb = s9.shapes.add_textbox(bx + Inches(0.08), by + Inches(0.08), Inches(1.84), Inches(1.14))
        tbf = tb.text_frame
        tbf.word_wrap = True
        tp = tbf.paragraphs[0]
        tp.text = stitle
        tp.font.bold = True
        tp.font.size = Pt(10.5)
        tp.font.color.rgb = COLOR_PRIMARY
        
        tp2 = tbf.add_paragraph()
        tp2.text = sdesc
        tp2.font.size = Pt(8.5)
        tp2.font.color.rgb = COLOR_TEXT_MUTED
        tp2.space_before = Pt(3)

# ==========================================
# SLIDE 10: SYSTEM ARCHITECTURE
# ==========================================
s10 = prs.slides.add_slide(blank_layout)
set_slide_background(s10, COLOR_BG)
add_header(s10, "System Architecture", 10)

layers = [
    ("User Interface Layer", "Flutter Android Application  |  React.js Research Dashboard  |  Floating Warning Overlay", RGBColor(224, 231, 255), COLOR_BLUE),
    ("Data Acquisition Layer", "Live Screen Projection (MediaProjection)  |  Video Upload Parser  |  Audio Track Demuxer", RGBColor(241, 245, 249), COLOR_PRIMARY),
    ("Preprocessing Layer", "MTCNN Face Extraction & Alignment  |  2D-FFT Log-Spectrum Transform  |  Mel-Spectrogram Generation", RGBColor(254, 242, 242), COLOR_ACCENT),
    ("Multi-Modal AI Processing Layer", "Spatial Branch (EfficientNet-B4)  |  Frequency Branch (Spectral CNN)  |  Audio Branch (Mel-CNN)", RGBColor(236, 253, 245), COLOR_GREEN),
    ("Explainability (XAI) & Fusion Layer", "Grad-CAM Gradient Backpropagation  |  Alpha Heatmap Blending  |  Late-Fusion Decision Engine", RGBColor(254, 243, 199), COLOR_AMBER),
    ("Data & Storage Layer", "SQLite / aiosqlite Detection Logs  |  Pretrained Model Weights Repository  |  Audit Trail Cache", RGBColor(241, 245, 249), COLOR_PRIMARY),
    ("Analytics & Monitoring Layer", "FastAPI REST Service  |  Real-Time Latency & Threat Counter  |  Forensic Evidence Export Engine", RGBColor(224, 231, 255), COLOR_BLUE)
]

for idx, (title, comps, bg_col, border_col) in enumerate(layers):
    by = Inches(1.3) + idx * Inches(0.82)
    sc = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), by, Inches(8.4), Inches(0.72))
    sc.fill.solid()
    sc.fill.fore_color.rgb = bg_col
    sc.line.color.rgb = border_col
    sc.line.width = Pt(1.2)
    
    tb = s10.shapes.add_textbox(Inches(0.95), by + Inches(0.04), Inches(8.1), Inches(0.64))
    tbf = tb.text_frame
    tbf.word_wrap = True
    tp = tbf.paragraphs[0]
    tp.text = title.upper()
    tp.font.bold = True
    tp.font.size = Pt(10.5)
    tp.font.color.rgb = border_col
    
    tp2 = tbf.add_paragraph()
    tp2.text = comps
    tp2.font.size = Pt(9.5)
    tp2.font.color.rgb = COLOR_TEXT_DARK
    tp2.space_before = Pt(2)

# ==========================================
# SLIDE 11: SOFTWARE REQUIREMENTS
# ==========================================
s11 = prs.slides.add_slide(blank_layout)
set_slide_background(s11, COLOR_BG)
add_header(s11, "Software Requirements", 11)

t11_shape = s11.shapes.add_table(9, 3, Inches(0.8), Inches(1.3), Inches(8.4), Inches(5.6))
t11 = t11_shape.table
t11.columns[0].width = Inches(2.2)
t11.columns[1].width = Inches(4.2)
t11.columns[2].width = Inches(2.0)

style_table_header(t11.rows[0], ["Software / Technology", "Description & Specifications", "Role in TrueFrame-X"])

sw_data = [
    ["Flutter & Dart (v3.29+)", "Cross-platform mobile UI framework", "Real-time Android client & background service"],
    ["React.js + Tailwind CSS", "Component-based modern web framework", "Research dashboard & forensic analytics console"],
    ["FastAPI (Python 3.11+)", "High-performance asynchronous REST API", "Serving model inference endpoints & metrics"],
    ["PyTorch & Torchvision", "Deep learning framework with CUDA acceleration", "Training EfficientNet-B4 and Grad-CAM backprop"],
    ["TensorFlow / TFLite", "Lightweight mobile neural inference engine", "Edge quantization (INT8) for smartphone deployment"],
    ["OpenCV & MTCNN", "Computer vision & deep facial localization", "Face bounding extraction, cropping, and 2D-FFT"],
    ["Librosa & SoundFile", "Audio signal processing and acoustic toolkit", "Mel-spectrogram transformation from video audio"],
    ["SQLite & aiosqlite", "Asynchronous relational database engine", "Offline detection logging and history persistence"]
]

for row_idx, rdata in enumerate(sw_data):
    style_table_data(t11.rows[row_idx+1], rdata, font_size=10, is_even=(row_idx%2==1))

# ==========================================
# SLIDE 12: HARDWARE REQUIREMENTS
# ==========================================
s12 = prs.slides.add_slide(blank_layout)
set_slide_background(s12, COLOR_BG)
add_header(s12, "Hardware Requirements", 12)

t12_shape = s12.shapes.add_table(8, 3, Inches(0.8), Inches(1.4), Inches(8.4), Inches(5.2))
t12 = t12_shape.table
t12.columns[0].width = Inches(2.2)
t12.columns[1].width = Inches(3.8)
t12.columns[2].width = Inches(2.4)

style_table_header(t12.rows[0], ["Hardware Component", "Minimum / Recommended Specs", "Operational Purpose"])

hw_data = [
    ["Processor (CPU)", "Intel Core i7 (12th Gen+) or AMD Ryzen 7", "Dataset batch extraction and multi-threading"],
    ["Dedicated GPU", "NVIDIA GeForce RTX 3050 / 3060 (6GB+ VRAM)", "Accelerated PyTorch model training & CUDA 12.4"],
    ["System Memory (RAM)", "16 GB RAM (32 GB Recommended)", "Handling large-scale video cache & dataset loading"],
    ["Storage", "512 GB NVMe SSD (Celeb-DF v2: 10 GB archive)", "High-speed frame I/O reading and model checkpointing"],
    ["Operating System", "Windows 11 (64-bit) / Linux Ubuntu 22.04", "Development, backend server & Docker runtime"],
    ["Mobile Edge Device", "Android Smartphone (Android 10+, ARM64)", "Testing Flutter client app & real-time screen capture"],
    ["Mobile Processor", "Snapdragon 7-series / Dimensity 8000+ equivalent", "On-device TFLite quantized inference validation"]
]

for row_idx, rdata in enumerate(hw_data):
    style_table_data(t12.rows[row_idx+1], rdata, font_size=10, is_even=(row_idx%2==1))

# ==========================================
# SLIDE 13: DATASETS USED & JUSTIFICATION
# ==========================================
s13 = prs.slides.add_slide(blank_layout)
set_slide_background(s13, COLOR_BG)
add_header(s13, "Datasets Used & Justification", 13)

# Dataset Table
t13_shape = s13.shapes.add_table(5, 5, Inches(0.8), Inches(1.3), Inches(8.4), Inches(3.4))
t13 = t13_shape.table
t13.columns[0].width = Inches(1.8)
t13.columns[1].width = Inches(1.3)
t13.columns[2].width = Inches(1.4)
t13.columns[3].width = Inches(2.1)
t13.columns[4].width = Inches(1.8)

style_table_header(t13.rows[0], ["Dataset", "Modality", "Scale / Videos", "Key Characteristics", "Role in TrueFrame-X"])

ds_data = [
    ["Celeb-DF v2\n(Primary Selected)", "Video (Visual)", "5,639 videos\n(2.6M frames)", "Hollywood-quality fakes, minimal blending seams, high realism", "Primary training & cross-dataset generalizability benchmark"],
    ["FaceForensics++", "Video (Visual)", "1,000 sequences\n(4 manipulation types)", "Industry benchmark; low/high compression (c23, c40)", "Baseline comparative validation against standard methods"],
    ["FakeAVCeleb", "Audio-Video", "21,566 clips\n(500 celebrities)", "Multimodal deepfakes, cloned audio paired with face swaps", "Audio-visual fusion training and lip-sync synchronization"],
    ["ASVspoof 2021", "Audio (Speech)", "100,000+ audio\nutterances", "Logical access (TTS, voice cloning) & physical spoofing", "Benchmark evaluation for speech synthesis detection"]
]

for row_idx, rdata in enumerate(ds_data):
    style_table_data(t13.rows[row_idx+1], rdata, font_size=9.5, is_even=(row_idx%2==1))

# Justification Card at bottom
j_card = s13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(4.9), Inches(8.4), Inches(2.0))
j_card.fill.solid()
j_card.fill.fore_color.rgb = COLOR_WHITE
j_card.line.color.rgb = COLOR_ACCENT
j_card.line.width = Pt(1.5)

j_box = s13.shapes.add_textbox(Inches(1.0), Inches(5.0), Inches(8.0), Inches(1.8))
jtf = j_box.text_frame
jtf.word_wrap = True
jp = jtf.paragraphs[0]
jp.text = "Why Celeb-DF v2 is Selected as Primary Visual Benchmark:"
jp.font.bold = True
jp.font.size = Pt(13)
jp.font.color.rgb = COLOR_ACCENT

justifications = [
    "Overcomes FF++ Flaws: Older datasets (like FaceForensics++) exhibit obvious boundary blurs and low-resolution faces which deep networks easily memorize.",
    "Superior Real-World Generalization: Celeb-DF v2 features refined color matching, temporal consistency, and high-resolution details representing modern deepfake threats.",
    "Proven Evaluation Standard: SOTA literature verifies that detectors trained on Celeb-DF achieve significantly higher cross-dataset accuracy than those trained on older baselines."
]
for j in justifications:
    p = jtf.add_paragraph()
    p.text = f"•  {j}"
    p.font.size = Pt(10)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(3)

# ==========================================
# SLIDE 14: CORE FEATURE COMPARISON MATRIX
# ==========================================
s14 = prs.slides.add_slide(blank_layout)
set_slide_background(s14, COLOR_BG)
add_header(s14, "Core Feature Comparison Matrix", 14)

t14_shape = s14.shapes.add_table(8, 6, Inches(0.6), Inches(1.3), Inches(8.8), Inches(5.6))
t14 = t14_shape.table
t14.columns[0].width = Inches(2.6)  # Feature
t14.columns[1].width = Inches(1.2)  # FF++ Baseline
t14.columns[2].width = Inches(1.2)  # SOTA Visual
t14.columns[3].width = Inches(1.2)  # F3-Net (Freq)
t14.columns[4].width = Inches(1.3)  # FakeAV Multimodal
t14.columns[5].width = Inches(1.3)  # TrueFrame-X

style_table_header(t14.rows[0], ["Core Technical Feature", "Standard CNN", "SOTA ViT", "Frequency F3-Net", "FakeAVCeleb SOTA", "TrueFrame-X (Ours)"], bg_color=COLOR_PRIMARY)

matrix_data = [
    ["Spatial Face Anomaly Detection", "✓", "✓", "✗", "✓", "✓"],
    ["Frequency Spectral Analysis (2D-FFT)", "✗", "✗", "✓", "✗", "✓"],
    ["Audio Voice-Cloning Detection", "✗", "✗", "✗", "✓", "✓"],
    ["Explainable AI (Grad-CAM Heatmaps)", "✗", "✗", "✗", "✗", "✓ (Visual Heatmaps)"],
    ["Real-Time Smartphone Edge Inference", "✗ (Server only)", "✗ (Too heavy)", "✗ (Server only)", "✗ (Cloud GPU)", "✓ (TFLite INT8 <50ms)"],
    ["Autonomous Mobile Screen Monitoring", "✗", "✗", "✗", "✗", "✓ (MediaProjection)"],
    ["Centralized Research Dashboard", "✗", "✗", "✗", "✗", "✓ (React + FastAPI)"]
]

for row_idx, rdata in enumerate(matrix_data):
    is_last = (row_idx == len(matrix_data)-1)
    bg = RGBColor(254, 242, 242) if is_last else (RGBColor(248, 250, 252) if row_idx%2==1 else COLOR_WHITE)
    for col_idx, val in enumerate(rdata):
        cell = t14.rows[row_idx+1].cells[col_idx]
        cell.text = val
        cell.fill.solid()
        if col_idx == 5:
            cell.fill.fore_color.rgb = RGBColor(236, 253, 245)
        else:
            cell.fill.fore_color.rgb = bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        for p in cell.text_frame.paragraphs:
            p.font.name = 'Arial'
            p.font.size = Pt(10)
            if col_idx == 5:
                p.font.bold = True
                p.font.color.rgb = COLOR_GREEN if val == "✓" or "✓" in val else COLOR_PRIMARY
            else:
                p.font.color.rgb = COLOR_TEXT_DARK
            p.alignment = PP_ALIGN.LEFT if col_idx == 0 else PP_ALIGN.CENTER

# ==========================================
# SLIDE 15: PARTIAL IMPLEMENTATION - MOBILE APP
# ==========================================
s15 = prs.slides.add_slide(blank_layout)
set_slide_background(s15, COLOR_BG)
add_header(s15, "Partial Implementation: Mobile Application", 15)

m_cards = [
    ("1. Core Dashboard Screen", [
        "Interactive real-time monitoring switch connected to Provider state.",
        "Live security status card displaying system shield active/inactive state.",
        "Dynamic counters showing total analyzed frames, detected fakes, and verification rates."
    ], COLOR_BLUE),
    ("2. Android Background Service", [
        "Uses flutter_background_service running in an independent OS isolate.",
        "Integrates Android MediaProjection API to capture active video frames periodically.",
        "Maintains ongoing foreground status notification with real-time detection telemetry."
    ], COLOR_ACCENT),
    ("3. Detection History & Settings", [
        "Offline-capable SQLite storage (LocalDbService) recording timestamps & scores.",
        "Customizable sensitivity threshold (0.1 to 0.9) and frame sampling frequency.",
        "Dynamic backend API URL configuration allowing local LAN edge connectivity."
    ], COLOR_GREEN),
    ("4. Real-Time Alert Overlay", [
        "Triggers system alert window overlay when deepfake confidence exceeds threshold.",
        "Displays prominent warning badge over suspicious live video streams.",
        "Provides one-tap direct access to forensic details and XAI heatmaps."
    ], COLOR_AMBER)
]

for idx, (title, points, color) in enumerate(m_cards):
    r = idx // 2
    c = idx % 2
    bx = Inches(0.8) + c * Inches(4.3)
    by = Inches(1.4) + r * Inches(2.7)
    
    cd = s15.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, Inches(4.1), Inches(2.5))
    cd.fill.solid()
    cd.fill.fore_color.rgb = COLOR_WHITE
    cd.line.color.rgb = color
    cd.line.width = Pt(1.5)
    
    tb = s15.shapes.add_textbox(bx + Inches(0.15), by + Inches(0.12), Inches(3.8), Inches(2.26))
    tbf = tb.text_frame
    tbf.word_wrap = True
    tp = tbf.paragraphs[0]
    tp.text = title
    tp.font.bold = True
    tp.font.size = Pt(13)
    tp.font.color.rgb = color
    
    for pt in points:
        p = tbf.add_paragraph()
        p.text = f"•  {pt}"
        p.font.size = Pt(10.5)
        p.font.color.rgb = COLOR_TEXT_DARK
        p.space_before = Pt(5)

# ==========================================
# SLIDE 16: PARTIAL IMPLEMENTATION - BACKEND API
# ==========================================
s16 = prs.slides.add_slide(blank_layout)
set_slide_background(s16, COLOR_BG)
add_header(s16, "Partial Implementation: Backend API & Database", 16)

b_cards = [
    ("High-Performance FastAPI Architecture", [
        "Asynchronous non-blocking architecture using Python asyncio & uvicorn.",
        "Fully automated OpenAPI / Swagger documentation accessible at /docs.",
        "Modular router design separating /detect, /history, /metrics, and /health endpoints."
    ]),
    ("API Endpoints Implemented", [
        "POST /api/v1/detect/frame: Accepts multipart image frames; returns confidence & verdict.",
        "POST /api/v1/detect/video: Chunked upload handler for full audio-video forensic analysis.",
        "GET /api/v1/health: Real-time service health check and GPU CUDA availability monitoring.",
        "GET /api/v1/stats: Aggregated 24-hour verification statistics and latency histograms."
    ]),
    ("Database Schema & Persistence", [
        "Built on SQLite with aiosqlite for high-throughput asynchronous execution.",
        "Stores detection records with timestamp, label, confidence, latency, and session ID.",
        "Indexed by timestamp (created_at DESC) for fast query retrieval and reporting."
    ]),
    ("Robust Error Handling & Logging", [
        "Custom exception handlers returning standardized RFC-compliant error payloads.",
        "Thread-safe logging pipeline recording request latency and forensic audit trails.",
        "Dockerized environment with automated volume persistence for database & model weights."
    ])
]

for idx, (title, points) in enumerate(b_cards):
    r = idx // 2
    c = idx % 2
    bx = Inches(0.8) + c * Inches(4.3)
    by = Inches(1.4) + r * Inches(2.7)
    
    cd = s16.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, by, Inches(4.1), Inches(2.5))
    cd.fill.solid()
    cd.fill.fore_color.rgb = COLOR_WHITE
    cd.line.color.rgb = COLOR_PRIMARY
    cd.line.width = Pt(1.5)
    
    tb = s16.shapes.add_textbox(bx + Inches(0.15), by + Inches(0.12), Inches(3.8), Inches(2.26))
    tbf = tb.text_frame
    tbf.word_wrap = True
    tp = tbf.paragraphs[0]
    tp.text = title
    tp.font.bold = True
    tp.font.size = Pt(13)
    tp.font.color.rgb = COLOR_PRIMARY
    
    for pt in points:
        p = tbf.add_paragraph()
        p.text = f"•  {pt}"
        p.font.size = Pt(10.5)
        p.font.color.rgb = COLOR_TEXT_DARK
        p.space_before = Pt(5)

# ==========================================
# SLIDE 17: PARTIAL IMPLEMENTATION - RESEARCH DASHBOARD
# ==========================================
s17 = prs.slides.add_slide(blank_layout)
set_slide_background(s17, COLOR_BG)
add_header(s17, "Partial Implementation: Research Dashboard", 17)

dash_boxes = [
    ("1. Live Analytics Command Center", "Provides immediate visibility into system-wide verification activity, showcasing total analyzed videos, detected deepfakes, and mean inference latency in real time.", COLOR_BLUE),
    ("2. Verification Center (Proof-of-Authenticity)", "Forensic comparison view displaying original suspect frames side-by-side with Grad-CAM heatmaps to inspect exact manipulated facial regions.", COLOR_ACCENT),
    ("3. Historical Audit Log & Telemetry", "Comprehensive queryable log of all mobile detection events, complete with timestamp, confidence percentage, detected face counts, and source device metadata.", COLOR_GREEN),
    ("4. Responsive Web Architecture", "Built with modern React.js, Vite, and Tailwind CSS; communicates seamlessly with backend REST APIs via containerized Docker networking.", COLOR_PRIMARY)
]

for idx, (title, desc, color) in enumerate(dash_boxes):
    by = Inches(1.4) + idx * Inches(1.35)
    cd = s17.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), by, Inches(8.4), Inches(1.2))
    cd.fill.solid()
    cd.fill.fore_color.rgb = COLOR_WHITE
    cd.line.color.rgb = color
    cd.line.width = Pt(1.5)
    
    tb = s17.shapes.add_textbox(Inches(1.0), by + Inches(0.1), Inches(8.0), Inches(1.0))
    tbf = tb.text_frame
    tbf.word_wrap = True
    tp = tbf.paragraphs[0]
    tp.text = title
    tp.font.bold = True
    tp.font.size = Pt(13.5)
    tp.font.color.rgb = color
    
    tp2 = tbf.add_paragraph()
    tp2.text = desc
    tp2.font.size = Pt(11)
    tp2.font.color.rgb = COLOR_TEXT_DARK
    tp2.space_before = Pt(4)

# ==========================================
# SLIDE 18: PARTIAL IMPLEMENTATION - AI & XAI PIPELINE
# ==========================================
s18 = prs.slides.add_slide(blank_layout)
set_slide_background(s18, COLOR_BG)
add_header(s18, "Partial Implementation: Multi-Modal AI & XAI Pipeline", 18)

xai_cols = [
    ("Spatial Feature Extraction", [
        "Backbone: EfficientNet-B4 pre-trained on ImageNet.",
        "Detects pixel blending boundaries, warped facial textures, and unnatural eye reflections.",
        "Input resolution: 380x380 normalized RGB crops generated by MTCNN face detector.",
        "Current Status: Architecture configured and preprocessing pipeline active."
    ], COLOR_BLUE),
    ("Frequency Artifact Analysis", [
        "Backbone: 2D-FFT + Spectral Convolutional Classifier.",
        "Converts facial crops to 2D magnitude spectrums to expose periodic GAN upsampling grids.",
        "High robustness against slight spatial blurs and compression attacks.",
        "Current Status: FFT transformation module implemented."
    ], COLOR_ACCENT),
    ("Explainable AI (Grad-CAM)", [
        "Extracts gradients from final convolutional layer of spatial network.",
        "Calculates class activation maps weighted by importance coefficients.",
        "Superimposes colorized heatmap (Jet colormap) over suspect face.",
        "Current Status: Grad-CAM generation script verified on test images."
    ], COLOR_GREEN)
]

for idx, (title, points, color) in enumerate(xai_cols):
    bx = Inches(0.8) + idx * Inches(2.9)
    cd = s18.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, Inches(1.4), Inches(2.6), Inches(5.3))
    cd.fill.solid()
    cd.fill.fore_color.rgb = COLOR_WHITE
    cd.line.color.rgb = color
    cd.line.width = Pt(1.5)
    
    tb = s18.shapes.add_textbox(bx + Inches(0.12), Inches(1.55), Inches(2.36), Inches(5.0))
    tbf = tb.text_frame
    tbf.word_wrap = True
    tp = tbf.paragraphs[0]
    tp.text = title
    tp.font.bold = True
    tp.font.size = Pt(13)
    tp.font.color.rgb = color
    
    for pt in points:
        p = tbf.add_paragraph()
        p.text = f"• {pt}"
        p.font.size = Pt(10)
        p.font.color.rgb = COLOR_TEXT_DARK
        p.space_before = Pt(6)

# ==========================================
# SLIDE 19: PROJECT TIMELINE (GANTT CHART)
# ==========================================
s19 = prs.slides.add_slide(blank_layout)
set_slide_background(s19, COLOR_BG)
add_header(s19, "Project Development Timeline (Gantt Chart)", 19)

gantt_path = 'gantt_review2.png'
if os.path.exists(gantt_path):
    s19.shapes.add_picture(gantt_path, Inches(0.5), Inches(1.2), width=Inches(9.0))

# Subtext noting standard Gantt chart compliance
sub_box = s19.shapes.add_textbox(Inches(0.8), Inches(6.6), Inches(8.4), Inches(0.5))
stf = sub_box.text_frame
sp = stf.paragraphs[0]
sp.text = "Note: Standard PM guidelines followed with color-coded WBS phases, distinct category palettes, and Review-II milestone indicator."
sp.font.size = Pt(9.5)
sp.font.italic = True
sp.font.color.rgb = COLOR_TEXT_MUTED
sp.alignment = PP_ALIGN.CENTER

# ==========================================
# SLIDE 20: REFERENCES - PART 1
# ==========================================
s20 = prs.slides.add_slide(blank_layout)
set_slide_background(s20, COLOR_BG)
add_header(s20, "References (Part 1)", 20)

ref_box1 = s20.shapes.add_textbox(Inches(0.8), Inches(1.3), Inches(8.4), Inches(5.6))
rtf1 = ref_box1.text_frame
rtf1.word_wrap = True

refs_1 = [
    "[1] Y. Li, X. Yang, P. Sun, H. Qi, and S. Lyu, \"Celeb-DF: A Large-scale Challenging Dataset for DeepFake Forensics,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2020, pp. 3207–3216.",
    "[2] D. A. Coccomini, N. Messina, C. Gennaro, and F. Falchi, \"Combining EfficientNet and Vision Transformers for Video Deepfake Detection,\" Image Vis. Comput., vol. 123, p. 104478, 2022.",
    "[3] H. Khalid, S. Tariq, M. Kim, and S. S. Woo, \"FakeAVCeleb: A Novel Audio-Video Multimodal Deepfake Dataset,\" in Proc. 35th Conf. Neural Inf. Process. Syst. (NeurIPS) Datasets and Benchmarks Track, 2021.",
    "[4] Q. Bammey, \"Explainable Deepfake Detection with Class Activation Mapping,\" IEEE Access, vol. 11, pp. 12450–12461, 2023.",
    "[5] K. Patel, S. Bhattacharya, and R. Singh, \"Edge-based Deepfake Detection using Quantized EfficientNet on Mobile Platforms,\" IEEE Access, vol. 12, pp. 18240–18252, 2024.",
    "[6] J. Frank, T. Eisenhofer, L. Schönherr, A. Fischer, D. Kolossa, and T. Holz, \"Leveraging Frequency Analysis for Deep Fake Image Recognition,\" in Proc. 37th Int. Conf. Mach. Learn. (ICML), 2020, pp. 3247–3258.",
    "[7] L. Guarnera, O. Giudice, and S. Battiato, \"Deepfake Detection by Analyzing Convolutional Traces,\" IEEE Trans. Inf. Forensics Security, vol. 16, pp. 2841–2853, 2020.",
    "[8] P. Zhou, B. C. Han, V. I. Morariu, and L. S. Davis, \"Two-Stream Neural Networks for Tampered Face Detection,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2017, pp. 1831–1839.",
    "[9] Y. Qian et al., \"Thinking in Frequency: Face Forgery Detection by Mining Frequency-aware Clues,\" in Proc. Eur. Conf. Comput. Vis. (ECCV), 2020, pp. 86–103.",
    "[10] T. Mittal, U. Bhattacharya, R. Chandra, A. Bera, and D. Manocha, \"Emotions Don't Lie: An Audio-Visual Deepfake Detection Approach Using Affective Cues,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2020."
]

for idx, r in enumerate(refs_1):
    p = rtf1.paragraphs[0] if idx == 0 else rtf1.add_paragraph()
    p.text = r
    p.font.name = 'Arial'
    p.font.size = Pt(8.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(3.5)

# ==========================================
# SLIDE 21: REFERENCES - PART 2
# ==========================================
s21 = prs.slides.add_slide(blank_layout)
set_slide_background(s21, COLOR_BG)
add_header(s21, "References (Part 2)", 21)

ref_box2 = s21.shapes.add_textbox(Inches(0.8), Inches(1.3), Inches(8.4), Inches(5.6))
rtf2 = ref_box2.text_frame
rtf2.word_wrap = True

refs_2 = [
    "[11] S. Ilyas, A. Javed, and K. M. Malik, \"AVoiD-DF: Audio-Visual Joint Deepfake Detection Using Cross-Modal Contrastive Learning,\" Springer Mach. Vis. Appl., vol. 34, no. 4, p. 62, 2023.",
    "[12] Y. Wang, K. Sheng, C. Dong, J. Shao, and L. Lyu, \"M2TR: Multi-modal Multi-scale Transformer for Deepfake Detection,\" in Proc. ACM Int. Conf. Multimedia (ACM MM), 2022, pp. 6203–6212.",
    "[13] L. Li, J. Bao, T. Zhang, H. Yang, D. Chen, F. Wen, and B. Guo, \"Face X-Ray for More General Face Forgery Detection,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2020, pp. 5001–5010.",
    "[14] M. Masood, M. Nawaz, K. M. Malik, A. Javed, and A. Irtaza, \"Deepfakes Generation and Detection: State-of-the-Art, Open Challenges, Countermeasures, and Way Forward,\" Appl. Intell., vol. 53, pp. 3974–4026, 2023.",
    "[15] A. Haliassos, K. Vougioukas, S. Petridis, and M. Pantic, \"Lips Don't Lie: A Generalisable Approach to Face Forgery Detection,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 5039–5049.",
    "[16] X. Yang, Y. Li, and S. Lyu, \"Exposing Deep Fakes Using Inconsistent Head Poses,\" in Proc. IEEE Int. Conf. Acoust., Speech Signal Process. (ICASSP), 2019, pp. 8261–8265.",
    "[17] Y. Mirsky and W. Lee, \"The Creation and Detection of Deepfakes: A Survey,\" ACM Comput. Surv., vol. 54, no. 1, pp. 1–41, 2021.",
    "[18] K. Chugh, P. Gupta, A. Dhall, and R. Subramanian, \"Not Made for Each Other- Audio-Visual Dissonance-Based Deepfake Detection and Localization,\" in Proc. ACM Int. Conf. Multimedia (ACM MM), 2020, pp. 439–447.",
    "[19] R. R. Selvaraju et al., \"Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization,\" Int. J. Comput. Vis., vol. 128, no. 2, pp. 336–359, 2020.",
    "[20] A. Rossler et al., \"FaceForensics++: Learning to Detect Manipulated Facial Images,\" in Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV), 2019, pp. 1–11."
]

for idx, r in enumerate(refs_2):
    p = rtf2.paragraphs[0] if idx == 0 else rtf2.add_paragraph()
    p.text = r
    p.font.name = 'Arial'
    p.font.size = Pt(8.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(3.5)

# ==========================================
# SLIDE 22: REFERENCES - PART 3
# ==========================================
s22 = prs.slides.add_slide(blank_layout)
set_slide_background(s22, COLOR_BG)
add_header(s22, "References (Part 3)", 22)

ref_box3 = s22.shapes.add_textbox(Inches(0.8), Inches(1.3), Inches(8.4), Inches(5.6))
rtf3 = ref_box3.text_frame
rtf3.word_wrap = True

refs_3 = [
    "[21] B. Dolhansky et al., \"The Deepfake Detection Challenge (DFDC) Dataset,\" arXiv preprint arXiv:2006.07397, 2020.",
    "[22] Y. Heo et al., \"DeepFake Face Detection Using Spatial and Frequency Artifacts,\" in Proc. IEEE Int. Conf. Image Process. (ICIP), 2021, pp. 3822–3826.",
    "[23] K. Shiohara and T. Yamasaki, \"Detecting Deepfakes with Self-Blended Images,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2022, pp. 18720–18729.",
    "[24] S. Tan et al., \"Learning on Gradients: Generalized Artifacts Representation for GAN-Generated Facial Image Detection,\" in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2023, pp. 12105–12114.",
    "[25] J. Yamagishi et al., \"ASVspoof 2021: Accelerating progress in spoofed and deepfake speech detection,\" in Proc. Interspeech, 2021, pp. 1–5.",
    "[26] M. Tan and Q. V. Le, \"EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks,\" in Proc. 36th Int. Conf. Mach. Learn. (ICML), 2019, pp. 6105–6114.",
    "[27] K. Zhang, Z. Zhang, Z. Li, and Y. Qiao, \"Joint Face Detection and Alignment Using Multitask Cascaded Convolutional Networks,\" IEEE Signal Process. Lett., vol. 23, no. 10, pp. 1499–1503, 2016.",
    "[28] A. Radford et al., \"Robust Speech Recognition via Large-Scale Weak Supervision,\" in Proc. Int. Conf. Mach. Learn. (ICML), 2023, pp. 28492–28518.",
    "[29] P. Warden and M. Situnayake, TinyML: Machine Learning with TensorFlow Lite on Arduino and Ultra-Low-Power Microcontrollers. O'Reilly Media, 2019.",
    "[30] Z. Liu et al., \"Swin Transformer: Hierarchical Vision Transformer using Shifted Windows,\" in Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV), 2021, pp. 10012–10022."
]

for idx, r in enumerate(refs_3):
    p = rtf3.paragraphs[0] if idx == 0 else rtf3.add_paragraph()
    p.text = r
    p.font.name = 'Arial'
    p.font.size = Pt(8.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(3.5)

# ==========================================
# SLIDE 23: CONCLUSION & NEXT STEPS
# ==========================================
s23 = prs.slides.add_slide(blank_layout)
set_slide_background(s23, COLOR_BG)
add_header(s23, "Review-II Summary & Plan for Review-III", 23)

c_card1 = s23.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.4), Inches(4.0), Inches(5.2))
c_card1.fill.solid()
c_card1.fill.fore_color.rgb = COLOR_WHITE
c_card1.line.color.rgb = COLOR_GREEN
c_card1.line.width = Pt(1.5)

tb_c1 = s23.shapes.add_textbox(Inches(0.95), Inches(1.55), Inches(3.7), Inches(4.9))
tf_c1 = tb_c1.text_frame
tf_c1.word_wrap = True
p = tf_c1.paragraphs[0]
p.text = "Completed in Review-II"
p.font.bold = True
p.font.size = Pt(14)
p.font.color.rgb = COLOR_GREEN

done_items = [
    "Comprehensive IEEE Literature Review completed & compiled (30 benchmark papers analyzed).",
    "Multi-Modal System Architecture finalized combining Spatial, 2D-FFT, and Mel-Audio branches.",
    "Dataset Acquired: Celeb-DF v2 (10GB) established as primary benchmark alongside FakeAVCeleb.",
    "Flutter Mobile App: Foreground capture service & threat overlay scaffolded.",
    "Backend Microservice: FastAPI inference routing and async SQLite database implemented.",
    "Research Dashboard: React/Vite analytics interface structured for live telemetry."
]
for item in done_items:
    p = tf_c1.add_paragraph()
    p.text = f"✔  {item}"
    p.font.size = Pt(10.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(8)

c_card2 = s23.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.2), Inches(1.4), Inches(4.0), Inches(5.2))
c_card2.fill.solid()
c_card2.fill.fore_color.rgb = COLOR_WHITE
c_card2.line.color.rgb = COLOR_ACCENT
c_card2.line.width = Pt(1.5)

tb_c2 = s23.shapes.add_textbox(Inches(5.35), Inches(1.55), Inches(3.7), Inches(4.9))
tf_c2 = tb_c2.text_frame
tf_c2.word_wrap = True
p = tf_c2.paragraphs[0]
p.text = "Deliverables for Review-III"
p.font.bold = True
p.font.size = Pt(14)
p.font.color.rgb = COLOR_ACCENT

next_items = [
    "Model Training & Convergence: Complete training on Celeb-DF v2 and FakeAVCeleb audio-visual sets.",
    "Late-Fusion Calibration: Optimize ensemble voting weights to balance False Acceptance & False Rejection.",
    "TFLite Quantization: Compress models to INT8 (<25 MB footprint) for sub-50ms smartphone inference.",
    "Live Video Testing: Validate real-time screen capture on active video calls (Zoom, WhatsApp).",
    "End-to-End System Evaluation: Measure AUC, Accuracy, EER, and frame latency across devices.",
    "Final Documentation: Project dissertation report, user manual, and IEEE conference paper submission."
]
for item in next_items:
    p = tf_c2.add_paragraph()
    p.text = f"➔  {item}"
    p.font.size = Pt(10.5)
    p.font.color.rgb = COLOR_TEXT_DARK
    p.space_before = Pt(8)

# Save presentation
output_path = "TrueFrame_X_Review_2_Presentation.pptx"
prs.save(output_path)
print(f"Review 2 presentation saved successfully to {output_path} with {len(prs.slides)} slides!")
