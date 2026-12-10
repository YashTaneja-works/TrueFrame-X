# TrueFrame-X — Master Engineering Handoff (Version 2)
**Target Audience**: Claude / Incoming Senior AI & Systems Engineers  
**Date**: October 2026 (Updated post-v6 Multi-Source Training & Live Testing)  
**Project Root**: `D:\Capstone Project`  
**Primary Language/Runtime**: Python 3.12/3.14 (FastAPI, PyTorch, OpenCLIP, OpenCV) & Dart/Flutter (Android)  

---

## Executive Summary & Quick-Start

TrueFrame-X is an end-to-end, real-time forensic detection system built to identify **face deepfakes** and **AI-generated video content** (Sora, Veo, Kling, Wan, Hunyuan) in mobile short-form video streaming (Instagram Reels, YouTube Shorts, TikTok).

The system consists of:
1. **Android Application (`android_app/`)**: Flutter app with background `MediaProjection` screen recording, real-time floating status overlay, frame streaming, and a user feedback loop.
2. **FastAPI Backend (`backend/`)**: High-throughput multi-modal forensic server running on CUDA (RTX 3050 Laptop GPU, 4GB VRAM).
3. **Web Dashboard (`dashboard/`)**: React + Vite monitoring console served directly by FastAPI at `/dashboard/`.

### Quick Run Commands
- **Local Server**: Run `.\start_backend.bat` in root (starts FastAPI on `http://127.0.0.1:8000`).
- **Public Tunnel (for Android phone streaming)**: Run `.\start_public.bat` (exposes backend via ngrok tunnel `https://customer-niece-catty.ngrok-free.dev` with `X-API-Key` auth).
- **Test Suite**: Run `backend\venv\Scripts\python.exe -m pytest backend/tests` (15 unit tests, ~20s).
- **GPU Training**: `backend\venv\Scripts\python.exe backend\training\train_face_ft.py ...` (always stop backend first to free 4GB VRAM).

---

## 1. System Architecture & Component Breakdown

```
                       +---------------------------------------+
                       |    Android Device (Instagram/Shorts)  |
                       |  Flutter App / Foreground Service     |
                       |  MediaProjection -> 1-3 FPS JPEG      |
                       +-------------------+-------------------+
                                           |
                              HTTP / REST Base64 Frames
                                (X-API-Key Authenticated)
                                           v
+-----------------------------------------------------------------------------------------+
|                               FastAPI Backend (Port 8000)                                |
|                                                                                         |
|  1. Quality Gate: Laplacian blur filter (>=6.0), Face size (>=48px), Bounding box area   |
|                                                                                         |
|  2. Parallel Detection Branches:                                                        |
|     +-----------------------------------------+  +-----------------------------------+  |
|     | Branch A: Face-Deepfake Classifier      |  | Branch B: Whole-Frame AI Detector |  |
|     | - MTCNN Face Crop & Alignment           |  | - Viewport Crop (drops mobile UI) |  |
|     | - OpenCLIP ViT-L/14 (LN-tuned v6)       |  | - Frozen CLIP ViT-B/16 Encoder    |  |
|     | - Test-Time Augmentation (TTA: Flip)    |  | - Logistic Probe (v2 Kahani/Sora) |  |
|     | - Piecewise Calibrated Output           |  | - Detects full-frame synthetic    |  |
|     +-----------------------------------------+  +-----------------------------------+  |
|                                                                                         |
|  3. Ancillary Forensic Feature Extractors:                                               |
|     - 2D-FFT Azimuthal Frequency Domain Analyzer (checkerboard artifact detection)      |
|     - Spatial Skin Smoothing & Blending Boundary Seam Analyzer (Sobel edge gradients)   |
|     - Grad-CAM Dynamic Visual Activation Explainer (Face boundary overlays)            |
|                                                                                         |
|  4. Arbitration & Consensus Engine (`scroll_detector.py`):                              |
|     - Authentic Human Face Veto (Prevents AI whole-frame false alarms on real videos)   |
|     - Mobile Reel Swipe & Transition Detection (Frame-differencing / UI motion)        |
|     - 3-State Calibrated Thresholding (REAL < 0.38 <= UNCERTAIN < 0.72 <= DEEPFAKE)     |
|     - Multi-Frame Temporal Reel Buffer Consensus Voting                                 |
+-----------------------------------------------------------------------------------------+
       |                                                                   |
       v                                                                   v
SQLite Database (`detections.db`)                                React Web Dashboard (`/dashboard/`)
- Audit logs & Inference latency                                 - Live detection feed
- Feedback records & Retraining queue                            - Model performance KPIs
```

