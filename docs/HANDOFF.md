# TrueFrame-X — Handoff for the next engineer / AI model

> **Update 2026-10-24 (read with the sections below; paths in this file are relative to the project root).**
> - Folder layout reorganised: this file, `remaining.md` and `PROJECT_STATUS.md` now live in `docs/`; reports, papers,
>   slides and plans in `docs/{reports,papers,presentations,plans}/`; report-generation scripts and their images in
>   `docs/report_tools/` (run from there). Root `README.md` describes the layout; `package_project.ps1` builds the zip.
> - Public server: backend is reachable at `https://customer-niece-catty.ngrok-free.dev` via `start_public.bat`
>   (ngrok in `D:\Tools\ngrok`). All `/api/v1/*` routes need the `X-API-Key` header (key in `backend/.env`); the app
>   gets it at build time (`--dart-define=TFX_API_KEY`, done by `build_apk.bat`). App default URL = that address.
> - Dashboard rebuilt (React, `dashboard/`), served by the backend at `/dashboard/`; asks for the address + key.
> - C: drive: `.android`, `.gradle`, Android SDK and Pub cache were moved to `D:\DevCache\` with junctions at the old paths.
> - Face-model plan §11A: Phase 0 harness `backend/training/eval_face_suite.py`, end-to-end `eval_video_e2e.py`,
>   flip-TTA / aggregation / per-person tracking flags in `config.py` (all off by default), new training sources
>   `reels`, `kin`, `own` in `training/face_data.py`, `--reel-aug` / `--init` in `train_face_ft.py`. Results and the
> - Face-model plan §11A / v6 (2026-10-29): trained `face_clip_ft_l14_v6.pt` over 8 sources (FF++, DFDC, FakeAVCeleb,
>   Celeb-DF v2, Google/Jigsaw DFD, Kinetics-700 hard negatives, SocialDF authentic Reels, and 94 user-labeled reels)
>   for 6 epochs (210,923 crops, 28,000 samples/epoch) with `--reel-aug`. Held-out test on 5,263 videos: 0.983 (98.3%) AUC,
>   94.8% accuracy, 94.9% fakes caught, 0.0% false alarms on SocialDF Reels, 98.9% AUC and only 5.4% FA on Celeb-DF v2.
>   Enabled `FACE_TTA = True` and calibrated operating threshold `FACE_CLIP_THR = 0.65` to eliminate false alarms on unseen celebrities.
>   Updated `pipeline.py` authentic face protection to prevent background whole-frame probe false alarms on real videos.
>   Logged in `docs/remaining.md`. Backup of v5 saved at `backend/models/backup/face_clip_ft_l14_v5.pt`.

_Last updated: 2026-10-29. This file is the **entry point**. It supersedes `PROJECT_STATUS.md`
(kept as history; its §4 model table and §6 config are outdated). `remaining.md` is the running task log with the
detailed measurements behind each item below._

Everything marked **measured** was produced by running code in this repo; the script/log is named so you can re-run it.
Anything marked **UNVERIFIED** has no script or log behind it.

---

## 0. Read this first (60-second state)

- **What it is:** Android app (Flutter) + FastAPI backend that flags synthetic media in Reels/Shorts: a
  **face-deepfake** detector and an independent **AI-generated-video** detector, live screen monitoring, photo scan,
  video scan, history, and (new) a user feedback loop.
- **Demo-ready:** yes, backend + models load offline, tests pass (`pytest backend/tests` → 15 passed), release APK
  `release/TrueFrame-X_v1.2_Release.apk` built 2026-10-23 12:16. **Never installed on a phone since the latest changes.**
- **Pending on the owner side:** restart the backend (`start_backend.bat`) to load today's changes; install the v1.2
  APK; phone test of every screen in light and dark mode.
- **Biggest documentation risk:** the submitted interim report contains claims no code/log supports (see §10.2).
  The final report must use the measured numbers in §5, not the interim ones.
- **Next technical work:** the face-deepfake accuracy improvement plan, §11A (phased, with acceptance rules).
- **Owner:** uses they/them. Wants honest numbers, fast. Published paper's headline is face-deepfake detection, so the
  face branch must stay. **Ask before stopping the owner's running backend.**

---

## 1. Project, team, deliverables

- Team: Yash Taneja, Pravesh Jain, Harshit Jain. Guide: Dr. Naziya Hussain. Academic year 2026-27.
- Submitted so far: topic approval form, literature review (`Literature Review Paper_final.pdf`), implementation paper
  (`Implementation Paper_final.pdf`), interim report (`TrueFrame_X_Capstone_Interim_Report.docx/.pdf`), Review-2 deck.
- Owner-written target spec: `COMPLETE PROJECT IMPLEMENTATION PLAN.docx` (two independent detectors, temporal
  aggregation, 4 result states, settings toggles, own Reel viewer, experiments 1–10).
- Still to deliver: **final report + final presentation + demo + code/APK package** (see §9).

---

## 2. Environment and how to run

| Item | Value |
|---|---|
| Machine | Windows 11, 16 GB RAM, RTX 4060 Laptop **4 GB VRAM** |
| Disks | `C:` ~95% full (19 GB free) — keep temp/caches on `D:` |
| Python (backend) | `backend\venv\Scripts\python.exe` (Python 3.14, torch 2.x + CUDA 12.6, open_clip, facenet-pytorch, imageio-ffmpeg) |
| Python (lip-sync study only) | `D:\tmp_tf\av_venv` (Python 3.12 + mediapipe 1.1.1) — separate so the backend env is untouched |
| ffmpeg | bundled: `backend/venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe` (no system ffmpeg) |
| Flutter | on PATH; `flutter analyze` clean |
| Git | **the project is not a git repository** — consider `git init` + a first commit before more changes |

**Run the backend:** `start_backend.bat` (sets PYTHONPATH; serves `0.0.0.0:8000`; Swagger at `/docs`).
Manual: `cd backend && set PYTHONPATH=. && venv\Scripts\python.exe main.py`.
Health: `curl http://<laptop-ip>:8000/health` → `{"status":"healthy","model_loaded":true,"device":"cuda"}`.
CLIP base weights are cached in both `C:\Users\ASUS\.cache\huggingface` and `datasets/_hf_cache` → works offline.

