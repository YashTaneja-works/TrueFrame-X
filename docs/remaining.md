> Entry point for a new engineer/AI: `HANDOFF.md`. This file is the detailed task log behind it.

# Remaining work (decided, not yet implemented)

Last updated: 2026-10-22. Nothing below has been changed in the code or models yet.

## 1. AI-video detector misses the "AI drama" style  (PARTLY DONE 2026-10-22)

**Original finding.** The old probe (`ai_frame_probe_v1.joblib`, backup `models/backup/ai_frame_probe_v1_before_kahani.joblib`) missed
the Kahani-Studios-style Pakistani AI drama Shorts: `Video/AI_Videos/` 29 of 31 AUTHENTIC, `AI.mp4` and the Teams clip both missed.

**Done.** Retrained the probe with 27 of those Shorts (18 train / 4 val / 7 held out; 2 clips with no AI tag in the title were excluded)
plus `AI.mp4` and `MicrosoftTeams-video.mp4` as test-only: manifest `datasets/ai_manifest_v2.csv`, model `backend/models/ai_frame_probe_v2_kahani.joblib`,
log `datasets/_logs/train_v2_kahani.log`. Backend now loads v2 (`detection/ai_frame_detector.py` DEFAULT_PROBE; revert = point it back at v1).
Held-out results at the production threshold 0.80 (clip level): Kahani 7 clips 0% -> 100% caught; AI.mp4 caught; Teams clip STILL missed (score 0.18);
Sora2/Veo3.1 unchanged (88/95.5/96%); false alarms on real content unchanged (Kinetics unseen classes 2.5%, FF++ real / UCF101 / SocialDF 0%).

**Still to do.**
1. Real Urdu/Pakistani drama or vlog Shorts as the real class (none supplied yet; put them in `Video/Real_Videos/`). Until then we cannot measure
   false alarms on live-action drama or animation, which is the main risk of this probe.
2. Only 7 held-out Kahani clips and 1 per own clip: numbers are indicative, not proof. Collect more channels/styles and re-test.
3. The Teams clip is still missed. Checked 2026-10-23: no generator metadata (re-muxed by ffmpeg, Lavf62; 720x1264, 24 fps,
   10 s, AAC audio). Content = static talking-to-camera shot of a celebrity likeness holding a newborn in a hospital room:
   photoreal image-to-video style, unlike the stylised Kahani look, so the Kahani-trained probe has nothing to latch on.
   Fix needs more photoreal image-to-video celebrity clips (e.g. Veo/Kling i2v) as training positives.
4. The 2 excluded clips ("Dulhan funny shaadi prank", "Friendship ho tu asi"): frames checked 2026-10-23, both show the
   same studio-perfect AI drama look as the Kahani clips -> very likely AI (visual judgement, not proof). They can be added
   as positives in the next retrain.
5. Re-check the face detector: it flagged 2 of the 31 clips as FACE_DEEPFAKE on noisy scores. **Done 2026-10-23** with the
   live ViT-L/14 face model via /api/v1/analyze/video (balanced, script `D:/tmp_tf/own_clips_eval.py`): 0 of 33 own clips
   face-flagged (max face score 0.686 < 0.80); 32/33 AI_GENERATED (AI score 0.95-0.9998); Teams clip AUTHENTIC (AI 0.18).
   Most Kahani clips were in the probe's training set, so this mainly confirms no face false alarms.

## 2. Audio + lip-sync check  (idea, feasibility step first)

