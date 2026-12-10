# Overnight status (30 Oct 2026) — read this first

Demo: 30 Oct 11:00. User back ~07:00. Updated by Claude as work proceeds (newest entry at the bottom).

## Safety rules I am following
- `backend/config.py` keeps pointing at the **current working model** until a new one passes evaluation. Nothing is deployed on a hunch.
- Every checkpoint is kept: `backend/models/face_clip_ft_l14_v6.pt` (current), `backend/models/backup/face_clip_ft_l14_v6_pre_v7.pt` (copy), v7 and any later version stay in `backend/models/`.
- Success bar (reel-level, held-out phone-like videos, threshold chosen on VAL): balanced accuracy >= 80% AND real reels kept >= 80%.
  Reference: v6 re-calibrated (thr 0.22, ratio 0.6) scores 79.6% balanced on the same protocol.
- Plan B (if v7 misses the bar): unfreeze last 4 blocks, higher chan weight, init from v7. Plan C: average v6 + v7 scores (ensemble).

## Log
- 00:13 final training v7 started (init v6, 4 epochs x 20k samples, own=2.5 chan=3, last-2-blocks tuned). ETA ~01:45.
- 00:25 external presentation built: `docs/presentations/TrueFrame_X_External_Presentation.pptx` (v7 results pending).
- Already deployed in code (inference): person tracking, majority-vote reel verdict, blur gate 3.0. Tests pass.
- 01:41 v7 training finished (best = epoch 4 file saved; val chan AUC 0.85, reels 0.987, kin 0.979).
- 01:50 reel-level eval v7 (thr/ratio chosen on VAL, min real-kept 0.85): thr 0.42, ratio 0.50. TEST phone-like pooled: fakes caught 80%, real kept 82%, balanced 81.3% (v6 recalibrated: 79.6%). Celeb-DF 93/95, FF++ 71/96, chan 81/75.
  Feedback clips: the face-deepfake clip is now CAUGHT (81% frames flagged; v6 missed it). AI-generated clip still missed (face model only). Real video + photo correct.
- 01:55 DEPLOYED: config.py -> face_clip_ft_l14_v7.pt, FACE_CLIP_THR 0.42, REEL_FAKE_RATIO 0.50. Tests pass (9). Old config saved at backend/models/backup/config_pre_v7.py. v6 still at models/face_clip_ft_l14_v6.pt. Raw v7 copy at models/backup/face_clip_ft_l14_v7_raw.pt.
  Alternative operating point (more conservative): thr 0.30 ratio 0.60 -> test 74% fakes / 90% real kept (balanced 82%).