**App ↔ backend:** default server URL in the app is `http://10.253.164.56:8000` = the laptop's Wi-Fi IP on the home
network. On another network run `ipconfig` and set the IP in app Settings → Server. Phone and laptop on the same Wi-Fi.

**Tests:** `cd backend && venv\Scripts\python.exe -I -m pytest tests -q -p no:cacheprovider` → **15 passed**
(`test_parity.py`, `test_scroll_detector.py`, `test_feedback.py`).
**App:** `cd android_app && flutter analyze && flutter build apk --release` → copy
`build/app/outputs/flutter-apk/app-release.apk` to `release/`. `build_apk.bat` does the same interactively.

**Gotchas (cost time before):**
- `python -I` ignores `PYTHONPATH`/`PYTHONIOENCODING` and drops the script dir → `main.py` fails with
  `No module named 'config'`. Use `-I` for scripts that insert `backend` into `sys.path` themselves; not for `main.py`.
  With `-I`, printing emoji filenames crashes on cp1252 → call `sys.stdout.reconfigure(encoding="utf-8")`.
- Never run training + backend together on the 4 GB GPU (backend alone uses ~3 GB). For quick measurements while the
  backend runs, force CPU: `torch.cuda.is_available = lambda: False` before imports.
- Running several heavy jobs at once with 16 GB RAM made pytest crash with a Windows access violation — re-run alone.
- Export `TMP=D:/tmp_tf TEMP=D:/tmp_tf HF_HOME="D:/Capstone Project/datasets/_hf_cache"` for long jobs.
- Git Bash: `/d/...` paths in shell, `D:/...` inside Python strings. Heredocs mangle `\t` in Windows paths — write
  paths with forward slashes.

---

## 3. Architecture (as it runs now)

```
Android app (Flutter)                                   FastAPI backend (backend/)
 ├─ Monitor: MediaProjection screenshots (JPEG q92, 1/s) ─► POST /api/v1/detect          → pipeline.analyze_frame
 ├─ Scan › Photo (gallery/camera, still_photo=true) ─────► POST /api/v1/detect          → pipeline.analyze_frame
 ├─ Scan › Video (mp4 upload) ───────────────────────────► POST /api/v1/analyze/video   → video_analyzer.analyze_video
 ├─ "Was this right?" card ──────────────────────────────► POST /api/v1/feedback        → feedback table + saved media
 └─ History / Settings / overlay / notifications          GET /api/v1/history, /api/v1/feedback/stats, /health

pipeline.analyze_frame (per frame)
  1. whole-frame AI probe   detection/ai_frame_detector.py  CLIP ViT-B/16 (frozen) + logistic regression
  2. MTCNN faces + quality gate (blur, size)  detection/face_detector.py, quality_gate.py
  3. face score             detection/face_clip_detector.py CLIP ViT-L/14, LayerNorms fine-tuned + linear head
                            (EfficientNet-B4 still loaded for Grad-CAM / fallback)
  4. decision: REAL / UNCERTAIN / DEEPFAKE + fake_type FACE_DEEPFAKE | AI_GENERATED | BOTH
     still_photo=true → an AI-only hit becomes UNCERTAIN "possibly AI-generated"
  5. reel/scroll state machine (scroll_detector.py) → finalized reel verdict + notification
video_analyzer: samples ≤16/40/64 frames (fast/balanced/accurate), per-detector median vs threshold and
  ≥50% flagged frames → AUTHENTIC | FACE_DEEPFAKE | AI_GENERATED | INSUFFICIENT
```