User idea: AI clips may have mouth movement faster than a real human / audio not locked to the lips.
- Both `AI.mp4` and the Shorts have audio tracks; AI.mp4 is AAC 44.1 kHz stereo, 720x1280, 28.8 fps, 39 s.
- Step 1 (read-only feasibility): face landmarks -> mouth-opening per frame; audio loudness envelope; correlation at different offsets; mouth cycles per second (real speech is roughly 4-6/s). Compare AI clips against REAL talking-head clips (needs the real clips from item 1).
- Step 2 (only if the signal separates real from AI): add it as a third check `av_sync` next to the face and AI detectors, run only when the clip has speech and a visible face.
- Step 3: train only a small classifier on the sync features, if enough labelled clips exist.
- Limits: no help on silent clips or clips with no face; music over speech weakens the signal.
- **Step 1 result (2026-10-23)**, `D:/tmp_tf/av_sync_feas.py` (MediaPipe FaceLandmarker in separate venv `D:/tmp_tf/av_venv`,
  first 15 s per clip), rows in `D:/tmp_tf/av_sync_feas.csv`. 76 SocialDF real vs 76 SocialDF fake (with their .m4a audio) + 33 own AI clips:
  | feature | real median | SocialDF fake | own AI | AUC fake vs real | AUC own AI vs real |
  |---|---|---|---|---|---|
  | zero-lag mouth/loudness corr | 0.072 | -0.005 | 0.262 | 0.33 (=0.67 inverted) | 0.83 (AI MORE synced) |
  | mouth cycles / s | 1.27 | 1.79 | 1.33 | 0.62 | 0.52 |
  5-fold CV logistic on SocialDF (corr0 + cycles/s): AUC 0.69 +- 0.01 (n=152).
  Verdict: weak signal for voice-over fakes (fakes slightly less synced, faster mouth), no signal for AI drama
  (native-audio generators are well synced). Not good enough for step 2 now; would need many more labelled clips
  and a better sync model (e.g. SyncNet-style audio-visual embedding) to be worth adding.

## 3. Datasets checked

- MVAD (`HuMengXue0104/MVAD`, HF `mengxuebobo/MVAD`): **unusable** - the HF repo has no videos (`train` is an empty file) and the README says the old release has copyright issues and should not be used. Re-check later if a cleaned release appears.
- `34data/gen-videos-sora2` and `34data/gen-videos-veo3` (HF): single zips, ~300 clips each, no README/license. Already detected well, so low value for training.
- Not yet checked: AIGVDBench (GitHub has only split lists), DF26 (talking-head, Veo 3.1 / Kling 3.0, no link found), TalkingHeadBench (project site).

## 4. App UI redesign  (code done 2026-10-22, NOT yet checked on a device)

Done: Material 3 light+dark theme (`android_app/lib/theme/app_theme.dart`, follows the phone setting), 5-tab nav
(Home, Monitor, Scan, History, Settings; Video analyzer is now a Photo/Video switch inside Scan), redesigned Home,
all screens/widgets moved to theme tokens. `flutter analyze` is clean and a debug APK builds.
Done 2026-10-23: floating overlay alert now uses the AppColors tokens (light/dark); in-app theme toggle
(Settings > Appearance: System / Light / Dark, saved in `AppSettings.themeMode` and the `themeMode` pref, sent to the
overlay with every `shareData` message because the overlay runs in its own engine); Settings > About now names the live
models (CLIP ViT-L/14 face, CLIP ViT-B/16 AI probe). `flutter analyze` clean; release APK rebuilt ->
`release/TrueFrame-X_v1.2_Release.apk` (53.9 MB).
Still to do (owner, needs a phone): install v1.2 and check every screen + the overlay in light AND dark mode.

## 5. Verdict type: face deepfake vs AI-generated  (done 2026-10-22)

Backend now returns `fake_type` (`FACE_DEEPFAKE` | `AI_GENERATED` | `BOTH`) and `finalized_reel_fake_type` with every
DEEPFAKE frame/reel result (`pipeline.py`, `scroll_detector.py`, `api/routes/detection.py`); the app shows it in
history cards, detail sheet, live monitor status, in-app alert, overlay and notifications. Restart the backend to pick it up.
Note: `BOTH` is a heuristic (whole-frame AI hit + face-only confidence above threshold); not validated on labelled data.
Old history rows saved before this change have no type and show "Deepfake detected".

## 6. Face-deepfake model upgrade  (in progress 2026-10-22)

