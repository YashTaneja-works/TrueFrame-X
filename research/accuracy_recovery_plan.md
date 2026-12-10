# TrueFrame-X — Why Reels/Shorts results are poor, and the plan to fix them

Written 2026-10-20 from a read of the interim report, `backend/`, `android_app/`, the three checkpoints in
`backend/models/`, and `backend/logs/deepguard.log` (525 frames from the 18 Oct on-device session).

## 1. Bottom line

The 96.7 % is a **Celeb-DF in-domain validation score**. Nothing in the repo has ever measured the system on
a real Reel. The poor on-phone behaviour comes from five stacked problems, none of which is "EfficientNet-B4
is too weak":

1. The model has only ever seen clean Celeb-DF crops (domain gap).
2. At inference the face is cropped differently from how it was cropped in training.
3. The final score is `max()` of branches that were never calibrated on video (OR-fusion → false positives).
4. The quality gate throws away a large share of real frames, and the reel verdict needs ≥4 survivors.
5. The app samples every 3 s but the scroll state machine assumes frames a fraction of a second apart.

On top of that the backend was dropping frames (SQLite locks) and nothing could tell you any of this, because
the "reels evaluation" script printed random numbers.

## 2. Evidence → cause → fix

| # | Cause | Evidence | Fix | Status |
|---|---|---|---|---|
| C1 | **Domain gap.** Trained on Celeb-DF only; augmentation is mild (JPEG q60-100 p=0.4, blur ≤3) and has no downscale/re-encode/screen-capture chain. | `training/dataset.py:33-45`; `train.py` | `training/finetune_reels.py`: reel-domain degradation chain, Celeb-DF replay, BN of frozen layers kept in eval, selection on **video-disjoint reel** validation | New, smoke-tested on dummy data; needs your reel crops |
| C2 | **Train/inference crop mismatch.** Training: facenet `extract_face` (tight box, proportional margin, BILINEAR, not squared). Inference: square box + 20 px, LANCZOS. | `dataset.py:79-89` vs old `face_detector.py:119-149`; facenet source confirmed in venv | `FACE_CROP_MODE="train_match"` (default now); `"square"` restores old | Done; A/B it with the harness |
| C3 | **OR-fusion of uncalibrated branches.** `fused = max(swap_risk, ai_gen_risk)`. The CLIP probe was fit on 2.5 k stills of another dataset. The FFT score is dominated by codec grid + face scale on compressed video. The "seam" feature measures the crop border ring (background), not the face boundary. | `pipeline.py:305-313`, `train_generated_branch.py:116-121`, `spatial_analyzer.py:70-79`, `frequency_analyzer.py` | `FUSION_MODE`: `legacy` / `cnn_anchor` / `cnn_only`; harness reports per-branch AUC on reels so the data picks | Flag added; default still `legacy` until you have numbers |
| C4 | **Quality gate over-rejects; verdict starves.** Laplacian-variance ≥65 on a 224 crop that was up/down-scaled depends on face size. 141/525 logged frames invalid, 220/525 (42 %) ended `UNCERTAIN`; reel verdict needs ≥4 valid frames and only fires on the *next* scroll. | log stats; `quality_gate.py:44-52`; `scroll_detector.py:381` | Harness prints top rejection reasons → set thresholds from data; add rolling in-reel verdict (Phase 4) | Measure first |
| C5 | **Sampling vs scroll detector.** 3 s default. Phase-correlation and Canny-IoU between frames 3 s apart compare different shots; a ~300 ms swipe is almost never caught; the app never sends `scroll_hint` although the API supports it. | `detection_result.dart:274`, `screen_capture_service.dart`, `scroll_detector.py:39-46` | Default 1 s; in-flight guard (no overlapping requests); AccessibilityService scroll event → `scroll_hint` (Phase 4) | Interval + guard done |
| C6 | **Dropped frames.** 45 requests failed with `database is locked` (last 18 Oct 15:06); p95 latency 581 ms, max 7.3 s; `Timer.periodic` let requests overlap. | `deepguard.log` | WAL + 30 s busy timeout; in-flight guard | Done, verified (`journal=wal`) |
| C7 | **Nothing measures reels.** `reels_eval.py` drew scores from `np.random.normal` and printed "v1 vs v1.1 on in-the-wild Reels". | old `reels_eval.py:141-276` | `evaluation/evaluate_reels.py` runs the real pipeline on labelled clips, per-branch AUC/TPR@FPR, CRF sweep, per-source flag rates, rejection reasons | New; the old simulation removed |
| C8 | **Uncalibrated thresholds / label prior.** 0.55 / 0.35 / T=1.15 are hand-set. Celeb-DF is fake-heavy (5 639 fake vs 890 real videos), so accuracy flatters; the official test list is ~⅔ fake. The 59 Celeb-DF identities very likely appear in both train and test (split is by video), which flatters unseen-person accuracy. | `config.py:40-43` | Take thresholds from `thr@5%FPR` on reel validation; report balanced accuracy/AUC, not accuracy | After Phase 1 |

## 3. Things in the interim report that the code does not support (fix before the review)

An examiner who opens the repo will find these. Better to correct them yourselves.