Key files: `backend/config.py` (all thresholds/flags), `backend/main.py` (routers), `backend/api/routes/*.py`,
`backend/detection/*.py`, `backend/training/*.py`, `android_app/lib/{screens,widgets,services,theme}/`.

---

## 4. Live models and configuration

| Role | File (`backend/models/`) | Config | Notes |
|---|---|---|---|
| Face deepfake (live) | `face_clip_ft_l14_v6.pt` (447 KB: LN + head; 8-source dataset) | `FACE_MODEL="clip_ft"`, `FACE_CLIP_CKPT="face_clip_ft_l14_v6.pt"`, `FACE_CLIP_THR=0.65`, `FACE_TTA=True` | 5,263 test vids: 0.983 AUC, 94.9% fakes caught, Celeb-DF v2 0.989 AUC, 0% FA on real Reels |
| AI-generated video (live) | `ai_frame_probe_v2_kahani.joblib` | `DEFAULT_PROBE` in `ai_frame_detector.py`, `AI_FRAME_THRESHOLD=0.80`, `AI_VIDEO_THRESHOLD=0.80` | v2 = v1 + Pakistani AI-drama Shorts |
| Grad-CAM / fallback | `deepfake_efficientnet_b4_reels.pth` | `MODEL_PATH` | FF++/DFDC fine-tune of the paper model |
| Paper model | `deepfake_efficientnet_b4.pth` | – | Celeb-DF v2, 96.72% val acc in-domain only |
| Legacy | `generated_branch_v1.joblib` | used only if `FUSION_MODE="legacy"` | loads at startup, not in the live score |

Retired: `face_clip_ft.pt` (B/16), `face_clip_ft_l14_ff32.pt` (denser frames, tie → not adopted), `face_clip_probe.joblib`,
`ai_frame_probe_v1.joblib` (backup in `models/backup/`), `ai_frame_probe_v1_people_only.joblib` (flagged food/objects).
**Never use:** `ai_frame_probe_v0_shortcut.joblib` (shortcut, flagged 57% of real Reels), `deepfake_efficientnet_b4_v1_1.pth` (damaged BN).
`deepfake_efficientnet_b4_v1_frozen.pth` = byte copy of the paper model.

Other config: `DETECTION_THRESHOLD=0.80` (shared frame scale; face raw threshold is mapped onto it, so below the
threshold the displayed face % equals the raw probability), `DETECTION_THRESHOLD_LOW=0.50`, `FUSION_MODE="cnn_only"`,
`FACE_CROP_MODE="train_match"`, `MIN_BLUR_LAPLACIAN=25`, `MIN_VALID_FRAMES=8`, `MIN_FLAGGED_FRAME_FRACTION=0.5`,
`MAX_VIDEO_MB=200`, `FEEDBACK_DIR=backend/data/feedback`, `FEEDBACK_SAVE_CORRECT=False`.
Video sensitivity low/medium/high shifts thresholds +0.10 / 0 / −0.10.

---

## 5. Results (all measured; use these in the final report)

### 5.1 Face-deepfake model (CLIP ViT-L/14, LayerNorm-tuned)
Identity-clean held-out TEST, video level (`training/train_face_ft.py`, `calibrate_face_ft.py`, log `datasets/_logs/face_ft_l14.log`):

| Test set | AUC | at old thr 0.602: real flagged / fakes caught (bal. acc) |
|---|---|---|
| FF++ c23 (115 real / 231 fake videos) | **0.904** | 0.9% / 60% (79.7%) |
| DFDC | **0.954** | 0% / 77.5% (88.8%) |
| SocialDF Instagram (zero-shot) | 0.619 | – |

End-to-end through `/analyze/video` on 41 held-out FF++ videos at thr 0.602: accuracy 75.6%, 0% real flagged, 47% fakes
caught (B/16 63.4%, EfficientNet 65.9%).
Comparison (same held-out FF++ test): EfficientNet-B4 paper model AUC 0.634 (SocialDF 0.390); CLIP B/16 linear probe
0.822; CLIP B/16 LN-tuned 0.882. Ensembles (B/16+L/14+L/14-ff32) = no gain for 3× cost (`training/eval_face_ensemble.py`).

### 5.2 Face threshold 0.80 (live since 2026-10-23)
Why: real phone/Reel videos showed 65–85% face scores. Measured (`D:/tmp_tf/face_real_dist.py`, per-video median of
4 crops, 60 videos per real group, 80 FF++ fakes, 60 SocialDF fakes, CPU):

