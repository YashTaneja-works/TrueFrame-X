"""
build_external_ppt.py - External Project Presentation (31 Oct 2026) built ON the department template
("Sample PPT for External Project Presentation.pptx"): same title slide, same 8-section Outline, Times New Roman.
Written for an external examiner who knows nothing about the project: story first, evidence second, screenshots marked.

    python docs/report_tools/build_external_ppt.py     (needs analysis_results.json from analysis_curves.py)
"""

import copy
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

import deck_lib as L
from deck_lib import S, text, rect, label, panel, tile, table, flow, bar_chart, xy_chart, screenshot, arrow

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TEMPLATE = ROOT / "Sample PPT for External Project Presentation.pptx"
OUT = ROOT / "docs" / "presentations" / "TrueFrame_X_External_Presentation_Final.pptx"
AN = json.loads((HERE / "analysis_results.json").read_text(encoding="utf-8"))

NAVY, RED, GREEN = RGBColor(0x1F, 0x3A, 0x5F), RGBColor(0xB0, 0x2A, 0x2A), RGBColor(0x2E, 0x7D, 0x32)
INK, MUTED, CARD, LINE = RGBColor(0x22, 0x22, 0x22), RGBColor(0x5A, 0x63, 0x70), RGBColor(0xEE, 0xF2, 0xF7), RGBColor(0xC5, 0xCF, 0xDB)
BLUE, GREY, AMBER = RGBColor(0x2B, 0x5F, 0xA8), RGBColor(0x9A, 0xA5, 0xB5), RGBColor(0xC7, 0x7C, 0x0E)
L.init(font="Times New Roman", navy=NAVY, red=RED, ink=INK, muted=MUTED, line=LINE, soft=CARD, green=GREEN, blue=BLUE, amber=AMBER)
Y, P, H = "Yash", "Pravesh", "Harshit"

prs = Presentation(str(TEMPLATE))
SLIDE_NO = [s for s in prs.slides[1].shapes if s.name.startswith("Slide Number")][0]._element
TALK = []


def new_slide(title, size=32):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = title
    for p in s.shapes.title.text_frame.paragraphs:
        for r in p.runs:
            r.font.name, r.font.size, r.font.bold, r.font.color.rgb = "Times New Roman", Pt(size), True, NAVY
    s.shapes._spTree.append(copy.deepcopy(SLIDE_NO))
    return s


def add(slide, title, who, note):
    L.notes(slide, who, note)
    TALK.append((title, who, note))


def pct(v):
    return f"{v:.0f}%"


# ── 1. Title (template slide, edited in place) ───────────────────────────────
s1 = prs.slides[0]
runs = s1.shapes[0].text_frame.paragraphs[0].runs
runs[4].text = "“TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms”"
runs[7].text = "Yash Taneja (70022300516) – B328"
runs[8].text = "Pravesh Jain (70022300529) – B329"
runs[9].text = "Harshit Jain (70022300445) – B309"
runs[12].text = "Dr. Naziya Hussain"
for r in runs:
    r.font.size = Pt(18)
dept = [sh for sh in s1.shapes if sh.name == "TextBox 5"][0].text_frame.paragraphs
dept[1].runs[0].text = "Department of Computer Engineering"
dept[2].runs[0].text = "SVKM’S, NMIMS, MPSTME, Shirpur Campus"
add(s1, "Title", Y, "Good morning. We are Yash, Pravesh and Harshit, guided by Dr. Naziya Hussain. TrueFrame-X is a system that tells you whether a short video on your phone is a real person or a deepfake. We will tell the story in order: the problem, what others did, what we built, what went wrong when we tested it for real, and how we fixed it.")

# ── 2. Outline: untouched template slide ─────────────────────────────────────
add(prs.slides[1], "Outline", Y, "The outline follows the department format: objective, literature survey, problem statement, solution, implementation, result analysis, conclusions and references. We have added a short plain-language background so everyone is on the same page.")

# ── 3. Objective ─────────────────────────────────────────────────────────────
s = new_slide("Objective of Project")
rect(s, 0.5, 1.4, 9.0, 5.35, CARD, LINE)
text(s, 0.7, 1.55, 8.6, 5.1, [
    ("Build TrueFrame-X: a real-time system that checks whether a short video on a phone (Instagram Reels, YouTube Shorts) contains a face deepfake or is fully AI-generated.", dict(size=18, bullet=True, after=12)),
    ("Detect face-swap deepfakes with a generalising vision model (OpenCLIP ViT-L/14) trained on 8 public and in-house data sources.", dict(size=18, bullet=True, after=12)),
    ("Detect fully AI-generated video (Sora, Veo, Kling style) with a whole-frame probe that needs no face.", dict(size=18, bullet=True, after=12)),
    ("Explain every verdict with a Grad-CAM heatmap and a calibrated REAL / UNCERTAIN / DEEPFAKE decision for each reel.", dict(size=18, bullet=True, after=12)),
    ("Deliver it end to end: Android screen-capture app, GPU backend, web monitoring dashboard and a user feedback loop.", dict(size=18, bullet=True, after=12)),
])
add(s, "Objective", Y, "Our objective in one sentence: check short videos on a phone for face deepfakes and for fully AI-generated video, explain the verdict, and ship it as a working app, backend and dashboard.")

# ── 4. Background for a non-specialist ───────────────────────────────────────
s = new_slide("Background in 60 Seconds", 32)
for i, (t, b, col) in enumerate([
        ("Face-swap deepfake", "A real video where one person's face is replaced by another's. Edges, skin tone and lighting can leave tiny traces. Example tools: older face-swap apps.", NAVY),
        ("Fully AI-generated video", "Every pixel is created by a generator (Sora, Veo, Kling style). There is no swap boundary, so face-only detectors cannot see it.", RED),
        ("Why a phone is hard", "Reels are re-compressed, resized and filtered before you see them. Compression erases many of the tiny traces a detector depends on.", GREEN)]):
    x = 0.4 + i * 3.1
    label(s, x, 1.4, 2.95, 0.6, t, fill=col, tsize=16)
    rect(s, x, 2.0, 2.95, 2.55, S["card"], col, lw=1.6)
    text(s, x + 0.1, 2.1, 2.75, 2.4, [(b, dict(size=14))])
text(s, 0.4, 4.75, 9.2, 0.4, [("Words we use", dict(size=15, bold=True, color=NAVY))])
table(s, 0.4, 5.2, 9.2, [2.2, 7.0], [
    ["AUC", "How well scores rank fakes above reals; 1.0 is perfect, 0.5 is guessing"],
    ["Reel", "One short vertical video; the app gives one verdict per reel"],
    ["Grad-CAM", "A heatmap showing which part of the face drove the decision"],
], size=13, row_h=0.45)
add(s, "Background", Y, "A quick primer so every term is clear. A face-swap deepfake puts one person's face on another's video. A fully AI-generated video is created from scratch, so there is nothing to find at the edge of a face. And phone video is hard because apps compress it, which wipes out tiny traces. We also define AUC, reel and Grad-CAM because we use them throughout.")

# ── 5. Literature survey: findings and gaps ──────────────────────────────────
s = new_slide("Literature Survey")
label(s, 0.5, 1.35, 4.35, 0.5, "Key findings", fill=NAVY, tsize=18)
text(s, 0.5, 1.95, 4.35, 4.9, [
    ("CNN and transformer detectors reach 90-98% accuracy on the dataset they were built for (14 studies in our literature review paper).", dict(size=17, bullet=True, after=9)),
    ("Frequency cues (FFT / DCT) expose GAN up-sampling grids but are fragile under video compression.", dict(size=17, bullet=True, after=9)),
    ("Large pretrained models such as CLIP generalise better; tuning only LayerNorms (GenD, 2026) or a residual subspace (Effort, 2025) keeps their priors.", dict(size=17, bullet=True, after=9)),
    ("Grad-CAM gives visual evidence for a verdict instead of a bare score.", dict(size=17, bullet=True, after=9))])
label(s, 5.15, 1.35, 4.35, 0.5, "Gaps this project targets", fill=RED, tsize=18)
text(s, 5.15, 1.95, 4.35, 4.9, [
    ("Benchmarks use clean video; phone reels are re-compressed, re-scaled and filtered.", dict(size=17, bullet=True, after=9)),
    ("Most detectors give one score per frame; none decides per reel.", dict(size=17, bullet=True, after=9)),
    ("Few systems run on a phone's live screen end to end.", dict(size=17, bullet=True, after=9)),
    ("Voice-over fakes (real face, AI voice) escape any visual detector; we state this limit openly.", dict(size=17, bullet=True, after=9))])
add(s, "Literature survey", Y, "From our literature review paper: detectors score above 90% on their own datasets, frequency cues break under compression, big pretrained models generalise better, and heatmaps give evidence. The gaps on the right are what we target, especially clean-benchmark bias and the lack of per-reel decisions.")