---

## 2. Comprehensive Model Evolution & Benchmark History

Across the lifecycle of the project, seven primary iterations of the face model and two generations of the whole-frame AI generator probe have been engineered and evaluated.

### Model Progression Table (Empirical Benchmark on Held-Out Test Splits)

| Model Checkpoint | Backbone Architecture | Training Sources & Data Mixture | Held-Out Video AUC | Total Fakes Caught | False Alarms (Real Flagged) | Key Strengths & Failure Modes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **Paper Baseline** (`deepfake_efficientnet_b4.pth`) | EfficientNet-B4 | Celeb-DF v2 only (academic benchmark) | 0.634 (FF++) / 0.390 (SocialDF) | ~35.0% | 28.5% | Overfitted to academic clean Celeb-DF. Total cross-dataset collapse when tested on mobile reels. |
| **Reels Fine-Tune** (`deepfake_efficientnet_b4_reels.pth`) | EfficientNet-B4 | Celeb-DF v2 + FF++ + DFDC | 0.812 (FF++) / 0.445 (SocialDF) | ~52.0% | 18.2% | Improved benchmark score, but remained essentially at random chance on compressed social media reels. |
| **ViT-B/16 Probe** (`face_clip_ft.pt`) | CLIP ViT-B/16 + Linear Probe | FF++ + DFDC (Frozen backbone) | 0.884 (FF++) / 0.640 (SocialDF) | ~58.0% | 14.0% | Proved zero-shot representation capability of CLIP, but linear probe had insufficient capacity for boundary seams. |
| **ViT-L/14 v0** (`face_clip_ft_l14.pt`) | OpenCLIP ViT-L/14 (LN tuned) | FF++ + DFDC + FakeAVCeleb (`thr=0.80`) | 0.941 (Overall) / 0.619 (SocialDF) | ~41.0% (at 0.80) | 1.7% – 5.0% | Clean, conservative baseline. High precision but missed subtle face-swaps due to very high threshold. |
| **ViT-L/14 v4** (`face_clip_ft_l14_v4.pt`) | OpenCLIP ViT-L/14 (LN tuned) | FF++, DFDC, FAV, Reels, 46 incoming reels (`thr=0.55`) | 0.979 (5,194 vids) | 94.3% | 7.4% | Ingested first batch of real/fake reels with `--reel-aug`. Greatly improved reel recall, but struggled with motion blur. |
| **ViT-L/14 v5** (`face_clip_ft_l14_v5.pt`) | OpenCLIP ViT-L/14 (LN tuned) | 7 Sources (`ff`, `dfdc`, `fav`, `reels`, `cdf`, `dfd`, `own`) | 0.980 (5,203 vids) | 94.3% | 7.1% (0.0% SocialDF) | Balanced 48 real + 46 deepfake user reels. Top/bottom split reels separated. However, threshold 0.518 was hyper-sensitive on unseen celebrities. |
| **ViT-L/14 v6 (Current)** (`face_clip_ft_l14_v6.pt`) | OpenCLIP ViT-L/14 (LN tuned) | 8 Sources (+ Kinetics-700 hard negatives, 210k crops) | **0.983 (5,263 vids)** | **94.9%** | **6.5% (0.0% SocialDF)** | **Celeb-DF v2 AUC 0.989 (95.2% caught, 5.4% FA)**. `FACE_TTA=True`, calibrated operating threshold `0.65`. |

### Whole-Frame AI-Generated Video Probes
- **Probe v1 (`ai_frame_probe_v1.joblib`)**: Trained on Gen_Videos (Sora, Veo, Kling, LTX, Wan vs UCF101/Kinetics). Caught Sora/Veo at 92–97%, but completely missed stylized Pakistani/Hindi AI drama Shorts (0% caught).
- **Probe v2 Kahani (`ai_frame_probe_v2_kahani.joblib`)**: Retrained with 27 AI drama Shorts. Caught Kahani clips at 100%, but caused severe false alarms on real Instagram reels until the authentic face veto was implemented in `pipeline.py`.