**New model (live in backend):** CLIP ViT-B/16 with only its LayerNorms fine-tuned + linear head (GenD-style),
`backend/training/train_face_ft.py` -> `backend/models/face_clip_ft.pt`, loaded by `detection/face_clip_detector.py`
when `config.FACE_MODEL = "clip_ft"` (set `"efficientnet"` to go back). EfficientNet still runs for Grad-CAM / fallback.
Trained/validated/tested on identity-clean splits (FF++ by id range, DFDC by video hash, FakeAVCeleb-like by speaker);
SocialDF never trained on. Log `datasets/_logs/face_ft_b16.log`.

Held-out TEST, video-level AUC:
| model | FF++ c23 | DFDC | SocialDF (zero-shot) |
|---|---|---|---|
| EfficientNet-B4 Celeb-DF (paper model) | 0.634 | – | 0.390 |
| EfficientNet-B4 reels fine-tune (was production) | 0.892* | –* | 0.445 |
| CLIP B/16 linear probe (frozen) | 0.822 | 0.835 | 0.430 |
| **CLIP B/16 LayerNorm-tuned (new)** | **0.882** | **0.893** | **0.636** |
*trained on the old random-split crops that share FF++ identities with this test set -> optimistic, not comparable.

At the model's threshold (0.625 = <=10% real-video FPR on VAL, `training/calibrate_face_ft.py`): FF++ 0.9% real flagged /
42% fakes caught; DFDC 3.7% / 72%; SocialDF 8.4% / 32.5%. End-to-end (video analyzer, 41 held-out FF++ videos): AUC 0.90 vs 0.82,
0% real flagged / 21% fakes caught vs 9.1% / 36.8% — more precise but misses many FF++ fakes.

**ViT-L/14 (now live, `config.FACE_CLIP_CKPT = "face_clip_ft_l14.pt"`):** held-out TEST video AUC FF++ 0.904 / DFDC 0.954 /
SocialDF 0.619; at thr 0.602 (VAL): FF++ 0.9% real flagged / 60% fakes caught (bal.acc 79.7%), DFDC 0% / 77.5% (88.8%).
End-to-end on the same 41 FF++ videos: 0% real flagged, 47% fakes caught, accuracy 75.6% (B/16 63.4%, EfficientNet 65.9%).
**Tried 2026-10-22/23, NOT adopted:** denser FF++ training frames (32 per real train video, `datasets/face_ff32/train`) ->
`models/face_clip_ft_l14_ff32.pt` (log `datasets/_logs/face_ft_l14_ff32.log`). Val AUC 0.958 vs 0.953, but held-out TEST is a tie
(FF++ AUC 0.908 vs 0.904, DFDC 0.955 vs 0.955, SocialDF 0.611 vs 0.620) and at matched val-FPR it flags more real DFDC videos
(3.7% vs 0%). Live model stays `face_clip_ft_l14.pt`. Ensembles measured 2026-10-23 (`training/eval_face_ensemble.py`, probability average,
thr at <=5% val FPR): best = B/16 + L/14 + L/14-ff32 -> FF++ 79.7% / DFDC 88.8% bal.acc, SocialDF 56% = same as L/14 alone at
its 0.602 threshold, for 3x the inference cost. Not adopted.
**Remaining ideas for the face model:** more distinct identities (not more frames of the same people) e.g. Celeb-DF v2 /
DeepFakeDetection with identity-clean splits; audio/lip-sync branch for SocialDF-style fakes.
**Honest limit:** the ">=90% accuracy" target is not met on FF++/SocialDF; SocialDF fakes show few visual face artefacts.

## 7. Photo scans: AI-video check alone no longer marks a photo fake  (done 2026-10-23)