| raw thr | real Reels (SocialDF real, 2 unseen accounts) flagged | FF++ real | FF++ fakes caught | SocialDF fakes |
|---|---|---|---|---|
| 0.602 | 10.0% / 13.3% | 3.3% | 55.0% | 13.3% |
| 0.70 | 5.0% / 6.7% | 1.7% | 48.8% | 11.7% |
| **0.80 (live)** | **1.7% / 5.0%** | **0%** | **41.2%** | 3.3% |

Cause: domain gap (model is unsure, raw ≈0.45–0.65, on real Reel faces) + the old display rescale stretched raw 0.602 to
80%. AUCs are threshold-free and unchanged. **TODO:** re-measure the 0.80 operating point on the full identity-clean
FF++/DFDC test sets with `calibrate_face_ft.py` so the report has one consistent table.

### 5.3 AI-generated-video probe v2 (`ai_frame_probe_v2_kahani.joblib`)
Generator-disjoint and content-class-disjoint splits; log `datasets/_logs/train_v2_kahani.log`, manifest `datasets/ai_manifest_v2.csv`.
- Val clip AUC 0.9976; **TEST clip AUC 0.9959 (clean) / 0.9950 (re-encoded)**; balanced accuracy 97.5% / 96.8% at val thr 0.628.
- At deployed 0.80 (clip median): unseen generators **Sora2 88%, Veo3.1 95.5%, Veo3.1-fast 96%** caught;
  real false alarms: Kinetics-700 **unseen content classes 2.5%**, FF++ real 0%, UCF101 0%, SocialDF real (unseen account) 0%.
- Pakistani AI-drama Shorts: 7/7 held-out caught (v1 caught 0/7); `AI.mp4` caught; `MicrosoftTeams-video.mp4` **missed** (0.18).
- Own 33 clips end-to-end (`D:/tmp_tf/own_clips_eval.py`, balanced): 32 AI_GENERATED, Teams AUTHENTIC, **0 face false alarms**
  (most Kahani clips were in training → this mainly checks the face branch).

### 5.4 Robustness / feasibility studies (2026-10-23)
- **JPEG compression does not cause false alarms** (`D:/tmp_tf/jpeg_drift.py`, 60 real + 60 AI test frames, single frame):
  real flagged 1.7% at original, q95/75/50/30, WhatsApp-like 360px q60, double JPEG; AI caught 92–100%.
- **Lip-sync feasibility** (`D:/tmp_tf/av_sync_feas.py`, rows `D:/tmp_tf/av_sync_feas.csv`): SocialDF voice-over fakes are
  slightly less synced (zero-lag corr AUC 0.67 inverted) and move the mouth faster (1.79 vs 1.27 cycles/s, AUC 0.62);
  5-fold CV logistic AUC **0.69 ± 0.01** (n=152). AI-drama clips are *more* synced than real (0.26 vs 0.07). → weak; not built.
- SocialDF zero-shot, older face models: AUC 0.390 (Celeb-DF) / 0.445 (reels fine-tune), i.e. at chance — SocialDF "fakes"
  are mostly AI voice-overs on real faces.

### 5.5 Latency
Per frame on GPU in today's log: ~130–220 ms with faces (first request after start ~4–5 s warm-up). Video "balanced"
(40 frames): several seconds, not formally re-measured. Old median 313 ms / p95 581 ms predates the current models.
There is **no TFLite/ONNX model**; inference is server-side.

---

## 6. Changes made 2026-10-22/23 (changelog)

1. AI probe v2 with Kahani AI-drama Shorts (backend loads v2; revert = point `DEFAULT_PROBE` to v1).
2. Face model upgraded EfficientNet → CLIP B/16 → **CLIP L/14** LN-tuned; then **face threshold 0.80** (`FACE_CLIP_THR`).
3. `fake_type` (FACE_DEEPFAKE / AI_GENERATED / BOTH) returned and shown everywhere in the app. `BOTH` is a heuristic, unvalidated.
4. App redesign: Material 3 light/dark, 5 tabs (Home, Monitor, Scan, History, Settings), theme tokens (`context.ac`).
5. In-app theme toggle (Settings → Appearance), overlay alert themed (theme sent via `shareData` because the overlay runs in
   its own engine), Settings → About names the live models.
6. **Photo rule:** Scan tab sends `still_photo` for gallery/camera photos; an AI-only hit on a photo is reported UNCERTAIN
   ("possibly AI-generated"), a face hit counts only if the face passed the quality gate (`pipeline.py`, `PHOTO_AI_NOTE`).
   Trigger: a real class photo was flagged fake.
