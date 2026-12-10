> **Superseded 2026-10-23 → read `HANDOFF.md` first.** This file is history: its model table (§4) and config (§6) are outdated.

# TrueFrame-X — Project Status & Handoff

_Last updated: 2026-10-21 00:15 IST (see §0 RESUME HERE for the exact stopping point). Written so another engineer or AI model can continue without the chat history._
_Everything below was verified by running code unless marked **UNVERIFIED**._

---

## 0. RESUME HERE (state at 2026-10-21 00:15 IST)

**Goal of the current work block:** raise FACE-deepfake detection (owner wants ≥90% accuracy; honest answer: only plausible on held-out benchmark test sets, not on arbitrary Reels — SocialDF fakes carry no visual face artifacts for any model tried). The AI-generated-video detector is finished and live-ready (v2, §8).

**Job running when this was written (GPU, do NOT start the backend until it ends):**
`python -I training/train_face_clip.py --clip ViT-B-16` (PID ≈27760), log `datasets/_logs/face_clip_b16.log`.
It was embedding **138,381 face crops** (57,600 done at 00:15; ≈25 min more) → then trains a logistic probe, prints per-dataset VIDEO-level metrics, saves `backend/models/face_clip_probe.joblib` (`{"model","clip_model_name","clip_pretrained","thr","metrics",...}`).
Check: `sed 's/\x1b\[[0-9;]*m//g' datasets/_logs/face_clip_b16.log | grep -aE "embedded|C=|chosen|TEST|saved|Traceback"`.
⚠ Embeddings are cached only when the **whole** set finishes (`datasets/_feat_cache_face/<md5>.npy`). If the process died, rerun the same command (≈40 min GPU).

**Data prepared for it (all identity/video-disjoint; `training/face_data.py` lists everything):**
| source | train real/fake crops | val | test | note |
|---|---|---|---|---|
| ff (FF++ c23, `datasets/face_ff/{train,val,test}/{real,fake}`) | 4,632 / 17,806 | 912 / 1,928 | 920 / 1,848 | split by FF++ id ranges (0-719 / 720-859 / 860-999; cross-range pairs dropped) — NEW, replaces the old random split; videos: train 579 real/2,230 fake, val 114/241, test 115/231 |
| dfdc (`datasets/face_crops/*/dfdc_*`) | 1,079 / 5,601 | 326 / 1,144 | 271 / 1,297 | split by hash of video id |
| fav (`face_crops_fav`, `face_crops_test_fav`) | 754 / 65,421 | 100 / 7,295 | **0 real** / 18,011 | **HF "celeb-df-image-dataset" is actually FakeAVCeleb-style** (faceswap + Wav2Lip lip-sync, VoxCeleb ids), 99% fake; split by speaker id (500 ids); test has no reals → report only "fakes caught" for it |
| sdf (`datasets/sdf_crops`) | – | – | all (eval only) | SocialDF, zero-shot |
Old crops `datasets/face_crops_test/` (random split, leaky) and `face_crops/` non-dfdc files are superseded — don't use them for new numbers.