# ── 7-8. Paper matrix (numbering = reference slide) ──────────────────────────
MATRIX = [
    ["Ref", "Paper (venue, year)", "Method", "Key contribution", "Limitation"],
    ["[1]", "Celeb-DF, Li et al. (CVPR 2020)", "Benchmark dataset", "5.6k high-quality fake videos", "Visual only; no audio"],
    ["[2]", "EfficientNet + ViT, Coccomini et al. (2022)", "Hybrid CNN + transformer", "Strong video deepfake detection", "Heavy compute"],
    ["[3]", "FakeAVCeleb, Khalid et al. (NeurIPS 2021)", "Audio-visual dataset", "Cloned-voice + lip-sync fakes", "Small identity pool"],
    ["[4]", "Explainable deepfake detection, Bammey et al. (IEEE Access 2023)", "Grad-CAM localisation", "Heatmaps on forged regions", "Static images, not live streams"],
    ["[5]", "Edge-based detection, Patel et al. (IEEE Access 2024)", "Quantized EfficientNet", "Real-time edge execution", "Single modality"],
    ["[6]", "Frequency analysis, Frank et al. (ICML 2020)", "DCT spectrum", "GANs leave grid signatures", "Breaks under compression"],
]
MATRIX2 = [
    ["Ref", "Paper (venue, year)", "Method", "Key contribution", "Limitation"],
    ["[9]", "F3-Net, Qian et al. (ECCV 2020)", "Frequency-aware network", "Mines low and high frequency cues", "Complex dual-stream training"],
    ["[13]", "Face X-Ray, Li et al. (CVPR 2020)", "Blending-boundary detection", "Generalises without knowing the generator", "Weak on fully synthetic faces"],
    ["[20]", "FaceForensics++, Rossler et al. (ICCV 2019)", "Benchmark dataset", "4 manipulation methods, 3 compression levels", "Older face-swap tools"],
    ["-", "CLIP, Radford et al. (ICML 2021)", "Image-text pretraining", "Transferable visual features", "Not forensic-specific"],
    ["-", "UnivFD, Ojha et al. (CVPR 2023)", "Frozen CLIP + linear probe", "Detects unseen generators", "Coarse; image level"],
    ["[35]", "GenD, Yermakov et al. (WACV 2026)", "LayerNorm-tuned CLIP", "Cross-benchmark generalisation", "Clean benchmark video"],
]
s = new_slide("Literature Survey: Paper Matrix (1/2)", 28)
table(s, 0.35, 1.35, 9.3, [0.45, 2.45, 1.75, 2.45, 2.2], MATRIX, size=12, row_h=0.72)
add(s, "Paper matrix 1", Y, "Part one of the paper matrix: the three benchmark datasets we use, FakeAVCeleb, a hybrid CNN-transformer and frequency analysis. Each row ends with the limitation we had to design around.")
s = new_slide("Literature Survey: Paper Matrix (2/2)", 28)
table(s, 0.35, 1.35, 9.3, [0.45, 2.45, 1.75, 2.45, 2.2], MATRIX2, size=12, row_h=0.72)
add(s, "Paper matrix 2", Y, "Part two: boundary and frequency methods, then the foundation-model papers - CLIP, the universal fake detector and GenD - which are the basis of our final face model, and Grad-CAM for explanations.")

s = new_slide("Literature Survey: Paper Matrix (3/3), Latest References", 26)
text(s, 0.4, 1.2, 9.2, 0.5, [("The three latest references (2025-2026) and what each gave our project.", dict(size=14))])
table(s, 0.3, 1.75, 9.4, [0.5, 2.9, 1.7, 1.7, 2.6], [
    ["Ref", "Paper (venue, year)", "Method", "Key contribution", "What it gave TrueFrame-X"],
    ["[28]", "ViT-Xplain, transparent deepfake detector for consumer electronics (IEEE Trans. Consumer Electronics, 2026)", "Vision transformer + attention + explainable AI", "Transparent verdicts on everyday devices", "Explainable output: Grad-CAM evidence and a 3-state verdict instead of a bare number"],
    ["[29]", "EVDO, deepfake detection through optical flow and temporal-spatial analysis (IEEE Access, vol. 13, 2025)", "Optical flow + temporal-spatial features", "Uses motion across frames, not single frames", "Temporal evidence: our per-reel majority vote over frames; a temporal model is future work"],
    ["[30]", "FakeRadar, probing forgery outliers to detect unknown deepfake videos (IEEE/CVF ICCV, 2025)", "Forgery-outlier probing", "Targets forgeries never seen in training", "Why we moved to a CLIP foundation model aimed at unseen fakes"],
], size=12, row_h=1.3)
add(s, "Paper matrix 3 - latest references", Y, "Part three of the paper matrix: our three latest references. ViT-Xplain shows explainable output for everyday devices, which is why we show a heatmap and a three-state verdict. EVDO uses temporal evidence across frames, matching our per-reel vote. FakeRadar targets forgeries never seen in training, which is why we use a CLIP foundation model.")

s = new_slide("Paper Matrix (4/4): Newest References", 28)
text(s, 0.4, 1.2, 9.2, 0.5, [("Four more recent references (2024-2025) added after the interim review, and what each gave our project.", dict(size=14))])
table(s, 0.3, 1.75, 9.4, [0.5, 2.7, 1.7, 1.9, 2.6], [
    ["Ref", "Paper (venue, year)", "Method", "Key contribution", "What it gave TrueFrame-X"],
    ["[31]", "Raising the Bar of AI-generated Image Detection with CLIP, Cozzolino et al. (CVPR Workshops, 2024)", "CLIP ViT-L/14 features + light classifier", "About +6% AUC on unseen generators, +13% robustness to re-compression", "Why the AI-video probe is a frozen CLIP backbone with a tiny head"],
    ["[32]", "DeMamba: AI-Generated Video Detection on Million-Scale GenVideo Benchmark, Chen et al. (arXiv, 2024)", "Detail Mamba, spatio-temporal", "1.08M generated + 1.22M real videos", "Separate whole-video AI branch; temporal model kept as future work"],
    ["[33]", "Orthogonal Subspace Decomposition for Generalizable AI-Generated Image Detection (Effort), Yan et al. (ICML, 2025)", "SVD: freeze principal, adapt residual", "Adapt little, keep pre-trained knowledge", "Basis for v6.1: only the last 2 blocks tuned, at a low rate"],
    ["[34]", "Deepfake-Eval-2024: In-the-Wild Benchmark of Deepfakes, Chandra et al. (arXiv, 2025)", "Benchmark, 88 websites", "Open-source detectors lose about 50% AUC on in-the-wild video", "Independent proof of our benchmark-to-phone gap; reel-level, phone-like evaluation"],
], size=11, row_h=0.95)
add(s, "Paper matrix 4 - newest references", Y, "Part four: four newer references added after the interim review. Cozzolino shows a frozen CLIP backbone with a very small trained head generalises to unseen generators, which is our AI-video probe. DeMamba gives a million-scale video benchmark and a temporal detector; we keep a temporal model as future work. Effort adapts only a small part of a pretrained model, which is why version 6.1 tunes just the last two blocks. Deepfake-Eval-2024 reports that open-source detectors lose about half of their AUC on in-the-wild video, the same collapse we measured on phone video.")

# ── 9. Literature review paper data ──────────────────────────────────────────
lr = [("Zhou 2021 (audio-visual)", 98.5), ("Ali 2023 (audio)", 98.1), ("Qian 2020 (frequency)", 97.5), ("Haliassos 2021 (lip-sync)", 97.3),
      ("Cao 2022 (spatial)", 97.1), ("Gu 2022 (temporal)", 96.8), ("Sun 2022 (contrastive)", 96.5), ("Zheng 2021 (temporal)", 96.0),
      ("Dong 2022 (audio)", 95.5), ("Liu 2021 (frequency)", 95.4), ("Chugh 2020 (audio-visual)", 94.2), ("Bammey 2023 (explainable)", 93.0),
      ("Coccomini 2022 (hybrid)", 92.5), ("Patel 2024 (edge)", 90.2)]
s = new_slide("What the Literature Reports", 30)
bar_chart(s, 0.3, 1.25, 6.1, 5.6, [n for n, _ in lr][::-1], {"Accuracy": [v for _, v in lr][::-1]}, [BLUE], title="Accuracy each paper reports on its own dataset (%)", fmt="0.0",
          vmin=85, vmax=100, horizontal=True, point_colors=[RED if ("explainable" in n or "edge" in n) else BLUE for n, _ in lr][::-1], size=10, gap=35)