7. **User feedback loop:** `widgets/feedback_bar.dart` on photo/video results and the details sheet; backend
   `api/routes/feedback.py`, table `feedback_records`, media of wrong verdicts saved under `backend/data/feedback/`,
   `training/export_feedback.py` → `datasets/feedback_manifest.csv` / `feedback_photos.csv` for retraining; `tests/test_feedback.py`.
8. Release APK v1.2 rebuilt (3×, last 12:16) → `release/TrueFrame-X_v1.2_Release.apk`.

---

## 7. What is working well (keep)

- AI-generated-video detection: near-perfect AUC on unseen generators, low false alarms on diverse real content,
  robust to re-encoding and JPEG compression; fixed the AI-drama blind spot.
- Face model generalises far better than the paper model (FF++ AUC 0.63 → 0.90, DFDC 0.95) with identity-clean evaluation.
- Honest decision logic: 4 states, INSUFFICIENT when evidence is thin, no fake % on AUTHENTIC, detectors independently switchable.
- Evaluation hygiene: generator-, content-class-, identity- and account-disjoint splits; embedding caches make retraining minutes.
- App: themed UI, overlay alerts, notifications, history, video analyzer, feedback loop; offline-capable backend.

---

## 8. What needs fixing (priority order)

1. **Phone test of APK v1.2** (owner): all screens + overlay in light/dark, Monitor on Reels/Shorts, photo + video scan,
   feedback card (check files appear in `backend/data/feedback/`). Restart the backend first.
2. **Misleading UI/XAI left in code:**
   - Scanner "Preset" demo cards show hard-coded results (`scanner_screen.dart`, `_presets`, `ScanSourceMode.demoPresets`) →
     label "Simulated" or remove.
   - Grad-CAM fallback draws a fixed overlay when the real hook fails (`pipeline.py` ~"Fallback heatmap overlay") → hide instead.
   - `demoMode` simulation feed must stay OFF.
   - `main.dart` ErrorWidget still uses fixed dark colours (cosmetic).
3. **Face-model operating point** re-measured at 0.80 on the full test sets (§5.2 TODO), then the accuracy
   improvement plan in **§11A**.
4. **Real Urdu/Pakistani drama + vlog Shorts** as real class (`Video/Real_Videos/`, none yet) → measure AI-probe false alarms
   on live-action drama/animation, the main risk of probe v2.
5. **Teams-style misses** (photoreal image-to-video celebrity clips): collect i2v positives (Veo/Kling i2v), add the 2
   excluded drama clips (`Dulhan funny shaadi prank`, `Friendship ho tu asi` — very likely AI by visual check), retrain v3.
6. **Photos** have no validated verdict (probe trained on video frames only). Collect real camera photos + AI images
   (feedback loop helps) → photo-aware probe.
7. `sdf_learnable.py` (leave-one-account-out on SocialDF) never run — answers whether SocialDF fakes are learnable at all.
8. Housekeeping: `git init`; `D:\tmp_tf` scratch can be deleted (scripts are copied to `research/experiments_2026-10-23/`; only the lip-sync venv
   `av_venv` and `mp/face_landmarker.task` live there, re-creatable via pip + the MediaPipe model URL); `app` version in `pubspec.yaml`
   is still `1.0.0+1` while Settings says v1.2; free `C:`.

---

## 9. Final deliverables checklist

- [ ] Final report (see §10) — corrected claims, measured results, limitations, future scope.
- [ ] Final presentation (Review-2 deck `TrueFrame_X_Review_2_Presentation.pptx` / `build_review2_ppt.py` as a base).
- [ ] Demo script: AI-video demo with `Video/AI.mp4` or any AI-drama Short (all caught); face demo with a pre-tested
      FF++/DFDC fake (only ~41–78% caught → test beforehand); avoid the Teams clip and SocialDF voice-over fakes.
- [ ] Code package: README with setup/run steps, models table (§4), APK in `release/`.
- [ ] Experiments 1–10 from the implementation plan: 1, 3/5 (partly), 4, 7, 8 have real numbers; others run or mark not done.

---

## 10. Documentation: how to produce the updated report

### 10.1 How the interim report is generated
- Builder: `python build_full_interim_report.py` (repo root, needs `python-docx`; any Python with it, e.g. the backend venv).
  It assembles `report_sections_frontmatter.py`, `report_sections_ch1_ch2.py`, `report_sections_ch3_ch4.py`,
  `report_sections_ch5_ch6_refs.py` with helpers from `report_builder_helpers.py`, A4, Times New Roman 12.
- **It overwrites `TrueFrame_X_Capstone_Interim_Report.docx` (the submitted file).** Before regenerating, copy the
  submitted .docx/.pdf to an `archive/` folder or change `output_filename` (e.g. `TrueFrame_X_Final_Report.docx`).
