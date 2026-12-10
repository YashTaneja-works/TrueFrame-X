"""
build_final_review_ppt.py - Final Review (Review-III) deck for TrueFrame-X, told as a story with measured data.

Starts from the Review-II deck so the format, title slide, literature findings, paper matrix, Gantt chart and references stay exactly
as presented; everything else is rebuilt (native charts, screenshot placeholders, speaker notes). Audio / TFLite are future work.
    python docs/report_tools/build_final_review_ppt.py      (needs analysis_results.json from analysis_curves.py)
"""

import json
from pathlib import Path

from pptx import Presentation
from pptx.opc.packuri import PackURI
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

import deck_lib as L
from deck_lib import S, text, rect, label, panel, tile, table, flow, bar_chart, xy_chart, screenshot, arrow

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "presentations" / "TrueFrame_X_Review_2_Presentation.pptx"
OUT = HERE.parent / "presentations" / "TrueFrame_X_Final_Review_Presentation_v3.pptx"
RES = json.loads((HERE / "external_results.json").read_text(encoding="utf-8"))
AN = json.loads((HERE / "analysis_results.json").read_text(encoding="utf-8"))
BG = RGBColor(250, 249, 246)
NAVY, RED, BLUE, GREEN, AMBER, MUTED, INK = S["navy"], S["red"], S["blue"], S["green"], S["amber"], S["muted"], S["ink"]
GREY = RGBColor(148, 163, 184)
Y, P, H = "Yash", "Pravesh", "Harshit"

prs = Presentation(str(SRC))
blank = prs.slide_layouts[6]
KEEP = {0: "title", 3: "lit", 4: "m1", 5: "m2", 18: "gantt", 19: "r1", 20: "r2", 21: "r3"}


def drop_slide(prs, idx):
    lst = prs.slides._sldIdLst
    sld = list(lst)[idx]
    prs.part.drop_rel(sld.rId)
    lst.remove(sld)


for i in sorted((i for i in range(len(prs.slides)) if i not in KEEP), reverse=True):
    drop_slide(prs, i)
for n, sl in enumerate(prs.slides, 1):
    sl.part.partname = PackURI(f"/ppt/slides/slide{n}.xml")
kept = {name: prs.slides[n] for n, name in enumerate(KEEP[i] for i in sorted(KEEP))}

order, TALK = [], []        # slides in final order; (title, who, note)


def new(title, size=24):
    s = prs.slides.add_slide(blank)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = BG
    text(s, 0.8, 0.4, 8.4, 0.8, [(title, dict(size=size, bold=True, color=NAVY))], anchor=MSO_ANCHOR.TOP)
    return s


def add(slide, title, who, note):
    L.notes(slide, who, note)
    order.append(slide)
    TALK.append((title, who, note))


def pct(v):
    return f"{v:.0f}%"


def src(slide, t):
    text(slide, 0.5, 7.0, 8.3, 0.35, [(t, dict(size=8.5, color=MUTED, italic=True))])


# 1 ── Title
add(kept["title"], "Title", Y, "Good morning. We are Team B328 - Yash, Pravesh and Harshit - with Dr. Naziya Hussain as our guide. Our project, TrueFrame-X, checks short videos on a phone for face deepfakes and fully AI-generated video. Today we tell the story of what we built, what failed when we met real phone video, and how we fixed it.")

# 2 ── Outline
s = new("Outline (Final Review)")
items = ["Objective of Project", "Literature Survey (Findings, Gaps, Paper Matrix, Recent Work)", "Problem Statement",
         "Proposed Solution, System Architecture & Detection Pipeline", "Software, Hardware & Datasets",
         "Implementation (Mobile App, Backend, Dashboard, Feedback Loop)",
         "Results & Analysis: the story from baseline to the final model", "Live Validation, Limitations & Future Scope",
         "Project Timeline (Gantt Chart)", "Conclusion & References"]
text(s, 1.0, 1.55, 8.0, 5.2, [(it, dict(size=17, bullet=True, after=11, bold=i in (2, 6), color=RED if i in (2, 6) else NAVY)) for i, it in enumerate(items)])
add(s, "Outline", Y, "This is the outline we followed in earlier reviews. The new material is the results story: how a model that scored above 90% on benchmarks dropped to 30-40% on a phone, and what we did about it.")

# 3 ── Objective
s = new("Objective of Project")
rect(s, 0.8, 1.35, 8.4, 5.4, S["card"], RED, lw=2.5)
objs = [
    "Build TrueFrame-X, an explainable system that checks short-form video on a phone (Instagram Reels, YouTube Shorts) for face deepfakes and fully AI-generated video, in real time.",
    "Detect face manipulation with a generalising foundation model (OpenCLIP ViT-L/14, LayerNorm-tuned) instead of a dataset-specific CNN.",
    "Detect whole-frame AI-generated video (Sora / Veo / Kling style) with an independent CLIP ViT-B/16 probe that needs no face.",
    "Explain verdicts with Grad-CAM heatmaps and a calibrated three-state decision (REAL / UNCERTAIN / DEEPFAKE) aggregated per reel.",
    "Deliver an end-to-end ecosystem: Android screen-capture client, GPU FastAPI backend, React dashboard and a human-in-the-loop feedback loop.",
]
text(s, 1.05, 1.55, 7.9, 4.4, [(o, dict(size=14.5, bullet=True, after=12)) for o in objs])
text(s, 1.05, 6.0, 7.9, 0.7, [("Scope note: audio (voice-clone) analysis and on-device TFLite inference were studied in the literature review and remain future work (Black Book, Chapter 6).", dict(size=11.5, color=MUTED))])
add(s, "Objective", Y, "Five objectives: the app, the face model, the AI-video model, explainability, and the end-to-end ecosystem. We say openly that audio and TFLite stayed as future work - the literature review covered them, the build did not.")

# 4 ── The story in one page
s = new("Our Journey in One Page", 26)
text(s, 0.5, 1.15, 9.0, 0.6, [("A model that looked excellent on benchmarks failed on the video a phone really shows. This deck follows how we found out and fixed it.", dict(size=13, color=INK))])
chap = [("1  Baseline", "96.7%", "accuracy on Celeb-DF v2 (EfficientNet-B4)", BLUE),
        ("2  Collapse", "0.39", "AUC on in-the-wild social video", RED),
        ("3  Foundation model", "0.983", "AUC, CLIP ViT-L/14, 5,263 held-out videos", GREEN),
        ("4  Live reality", "30-40%", "accuracy in first phone trials", RED),
        ("5  Phone-channel fix", "~80%", "balanced reel accuracy, phone-like test", GREEN),
        ("6  Final model: v6 improved", "~81%", "balanced accuracy (80% fakes caught, 82% real kept)", NAVY)]