panel(s, 6.55, 1.25, 3.05, 2.4, "Reading the chart", ["14 studies, mean 95.6%.", "The two on explainability and edge (red) report 93.0% and 90.2%."], size=12)
panel(s, 6.55, 3.8, 3.05, 3.0, "The gap", ["Each paper uses its own clean dataset, so the numbers do not compare directly.", "None tests re-compressed phone video."], size=12, border=RED)
text(s, 0.4, 6.95, 9.0, 0.35, [("Source: our Literature Review paper, comparison table.", dict(size=10, color=MUTED, italic=True))])
add(s, "What the literature reports", Y, "This chart is from the comparison table of our literature review paper. Every study reports above 90% on its own dataset. The two red bars are the explainable and edge papers, below the mean - an accuracy versus deployability trade-off we wanted to break. And none was tested on phone video.")

# ── 10. Problem statement ────────────────────────────────────────────────────
s = new_slide("Problem Statement")
text(s, 0.5, 1.3, 9.0, 1.3, [("Deepfake detectors that score above 95% on benchmark videos fall to near chance on the video a phone actually shows: re-compressed, re-scaled, filtered short-form reels.", dict(size=17, bold=False)),
                              ("How can face deepfakes and AI-generated video be detected in real time from a phone's live screen, reliably enough to reach at least 80% reel-level accuracy?", dict(size=17, bold=True, color=NAVY))])
bar_chart(s, 0.5, 2.85, 5.6, 3.7, ["Clean benchmark videos (AUC)", "Social-media videos, SocialDF (accuracy)", "First live phone trials (30-40%)"], {"%": [98.3, 30.5, 35]}, [BLUE],
          title="Same model, three environments (%)", fmt="0", vmin=0, vmax=110, point_colors=[GREEN, RED, RED], size=11, gap=45)
panel(s, 6.3, 2.85, 3.3, 3.7, "Why it matters", ["A false accusation of a real reel destroys trust.", "A missed fake defeats the purpose.", "A bare number gives no evidence."], size=13, border=RED)
text(s, 0.5, 6.6, 5.6, 0.4, [("Third bar plotted at the midpoint of the observed 30-40% range.", dict(size=10, color=MUTED, italic=True))])
add(s, "Problem statement", Y, "Here is the problem. The same model scores 98.3% AUC on clean benchmarks but 30.5% accuracy on social-media video and 30-40% in our first live trials. Our research question: can we reach at least 80% reel-level accuracy, in real time, from a phone?")

# ── 11. Limitations of existing solutions ────────────────────────────────────
s = new_slide("Limitations of Existing Solutions", 30)
table(s, 0.35, 1.35, 9.3, [2.0, 3.3, 4.0], [
    ["Gap", "Existing limitation", "TrueFrame-X approach"],
    ["Benchmark-only training", "Clean video and older fakes; fails on phone video", "Train on phone-channel simulated video and real reels"],
    ["Frame-by-frame scores", "Noisy: one reel swings 0.09 to 0.99 between frames", "Track the same person; majority vote over a reel"],
    ["Black-box output", "A single real / fake number", "Grad-CAM heatmap and a 3-state verdict"],
    ["Offline batch tools", "Upload a file, wait for a report", "Android foreground capture, about 0.3 s per frame on a GPU"],
    ["One-size threshold", "Tuned on celebrity benchmarks", "Threshold chosen on reel-like validation videos"],
], size=14, row_h=0.85)
add(s, "Limitations of existing solutions", Y, "Each row is a limitation of today's solutions and our matching answer: phone-channel training, per-reel voting, heatmap evidence, a live capture client, and thresholds chosen on reel-like validation data.")

# ── 12. Proposed solution ────────────────────────────────────────────────────
s = new_slide("Proposed Solution")
flow(s, 1.4, [("1. Capture", "Phone screen, 1 frame/s"), ("2. Gate", "Face finder, quality check"), ("3. Detect", "Face model + AI-video probe"), ("4. Decide", "Reel majority vote"), ("5. Explain", "Heatmap + alert")],
     x0=0.45, total=9.1, h=1.15, tsize=15, bsize=12)
for i, (t, b) in enumerate([("Generalising backbone", "OpenCLIP ViT-L/14 with LayerNorm and last-block tuning keeps pretrained knowledge while adapting to forgery cues."),
                            ("Train on the phone channel", "Academic videos are re-encoded the way a phone shows them (x264, upscale, JPEG q92) so compression is no longer a shortcut for REAL."),
                            ("Decide per reel", "The same face is followed across frames and a reel is called by the majority of its clean frames, not by single noisy frames.")]):
    y = 2.95 + i * 1.3
    rect(s, 0.5, y, 9.0, 1.15, CARD, LINE)
    text(s, 0.65, y + 0.08, 2.6, 1.0, [(t, dict(size=17, bold=True, color=NAVY))], anchor=MSO_ANCHOR.MIDDLE)
    text(s, 3.3, y + 0.08, 6.1, 1.0, [(b, dict(size=14))], anchor=MSO_ANCHOR.MIDDLE)
add(s, "Proposed solution", P, "Our idea is three moves. One: a generalising backbone, a CLIP vision transformer. Two: train it on video that looks the way phone video looks. Three: decide per reel, by vote, instead of trusting single frames. The five-step chain on top is what runs every second on the phone's captured screen.")

# ── 13. Architecture / ecosystem ─────────────────────────────────────────────
s = new_slide("System Architecture", 30)
label(s, 0.3, 1.3, 2.3, 0.5, "Android device", fill=NAVY, tsize=15)
for i, (t, b) in enumerate([("Reels / Shorts", "any video app"), ("MediaProjection", "foreground service"), ("1 fps JPEG q92", "up to 1080 px wide"), ("Alert overlay", "verdict + feedback")]):
    label(s, 0.3, 1.95 + i * 1.18, 2.3, 0.95, t, b, fill=CARD, tcolor=NAVY, bcolor=INK, tsize=14, bsize=12, line=LINE)
arrow(s, 2.6, 2.4, 3.1, 2.4)
label(s, 3.1, 1.3, 4.1, 0.5, "FastAPI backend (CUDA GPU)", fill=NAVY, tsize=15)
for i, t in enumerate(["Quality gate + MTCNN face finder + tracker", "Face-deepfake model: OpenCLIP ViT-L/14 (mirror averaging)", "Whole-frame AI-video probe (CLIP ViT-B/16)",
                       "FFT + skin / seam analysers, Grad-CAM", "Reel consensus: scroll detector + majority vote"]):
    label(s, 3.1, 1.95 + i * 0.95, 4.1, 0.78, t, fill=CARD, tcolor=NAVY, tsize=13, line=LINE)
    if i < 4:
        arrow(s, 5.15, 2.73 + i * 0.95, 5.15, 2.9 + i * 0.95, width=1.5)
arrow(s, 7.2, 1.55, 7.7, 1.55)
label(s, 7.7, 1.3, 1.95, 0.5, "Storage + UI", fill=NAVY, tsize=15)
label(s, 7.7, 1.95, 1.95, 1.2, "SQLite (WAL)", "audit log, feedback queue", fill=CARD, tcolor=NAVY, bcolor=INK, tsize=14, bsize=12, line=LINE)
label(s, 7.7, 3.35, 1.95, 1.2, "React dashboard", "live feed, KPIs, feedback", fill=RED, tsize=14, bsize=12)
label(s, 7.7, 4.75, 1.95, 1.2, "X-API-Key + ngrok", "secured public link", fill=CARD, tcolor=NAVY, bcolor=INK, tsize=14, bsize=12, line=LINE)
text(s, 0.3, 6.65, 9.3, 0.5, [("Seven layers in the Black Book: capture, ingestion, face extraction, dual-branch engine, decision, explainability, edge UI + storage.", dict(size=11, color=MUTED, italic=True))])
add(s, "System architecture", P, "Left to right. The Android phone captures the screen once a second as a JPEG. The FastAPI backend, on a GPU, finds faces, runs the two models, takes a per-reel vote and creates a heatmap. Results go back to the phone as an alert, and into a database that feeds the web dashboard in red, which we show shortly.")

# ── 14. Detection pipeline and decision logic ────────────────────────────────
s = new_slide("Detection Pipeline and Decision Logic", 28)
text(s, 0.4, 1.3, 4.7, 5.4, [
    ("Per frame", dict(size=19, bold=True, color=NAVY)),
    ("Quality gate: face size, blur, detector confidence.", dict(size=15, bullet=True)),
    ("Follow the same person across frames (overlap with the previous face).", dict(size=15, bullet=True)),
    ("The face model gives a fake probability, averaged with its mirror image.", dict(size=15, bullet=True)),
    ("An authentic-face rule stops the AI-video probe from overriding a verified real face.", dict(size=15, bullet=True)),
    ("Per reel", dict(size=19, bold=True, color=NAVY)),
    ("The scroll detector finds where one reel ends and the next begins.", dict(size=15, bullet=True)),
    ("DEEPFAKE when at least 50% of clean frames are flagged, REAL when few are, otherwise UNCERTAIN.", dict(size=15, bullet=True))])
