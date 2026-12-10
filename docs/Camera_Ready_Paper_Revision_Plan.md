# TrueFrame-X camera-ready paper: revision plan

Audience: the three authors, deciding what to change in the accepted paper (Paper ID 407, `Implementation.pdf`).

Sources compared: the submitted paper, the reviewer comments, the code in `backend/` and `android_app/`, `docs/HANDOFF_V2.md`, `research/face_eval/*.json`, and the Black Book (`docs/reports/TrueFrame_X_Black_Book_Final_Report.pdf`).

## 1. Bottom line

The paper's concept is still valid and can be kept: an explainable, multi-stream deepfake detector for mobile platforms, with an Android client, a FastAPI backend and a React dashboard, producing Grad-CAM overlays.

The paper's implementation claims were written before the work was done, and several do not match what exists. Three are serious:

| # | Claim in paper | What the project actually has |
|---|---|---|
| 1 | Audio Mel-CNN stream (16 kHz, 128 Mel bands) | **Not implemented.** There is no audio code in `backend/` or `android_app/`. Only a feasibility test exists (`research/experiments_2026-10-23/av_sync_feas.csv`): hand-crafted lip and loudness features gave about 0.69 AUC. |
| 2 | TFLite INT8 model, 21.3 MB, **38.4 ms on an ARM Cortex-A78 NPU**, on-device inference | **Not implemented.** There is no TFLite, ONNX or TensorFlow in `pubspec.yaml` or the app. Inference runs on the server. The Black Book lists INT8 as future work. |
| 3 | Cross-dataset AUC 88.2 (FF++), 83.7 (DFDC), 91.4 (FakeAVCeleb) for the Celeb-DF-trained ensemble | Your own measurement of the Celeb-DF-trained EfficientNet-B4 is **0.634 on FF++ c23 and 0.390 on SocialDF** (Black Book §4.1.2). The paper's numbers contradict it. |

Reviewer 3's question on the 38.4 ms figure cannot be answered honestly as written. The only truthful answer is that the figure was a projection and not a measurement. The camera-ready must remove it and report the latency you actually measured.

Keeping a claim you cannot reproduce is the larger risk, because a reviewer can ask for code, a demo or logs. Removing it costs less.

## 2. Claim-by-claim audit

Status: **KEEP** is supported by the project. **FIX** needs a correction. **REMOVE** has no support. **VERIFY** means I could not confirm it from the repo and you must check your own logs.

### Abstract and contributions

| Paper text | Status | Action |
|---|---|---|
| Three concurrent streams: EfficientNet-B4, 2D-FFT, Mel-CNN audio | REMOVE the audio stream | Describe the streams you have: (i) face spatial branch, (ii) 2D-FFT frequency analyzer, (iii) whole-frame generative probe. This keeps "three streams" and "multi-modal" in the sense of vision-language, frequency and scene-level evidence. |
| Late fusion with learned weights 0.5/0.3/0.2, grid-searched | FIX | The live pipeline uses rule-based arbitration. `FUSION_MODE` defaults to `cnn_only`, `FREQ_WEIGHT_SCALE` is 0.25, and there is an "authentic face veto" rule. Describe that. Do not call it a learned ensemble. |
| INT8 TFLite, <22 MB, <50 ms on-device | REMOVE | Replace with measured server-side latency (§4). |
| 96.8% AUC on Celeb-DF v2 and 38.4 ms | FIX | Keep Celeb-DF v2 as an in-domain result only. State its cross-dataset collapse next to it. |
| "Mid-tier mobile phone" latency | REMOVE | The phone only captures frames and renders overlays. |

### Architecture and method