Trigger: a real class photo (5 small faces, failed quality gate) was flagged fake (face 0.98, AI probe 0.979).
Tested the owner's idea that JPEG compression causes it (`D:/tmp_tf/jpeg_drift.py`, 60 real + 60 AI test frames, single frame):
real frames flagged 1.7% at original, q95, q75, q50, q30, WhatsApp-like 360px q60 and double JPEG -> compression does NOT raise
the score; AI frames still caught 92-100%. Likely cause instead: the probe's real class is video frames only, never camera photos.
Fix: app Scan tab sends `still_photo: true` for gallery/camera photos (`/detect/upload` always counts as a photo); then
`pipeline.py` reports an AI-only hit as UNCERTAIN "possibly AI-generated" (PHOTO_AI_NOTE) and a face hit counts only if the face
passed the quality gate. Live monitor, screen frames and video scans are unchanged. Needs the v1.2 APK rebuilt 11:24 + backend restart.
Future: add real camera photos (and AI images) to the probe's training data so photos can get a real verdict.

## 8. Face threshold raised to raw 0.80  (done 2026-10-23)

Owner report: real videos show 65-85% "deepfake" scores. Cause (measured, `D:/tmp_tf/face_real_dist.py`, per-video median of
4 crops, CPU): (a) domain gap - on real Instagram Reels from unseen SocialDF accounts the L/14 face model is often unsure
(raw median 0.26/0.31, p90 0.57/0.62; 10-13% of real Reel videos >= the old 0.602 threshold, 18-23% shown >= 65%);
(b) `to_cnn_scale` stretched raw 0.602 to 0.80, so raw 0.5 was displayed as 66%. No result cache involved
(only per-session smoothing in live monitor).
| raw thr | real Reels flagged | FF++ real | FF++ fakes caught | SocialDF fakes |
|---|---|---|---|---|
| 0.602 (old) | 10-13% | 3.3% | 55% | 13% |
| 0.70 | 5-7% | 1.7% | 49% | 12% |
| **0.80 (live)** | **1.7-5%** | **0%** | **41%** | 3% |
Owner chose 0.80: `config.FACE_CLIP_THR = 0.80` overrides the checkpoint threshold. Below the threshold the shown % now
equals the model's raw output. AUCs unchanged (threshold-free); report the face model's operating point as
"FF++ test: 0% real flagged, ~41% fakes caught at thr 0.80" (sample of 60 real / 80 fake videos). Restart backend to apply.

## 9. User feedback loop  (done 2026-10-23, not yet tried on a phone)

"Was this result right?" card (`android_app/lib/widgets/feedback_bar.dart`) on photo scans, video scans and the result
details sheet (history / live monitor). Correct = confirm; Wrong = pick Real / AI-generated / Face deepfake; uncertain
verdicts just ask "what is it?". Photo bytes / video file are uploaded with the answer.
Backend: `POST /api/v1/feedback`, `GET /api/v1/feedback/stats` (`api/routes/feedback.py`, table `feedback_records`,
auto-created). Media is kept only for WRONG verdicts (`FEEDBACK_SAVE_CORRECT=False`) under
`backend/data/feedback/<real|fake>/<photo|video|frame>/`. `python training/export_feedback.py` writes
`datasets/feedback_manifest.csv` (videos, same columns as the AI probe manifest, split=train) and
`datasets/feedback_photos.csv` -> merge into the manifest and rerun `train_ai_probe.py` to retrain on the mistakes.
User labels are unverified: review files before training. History/live items send no media (frames are not stored).
Tests: `tests/test_feedback.py` (2) -> backend suite 15 passed. APK rebuilt 12:16.

## 10. Face model improvement plan (HANDOFF §11A) — Phase 0/1 runs  (2026-10-24)

**Phase 0 done:** `backend/training/eval_face_suite.py` (TEST splits only, video level, per-source AUC, fakes caught /
real flagged, real-Reel false alarms per SocialDF account, adoption rule vs a saved baseline; frame scores cached in
`datasets/_eval_cache/`, results in `research/face_eval/*.json`). `--match-val-fpr` picks each aggregation's threshold on
FF++/DFDC VAL at the same real false-alarm rate as median@0.80, so aggregations are compared at an equal budget.
Baseline reproduces HANDOFF numbers (FF++ 0.904 / DFDC 0.954 / SocialDF 0.619).
Note: DFDC TEST has only 27 real videos, so its false-alarm column moves in 3.7-point steps.