- PDF + page check: `fast_check_pages.ps1` / `check_pages.ps1` open the .docx in Word via COM, print chapter start pages and
  export the PDF (update the hard-coded paths if the file name changes).
- Figures: `report_figures/*.png`. `generate_figures.py` creates only fig1 (architecture), fig2 (flowchart) and fig9
  (Grad-CAM panel — **its heatmap is synthetic, `np.random`**). fig3–fig8 (training accuracy/loss, confusion matrix,
  ROC/PR, branch ablation, latency) have **no generating script in the repo → UNVERIFIED; regenerate from real data or drop**.
  Gantt charts: `generate_gantt_r2.py`.
- Content sources for chapters: this file (§5 results, §7 strengths, §8 limits, §11 future scope), `remaining.md`
  (per-item details), training logs in `datasets/_logs/`.

### 10.2 Claims in the interim report that must be corrected (no code/log supports them)
| Claim (file) | Reality |
|---|---|
| Input 380×380, spectral 128×128 (`report_sections_ch3_ch4.py` l.43/133/145/255/418) | face input is 224×224; no spectral CNN |
| 20 epochs, peak 96.72% at epoch 18, val loss 0.124 (ch3_ch4 l.463) | checkpoint: epoch 5, val loss 0.0479; 96.72% is in-domain Celeb-DF only |
| Trained 4-block spectral CNN; Mel-spectrogram audio branch AUC 91.7% (ch3_ch4 l.516) | no code/weights; FFT is a hand-written heuristic; no audio path (lip-sync study: AUC 0.69) |
| Fusion w_S=0.65, w_F=0.35, θ=0.58 | code uses `FUSION_MODE="cnn_only"` + separate AI probe, thresholds 0.80 |
| TFLite INT8 21.3 MB / 38.4 ms / 3.78× (ch1_ch2 l.138, ch3_ch4 l.644/666, ch5_ch6 l.67) | no TFLite/ONNX model exists; server inference |
| UI-anchor IoU 0.942, "87.4% fewer false alarms" (ch3_ch4 l.605/610) | no script/log produces these |
| Branch ablation table, latency figure (fig7, fig8) | no script; UNVERIFIED |
| Table 4.1 "Celeb-DF 5,639 videos" | that is the fake count (590 + 300 real) |
| Testbed "Samsung Galaxy A54" profiling | no profiling log in repo — verify with the team |
| Headline 96.72% / AUC 96.8% presented as general accuracy (ch1_ch2 l.124/365, ch5_ch6 l.44/130) | keep only as "in-domain Celeb-DF"; add cross-dataset 0.634 and the CLIP results |

### 10.3 What the final report should say instead
- Ch3 Methodology: two independent detectors (§3); CLIP L/14 LN-tuning (GenD-style, arXiv 2508.06248); AI probe on
  frozen CLIP B/16 with generator/content-disjoint splits; video aggregation and 4 states; photo rule; feedback loop.
- Ch4 Results: tables §5.1–5.3; robustness §5.4; the 0.602 → 0.80 threshold trade-off; own-clip test; the story
  "96.7% in-domain → 0.63 cross-dataset → 0.90/0.95 with CLIP" (strong viva point).
- Ch5 Limitations: SocialDF voice-over fakes (AUC 0.62), face model catches 41–78% of fakes at low false-alarm rate,
  Teams-style i2v misses, photos unvalidated, no Urdu real-drama test set, server-side only, `BOTH` heuristic.
- Ch6 Future scope: §11.
- Cite dataset sources/licences (FF++, DFDC, Celeb-DF v2, Kinetics-700, UCF101, Gen_videos `aslhlf/Gen_videos`,
  SocialDF arXiv 2506.05538 — links only, Instagram ToS: private research, no redistribution).

---

## 11. Improvement points and future scope

Near-term improvements:
- Retrain AI probe v3 with feedback data + i2v celebrity clips + real Urdu dramas; re-check false alarms per content class.
- Face model: more distinct identities (Celeb-DF v2, DeepFakeDetection) with identity-clean splits; hard negatives from
  real Reels (hold one account out).
- Photo-aware probe (real camera photos + AI images such as Midjourney/SDXL/Flux).
- Experiments report 1–10; one consistent evaluation script that prints every report table.

Future scope (report chapter 6):
1. Audio-visual lip-sync model (SyncNet-style) + voice-clone detector for voice-over fakes.
2. On-device inference (ONNX/TFLite, INT8) so the app works without the laptop.
3. Continuous retraining from the user feedback loop (review queue → `export_feedback.py` → retrain).
4. Keeping up with new generators (Sora/Veo/Kling successors); "unknown generator" flag.
5. Content credentials / watermarks (C2PA, SynthID) as a first check.
6. Real XAI for both detectors (per-frame heatmaps, timeline of flagged frames).
7. AccessibilityService scroll hint (`scroll_hint` field exists, app never sends it); own Reel viewer with page callbacks.
8. Multilingual / regional test sets (Urdu, Hindi).