| Paper text | Status | Action |
|---|---|---|
| Seven-layer architecture, Fig. 1 | KEEP | Drop "Mel-Spectrogram" from the Preprocessing layer and "FFT-CNN — Mel-CNN" from the AI layer. Add the CLIP branches. |
| Face crop 380x380 for EfficientNet-B4 | FIX | `MODEL_INPUT_SIZE = 224`, and Black Book Table 4.2 also says 224. |
| MTCNN with 15% padding and affine alignment to a fronto-parallel pose | VERIFY | The code has `FACE_MARGIN = 20` px and a "train_match" crop. I saw no affine alignment. |
| FFT branch is a "light 4-layer CNN" | FIX | `backend/detection/frequency_analyzer.py` is a non-learned radial power spectrum heuristic. Call it a "2D-FFT spectral analyzer" (the Black Book already says "heuristic"). The 88.3% AUC row must be labelled as this heuristic. |
| Audio extraction, Mel-CNN (Sec. III-B3, III-C3), Eq. 2 audio term | REMOVE | Move to Future Work. |
| Grad-CAM Eqs. 3-4, alpha 0.55 | KEEP, with a disclosure | `GradCAMExplainer` hooks `backbone.blocks.6` of the **EfficientNet-B4**. With the live config the verdict comes from the **CLIP** branches, so the heatmap explains the legacy CNN and not the deciding model. Say so. |
| Quantization (Sec. III-F, Eq. 5, Table VII) | REMOVE | Remove the section, the equation and the table. |
| Table I endpoints | FIX | The real routes are `/api/v1/detect`, `/detect/upload`, `/detect/batch`, `/analyze/video`, `/api/v1/history` (plus `/summary`, `/timeseries`), `/api/v1/feedback`, `/api/v1/metrics/*` and `/health`. Replace `/detect/video`, `/history/stats` and `/metrics` accordingly. |
| Android: default capture every 3 s | FIX | `screen_capture_service.dart` defaults to 1 s, and the Black Book says rate-adaptive 1.0 fps. Dio timeouts (10 s connect, 30 s receive) match. JPEG quality 85 and base64 are VERIFY. |
| Training: 40 epochs, 70/15/15 split | FIX | The Black Book says 20 epochs (peak at epoch 18) and an 80/10/10 split. Pick the one your training logs support. |
| Training GPU "RTX 3050 4 GB, PyTorch 2.3" | VERIFY | `nvidia-smi` on this machine reports an RTX **3050 Ti Laptop, 4 GB**. The Black Book (Tables 3.1 and 4.7) says RTX **4060**. One of them is wrong. |

### Results

| Paper text | Status | Action |
|---|---|---|
| Table IV: spatial 95.1 / freq 88.3 / audio 91.7 / fusion 96.8 | FIX | Delete the audio row. The Black Book Table 4.3 shows the same spatial and frequency numbers, but its 96.8 fusion has no audio stream. Both cannot be true. I found no raw evaluation file for 95.1, 88.3 or 96.8 in the repo. Only 96.72% validation accuracy and 0.968 AUC have a trace (training notes). **Confirm from your training logs before keeping them.** |
| Table VI cross-dataset 88.2 / 83.7 / 91.4 | REMOVE | Replace with the measured Table 4.4 results (§3). |
| Table VIII ablation, +21.2% from audio | REMOVE | Replace with ablations you did run: spatial vs frequency vs fusion (Black Book Table 4.3), ViT-B/16 linear probe vs LN-tuned vs ViT-L/14 (Table 4.4), median vs mean aggregation. |
| Table V "only system with XAI + Mobile + multimodal" | FIX | Remove the Mobile tick and the 38.4 ms entry. Label the other rows "as reported by the original papers, not re-run, different datasets". Soften "the only solution". |
| Sec. V-E: Grad-CAM zones in 78.5% / 62.1% / 43.7% of 200 detections | REMOVE | I found no annotation or counts for this anywhere in the repo. |
| Datasets: ASVspoof 2021 | REMOVE | Not used. |
| Datasets: FakeAVCeleb as an audio-visual benchmark | FIX | It was used only for visual face crops in training. |
| Limitation: AUC drops about 18% on diffusion media | REMOVE the figure | No trace in the repo. Replace with the measured whole-frame probe results (§3). |

### Inconsistencies inside your own documents

Fix these before anyone cites them, and align the Black Book too:

- **Which face model the numbers describe.**
  - Black Book and README: ViT-L/14, 0.904 FF++ and 0.954 DFDC at threshold 0.80.
  - `config.py`: `face_clip_ft_l14_v6.2.pt` with `FACE_CLIP_THR = 0.44`.
  - HANDOFF_V2: v6, AUC 0.983 on 5,263 videos at threshold 0.65, but the config reference says `v6.pt` and `FACE_VIDEO_THRESHOLD` is 0.70.
  - **Pick one checkpoint and report its numbers consistently.**
- **Latency.** HANDOFF says about 250-320 ms per frame. The Black Book says 130-220 ms, with a mean of 221.5 ms in Table 4.7.
- **Black Book Figure 3.3 is not real Grad-CAM output.** `docs/report_tools/generate_figures.py` draws it from a hand-coded elliptical ring mask. It must not appear in the paper as evidence. Figure 3.3 in the Black Book is a separate integrity problem you should fix too.

## 3. What the project can honestly claim

All of these have traces in the Black Book or `research/`. Re-check each against its evaluation file before final.