**Phase 1.1 flip-TTA (`config.FACE_TTA`) — NOT adopted:** median AUC FF++ 0.909 (+0.005) / DFDC 0.954 (=) / SocialDF 0.614 (-0.005),
2x face-model cost. Fails "DFDC AUC improves".

**Phase 1.3 aggregation (`config.FACE_VIDEO_AGG`, `detection/aggregate.py`) — candidate, not yet switched on:**
| aggregation | thr (VAL-matched) | FF++ AUC | DFDC AUC | SDF AUC | FF++ caught | DFDC caught | Reel FA alpha / blaze |
|---|---|---|---|---|---|---|---|
| median @0.80 (live) | 0.80 | 0.904 | 0.954 | 0.619 | 49.8% | 55.8% | 2.2% / 3.6% |
| median (matched) | 0.770 | 0.904 | 0.954 | 0.619 | 52.8% | 60.5% | 2.8% / 5.5% |
| **mean (matched)** | **0.690** | **0.913** | **0.960** | 0.597 | **53.7%** | **66.7%** | 2.8% / 3.6% |
| trim (matched) | 0.715 | 0.909 | 0.955 | 0.609 | 54.1% | 65.9% | 3.8% / 5.5% |
| top30 (matched) | 0.925 | 0.909 | 0.953 | 0.549 | 51.5% | 60.5% | 3.8% / 2.7% |
Mean beats median at an equal VAL false-alarm budget on both benchmarks; vs the live setting it catches +3.9 pts FF++ /
+10.9 pts DFDC fakes for +0.6 pts false alarms on one Reel account (2 of 319 videos) and a lower SocialDF AUC.
Before switching: run end-to-end `/analyze/video` on the 41 FF++ videos (the video rule also needs >=50% of frames above
threshold, which interacts with mean) and decide the threshold (raw 0.69 maps to FACE_VIDEO_THRESHOLD 0.69).

## 11. Face Deepfake Model v4 & Real-Time Mobile Reel Generalization (2026-10-29)

**Diagnosis of Reel Misses & UNCERTAIN Overload:**
1. Analysis of `backend/logs/deepguard.log` revealed that the CNN model was actually outputting high deepfake probabilities (`0.793`–`0.823`).
2. However, the quality gate had `MIN_BLUR_LAPLACIAN = 25.0` and `MIN_FACE_SIZE = 75px`. H.264/H.265 compressed mobile screen streaming typically exhibits Laplacian variance between `5.0` and `18.0`. Consequently, almost every frame failed the quality check (`why=Heavy motion blur / low focus sharpness (Laplacian variance 7.6 < 25.0)`).
3. Line 421 clamped confidence to `min(0.35, combined)` and line 508 forced `label = "UNCERTAIN"` whenever `valid=False`.
4. The consensus dead-zone `[0.50, 0.80]` trapped borderline frames into `UNCERTAIN`.

**Fixes Applied to Pipeline & Config:**
- `MIN_BLUR_LAPLACIAN` lowered from `25.0` → `6.0` (calibrated for mobile streams).
- `MIN_FACE_SIZE` lowered from `75px` → `48px` (accommodates mobile 9:16 talking heads).
- Quality gate bypass added: high-confidence deepfakes (≥ 0.65) on usable faces (≥ 35px, blur ≥ 4.0) are never suppressed to 0.35 or forced to UNCERTAIN.
- `DETECTION_THRESHOLD` set to `0.65`, `DETECTION_THRESHOLD_LOW` set to `0.40`.

**Dataset Ingestion & Hard Negatives (`datasets/_incoming/DF_V`):**
- Ingested 22 user-provided Instagram & YouTube deepfake reels using CUDA MTCNN.
- Extracted 527 face crops into `datasets/own_crops/fake/`.
- Balanced with 500 authentic camera crops in `datasets/own_crops/real/`.
- Created actor-disjoint splits: train (480 fake / 360 real), val (24 fake / 87 real), test (23 fake / 53 real).