table(s, 5.3, 1.4, 4.35, [2.4, 1.95], [["Setting", "Final value"], ["Frame threshold (raw probability)", "0.42"], ["Reel flag ratio", "50% of clean frames"], ["Video scan flag level", "70% score, 70% of frames"],
                                      ["AI-generated flag level", "85%"], ["Min. face size / blur gate", "120 px / 3.0"], ["Latency per frame", "0.15 s model; 0.25-0.32 s end to end"]], size=13, row_h=0.6)
text(s, 5.3, 5.75, 4.35, 1.0, [("Thresholds were chosen on validation videos, never on test videos.", dict(size=12, color=MUTED))])
add(s, "Pipeline and decision logic", P, "Per frame: a quality gate, person tracking, the face model, and a rule that a verified real face cannot be overridden by the AI probe. Per reel: a vote across clean frames. The table lists every final setting, all chosen on validation videos.")

# ── 15. Implementation: Android app ──────────────────────────────────────────
s = new_slide("Implementation: Android Application", 30)
screenshot(s, 0.4, 1.3, 2.25, 4.6, 1, "Live monitoring: floating pill over Instagram / YouTube")
screenshot(s, 2.8, 1.3, 2.25, 4.6, 2, "Deepfake alert + 'Was this right?' card")
screenshot(s, 5.2, 1.3, 2.25, 4.6, 3, "Photo / Video analyzer + Grad-CAM result")
text(s, 7.6, 1.3, 2.05, 4.7, [("What the app does", dict(size=14, bold=True, color=NAVY)), ("Flutter UI + native Kotlin foreground service", dict(size=12, bullet=True)), ("MediaProjection screen capture, 1 frame per second", dict(size=12, bullet=True)),
                              ("Floating status pill and heads-up alerts", dict(size=12, bullet=True)), ("Every result: 'an estimate, not proof'", dict(size=12, bullet=True))])
text(s, 0.4, 6.05, 9.2, 0.9, [("Static analysis clean (flutter analyze: no issues); APK TrueFrame-X_v1.5_Release.", dict(size=12, color=MUTED))])
add(s, "Implementation - Android app", H, "This is what a user sees. Screen one: the app watches Instagram and shows a small pill. Screen two: a deepfake alert, with a card asking whether the verdict was right. Screen three: a photo or video analyzer with the attention heatmap and a clear note that every result is an estimate, not proof.")

# ── 16. Implementation: Backend ──────────────────────────────────────────────
s = new_slide("Implementation: FastAPI Backend", 30)
table(s, 0.35, 1.3, 5.2, [2.1, 3.1], [["Endpoint (/api/v1)", "Purpose"], ["/detect, /detect/upload", "Score one frame or an uploaded image"], ["/detect/batch", "Score several frames at once"], ["/analyze/video", "Score a whole video"],
                                     ["/history, /metrics", "Audit log and KPIs for the dashboard"], ["/feedback", "Store user corrections + media"]], size=12, row_h=0.52)
bar_chart(s, 5.7, 1.3, 3.95, 3.3, ["Model time", "End to end (low)", "End to end (high)"], {"Seconds per frame": [0.15, 0.25, 0.32]}, [BLUE], title="Latency per frame (s)", fmt="0.00", vmin=0, vmax=0.4, size=11, gap=50)
screenshot(s, 0.35, 4.6, 4.0, 2.25, 4, "Terminal: backend running, or the /docs OpenAPI page")
panel(s, 4.5, 4.75, 5.15, 2.1, "Engineering notes", ["PyTorch + OpenCLIP, fp16, on an RTX 3050 Ti laptop GPU (4 GB).", "X-API-Key authentication; SQLite (WAL) audit log.", "15 automated tests pass."], size=12)
add(s, "Implementation - backend", P, "The backend is a documented REST API. A frame costs about 0.15 seconds of model time and 0.25 to 0.32 seconds end to end on a 4 GB laptop GPU, so one frame per second is comfortable. It is secured with an API key and logs every detection. The screenshot slot is for the running terminal or the OpenAPI docs page.")

# ── 17. Implementation: Web dashboard ────────────────────────────────────────
s = new_slide("Implementation: Web Monitoring Dashboard", 28)
screenshot(s, 0.4, 1.3, 5.6, 3.1, 5, "Dashboard: live detection feed + confidence KPIs")
screenshot(s, 0.4, 4.55, 5.6, 2.3, 6, "Dashboard: feedback / retraining queue with saved media")
panel(s, 6.2, 1.3, 3.4, 5.55, "What the dashboard gives", ["Live feed of every detection the phones send.", "Confidence distribution and model KPIs.", "Feedback queue: every 'Wrong' report with its media and Grad-CAM evidence.", "Served by the backend at /dashboard; built with React + Vite.", "Lets a reviewer audit the system without touching the phone."], size=13, border=RED)
add(s, "Implementation - dashboard", H, "The dashboard is the monitoring side of the ecosystem. It shows every detection the phones send, confidence distributions and KPIs, and a feedback queue with the saved media, so a reviewer can audit the system. It is served by the same backend and built with React and Vite. Paste the two dashboard screenshots in the marked slots.")

# ── 18. Datasets ─────────────────────────────────────────────────────────────
s = new_slide("Datasets and Training Setup", 30)
dsn = ["FakeAVCeleb", "Google DFD", "FF++ c23", "Celeb-DF v2", "DFDC", "Phone-channel crops", "Kinetics faces", "Instagram reels", "Own clips"]
dsv = [66.2, 26.4, 22.4, 18.5, 9.0, 6.1, 3.7, 2.6, 1.8]
bar_chart(s, 0.3, 1.3, 5.6, 5.0, dsn[::-1], {"Training crops (thousands)": dsv[::-1]}, [BLUE], title="Training crops by source (thousands)", fmt="0.0", horizontal=True, size=11, gap=35, vmin=0, vmax=80)
text(s, 6.1, 1.3, 3.55, 5.4, [("Training recipe", dict(size=17, bold=True, color=NAVY)), ("OpenCLIP ViT-L/14, fp16, gradient checkpointing on 4 GB.", dict(size=13, bullet=True)),
                              ("v6: LayerNorms + head only (103k of 304M weights).", dict(size=13, bullet=True)), ("v6.1: last 2 blocks also tuned at a low rate, phone-channel crops, re-chosen threshold. v6.2 (deployed): + feedback reels.", dict(size=13, bullet=True)),
                              ("Phone-like sources weighted up; split by identity or video.", dict(size=13, bullet=True)), ("Epoch and threshold chosen on validation videos.", dict(size=13, bullet=True))])
add(s, "Datasets", P, "About 155 thousand training crops from eight sources. The short bars are the phone-like ones - reels, our own clips and phone-channel crops - and we weighted them up. Splits are by person or video, so no one appears in both training and test.")

# ── 19-23. Results story ─────────────────────────────────────────────────────
s = new_slide("Result Analysis: Act 1, the Paper Baseline", 28)
bar_chart(s, 0.3, 1.3, 5.6, 3.7, ["Celeb-DF v2 (trained on it)", "FaceForensics++ (unseen)", "SocialDF reels (unseen)"], {"AUC": [0.968, 0.634, 0.390]}, [BLUE], title="EfficientNet-B4 baseline: AUC", fmt="0.000", vmin=0, vmax=1.1,
          point_colors=[GREEN, AMBER, RED], size=11, gap=45)
panel(s, 6.1, 1.3, 3.55, 3.7, "Phase I (Black Book Ch. 4)", ["96.72% validation accuracy, best epoch 18.", "True-real 95.8%, true-fake 93.9%.", "AUC 0.968: reproduces our implementation paper."], size=13)
panel(s, 0.4, 5.2, 9.2, 1.65, "Phase II: the surprise", ["On a different dataset the same model fell to 0.634; on real Instagram reels to 0.390, worse than guessing: it had learned the dataset, not deepfakes."], size=13, border=RED)
add(s, "Act 1 - baseline", Y, "Act one. We reproduced our paper: EfficientNet-B4 reaches 96.72% on Celeb-DF. Then we tested on data it had never seen: 0.634 on FaceForensics, and 0.390 on real Instagram reels - worse than guessing. It learned the dataset, not deepfakes. That finding drove the redesign.")

s = new_slide("Result Analysis: Act 2, a Foundation Model", 28)
bar_chart(s, 0.3, 1.3, 6.0, 4.3, ["FaceForensics++ AUC", "SocialDF (in the wild) AUC"], {"EfficientNet-B4 (paper)": [0.634, 0.390], "CLIP ViT-L/14 v0": [0.904, 0.619], "CLIP ViT-L/14 v6": [0.907, 0.834]},
          [GREY, BLUE, GREEN], title="Held-out video AUC, milestone models", fmt="0.00", vmin=0, vmax=1.1, size=11, gap=60)