- Stage 1, the paper baseline: EfficientNet-B4 on Celeb-DF v2 reaches 96.72% validation accuracy and 0.968 AUC in-domain, then **collapses to 0.634 AUC on FF++ c23 and 0.390 on SocialDF**. This is the paper's own finding and it motivates everything else.
- Stage 2, a CLIP ViT-L/14 face branch with LayerNorm-only tuning (103,169 trainable parameters), evaluated on identity-disjoint held-out splits: **0.904 AUC on FF++ c23 and 0.954 on DFDC**. On SocialDF in-the-wild reels it is **0.619**, which is weak and should be stated.
- A whole-frame CLIP ViT-B/16 probe on generator-disjoint splits: 0.9959 test AUC; 88.0-92.5% of unseen Sora 2 clips and 95.5-97.0% of Veo 3.1 clips caught; 2.5-3.2% false alarms on unseen Kinetics classes; 7 of 7 held-out Pakistani AI-drama Shorts. The sample sizes are small (40 to 45 clips per generator, 7 drama clips). Say so.
- The Android client (MediaProjection foreground service, overlay alerts), the FastAPI + SQLite backend, the React dashboard and a feedback loop are all implemented. Reviewer 2 praised exactly this end-to-end engineering.

## 4. Latency and "edge" wording

- Remove every on-device claim. State that the phone captures and displays, and that inference runs on a GPU server reachable over Wi-Fi.
- Replace the 38.4 ms figure with **server-side per-stage latency** (Black Book Table 4.7: end-to-end 221.5 ms mean, 327.4 ms P95), **after re-measuring on the real GPU** and naming it correctly. Say explicitly that the figure covers the face branch, the whole-frame probe and the Grad-CAM step, and does **not** cover audio, because there is no audio.
- The title says "Mobile Edge Platforms". Ask the organizers whether a small subtitle change is allowed, for example "Mobile Platforms with an Edge GPU Server". If the title is fixed, keep it and define "edge" in the abstract as the local-network GPU server.

## 5. Answering the reviewers

| Comment | Recommended answer |
|---|---|
| R3: add real Grad-CAM figures | Do it. Generate real overlays from the backend on real frames (see §7). Do not reuse Black Book Fig. 3.3. State in the caption which model the heatmap comes from. |
| R3: does 38.4 ms include audio and Mel extraction? | The figure is withdrawn. There is no audio stream. The camera-ready reports measured server-side latency with the stage breakdown. |
| R3 and R2: diffusion-model vulnerability | The EfficientNet and FFT streams do not detect diffusion video. The added whole-frame probe does, with the measured results in §3. Do not scope the paper as "GAN-focused". Present it as face-manipulation plus whole-frame synthetic video, and state the limits. |
| R2: audio branch adds +21.2% | Withdrawn. Audio is future work, and your own feasibility test (about 0.69 AUC with hand-crafted features) supports a learned lip-sync model as the next step. |
| R2: Grad-CAM figures missing | Added (same as R3). |

## 6. Suggested replacement wording (draft; confirm every number against your logs)

**Abstract (core sentences).**
"TrueFrame-X is an explainable multi-stream system for real-time deepfake and AI-generated video detection on mobile platforms. An Android client captures the screen and a GPU backend scores each frame with (i) a face-manipulation branch, (ii) a 2D-FFT spectral analyzer and (iii) a whole-frame generative-video probe, and overlays a Grad-CAM heatmap. A Celeb-DF v2 EfficientNet-B4 baseline reaches 0.968 AUC in-domain but 0.634 on FaceForensics++ and 0.390 on in-the-wild reels, so we replace the face branch with a CLIP ViT-L/14 model with LayerNorm-only tuning, reaching 0.904 and 0.954 AUC on identity-disjoint FF++ and DFDC splits. The whole-frame probe flags most unseen Sora 2 and Veo 3.1 clips at about 2.5% false alarms on unseen real content. End-to-end server-side latency is [measured value] ms per frame. We report limitations including weak in-the-wild face performance (0.619 AUC on SocialDF) and blindness to voice-only fakes."

**Contribution bullets to replace.** Delete the INT8/TFLite and "learned late fusion" bullets. Add: the cross-dataset collapse analysis, the decoupled face and whole-frame design, the decision rules (authentic-face veto, three-state thresholds, multi-frame voting), and the end-to-end Android + FastAPI + dashboard system.

**Limitations to add.** Voice-over fakes are not detected (visual-only models score about chance). There is no temporal modelling. Fine-tuning is LayerNorm-only. The Grad-CAM overlay explains the CNN and not the CLIP decision. Evaluation sets are small for the generative probe. Training used a single 4 GB laptop GPU.

## 6a. Check before submitting

- Make sure no test video, identity or clip was used for threshold tuning or training. The v6 model was trained on user-labelled reels. State exactly which splits were used for calibration and which were never seen.
- Reproduce each retained table from a saved evaluation file and keep it in `research/`.

## 7. Next step (needs your go-ahead)

Reviewers want real Grad-CAM figures, and the cleanest way is to run the existing `GradCAMExplainer` through the backend on real sample frames (authentic and manipulated) and save the overlays. I'd need you to tell me which clips or face crops you are allowed to publish. I can also draft the full revised paper text from this plan. Say which you want first.