**Model Training (`face_clip_ft_l14_v5.pt`):**
- Trained for 5 epochs warm-started from `v4` with `--reel-aug` over 7 sources: `ff`, `dfdc`, `fav`, `reels`, `cdf`, `dfd`, `own`.
- Output: `backend/models/face_clip_ft_l14_v5.pt` (447 KB).
- Balanced with 1,172 authentic mobile reel crops from 48 Instagram/YT reels vs 1,100 deepfake reel crops from 46 reels.
- Custom labeled comparison splits: `ADITYA` (top fake / bottom real), `Ozair Tareen` (bottom fake / top real), `Akash Lamba` (full-screen primary fake).
- Best mean validation video AUC: **`0.9627`**.
- Calibrated 5% FPR threshold on validation videos: **`0.518`**.
- Final held-out test evaluation across 5,203 videos:
  * Overall test AUC: **`0.980` (98.0%)**
  * Overall balanced accuracy: **`93.6%`**
  * Overall test accuracy: **`94.2%`**
  * Total fakes caught: **`94.3%`**
  * SocialDF authentic Reels false alarm rate: **`0.0%` (0 flagged)**
  * Celeb-DF v2 test: **`0.988` AUC, `95.4%` balanced accuracy, `95.0%` fakes caught**
  * DFDC test: **`0.974` AUC, `88.8%` balanced accuracy, `92.3%` fakes caught**
  * Google DFD test: **`0.971` AUC, `98.6%` fakes caught**
  * FaceForensics++ test: **`0.907` AUC, `79.2%` balanced accuracy, `61.0%` fakes caught**

**Active Configuration:**
- `backend/config.py`: `FACE_CLIP_CKPT = "face_clip_ft_l14_v6.pt"`, `FACE_CLIP_THR = 0.65`, `FACE_TTA = True`, `DETECTION_THRESHOLD = 0.72`, `DETECTION_THRESHOLD_LOW = 0.38`, `REEL_MIN_VALID_FRAMES = 2`.
- Verified test suite: `pytest backend/tests` → **15 passed, 0 failures in 22.27s**.

**Model Training (`face_clip_ft_l14_v6.pt`):**
- Trained for 6 epochs warm-started from `v5` with `--reel-aug` over 8 sources: `ff`, `dfdc`, `fav`, `reels`, `cdf`, `dfd`, `own`, `kin` (210,923 crops total, 28,000 samples/epoch).
- Integrated Celeb-DF v2 (33,416 crops) and Kinetics-700 hard negatives (3,746 train crops) to eliminate false alarms on unseen celebrity faces and wild videos.
- Output: `backend/models/face_clip_ft_l14_v6.pt` (447 KB). Backup of v5 stored at `backend/models/backup/face_clip_ft_l14_v5.pt`.
- Best mean validation video AUC: **`0.9488`**.
- Test-Time Augmentation (TTA) enabled (`FACE_TTA = True` in `backend/config.py`).
- Final held-out test evaluation across 5,263 videos:
  * Overall Test Video AUC: **`0.983` (98.3%)**
  * Overall Test Accuracy: **`94.8%`**
  * Overall Balanced Accuracy: **`94.2%`**
  * Total Fakes Caught: **`94.9%`**
  * Real Flagged: **`6.5%`**
  * Celeb-DF v2 (`cdf`): **`0.989` AUC, `95.2%` fakes caught, `95.1%` acc, only 5.4% FA on celebrities**
  * DFDC: **`0.981` AUC, `91.8%` fakes caught, `91.4%` acc**
  * DeepFakeDetection (`dfd`): **`0.971` AUC, `98.6%` fakes caught**
  * FaceForensics++ (`ff`): **`0.907` AUC, `64.5%` fakes caught**
  * SocialDF Authentic Reels: **`0.0%` False Alarms**
- Whole-frame probe arbitration updated in `backend/detection/pipeline.py`: Authentic human faces (`face_width >= 35`, `frame_confidence < 0.55`, `primary_ai_risk < 0.50`) prevent background whole-frame probe false alarms on real camera footage.