for i, (t, big, small, col) in enumerate(chap):
    x = 0.45 + (i % 3) * 3.1
    y = 1.95 + (i // 3) * 2.5
    rect(s, x, y, 2.95, 2.3, S["card"], col, lw=2)
    label(s, x, y, 2.95, 0.5, t, fill=col, tsize=13)
    text(s, x, y + 0.6, 2.95, 0.9, [(big, dict(size=34, bold=True, color=col, align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.1, y + 1.5, 2.75, 0.75, [(small, dict(size=11, align=PP_ALIGN.CENTER))])
text(s, 0.5, 6.95, 9, 0.4, [("Chapters 1-2: Black Book Ch. 4 Phase I-II. Chapter 3: held-out benchmarks. Chapters 4-6: this semester's live testing and phone-like evaluation.", dict(size=9, color=MUTED, italic=True))])
add(s, "Our journey in one page", Y, "Here is the whole story in six boxes. We reproduced a paper baseline at 96.7%, saw it collapse on social video, rebuilt the model on a CLIP foundation and reached 0.983 AUC, then discovered the phone gap at 30-40%. We traced the causes, retrained on phone-channel video, and finalised v6 improved at about 81% balanced accuracy. The rest of the deck is each chapter with the evidence.")

# 5-7 ── Literature (kept slides)
add(kept["lit"], "Literature Survey - findings and gaps", Y, "From the literature review paper: spatial CNNs and transformers, frequency cues, audio models and Grad-CAM all work on benchmarks. The gaps on the right - visual-only models, black-box output, cloud GPU dependence, fragility to social-media compression and isolated tooling - are what TrueFrame-X targets.")
add(kept["m1"], "Paper matrix 1", Y, "Part one of the paper matrix: Celeb-DF, Coccomini's hybrid CNN-ViT, FakeAVCeleb, explainability, edge deployment and frequency analysis. Each row shows the contribution and the limitation we had to work around.")
add(kept["m2"], "Paper matrix 2", Y, "Part two: Face X-Ray, F3-Net, audio-visual approaches and multi-scale transformers. These are the same ones presented in Review-II.")

# 8 ── Recent references
s = new("Literature Survey: Paper Matrix (3/3), Latest References", 20)
text(s, 0.5, 1.1, 9.0, 0.5, [("The three latest references (2025-2026) and what each gave our project.", dict(size=12, color=INK))])
table(s, 0.35, 1.65, 9.3, [0.5, 2.9, 1.7, 1.7, 2.5], [
    ["Ref", "Paper (venue, year)", "Method", "Key contribution", "What it gave TrueFrame-X"],
    ["[28]", "ViT-Xplain, transparent deepfake detector for consumer electronics (IEEE Trans. Consumer Electronics, 2026)", "Vision transformer + attention + explainable AI", "Transparent verdicts on everyday devices", "Explainable output: Grad-CAM evidence and a 3-state verdict instead of a bare number"],
    ["[29]", "EVDO, deepfake detection through optical flow and temporal-spatial analysis (IEEE Access, vol. 13, 2025)", "Optical flow + temporal-spatial features", "Uses motion across frames, not single frames", "Temporal evidence: our per-reel majority vote over frames; a temporal model is future work"],
    ["[30]", "FakeRadar, probing forgery outliers to detect unknown deepfake videos (IEEE/CVF ICCV, 2025)", "Forgery-outlier probing", "Targets forgeries never seen in training", "Why we moved to a CLIP foundation model aimed at unseen fakes"],
], size=10.5, row_h=1.2)
text(s, 0.5, 6.5, 9.0, 0.6, [("Numbers are those of the reference list (slides 36-38). Method and contribution are summarised from each paper's title and venue.", dict(size=9.5, color=MUTED, italic=True))])
add(s, "Paper matrix 3 - latest references", Y, "Part three of the paper matrix: our three latest references. ViT-Xplain from 2026 shows explainable output for everyday devices, which is why we show a Grad-CAM heatmap and a three-state verdict. EVDO from 2025 uses temporal evidence across frames, which matches our per-reel majority vote, and a full temporal model is future work. FakeRadar from ICCV 2025 targets forgeries never seen in training, which is why we moved to a CLIP foundation model. Each is in the reference list at the end.")

# 9 ── Literature review paper evidence chart
lr = [("Zhou 2021 (audio-visual)", 98.5), ("Ali 2023 (audio)", 98.1), ("Qian 2020 (frequency)", 97.5), ("Haliassos 2021 (lip-sync)", 97.3),
      ("Cao 2022 (spatial)", 97.1), ("Gu 2022 (temporal)", 96.8), ("Sun 2022 (contrastive)", 96.5), ("Zheng 2021 (temporal)", 96.0),
      ("Dong 2022 (audio)", 95.5), ("Liu 2021 (frequency)", 95.4), ("Chugh 2020 (audio-visual)", 94.2), ("Bammey 2023 (explainable)", 93.0),
      ("Coccomini 2022 (hybrid)", 92.5), ("Patel 2024 (edge)", 90.2)]
s = new("Literature Review Paper: What 14 Studies Report", 21)
cols = [RED if "explainable" in n or "edge" in n else BLUE for n, _ in lr]
bar_chart(s, 0.4, 1.15, 5.9, 5.7, [n for n, _ in lr][::-1], {"Reported accuracy (%)": [v for _, v in lr][::-1]}, [BLUE], title="Accuracy each paper reports on its own dataset (%)",
          fmt="0.0", vmin=85, vmax=100, horizontal=True, point_colors=cols[::-1], size=9, gap=35)
panel(s, 6.45, 1.15, 3.1, 2.2, "What the table says", [
    "Mean of the 14 reports: 95.6%.",
    "The only two papers on explainability and edge report 93.0% and 90.2%, both below the mean."], size=10.5)
panel(s, 6.45, 3.55, 3.1, 2.6, "Gap we target", [
    "Numbers use each paper's own clean dataset, so they cannot be compared directly.",
    "None tests on re-compressed phone video, and none combines per-reel decisions with a phone client."], size=10.5, border=RED)
src(s, "Source: Literature Review paper, comparison table (accuracy as reported by each study; red = explainable / edge papers).")
add(s, "Literature review paper evidence", Y, "This chart comes straight from the comparison table in our literature review paper. Every study reports above 90% on its own dataset - but the explainable and the edge papers, in red, sit at the bottom. That is the trade-off we wanted to break. And note: none of these tested on re-compressed phone video, which is exactly where we later found the big gap.")

# 10 ── Implementation paper + foundation refs mapped to build
s = new("Literature to Build: Where Each Reference Went", 21)
table(s, 0.35, 1.15, 9.3, [1.6, 3.0, 4.7], [
    ["Source", "Reference", "Used in TrueFrame-X for"],
    ["Impl. paper [3], LR [4]", "Li et al., Celeb-DF, CVPR 2020", "Baseline benchmark (96.72%) and phone-channel training videos"],
    ["Impl. paper [2], LR [2]", "Rossler et al., FaceForensics++, ICCV 2019", "Training and cross-dataset test (FF++ c23)"],
    ["Impl. paper [4], LR [5]", "Coccomini et al., EfficientNet + ViT", "Motivation for combining CNN and transformer features"],
    ["Impl. paper [22]", "Tan and Le, EfficientNet, ICML 2019", "Baseline backbone (EfficientNet-B4) and Grad-CAM source"],
    ["Impl. paper [23]", "Zhang et al., MTCNN, 2016", "Face detection and cropping in the quality gate"],
    ["Impl. paper [8], LR [7]", "Frank et al. (ICML 2020); Qian et al. (ECCV 2020)", "2D-FFT frequency check shown in the result sheet"],
    ["Impl. paper [17]", "Selvaraju et al., Grad-CAM, IJCV 2020", "Heatmap evidence for face verdicts"],
    ["Impl. paper [20,21]", "Patel et al. 2024; Zhang et al. (MobileDeepFake)", "Edge-deployment goal; on-device inference kept as future scope"],
    ["Foundation-model papers", "CLIP (ICML 2021); Ojha et al. (CVPR 2023); GenD (arXiv 2025)", "Foundation face model, LayerNorm tuning, whole-frame AI-video probe"],
], size=9.5, row_h=0.56)
text(s, 0.4, 6.8, 9.2, 0.4, [("'Impl.' and 'LR' numbers are those of the Implementation paper and the Literature Review paper.", dict(size=9, color=MUTED, italic=True))])
add(s, "Literature to build", Y, "This table shows that every reference has a job. The implementation and literature review papers gave us the datasets, the EfficientNet baseline, MTCNN, frequency analysis and Grad-CAM. After Review-II we added three foundation-model references - CLIP, GenD and the universal fake detector paper - which are in the Black Book and drive the final design.")

# 11 ── Gap -> solution
s = new("Research Gaps and How TrueFrame-X Answers Them", 21)
table(s, 0.35, 1.2, 9.3, [2.2, 3.3, 3.8], [
    ["Gap (Literature Review)", "Evidence", "Our answer"],
    ["Poor generalisation", "High in-dataset accuracy, fast decay on unseen data", "CLIP ViT-L/14 with LayerNorm tuning, 8 training sources"],
    ["Compression sensitivity", "Frequency models fail under H.264 / H.265", "Train on simulated phone-channel video; FFT given only 25% weight"],
    ["Lack of explainability", "Most papers output a bare probability", "Grad-CAM heatmap + calibrated REAL / UNCERTAIN / DEEPFAKE"],
    ["Weak mobile deployment", "Heavy models, GPU inference", "Thin Android client; GPU backend about 0.3 s per frame"],
    ["Visual-only / isolated tooling", "No unified ecosystem", "App + backend + dashboard + feedback loop; audio stated as future work"],
], size=10.5, row_h=0.72)
panel(s, 0.35, 5.7, 9.3, 1.2, "New gap found by our own testing", [
    "Benchmarks hide a phone-channel domain gap. This became the core of our results chapter."], size=11, border=RED)
add(s, "Gaps to answers", Y, "Each literature gap has a matching design answer. The last row is the one we discovered ourselves: the phone-channel gap. It is not in the papers - it came from testing the app on real reels.")

# 12 ── Problem statement
s = new("Problem Statement")
text(s, 0.6, 1.2, 8.8, 1.0, [("Deepfake detectors that score above 95% on benchmark videos lose most of that accuracy on the video a phone actually shows: re-compressed, re-scaled, filtered short-form reels.", dict(size=14, bold=True, color=NAVY))])
bar_chart(s, 0.5, 2.25, 5.2, 3.4, ["Clean benchmark videos (AUC)", "Social-media videos, SocialDF (accuracy)", "First live phone trials (30-40%)"],
          {"%": [98.3, 30.5, 35]}, [BLUE], title="Same model, three environments (%)", fmt="0", vmin=0, vmax=110, point_colors=[GREEN, RED, RED], size=9.5, gap=45)
text(s, 0.5, 5.65, 5.2, 0.4, [("Third bar plotted at the midpoint of the observed 30-40% range.", dict(size=9, color=MUTED, italic=True))])
panel(s, 5.9, 2.25, 3.65, 3.7, "Why it matters", [
    "A false accusation of a real reel harms trust; a missed fake defeats the purpose.",
    "Fully AI-generated video has no face-swap seam, so face-only detectors are blind to it.",
    "Users get a bare number, with no visual evidence."], size=10.5, border=RED)
text(s, 0.5, 6.15, 9.0, 0.8, [("How can face deepfakes and AI-generated video be detected in real time from a phone's live screen, reliably enough to reach at least 80% reel-level accuracy?", dict(size=12.5, bold=True, color=RED))])
add(s, "Problem statement", Y, "The problem in one picture. The same model scores 98.3% AUC on clean benchmarks, 30.5% accuracy on social-media video, and 30 to 40% in our first live trials. So our research question is: can we reach at least 80% reel-level accuracy in real time on a phone?")

# 13 ── Proposed solution
s = new("Proposed Solution: TrueFrame-X")
flow(s, 1.3, [("1. Capture", "phone screen via MediaProjection, 1 frame/s"), ("2. Gate", "MTCNN face finder + quality gate"),
              ("3. Detect", "face model + AI-video probe"), ("4. Decide", "3-state verdict, per-reel vote"), ("5. Explain", "Grad-CAM + alert + feedback")])
panel(s, 0.5, 2.6, 4.4, 2.15, "Decoupled dual-branch engine", ["Face branch: OpenCLIP ViT-L/14, LayerNorms + head (+ last 2 blocks), mirror-image averaging.",
                                                              "Whole-frame branch: frozen CLIP ViT-B/16 + logistic probe on the video area."], size=10.5)
panel(s, 5.1, 2.6, 4.4, 2.15, "Built for the phone channel", ["Academic videos re-encoded like a phone shows them for training.",
                                                              "One person tracked across frames; a reel is judged by the majority of clean frames."], size=10.5)
panel(s, 0.5, 4.9, 4.4, 1.95, "Explainable and honest", ["Heatmaps for face verdicts; every result says it is an estimate, not proof.", "UNCERTAIN instead of guessing on stills that only the AI probe flags."], size=10.5)
panel(s, 5.1, 4.9, 4.4, 1.95, "Closed loop", ["'Was this right?' sends wrong verdicts and the media to the backend for retraining.", "57 labels collected during testing."], size=10.5, border=RED)
add(s, "Proposed solution", P, "Our solution is a five-step chain: capture the screen, gate on faces and quality, detect with two independent branches, decide per reel, and explain. The two branches are decoupled on purpose: one looks at a face, the other at the whole frame, so a face-less AI video still gets caught.")

# 14 ── Architecture
s = new("System Architecture (7 Layers)")
layers = [("L1 Mobile acquisition", "Android foreground service, MediaProjection screen capture, 1 fps JPEG q92, scroll tracking"),
          ("L2 Ingestion microservice", "FastAPI + Uvicorn, X-API-Key authentication, in-memory decode, session handling"),
          ("L3 Face extraction + quality gate", "MTCNN detection, tracking, blur / face-size / confidence checks (faces under 120 px skipped)"),
          ("L4 Dual-branch forensic engine", "Face: OpenCLIP ViT-L/14 | Whole frame: CLIP ViT-B/16 probe | FFT + skin / seam analysers"),
          ("L5 Decision layer", "Calibrated REAL / UNCERTAIN / DEEPFAKE, authentic-face guard, still-photo rule, reel consensus"),
          ("L6 Explainability", "Grad-CAM heatmap over the primary face, alpha-blended on the frame"),
          ("L7 Edge HCI + storage", "Floating pill, alerts, feedback card; SQLite audit log, React dashboard")]
for i, (t, b) in enumerate(layers):
    y = 1.25 + i * 0.8
    label(s, 0.5, y, 2.7, 0.7, t, fill=RED if i == 3 else NAVY, tsize=11)
    rect(s, 3.3, y, 6.2, 0.7, S["card"], S["line"])
    text(s, 3.4, y + 0.05, 6.0, 0.62, [(b, dict(size=10.5))], anchor=MSO_ANCHOR.MIDDLE)
add(s, "System architecture", P, "The seven layers from the Black Book. The red layer, L4, is where the new work lives: the dual-branch forensic engine. Everything above it feeds clean, face-cropped frames; everything below it turns scores into a verdict, a heatmap and a stored record.")

# 15 ── Pipeline and decision logic
s = new("Detection Pipeline and Decision Logic", 22)
panel(s, 0.5, 1.2, 4.5, 2.65, "Per frame", ["P_face = sigmoid(w.z + b) from the ViT-L/14 embedding, averaged with its mirror image.",
                                            "P_ai from the ViT-B/16 embedding of the video area.",
                                            "A calibration map puts the chosen raw threshold on the shared 0.72 decision line.",
                                            "A verified authentic face stops the AI probe from overriding it."], size=10.5)
panel(s, 5.15, 1.2, 4.35, 2.65, "Per reel / video", ["Scroll detector splits reels by frame similarity.",
                                                    "Reel = DEEPFAKE when at least 50% of clean frames are flagged; REAL when few are; else UNCERTAIN.",
                                                    "Video scan: score at least 70% and at least 70% of frames flagged.",
                                                    "Still photo with a high AI score: UNCERTAIN, AI risk shown."], size=10.5)
table(s, 0.5, 4.05, 9.0, [3.6, 2.2, 3.2], [
    ["Setting", "Final value", "Chosen how"],
    ["Face frame threshold (raw probability)", "0.42", "validation videos"],
    ["Reel flag ratio / min. clean frames", "50% / 2", "validation videos / code default"],
    ["Video-scan flag level, flagged-frame share", "70% / 70%", "held-out grid, set with the team"],
    ["AI-generated flag level", "85%", "set from live feedback"],
    ["Min. face size / blur gate (Laplacian)", "120 px / 3.0", "H.264 phone video statistics"],
], size=10.5, row_h=0.45)
add(s, "Pipeline and decision logic", P, "Per frame, each branch gives a probability. Per reel we do not trust a single frame: we take a vote across the clean frames. The table lists every final setting and how it was chosen - thresholds came from validation videos, and the video flag level was set with the team from a held-out trade-off grid.")

# 16 ── Software and hardware
s = new("Software and Hardware Requirements", 22)
table(s, 0.4, 1.15, 9.2, [2.3, 3.6, 3.3], [
    ["Software", "Specification", "Role"],
    ["Flutter / Dart + Kotlin", "Android client, native foreground service", "Screen capture, overlay, scan screens, feedback"],
    ["FastAPI + Uvicorn (Python)", "Async REST API, OpenAPI docs, API-key auth", "Inference endpoints, history, metrics, feedback"],
    ["PyTorch + OpenCLIP", "CUDA, fp16, gradient checkpointing", "Training and serving ViT-L/14 and ViT-B/16"],
    ["MTCNN + OpenCV", "Face detection, landmarks, blur / FFT analysis", "Face crops and quality gate"],
    ["ffmpeg", "x264 encode, scaling", "Phone-channel simulation of training videos"],
    ["SQLite (WAL)", "Audit log and feedback tables", "10,600+ detections, 57 feedback labels"],
    ["React + Vite", "Web dashboard served at /dashboard", "Live feed, KPIs, feedback queue"],
], size=10, row_h=0.43)
table(s, 0.4, 4.75, 9.2, [2.3, 3.6, 3.3], [
    ["Hardware", "Specification", "Role"],
    ["Workstation GPU", "NVIDIA RTX 3050 Ti laptop GPU, 4 GB VRAM", "Training and live inference"],
    ["Android phone", "Android 10+, screen-capture permission", "Client under test, 1 frame per second"],
    ["Network", "Wi-Fi + ngrok tunnel", "Phone to backend, X-API-Key secured"],
], size=10, row_h=0.43)
add(s, "Software and hardware", P, "Software stack on top, hardware below. One honest constraint: a 4 GB laptop GPU. That shaped our training - fp16, gradient checkpointing, and stopping the backend whenever we train.")

# 17 ── Datasets
s = new("Datasets and Training Setup", 22)
dsn = ["FakeAVCeleb", "Google DFD", "FF++ c23", "Celeb-DF v2", "DFDC", "Phone-channel crops", "Kinetics faces", "Instagram reels", "Own clips"]
dsv = [66.2, 26.4, 22.4, 18.5, 9.0, 6.1, 3.7, 2.6, 1.8]
bar_chart(s, 0.4, 1.15, 5.6, 4.7, dsn[::-1], {"Training crops (thousands)": dsv[::-1]}, [BLUE], title="Training crops by source (thousands)", fmt="0.0", horizontal=True,
          point_colors=([BLUE] * 9)[::-1], size=9.5, gap=35, vmin=0, vmax=80)
panel(s, 6.15, 1.15, 3.4, 4.7, "Training recipe", ["OpenCLIP ViT-L/14, fp16 on a 4 GB GPU.", "v6: LayerNorms + head only (103k of 304M weights).",
                                                  "v6 improved (final): last 2 blocks also tuned (25.3M weights, low rate), phone-channel crops, and a re-chosen threshold.",
                                                  "Equal sampling per source and label; split by identity or video.", "Epoch and thresholds chosen on validation videos only."], size=10)
text(s, 0.4, 5.95, 9.2, 1.0, [("Whole-frame AI probe (Black Book, Ch. 4): trained on Sora / Veo / Kling-style generator videos, Kahani AI-drama Shorts and real clips from Kinetics-700 and UCF101, split by generator and content class. The small phone-like sources are weighted up so they count.", dict(size=10.5, color=MUTED))])
add(s, "Datasets and training", P, "Eight public and in-house sources, about 155 thousand training crops. Notice the small bars: Instagram reels, own clips and phone-channel crops are small in count, but they are the ones that look like what the phone sees, so we weighted them up during training. Splits are by identity or video so nobody appears in both train and test.")

# 18 ── Android app
s = new("Implementation: Android Application")
screenshot(s, 0.5, 1.2, 2.2, 4.6, 1, "Live monitoring: floating pill over Instagram / YouTube")
screenshot(s, 2.85, 1.2, 2.2, 4.6, 2, "Deepfake alert + feedback card ('Was this right?')")
screenshot(s, 5.2, 1.2, 2.2, 4.6, 3, "Photo / Video analyzer result + Grad-CAM + estimate note")
panel(s, 7.55, 1.2, 2.0, 4.6, "Highlights", ["Foreground service, 1 frame per second.", "Detection-target selector: Both / Face / AI video.", "Result sheet with check breakdown.", "Estimate-not-proof note on every result."], size=9.5)
text(s, 0.5, 5.95, 9.0, 0.95, [("Flutter UI with a native Kotlin MediaProjection service; history works offline; sensitivity, scan mode and backend URL are settings. 'flutter analyze' reports no issues. APK: TrueFrame-X_v1.5_Release.", dict(size=11))])
add(s, "Android application", H, "This is the app a user sees. Left: live monitoring with a floating pill over Instagram. Middle: the alert and the Was-this-right card. Right: the photo and video analyzers with a heatmap and the note that every result is an estimate, not proof. The app is thin on purpose: capture, show, and collect feedback; the heavy lifting is on the backend.")

# 19 ── Backend + dashboard
s = new("Implementation: Backend and Web Dashboard", 22)
screenshot(s, 0.5, 1.2, 5.3, 2.9, 4, "Dashboard: live detection feed + confidence KPIs")
screenshot(s, 0.5, 4.25, 5.3, 2.6, 5, "Dashboard: feedback / retraining queue with saved media")
panel(s, 6.0, 1.2, 3.55, 2.9, "FastAPI backend", ["/detect, /detect/upload, /detect/batch, /analyze/video, /history, /metrics, /feedback.", "0.15 s model time, 0.25-0.32 s end to end per frame.",
                                                 "API-key auth, SQLite (WAL) audit log.", "15 automated tests pass."], size=10)
panel(s, 6.0, 4.25, 3.55, 2.6, "React dashboard", ["Served by the backend at /dashboard.", "Live feed, confidence distribution, model KPIs.", "Feedback queue with Grad-CAM evidence.", "Builds cleanly with Vite."], size=10, border=RED)
add(s, "Backend and dashboard", H, "The backend exposes a documented REST API and stores every detection. The web dashboard is the monitoring side of the ecosystem: a live feed, KPI charts and the feedback queue, so a reviewer can watch what the phones are sending and what users marked as wrong. Paste the dashboard screenshots here.")

# 20 ── Feedback loop
s = new("Human-in-the-Loop Feedback Loop: How the Model Keeps Improving", 22)
flow(s, 1.35, [("1. Detect", "app shows a verdict"), ("2. Tap", "'Was this right?'"), ("3. Upload", "media + label to /feedback"),
               ("4. Review", "dashboard feedback queue"), ("5. Retrain", "added to training data")], h=1.0)
screenshot(s, 0.5, 2.7, 4.3, 3.2, 6, "Result screen with 'Was this right?' Correct / Wrong buttons")
panel(s, 5.0, 2.7, 4.5, 3.2, "How it helps the model", ["Wrong verdicts reveal the cases the model cannot handle yet.", "Verified real reels become new real examples; missed fakes become new fake examples.",
                                                    "Retraining on them corrects those mistakes in the next model version.",
                                                    "Feedback from testing guided our diagnosis of hard real reels."], size=10.5, border=RED)
text(s, 0.5, 6.1, 9.0, 0.8, [("Feedback was sent only for cases we chose to report, mainly mistakes, not for every correct detection, so it is not an accuracy measure. Retraining is manual and controlled, not automatic; training stops the backend first (4 GB GPU).", dict(size=11, color=MUTED, italic=True))])
add(s, "Feedback loop", H, "This is the feedback loop. After a verdict the user can tap Was this right. The clip and label go to the backend and appear in the dashboard queue, where a reviewer checks them. Verified real reels become new real training examples and missed fakes become new fake examples. When we retrain, the model learns from exactly the cases it got wrong. We did not give feedback on every correct detection; we reported selected cases, mostly mistakes, so these labels say nothing about accuracy. Retraining is manual, not automatic.")

# 21 ── Chapter 1: baseline
s = new("Chapter 1: Reproducing the Paper Baseline", 22)
bar_chart(s, 0.4, 1.15, 5.4, 3.6, ["Celeb-DF v2 (trained on it)", "FaceForensics++ (unseen)", "SocialDF reels (unseen, in the wild)"], {"AUC": [0.968, 0.634, 0.390]}, [BLUE],
          title="EfficientNet-B4 baseline: AUC", fmt="0.000", vmin=0, vmax=1.1, point_colors=[GREEN, AMBER, RED], size=9.5, gap=45)
panel(s, 6.0, 1.15, 3.55, 3.6, "Phase I result (Black Book Ch. 4)", ["96.72% validation accuracy, best epoch 18.", "True-real rate 95.8%, true-fake rate 93.9%.", "AUC 0.968, average precision 0.962.", "Reproduces the claim of our implementation paper."], size=10.5)
panel(s, 0.4, 4.95, 9.15, 1.9, "Phase II finding", ["On a different benchmark the same model dropped to 0.634 AUC; on real Instagram reels it scored 0.390, worse than random guessing.",
                                                  "It had learned dataset-specific blending seams and clean-pixel statistics, not 'what a fake looks like'. Whole-frame AI video (Sora, Veo, Kling) has no seam at all."], size=11, border=RED)
add(s, "Chapter 1 - baseline", Y, "Chapter one. We first reproduced the published baseline: EfficientNet-B4 on Celeb-DF v2 gives 96.72% validation accuracy and 0.968 AUC. Then we tested it on data it had never seen: 0.634 on FaceForensics++ and 0.390 on real Instagram reels. That is worse than guessing. The model learned the dataset, not deepfakes. This is the finding that drove everything after it.")

# 22 ── Chapter 2: foundation model
s = new("Chapter 2: Moving to a Foundation Model", 22)
bar_chart(s, 0.4, 1.15, 5.9, 4.1, ["FaceForensics++ AUC", "SocialDF (in the wild) AUC"],
          {"EfficientNet-B4 (paper baseline)": [0.634, 0.390], "CLIP ViT-L/14, first version (v0)": [0.904, 0.619], "CLIP ViT-L/14, v6": [0.907, 0.834]},
          [GREY, BLUE, GREEN], title="Held-out video AUC across milestone models", fmt="0.00", vmin=0, vmax=1.1, size=9.5, gap=60)
panel(s, 6.45, 1.15, 3.1, 4.1, "Why CLIP, and why only LayerNorms", ["CLIP learned from 400M image-text pairs: features survive compression better.",
                                                                     "GenD (2025): tuning only LayerNorms + head prevents forgetting.",
                                                                     "103k of 304M weights trained: hard to overfit one dataset.",
                                                                     "Probe on frozen features (Ojha et al., 2023) became our AI-video branch."], size=10)
text(s, 0.4, 5.4, 9.2, 1.5, [("Intermediate runs between these milestones (other EfficientNet fine-tunes, a ViT-B/16 face probe and several ViT-L/14 data-mixing iterations) are omitted: they were stepping stones and are listed in the project hand-off notes. Sources: Black Book Ch. 4 and model log; CLIP, Ojha et al. (2023) and GenD (2025).", dict(size=10, color=MUTED, italic=True))])
add(s, "Chapter 2 - foundation model", Y, "Chapter two. We replaced the CNN with an OpenCLIP ViT-L/14 and trained only its LayerNorms and a small head, following GenD. Look at the grey, blue and green bars: FaceForensics plus-plus AUC goes from 0.63 to 0.91, and in-the-wild social AUC goes from 0.39 to 0.83. We deliberately show only the milestone models; the stepping-stone runs between them are in our hand-off notes.")

# 23 ── Chapter 3: v6 benchmark champion
s = new("Chapter 3: The Benchmark Champion (v6)", 22)
bar_chart(s, 0.4, 1.15, 5.8, 3.9, ["Celeb-DF v2", "DFDC", "Google DFD", "FF++", "SocialDF", "Own clips (n=13)"], {"Video AUC": [0.989, 0.981, 0.971, 0.907, 0.834, 0.733]}, [BLUE],
          title="Held-out video AUC by source (v6)", fmt="0.000", vmin=0.5, vmax=1.0, point_colors=[GREEN, GREEN, GREEN, BLUE, RED, RED], size=9.5, gap=45)
for i, (k, v) in enumerate([("98.3%", "overall AUC, 5,263 held-out videos"), ("94.8%", "overall accuracy"), ("94.9%", "fakes caught"), ("6.6%", "real videos flagged")]):
    tile(s, 6.4 + (i % 2) * 1.6, 1.15 + (i // 2) * 1.35, 1.5, 1.25, k, v, bsize=20)
panel(s, 6.4, 3.95, 3.15, 1.1, "Read with care", ["Clean benchmark videos overstate phone accuracy."], size=10, border=RED)
panel(s, 0.4, 5.25, 9.15, 1.65, "Where it was weak, and why", ["SocialDF AUC 0.83, yet only 16% of its fakes were caught at the shipped threshold 0.65 (accuracy 30.5%).",
                                                              "About 45% of SocialDF 'fake' crops come from AI voice-over accounts: real faces, fake audio. No visual model can see these."], size=10.5, border=RED)
add(s, "Chapter 3 - benchmark champion", Y, "Chapter three. Model v6 trained on eight sources reached 0.983 AUC on 5,263 held-out videos: 94.9% of fakes caught and 6.6% of real videos flagged. The social-media bar is the warning sign: AUC 0.83, but at our shipped threshold only 16% of those fakes were caught. And a large part of SocialDF is voice-over fakes with real faces, which a visual model cannot detect - that is a limit we state openly.")

# 24 ── Chapter 4: live reality
s = new("Chapter 4: The Live Phone Reality", 22)
rect(s, 0.5, 1.2, 3.0, 2.3, S["card"], RED, lw=2)
text(s, 0.5, 1.3, 3.0, 1.0, [("30-40%", dict(size=38, bold=True, color=RED, align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.MIDDLE)
text(s, 0.6, 2.4, 2.8, 1.0, [("accuracy in the first live phone trials, against 90%+ on benchmarks", dict(size=11, align=PP_ALIGN.CENTER))])
screenshot(s, 3.7, 1.2, 2.9, 2.3, 7, "In-app example: a real reel wrongly marked deepfake")
panel(s, 6.8, 1.2, 2.75, 2.3, "Symptom in the log", ["One reel's frame score swung between 0.09 and 0.99.", "7 of 24 wrongly flagged real frames were tiny faces and avatars (28-87 px)."], size=10, border=RED)
text(s, 0.5, 3.65, 9.0, 0.4, [("Four causes found by reading our own code and data", dict(size=13, bold=True, color=NAVY))])
causes = [("Compression shortcut", "Compressed look correlated with REAL in training: all reels were real, all academic fakes were clean."),
          ("Over-strict threshold", "0.65 was tuned for celebrity false alarms and cost recall."),
          ("Single-frame verdicts", "Two noisy frames could condemn a whole reel."),
          ("Person flipping", "The largest face won each frame, so two people alternated.")]
for i, (t, b) in enumerate(causes):
    x = 0.5 + (i % 2) * 4.55
    y = 4.1 + (i // 2) * 1.4
    rect(s, x, y, 4.4, 1.25, S["card"], S["line"])
    text(s, x + 0.1, y + 0.05, 4.2, 1.15, [(f"{i + 1}. {t}", dict(size=12, bold=True, color=NAVY, after=3)), (b, dict(size=10.5))])
add(s, "Chapter 4 - live reality", H, "Chapter four, the turning point. Once the app ran on a real phone, accuracy fell to 30-40%. We did not blame the model first; we read our code and data and found four causes: the compression shortcut, a threshold tuned for the wrong problem, single frames deciding a whole reel, and the app switching between two people. Each one has a matching fix on the next slide.")

# 25 ── Chapter 5: the fix
s = new("Chapter 5: Teaching the Model the Phone Channel", 21)
flow(s, 1.2, [("Clean video", "Celeb-DF / FF++"), ("Compress", "x264, CRF 23-35"), ("Upscale", "to 1080 px wide"), ("JPEG q92", "as the app sends"), ("Crop face", "MTCNN, then train")], h=0.9)
panel(s, 0.5, 2.3, 4.4, 2.2, "The problem, in plain words", ["Our real training reels were compressed (blocky, soft); our fake training videos came from clean research datasets.", "The model learned a shortcut: 'blocky = real, sharp = fake'. On a phone every frame is blocky, so it was fooled."], size=10.5, border=RED)
screenshot(s, 5.1, 2.3, 4.45, 2.2, 8, "Side by side: original face crop vs phone-channel crop (blocky, soft)")
panel(s, 0.5, 4.65, 4.4, 2.25, "What we did", ["Took the clean real and fake videos and damaged them exactly the way the app's pipeline does.", "Trained on those copies: real and fake now look equally compressed, so the shortcut disappears and the model must find real manipulation traces."], size=10.5)
for i, (k, v) in enumerate([("2,102", "videos re-encoded"), ("8,926", "phone-like face crops"), ("6.1k", "of them in training")]):
    tile(s, 5.1 + i * 1.5, 4.65, 1.42, 1.25, k, v, bsize=20)
text(s, 5.1, 6.0, 4.45, 0.9, [("Result: compression is the same for both classes, so it can no longer give the answer away.", dict(size=11, bold=True, color=NAVY))])
add(s, "Chapter 5 - teaching the phone channel", P, "Chapter five, in plain words. The problem: our real training reels were compressed, while our fake training videos were clean research clips. The model learned the shortcut blocky means real, sharp means fake - and on a phone everything is blocky, so it failed. The fix: take the clean real and fake videos and degrade them exactly like the app does - x264 compression, upscale to 1080 pixels, JPEG at quality 92, then crop the face. That gave 8,926 crops from 2,102 videos. Now compression looks the same for both classes, so it cannot give the answer away and the model has to find real manipulation traces. Paste screenshot 8: an original crop next to its phone-channel version.")

s = new("Chapter 5: One Fix per Cause", 22)
table(s, 0.5, 1.3, 9.05, [3.0, 6.05], [
    ["Cause found in Chapter 4", "Fix we applied"],
    ["Compression shortcut", "Train on phone-channel copies of real and fake: compression no longer reveals the label"],
    ["Over-strict threshold", "Thresholds picked on validation reels with a real-recall constraint, scored once on test"],
    ["Single-frame verdicts", "Majority vote per reel (50% of clean frames) and a minimum of 2 clean frames"],
    ["Person flipping / tiny faces", "IoU person tracking; faces under 120 px become UNCERTAIN; blur gate relaxed 6.0 to 3.0"],
], size=12, row_h=0.75)
panel(s, 0.5, 5.0, 9.05, 1.8, "Together", ["Each fix targets one cause we could verify in the code or data.", "After them, balanced accuracy on held-out phone-like video is about 80% (next slide), against 30-40% in the first live phone trials. These are different test sets, so read it as a direction, not a like-for-like gain."], size=11.5)
add(s, "Chapter 5 - one fix per cause", P, "One fix for each cause from chapter four. Phone-channel training removes the compression shortcut. Thresholds are chosen on validation reels and scored once on test. A reel is judged by a majority vote with at least two clean frames, and faces under 120 pixels are marked uncertain, with person tracking so two people do not alternate. Together they take us to about 80 percent balanced accuracy on held-out phone-like video, from 30 to 40 percent in the first live trials. Different test sets, so a direction, not a like-for-like gain.")

# 26 ── v6 and v6 improved
o = AN["ops"]
s = new("Chapter 6: v6 and Its Improvements", 20)
rows = [["Model", "Change", "Operating point", "Fakes caught", "Real kept", "Balanced", "AUC"]]
for v, nm, ch, op in (("v6", "v6", "LayerNorm + head only", "thr 0.22, ratio 0.60 (recalibrated)"),
                      ("v7", "v6 improved (final)", "+ last 2 blocks, phone-channel crops", "thr 0.42, ratio 0.50")):
    a = o[v]["SOCIAL"]
    rows.append([nm, ch, op, pct(a[0] * 100), pct(a[1] * 100), f"{a[2] * 100:.1f}%", f"{AN[v]['auc_social_test']:.3f}"])
table(s, 0.35, 1.15, 9.3, [1.5, 2.6, 1.9, 0.95, 0.85, 0.8, 0.7], rows, size=10, row_h=0.6, hl_rows=(2,))
cats = ["Phone-channel (Celeb-DF/FF++)", "Celeb-DF", "FF++", "All phone-like pooled"]
keys = ["chan", "cdf", "ff", "SOCIAL"]
bar_chart(s, 0.35, 3.1, 5.8, 3.8, cats, {"v6": [round(o["v6"][k][2] * 100, 1) for k in keys], "v6 improved": [round(o["v7"][k][2] * 100, 1) for k in keys]}, [GREY, GREEN],
          title="Balanced accuracy on held-out test videos (%)", fmt="0", vmin=50, vmax=100, size=9, gap=50)
panel(s, 6.3, 3.1, 3.25, 3.8, "Changes made to improve v6", ["Last 2 transformer blocks also tuned at a low learning rate.", "Phone-channel crops added to training (Chapter 5).",
                                                              "Reel threshold (0.42) and vote ratio (50%) re-chosen on validation videos only."], size=10, border=RED)
src(s, f"n = 123 fake / 190 real held-out phone-like videos. Both are about 80%; v6 improved gains a little on both sides: real kept {pct(o['v6']['SOCIAL'][1] * 100)} to {pct(o['v7']['SOCIAL'][1] * 100)}, fakes caught {pct(o['v6']['SOCIAL'][0] * 100)} to {pct(o['v7']['SOCIAL'][0] * 100)}.")
add(s, "Chapter 6 - v6 improved", Y, f"Chapter six. v6 is our model; we improved it in a few small steps - tuning the last two blocks, adding phone-channel crops, and re-choosing the threshold on validation data. We call the result v6 improved. On the same held-out phone-like videos both are about 80% balanced accuracy and the gain is small and on both sides: v6 improved catches {pct(o['v7']['SOCIAL'][0] * 100)} of fakes instead of {pct(o['v6']['SOCIAL'][0] * 100)} and keeps {pct(o['v7']['SOCIAL'][1] * 100)} of real reels instead of {pct(o['v6']['SOCIAL'][1] * 100)}. We call it an improvement, not a leap.")

# 27 ── Trade-off curves
def curve(v):
    pts = {(round((1 - r[2]) * 100, 1), round(r[1] * 100, 1)) for r in AN[v]["sweep"]}
    pts |= {(0.0, 0.0), (100.0, 100.0)}
    return sorted(pts)
s = new("The Operating Point: 80% Caught / 82% Kept", 22)
v6p = (100 - o["v6"]["SOCIAL"][1] * 100, o["v6"]["SOCIAL"][0] * 100, GREY)
v8p = (100 - o["v7"]["SOCIAL"][1] * 100, o["v7"]["SOCIAL"][0] * 100, GREEN)
xy_chart(s, 0.35, 1.15, 5.9, 4.4, {"v6": curve("v6"), "v6 improved": curve("v7"), "Chance": [(0, 0), (100, 100)]}, [GREY, GREEN, RGBColor(0xCC, 0xCC, 0xCC)],
         title="Reel-level trade-off (threshold swept)", xtitle="Real reels wrongly flagged (%)", ytitle="Fakes caught (%)", xmin=0, xmax=100, ymin=0, ymax=100,
         points={"v6 recalibrated point": v6p, "v6 improved (final)": v8p})
table(s, 6.4, 1.15, 3.2, [1.3, 0.95, 0.95], [["", "v6", "v6 improved"], ["Fakes caught", pct(o["v6"]["SOCIAL"][0] * 100), pct(o["v7"]["SOCIAL"][0] * 100)], ["Real kept", pct(o["v6"]["SOCIAL"][1] * 100), pct(o["v7"]["SOCIAL"][1] * 100)], ["Balanced", f'{o["v6"]["SOCIAL"][2] * 100:.1f}%', f'{o["v7"]["SOCIAL"][2] * 100:.1f}%']], size=10, row_h=0.5, hl_rows=(3,))
panel(s, 6.4, 3.8, 3.2, 3.05, "How to read", ["Moving along a curve trades one error for the other.", "v6 improved sits slightly above v6, but the curves are close: most of the gain is choosing a good point."], size=10)
text(s, 0.35, 5.7, 5.9, 1.2, [("We chose a balanced point on the curve: about 80% of fakes caught and 82% of real reels kept on the held-out phone-like test.", dict(size=10.5, color=MUTED))])
add(s, "Operating point", Y, "This chart is the key to the trade-off. Each curve sweeps the threshold; along a curve you can only trade one error for the other. v6 improved sits a little above v6, so part of the gain is a better model and part is a better threshold. Our dot is a balanced point: about 80 percent of fakes caught and 82 percent of real reels kept. The table on the right compares the two models at their chosen points.")

# 28 ── Confusion matrix + formulas
c = AN["final_confusion"]
tp, fn, fp, tn = c["tp"], c["fn"], c["fp"], c["tn"]
n = tp + fn + fp + tn
prec, rec, spec = tp / (tp + fp), tp / (tp + fn), tn / (tn + fp)
f1 = 2 * prec * rec / (prec + rec)
s = new("Metrics: Confusion Matrix of the Final Model", 21)
gx, gy = 0.5, 1.7
text(s, gx + 1.2, 1.2, 3.6, 0.4, [("Predicted", dict(size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER))])
for j, t in enumerate(["FAKE", "REAL"]):
    text(s, gx + 1.2 + j * 1.8, 1.5, 1.8, 0.3, [(t, dict(size=11, bold=True, color=MUTED, align=PP_ALIGN.CENTER))])
for i, (rt, vals) in enumerate((("Actual FAKE", [(tp, "TP: fake caught", GREEN), (fn, "FN: fake missed", RED)]), ("Actual REAL", [(fp, "FP: real flagged", RED), (tn, "TN: real kept", GREEN)]))):
    text(s, 0.35, gy + 0.9 + i * 1.7, 1.3, 0.5, [(rt, dict(size=11, bold=True, color=MUTED))])
    for j, (num, nm, col) in enumerate(vals):
        rect(s, gx + 1.2 + j * 1.8, gy + 0.3 + i * 1.7, 1.7, 1.6, S["card"], col, lw=2.5)
        text(s, gx + 1.2 + j * 1.8, gy + 0.45 + i * 1.7, 1.7, 0.9, [(str(num), dict(size=32, bold=True, color=col, align=PP_ALIGN.CENTER))], anchor=MSO_ANCHOR.MIDDLE)
        text(s, gx + 1.2 + j * 1.8, gy + 1.3 + i * 1.7, 1.7, 0.4, [(nm, dict(size=11, color=MUTED, align=PP_ALIGN.CENTER))])
text(s, 0.5, 5.35, 5.0, 0.8, [(f"{tp + fn} fake and {fp + tn} real held-out phone-like videos, final model, v6 improved (threshold 0.42, reel ratio 50%).", dict(size=10, color=MUTED, italic=True))])
table(s, 5.35, 1.2, 4.25, [1.5, 1.7, 1.05], [
    ["Metric", "Formula", "Value"],
    ["Accuracy", f"(TP+TN)/N = {tp + tn}/{n}", f"{(tp + tn) / n * 100:.1f}%"],
    ["Precision", f"TP/(TP+FP) = {tp}/{tp + fp}", f"{prec * 100:.1f}%"],
    ["Recall", f"TP/(TP+FN) = {tp}/{tp + fn}", f"{rec * 100:.1f}%"],
    ["Specificity", f"TN/(TN+FP) = {tn}/{tn + fp}", f"{spec * 100:.1f}%"],
    ["F1", "2PR/(P+R)", f"{f1 * 100:.1f}%"],
    ["Balanced acc.", "(Recall+Spec.)/2", f"{(rec + spec) / 2 * 100:.1f}%"],
    ["False-alarm rate", f"FP/(FP+TN) = {fp}/{fp + tn}", f"{fp / (fp + tn) * 100:.1f}%"],
], size=10, row_h=0.5)
panel(s, 0.35, 6.0, 9.25, 0.95, "In plain words", [f"Of 100 reels we call fake, about {prec * 100:.0f} really are; of 100 fakes, we catch about {rec * 100:.0f}; of 100 real reels, we leave about {spec * 100:.0f} alone."], size=10.5, bullet=False)
add(s, "Metrics and confusion matrix", Y, f"Here is the confusion matrix of the final model, v6 improved. True positives {tp}: fakes caught. False negatives {fn}: fakes missed. False positives {fp}: real reels wrongly flagged. True negatives {tn}: real reels correctly left alone. From it: accuracy {(tp + tn) / n * 100:.1f}%, precision {prec * 100:.1f}%, recall {rec * 100:.1f}%, specificity {spec * 100:.1f}%, F1 {f1 * 100:.1f}%. Precision answers: when we say fake, how often are we right. Recall answers: of all fakes, how many did we find. Specificity answers: of all real, how many did we leave alone. We report balanced accuracy because the classes are not equal in size.")

# 29 ── Why majority vote
s = new("Why a Reel Vote Works", 24)
labels = ["0-10%", "10-20%", "20-30%", "30-40%", "40-50%", "50-60%", "60-70%", "70-80%", "80-90%", "90-100%"]
bar_chart(s, 0.35, 1.15, 6.2, 4.6, labels, {"Real videos (190)": AN["final_flagfrac_hist"]["real"], "Fake videos (123)": AN["final_flagfrac_hist"]["fake"]}, [BLUE, RED],
          title="Videos by share of frames flagged (v6 improved, phone-like test)", fmt="0", size=9, gap=40)
panel(s, 6.7, 1.15, 2.9, 4.6, "What it shows", ["155 of 190 real videos have under 30% of frames flagged.", "55 of 123 fakes have over 90% flagged.", "At the 50% cut, 34 of 190 real reels cross it, against 99 of 123 fakes.",
                                                 "The 50-60% bin (21 real, 19 fake) holds the hardest cases, right at the cut."], size=10)
text(s, 0.35, 5.9, 9.2, 1.0, [("Per-frame scores are bimodal: the same face can jump from 0.01 to 0.97 between frames. A single-frame rule would flag many real reels; the share of flagged frames is a far steadier signal.", dict(size=11.5, color=INK))])
add(s, "Why a reel vote works", P, "This is the reason for the majority vote. For each test video we measured what share of its frames were flagged. Real videos pile up on the left, fakes pile up on the right, so we cut at 50 percent. Frame-by-frame, the same face can swing from 0.01 to 0.97, so a single frame would be a poor judge.")

# 30 ── AI-video probe
s = new("Whole-Frame AI-Generated Video Probe", 22)
bar_chart(s, 0.4, 1.15, 5.6, 3.9, ["Sora 2 clips", "Veo 3.1 clips", "AI-drama Shorts", "Real Kinetics kept"], {"%": [88.0, 95.5, 100, 97.5]}, [BLUE],
          title="Unseen clips: share correctly classified (%, lower bound of range)", fmt="0.0", vmin=0, vmax=110, point_colors=[BLUE, BLUE, BLUE, GREEN], size=9.5, gap=45)
for i, (k, v) in enumerate([("0.9959", "test AUC (0.9950 after re-encode)"), ("97.5%", "balanced accuracy")]):
    tile(s, 6.2 + i * 1.7, 1.15, 1.6, 1.3, k, v, bsize=20)
panel(s, 6.2, 2.6, 3.3, 2.45, "Robustness and misses", ["JPEG drift q95 to q30, WhatsApp-style 360p: false alarms steady at 1.7%.", "Known miss: a photoreal image-to-video talking-head clip (score 0.18).", "Live flag level: 85%."], size=10, border=RED)
text(s, 0.4, 5.2, 9.2, 1.7, [("Frozen CLIP ViT-B/16 features + a logistic probe on the video area; no face needed. Trained and tested on generator-disjoint and content-class-disjoint splits, so test generators and scenes are unseen. Reported ranges: Sora 2 88.0-92.5%, Veo 3.1 95.5-97.0%, 7 of 7 AI-drama Shorts. Source: Black Book Chapter 4.", dict(size=10.5, color=MUTED))])
add(s, "AI-video probe", Y, "The second branch looks at the whole frame. On unseen generators it catches 88 to 92 percent of Sora 2 clips, 95 to 97 percent of Veo 3.1, and 7 of 7 AI-drama Shorts, while leaving 97.5 percent of real Kinetics clips alone. A known miss is a photoreal image-to-video talking-head clip - we show it, because hiding it would be dishonest.")

# 31 ── Live validation
s = new("Live Validation with the App", 23)
screenshot(s, 0.4, 1.15, 4.5, 3.4, 9, "Demo deepfake clip: DEEPFAKE alert on every frame")
screenshot(s, 5.05, 1.15, 4.5, 3.4, 10, "Real reel: AUTHENTIC / REAL result")
panel(s, 0.4, 4.7, 4.5, 2.2, "What we observed", ["10,600+ detections logged by the backend.", "Demo deepfake: caught on every sampled frame.", "It was in our training data, so it is not an unseen test."], size=10)
panel(s, 5.05, 4.7, 4.5, 2.2, "Still imperfect", ["Studio-lit or heavily compressed real reels can still flag; one test reel stayed at 78% of frames.", "An AI image-to-video clip was missed.", "Every result says: estimate, not proof."], size=10, border=RED)
add(s, "Live validation", H, "Live testing in the app. Paste the demo deepfake caught on the left and a real reel marked authentic on the right. Our demo deepfake is flagged on every sampled frame, but we are clear that it was in our training data, so that is not an unseen test. Some studio-lit real reels can still flag, and the app tells the user results are estimates.")

# 32 ── Limitations and lessons
s = new("Limitations and Lessons Learned", 23)
panel(s, 0.4, 1.2, 4.5, 3.3, "Limitations", ["Voice-over fakes (real face, AI voice) need an audio-visual lip-sync model.", "Per-frame scores ignore blinking and flicker.", "Newest face-swap tools (LivePortrait, FaceFusion) need fresh data.",
                                              "Inference runs on a GPU server; the phone needs a network."], size=10.5, border=RED)
panel(s, 5.05, 1.2, 4.5, 3.3, "Lessons", ["Benchmark AUC is not phone accuracy: evaluate per reel on phone-like video.", "Compression can become a shortcut for REAL: train on the channel you deploy on.",
                                           "Thresholds are a trade-off: choose on validation data and report the cost.", "More real social reels from many accounts is the best next investment."], size=10.5)
panel(s, 0.4, 4.7, 9.15, 2.2, "Reading a verdict", ["Results are estimates: new AI generators and heavy compression can cause mistakes, and the app says so on every result.",
                                                    "A real clip flagged by mistake can be marked Wrong in one tap and enters the retraining queue."], size=11)
add(s, "Limitations and lessons", H, "We want to be upfront about limits: voice-over fakes, no temporal model, brand-new face-swap tools and a server GPU. The lessons are the real outcome: evaluate on the channel you deploy on, watch for shortcuts like compression, and report threshold trade-offs honestly.")

# 33 ── Scope
s = new("Scope: Planned, Delivered and Future Work", 22)
table(s, 0.35, 1.15, 9.3, [3.0, 2.3, 4.0], [
    ["Item (Review-II plan)", "Status", "Note"],
    ["Spatial face branch + Grad-CAM", "Delivered, upgraded", "EfficientNet-B4 baseline, then CLIP ViT-L/14 (face); Grad-CAM from the CNN branch"],
    ["2D-FFT frequency analysis", "Delivered, reduced weight", "Shown as a check; compression raises it, so 25% weight in risk scores"],
    ["Whole-frame AI-generated video", "Delivered (new)", "Added after the literature review: CLIP ViT-B/16 probe"],
    ["Android monitoring + dashboard", "Delivered", "MediaProjection client, FastAPI backend, React dashboard"],
    ["Audio (voice-clone) branch", "Future work", "Needs a learned lip-sync model such as SyncNet"],
    ["On-device TFLite inference", "Future work", "ViT models run on the GPU server; INT8 conversion planned"],
], size=10.5, row_h=0.62)
text(s, 0.4, 5.7, 9.2, 1.2, [("Future scope: lip-sync audio branch, temporal model, LoRA multi-block tuning, modern face-swap data, automated feedback retraining, C2PA / watermark provenance checks.", dict(size=11.5, bold=True, color=NAVY))])
add(s, "Scope", H, "Planned versus delivered, row by row. The two future-work rows - audio and TFLite - were in the literature review and the Gantt chart; we are saying plainly that they were not built, and we show why the frequency branch has reduced weight.")

# 34 Gantt
g = kept["gantt"]
text(g, 0.8, 6.85, 8.0, 0.3, [("Audio-branch and TFLite/ONNX tasks were studied; delivered scope vs future work: see the Scope slide.", dict(size=9, color=MUTED))])
add(g, "Gantt chart", P, "The Gantt chart from Review-II. The footnote points to the scope slide, which separates delivered work from future work.")

# 35 Conclusion
s = new("Conclusion")
panel(s, 0.5, 1.25, 4.5, 4.9, "What we achieved", ["A working end-to-end system: Android capture, GPU backend, dashboard and feedback loop.", "A generalising CLIP face model: 98.3% AUC on 5,263 held-out benchmark videos.",
                                                  "An independent AI-video probe: 0.9959 AUC on held-out clips.", "Found why benchmark accuracy did not carry to the phone and fixed the verified causes: about 80% balanced accuracy on phone-like video.",
                                                  "Explainable, honest verdicts with a user feedback loop."], size=11.5)
panel(s, 5.1, 1.25, 4.4, 4.9, "What we learned", ["Evaluate per reel on phone-like video.", "Compression can become a shortcut for REAL.", "Thresholds are a trade-off; state the cost.", "More real social reels is the next investment."], size=11.5, border=RED)
text(s, 0.5, 6.3, 9.0, 0.7, [("Final model: v6 improved, threshold 0.42, reel ratio 50%, video flag level 70%, AI flag level 85%.", dict(size=12, bold=True, color=NAVY))])
add(s, "Conclusion", Y, "To conclude: we built a working end-to-end system, found a real domain gap that benchmarks hide, and fixed the causes we could verify, reaching about 80% balanced accuracy on phone-like video with 80% of fakes caught and 82% of real reels left alone. The final model is v6 improved. Thank you - we are happy to take questions and run the live demo.")

order += [kept["r1"], kept["r2"], kept["r3"]]
TALK += [("References 1/3 (as in Review-II)", Y, "Reference list as presented in Review-II."), ("References 2/3", Y, "Continuation."), ("References 3/3", Y, "Continuation.")]
for sl, (t_, who, note) in zip(order[-3:], TALK[-3:]):
    L.notes(sl, who, note)

# reorder + number
lst = prs.slides._sldIdLst
by_part = {id(prs.part.related_part(el.rId)): el for el in list(lst)}
for el in list(lst):
    lst.remove(el)
for sl in order:
    lst.append(by_part[id(sl.part)])


def set_number(slide, n):
    for sh in slide.shapes:
        if sh.has_text_frame and abs(sh.left - Inches(9.0)) < Inches(0.2) and abs(sh.top - Inches(7.0)) < Inches(0.2):
            sh.text_frame.paragraphs[0].runs[0].text = str(n)
            return
    nb = slide.shapes.add_textbox(Inches(9.0), Inches(7.0), Inches(0.6), Inches(0.4))
    p = nb.text_frame.paragraphs[0]
    p.text = str(n)
    p.font.name, p.font.size, p.font.color.rgb = S["font"], Pt(11), MUTED
    p.alignment = PP_ALIGN.RIGHT


for n, sl in enumerate(order, 1):
    if n > 1:
        set_number(sl, n)

prs.save(str(OUT))
print("saved", OUT, "slides:", len(prs.slides))
json.dump({"talk": TALK, "shots": L.SHOTS}, open(HERE / "final_talk.json", "w"), indent=1)