panel(s, 6.5, 1.3, 3.15, 4.3, "Why CLIP", ["Learned from 400M image-text pairs; survives compression better.", "GenD (2025): tune only LayerNorms + head, so it does not forget.", "103k of 304M weights trained."], size=12)
text(s, 0.4, 5.75, 9.2, 1.2, [("Only milestone models are shown; intermediate stepping-stone runs are in the project hand-off notes. Sources: Black Book Ch. 4, model logs.", dict(size=11, color=MUTED, italic=True))])
add(s, "Act 2 - foundation model", Y, "Act two. We swapped the CNN for a CLIP vision transformer and trained only its LayerNorms and a small head. FaceForensics AUC rose from 0.63 to 0.91, and in-the-wild social AUC from 0.39 to 0.83. We only show milestone models - the stepping-stone runs in between are documented in our hand-off notes.")

s = new_slide("Result Analysis: Act 3, Benchmark Champion", 28)
bar_chart(s, 0.3, 1.3, 5.8, 3.9, ["Celeb-DF", "DFDC", "Google DFD", "FF++", "SocialDF", "Own (n=13)"], {"AUC": [0.989, 0.981, 0.971, 0.907, 0.834, 0.733]}, [BLUE], title="Held-out video AUC by source (v6)", fmt="0.000", vmin=0.5, vmax=1.0,
          point_colors=[GREEN, GREEN, GREEN, BLUE, RED, RED], size=11, gap=45)