- **Input size** 380×380 (Alg. 1, Table 4.2) — code is 224×224 (`config.py:39`).
- **Training curve** "20 epochs, early stop at 18, val loss 0.124" — the checkpoint says `epoch: 5`, `val_loss: 0.0479`.
- **Frequency branch = trained 4-block spectral CNN (25 epochs); audio branch (Mel-CNN, AUC 91.7 %)** — no code or
  weights exist for either. The frequency branch is a hand-written FFT heuristic; there is no audio path at all.
- **Fusion** "w_S=0.65, w_F=0.35, θ=0.58" — code uses a rule cascade with θ=0.55 and a CLIP branch the report never mentions.
- **TFLite INT8, 38.4 ms on NPU, 21.3 MB** — no TFLite/ONNX model or dependency in the app or repo; inference is server-side.
  Measured server latency in the log: median 313 ms, p95 581 ms.
- **"45 KB payload", 720×1280 capture** — app sends up to 1080-wide JPEG q92 (`ScreenCaptureService.kt:48-49`); size not measured.
- **UI-anchor IoU 0.942 ± 0.035 / 0.148 ± 0.042, "87.4 % fewer false alarms", Tables 4.3–4.5, Fig 4.6** — no script or log in the repo produces these.
  Either produce them with real runs or remove them.
- **Table 4.1 "Celeb-DF 5 639 videos"** is the number of *fake* videos; **FF++/FakeAVCeleb/DFDC cross-dataset evaluations** have no code.
- **"v1.1 hardened"**: `training/train_v1_1.py` never trained — it did one pass on `torch.randn` in train mode and saved
  `val_accuracy: 0.9672` hard-coded. That pass overwrote the BatchNorm running stats (288 of 708 tensors differ from v1, all BN stats),
  so `deepfake_efficientnet_b4_v1_1.pth` is a damaged copy of v1. `config.py` points at v1, so it is not live; do not deploy or cite it.
  (`train_v1_1.py` is now a stub that says so; `GaussNoise(var_limit=…)` in it would not even run on your albumentations 2.x.)
- The Grad-CAM fallback in `pipeline.py` draws a fixed radial blob when the real hook fails and shows it as an explanation. Remove or label it.

## 4. Plan

**Phase 0 — today.** Restart the backend (picks up WAL, crop mode). Rebuild the app (1 s interval, in-flight guard).
Re-run your Reels walkthrough; the DB-lock failures and overlapping requests should be gone.

**Phase 1 — build the reel benchmark (days 1-3). This is the gate for everything else.**
- ≥40 authentic and ≥40 fake clips, 20-40 s each. Authentic: different people, **with beauty filters / AR effects, low light, text overlays, music videos**. Fake: face-swap tool outputs (FaceFusion, DeepFaceLab, Reface…) and Celeb-DF fakes, played on the phone.
- **Record them with the app's own capture path** so MediaProjection scaling, platform re-encode and overlays are included. Hide the TrueFrame pill while recording (it is captured too).
- One row per clip in `clips.csv` (`video_path,label,video_id,source`); group clips of the same person under one `video_id`. Lock ~30 % of identities as a test set you do not touch.
- `python evaluation/evaluate_reels.py --manifest clips.csv --out evaluation/out --crf 28 35`

**Phase 2 — decide with data (days 3-5).**
1. Read the per-score table: which of `cnn_score / face_swap_risk / ai_generated_score / frequency / blending` has AUC > 0.5 on reels and which only adds flags on authentic clips (see "share flagged" by `source`).
2. Set `FUSION_MODE` to the winner; set `DETECTION_THRESHOLD` to the `thr@5%FPR` of that score.
3. Toggle `FACE_CROP_MODE` (`square` vs `train_match`) and compare AUC.
4. Use the rejection-reason list to retune `quality_gate.py` (likely lower the blur threshold, make it face-size-normalised).

**Phase 3 — fine-tune on the target domain (week 2).**
- `python evaluation/evaluate_reels.py --manifest train_clips.csv --save-crops crops/` (training clips only), then
  `python training/finetune_reels.py --reel-crops crops --celeb-manifest <celeb cache>/manifest.json`.
- Add compressed public data (FF++ c40, DFDC, WildDeepfake — check licences) to the replay set.
- Evaluate once on the locked test clips with the new checkpoint. Report before/after on the **same** test set.

**Phase 4 — make the reel verdict arrive (week 2-3).**
- Rolling in-reel verdict after N quality-valid frames instead of only on the next scroll.
- Android `AccessibilityService` scroll event → send `scroll_hint=true` (field already exists server-side).
- Send the video-viewport crop, not the full 1080×2400 screen (faster MTCNN, smaller payload).

**Phase 5 — fix the report (before the review).** Replace unsupported numbers with measured ones (Section 3);
move TFLite/audio/trained-spectral-CNN to Future Scope unless you build them. Add the reel benchmark as the headline result next to Celeb-DF.

## 5. Expectations

A Celeb-DF-only face-swap detector typically loses a lot of AUC on unseen, re-compressed data; a reel clip-level AUC
well below 0.968 before Phase 3 would be normal, not a bug. Treat the numbers you measure in Phase 1 as the baseline and
the Phase 3 improvement over it as the contribution. I would not promise a specific reel accuracy until the benchmark exists.
