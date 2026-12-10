# TrueFrame-X — Real-Time Deepfake & AI-Generated Video Detection

Final-year capstone project, Department of Computer Engineering, SVKM's NMIMS MPSTME Shirpur (2026–27).  
**Team:** Yash Taneja, Pravesh Jain, Harshit Jain · **Guide:** Dr. Naziya Hussain

TrueFrame-X is an end-to-end forensic detection system for short-form mobile video (Instagram Reels, YouTube Shorts). An Android app monitors screen playback (`MediaProjection`) or scans selected photos/videos, streams frames to a FastAPI GPU backend running two independent detection branches, aggregates frame evidence into a calibrated per-reel verdict (`REAL`, `UNCERTAIN`, `DEEPFAKE`), and supports a closed-loop user feedback workflow.

## Architecture

- **Face-Deepfake Branch:** MTCNN face detection + IoU person tracking + quality gate (blur/size/confidence) scored by **OpenCLIP ViT-L/14** with fine-tuned LayerNorms and last-2-blocks (`face_clip_ft_l14_v6.2.pt`) + horizontal-flip TTA and piecewise calibration.
- **Whole-Frame AI-Video Branch:** Frozen **CLIP ViT-B/16** + logistic probe (`ai_frame_probe_v2_kahani.joblib`) detecting full-frame synthetic video (Sora, Veo, Kling, AI-drama Shorts), guarded by an authentic-face veto and still-photo rule.
- **Ancillary Forensics & Explainability:** 2D-FFT frequency analysis, spatial skin/seam checks, and Grad-CAM heatmap overlays (via EfficientNet-B4).
- **Web Dashboard & Feedback Loop:** React + Vite dashboard served at `/dashboard/` backed by SQLite (WAL) audit logs and `POST /api/v1/feedback` media capture for iterative retraining.

## Repository Layout

```
android_app/      Flutter + Kotlin app (MediaProjection monitor, photo/video scan, overlay alerts, feedback)
backend/          FastAPI server, detection pipeline, training, calibration & evaluation scripts
  ├─ api/routes/    REST endpoints (/api/v1/detect, /analyze/video, /history, /feedback, /metrics)
  ├─ detection/     Pipeline, CLIP face & AI-video detectors, face tracking, scroll consensus, Grad-CAM
  ├─ training/      Multi-source training, phone-channel augmentation, calibration & reel-level eval
  ├─ evaluation/    Benchmark evaluation scripts
  └─ tests/         Pytest suite
dashboard/        React + Vite analytics & feedback dashboard (served by backend at /dashboard/)
docs/             Engineering handoffs, final review guide, LaTeX papers & report generation tools
research/         Methodology, literature review, experiment scripts & JSON benchmark logs
```

## Quick Start

Requirements: Windows (or Linux/Docker), Python 3.12+ with CUDA GPU recommended, Node 20 (dashboard), Flutter (Android app).

| Component | Command |
|---|---|
| Backend setup (first time) | `setup.bat` (creates `backend\venv` and installs `backend\requirements.txt`) |
| Backend (local network) | `start_backend.bat` → `http://localhost:8000` (API docs at `/docs`) |
| Backend + public tunnel | `start_public.bat` (FastAPI + ngrok tunnel) |
| Dashboard (dev) | `cd dashboard && npm install && npm run dev` (built bundle served at `/dashboard/`) |
| Android APK | `build_apk.bat` or `cd android_app && flutter build apk --release` (see [BUILD_APK_MANUALLY.md](BUILD_APK_MANUALLY.md)) |
| Backend tests | `cd backend && venv\Scripts\python.exe -I -m pytest tests -q -p no:cacheprovider` |
| Docker (optional) | `docker-compose up --build` |

Copy `.env.example` to `backend/.env` and set your own `API_KEY`; the Android app and dashboard send it via `X-API-Key`. Never commit `backend/.env`.

## Models (Not Tracked in Git)

Trained checkpoints and datasets are excluded from Git due to size (see `.gitignore`). Live configuration in `backend/config.py`:
- Face deepfake model: `backend/models/face_clip_ft_l14_v6.2.pt` (earlier benchmark checkpoint: `face_clip_ft_l14_v6.pt`)
- Whole-frame AI-video probe: `backend/models/ai_frame_probe_v2_kahani.joblib`
- Grad-CAM / fallback CNN: `backend/models/deepfake_efficientnet_b4_reels.pth`

Base CLIP weights are downloaded automatically from Hugging Face on first run. To retrain or evaluate, see [docs/HANDOFF.md](docs/HANDOFF.md) and [docs/HANDOFF_V2.md](docs/HANDOFF_V2.md).

## Measured Results

All numbers are measured on held-out, identity-/generator-disjoint test splits (documented in `docs/HANDOFF_V2.md`, `docs/Final_Review_Preparation_Guide.md`, and `research/face_eval/`):

- **Multi-Source Held-Out Benchmark (`v6`, 5,263 videos):** **0.983 Video AUC**, **94.8% accuracy**, **94.9% fakes caught**, **0.0% false alarms** on SocialDF authentic reels (Celeb-DF v2 AUC 0.989, DFDC AUC 0.981, DFD AUC 0.971, FF++ AUC 0.907).
- **Compressed Phone-Like Reels (`v6.1` / `v6.2`, reel-level):** **~81.3% balanced accuracy** (80% fakes caught / 82% real kept) after simulated phone-channel training and temporal reel consensus voting.
- **Whole-Frame AI-Video Probe (`v2`):** **0.9959 clean / 0.9950 re-encoded test AUC**, catching **88–96%** of unseen Sora 2 / Veo 3.1 clips and **100%** of held-out AI-drama Shorts at ~2.5% false alarms on unseen real content classes.
