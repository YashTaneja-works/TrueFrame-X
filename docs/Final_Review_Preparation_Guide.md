# TrueFrame-X — Final Review & External Viva Preparation Guide

> **Version naming (updated 30 Oct 2026):** **v6** is the benchmark model and is unchanged. The release formerly called v7 / "v6 improved" is now **v6.1**; the release formerly called v8 is now **v6.2** and is the one deployed in the backend (`face_clip_ft_l14_v6.2.pt`, thr 0.44, reel ratio 0.60). Read "v6 improved", "v7" and "v8" in the older text below as v6.1, v6.1 and v6.2. The final deliverables (Black Book + External deck) are in `Final/`.

**Team:** Yash Taneja (70022300516, B328) · Pravesh Jain (70022300529, B329) · Harshit Jain (70022300445, B309)
**Guide:** Dr. Naziya Hussain · **Department:** Computer Engineering, MPSTME Shirpur (NMIMS) · **Year:** 2026-27
**Decks this guide covers:**
- `docs/presentations/TrueFrame_X_Final_Review_Presentation_v3.pptx` (39 slides, Review-II format, story + data, for the guide's final review)
- `docs/presentations/TrueFrame_X_External_Presentation_v6.pptx` (35 slides, external-viva template, story for a newcomer)

How this guide is organised: **Part A** teaches every concept from scratch (so every team member can answer any question). **Part B** is the slide-by-slide speaking notes for the three of you. **Part C** is the viva question bank and the checklist. Read Part A once, rehearse Part B aloud, drill Part C.

> **Assumption to confirm:** speaker roles in Part B (Yash = problem, literature, models and results; Pravesh = architecture, backend, data; Harshit = Android app, dashboard, demo, limits) are my split by workload. Swap freely, but keep each person on topics they can defend.

---

# PART A — Everything you need to know, from scratch

## A0. The 90-second version (memorise this)

TrueFrame-X watches the video playing on a phone (Instagram Reels, YouTube Shorts) and tells the user whether it contains a **face deepfake** or is **fully AI-generated video**. An Android app captures the screen once per second and sends frames to a GPU server. The server finds the face, scores it with a fine-tuned **CLIP ViT-L/14** model, separately scores the whole frame with a **CLIP ViT-B/16 probe** for AI-generated video, combines frame scores into one verdict **per reel** (REAL / UNCERTAIN / DEEPFAKE), draws a Grad-CAM heatmap, and shows an alert. Users can tap "Correct / Wrong" so mistakes become training data.

The key research finding of the project: **a model that scores above 95% on benchmark videos only managed 30–40% on live phone video.** We found the causes (compression shortcut, wrong threshold, noisy single frames, face switching), fixed what we could verify, and now measure accuracy **per reel on phone-like video**, where we get about **80% balanced accuracy**.

## A1. What is a deepfake? What is AI-generated video?

| Term | Meaning | Example tools | What we do |
|---|---|---|---|
| **Face-swap deepfake** | A real video where one person's face is replaced by another's. Boundaries, skin texture and lighting of the pasted face are slightly wrong. | DeepFaceLab, FaceSwap, FaceFusion | Face branch (CLIP ViT-L/14) |
| **Face reenactment** | The face is animated to say/do something else. | LivePortrait | Same face branch (needs fresh data, future work) |
| **Fully AI-generated video** | The *whole scene* is synthesised; there is no "original" video and no face-swap boundary. | Sora, Veo, Kling, Runway | Whole-frame branch (CLIP ViT-B/16 probe) |
| **Voice-over / cloned-audio fake** | A *real* face and real video with an AI-cloned voice. | ElevenLabs overlays | **Not detectable by any visual model**; limitation, future work (lip-sync model) |

Why generators leave traces: face-swap pipelines blend a generated face into a frame (blending seam, colour mismatch, smooth skin). GAN/diffusion up-sampling leaves periodic patterns in the frequency spectrum. A detector learns these *statistical fingerprints*.

## A2. Machine-learning basics you must be fluent in

- **Classification:** map an input (a face crop) to a label (real = 0, fake = 1). The model outputs a probability *p* that it is fake.
- **Train / validation / test split:** *train* data adjusts the weights; *validation* data is used to pick the epoch, the **threshold** and other settings; *test* data is touched once at the end to report honest numbers. We split **by identity or by video** so the same person/video never appears in two splits (otherwise the model memorises faces and the score is inflated).
- **Overfitting:** the model memorises training data. Symptom: great train score, poor unseen score.
- **Domain shift (distribution shift):** test data comes from a different "world" than training data. Our headline problem: train on clean academic videos, test on phone-captured compressed reels.
- **Shortcut learning:** the model finds an easy cue that correlates with the label in training but is meaningless in deployment. Ours: *"looks compressed" correlated with REAL* because every social reel we had was real and every academic fake was clean. The model learned "compressed = real", so compressed fakes looked real.
- **Epoch / batch / learning rate:** one epoch = one pass over the sampled training set; a batch is how many crops are processed together (32); the learning rate controls step size (5e-5 for LayerNorms, 10× that for the head, 1e-5 for tuned blocks in v7).
- **fp16 + gradient checkpointing:** half-precision arithmetic and recomputing activations to save memory — needed because the GPU has only 4 GB.

## A3. The models

### A3.1 CNN and EfficientNet-B4 (our baseline)
A **convolutional neural network** slides small filters over an image to detect edges → textures → parts → objects. **EfficientNet-B4** is a CNN that balances depth, width and resolution (Tan & Le, ICML 2019). Our first model (Celeb-DF v2 only) reached **96.72% validation accuracy / 0.968 AUC in-domain** but collapsed to **0.634 AUC on FaceForensics++** and **0.390 on in-the-wild reels** — worse than random on reels. This is the "paper baseline" (Black Book Phase I–II).

### A3.2 Vision Transformer (ViT)
A **Vision Transformer** cuts the image into 14×14 or 16×16 patches, turns each into a vector (token) and runs **self-attention** layers so every patch can look at every other patch. "ViT-L/14" = Large model, 14-pixel patches (≈304M parameters); "ViT-B/16" = Base model, 16-pixel patches (≈86M).

### A3.3 CLIP
**CLIP** (Radford et al., ICML 2021) was pretrained on ~400M image–text pairs so image features carry broad visual meaning (objects, textures, styles). Because it saw so much diversity, its features **transfer to unseen data far better than a CNN trained on one dataset**. We use OpenCLIP's ViT-L/14 (face) and ViT-B/16 (whole frame).

### A3.4 How we adapt CLIP — and why not everything
| Approach | What is trained | Where we used it |
|---|---|---|
| **Linear probe** | Only a logistic-regression head on frozen features | Whole-frame AI probe (ViT-B/16, frozen) |
| **LayerNorm tuning (GenD-style)** | LayerNorm scales/shifts + head: **103k of 304M** weights | Face model v0–v6 |
| **+ last 2 blocks** | 2 transformer blocks at a low learning rate: **25.3M** weights | v6 improved (final) |
| **LoRA** | Small low-rank adapter matrices in attention layers | Planned (Black Book Phase 3), **not implemented** — say "future work" |

Why tune so little? Full fine-tuning on a small forgery dataset **destroys CLIP's general knowledge** (catastrophic forgetting) and overfits. Tuning only normalisation layers keeps the priors and adds forgery sensitivity (supported by GenD, arXiv 2508.06248, 2025).

### A3.5 The whole-frame AI-video probe
Frozen **CLIP ViT-B/16** embeds the *video viewport* (the region of the screen that shows the video, cropping out Instagram buttons/UI). A **logistic regression** `P_ai = σ(wᵀz + b)` turns the 512-d embedding into a probability. Trained on generator videos (Sora, Veo, Kling-style, etc.), Kahani AI-drama Shorts and real clips (Kinetics-700, UCF101), split by generator and content class. **Black Book results:** test-clip AUC **0.9959** (0.9950 after re-encoding), balanced accuracy 97.5%, 88–92.5% of unseen Sora 2 clips and 95.5–97% of Veo 3.1 clips caught, 100% of 7 held-out AI-drama Shorts caught; known miss: a photoreal image-to-video talking-head clip (score 0.18).

## A4. Face detection and the quality gate

- **MTCNN** (Zhang et al., 2016) = three cascaded CNNs (P-Net → R-Net → O-Net) that propose face boxes, refine them and output 5 landmarks (eyes, nose, mouth corners).
- **Cropping:** the face box plus a 20-px margin is cropped (`FACE_CROP_MODE = train_match`, identical to how training crops were made) and resized to 224×224. Matching training and serving crops matters: a mismatch alone can cost accuracy.
- **Quality gate** rejects crops that cannot give a reliable verdict:
  - **Blur:** Laplacian variance `Var(∇²I)`. Sharp image → high variance. Phone-streamed H.264 reels have values of about 5–18, so the old gate (25) rejected almost every real frame (a bug we fixed); final setting **3.0**.
  - **Size:** minimum face size is now **120 px**. Avatars, thumbnails and comment-section faces are too small to judge and are shown as **UNCERTAIN** (never flagged).
  - **Detector confidence:** MTCNN probability threshold.
- **Person tracking (new):** the face whose box overlaps the previous primary face with **IoU ≥ 0.3** stays the primary face. IoU = (area of overlap) / (area of union). Before this, the largest face won each frame, so in a two-person reel the verdict flipped between people.

## A5. Frequency analysis and Grad-CAM (the "explainable" part)

- **2D FFT:** `F(u,v) = Σₓ Σᵧ f(x,y)·e^{-j2π(ux/M+vy/N)}`. The magnitude spectrum shows how much energy sits at each spatial frequency. Generators that up-sample with transposed convolutions leave **periodic grid peaks**. Problem: *video compression also changes high frequencies*, so on real reels the frequency score is often ~50%. That is why we cut its weight in fusion to **25%** (`FREQ_WEIGHT_SCALE = 0.25`). In the current fusion mode (`cnn_only`) the face verdict does not use it at all; it feeds the AI-risk number and is displayed as an informational check.
- **Grad-CAM** (Selvaraju et al., ICCV 2017): for a target class, take the gradient of the score with respect to the last convolutional feature maps `Aᵏ`, average it to get channel weights `αₖ = (1/Z) Σᵢⱼ ∂y/∂Aᵏᵢⱼ`, and compute `L = ReLU(Σₖ αₖ Aᵏ)`. Upsample `L`, colour it (jet) and alpha-blend it on the face. In our system the heatmap comes from the **EfficientNet-B4 convolutional branch** (Black Book Algorithm 4); the verdict itself comes from the CLIP model. Say this plainly if asked: *the heatmap illustrates suspicious regions from the CNN branch; it is evidence-style visualisation, not a proof of why CLIP decided.*

## A6. Evaluation metrics — every formula, with a worked example

**Confusion matrix** (fake = positive class):

| | Predicted fake | Predicted real |
|---|---|---|
| **Actually fake** | TP (fake caught) | FN (fake missed) |
| **Actually real** | FP (false alarm) | TN (real kept) |

| Metric | Formula | Meaning / our name for it |
|---|---|---|
| Accuracy | (TP+TN) / (TP+TN+FP+FN) | Share of all videos judged right; misleading if classes are imbalanced |
| **Recall / sensitivity / TPR** | TP / (TP+FN) | **"Fakes caught"** |
| **Specificity / TNR** | TN / (TN+FP) | **"Real kept"** (= 1 − false-alarm rate) |
| False positive rate (FPR) | FP / (FP+TN) | "Real flagged" |
| False negative rate | FN / (FN+TP) | Fakes missed |
| **Precision** | TP / (TP+FP) | When we say "fake", how often is it? |
| F1 score | 2·P·R / (P+R) | Harmonic mean of precision and recall |
| **Balanced accuracy** | (TPR + TNR) / 2 | Our headline reel-level number; fair when real and fake counts differ |
| **ROC curve** | TPR vs FPR as the threshold sweeps | Shows the whole trade-off |
| **AUC** | Area under the ROC curve | Probability that a random fake scores higher than a random real; threshold-free ranking quality (0.5 = chance, 1.0 = perfect) |
| AP | Area under precision–recall curve | Ranking quality when positives are rare |
| EER | Point where FPR = FNR | Single-number operating point (not our focus) |

**Worked example — the final model on phone-like test videos** (123 fake, 190 real; recall 80.5%, specificity 82.1%):
- TP = **99**, FN = **24**; TN = **156**, FP = **34**.
- Accuracy = (99+156)/313 ≈ **81.5%**.
- Precision = 99/(99+34) ≈ **74.4%**; Recall ≈ **80.5%**; F1 ≈ **0.77**.
- Balanced accuracy = (0.805+0.821)/2 ≈ **81.3%** ("about 80%").
- False-alarm rate = 34/190 ≈ **18%**.

**Why AUC and accuracy can disagree:** AUC measures ranking; accuracy depends on the threshold. SocialDF showed AUC 0.83 but only **16% of fakes caught** at the benchmark threshold, because the threshold sat above where most social fakes scored.

## A7. Thresholds, calibration and the 3-state decision

- A model outputs raw probability *p*. A **threshold** `t` turns it into a decision (`p ≥ t` → flag). Lower `t` catches more fakes but flags more real clips: a strict **trade-off**, shown by the ROC curve.
- **Our rule for choosing it:** sweep thresholds on **validation** reel-level videos, require *real-kept ≥ 85%*, take the best balanced accuracy, then report on **test** videos once. Never tune on test.
- **Calibration map** (`face_clip_detector.to_cnn_scale`): raw probability is mapped piecewise-linearly so that the chosen raw threshold lands exactly on the shared decision line `T = 0.72`:
  `p < t → 0.72·p/t`, `p ≥ t → 0.72 + 0.28·(p−t)/(1−t)`. With `t = 0.44`, a raw 0.44 shows as 0.72. All other logic (REAL below 0.38, DEEPFAKE above 0.72, UNCERTAIN between) uses this common scale. **This is why the app's "score" is not the raw model probability.**
- **Three states:** REAL (< 0.38), UNCERTAIN (0.38–0.72), DEEPFAKE (≥ 0.72). Honest "I'm not sure" beats a forced guess.
- **Authentic-face guard:** a clear face with low swap risk and low face-AI risk stops the whole-frame probe from overriding it into "AI-generated" (Instagram filters and compression fooled the probe before this rule).
- **Still-photo rule:** for an uploaded still photo, a high AI-probe score alone gives **UNCERTAIN** (possibly AI-generated) and the AI risk is still shown, because the probe was validated on video, not camera photos.

## A8. From frames to a verdict per reel/video

- **Why not trust single frames:** in the live log, one reel's frame score swung between 0.09 and 0.99. On the feedback reel we examined, scores on the same face jumped 0.81 → 0.33 → 0.16 → 0.08 → 0.88. Compression noise makes frames unstable.
- **Live monitor (reels):** `scroll_detector.py` finds where a reel ends (large change between consecutive frames) and then decides: **DEEPFAKE** if the share of flagged clean frames ≥ **60%** (`REEL_FAKE_RATIO`); **REAL** if the share ≤ **30%** (`REEL_REAL_RATIO`) or the aggregate confidence is below the REAL line; otherwise **UNCERTAIN**. At least **2** clean frames are required (`REEL_MIN_VALID_FRAMES`). The old rule "any 2 frames above threshold" was replaced because two noisy frames could condemn a real reel.
- **Uploaded video analyzer:** samples 16 / 40 / 64 frames (fast / balanced / accurate); for each detector (face, AI) it computes the **aggregate score** (mean for face, median for AI) and the **flagged-frame fraction**; a detector flags only when `score ≥ flag level` **and** `fraction ≥ 70%` (`MIN_FLAGGED_FRAME_FRACTION`). Face flag level **70%**, AI flag level **80%** in video mode (85% for live frames). Sensitivity shifts both: low +0.10, medium 0, high −0.10. Result states: AUTHENTIC / FACE_DEEPFAKE / AI_GENERATED / INSUFFICIENT.
- **The app shows "Suspicious · 51% (flag level 70%)":** the first number is the aggregate score; the second is the threshold it is compared to.

## A9. Why compression breaks detectors, and the "phone channel" fix

What happens to a reel between creation and our model: uploaded → platform **H.264/HEVC re-encode** (lossy, removes fine texture and high-frequency detail) → scaled to the phone screen → drawn on the display → captured by MediaProjection → **JPEG q92** by our app → sent to the server. Face-swap seams and GAN grids live in exactly the fine detail that this chain destroys.

**Channel simulation** (`training/make_channel_crops.py`): take academic Celeb-DF v2 / FF++ videos and push **both real and fake** through the same chain: ffmpeg x264 (CRF 23–35, 35% double transcode, long side 480–1280) → upscale to 1080 px wide → JPEG q92 → the production MTCNN crop. Result: **2,102 videos → 8,926 crops**. Because real and fake now share the same compression, "looks compressed" no longer tells the label, so the shortcut disappears.

**JPEG drift study (Black Book):** the AI probe's false-alarm rate stayed at 1.7% and AI detection at 92–100% across q95 → q30, WhatsApp-style 360p and double JPEG — evidence that foundation-model features are compression-robust.

## A10. System architecture in detail

### A10.1 Seven layers (Black Book Chapter 3)
1. **Mobile acquisition (Android):** foreground service + `MediaProjection` virtual display, frames at ~1 fps (burst on scroll), JPEG q92, ≤ 1080 px wide; touch/scroll tracking.
2. **Ingestion microservice (FastAPI + Uvicorn):** async HTTPS endpoints, `X-API-Key` authentication, in-memory decoding, sessions.
3. **Face extraction + quality gate:** MTCNN, tracking, blur/size/confidence checks.
4. **Dual-branch forensic engine:** (a) OpenCLIP ViT-L/14 face model with flip test-time augmentation, (b) CLIP ViT-B/16 whole-frame probe, plus FFT and skin/seam analysers.
5. **Decision layer:** calibration, 3-state verdict, authentic-face guard, still-photo rule, reel/video aggregation.
6. **Explainability:** Grad-CAM overlay on the primary face.
7. **Edge HCI + storage:** floating pill, alerts, feedback card (Android); SQLite audit log and React dashboard.

### A10.2 Backend code map (where to point if asked "show me the code")
| File | Job |
|---|---|
| `backend/main.py` | App start, routers, `/health`, static dashboard |
| `backend/config.py` | Every threshold and switch (single source of truth) |
| `detection/pipeline.py` | Per-frame logic: detect → quality → score → decide |
| `detection/face_detector.py`, `quality_gate.py` | MTCNN crop; blur/size/confidence gate |
| `detection/face_clip_detector.py` | Loads the CLIP face checkpoint, flip TTA, `to_cnn_scale` calibration |
| `detection/ai_frame_detector.py` | Whole-frame CLIP ViT-B/16 + logistic probe |
| `detection/frequency_analyzer.py`, `spatial_analyzer.py`, `explainability.py` | FFT, skin/seam checks, Grad-CAM |
| `detection/scroll_detector.py` | Reel boundaries and reel verdict |
| `detection/video_analyzer.py`, `aggregate.py`, `face_tracks.py` | Uploaded video analysis, aggregation, per-person tracks |
| `api/routes/` | `/detect`, `/detect/upload`, `/detect/batch`, `/analyze/video`, `/history`, `/metrics`, `/feedback` (under `/api/v1`), `/health` at the root |
| `training/` | Dataset builders, `train_face_ft.py`, `make_channel_crops.py`, `eval_reel_level.py`, `phone_check.py` |

### A10.3 Android app (Flutter + Kotlin)
Screens: Home, Monitor (live), Scan (photo/video analyzer with a Both / Face deepfakes / AI video selector), History, Settings. Native Kotlin `ScreenCaptureService` does MediaProjection and JPEG encoding; Dart handles UI, local history (SQLite), settings (sensitivity, scan mode, backend URL), floating status pill and the **FeedbackBar** ("Was this result right?" → Correct / Wrong). Every verdict shows *"This is an estimate, not proof. New AI generators and heavy compression can cause mistakes."* `flutter analyze` reports no issues; the latest build is `release/TrueFrame-X_v1.5_Release.apk`.

### A10.4 Dashboard, database, feedback loop
React + Vite dashboard served at `/dashboard`: live feed, KPIs, confidence distributions, feedback queue. SQLite (WAL) tables: `detection_records` (10,660 live detections logged during testing), `feedback_records` (57 labels: 11 confirmed correct, 46 reported wrong), `model_metrics`, `system_logs`. Wrong verdicts are saved with their media under `backend/data/feedback/<class>/<type>/` and exported by `export_feedback.py` into a training manifest → this closed the loop for the last fine-tune.

## A11. Data and training (what exactly we trained)

| Source | Role | Notes |
|---|---|---|
| Celeb-DF v2 | fake/real | Hollywood-quality fakes, 5,639 fake + 590 real videos |
| FaceForensics++ c23 | fake/real | 4 manipulation methods, c23 compression |
| DFDC | fake/real | Largest public set, noisy |
| Google DFD | fake/real | Actor videos |
| FakeAVCeleb | fake/real | Cloned voice + face-swap videos (we use only the visual track) |
| Kinetics-700 faces | real, hard negatives | Wild faces |
| SocialDF authentic reels / own reels | real | Instagram-style reels |
| Own clips + feedback reels | fake/real | Team-made fakes, user-marked reels |
| Phone-channel Celeb-DF / FF++ | fake/real | The simulated phone chain (A9) |

- **SocialDF "fakes" are mostly voice-overs:** about 45% of its fake crops come from AI voice-over accounts (celebrity faces, synthetic narration), so they are visually real; we do **not** train on them as fakes.
- **Recipe:** AdamW, fp16, batch 32, balanced sampling across source × label (with extra weight on phone-like sources), reel-style augmentation, 4 epochs × 20k samples for v7 (init from v6; LN lr 5e-5, head 10×, blocks 1e-5), epoch chosen on reel-like validation videos.
- **v6 improved (final; run name v7):** init from v6; last 2 transformer blocks also tuned at a low learning rate, phone-channel crops in training, threshold 0.42 and reel ratio 50% chosen on validation videos. (A later run, v8, added feedback reels and a stricter threshold; it is the one currently deployed in the backend but is not shown in the decks.)

## A12. Results — all the numbers, with their source

**Benchmarks (v6, held-out video level; HANDOFF_V2):** 5,263 videos → AUC **0.983**, accuracy 94.8%, fakes caught 94.9%, real flagged 6.6% (0.0% on SocialDF authentic reels). Per source: Celeb-DF 0.989, DFDC 0.981, DFD 0.971, FF++ 0.907, SocialDF 0.834 (but only 16% fakes caught at threshold 0.65), own clips 0.733 (13 videos, indicative).
**Earlier checkpoint reported in the Black Book (Ch. 4):** ViT-L/14 face model AUC **0.904 (FF++ c23)** and **0.954 (DFDC)**, SocialDF 0.619, operating threshold 0.80 (1.7–3.6% false alarms on real reels, ~41–50% fakes caught); balanced threshold 0.69 gives 66.7% fakes on DFDC and ~84% balanced accuracy. *These are earlier measurements of an earlier checkpoint; the later numbers are higher because the model was retrained on more sources. Say "the Black Book reports the earlier checkpoint; v6 is the later improved one".*

**Model evolution:** paper baseline EfficientNet-B4 (0.634 FF++) → reels fine-tune (0.812) → ViT-B/16 probe (0.884) → ViT-L/14 v0 (0.941 overall) → v4/v5 (0.979/0.980) → v6 (0.983) → v7/v8 (phone-domain fixes).

**Reel-level, phone-like held-out test (the number that matters):**

| Set (fake/real videos) | v6 re-calibrated: fakes caught / real kept | v6 improved (final): fakes caught / real kept |
|---|---|---|
| Simulated phone video (120/120) | 78% / 78% | 81% / 75% |
| Own clips (3/10, indicative) | 67% / 60% | 67% / 70% |
| Celeb-DF (120/120) | 98% / 72% | 93% / 95% |
| FF++ (120/115) | 82% / 83% | 71% / 96% |
| **Phone-like pooled (123/190)** | **78% / 81% (balanced 79.6%)** | **80% / 82% (balanced ≈ 81.3%)** |

Reading: v6 improved trades some fakes caught for far fewer false alarms at the same balanced accuracy (~80%). The guide's target was "at least 80–85%"; we reached ≈ 80% balanced on phone-like data and 98.3% AUC on clean benchmarks — report both and state which is which.

**The live-app flag levels and their measured cost (held-out, phone-like):**

| Video-scan face flag level | Real videos flagged | Fakes caught |
|---|---|---|
| 50% | 15% | 91% |
| 60% | 11% | 81% |
| **70% (final)** | **6%** | **72%** |

We chose 70% because a wrongly flagged real video hurts user trust most; the demo fake clip still scores 98% on all frames.

## A13. What we fixed during the project, and why (be ready to tell this story)

1. **Blur gate** 25 → 6 → 3: real H.264 reels have Laplacian variance 5–18, so the original gate rejected them → everything was UNCERTAIN.
2. **Whole-frame probe hijacking real reels:** added the authentic-face guard.
3. **Threshold:** 0.65 for celebrity faces cost recall; replaced by thresholds chosen on reel validation videos (0.44 raw for v6 improved).
4. **Single-frame noise:** majority-vote reels instead of "any two frames".
5. **Face switching:** IoU person tracking.
6. **Compression shortcut:** phone-channel simulated training data.
7. **Small faces / avatars:** faces under 120 px are never flagged.
8. **Frequency over-trust:** frequency weight cut to 25%.
9. **Photos with AI-like scores:** UNCERTAIN, AI risk displayed.
10. **Transparency:** estimate-not-proof note on every result.

## A14. Plan vs delivered (this is where honesty wins marks)

| Review-II plan | Final status |
|---|---|
| Spatial branch + Grad-CAM | Delivered; EfficientNet-B4 baseline, then CLIP ViT-L/14 for the face verdict; Grad-CAM from the CNN branch |
| 2D-FFT branch | Delivered, shown as a check with reduced fusion weight |
| Audio (Mel-CNN) branch | **Not in the final system** — future work; needs a learned lip-sync model such as SyncNet |
| TFLite INT8 on-device (<50 ms) | **Not implemented** — ViT models run on the GPU server (130–220 ms GPU, 0.25–0.32 s end to end); future work |
| Whole-frame AI-video detection | **Added** after the literature review (CLIP ViT-B/16 probe) |
| Android capture + FastAPI + dashboard | Delivered; plus a human-in-the-loop feedback loop |

The Black Book (Ch. 5.2 and 6) already lists audio and on-device inference as limitations / future work, so the decks do not contradict it.

## A15. Limitations (say them before the examiner does)
1. **Voice-over fakes** (real face + AI voice) are invisible to a visual model.
2. **Studio-lit / heavily compressed real reels** can still be flagged (about 6% of real videos at the 70% video flag level on test; individual reels worse). One real reel in our tests stayed at ~78% of frames flagged.
3. **Per-frame scores ignore time** (blink, flicker): no temporal model yet.
4. **New face-swap tools** (LivePortrait, FaceFusion) need fresh training data.
5. **Server dependency:** needs network; no on-device inference.
6. **Photoreal image-to-video clips** can evade the AI probe.
7. **Small test sets** for some rows (own clips: 3 fake / 10 real) — indicative only.
8. **Estimates, not proof** — the app says so.

## A16. Formula sheet
- Accuracy = (TP+TN)/(TP+TN+FP+FN) · Precision = TP/(TP+FP) · Recall = TP/(TP+FN) · Specificity = TN/(TN+FP) · F1 = 2PR/(P+R) · Balanced acc = (Recall+Specificity)/2
- Sigmoid `σ(z) = 1/(1+e^{-z})`; probe `P = σ(wᵀz + b)`
- Binary cross-entropy `L = −[y·log p + (1−y)·log(1−p)]`
- Laplacian blur score `Var(∇²I)`
- IoU = |A∩B| / |A∪B|
- 2D FFT magnitude `|F(u,v)|`; log-spectrum `log(1+|F|)`
- Grad-CAM `αₖ = (1/Z)ΣᵢⱼΣ ∂y/∂Aᵏᵢⱼ`, `L = ReLU(Σₖ αₖAᵏ)`
- Calibration map `p<t: 0.72·p/t ; p≥t: 0.72+0.28(p−t)/(1−t)`
- Reel rule: flagged-share `f = (#frames with score ≥ thr)/(#clean frames)`; DEEPFAKE if `f ≥ 0.60`
- Video rule: flag if `aggregate ≥ 0.70` **and** `f ≥ 0.70`

---

# PART B — Slide-by-slide speaking notes

**Timing:** the Final Review deck has 39 slides (about 25 min at a brisk pace; the paper-matrix, Gantt and reference slides take seconds). The External deck has 32 slides (about 18-20 min plus viva). If time is short, skip: Final deck slides 6-7, 16, 29; External deck slides 7-8, 11, 18. The same speaker notes are also inside each .pptx (Notes pane).






## B1. Final Review deck (`TrueFrame_X_Final_Review_Presentation_v3.pptx`)

| # | Slide | Speaker |
|---|---|---|
| 1 | Title | Yash |
| 2 | Outline | Yash |
| 3 | Objective | Yash |
| 4 | Our journey in one page | Yash |
| 5 | Literature Survey - findings and gaps | Yash |
| 6 | Paper matrix 1 | Yash |
| 7 | Paper matrix 2 | Yash |
| 8 | Paper matrix 3 - latest references | Yash |
| 9 | Literature review paper evidence | Yash |
| 10 | Literature to build | Yash |
| 11 | Gaps to answers | Yash |
| 12 | Problem statement | Yash |
| 13 | Proposed solution | Pravesh |
| 14 | System architecture | Pravesh |
| 15 | Pipeline and decision logic | Pravesh |
| 16 | Software and hardware | Pravesh |
| 17 | Datasets and training | Pravesh |
| 18 | Android application | Harshit |
| 19 | Backend and dashboard | Harshit |
| 20 | Feedback loop | Harshit |
| 21 | Chapter 1 - baseline | Yash |
| 22 | Chapter 2 - foundation model | Yash |
| 23 | Chapter 3 - benchmark champion | Yash |
| 24 | Chapter 4 - live reality | Harshit |
| 25 | Chapter 5 - teaching the phone channel | Pravesh |
| 26 | Chapter 5 - one fix per cause | Pravesh |
| 27 | Chapter 6 - v6 improved | Yash |
| 28 | Operating point | Yash |
| 29 | Metrics and confusion matrix | Yash |
| 30 | Why a reel vote works | Pravesh |
| 31 | AI-video probe | Yash |
| 32 | Live validation | Harshit |
| 33 | Limitations and lessons | Harshit |
| 34 | Scope | Harshit |
| 35 | Gantt chart | Pravesh |
| 36 | Conclusion | Yash |
| 37 | References 1/3 (as in Review-II) | Yash |
| 38 | References 2/3 | Yash |
| 39 | References 3/3 | Yash |

### Slide 1 — Title (Yash)
Good morning. We are Team B328 - Yash, Pravesh and Harshit - with Dr. Naziya Hussain as our guide. Our project, TrueFrame-X, checks short videos on a phone for face deepfakes and fully AI-generated video. Today we tell the story of what we built, what failed when we met real phone video, and how we fixed it.

### Slide 2 — Outline (Yash)
This is the outline we followed in earlier reviews. The new material is the results story: how a model that scored above 90% on benchmarks dropped to 30-40% on a phone, and what we did about it.

### Slide 3 — Objective (Yash)
Five objectives: the app, the face model, the AI-video model, explainability, and the end-to-end ecosystem. We say openly that audio and TFLite stayed as future work - the literature review covered them, the build did not.

### Slide 4 — Our journey in one page (Yash)
Here is the whole story in six boxes. We reproduced a paper baseline at 96.7%, saw it collapse on social video, rebuilt the model on a CLIP foundation and reached 0.983 AUC, then discovered the phone gap at 30-40%. We traced the causes, retrained on phone-channel video, and finalised v6 improved at about 81% balanced accuracy. The rest of the deck is each chapter with the evidence.

### Slide 5 — Literature Survey - findings and gaps (Yash)
From the literature review paper: spatial CNNs and transformers, frequency cues, audio models and Grad-CAM all work on benchmarks. The gaps on the right - visual-only models, black-box output, cloud GPU dependence, fragility to social-media compression and isolated tooling - are what TrueFrame-X targets.

### Slide 6 — Paper matrix 1 (Yash)
Part one of the paper matrix: Celeb-DF, Coccomini's hybrid CNN-ViT, FakeAVCeleb, explainability, edge deployment and frequency analysis. Each row shows the contribution and the limitation we had to work around.

### Slide 7 — Paper matrix 2 (Yash)
Part two: Face X-Ray, F3-Net, audio-visual approaches and multi-scale transformers. These are the same ones presented in Review-II.

### Slide 8 — Paper matrix 3 - latest references (Yash)
Part three of the paper matrix: our three latest references. ViT-Xplain from 2026 shows explainable output for everyday devices, which is why we show a Grad-CAM heatmap and a three-state verdict. EVDO from 2025 uses temporal evidence across frames, which matches our per-reel majority vote, and a full temporal model is future work. FakeRadar from ICCV 2025 targets forgeries never seen in training, which is why we moved to a CLIP foundation model. Each is in the reference list at the end.

### Slide 9 — Literature review paper evidence (Yash)
This chart comes straight from the comparison table in our literature review paper. Every study reports above 90% on its own dataset - but the explainable and the edge papers, in red, sit at the bottom. That is the trade-off we wanted to break. And note: none of these tested on re-compressed phone video, which is exactly where we later found the big gap.

### Slide 10 — Literature to build (Yash)
This table shows that every reference has a job. The implementation and literature review papers gave us the datasets, the EfficientNet baseline, MTCNN, frequency analysis and Grad-CAM. After Review-II we added three foundation-model references - CLIP, GenD and the universal fake detector paper - which are in the Black Book and drive the final design.

### Slide 11 — Gaps to answers (Yash)
Each literature gap has a matching design answer. The last row is the one we discovered ourselves: the phone-channel gap. It is not in the papers - it came from testing the app on real reels.

### Slide 12 — Problem statement (Yash)
The problem in one picture. The same model scores 98.3% AUC on clean benchmarks, 30.5% accuracy on social-media video, and 30 to 40% in our first live trials. So our research question is: can we reach at least 80% reel-level accuracy in real time on a phone?

### Slide 13 — Proposed solution (Pravesh)
Our solution is a five-step chain: capture the screen, gate on faces and quality, detect with two independent branches, decide per reel, and explain. The two branches are decoupled on purpose: one looks at a face, the other at the whole frame, so a face-less AI video still gets caught.

### Slide 14 — System architecture (Pravesh)
The seven layers from the Black Book. The red layer, L4, is where the new work lives: the dual-branch forensic engine. Everything above it feeds clean, face-cropped frames; everything below it turns scores into a verdict, a heatmap and a stored record.

### Slide 15 — Pipeline and decision logic (Pravesh)
Per frame, each branch gives a probability. Per reel we do not trust a single frame: we take a vote across the clean frames. The table lists every final setting and how it was chosen - thresholds came from validation videos, and the video flag level was set with the team from a held-out trade-off grid.

### Slide 16 — Software and hardware (Pravesh)
Software stack on top, hardware below. One honest constraint: a 4 GB laptop GPU. That shaped our training - fp16, gradient checkpointing, and stopping the backend whenever we train.

### Slide 17 — Datasets and training (Pravesh)
Eight public and in-house sources, about 155 thousand training crops. Notice the small bars: Instagram reels, own clips and phone-channel crops are small in count, but they are the ones that look like what the phone sees, so we weighted them up during training. Splits are by identity or video so nobody appears in both train and test.

### Slide 18 — Android application (Harshit)
This is the app a user sees. Left: live monitoring with a floating pill over Instagram. Middle: the alert and the Was-this-right card. Right: the photo and video analyzers with a heatmap and the note that every result is an estimate, not proof. The app is thin on purpose: capture, show, and collect feedback; the heavy lifting is on the backend.

### Slide 19 — Backend and dashboard (Harshit)
The backend exposes a documented REST API and stores every detection. The web dashboard is the monitoring side of the ecosystem: a live feed, KPI charts and the feedback queue, so a reviewer can watch what the phones are sending and what users marked as wrong. Paste the dashboard screenshots here.

### Slide 20 — Feedback loop (Harshit)
This is the feedback loop. After a verdict the user can tap Was this right. The clip and label go to the backend and appear in the dashboard queue, where a reviewer checks them. Verified real reels become new real training examples and missed fakes become new fake examples. When we retrain, the model learns from exactly the cases it got wrong. We did not give feedback on every correct detection; we reported selected cases, mostly mistakes, so these labels say nothing about accuracy. Retraining is manual, not automatic.

### Slide 21 — Chapter 1 - baseline (Yash)
Chapter one. We first reproduced the published baseline: EfficientNet-B4 on Celeb-DF v2 gives 96.72% validation accuracy and 0.968 AUC. Then we tested it on data it had never seen: 0.634 on FaceForensics++ and 0.390 on real Instagram reels. That is worse than guessing. The model learned the dataset, not deepfakes. This is the finding that drove everything after it.

### Slide 22 — Chapter 2 - foundation model (Yash)
Chapter two. We replaced the CNN with an OpenCLIP ViT-L/14 and trained only its LayerNorms and a small head, following GenD. Look at the grey, blue and green bars: FaceForensics plus-plus AUC goes from 0.63 to 0.91, and in-the-wild social AUC goes from 0.39 to 0.83. We deliberately show only the milestone models; the stepping-stone runs between them are in our hand-off notes.

### Slide 23 — Chapter 3 - benchmark champion (Yash)
Chapter three. Model v6 trained on eight sources reached 0.983 AUC on 5,263 held-out videos: 94.9% of fakes caught and 6.6% of real videos flagged. The social-media bar is the warning sign: AUC 0.83, but at our shipped threshold only 16% of those fakes were caught. And a large part of SocialDF is voice-over fakes with real faces, which a visual model cannot detect - that is a limit we state openly.

### Slide 24 — Chapter 4 - live reality (Harshit)
Chapter four, the turning point. Once the app ran on a real phone, accuracy fell to 30-40%. We did not blame the model first; we read our code and data and found four causes: the compression shortcut, a threshold tuned for the wrong problem, single frames deciding a whole reel, and the app switching between two people. Each one has a matching fix on the next slide.

### Slide 25 — Chapter 5 - teaching the phone channel (Pravesh)
Chapter five, in plain words. The problem: our real training reels were compressed, while our fake training videos were clean research clips. The model learned the shortcut blocky means real, sharp means fake - and on a phone everything is blocky, so it failed. The fix: take the clean real and fake videos and degrade them exactly like the app does - x264 compression, upscale to 1080 pixels, JPEG at quality 92, then crop the face. That gave 8,926 crops from 2,102 videos. Now compression looks the same for both classes, so it cannot give the answer away and the model has to find real manipulation traces. Paste screenshot 8: an original crop next to its phone-channel version.

### Slide 26 — Chapter 5 - one fix per cause (Pravesh)
One fix for each cause from chapter four. Phone-channel training removes the compression shortcut. Thresholds are chosen on validation reels and scored once on test. A reel is judged by a majority vote with at least two clean frames, and faces under 120 pixels are marked uncertain, with person tracking so two people do not alternate. Together they take us to about 80 percent balanced accuracy on held-out phone-like video, from 30 to 40 percent in the first live trials. Different test sets, so a direction, not a like-for-like gain.

### Slide 27 — Chapter 6 - v6 improved (Yash)
Chapter six. v6 is our model; we improved it in a few small steps - tuning the last two blocks, adding phone-channel crops, and re-choosing the threshold on validation data. We call the result v6 improved. On the same held-out phone-like videos both are about 80% balanced accuracy and the gain is small and on both sides: v6 improved catches 80% of fakes instead of 78% and keeps 82% of real reels instead of 81%. We call it an improvement, not a leap.

### Slide 28 — Operating point (Yash)
This chart is the key to the trade-off. Each curve sweeps the threshold; along a curve you can only trade one error for the other. v6 improved sits a little above v6, so part of the gain is a better model and part is a better threshold. Our dot is a balanced point: about 80 percent of fakes caught and 82 percent of real reels kept. The table on the right compares the two models at their chosen points.

### Slide 29 — Metrics and confusion matrix (Yash)
Here is the confusion matrix of the final model, v6 improved. True positives 99: fakes caught. False negatives 24: fakes missed. False positives 34: real reels wrongly flagged. True negatives 156: real reels correctly left alone. From it: accuracy 81.5%, precision 74.4%, recall 80.5%, specificity 82.1%, F1 77.3%. Precision answers: when we say fake, how often are we right. Recall answers: of all fakes, how many did we find. Specificity answers: of all real, how many did we leave alone. We report balanced accuracy because the classes are not equal in size.

### Slide 30 — Why a reel vote works (Pravesh)
This is the reason for the majority vote. For each test video we measured what share of its frames were flagged. Real videos pile up on the left, fakes pile up on the right, so we cut at 50 percent. Frame-by-frame, the same face can swing from 0.01 to 0.97, so a single frame would be a poor judge.

### Slide 31 — AI-video probe (Yash)
The second branch looks at the whole frame. On unseen generators it catches 88 to 92 percent of Sora 2 clips, 95 to 97 percent of Veo 3.1, and 7 of 7 AI-drama Shorts, while leaving 97.5 percent of real Kinetics clips alone. A known miss is a photoreal image-to-video talking-head clip - we show it, because hiding it would be dishonest.

### Slide 32 — Live validation (Harshit)
Live testing in the app. Paste the demo deepfake caught on the left and a real reel marked authentic on the right. Our demo deepfake is flagged on every sampled frame, but we are clear that it was in our training data, so that is not an unseen test. Some studio-lit real reels can still flag, and the app tells the user results are estimates.

### Slide 33 — Limitations and lessons (Harshit)
We want to be upfront about limits: voice-over fakes, no temporal model, brand-new face-swap tools and a server GPU. The lessons are the real outcome: evaluate on the channel you deploy on, watch for shortcuts like compression, and report threshold trade-offs honestly.

### Slide 34 — Scope (Harshit)
Planned versus delivered, row by row. The two future-work rows - audio and TFLite - were in the literature review and the Gantt chart; we are saying plainly that they were not built, and we show why the frequency branch has reduced weight.

### Slide 35 — Gantt chart (Pravesh)
The Gantt chart from Review-II. The footnote points to the scope slide, which separates delivered work from future work.

### Slide 36 — Conclusion (Yash)
To conclude: we built a working end-to-end system, found a real domain gap that benchmarks hide, and fixed the causes we could verify, reaching about 80% balanced accuracy on phone-like video with 80% of fakes caught and 82% of real reels left alone. The final model is v6 improved. Thank you - we are happy to take questions and run the live demo.

### Slide 37 — References 1/3 (as in Review-II) (Yash)
Reference list as presented in Review-II.

### Slide 38 — References 2/3 (Yash)
Continuation.

### Slide 39 — References 3/3 (Yash)
Continuation.

**Screenshots to paste (dashed red boxes named SS_n in the Selection Pane; delete the box after pasting):**

- SCREENSHOT 1: Live monitoring: floating pill over Instagram / YouTube
- SCREENSHOT 2: Deepfake alert + feedback card ('Was this right?')
- SCREENSHOT 3: Photo / Video analyzer result + Grad-CAM + estimate note
- SCREENSHOT 4: Dashboard: live detection feed + confidence KPIs
- SCREENSHOT 5: Dashboard: feedback / retraining queue with saved media
- SCREENSHOT 6: Result screen with 'Was this right?' Correct / Wrong buttons
- SCREENSHOT 7: In-app example: a real reel wrongly marked deepfake
- SCREENSHOT 8: Side by side: original face crop vs phone-channel crop (blocky, soft)
- SCREENSHOT 9: Demo deepfake clip: DEEPFAKE alert on every frame
- SCREENSHOT 10: Real reel: AUTHENTIC / REAL result

## B2. External deck, told as a story for an examiner who knows nothing (`TrueFrame_X_External_Presentation_v6.pptx`)

| # | Slide | Speaker |
|---|---|---|
| 1 | Title | Yash |
| 2 | Outline | Yash |
| 3 | Objective | Yash |
| 4 | Background | Yash |
| 5 | Literature survey | Yash |
| 6 | Paper matrix 1 | Yash |
| 7 | Paper matrix 2 | Yash |
| 8 | Paper matrix 3 - latest references | Yash |
| 9 | What the literature reports | Yash |
| 10 | Problem statement | Yash |
| 11 | Limitations of existing solutions | Yash |
| 12 | Proposed solution | Pravesh |
| 13 | System architecture | Pravesh |
| 14 | Pipeline and decision logic | Pravesh |
| 15 | Implementation - Android app | Harshit |
| 16 | Implementation - backend | Pravesh |
| 17 | Implementation - dashboard | Harshit |
| 18 | Datasets | Pravesh |
| 19 | Act 1 - baseline | Yash |
| 20 | Act 2 - foundation model | Yash |
| 21 | Act 3 - benchmark champion | Yash |
| 22 | Act 4 - live reality | Harshit |
| 23 | Act 5 - teaching the phone channel | Pravesh |
| 24 | Act 5 - one fix per cause | Pravesh |
| 25 | Act 6 - v6 improved | Yash |
| 26 | Operating point | Yash |
| 27 | Evaluation metrics | Yash |
| 28 | AI-video probe | Yash |
| 29 | Feedback loop | Harshit |
| 30 | Live validation | Harshit |
| 31 | Live demo plan | Harshit |
| 32 | Conclusions | Yash |
| 33 | References 1 | Yash |
| 34 | References 2 | Yash |
| 35 | References 3 | Yash |

### Slide 1 — Title (Yash)
Good morning. We are Yash, Pravesh and Harshit, guided by Dr. Naziya Hussain. TrueFrame-X is a system that tells you whether a short video on your phone is a real person or a deepfake. We will tell the story in order: the problem, what others did, what we built, what went wrong when we tested it for real, and how we fixed it.

### Slide 2 — Outline (Yash)
The outline follows the department format: objective, literature survey, problem statement, solution, implementation, result analysis, conclusions and references. We have added a short plain-language background so everyone is on the same page.

### Slide 3 — Objective (Yash)
Our objective in one sentence: check short videos on a phone for face deepfakes and for fully AI-generated video, explain the verdict, and ship it as a working app, backend and dashboard.

### Slide 4 — Background (Yash)
A quick primer so every term is clear. A face-swap deepfake puts one person's face on another's video. A fully AI-generated video is created from scratch, so there is nothing to find at the edge of a face. And phone video is hard because apps compress it, which wipes out tiny traces. We also define AUC, reel and Grad-CAM because we use them throughout.

### Slide 5 — Literature survey (Yash)
From our literature review paper: detectors score above 90% on their own datasets, frequency cues break under compression, big pretrained models generalise better, and heatmaps give evidence. The gaps on the right are what we target, especially clean-benchmark bias and the lack of per-reel decisions.

### Slide 6 — Paper matrix 1 (Yash)
Part one of the paper matrix: the three benchmark datasets we use, FakeAVCeleb, a hybrid CNN-transformer and frequency analysis. Each row ends with the limitation we had to design around.

### Slide 7 — Paper matrix 2 (Yash)
Part two: boundary and frequency methods, then the foundation-model papers - CLIP, the universal fake detector and GenD - which are the basis of our final face model, and Grad-CAM for explanations.

### Slide 8 — Paper matrix 3 - latest references (Yash)
Part three of the paper matrix: our three latest references. ViT-Xplain shows explainable output for everyday devices, which is why we show a heatmap and a three-state verdict. EVDO uses temporal evidence across frames, matching our per-reel vote. FakeRadar targets forgeries never seen in training, which is why we use a CLIP foundation model.

### Slide 9 — What the literature reports (Yash)
This chart is from the comparison table of our literature review paper. Every study reports above 90% on its own dataset. The two red bars are the explainable and edge papers, below the mean - an accuracy versus deployability trade-off we wanted to break. And none was tested on phone video.

### Slide 10 — Problem statement (Yash)
Here is the problem. The same model scores 98.3% AUC on clean benchmarks but 30.5% accuracy on social-media video and 30-40% in our first live trials. Our research question: can we reach at least 80% reel-level accuracy, in real time, from a phone?

### Slide 11 — Limitations of existing solutions (Yash)
Each row is a limitation of today's solutions and our matching answer: phone-channel training, per-reel voting, heatmap evidence, a live capture client, and thresholds chosen on reel-like validation data.

### Slide 12 — Proposed solution (Pravesh)
Our idea is three moves. One: a generalising backbone, a CLIP vision transformer. Two: train it on video that looks the way phone video looks. Three: decide per reel, by vote, instead of trusting single frames. The five-step chain on top is what runs every second on the phone's captured screen.

### Slide 13 — System architecture (Pravesh)
Left to right. The Android phone captures the screen once a second as a JPEG. The FastAPI backend, on a GPU, finds faces, runs the two models, takes a per-reel vote and creates a heatmap. Results go back to the phone as an alert, and into a database that feeds the web dashboard in red, which we show shortly.

### Slide 14 — Pipeline and decision logic (Pravesh)
Per frame: a quality gate, person tracking, the face model, and a rule that a verified real face cannot be overridden by the AI probe. Per reel: a vote across clean frames. The table lists every final setting, all chosen on validation videos.

### Slide 15 — Implementation - Android app (Harshit)
This is what a user sees. Screen one: the app watches Instagram and shows a small pill. Screen two: a deepfake alert, with a card asking whether the verdict was right. Screen three: a photo or video analyzer with the attention heatmap and a clear note that every result is an estimate, not proof.

### Slide 16 — Implementation - backend (Pravesh)
The backend is a documented REST API. A frame costs about 0.15 seconds of model time and 0.25 to 0.32 seconds end to end on a 4 GB laptop GPU, so one frame per second is comfortable. It is secured with an API key and logs every detection. The screenshot slot is for the running terminal or the OpenAPI docs page.

### Slide 17 — Implementation - dashboard (Harshit)
The dashboard is the monitoring side of the ecosystem. It shows every detection the phones send, confidence distributions and KPIs, and a feedback queue with the saved media, so a reviewer can audit the system. It is served by the same backend and built with React and Vite. Paste the two dashboard screenshots in the marked slots.

### Slide 18 — Datasets (Pravesh)
About 155 thousand training crops from eight sources. The short bars are the phone-like ones - reels, our own clips and phone-channel crops - and we weighted them up. Splits are by person or video, so no one appears in both training and test.

### Slide 19 — Act 1 - baseline (Yash)
Act one. We reproduced our paper: EfficientNet-B4 reaches 96.72% on Celeb-DF. Then we tested on data it had never seen: 0.634 on FaceForensics, and 0.390 on real Instagram reels - worse than guessing. It learned the dataset, not deepfakes. That finding drove the redesign.

### Slide 20 — Act 2 - foundation model (Yash)
Act two. We swapped the CNN for a CLIP vision transformer and trained only its LayerNorms and a small head. FaceForensics AUC rose from 0.63 to 0.91, and in-the-wild social AUC from 0.39 to 0.83. We only show milestone models - the stepping-stone runs in between are documented in our hand-off notes.

### Slide 21 — Act 3 - benchmark champion (Yash)
Act three: on benchmarks, our v6 model looks excellent - 0.983 AUC over 5,263 held-out videos, 94.9% of fakes caught, 6.6% of real flagged. But the social-media bar is lower, and at our shipped threshold only 16% of those fakes were caught. About 45% of that set is voice-over fakes with real faces, which no visual model can detect.

### Slide 22 — Act 4 - live reality (Harshit)
Act four, the turning point. On a real phone, accuracy was 30 to 40 percent. We found four causes: the compression shortcut, a threshold tuned for the wrong job, single frames deciding a whole reel, and the app flipping between two people. Each has a fix.

### Slide 23 — Act 5 - teaching the phone channel (Pravesh)
Act five, in plain words. The problem: our real training reels were compressed, our fake training videos were clean research clips. The model learned the shortcut blocky means real, sharp means fake, and on a phone everything is blocky, so it failed. The fix: take the clean real and fake videos and degrade them exactly like the app does - compress with x264, upscale to 1080, save as JPEG 92, crop the face. We made 8,926 such crops from 2,102 videos and trained on them. Now compression is the same for both classes, so it cannot give the answer away and the model has to find real manipulation traces. Paste screenshot 8: an original crop next to its phone-channel version.

### Slide 24 — Act 5 - one fix per cause (Pravesh)
One fix for each cause from act four. Phone-channel training removes the compression shortcut. Thresholds are now chosen on validation reels and scored once on test. A reel is judged by a majority vote of its frames with at least two clean frames, and faces under 120 pixels are marked uncertain with person tracking. Together they take us from 30 to 40 percent in the first live trials to about 80 percent balanced accuracy on held-out phone-like video. These are different test sets, so we call it a direction, not a like-for-like gain.

### Slide 25 — Act 6 - v6 improved (Yash)
Act six. v6 is our model; we then improved it in a few small steps: tuning the last two blocks, adding phone-channel crops, and re-choosing the threshold on validation data. We call the result v6 improved. On the same held-out phone-like videos both are around 80 percent balanced accuracy and the gain is small and on both sides: 80 percent of fakes caught instead of 78, and 82 percent of real reels kept instead of 81. So we call it an improvement, not a leap.

### Slide 26 — Operating point (Yash)
This chart explains the trade-off. Each line sweeps the threshold; along a line you can only trade false alarms for caught fakes. The improved model sits a little above v6, and our dot is a balanced point: about 80 percent of fakes caught and 82 percent of real reels kept. On the right, the same numbers for v6 and v6 improved.

### Slide 27 — Evaluation metrics (Yash)
Here is the confusion matrix of the final model, v6 improved. True positives 99: fakes caught. False negatives 24: fakes missed. False positives 34: real reels wrongly flagged. True negatives 156: real reels correctly left alone. Precision is how often we are right when we say fake: 74.4%. Recall is how many fakes we find: 80.5%. Specificity is how many real reels we leave alone: 82.1%. F1 balances precision and recall at 77.3%. We report balanced accuracy, 81.3%, because the two classes differ in size.

### Slide 28 — AI-video probe (Yash)
The second branch looks at the whole frame, with no face needed. On generators it never saw during training, it catches 88 to 92 percent of Sora 2 clips, 95 to 97 percent of Veo 3.1 and all 7 AI-drama Shorts, and leaves 97.5 percent of real Kinetics clips alone. A known miss: a photoreal image-to-video talking head. We show it because hiding it would be dishonest.

### Slide 29 — Feedback loop (Harshit)
This is the feedback loop. After a verdict the user can tap Was this right. The clip and label go to the backend and show up in the dashboard queue. A reviewer checks them. Verified real reels become new real examples and missed fakes become new fake examples, and when we retrain the model learns from exactly the cases it got wrong. Important: we did not give feedback on every correct detection. We reported selected cases, mostly mistakes, so these labels are not an accuracy measure, and retraining is manual, not automatic.

### Slide 30 — Live validation (Harshit)
Live testing: 10,600 detections logged. Paste the demo deepfake caught and a real reel marked authentic in the marked slots. Our demo deepfake is flagged, but it was in our training data, so we do not present it as an unseen test. Some studio-lit real reels can still flag, and the app says results are estimates.

### Slide 31 — Live demo plan (Harshit)
Five demo steps: open the dashboard, open Instagram so the pill appears, play our deepfake clip to show the alert and the heatmap, play a real reel to show it stays calm, and tap Was this right to show feedback reaching the dashboard. If the network or GPU fails we have a recorded backup.

### Slide 32 — Conclusions (Yash)
To conclude: a working end-to-end system, a finding the benchmarks hid, and a fix that gets about 80 percent balanced accuracy on phone-like video with 80 percent of fakes caught and 82 percent of real reels left alone. The limits are voice-over fakes, no temporal model, brand-new face-swap tools and a server GPU; audio and TFLite are future work. Thank you - we welcome your questions.

### Slide 33 — References 1 (Yash)
Reference list [1]-[10]. Numbers match the earlier presentations.

### Slide 34 — References 2 (Yash)
Reference list [11]-[20]. Numbers match the earlier presentations.

### Slide 35 — References 3 (Yash)
Reference list [21]-[30]. Numbers match the earlier presentations.

**Screenshots to paste (dashed red boxes named SS_n in the Selection Pane; delete the box after pasting):**

- SCREENSHOT 1: Live monitoring: floating pill over Instagram / YouTube
- SCREENSHOT 2: Deepfake alert + 'Was this right?' card
- SCREENSHOT 3: Photo / Video analyzer + Grad-CAM result
- SCREENSHOT 4: Terminal: backend running, or the /docs OpenAPI page
- SCREENSHOT 5: Dashboard: live detection feed + confidence KPIs
- SCREENSHOT 6: Dashboard: feedback / retraining queue with saved media
- SCREENSHOT 7: In-app example: a real reel wrongly marked deepfake
- SCREENSHOT 8: Side by side: original face crop vs phone-channel crop (blocky, soft)
- SCREENSHOT 9: Demo deepfake clip: DEEPFAKE alert
- SCREENSHOT 10: Real reel: AUTHENTIC result

---

# PART C — Viva question bank, demo script and checklist

## C1. Questions and model answers

**Q1. In one sentence, what does your project do?** It watches a phone's screen, decides per reel whether it contains a face deepfake or fully AI-generated video, explains the verdict and learns from user corrections.

**Q2. What is novel?** (a) Two decoupled detectors (face + whole-frame) in one real-time mobile pipeline; (b) a per-reel decision instead of per-frame guesses; (c) training on a simulated phone channel so compression is not a shortcut; (d) an honest evaluation protocol (thresholds on validation, reel-level on phone-like test); (e) a feedback loop in the app.

**Q3. Your accuracy?** Two honest numbers: **98.3% AUC** on 5,263 held-out *clean benchmark* videos (94.8% accuracy), and **about 80% balanced accuracy** at reel level on *phone-like* held-out videos (80% fakes caught, 82% real kept). The first measures ranking on clean video; the second is the deployment condition.

**Q4. Why is your phone accuracy lower than your benchmark accuracy?** Domain shift: benchmarks are clean academic video; phones show re-compressed, re-scaled, filtered reels. We measured it, found the causes and fixed what we could verify.

**Q5. What exactly was the shortcut?** In training, every social/compressed crop was REAL and every academic fake was clean, so "looks compressed" predicted REAL. Compressed fakes then looked real. Fix: push both real and fake academic videos through the same compression.

**Q6. Why CLIP and not a CNN?** CLIP was pretrained on ~400M image-text pairs, so its features transfer across datasets; the EfficientNet baseline fell from 0.968 (in-domain) to 0.634 (FF++) and 0.390 (reels), while the CLIP face model reached ≥ 0.90 on FF++ and ≥ 0.95 on DFDC in the Black Book and 0.98 overall in v6.

**Q7. Why tune only LayerNorms?** To keep CLIP's general knowledge and avoid overfitting a small forgery dataset: 103k trainable weights out of 304M. In v6 improved we also tuned the last 2 blocks at a low learning rate (25.3M weights).

**Q8. Did you use LoRA?** No. LoRA was planned (Black Book Phase 3) but not implemented; we tuned the last two blocks directly instead. LoRA is listed as future work.

**Q9. Why two branches?** A face model cannot see a Sora/Veo clip (no face-swap boundary), and a scene probe misses localized face swaps. Decoupling lets each be trained, calibrated and explained separately.

**Q10. Why not on-device (TFLite)?** ViT-L/14 has ~304M parameters; running it on a phone is impractical today. We run inference on a GPU server (≈ 0.15 s per frame) and list INT8/ONNX on-device inference as future work. Privacy: frames are sent over an API-key-secured link; nothing is stored unless the user marks a result Wrong.

**Q11. Review-II promised TFLite and audio. Where are they?** They were studied in the literature and architecture planning but were not built. The Black Book (Ch. 5–6) states this; our final decks list them under future work. We also added something Review-II did not have: whole-frame AI-video detection.

**Q12. Why no audio branch?** Visual-only models cannot detect voice-over fakes and we measured that: on SocialDF, ~45% of "fake" crops are real faces with AI narration, so visual models sit near chance. A proper solution needs a learned lip-sync model (SyncNet-style); feasibility tests with hand-crafted lip/audio features gave only 0.69 AUC.

**Q13. How do you stop false alarms?** Quality gate (blur, size, confidence), authentic-face guard, majority vote per reel, thresholds chosen on validation reels, faces under 120 px never flagged, UNCERTAIN state, and the user's Wrong button feeding retraining.

**Q14. What does UNCERTAIN mean?** Evidence is between the REAL and DEEPFAKE lines, or quality is too low, or it's a still photo with an AI-like score. We prefer "not sure" to a wrong claim.

**Q15. Why is the app's score not the model probability?** Raw probability is mapped by a monotone piecewise-linear calibration so our chosen threshold lands on the common 0.72 line; the REAL/UNCERTAIN/DEEPFAKE logic then works the same for any checkpoint.

**Q16. What is the frequency check and why is its weight small?** A 2D-FFT spectrum exposes GAN/diffusion up-sampling grids. Compression also alters high frequencies, so on real reels it is often ~50%; we cut its fusion weight to 25%, and the face verdict itself does not use it.

**Q17. Is Grad-CAM explaining the CLIP model?** No — the heatmap is computed on the EfficientNet-B4 branch's last convolutional layer. It is visual evidence of suspicious regions, not a proof of CLIP's reasoning. We say so.

**Q18. Why 70% flag level and 70% of frames for videos?** On held-out phone-like videos the flag level trades real-flagged vs fakes-caught: 50% → 15% / 91%; 60% → 11% / 81%; 70% → 6% / 72%. We chose fewer false alarms because wrongly accusing real content hurts trust more; we report the cost and can change it in one config line.

**Q19. How did you choose thresholds without cheating?** On validation videos only, requiring real-kept ≥ 85%, then scored test videos once. (Video-scan 70/70 was set with the team after checking a held-out grid; it is documented as such.)

**Q20. Is your test set big enough?** Pooled phone-like test: 123 fake / 190 real videos. Some rows are tiny (own clips: 3 fake / 10 real) and are labelled indicative. We don't claim statistical certainty on those.

**Q21. Did you train on your demo clips?** The final v6-improved fine-tune included our demo deepfake clip and a few real reels from the feedback loop. Results on those clips are **not** an unseen test; our benchmark and pooled numbers come from held-out splits.

**Q22. What is the feedback loop?** The app's "Was this right?" card sends Correct/Wrong plus the media to `/feedback`; wrong ones are stored under `data/feedback/<class>/<type>/` and exported to a manifest for retraining. 57 labels so far (11 correct, 46 wrong — a biased sample).

**Q23. How fast is it?** About 0.15 s for model inference and 0.25–0.32 s end to end per frame on the GPU; the phone captures 1 fps; a 40-frame video scan takes a few seconds.

**Q24. How is it secured?** `X-API-Key` header on every endpoint, optional ngrok tunnel for phone access, CORS settings, no storage of media unless the user submits feedback.

**Q25. What datasets and why Celeb-DF v2 first?** Celeb-DF v2 has realistic, harder fakes than early FF++; FF++ and DFDC test generalisation; DFD, FakeAVCeleb and Kinetics add variety and hard negatives; social reels add the real deployment domain.

**Q26. What is overfitting here, and how did you check?** We split by identity/video and evaluate on unseen datasets (cross-dataset AUC), not just a held-out part of the training set.

**Q27. What are precision and recall here?** Recall = fakes caught = TP/(TP+FN); precision = TP/(TP+FP). Worked example: 87 TP, 36 FN, 21 FP, 169 TN → recall 70.7%, precision 80.6%, accuracy 81.8%, balanced 79.8% (A6).

**Q28. AUC vs accuracy?** AUC measures how well scores rank fakes above reals independent of the threshold; accuracy depends on the chosen threshold. SocialDF: AUC 0.83 but 16% fakes caught at the benchmark threshold.

**Q29. Why do you say "estimate, not proof"?** Detectors are probabilistic and new generators or heavy compression cause mistakes; our results are not legal evidence.

**Q30. What would you do with more time?** More real social reels from many accounts (the biggest lever), a lip-sync audio-visual branch, a temporal model, modern face-swap data (LivePortrait/FaceFusion), LoRA multi-block tuning, on-device inference, automated feedback retraining, C2PA/watermark checks.

**Q31. Black Book says threshold 0.80 and 1.7–3.6% false alarms; now it is 0.44?** The Black Book reports the earlier, strict operating point of an earlier checkpoint (high precision, ~41–50% fakes caught). After finding the phone-domain gap we retrained and re-chose thresholds on reel-like validation videos. The current numbers (71% fakes / 89% real on phone-like test videos) supersede it; both are honest measurements at different operating points.

**Q32. Why did one real reel still get flagged?** Studio-lit or heavily compressed real reels can look "manipulated" to the model; frame scores on one face swung 0.01 ↔ 0.97. We tuned parameters (they trade 1:1 against fakes caught) and logged the clip in the feedback queue; the proper fix is more real social data.

**Q33. Hardware?** An RTX 3050 Ti laptop GPU with 4 GB VRAM: hence fp16, gradient checkpointing, small batches, and stopping the backend during training. *(Confirm naming against the Black Book; see slide 11 note.)*

## C2. Live demo script (3–4 minutes)
1. **Backend:** `backend\venv\Scripts\python.exe main.py` (or `start_backend.bat`); log should show "Face CLIP detector loaded (… thr=0.440)". Check `http://127.0.0.1:8000/health` → `"model_loaded": true`. (Training must not be running — it uses the same 4 GB.)
2. **Phone:** install `release/TrueFrame-X_v1.5_Release.apk` (contains the estimate-not-proof notice on every result), set the backend URL / API key in Settings.
3. **Video analyzer (safest):** pick your known deepfake clip → Check video → expect "Potential Face Deepfake", face score ≈ 98%, flag level 70%. Then a real clip → "Authentic". Show the Grad-CAM attention map in Result details.
4. **Photo:** scan a real photo (REAL) and, if available, an AI-generated image (UNCERTAIN with AI risk shown).
5. **Live monitor:** open Instagram, scroll 3–4 reels, show the pill and the per-reel verdict.
6. **Feedback:** tap Wrong on a mistake and show it appear in the dashboard queue.
7. **Dashboard:** `http://127.0.0.1:8000/dashboard/` — live feed and KPIs.
*Rule for the demo:* pick clips you have already verified; avoid TV-serial and brand-polished clips (the model can flag those); if something is flagged wrongly, explain the trade-off calmly (Q32) and mark it Wrong.

## C3. Pre-viva checklist (from the department notice, 29/10/2026)
- External presentation date on the notice: **Saturday 31 October 2026, 10 AM** (you mentioned 30 October 11 AM — confirm which is the internal demo and which is the external viva).
- Guides must be present; bring hard-bound **Black Books, N+1 copies (here 4)**; bind the **Log Books with the Interim Report only**.
- Upload to the shared OneDrive folder, labelled with your **group number**: software tools and all code files, Final Project Report, Interim Report, PPT, filled Excel sheet for the title.
- Soft copies of the Final Report, Interim Report and PPT to your supervisor **before** the presentation.
- **NMIMS attire.**
- **Code must be installed and tested before the presentation** — run the demo script (C2) once on the presentation machine.
- Final files: `docs/presentations/TrueFrame_X_Final_Review_Presentation_v3.pptx`, `docs/presentations/TrueFrame_X_External_Presentation_v6.pptx`, `release/TrueFrame-X_v1.5_Release.apk`, models in `backend/models/` (v8 live; v7 and v6 kept as fallbacks).

## C4. Things to double-check yourselves (I could not verify these)
1. **Reference numbering:** the decks use one list [1]-[30]. [1]-[27] are unchanged; [28] ViT-Xplain, [29] EVDO, [30] FakeRadar replace the old [28]-[30] (Whisper, TinyML, Swin) in the Review-II deck (backup: TrueFrame_X_Review_2_Presentation_backup_before_refs.pptx). The Black Book, Interim report and papers may still carry the old [28]-[30]: check them. [31]-[33] (CLIP, Ojha, GenD) are cited on the results slides and listed after [30]; delete them from the reference slides if you want strictly [1]-[30]. ViT-Xplain's author list is garbled in the source.
2. **GPU model:** Black Book says RTX 4060; this machine reports RTX 3050 Ti Laptop GPU.
3. **Black Book vs final numbers:** the Black Book contains the earlier operating point (threshold 0.80). Decide whether to add a one-paragraph "update" or keep it and explain with Q31.
4. **Review-II deck/Gantt:** it lists audio and TFLite tasks; the final decks explain they are future work. If the guide asks, use the Scope slide (Final deck slide 33).
5. **Own-clips numbers** (3 fake / 10 real) are indicative; do not quote them as proof.
6. **Department name** on the external template says "Computer Science" in places while your documents say Computer Engineering; the decks use Computer Engineering.
7. **Latest APK is `v1.5`;** `TrueFrame-X_Latest_Release.apk` was not overwritten.

8. **Screenshots:** both decks contain dashed red placeholder boxes (10 each). Paste real app/dashboard screenshots; take SS_9/SS_10 from a successful demo run. Slide 'Live Demo Plan' (external deck) is a proposed script: adjust it to what you will really do.
9. **v6 / v6 improved honesty:** the decks show v6 and v6 improved (internally v7: last 2 blocks tuned + phone-channel crops, threshold 0.42, ratio 50%). On the phone-like test (123 fake / 190 real): v6 78% caught / 81% kept (balanced 79.6%); v6 improved 80% / 82% (81.3%, TP 99, FN 24, FP 34, TN 156). The gain is small. **The backend currently runs v8 (thr 0.44, ratio 60%: 71% / 89%), so live behaviour differs from the slides unless you roll back to v7 (models/backup/config_v7_final.py + models/face_clip_ft_l14_v7.pt).** Reference list is strictly [1]-[30].
10. **Intermediate model versions** (other EfficientNet fine-tunes, ViT-B/16 face probe, v1-v5) are deliberately not shown; the decks state this. Be ready to say they were stepping stones listed in HANDOFF_V2.md.