**Immediately after the job finishes (tomorrow's first steps):**
1. Read the per-dataset results (FF++, DFDC, FAV fakes-caught, all-test, SocialDF) and compare to fine-tuned EfficientNet **on the same new identity-clean test crops**: `python -I training/eval_crops.py --crops datasets/face_ff/test --ckpt backend/models/deepfake_efficientnet_b4.pth backend/models/deepfake_efficientnet_b4_reels.pth` (eval_crops expects `real/` `fake/` subfolders — `face_ff/test` has them). Previous (old random-split) numbers: Celeb-DF model video AUC 0.647, fine-tuned 0.717, CLIP B/16 probe 0.836 (on 191 videos, leaky split) — expect different numbers now.
2. If CLIP probe wins: **integrate it into the backend (NOT DONE YET)** — new `detection/face_clip_detector.py` (load `face_clip_probe.joblib`, embed the 224 face crop from `face_detector.crop_face`, return prob); in `pipeline.py` use it as the face score (replace/ensemble with `calibrated_cnn`; `face_swap_risk`/`cnn_score` feed `video_analyzer`); set `DETECTION_THRESHOLD`/`FACE_VIDEO_THRESHOLD` from the probe's saved `thr` (val 5% FPR); keep `FACE_CLIP` loadable only if the file exists; reuse the already-loaded CLIP of `ai_frame_detector` when model names match to save VRAM. Add unit test + the `D:\tmp_tf\logic_test.py`-style check; rerun `pytest backend/tests` (12 pass now).
3. Try improving: `--clip ViT-L-14` (4× slower embedding, needs download; best bet for ≥90% on held-out benchmarks), LayerNorm-only fine-tuning (GenD-style, arXiv 2508.06248), ensemble with EfficientNet, more FF++ test videos for stable numbers.
4. Report per-benchmark held-out VIDEO-level numbers honestly (target 90% may or may not be met — state the real numbers).

**Also pending (owner side):** restart backend (`start_backend.bat`), rebuild APK (`build_apk.bat`, needs free space on C:), phone re-test of AI probe v2 on YouTube Shorts with food/utensils/backgrounds (the owner's earlier test showed v1 flagging non-human content; v2 fixes it on held-out content classes, 2.4% FP, but not yet re-tested on the phone). Faceless frames now log `Frame analyzed (no face): …`.

**Owner preferences/context:** wants honest results fast; paper is already published so deepfake face detection must stay; uses they/them. Don't stop the owner's running backend without asking.

---

## 1. What the project is

Real-time Android app + FastAPI backend that detects synthetic media in Instagram Reels / YouTube Shorts.

- **Interim report** (already submitted/published, must not be contradicted): `TrueFrame_X_Capstone_Interim_Report.pdf/.docx`. The published paper's headline is face-deepfake detection (EfficientNet-B4, Celeb-DF v2, 96.72% val acc / 96.8% AUC). **The deepfake branch must stay.**
- **Target plan** (owner-written): `COMPLETE PROJECT IMPLEMENTATION PLAN.docx` → two **independent** detectors (Face Deepfake, AI-Generated Video) + temporal aggregation + 4 result states (Likely Authentic / Potential Face Deepfake / Potential AI-Generated / Unable to Determine), settings toggles, own Reel viewer fallback, evaluation experiments 1–10.
- Team: Yash Taneja, Pravesh Jain, Harshit Jain (guide: Dr. Naziya Hussain). Deadline pressure: owner needs results/demo **by 2026-10-21**.
- Owner's pronouns unknown → use they/them.

## 2. Environment gotchas (read first)

- Windows 11, 16 GB RAM, **RTX 4060 Laptop with only 4 GB VRAM** (other apps use ~1 GB). **Never run the backend and a training job at the same time.**
- **`C:` is ~100% full.** It caused `WinError 1455`, OOM and the Bash tool failing (`ENOSPC`). Keep all temp/caches on `D:`:
  `export TMP=D:/tmp_tf TEMP=D:/tmp_tf HF_HOME="D:/Capstone Project/datasets/_hf_cache" PYTHONDONTWRITEBYTECODE=1`
  Biggest C: items (not touched, user's decision): `Downloads` 74 GB, `.android` 17 GB, `.gradle` 8 GB.
- Python: `D:\Capstone Project\backend\venv\Scripts\python.exe -I` (torch 2.x+cu126, albumentations **2.x**, open_clip, facenet-pytorch, imageio-ffmpeg → bundled ffmpeg at `venv/Lib/site-packages/imageio_ffmpeg/binaries/`). No system ffmpeg.
- Bash tool = Git Bash: `/d/...` paths work in shell but **not inside Windows-python strings**; use `D:/...` in Python.
- Long jobs: run with `nohup ... &` and poll the log; the harness blocks `sleep N` chains (use `until <cond>; do sleep 20; done` in a background call).
- Scratch dir `D:\tmp_tf` holds throw-away test scripts (safe to delete): `vid_test.py, face_test.py, logic_test.py (15-check decision-logic test with a stub pipeline), e2e_final.py, calib_face.py, compress_test.py, probe_on_socialdf.py`.
- The owner may have `main.py` (backend) running; it holds 1.7–2.3 GB RAM + GPU memory. Ask before stopping it.

## 3. Repository map (what matters)

```
backend/
  config.py                      all thresholds/flags (see §6)
  main.py                        FastAPI app; routers: detection, history, metrics, video
  api/routes/detection.py        POST /api/v1/detect (live frame; accepts face_enabled/ai_enabled)
  api/routes/video.py            POST /api/v1/analyze/video  (NEW, multipart; 4-state verdict)
  detection/pipeline.py          per-frame pipeline (face CNN + heuristics + CLIP face probe + whole-frame AI probe)
  detection/video_analyzer.py    clip-level aggregation + decision logic (NEW)
  detection/ai_frame_detector.py whole-frame AI-generated probe (frozen CLIP ViT-B/16 + logistic) (NEW)
  detection/face_detector.py     MTCNN + crop_face() (train_match crop, see §5)
  detection/quality_gate.py      face quality gate (now reads settings.MIN_BLUR_LAPLACIAN)
  detection/scroll_detector.py   reel/scroll state machine (unchanged)
  database/database.py           SQLite now WAL + busy_timeout
  training/
    fetch_datasets.py            downloads open HF subsets + builds manifests (NEW)
    train_ai_probe.py            trains the AI-video probe, embedding cache, generator-disjoint splits (NEW)
    finetune_reels.py            fine-tunes the face CNN on face crops (NEW, real training)
    extract_face_crops.py        videos -> 224x224 face crops with production crop (NEW)
    eval_crops.py / eval_socialdf.py   score checkpoints per video / per account (NEW)
    face_data.py                 lists all face-crop sources with identity/video-clean splits (NEW)
    train_face_clip.py           CLIP-embedding face-deepfake probe, per-dataset video-level report (NEW)
    train.py, dataset.py, evaluate.py  ORIGINAL Celeb-DF training code (dataset no longer on disk)
    train_v1_1.py                RETIRED stub (it never trained; see §9)
  evaluation/evaluate_reels.py   per-branch AUC/TPR@FPR on labelled clips, CRF sweep (NEW)
  evaluation/reels_eval.py       metric helpers only (its old "simulation" was fabricated random data; removed)
  models/                        see §4
  tests/                         12 pytest tests (pass)
android_app/lib/
  services/screen_capture_service.dart   live loop: 1 s interval, in-flight guard, reads faceEnabled/aiEnabled prefs
  services/detection_api_service.dart    analyzeFrame(+toggles), analyzeVideo()
  models/detection_result.dart           + VideoAnalysisResult, 'UNCERTAIN' label
  screens/video_analyzer_screen.dart     NEW "Video" tab (index 5, appended so old indices stay valid)
datasets/                        downloaded data (§7)   E:/SocialDF  user-downloaded Instagram videos (§7)
research/accuracy_recovery_plan.md       earlier diagnosis + plan
PROJECT_STATUS.md                this file
```

## 4. Models on disk (`backend/models/`)

| File | Status |
|---|---|
| `deepfake_efficientnet_b4.pth` | **Original Celeb-DF v2 model** (epoch 5, val_acc 0.9672, val_loss 0.0479). Untouched. Fallback. |
| `deepfake_efficientnet_b4_reels.pth` | **Current face model** (fine-tuned on FF++ c23 + DFDC crops). `config.MODEL_PATH` points here. |
| `ai_frame_probe_v1.joblib` | **Current AI-video probe (v2)** — CLIP ViT-B/16 + LogReg, real class now includes 2,760 diverse Kinetics-700 clips (379 content classes: food, utensils, animals, scenery…) + SocialDF real Reels. Auto-loaded. |
| `ai_frame_probe_v1_people_only.joblib` | previous probe (real class mostly people). **Flagged non-human content (food/utensils/backgrounds) as AI on the phone** → superseded. |
| `ai_frame_probe_v0_shortcut.joblib` | **DO NOT USE.** First probe; AUC 0.9997 on benchmarks but flagged 57% of real Reels (shortcut: "cinematic AI vs stock footage"). Kept as evidence. |
| `deepfake_efficientnet_b4_v1_1.pth` | **DAMAGED** (BatchNorm stats overwritten by a noise batch). Never deploy/cite. |
| `deepfake_efficientnet_b4_v1_frozen.pth` | byte-identical copy of the original. |
| `generated_branch_v1.joblib` | old face-crop CLIP probe (2.5k stills, other dataset). Only used when `FUSION_MODE=legacy`. |

## 5. Key technical findings (why results were poor) — all measured

1. **Cross-dataset collapse.** Original Celeb-DF model on 191 held-out FF++ c23 videos: **video AUC 0.647, catches 2.3% of fakes** at 0.5. 96.7% was in-domain only.
2. **Train/inference crop mismatch** (training = facenet `extract_face`, tight box, BILINEAR, unsquared; inference was square+20px LANCZOS). Fixed: `FACE_CROP_MODE="train_match"`.
3. **Quality gate rejected clean faces** (sharp portrait Laplacian 52 < 65; gate ignored the config value). Now `MIN_BLUR_LAPLACIAN=25`. 42% of logged monitor frames were UNCERTAIN before.
4. **OR-fusion of uncalibrated heuristics** (FFT, "seam" ring = crop border, CLIP face probe) inflated real frames into the borderline band. Now `FUSION_MODE="cnn_only"`.
5. **App/system**: 3 s sampling vs scroll state machine; overlapping requests; SQLite "database is locked" (45 failed requests). Fixed (1 s, in-flight guard, WAL).
6. **Shortcut learning trap in AI probe**: fixed by adding real Instagram Reels (SocialDF real, weight 5×), resolution normalisation (short side 480), and re-encode/degrade augmentation. Verified H.264 re-encoding (crf30, 720w) does not break detection.

## 6. Current configuration (`backend/config.py`)

```
MODEL_PATH            = models/deepfake_efficientnet_b4_reels.pth
FACE_CROP_MODE        = "train_match"
FUSION_MODE           = "cnn_only"        # legacy | cnn_anchor | cnn_only
DETECTION_THRESHOLD   = 0.80              # FACE frame/clip flag
DETECTION_THRESHOLD_LOW = 0.50
FACE_VIDEO_THRESHOLD  = 0.80   AI_VIDEO_THRESHOLD = 0.80   AI_FRAME_THRESHOLD = 0.80
AI_FRAME_BRANCH       = True              # off automatically if the probe file is missing
MIN_VALID_FRAMES      = 8     MIN_FLAGGED_FRAME_FRACTION = 0.5     MIN_BLUR_LAPLACIAN = 25
```
Video analyzer modes: fast (≤16 frames, ~2 s), balanced (≤40, ~7 s), accurate (≤64). Sensitivity shifts thresholds ∓0.10.
Decision logic: `INSUFFICIENT` if <MIN_VALID_FRAMES usable frames for every active detector; face flagged → `FACE_DEEPFAKE`; else AI flagged → `AI_GENERATED`; else `AUTHENTIC` shown as "No manipulation detected (<checked> check)" **without a fake confidence percentage** (absence of evidence ≠ proof). An enabled-but-untrained AI detector reports "unavailable" and can never vote authentic. A disabled detector is never executed.

## 7. Datasets

All under `D:\Capstone Project\datasets\` unless stated; ~15 GB. Sources/licences must be cited in the report (check each card).

| Path | What | Use |
|---|---|---|
| `ai/fake/<generator>/` | 200 videos each: FastWan2.2, HunyuanVideo-1.5, LTX-2, LongCat, Wan2_6, Kelin2_6 (=Kling 2.6) → **train**; Sora → **val**; **Sora2, Veo3_1, Veo3_1_fast → test (never trained on)**. Source: `aslhlf/Gen_videos` (HF). | AI probe |
| `ai/real/{ucf101,kinetics_mini}` | 637 + 100 real clips (low-res; weak real class) | AI probe |
| `face_ff/{train,val,test}/…`, `face_crops_fav/`, `face_crops_test_fav/`, `face_clips_v2.csv`, `_feat_cache_face/` | face-detector data of §0 (FF++ identity-clean split, FakeAVCeleb-style crops, embedding cache) | face CLIP probe |
| `ai/real/kinetics700/` | **2,760 diverse real YouTube clips** (`<class>__<id>.mp4`, 379 classes) from `atalaydenknalbant/Kinetics-700` via range reads (`fetch_datasets.py k700`). Manifest splits by whole CONTENT CLASS (20% test, 10% val) so test = unseen kinds of content. | AI probe real class |
| `ff_c23/{real,fake}` | 700 real / 577 fake FF++ c23 videos (`bitmind/FaceForensicsC23`; fake filenames collide across methods so only 577 unique) | face + AI-real |
| `face_crops/{real,fake}` | 7,566 / 8,920 crops (FF++ train/val + DFDC `Shironx/DFDC_Opencv_Face_Crops`) | face fine-tune |
| `face_crops_test/{real,fake}` | 1,050 / 860 crops from **191 held-out FF++ videos** | face test |
| `sdf_crops/{real,fake}` | face crops from all SocialDF videos, named `<account>__<shortcode>_fNNNNN.jpg` | zero-shot/account eval |
| `ai_manifest.csv`, `face_clips.csv`, `socialdf_face_clips.csv` | manifests (`split` column) | |
| `_feat_cache/` | per-video CLIP embedding cache (3,793 files) → retraining the probe takes minutes | |
| `_logs/` | all job logs (`train_ai2.log`, `finetune.log`, `sdf_crops.log`, …) | |
| **`E:\SocialDF\`** | user-downloaded with yt-dlp: `real_videos/` (≈357–429 usable), `deepfake_videos/` (**530 usable**, user counts 536), `real.csv`, `deepfake.csv` (link lists with account headers). No ffmpeg merge → each post = `…v.mp4` (video-only, usable) + `…a.m4a` (ignore). Use only `*v.mp4`. | |

SocialDF facts (paper arXiv 2506.05538): 1,071 real / 1,055 fake Instagram clips; **only links are released**; fake labels = uploader cues (#deepfake, "Parrot AI"); many "fakes" are **voice-clone/voiceover over real faces**, so visual detectors can't see them. Real accounts: `alphamotivation0` (~246), `officialblazequotes` (~111) — both quote/podcast style (narrow). Fake accounts (video counts): nobodysaidthis 176, ai.voiceovers.interviews 112, ai.celeb.voiceovers 97, guyonai 45, ai_meme_machine 36, best.ai.voices 23, thisyourceleb 22, gorndude 15, ai_voiceover9 4. Instagram downloads break ToS; keep for private research, don't redistribute.

## 8. Results to report (current)

**AI-generated video probe v2** (`train_ai_probe.py`, log `datasets/_logs/train_ai3.log`; generator-disjoint AND content-class-disjoint; degraded "re-uploaded" frames; threshold sweep via `D:\tmp_tf\thr_sweep.py` on cached embeddings):
- Trigger: on the phone (≈10 YouTube Shorts) v1 flagged **non-human content (food, utensils, backgrounds) as deepfake**; cause = content shortcut (real class was people-centric, AI clips included objects/scenery). Fix = Kinetics-700 real clips + class-disjoint test.
- Val clip AUC 0.997; TEST clip AUC 0.996 (clean) / 0.995 (degraded).
- Detection of unseen generators / false alarms on real, by threshold (clip median):
| thr | Sora2 | Veo3.1 | Veo3.1-fast | real **unseen content classes** (552) | ff_real | SocialDF real (unseen acct) | ucf101 |
|---|---|---|---|---|---|---|---|
| 0.61 (val 5% FPR) | 94.0% | 96.5% | 98.5% | 4.0% | 0% | 0% | 0% |
| **0.80 (deployed)** | **89.5%** | **95.5%** | **96.0%** | **2.4%** | 0% | 0% | 0% |
| 0.90 | 81.5% | 90.0% | 92.5% | 0.9% | 0% | 0% | 0% |
- Single-frame scores are noisier than these clip medians, so per-frame false alarms in Monitor are higher; the reel consensus aggregates frames.
- Earlier v0 (shortcut) flagged 57% of real Reels; v1 (people-only) fixed Reels but not non-human content. Both superseded.
- Caveats: real Reels in training = 2 Instagram accounts (quote/podcast); Kinetics are 10 s YouTube clips (human-activity heavy, but many food/object/animal classes); newest generators beyond Sora2/Veo3.1 untested; **phone re-test of v2 not yet done**.

**Face models zero-shot on SocialDF** (958 Instagram videos, `training/eval_socialdf.py`, thr 0.8; neither model trained on SocialDF):
| model | video AUC real-vs-fake | real flagged | fake flagged |
|---|---|---|---|
| Celeb-DF original | **0.390** | 0.0% | 1.7% |
| Fine-tuned `_reels.pth` | **0.445** | 17.5% (alphamotivation0 20.4%, officialblazequotes 9.1%) | 14.2% (per account 4.5–33%) |
**Both are at/below chance on SocialDF.** Interpretation: SocialDF "fake" = uploader-labelled, mostly voiceover/lip-sync content without face-swap artifacts a visual face model detects; plus domain gap (the FF++-trained model false-alarms on real Reels). Therefore SocialDF fakes are **not** reliable positives for this face model, and the face detector's honest real-world number is "no usable signal on SocialDF". Report it as a limitation, not a success.

**End-to-end through `/api/v1/analyze/video`** (fast mode, 12 random clips per group, ~2.5 s each): Sora2 12/12 AI; Veo3.1 12/12 AI; real Instagram Reels 11/12 authentic; real FF++ 11/12 authentic; FF++ fakes 6/12 flagged (sample overlaps training videos → use the held-out numbers above).

Tests: `pytest backend/tests` → 12 passed; `D:\tmp_tf\logic_test.py` → 15/15.

## 9. Honesty items the interim report must correct (published paper!)

The report states things the repo does not support. Do not repeat them; correct or move to Future Scope:
- Input 380×380 (code: 224). Training "20 epochs, early stop 18, val loss 0.124" (checkpoint: epoch 5, val_loss 0.0479).
- "Trained 4-block spectral CNN (25 epochs)" and "Mel-spectrogram audio branch (AUC 91.7%)" → **no code/weights**; frequency branch is a hand-written FFT heuristic; no audio path.
- Fusion "w_S=0.65, w_F=0.35, θ=0.58" (code differs). Table 4.3 ablations, Table 4.5 TFLite INT8 38.4 ms/21.3 MB, Fig 4.6 latency, UI-anchor IoU 0.942/0.148, "87.4% fewer false alarms": **no script or log produces these**; there is no TFLite/ONNX model (inference is server-side; measured median ≈313 ms, p95 581 ms in old log).
- Table 4.1 "Celeb-DF 5,639 videos" is the *fake* count (590+300 real). FF++/FakeAVCeleb/DFDC "cross-dataset evaluations" had no code until now (FF++/DFDC now exist here).
- `reels_eval.py` printed `np.random.normal` numbers as "v1 vs v1.1 on Reels" (removed). `train_v1_1.py` never trained (stub now). Scanner screen "Preset" cards are hard-coded fake results (label as simulated). App has a `demoMode` simulation feed — keep **off** (Settings).
- Grad-CAM fallback draws a fixed radial blob when the real hook fails (misleading XAI).

## 10. Pending / in progress right now

- Zero-shot SocialDF evaluation is DONE (see §8). Run it as a script (not `-m`; `-I` mode breaks `-m`):
  `cd backend && python -I training/eval_socialdf.py --crops ../datasets/sdf_crops --ckpt models/deepfake_efficientnet_b4.pth models/deepfake_efficientnet_b4_reels.pth --thr 0.8`
- **Not yet run (the shell safety check was failing when attempted):** `D:\tmp_tf\sdf_learnable.py` — a leave-one-fake-account-out CLIP-probe experiment on `datasets/sdf_crops` (train on real `alphamotivation0` + other fake accounts, test on unseen real `officialblazequotes` + a held-out fake account; also a leaky random-split sanity run). It answers: *is there ANY visual signal in SocialDF fakes that generalises across accounts?* If held-out-account AUC ≈ 0.5 while the leaky split is high → the labels carry account style, not manipulation → do not train on SocialDF fakes. Run: `cd backend && python -I /d/tmp_tf/sdf_learnable.py` (set TMP/TEMP/HF_HOME first, §2). If the file is gone, recreate it from this description.

## 11. Next steps (priority order)
_(§0 has the exact current stopping point; this list is the longer-term backlog.)_

1. **Run `sdf_learnable.py`** (§10) to decide whether SocialDF fakes are learnable across accounts. Put the §8 SocialDF numbers into the report as a measured real-world limitation.
2. **Only if step 1 shows cross-account signal** (held-out-account AUC clearly > 0.5): fine-tune with SocialDF (account-disjoint, never mix an account across train/test) together with FF++/DFDC crops and compare against `_reels.pth` on held-out accounts. Otherwise do NOT train on SocialDF fakes (label noise: voiceover accounts are real faces; shortcut = account style). Also the FF++-trained model false-alarms 9–20% on real SocialDF Reels, so real-Reels negatives (`sdf_crops/real`, accounts alphamotivation0/officialblazequotes) should be added to face fine-tuning as hard negatives (hold one account out). Command pattern: `python training/finetune_reels.py --reel-crops <dir with real/ fake/> --unfreeze-blocks 3 --lr 3e-5`.
3. **Phone re-test of AI probe v2** (restart backend first): ~10 YouTube Shorts incl. food/utensils/backgrounds; read `deepguard.log` (`ai_frame=` per face frame; faceless frames now log `Frame analyzed (no face): <label> (<score>) | ai_frame=<raw>`). If non-human content still flags, add own phone clips of such content to `own_clips/real/` and retrain. **Also add more real Reels for the AI probe** (own phone clips → `D:\Capstone Project\own_clips\real\`, diverse: dance/travel/animation/low light), then `python training/fetch_datasets.py manifest` and `python training/train_ai_probe.py --manifest ../datasets/ai_manifest.csv --frames 8 --workers 8` (minutes, cached). Re-check false alarms on an unseen account.
4. **Phone test**: restart backend (`start_backend.bat`), rebuild APK (`build_apk.bat`; release/*.apk in repo is OLD), try Monitor + Video tab; read the per-frame branch scores now logged in `backend/logs/deepguard.log` (`cnn= swap= freq= blend= spat= clip_face= ai_frame= why=`).
5. **Plan items not done**: own Reel viewer with exact page-change callback (deterministic demo, plan §14/33), AccessibilityService scroll hint (`scroll_hint` API field exists, app never sends it), rolling in-reel verdict, session-ID discard of stale results (§13), settings screen toggles UI (Video tab has the toggles; Settings screen does not), result notifications per plan §21, logging fields §25, performance modes in live loop, ONNX/TensorRT (§24), experiments 1–10 report (§27) — Experiments 1, 3/5 (partly), 4, 7, 8 now have real numbers above.
6. **Possible longer face run**: unfreeze all blocks, 10 epochs, add remaining DFDC npz (only 560 of 1,298 used) — ~1 h GPU; adopt only if it beats current `_reels.pth` on `face_crops_test` and SocialDF held-out accounts.
7. **Cleanup** when done: delete `D:\tmp_tf`, `datasets/_raw`, `datasets/_hf_cache` if disk is needed; free C: space.

## 12. Do-nots

- Don't use `ai_frame_probe_v0_shortcut.joblib` or `deepfake_efficientnet_b4_v1_1.pth`.
- Don't report 0.9997 AUC (benchmark shortcut) or the Celeb-DF 96.7% as Reels accuracy.
- Don't report accuracy on FF++ videos that were in `face_clips.csv` split train/val; use `face_crops_test` / unseen accounts.
- Don't claim absolute certainty; the plan itself requires acknowledging uncertainty and unseen generators.
- Don't run training and the backend together on the 4 GB GPU; don't write temp files to `C:`.