for i, (k, v) in enumerate([("98.3%", "overall AUC, 5,263 videos"), ("94.8%", "accuracy"), ("94.9%", "fakes caught"), ("6.6%", "real flagged")]):
    tile(s, 6.3 + (i % 2) * 1.7, 1.3 + (i // 2) * 1.45, 1.6, 1.35, k, v, bsize=24)
panel(s, 6.3, 4.3, 3.35, 0.95, "Caution", ["Clean videos overstate phone accuracy."], size=12, border=RED)
panel(s, 0.4, 5.4, 9.25, 1.5, "The warning sign", ["SocialDF AUC 0.83, yet only 16% of its fakes were caught at the shipped threshold (accuracy 30.5%).", "About 45% of its 'fake' crops are real faces with AI voice-over: no visual model can see those."], size=12, border=RED)
add(s, "Act 3 - benchmark champion", Y, "Act three: on benchmarks, our v6 model looks excellent - 0.983 AUC over 5,263 held-out videos, 94.9% of fakes caught, 6.6% of real flagged. But the social-media bar is lower, and at our shipped threshold only 16% of those fakes were caught. About 45% of that set is voice-over fakes with real faces, which no visual model can detect.")

s = new_slide("Result Analysis: Act 4, the Live Phone Reality", 26)
rect(s, 0.4, 1.3, 3.0, 2.3, CARD, RED, lw=2)
text(s, 0.4, 1.4, 3.0, 1.0, [("30-40%", dict(size=40, bold=True, color=RED, align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.5, 2.5, 2.8, 1.0, [("accuracy in first live phone trials, against 90%+ on benchmarks", dict(size=13, align=PP_ALIGN.CENTER))])
screenshot(s, 3.55, 1.3, 3.0, 2.3, 7, "In-app example: a real reel wrongly marked deepfake")
panel(s, 6.7, 1.3, 2.95, 2.3, "In the log", ["One reel's frame score swung between 0.09 and 0.99.", "7 of 24 wrongly flagged real frames were tiny avatars (28-87 px)."], size=12, border=RED)
text(s, 0.4, 3.75, 9.2, 0.4, [("Four causes, found by reading our own code and data", dict(size=16, bold=True, color=NAVY))])
for i, (t, b) in enumerate([("Compression shortcut", "Compressed look correlated with REAL in training: all reels real, all academic fakes clean."), ("Over-strict threshold", "0.65 was tuned for celebrity false alarms and cost recall."),
                            ("Single-frame verdicts", "Two noisy frames could condemn a whole reel."), ("Person flipping", "The largest face won each frame, so two people alternated.")]):
    x = 0.4 + (i % 2) * 4.65
    y = 4.2 + (i // 2) * 1.37
    rect(s, x, y, 4.55, 1.25, S["card"], LINE)
    text(s, x + 0.1, y + 0.05, 4.35, 1.15, [(f"{i + 1}. {t}", dict(size=14, bold=True, color=NAVY, after=3)), (b, dict(size=12))])
add(s, "Act 4 - live reality", H, "Act four, the turning point. On a real phone, accuracy was 30 to 40 percent. We found four causes: the compression shortcut, a threshold tuned for the wrong job, single frames deciding a whole reel, and the app flipping between two people. Each has a fix.")

s = new_slide("Result Analysis: Act 5, Teaching the Phone Channel", 26)
flow(s, 1.3, [("Clean video", "Celeb-DF / FF++"), ("Compress", "x264, CRF 23-35"), ("Upscale", "to 1080 px"), ("JPEG q92", "as the app sends"), ("Crop face", "MTCNN, then train")], x0=0.4, total=9.2, h=0.95, tsize=14, bsize=11)
panel(s, 0.4, 2.45, 4.5, 2.3, "The problem, in plain words", ["Our real training reels were compressed (blocky, soft). Our fake training videos came from clean research datasets.", "So the model learned a shortcut: 'blocky = real, sharp = fake'. On a phone every frame is blocky, so it was fooled."], size=12, border=RED)
screenshot(s, 5.1, 2.45, 4.5, 2.3, 8, "Side by side: original face crop vs phone-channel crop (blocky, soft)")
panel(s, 0.4, 4.9, 4.5, 2.0, "What we did", ["Took the clean real and fake videos and damaged them exactly the way the app's pipeline does.", "Trained on those copies, so real and fake now look equally compressed and the shortcut disappears."], size=12)
for i, (k, v) in enumerate([("2,102", "videos re-encoded"), ("8,926", "phone-like crops"), ("6.1k", "used in training")]):
    tile(s, 5.1 + i * 1.55, 4.9, 1.4, 1.2, k, v, bsize=22)
text(s, 5.1, 6.2, 4.5, 0.7, [("Result: the model must look for real manipulation traces, not for compression.", dict(size=12, bold=True, color=NAVY))])
add(s, "Act 5 - teaching the phone channel", P, "Act five, in plain words. The problem: our real training reels were compressed, our fake training videos were clean research clips. The model learned the shortcut blocky means real, sharp means fake, and on a phone everything is blocky, so it failed. The fix: take the clean real and fake videos and degrade them exactly like the app does - compress with x264, upscale to 1080, save as JPEG 92, crop the face. We made 8,926 such crops from 2,102 videos and trained on them. Now compression is the same for both classes, so it cannot give the answer away and the model has to find real manipulation traces. Paste screenshot 8: an original crop next to its phone-channel version.")

s = new_slide("Result Analysis: Act 5, One Fix per Cause", 26)
table(s, 0.4, 1.35, 9.2, [2.9, 6.3], [["Cause found in Act 4", "Fix we applied"], ["Compression shortcut", "Train on phone-channel copies of real and fake: compression no longer reveals the label"], ["Over-strict threshold", "Thresholds chosen on validation reels, scored once on test"],
                                      ["Single-frame verdicts", "Majority vote per reel (60% of clean frames; 50% in v6.1), at least 2 clean frames"], ["Person flipping / tiny faces", "Person tracking; faces under 120 px are UNCERTAIN"]], size=15, row_h=0.8)
panel(s, 0.4, 5.1, 9.2, 1.6, "Together", ["Each fix targets one cause we could verify in the code or data.", "After them, balanced accuracy on held-out phone-like video is about 80% (next slide), against 30-40% in the first live trials."], size=14)
add(s, "Act 5 - one fix per cause", P, "One fix for each cause from act four. Phone-channel training removes the compression shortcut. Thresholds are now chosen on validation reels and scored once on test. A reel is judged by a majority vote of its frames with at least two clean frames, and faces under 120 pixels are marked uncertain with person tracking. Together they take us from 30 to 40 percent in the first live trials to about 80 percent balanced accuracy on held-out phone-like video. These are different test sets, so we call it a direction, not a like-for-like gain.")

o = AN["ops"]
VERS = (("v6", "v6", "LayerNorms + head only (re-calibrated)", GREY), ("v7", "v6.1", "+ last 2 blocks, phone-channel crops", GREEN), ("v8", "v6.2 (deployed)", "+ feedback reels (Jethalal, Kohli, demo fake)", BLUE))
s = new_slide("Result Analysis: Act 6, v6 and Releases v6.1 / v6.2", 24)
rows = [["Model", "What changed", "Fakes caught", "Real kept", "Balanced", "AUC"]]
for v, nm, ch, _ in VERS:
    a = o[v]["SOCIAL"]
    rows.append([nm, ch, pct(a[0] * 100), pct(a[1] * 100), f"{a[2] * 100:.1f}%", f"{AN[v]['auc_social_test']:.3f}"])
table(s, 0.35, 1.3, 9.3, [1.7, 3.4, 1.1, 1.0, 1.1, 1.0], rows, size=12, row_h=0.5, hl_rows=(2,))
bar_chart(s, 0.35, 3.45, 5.7, 3.4, ["Phone-channel", "Celeb-DF", "FF++", "All pooled"], {nm.split(" ")[0]: [round(o[v][k][2] * 100, 1) for k in ("chan", "cdf", "ff", "SOCIAL")] for v, nm, _, _ in VERS}, [c for *_, c in VERS],
          title="Balanced accuracy, held-out test videos (%)", fmt="0", vmin=50, vmax=100, size=10, gap=50)
panel(s, 6.2, 3.45, 3.45, 3.4, "What each release changed", ["v6.1: last 2 transformer blocks tuned at a low rate; phone-channel crops; threshold 0.42, vote 50% chosen on validation only.", "v6.2: retrained from v6.1 with real Jethalal / Kohli reels and a face-swap clip from the feedback loop; threshold 0.44, vote 60%."], size=12)
text(s, 0.4, 6.95, 9.2, 0.35, [(f"123 fake / 190 real held-out phone-like videos. v6.1 is best on balance ({o['v7']['SOCIAL'][2] * 100:.1f}%); v6.2 keeps the most real reels ({o['v8']['SOCIAL'][1] * 100:.0f}%) at similar balance. Its feedback clips were in training, so they show the loop working, not generalisation.", dict(size=10, color=MUTED, italic=True))])
add(s, "Act 6 - v6, v6.1, v6.2", Y, f"Act six. v6 is our benchmark model and stays as it is. After it we made two small releases. Version 6.1 tunes the last two blocks, adds phone-channel crops and re-chooses the threshold on validation data: {o['v7']['SOCIAL'][0] * 100:.0f} percent of fakes caught and {o['v7']['SOCIAL'][1] * 100:.0f} percent of real reels kept, against {o['v6']['SOCIAL'][0] * 100:.0f} and {o['v6']['SOCIAL'][1] * 100:.0f} for v6. Version 6.2 adds reels from our own feedback loop and is the build we deploy: it keeps {o['v8']['SOCIAL'][1] * 100:.0f} percent of real reels at the cost of fewer fakes caught, {o['v8']['SOCIAL'][0] * 100:.0f} percent. Balanced accuracy is about 80 percent for all three, so these are changes of operating point and small gains, not leaps. The AUC of v6.2 on unseen videos is slightly lower, and its gains on our own clips are not an unseen test.")

def curve(v):
    pts = {(round((1 - r[2]) * 100, 1), round(r[1] * 100, 1)) for r in AN[v]["sweep"]}
    pts |= {(0.0, 0.0), (100.0, 100.0)}
    return sorted(pts)


s = new_slide("Result Analysis: The Operating Point", 28)
xy_chart(s, 0.3, 1.3, 6.0, 4.6, {"v6": curve("v6"), "v6.1": curve("v7"), "v6.2": curve("v8"), "Chance": [(0, 0), (100, 100)]}, [GREY, GREEN, BLUE, RGBColor(0xCC, 0xCC, 0xCC)], title="Trade-off: fakes caught vs real reels wrongly flagged", xtitle="Real reels wrongly flagged (%)", ytitle="Fakes caught (%)",
         xmin=0, xmax=100, ymin=0, ymax=100, points={"v6 re-calibrated": (100 - o["v6"]["SOCIAL"][1] * 100, o["v6"]["SOCIAL"][0] * 100, GREY), "v6.1": (100 - o["v7"]["SOCIAL"][1] * 100, o["v7"]["SOCIAL"][0] * 100, GREEN), "v6.2 (deployed)": (100 - o["v8"]["SOCIAL"][1] * 100, o["v8"]["SOCIAL"][0] * 100, BLUE)}, size=11)
table(s, 6.4, 1.3, 3.25, [1.0, 0.75, 0.75, 0.75], [["", "v6", "v6.1", "v6.2"]] + [[nm, *[pct(o[v]["SOCIAL"][i] * 100) for v in ("v6", "v7", "v8")]] for i, nm in ((0, "Fakes caught"), (1, "Real kept"))] + [["Balanced", *[f'{o[v]["SOCIAL"][2] * 100:.1f}%' for v in ("v6", "v7", "v8")]]], size=11, row_h=0.55, hl_rows=(3,))
panel(s, 6.4, 3.7, 3.25, 2.2, "How to read", ["Moving along a curve trades one error for the other.", "The three curves are close: most of the difference between releases is the point chosen on the curve."], size=12)
text(s, 0.4, 6.05, 9.2, 0.9, [("v6.1: 80% of fakes caught, 82% of real reels kept. v6.2 (deployed): 71% / 89%, trading recall for fewer false alarms.", dict(size=14, bold=True, color=NAVY))])
add(s, "Operating point", Y, "This chart explains the trade-off. Each line sweeps the threshold for one release; along a line you can only trade false alarms for caught fakes. The three lines are close, so the releases mostly differ in where we sit on the line. Version 6.1 sits at about 80 percent of fakes caught and 82 percent of real reels kept. Version 6.2, the deployed build, sits further towards fewer false alarms: about 89 percent of real reels kept and 71 percent of fakes caught. On the right, the same numbers side by side.")

c = AN["final_confusion"]
tp, fn, fp, tn = c["tp"], c["fn"], c["fp"], c["tn"]
n = tp + fn + fp + tn
prec, rec, spec = tp / (tp + fp), tp / (tp + fn), tn / (tn + fp)
f1 = 2 * prec * rec / (prec + rec)
s = new_slide("Evaluation Metrics: v6.1 Reference Point", 28)
gx, gy = 0.5, 1.55
text(s, gx + 1.2, 1.2, 3.6, 0.35, [("Predicted", dict(size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER))])
for j, t in enumerate(["FAKE", "REAL"]):
    text(s, gx + 1.2 + j * 1.8, 1.5, 1.8, 0.3, [(t, dict(size=12, bold=True, color=MUTED, align=PP_ALIGN.CENTER))])
for i, (rt, vals) in enumerate((("Actual FAKE", [(tp, "TP: fake caught", GREEN), (fn, "FN: fake missed", RED)]), ("Actual REAL", [(fp, "FP: real flagged", RED), (tn, "TN: real kept", GREEN)]))):
    text(s, 0.3, gy + 0.95 + i * 1.7, 1.4, 0.5, [(rt, dict(size=12, bold=True, color=MUTED))])
    for j, (num, nm, col) in enumerate(vals):
        rect(s, gx + 1.2 + j * 1.8, gy + 0.35 + i * 1.7, 1.7, 1.6, S["card"], col, lw=2.5)
        text(s, gx + 1.2 + j * 1.8, gy + 0.5 + i * 1.7, 1.7, 0.9, [(str(num), dict(size=34, bold=True, color=col, align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.MIDDLE)
        text(s, gx + 1.2 + j * 1.8, gy + 1.4 + i * 1.7, 1.7, 0.4, [(nm, dict(size=11, color=MUTED, align=PP_ALIGN.CENTER))])
table(s, 5.35, 1.3, 4.3, [1.45, 1.85, 1.0], [["Metric", "Formula", "Value"], ["Accuracy", f"(TP+TN)/N = {tp + tn}/{n}", f"{(tp + tn) / n * 100:.1f}%"], ["Precision", f"TP/(TP+FP) = {tp}/{tp + fp}", f"{prec * 100:.1f}%"],
                                       ["Recall", f"TP/(TP+FN) = {tp}/{tp + fn}", f"{rec * 100:.1f}%"], ["Specificity", f"TN/(TN+FP) = {tn}/{tn + fp}", f"{spec * 100:.1f}%"], ["F1", "2PR/(P+R)", f"{f1 * 100:.1f}%"],
                                       ["Balanced acc.", "(Recall+Spec.)/2", f"{(rec + spec) / 2 * 100:.1f}%"]], size=11.5, row_h=0.52)
panel(s, 0.4, 5.55, 9.25, 1.35, "In plain words", [f"Of 100 reels we call fake, about {prec * 100:.0f} really are. Of 100 fakes, we catch about {rec * 100:.0f}. Of 100 real reels, we leave about {spec * 100:.0f} alone.", f"{tp + fn} fake and {fp + tn} real held-out phone-like videos; threshold 0.42, reel ratio 50%."], size=12, bullet=False)
add(s, "Evaluation metrics", Y, f"Here is the confusion matrix of version 6.1 at its reference operating point (threshold 0.42, reel ratio 50 percent). True positives {tp}: fakes caught. False negatives {fn}: fakes missed. False positives {fp}: real reels wrongly flagged. True negatives {tn}: real reels correctly left alone. Precision is how often we are right when we say fake: {prec * 100:.1f}%. Recall is how many fakes we find: {rec * 100:.1f}%. Specificity is how many real reels we leave alone: {spec * 100:.1f}%. F1 balances precision and recall at {f1 * 100:.1f}%. We report balanced accuracy, {(rec + spec) / 2 * 100:.1f}%, because the two classes differ in size.")

s = new_slide("Result Analysis: the Whole-Frame AI Probe", 28)
bar_chart(s, 0.3, 1.3, 5.7, 4.0, ["Sora 2 clips", "Veo 3.1 clips", "AI-drama Shorts", "Real Kinetics kept"], {"%": [88.0, 95.5, 100, 97.5]}, [BLUE], title="Unseen clips correctly classified (% , lower bound of range)", fmt="0.0", vmin=0, vmax=110,
          point_colors=[BLUE, BLUE, BLUE, GREEN], size=11, gap=45)
for i, (k, v) in enumerate([("0.9959", "test AUC"), ("97.5%", "balanced accuracy")]):
    tile(s, 6.2 + i * 1.75, 1.3, 1.65, 1.3, k, v, bsize=24)
panel(s, 6.2, 2.75, 3.45, 2.55, "Robustness and misses", ["JPEG q95 to q30, WhatsApp-style 360p: false alarms steady at 1.7%.", "Known miss: a photoreal image-to-video talking-head clip.", "Live flag level: 85%."], size=12, border=RED)
text(s, 0.4, 5.5, 9.2, 1.4, [("Frozen CLIP ViT-B/16 features + a logistic probe on the video area; no face needed. Generator-disjoint and content-class-disjoint splits. Ranges: Sora 2 88.0-92.5%, Veo 3.1 95.5-97.0%, 7 of 7 AI-drama Shorts. Source: Black Book Chapter 4.", dict(size=12, color=MUTED))])
add(s, "AI-video probe", Y, "The second branch looks at the whole frame, with no face needed. On generators it never saw during training, it catches 88 to 92 percent of Sora 2 clips, 95 to 97 percent of Veo 3.1 and all 7 AI-drama Shorts, and leaves 97.5 percent of real Kinetics clips alone. A known miss: a photoreal image-to-video talking head. We show it because hiding it would be dishonest.")

s = new_slide("The Feedback Loop: How the Model Keeps Improving", 26)
flow(s, 1.3, [("1. Detect", "app shows a verdict"), ("2. Tap", "'Was this right?'"), ("3. Upload", "media + label to backend"), ("4. Review", "dashboard feedback queue"), ("5. Retrain", "added to training data")], x0=0.4, total=9.2, h=0.95, tsize=14, bsize=11)
panel(s, 0.4, 2.55, 4.5, 2.4, "How it works", ["Any verdict the user disagrees with can be reported in one tap.", "The clip and the correct label are stored in the backend and appear in the dashboard queue.", "A reviewer checks them before anything is used."], size=12.5)
panel(s, 5.1, 2.55, 4.5, 2.4, "How it helps the model", ["Wrong verdicts show us the cases the model does not yet handle.", "Verified real reels become new real training examples; missed fakes become new fake examples.", "Retraining on them corrects those mistakes in the next model version."], size=12.5, border=RED)
panel(s, 0.4, 5.1, 9.2, 1.8, "What we actually did with it", ["In testing, labels were sent only for cases we chose to report, mainly mistakes, so they are not a measure of accuracy.", "Feedback from testing guided our diagnosis of hard real reels. Retraining on it is manual and controlled, not automatic."], size=12.5)
add(s, "Feedback loop", H, "This is the feedback loop. After a verdict the user can tap Was this right. The clip and label go to the backend and show up in the dashboard queue. A reviewer checks them. Verified real reels become new real examples and missed fakes become new fake examples, and when we retrain the model learns from exactly the cases it got wrong. Important: we did not give feedback on every correct detection. We reported selected cases, mostly mistakes, so these labels are not an accuracy measure, and retraining is manual, not automatic.")

s = new_slide("Live Validation with the App", 28)
screenshot(s, 0.4, 1.3, 4.5, 3.4, 9, "Demo deepfake clip: DEEPFAKE alert")
screenshot(s, 5.1, 1.3, 4.5, 3.4, 10, "Real reel: AUTHENTIC result")
panel(s, 0.4, 4.85, 4.5, 2.05, "What we observed", ["10,600+ live detections logged.", "Demo deepfake clip flagged on sampled frames (it was in our training data, so not an unseen test)."], size=12)
panel(s, 5.1, 4.85, 4.5, 2.05, "Still imperfect", ["Studio-lit or heavily compressed real reels can still flag.", "An AI image-to-video clip was missed.", "Every result says: estimate, not proof."], size=12, border=RED)
add(s, "Live validation", H, "Live testing: 10,600 detections logged. Paste the demo deepfake caught and a real reel marked authentic in the marked slots. Our demo deepfake is flagged, but it was in our training data, so we do not present it as an unseen test. Some studio-lit real reels can still flag, and the app says results are estimates.")

# ── Live demo plan ───────────────────────────────────────────────────────────
s = new_slide("Live Demo Plan", 32)
steps = [("1", "Show the dashboard", "empty / live feed, backend running"), ("2", "Open Instagram on the phone", "monitoring pill appears"), ("3", "Play the deepfake clip", "DEEPFAKE alert + heatmap"),
         ("4", "Play a real reel", "pill stays calm: REAL"), ("5", "Tap 'Was this right?'", "feedback reaches the dashboard")]
for i, (k, t, b) in enumerate(steps):
    y = 1.35 + i * 1.05
    label(s, 0.5, y, 0.8, 0.85, k, fill=RED, tsize=26)
    rect(s, 1.4, y, 8.1, 0.85, CARD, LINE)
    text(s, 1.55, y + 0.05, 7.8, 0.8, [(t, dict(size=17, bold=True, color=NAVY, after=1)), (b, dict(size=13, color=INK))], anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.5, 6.65, 9.0, 0.5, [("Backup: pre-recorded screen capture of the same five steps, in case of network or GPU trouble.", dict(size=12, color=MUTED, italic=True))])
add(s, "Live demo plan", H, "Five demo steps: open the dashboard, open Instagram so the pill appears, play our deepfake clip to show the alert and the heatmap, play a real reel to show it stays calm, and tap Was this right to show feedback reaching the dashboard. If the network or GPU fails we have a recorded backup.")

# ── Conclusions ──────────────────────────────────────────────────────────────
s = new_slide("Conclusions")
label(s, 0.4, 1.35, 4.5, 0.5, "What we achieved", fill=NAVY, tsize=18)
text(s, 0.4, 1.95, 4.5, 4.9, [("A working end-to-end system: Android capture, GPU backend, web dashboard and feedback loop.", dict(size=16, bullet=True, after=9)), ("98.3% AUC on 5,263 held-out benchmark videos; 0.9959 AUC on the AI-video probe.", dict(size=16, bullet=True, after=9)),
                              ("Found why benchmark accuracy did not carry to the phone and fixed the verified causes: about 80% balanced accuracy on phone-like video.", dict(size=16, bullet=True, after=9)),
                              ("Releases: v6 (benchmark), v6.1 (80% of fakes caught, 82% of real reels kept) and v6.2 (deployed, 89% of real reels kept).", dict(size=16, bullet=True, after=9))])
label(s, 5.1, 1.35, 4.5, 0.5, "Limits and future scope", fill=RED, tsize=18)
text(s, 5.1, 1.95, 4.5, 4.9, [("Voice-over fakes need an audio-visual lip-sync model (audio branch: future work).", dict(size=16, bullet=True, after=9)), ("Frame scores ignore blinking and flicker: add a temporal model.", dict(size=16, bullet=True, after=9)),
                              ("Newest face-swap tools need fresh training data.", dict(size=16, bullet=True, after=9)), ("On-device (TFLite) inference for privacy and latency; LoRA tuning; more real social reels.", dict(size=16, bullet=True, after=9))])
add(s, "Conclusions", Y, "To conclude: a working end-to-end system, a finding the benchmarks hid, and a fix that gets about 80 percent balanced accuracy on phone-like video. Version 6.1 catches 80 percent of fakes and leaves 82 percent of real reels alone; version 6.2, which we deploy, leaves 89 percent of real reels alone. The limits are voice-over fakes, no temporal model, brand-new face-swap tools and a server GPU; audio and TFLite are future work. Thank you - we welcome your questions.")

# ── References ───────────────────────────────────────────────────────────────
s = new_slide("References (1/4)", 32)
text(s, 0.4, 1.25, 9.2, 5.7, [(x, dict(size=11, after=5)) for x in ['[1] Y. Li, X. Yang, P. Sun, H. Qi, and S. Lyu, "Celeb-DF: A Large-scale Challenging Dataset for DeepFake Forensics," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2020, pp. 3207–3216.',
    '[2] D. A. Coccomini, N. Messina, C. Gennaro, and F. Falchi, "Combining EfficientNet and Vision Transformers for Video Deepfake Detection," Image Vis. Comput., vol. 123, p. 104478, 2022.',
    '[3] H. Khalid, S. Tariq, M. Kim, and S. S. Woo, "FakeAVCeleb: A Novel Audio-Video Multimodal Deepfake Dataset," in Proc. 35th Conf. Neural Inf. Process. Syst. (NeurIPS) Datasets and Benchmarks Track, 2021.',
    '[4] Q. Bammey, "Explainable Deepfake Detection with Class Activation Mapping," IEEE Access, vol. 11, pp. 12450–12461, 2023.',
    '[5] K. Patel, S. Bhattacharya, and R. Singh, "Edge-based Deepfake Detection using Quantized EfficientNet on Mobile Platforms," IEEE Access, vol. 12, pp. 18240–18252, 2024.',
    '[6] J. Frank, T. Eisenhofer, L. Schönherr, A. Fischer, D. Kolossa, and T. Holz, "Leveraging Frequency Analysis for Deep Fake Image Recognition," in Proc. 37th Int. Conf. Mach. Learn. (ICML), 2020, pp. 3247–3258.',
    '[7] L. Guarnera, O. Giudice, and S. Battiato, "Deepfake Detection by Analyzing Convolutional Traces," IEEE Trans. Inf. Forensics Security, vol. 16, pp. 2841–2853, 2020.',
    '[8] P. Zhou, B. C. Han, V. I. Morariu, and L. S. Davis, "Two-Stream Neural Networks for Tampered Face Detection," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2017, pp. 1831–1839.',
    '[9] Y. Qian et al., "Thinking in Frequency: Face Forgery Detection by Mining Frequency-aware Clues," in Proc. Eur. Conf. Comput. Vis. (ECCV), 2020, pp. 86–103.',
    '[10] T. Mittal, U. Bhattacharya, R. Chandra, A. Bera, and D. Manocha, "Emotions Don\'t Lie: An Audio-Visual Deepfake Detection Approach Using Affective Cues," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2020.']])
add(s, "References 1", Y, "Reference list [1]-[10]. Numbers match the earlier presentations.")
s = new_slide("References (2/4)", 32)
text(s, 0.4, 1.25, 9.2, 5.7, [(x, dict(size=11, after=5)) for x in ['[11] S. Ilyas, A. Javed, and K. M. Malik, "AVoiD-DF: Audio-Visual Joint Deepfake Detection Using Cross-Modal Contrastive Learning," Springer Mach. Vis. Appl., vol. 34, no. 4, p. 62, 2023.',
    '[12] Y. Wang, K. Sheng, C. Dong, J. Shao, and L. Lyu, "M2TR: Multi-modal Multi-scale Transformer for Deepfake Detection," in Proc. ACM Int. Conf. Multimedia (ACM MM), 2022, pp. 6203–6212.',
    '[13] L. Li, J. Bao, T. Zhang, H. Yang, D. Chen, F. Wen, and B. Guo, "Face X-Ray for More General Face Forgery Detection," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2020, pp. 5001–5010.',
    '[14] M. Masood, M. Nawaz, K. M. Malik, A. Javed, and A. Irtaza, "Deepfakes Generation and Detection: State-of-the-Art, Open Challenges, Countermeasures, and Way Forward," Appl. Intell., vol. 53, pp. 3974–4026, 2023.',
    '[15] A. Haliassos, K. Vougioukas, S. Petridis, and M. Pantic, "Lips Don\'t Lie: A Generalisable Approach to Face Forgery Detection," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2021, pp. 5039–5049.',
    '[16] X. Yang, Y. Li, and S. Lyu, "Exposing Deep Fakes Using Inconsistent Head Poses," in Proc. IEEE Int. Conf. Acoust., Speech Signal Process. (ICASSP), 2019, pp. 8261–8265.',
    '[17] Y. Mirsky and W. Lee, "The Creation and Detection of Deepfakes: A Survey," ACM Comput. Surv., vol. 54, no. 1, pp. 1–41, 2021.',
    '[18] K. Chugh, P. Gupta, A. Dhall, and R. Subramanian, "Not Made for Each Other- Audio-Visual Dissonance-Based Deepfake Detection and Localization," in Proc. ACM Int. Conf. Multimedia (ACM MM), 2020, pp. 439–447.',
    '[19] R. R. Selvaraju et al., "Grad-CAM: Visual Explanations from Deep Networks via Gradient-Based Localization," Int. J. Comput. Vis., vol. 128, no. 2, pp. 336–359, 2020.',
    '[20] A. Rossler et al., "FaceForensics++: Learning to Detect Manipulated Facial Images," in Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV), 2019, pp. 1–11.']])
add(s, "References 2", Y, "Reference list [11]-[20]. Numbers match the earlier presentations.")
s = new_slide("References (3/4)", 32)
text(s, 0.4, 1.25, 9.2, 5.7, [(x, dict(size=11, after=5)) for x in ['[21] B. Dolhansky et al., "The Deepfake Detection Challenge (DFDC) Dataset," arXiv preprint arXiv:2006.07397, 2020.',
    '[22] Y. Heo et al., "DeepFake Face Detection Using Spatial and Frequency Artifacts," in Proc. IEEE Int. Conf. Image Process. (ICIP), 2021, pp. 3822–3826.',
    '[23] K. Shiohara and T. Yamasaki, "Detecting Deepfakes with Self-Blended Images," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2022, pp. 18720–18729.',
    '[24] S. Tan et al., "Learning on Gradients: Generalized Artifacts Representation for GAN-Generated Facial Image Detection," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR), 2023, pp. 12105–12114.',
    '[25] J. Yamagishi et al., "ASVspoof 2021: Accelerating progress in spoofed and deepfake speech detection," in Proc. Interspeech, 2021, pp. 1–5.',
    '[26] M. Tan and Q. V. Le, "EfficientNet: Rethinking Model Scaling for Convolutional Neural Networks," in Proc. 36th Int. Conf. Mach. Learn. (ICML), 2019, pp. 6105–6114.',
    '[27] K. Zhang, Z. Zhang, Z. Li, and Y. Qiao, "Joint Face Detection and Alignment Using Multitask Cascaded Convolutional Networks," IEEE Signal Process. Lett., vol. 23, no. 10, pp. 1499–1503, 2016.',
    '[28] M. et al., "ViT-Xplain: A Transparent Deepfake Detector for Consumer Electronics Based on Attention and Explainable AI," IEEE Trans. Consum. Electron., vol. 72, no. 1, pp. 2061–2073, 2026.',
    '[29] "EVDO: An Enhanced Framework for Deepfake Detection in Videos Through Optical Flow and Temporal-Spatial Analysis," IEEE Access, vol. 13, pp. 169367–169380, 2025.',
    '[30] "FakeRadar: Probing Forgery Outliers to Detect Unknown Deepfake Videos," in Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV), 2025.']])
add(s, "References 3", Y, "Reference list [21]-[30]. Numbers match the earlier presentations.")

s = new_slide("References (4/4)", 32)
text(s, 0.4, 1.25, 9.2, 5.7, [(x, dict(size=11, after=5)) for x in ['[31] D. Cozzolino, G. Poggi, R. Corvi, M. Nie\u00dfner, and L. Verdoliva, "Raising the Bar of AI-generated Image Detection with CLIP," in Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. Workshops (CVPRW), 2024, pp. 4356\u20134366.',
    '[32] H. Chen, Y. Hong, et al., "DeMamba: AI-Generated Video Detection on Million-Scale GenVideo Benchmark," arXiv preprint arXiv:2405.19707, 2024.',
    '[33] Z. Yan et al., "Orthogonal Subspace Decomposition for Generalizable AI-Generated Image Detection," in Proc. Int. Conf. Mach. Learn. (ICML), 2025, arXiv:2411.15633.',
    '[34] N. A. Chandra et al., "Deepfake-Eval-2024: A Multi-Modal In-the-Wild Benchmark of Deepfakes Circulated in 2024," arXiv preprint arXiv:2503.02857, 2025.',
    '[35] A. Yermakov, J. Cech, J. Matas, and M. Fritz, "Deepfake Detection that Generalizes Across Benchmarks," in Proc. IEEE/CVF Winter Conf. Appl. Comput. Vis. (WACV), 2026, pp. 773\u2013783.']])
add(s, "References 4", Y, "Reference list [31]-[35]: the newest references added after the interim review, with what each gave the project on the paper-matrix slide.")

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(str(OUT))
print("saved", OUT, "slides:", len(prs.slides))
json.dump({"talk": TALK, "shots": L.SHOTS}, open(HERE / "external_talk.json", "w"), indent=1)
