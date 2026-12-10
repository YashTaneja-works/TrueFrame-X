# Proposed Methodology — DeepGuard

## Real-Time AI-Generated Media Detection System for Mobile Social Media Content

---

## 1. System Overview

DeepGuard is a three-tier hybrid system designed for real-time passive detection of AI-generated and deepfake media during mobile social media consumption. The novelty lies in its continuous, user-transparent monitoring architecture — the first system to integrate mobile-level frame capture with cloud-assisted AI inference and real-time overlay feedback.

---

## 2. Research Objectives

1. Design and implement a mobile-first deepfake detection system capable of analyzing social media content in real-time without user intervention
2. Fine-tune EfficientNet-B4 on the Celeb-DF v2 dataset optimized for compressed short-form video frames
3. Achieve ≥85% accuracy with ≤200ms end-to-end latency per frame on RTX 3050 hardware
4. Implement a lightweight frame sampling strategy (2-3 FPS) that balances detection accuracy and battery efficiency
5. Evaluate the system against standard deepfake detection benchmarks and latency metrics

---

## 3. System Architecture

### 3.1 Three-Tier Architecture

```
┌─────────────────────────────────────────────┐
│         TIER 1: MOBILE APPLICATION          │
│  - Android Flutter App                       │
│  - Screen Capture (MediaProjection API)      │
│  - Frame Sampling: 2-3 FPS                   │
│  - Floating Overlay Warning System           │
│  - Local SQLite Detection History            │
└──────────────────┬──────────────────────────┘
                   │ HTTP/REST (JPEG frames)
                   │ ~200-800ms round trip
                   ▼
┌─────────────────────────────────────────────┐
│         TIER 2: AI DETECTION ENGINE         │
│  - FastAPI Server (Python)                   │
│  - Face Detection: MTCNN                     │
│  - Deepfake Classification: EfficientNet-B4  │
│  - Mixed Precision Inference (FP16)          │
│  - SQLite Results Database                   │
└──────────────────┬──────────────────────────┘
                   │ REST API
                   ▼
┌─────────────────────────────────────────────┐
│         TIER 3: RESEARCH DASHBOARD          │
│  - React Web Application                     │
│  - Recharts Visualization                    │
│  - Confusion Matrix, ROC Curve               │
│  - Live Detection Feed                       │
│  - Training Curve Analysis                   │
└─────────────────────────────────────────────┘
```

### 3.2 Data Flow Diagram

```
Social Media App (Instagram/TikTok/YouTube)
         │
         │ [Android MediaProjection API]
         ▼
Screen Frame (1920×1080 → 960×540 JPEG, 70% quality)
         │
         │ [Base64 encoding]
         ▼
HTTP POST /api/v1/detect
         │
    ┌────┴────────────────────────────────┐
    │         Detection Pipeline          │
    │  1. Decode JPEG frame               │
    │  2. MTCNN face detection            │
    │     - Multi-scale detection         │
    │     - Confidence threshold: 0.90    │
    │     - Face crop + resize: 224×224   │
    │  3. ImageNet normalization          │
    │  4. EfficientNet-B4 inference       │
    │     - FP16 (CUDA AMP)              │
    │     - Sigmoid output [0,1]          │
    │  5. Threshold comparison (0.5)      │
    │  6. Result aggregation (max-face)   │
    └────┬────────────────────────────────┘
         │
    ┌────▼──────────────────┐
    │ DetectionResult JSON  │
    │ - is_deepfake: bool   │
    │ - confidence: float   │
    │ - label: string       │
    │ - faces_detected: int │
    │ - inference_time_ms   │
    └────┬──────────────────┘
         │
    ┌────▼──────────────────────────────────────┐
    │         Response to Mobile App            │
    │  - Store in SQLite (backend + local)      │
    │  - If deepfake: trigger overlay warning   │
    │  - Update detection history               │
    └───────────────────────────────────────────┘
```

---