---

## 11A. Face-deepfake accuracy improvement plan

**Starting point (live model, CLIP ViT-L/14 LN-tuned, thr 0.80):** held-out video AUC FF++ 0.904 / DFDC 0.954 /
SocialDF 0.619; at thr 0.80 FF++ fakes caught ~41%, real Reels flagged 1.7–5%. Main weaknesses: (a) unsure on real
phone/Reel faces (raw 0.45–0.65 → needed the high threshold), (b) misses many FF++ fakes at a low false-alarm rate,
(c) blind to voice-over fakes (no visual artefact).
**Realistic targets** (benchmarks, held-out, video level): FF++ AUC ≥ 0.93, DFDC ≥ 0.96, fakes caught ≥ 60% at
≤ 3% real-Reel false alarms. ≥ 90% accuracy on arbitrary Reels is **not** a realistic visual-only target — say so.

### Rules for every experiment (do not skip)
- Splits stay identity/video/account-disjoint (`training/face_data.py`); model selection and threshold on VAL only; TEST read once.
- Always report: per-source TEST video AUC, balanced accuracy and fakes caught at the chosen threshold, **real-Reel
  false-alarm rate** (SocialDF real, one account held out), and end-to-end `/analyze/video` accuracy on the 41 FF++ videos.
- **Adopt a new model only if** TEST AUC improves on FF++ *and* DFDC, real-Reel false alarms at the chosen threshold are
  ≤ today's (1.7–5%), and end-to-end accuracy improves. Otherwise keep `face_clip_ft_l14.pt`. Log each run in `remaining.md`.
- GPU: stop the backend first (4 GB VRAM). L/14 training: fp16 + gradient checkpointing (already in `train_face_ft.py`).

### Phase 0 — one evaluation harness (≈1–2 h, no training)
Write `training/eval_face_suite.py`: takes `--ckpt` (+ `--thr`), prints every number above in one table (reuse
`calibrate_face_ft.py` / `D:/tmp_tf/face_real_dist.py` logic). Re-measure the current model at 0.80 on the **full**
identity-clean test sets so the baseline is consistent. Every later phase is judged with this script.

### Phase 1 — inference-side wins (≈half a day, no retraining)
1. **Test-time augmentation:** average the face score of the crop and its horizontal flip (cheap, usually +0.5–1 AUC pt).
2. **Per-identity tracking in videos:** today the video score is the median of each frame's *primary* face. Track faces
   (IoU across frames), score each track separately, flag if any track with ≥ 8 good frames is above threshold →
   fewer misses on multi-person clips, fewer false alarms from one bad frame.
3. **Robust aggregation:** trimmed mean / top-30% mean instead of the median; compare on VAL.
4. **Quality weighting:** weight frames by quality score (blur, face size) instead of a hard gate.
Files: `detection/video_analyzer.py`, `detection/pipeline.py`, `detection/face_clip_detector.py` (`predict`).

### Phase 2 — data (biggest expected gain, ≈1–3 days)
1. **Hard negatives from the real domain** (fixes the 65–85% problem at its source): add real Reel / phone faces to
   training as REAL — SocialDF real `alphamotivation0` in train, keep `officialblazequotes` held out; the team's own phone
   videos; "real" items from the feedback loop (`backend/data/feedback/real/`). New source key `reels` in `face_data.collect()`.
2. **More identities, not more frames** (denser FF++ frames gave a tie): Celeb-DF v2 (not on disk; split by celebrity id),
   FF++ DeepFakeDetection + FaceShifter subsets, the remaining DFDC data (only 560 of 1,298 npz used).
3. **Modern face-swaps:** generate fakes with current tools (FaceFusion / InsightFace inswapper / DeepFaceLive) **only from
   consenting team members' faces**, re-encoded like Reels → matches what the app actually meets in 2026.
4. **Reel-style augmentation in training:** H.264 re-encode at Reel bitrates, resize to 720p, beauty/sharpen filters,
   text/sticker overlays, letterboxing (the AI probe gained robustness from the same trick).
Command pattern (after adding sources):
`python -I training/train_face_ft.py --clip ViT-L-14 --sources ff dfdc fav reels cdf --epochs 8 --samples 32000 --out models/face_clip_ft_l14_v2.pt`
then `python -I training/calibrate_face_ft.py` (set `FACE_CLIP_CKPT` to the new file first) and Phase 0 harness.