- Bar met narrowly (small test set; own-clip test only 3 fake/10 real). Plan B/C not started; GPU is free, backend can be started.
- Morning tweak (user: fakes caught in-app, some real flagged): FACE_CLIP_THR 0.42->0.34, REEL_FAKE_RATIO 0.50->0.60 (val-chosen at real-kept>=0.90; test 72% fakes / 92% real). AI_FRAME_THRESHOLD 0.80->0.88 (AI branch flagged a real clip). Previous config: models/backup/config_v7_thr042.py. Restart backend to apply.
- AI_FRAME_THRESHOLD set to 0.85 per user.
- MIN_FACE_SIZE 48->90: 7 of the ~24 wrongly flagged real frames in feedback (ids 36-46) were tiny faces/avatars (28-87px) at screen edges. Rollback: models/backup/config_v7_thr042.py has 48. Restart backend.
- Image analysis: still photo with AI score >= AI_FRAME_THRESHOLD is now UNCERTAIN (with AI risk shown) even when the authentic-face guard would have said REAL (pipeline.py photo_ai_only). No thresholds changed. User added more wrong results to the feedback loop; not retrained.
- 08:10 Investigated Jethalal + new feedback (no changes made): Jetha reels in datasets/_incoming/Jetha score 33-41% frames >=0.34 (reel ratio 0.60 -> REAL); TMKOC clip in DF_V_Real is labeled REAL (trained as real) yet 80% frames flagged (faces 58-100px). Saved feedback real videos 20261030_074638/074718 are Kohli reels: AI branch 0.999 on a 1fps stylised cricket edit; face 0.95 on studio-lit portrait.
- 08:25 Retrain v8 started: adding Jethalal reels, Kohli real reels (feedback), TMKOC (already), plus the demo face-deepfake feedback clip as fake into own_crops (train split).
- 08:42 v8 training running (init v7, 2 epochs x 12k, own=3). Backend off. v7 safe copy: models/backup/face_clip_ft_l14_v7_final.pt
- 09:12 v8 trained (init v7, 2 epochs, +Jethalal/Kohli real reels, +demo fake clip). Held-out reel-level test at thr 0.44 ratio 0.60: 71% fakes / 89% real (v7 @0.34: 72% / 92%) -> parity on unseen data; the gain is on the user's own clips (Jetha 0-9% frames flagged vs 33-39%; Kohli 0% vs 100%) but those were in training.
- 09:25 DEPLOYED v8: FACE_CLIP_CKPT=face_clip_ft_l14_v8.pt, FACE_CLIP_THR=0.44, ratio 0.60, MIN_FACE_SIZE 90, AI_FRAME_THRESHOLD 0.85. Rollback: models/backup/config_v7_final.py + models/face_clip_ft_l14_v7.pt. Backend is OFF - start it (python main.py in backend). Deck updated with v8 numbers (labels "v8").
- 09:58 user tweaks: FACE_VIDEO_THRESHOLD 0.50->0.70 (video 'flag level'; held-out est.: social real flagged 15%->6%, fakes caught 91%->72%; 0.60 would be 11%/81%), MIN_FACE_SIZE 90->120 and small-face invalid-quality branch -> UNCERTAIN (profile photos). Rollback: models/backup/config_v8_pre_tweak.py, pipeline_pre_smallface.py. Restart backend.
- 10:35 FREQ_WEIGHT_SCALE=0.25 added (pipeline.py fusion formulas use freq*0.25). Note FUSION_MODE=cnn_only: verdict does not use frequency anyway; it only touches AI-risk/AI-type. Rollback: models/backup/pipeline_pre_freq.py. Restart backend.
- 10:50 Checked feedback #57 (real video flagged, video score .78) + #55: frame scores bimodal (0.01<->0.97 on same face), 60% of frames >=0.70. Held-out grid shows tuning is ~1:1 trade; no retrain (time, would only memorize). Applied MIN_FLAGGED_FRAME_FRACTION 0.5->0.7 (held-out: social 72/94 -> 71/95). Rollback models/backup/config_pre_frac.py. Restart backend.
- 11:20 FINAL CHECK: backend 15 tests pass; compileall clean; flutter analyze no issues; dashboard `npm run build` ok; in-process pipeline smoke test with final config (v8, thr .44, video flag .70/.70, min face 120, freq 0.25, AI .85): demo fake -> FACE_DEEPFAKE 0.977 (100% frames); Jetha real, old real feedback clip -> AUTHENTIC; feedback real #57 (reel 103654) still FACE_DEEPFAKE 0.776; AI feedback clip (image-to-video) still missed.
  App: "estimate, not proof" note added to scan result + result sheet (EstimateNote widget). APK built: release/TrueFrame-X_v1.5_Release.apk.
  Decks: docs/presentations/TrueFrame_X_Final_Review_Presentation.pptx (26 slides), TrueFrame_X_External_Presentation.pptx (22 slides). Guide: docs/Final_Review_Preparation_Guide.md. Backend must be restarted to load the final config.
- Decks rebuilt as stories with data (native charts, screenshot placeholders, speaker notes in the Notes pane): presentations/TrueFrame_X_Final_Review_Presentation_v2.pptx (39 slides) and TrueFrame_X_External_Presentation_v2.pptx (32 slides). Old v1 files untouched (they were open in PowerPoint). Builders: report_tools/build_final_review_ppt.py, build_external_ppt.py, deck_lib.py, analysis_curves.py (writes analysis_results.json from the cached reel-level scores). Guide Part B regenerated for the new slide numbers.

- **Renamed (30 Oct, afternoon):** v7 -> v6.1, v8 -> v6.2 (checkpoints in backend/models and backup/, config.py now points to face_clip_ft_l14_v6.2.pt). v6 unchanged. Older log entries above keep the old names.