## 4. Detection Model Design

### 4.1 Model Architecture

**Base Architecture:** EfficientNet-B4
- Compound scaling with φ=1.0 (EfficientNet-B4 variant)
- 19M parameters, ImageNet top-1 accuracy: 83.0%
- Feature dimension: 1,792 (final global average pooling)

**Custom Head:**
```
EfficientNet-B4 Backbone (frozen→partially unfrozen)
    │
Global Average Pooling → [1792]
    │
Dropout(0.3)
    │
Linear(1792 → 512)
    │
ReLU
    │
Dropout(0.15)
    │
Linear(512 → 1)
    │
Sigmoid → Deepfake Probability [0,1]
```

### 4.2 Training Strategy

**Phase 1 — Feature Extraction (Epochs 1-5):**
- Freeze all backbone layers
- Train only the custom head
- Learning rate: 1×10⁻³

**Phase 2 — Fine-Tuning (Epochs 6-20):**
- Unfreeze last 3 blocks of EfficientNet
- Lower learning rate: 1×10⁻⁴
- Cosine annealing schedule

**Optimization:**
- Optimizer: AdamW (weight_decay=1×10⁻⁴)
- Loss: BCEWithLogitsLoss with class weighting
- Mixed Precision: FP16 via torch.amp (RTX 3050)
- Early stopping: patience=5

### 4.3 Data Augmentation Strategy

To improve robustness on social media compressed content:

| Augmentation | Probability | Rationale |
|---|---|---|
| RandomResizedCrop(224) | 1.0 | Scale invariance |
| HorizontalFlip | 0.5 | Spatial invariance |
| ColorJitter | 0.5 | Lighting variation |
| GaussNoise | 0.3 | Sensor noise simulation |
| GaussianBlur | 0.2 | Motion blur |
| ImageCompression(60-100%) | 0.4 | JPEG artifact simulation |
| Rotate(±10°) | 0.3 | Slight angle variation |

---

## 5. Frame Sampling Strategy

### 5.1 Adaptive Sampling Rate

The mobile app captures frames at a configurable rate (default: 1 frame every 3 seconds) from the screen using Android's MediaProjection API.

**Sampling Decision Logic:**
```
IF previous_result == DEEPFAKE:
    increase_sampling_rate(to: 2 FPS)
ELSE:
    maintain_rate(1 frame per 3 seconds)
```

### 5.2 Frame Pre-processing

1. Screen capture at 960×540 (half resolution for bandwidth efficiency)
2. JPEG compression at quality=70 (balances quality vs transmission size)
3. Base64 encode for HTTP transport (~150KB per frame)
4. Backend decodes, detects faces, runs classification

### 5.3 Face-Focused Analysis

Only facial regions are analyzed (not full frames). This provides:
- Focused feature extraction on deepfake artifacts
- Faster inference (smaller input tensors)
- Privacy-preserving (background is discarded)

---

## 6. MTCNN Face Detection

Multi-task Cascaded Convolutional Network (MTCNN) is used for face detection:

**Three-stage pipeline:**
1. **P-Net** (Proposal Network) — generates candidate face windows
2. **R-Net** (Refine Network) — refines candidates using bounding box regression
3. **O-Net** (Output Network) — outputs final bounding boxes + facial landmarks

**Configuration:**
- Min face size: 60px
- Detection thresholds: [0.6, 0.7, 0.7]
- Margin: 20px around detected face
- Multiple faces: analyze all, report max confidence

---

## 7. Edge-Assisted Inference Architecture

### 7.1 Why Edge-Assisted (Not On-Device)?

| Factor | On-Device ML | Edge-Assisted (Our Approach) |
|---|---|---|
| Inference speed | 800-2000ms (mobile CPU) | 50-200ms (CUDA GPU) |
| Model size | <10MB (quantized) | 90MB (full EfficientNet-B4) |
| Accuracy | Reduced (quantization loss) | Full accuracy |
| Battery impact | High (sustained CPU) | Low (short network burst) |
| Updateability | Requires app update | Server-side update |