### Phase 3 — model capacity (≈1–2 days, only after Phase 2)
1. **LoRA (rank 8–16) on the last 4–6 attention blocks + LayerNorms** of L/14 (GenD tunes LN only; a little more capacity
   may help with more data). Watch the cross-dataset gap: if VAL AUC rises but SocialDF/real-Reel numbers drop, revert.
2. **Higher resolution:** ViT-L/14@336 (face artefacts are small; costs ~2× compute).
3. **Loss:** add label smoothing and the GenD-style alignment/uniformity terms; keep balanced sampling per (source, label).
4. **Temporal head:** small transformer/GRU over per-frame CLIP features of a face track (train on cached features →
   minutes). Catches flicker/identity drift that single frames miss.
5. Ensembles only if Phase 0 shows a gain (B/16+L/14+ff32 gave none).

### Phase 4 — calibration and threshold
Temperature-scale the final model on VAL; choose the threshold at ≤ 2–3% false alarms on the **held-out real-Reel
account + FF++/DFDC real VAL**, not FF++ alone; set `FACE_CLIP_THR`. Report results at that fixed false-alarm rate.

### Phase 5 — beyond visual (for SocialDF-style voice-over fakes)
Visual models stay near chance on these (AUC 0.62). Needs an audio-visual branch: SyncNet-style sync embedding +
voice-clone (anti-spoofing) detector, as a third detector `av_sync` next to face and AI. Step-1 study gave AUC 0.69 with
hand-made features → only worth it with a learned sync model and ≥ 500 labelled clips.

### Suggested order if time is short
Phase 0 → Phase 1 (TTA + tracking) → Phase 2.1 (real-Reel hard negatives) → re-evaluate. These three are the cheapest
and attack the two visible problems (false alarms on real Reels, missed fakes in multi-face clips).

---

## 12. Data locations

All under `D:\Capstone Project\datasets\` unless noted (~15 GB):
`ai/fake/<generator>/` (Gen_videos: 6 train generators, Sora val, Sora2/Veo3.1/Veo3.1-fast test), `ai/real/{ucf101,kinetics_mini,kinetics700}`,
`ff_c23/`, `face_ff/{train,val,test}/{real,fake}` (identity-clean FF++ crops), `face_crops*`, `sdf_crops/{real,fake}`,
manifests `ai_manifest_v2.csv`, `face_clips_v2.csv`, caches `_feat_cache/`, `_feat_cache_face/`, logs `_logs/`.
`E:\SocialDF\` (user-downloaded Instagram; `*v.mp4` video + `*a.m4a` audio). Own clips: `Video/AI_Videos/` (31 AI-drama
Shorts), `Video/AI.mp4`, `Video/MicrosoftTeams-video.mp4`, `Video/links.txt`. Feedback media: `backend/data/feedback/`.
Backend log: `backend/logs/deepguard.log` (per-frame `cnn= swap= ... clip_face= ai_frame= why=`). DB: `backend/data/detections.db`.

## 13. Script reference

Training/eval (`backend/training/`): `train_ai_probe.py`, `fetch_datasets.py`, `train_face_ft.py`, `calibrate_face_ft.py`,
`eval_face_ensemble.py`, `train_face_clip.py`, `face_data.py`, `extract_face_crops.py`, `eval_crops.py`, `eval_socialdf.py`,
`finetune_reels.py`, `export_feedback.py`.
Experiment scripts behind §5.2–5.4 (copied into the repo at `research/experiments_2026-10-23/`, with `av_sync_feas.csv`;
they use absolute `D:/...` paths; originals in scratch `D:\tmp_tf\`): `own_clips_eval.py`, `jpeg_drift.py`, `face_real_dist.py`,
`av_sync_feas.py` (+ `av_venv`, `mp/face_landmarker.task`), `photo_rule_test.py`, `thr_sweep.py`, `logic_test.py`, `sdf_learnable.py` (not run).

## 14. Do-nots

- Don't report the Celeb-DF 96.7% or the shortcut probe's 0.9997 AUC as real-world accuracy.
- Don't use the v0 shortcut probe or the damaged `_v1_1.pth`.
- Don't report accuracy on clips that were in a training split (most Kahani clips, FF++ train ids).
- Don't train on SocialDF fakes without account-disjoint splits (labels are uploader cues, many are real faces + AI voice).
- Don't run training and the backend together on the GPU; don't write temp files to `C:`.
- Don't overwrite the submitted interim report files.
- Don't stop the owner's running backend without asking.

## 15. Open questions for the owner

- Which items of §8 are in scope before the final submission date (date not recorded here — ask)?
- Can they supply real Urdu/Pakistani drama/vlog Shorts and a few real camera photos for validation?
- Should the face threshold stay 0.80 for the final report (fewer false alarms) or be reported at both 0.602 and 0.80?
- Which testbed phone was actually used (report claims Samsung Galaxy A54)?