---

## 3. The Core Forensic Pitfalls & Resolved Engineering Bugs

### Bug 1: The UNCERTAIN Overload Bottleneck
- **Symptom**: 60–80% of all real reels streamed from mobile devices returned `UNCERTAIN`.
- **Root Cause 1 (Blur Quality Gate)**: `MIN_BLUR_LAPLACIAN = 25.0` was designed for uncompressed camera raw frames. Real H.264 mobile streaming over WebRTC/HTTP typically exhibits Laplacian variance between `5.0` and `18.0`. Consequently, every authentic frame was stamped `valid=False`, which suppressed confidence to $\le 0.35$ and forced `label = "UNCERTAIN"`.
- **Root Cause 2 (Dead-Zone Threshold Trap)**: `DETECTION_THRESHOLD_LOW = 0.45` and `DETECTION_THRESHOLD = 0.80` created a massive 35% dead-zone where any score between 0.45 and 0.80 was forced to `UNCERTAIN`.
- **The Fix**:
  1. Lowered `MIN_BLUR_LAPLACIAN` to `6.0` and `MIN_FACE_SIZE` to `48px` in `backend/config.py`.
  2. Narrowed threshold bounds to `[0.38, 0.72]`.
  3. Added quality gate bypass in `backend/detection/pipeline.py`: Authentic human faces with mild motion blur (blur variance $\ge 4.0$, width $\ge 35\text{px}$) are certified as `REAL`.

### Bug 2: The Whole-Frame AI Probe Hijacking Real Reels
- **Symptom**: User tested genuine camera reels of real people, and the detector suddenly flagged them as `DEEPFAKE / AI_GENERATED` with confidence `0.98+` despite the face model scoring `cnn = 0.12` (completely real).
- **Root Cause**: In `backend/detection/pipeline.py` (lines 480–487), the rule was:
  ```python
  if ai_frame >= settings.AI_FRAME_THRESHOLD:
      frame_confidence = max(frame_confidence, settings.DETECTION_THRESHOLD, ai_frame)
  ```
  Instagram reels contain high color saturation, beauty filters, music waveform overlays, and heavy compression. The whole-frame probe (`ai_frame_detector.py`) misclassified these background artifacts as synthetic generative noise and output `ai_frame = 0.98`. The rule then completely overrode the clean face model score.
- **The Fix**: Added the **Authentic Human Face Protection Rule** in `backend/detection/pipeline.py`:
  ```python
  has_authentic_face = (
      primary_quality.face_width >= 35
      and frame_confidence < 0.55
      and primary_ai_risk < 0.50
  )
  ai_frame_hit = (
      ai_frame is not None
      and ai_frame >= settings.AI_FRAME_THRESHOLD
      and not has_authentic_face
  )
  ```
  If a genuine, clear human face is verified, the background whole-frame probe is forbidden from overriding the verdict into `AI_GENERATED`.

### Bug 3: The Unseen Celebrity Face False Alarm
- **Symptom**: Videos of un-modeled celebrities in studio lighting or heavy makeup triggered `cnn = 0.95+` (false alarms).
- **Root Cause**: In `face_clip_detector.py`, `to_cnn_scale()` maps raw probability `p` piecewise such that `FACE_CLIP_THR` lands exactly on `DETECTION_THRESHOLD = 0.72`. When `FACE_CLIP_THR` was set to `0.518` (5% FPR on clean validation data), any face scoring `0.53` got scaled to $> 0.72$ (DEEPFAKE). Celebrity faces with studio contrast, makeup, and heavy contouring naturally score around `0.50 – 0.60` on zero-shot OpenCLIP.
- **The Fix**:
  1. Integrated 33,416 Celeb-DF v2 crops and 3,746 Kinetics-700 unconstrained wild faces into `v6` training.
  2. Enabled `FACE_TTA = True` (averages horizontal mirror flips to eliminate lighting asymmetry).
  3. Raised the operating threshold to `FACE_CLIP_THR = 0.65`, allowing authentic celebrity faces scoring `0.45 – 0.60` to stay safely certified as `REAL`.