### 7.2 Network Optimization

- Frame compression: JPEG quality 70 (~100-200KB per frame)
- Asynchronous HTTP requests (non-blocking UI)
- Local SQLite cache prevents re-query
- Detection results stored locally for offline viewing

---

## 8. Overlay Alert System

### 8.1 Technical Implementation

The floating overlay uses Android's `TYPE_APPLICATION_OVERLAY` window type (requires `SYSTEM_ALERT_WINDOW` permission):

```
Overlay View Properties:
  - Type: WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
  - Width: MATCH_PARENT
  - Height: WRAP_CONTENT
  - Gravity: TOP | CENTER_HORIZONTAL
  - Flags: FLAG_NOT_FOCUSABLE | FLAG_NOT_TOUCH_MODAL
  - Alpha: 0.9
  - Auto-dismiss: 3 seconds
```

### 8.2 Warning Display

```
┌─────────────────────────────────────────────┐
│  ⚠️  AI-Generated Content Detected          │
│  Confidence: 89% · Faces detected: 1        │
│  Source: Instagram · DeepGuard v1.0         │
└─────────────────────────────────────────────┘
```

---

## 9. Evaluation Plan

### 9.1 Quantitative Metrics

| Metric | Formula | Target |
|---|---|---|
| Accuracy | (TP+TN)/Total | ≥85% |
| Precision | TP/(TP+FP) | ≥80% |
| Recall | TP/(TP+FN) | ≥85% |
| F1-Score | 2×P×R/(P+R) | ≥82% |
| AUC-ROC | Area under ROC | ≥0.90 |
| Avg Latency | End-to-end per frame | ≤200ms |
| Throughput | Frames/second | ≥5 FPS |

### 9.2 Experimental Setup

- **Training Hardware:** NVIDIA RTX 3050 4GB, CUDA 12.7
- **Training Dataset:** Celeb-DF v2 (train split, ~13,000 face crops)
- **Validation Dataset:** Celeb-DF v2 (val split, ~2,500 face crops)
- **Test Dataset:** Celeb-DF v2 (official test split, ~2,000 face crops)
- **Backend Inference:** RTX 3050 with FP16 AMP
- **Network:** Local WiFi (simulated real conditions)

### 9.3 Baselines for Comparison

| Method | AUC on Celeb-DF v2 |
|---|---|
| XceptionNet (Rossler et al., 2019) | 65.3% |
| MesoNet (Afchar et al., 2018) | 27.2% |
| EfficientNet-B4 (Ours, fine-tuned) | *Expected: 90-93%* |
| Multi-Task (FaceForensics++) | 77.6% |
| Li et al. (Face X-Ray) | 79.5% |

---

## 10. Novelty Statement

> "DeepGuard is the first system to implement continuous passive deepfake detection during mobile social media consumption, integrating Android MediaProjection screen capture, MTCNN face detection, EfficientNet-B4 classification, and real-time floating overlay alerts into a unified edge-assisted inference pipeline. Unlike existing systems that require manual video uploads, DeepGuard operates transparently in the background, providing actionable deepfake warnings to users as they browse, without any modification to their natural browsing behavior."

---

## 11. Future Scope

1. **On-Device Inference** — TFLite/ONNX quantized model for fully offline detection
2. **Temporal Analysis** — Multi-frame LSTM analysis for video-level consistency
3. **Audio-Visual Fusion** — Lip-sync mismatch detection using audio stream
4. **Diffusion Model Detection** — Extend to detect Stable Diffusion / DALL-E generated images
5. **Federated Learning** — Distributed model training across user devices preserving privacy
6. **Browser Extension** — Extend detection to desktop browsers
7. **Cross-Platform** — iOS support via Swift implementation
8. **Multi-Language NLP** — Detect manipulated news text alongside video