### Bug 4: Top/Bottom Comparison Reel Ground-Truth Contamination
- **Symptom**: In user-submitted comparison videos (e.g. `ADITYA_DTZ-_5bkzMK.mp4`, `Ozair Tareen_DdEYWQWC8uF.mp4`), one half of the screen was real and the other half was deepfaked.
- **Fix**: Custom split-screen cropping logic was implemented to separate top and bottom bounding boxes and assign independent ground-truth labels directly to each crop, preventing synthetic faces from contaminating the real training set.

---

## 4. What Has Been Achieved vs What Has NOT

### What is Achieved and Verified
- **Multi-Modal Ensemble Generalization**: On academic and held-out benchmarks (5,263 videos), `v6` achieves **0.983 AUC, 94.9% fakes caught, and 94.8% accuracy**.
- **Zero False Alarms on SocialDF Authentic Reels**: Tested across 429 real videos (including 110 from the held-out `officialblazequotes` account), yielding **0.0% false alarms**.
- **Instant Latency**: Average pipeline inference latency is **~250–320ms per frame** on CUDA, enabling smooth 2–3 FPS live screen monitoring.
- **Elimination of UNCERTAIN Hangs**: Valid mobile reels reach consensus in 2–3 frames.
- **Explainability**: Working Grad-CAM activation heatmap generation overlaid on the primary face.

### What is NOT Achieved (The Hard Truth)
1. **Audio-Visual / Voice-Over Deepfakes**:
   - Modern social media accounts routinely post real celebrity clips overlaid with an ElevenLabs/GPT-4o AI-cloned voice.
   - Because the face visual features are 100% authentic, **every visual-only model (including ours) scores near random chance (~50% accuracy / 0.62 AUC)**.
   - Feasibility testing with MediaPipe lip landmarks + audio loudness envelopes showed only 0.69 AUC with hand-crafted features. A true solution requires a learned audio-visual lip-sync embedding model (SyncNet / Wav2Lip architecture).
2. **Temporal Frame-to-Frame Jitter**:
   - The current model evaluates frames independently and averages them temporally. It does not model temporal inter-frame dynamics (e.g. eye-blinking consistency, lighting flicker across 15 frames).
3. **Limited Parameter Capacity (LayerNorm Fine-Tuning Only)**:
   - To avoid catastrophic forgetting of CLIP's visual representations, only the LayerNorm weights and head are fine-tuned (103,169 parameters out of 304 Million).
   - This prevents overfitting but limits the network's ability to learn brand new 2026 generative artifacts (e.g. LivePortrait, FaceFusion v3).

---

## 5. Master Roadmap for Claude (Next Engineering Steps)

When continuing technical execution on TrueFrame-X, follow this strict, prioritized sequence:

### Priority 1: Implement Identity-Tracking Video Analyzer (Phase 1 of Handoff)
- **Problem**: When a video contains multiple people (e.g. interviewer + celebrity), `pipeline.py` currently selects the largest face box (primary face). If the swapped face is smaller, or if background extras appear, verdicts can fluctuate.
- **Implementation**:
  - In `backend/detection/video_analyzer.py`, implement IoU-based face bounding box tracking across frames.
  - Track each person as an independent identity track ($T_1, T_2, \dots$).
  - Score each track separately over time using trimmed mean aggregation.
  - Flag the video as `DEEPFAKE` if **any single track with $\ge 8$ valid frames** exceeds `settings.DETECTION_THRESHOLD`.

### Priority 2: LoRA Multi-Block Fine-Tuning (Phase 3 of Handoff)
- **Problem**: LayerNorm tuning has reached an empirical ceiling at ~0.983 AUC.
- **Implementation**:
  - Add Low-Rank Adaptation (LoRA, rank $r=8$ or $r=16$, $\alpha=16$) to the Query, Key, and Value projection matrices of the last 4 to 6 transformer blocks in `OpenCLIP ViT-L/14`.
  - Trainable parameters will increase from 103k to ~1.2M.
  - Train using `train_face_ft.py` with `--sources ff dfdc fav reels cdf dfd own kin` using a small learning rate (`1e-4` on LoRA, `1e-5` on LN).
  - Check cross-dataset generalization against `research/face_eval/baseline.json`. Only adopt if held-out test AUC improves without increasing real-reel false alarms.

### Priority 3: Audio-Visual Lip-Sync Branch (`av_sync`)
- **Problem**: Voice-over fakes bypass visual scrutiny.
- **Implementation**:
  - Ingest the audio stream from incoming videos (`ffmpeg -i input.mp4 -vn -acodec pcm_s16le -ar 16000 audio.wav`).
  - Extract cropped mouth region frames (using MTCNN landmarks: points 3 and 4 for mouth corners) resized to $96 \times 96$.
  - Load a pre-trained SyncNet model (two-stream CNN: 5-frame video window + 0.2s Mel-spectrogram window).
  - Compute the L2 distance between the audio and visual feature vectors. Genuine speech produces distance $\le 6.5$; unsynced AI dubbing produces distance $\ge 8.5$.
  - Add `av_sync_score` to `pipeline.py` and fuse into the final decision.

### Priority 4: Modern In-the-Wild Face-Swap Hard Negatives
- **Problem**: Academic datasets (FF++, Celeb-DF) were generated with older tools (DeepFaceLab, FaceSwap).
- **Implementation**:
  - Use current open-source face-swappers (**InsightFace inswapper_128.onnx**, **FaceFusion**, **LivePortrait**) to generate 100 modern face-swapped reels from team member videos.
  - Add them under `datasets/modern_crops/fake/` and include them in the training source list.

---

## 6. Project Configuration Reference (`backend/config.py`)

Below is the verified production configuration required for live operation:

```python
# Model Checkpoints
FACE_MODEL: str = "clip_ft"
FACE_CLIP_CKPT: str = "face_clip_ft_l14_v6.pt"
FACE_CLIP_THR: float = 0.65              # Calibrated for unseen celebrities & mobile reels
FACE_TTA: bool = True                    # Horizontal flip Test-Time Augmentation enabled
FACE_VIDEO_AGG: str = "mean"             # Mean aggregation across frames

# Multi-Modal Decision Thresholds
DETECTION_THRESHOLD: float = 0.72        # Threshold for DEEPFAKE verdict
DETECTION_THRESHOLD_LOW: float = 0.38    # Threshold for REAL verdict (0.38 - 0.72 = UNCERTAIN)
REEL_MIN_VALID_FRAMES: int = 2           # Minimum frames needed before declaring consensus
REEL_MAX_HISTORY: int = 25               # Temporal memory window for scrolling reels

# Quality Gating (Calibrated for H.264 Mobile Compression)
MIN_BLUR_LAPLACIAN: float = 6.0          # Prevents normal mobile camera blur from failing quality
MIN_FACE_SIZE: int = 48                  # Accommodates 9:16 vertical video portraits
ENABLE_GRADCAM: bool = True              # Dynamic explainability heatmap overlay

# Whole-Frame AI Detection Branch
AI_FRAME_BRANCH: bool = True
AI_FRAME_THRESHOLD: float = 0.80         # Probe threshold for non-face synthetic video
AI_VIDEO_THRESHOLD: float = 0.80
```

---

## 7. Crucial Constraints & Academic Guidelines

1. **GPU Resource Budget**:
   - The primary deployment workstation has an **NVIDIA GeForce RTX 3050 Laptop GPU with 4,096 MiB (4 GB) VRAM**.
   - **Always terminate the running backend process (`Ctrl+C`) before launching training or evaluation suites**, otherwise PyTorch will crash with `CUDA out of memory`.
2. **Documentation Integrity**:
   - Never report in-domain Celeb-DF v2 accuracy (96.72%) as "general real-world accuracy".
   - The final university project documentation must report the measured held-out multi-source metrics: **98.3% Test AUC, 94.8% Test Accuracy, 94.9% Fakes Caught, and 0.0% False Alarms on SocialDF authentic reels**.
3. **Backup Directory**:
   - Previous model checkpoints are archived in `backend/models/backup/`. Never overwrite a model without generating a timestamped or versioned backup.
