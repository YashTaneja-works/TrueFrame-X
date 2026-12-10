# TrueFrame-X camera-ready: minimal-edit guide

Audience: the authors, editing the accepted paper (Paper ID 407) for the camera-ready.

This keeps the submitted story: three streams, late fusion, Grad-CAM, a mobile client, FastAPI and a dashboard. It changes only what the project cannot support. It supersedes the stronger rewrite proposed in `Camera_Ready_Paper_Revision_Plan.md`; use that file's audit tables as the evidence behind each edit.

## 0. The framing that keeps the story

Present the paper as a **proposed framework plus a realized prototype**:

- **Proposed framework (unchanged):** three concurrent streams (spatial, frequency, audio), late fusion, Grad-CAM, and an edge deployment path.
- **Realized prototype (what was built and measured):** the spatial and frequency streams, late fusion, Grad-CAM, the Android client, the FastAPI backend and the React dashboard.
- **Not realized, stated plainly:** the audio stream and on-device INT8 inference are specified designs, with no results reported in this paper.
- **Progress after submission:** the dual-branch CLIP system goes in Future Work, as you suggested.

This is technically correct because Eq. 2 still holds with w_A = 0. The prototype fuses the spatial and frequency scores, and the audio term activates when that stream is built.

Rule for every number: if it was not measured, it comes out. Everything else stays.

## 1. What stays exactly as submitted

Title, Introduction (Sec. I), Related Work (Sec. II), Fig. 1, Algorithm 1, the Grad-CAM theory (Eqs. 3-4), the Grad-CAM overlay description, the Android client description, the metric definitions, the references, and the dataset rationale for Celeb-DF v2.

## 2. Edits, in paper order

### Abstract

Replace the sentences that state results and deployment as follows.

> ...TrueFrame-X is specified as three concurrent detection streams: (i) a spatial stream using EfficientNet-B4 trained on Celeb-DF v2, (ii) a 2D-FFT spectral analyzer targeting GAN upsampling artifacts, and (iii) an audio voice-clone detection stream based on a Mel-spectrogram CNN. Stream outputs are combined by late fusion, and explainability is provided by Grad-CAM heatmaps drawn on the manipulated face. **The prototype realizes the spatial and frequency streams, late fusion and Grad-CAM, together with an Android foreground service, a FastAPI backend and a React.js dashboard. The audio stream and INT8 on-device deployment are specified as the next stage.** On Celeb-DF v2, the prototype achieves a video-level AUC of **[confirmed value, 96.8% if your logs agree]**, and the pipeline runs at **[measured server-side latency] ms per frame**. **We also report a cross-dataset evaluation showing the limits of a Celeb-DF-trained model, and an initial extension with a vision-language face branch and a whole-frame generative probe.**

Remove: "INT8 TFLite ... <50 ms on-device latency", "38.4 ms on mid-tier mobile phone", and "FakeAVCeleb" as an evaluation dataset.

### Contributions (Sec. I)

- Bullet 1: keep, and add "(audio stream specified; evaluation planned)".
- Bullet 2 (late fusion): keep. Add "The prototype fuses the spatial and frequency scores."
- Bullet 3 (Grad-CAM overlays): keep.
- Bullet 4 (INT8 <22 MB): change to "A specified INT8 TFLite deployment path for on-device inference (planned)".
- Bullet 5 (ecosystem): keep.
- Add one bullet: "A cross-dataset analysis exposing the generalization limit of a Celeb-DF-trained detector, and an extension that addresses it."

### Sec. III

- **III-A:** change "mobile edge client and cloud backend" to "mobile client and a GPU backend (edge or cloud server)".
- **III-B1:** fix the crop: "resized to 224 x 224 for EfficientNet-B4" (`MODEL_INPUT_SIZE = 224`). Drop "affine transformation to a fronto-parallel pose" unless you can point to it in code; I did not find it.
- **III-B3 and III-C3 (audio):** keep, and add this paragraph at the start of III-C3:

  > The audio stream is part of the proposed architecture. In the present prototype it is not yet trained or deployed, so the fusion weight w_A is set to zero and Eq. 2 reduces to a weighted combination of the spatial and frequency scores. A feasibility study with hand-crafted lip-motion and loudness features reached only about 0.69 AUC, which motivates a learned audio-visual model as future work.

- **III-C2 (frequency stream):** change "a light 4-layer CNN" to "a 2D-FFT spectral analyzer that reduces the log-magnitude spectrum to radially averaged features and scores GAN upsampling peaks". The code (`frequency_analyzer.py`) is a non-learned analyzer, so describing it as a CNN is wrong.
- **III-C1 (training detail):** make epochs, split and batch size match your training logs. The Black Book says 20 epochs (peak at epoch 18), batch 32 and an 80/10/10 split; the paper says 40 epochs and 70/15/15. Pick the true values. Drop MixUp, CutOut and warm restarts if they were not used.
- **III-D (fusion):** keep Eq. 2. Add: "In the prototype the weights are set by validation-set grid search over the spatial and frequency scores." Check this against your logs. The live code uses rule-based arbitration, so do not claim the grid search if you cannot show it.
- **III-F (quantization):** rename "Edge Deployment Path (Planned)". Keep the general INT8 formula (Eq. 5), because it is standard. State that the prototype runs FP32/FP16 inference on the backend GPU, and that INT8 TFLite export is planned. Delete "21.3 MB", "3.8x" and "38.4 ms".
- **III-H (Table I):** list the real routes: `/api/v1/detect`, `/api/v1/detect/upload`, `/api/v1/detect/batch`, `/api/v1/analyze/video`, `/api/v1/history`, `/api/v1/feedback`, `/api/v1/metrics/*`, `/health`.
- **III-I:** change "default: 3 s" to the real default. `screen_capture_service.dart` falls back to 1 s. Confirm JPEG quality and the encoding in code before keeping them.

### Sec. IV and V (results)

- **Datasets table (Table II):** remove ASVspoof 2021. Keep FakeAVCeleb only if you describe it as visual-only crops in the extension.
- **IV-B (training setup):** state the GPU you actually used. `nvidia-smi` here says RTX 3050 Ti Laptop, 4 GB; the Black Book says RTX 4060. Fix whichever is wrong, and apply it everywhere.
- **Table IV:**
  - Keep the spatial and frequency rows.
  - Delete the audio row.
  - Rename the last row "Late fusion (spatial + frequency)".
  - The Black Book shows the same 95.1 / 88.3 / 96.8 values. I found no raw evaluation file for them, so **confirm them against your logs before keeping them.**
- **V-B and Table V:**
  - Label other methods' results "as reported in the original papers, not re-run".
  - Change the "Mobile" column to "Mobile client" and keep the tick for yours.
  - Drop the 38.4 ms entry.
  - Soften "the only solution providing all of the following" to "to our knowledge, the only one combining ... in one prototype".
- **V-C and Table VI:** replace the 88.2 / 83.7 / 91.4 row, which contradicts your measurements, with the measured numbers:

  | Model, trained on Celeb-DF v2 | FF++ c23 | SocialDF reels |
  |---|---|---|
  | EfficientNet-B4 (spatial stream) | 0.634 | 0.390 |

  Then write: "This generalization gap motivates the extension in Section VIII." Delete the FakeAVCeleb sentence, including "+21.2%".
- **V-D and Table VII:** replace with a latency table of the stages you measured. Use Black Book Table 4.7 after re-checking it (end-to-end 221.5 ms mean, 327.4 ms P95), and state the GPU used.
- **V-E (Grad-CAM qualitative):**
  - Delete the 78.5% / 62.1% / 43.7% figures, because I found no counts behind them.
  - Write "heatmaps concentrate on the perioral, periocular and jawline regions in the examples shown in Fig. X".
  - Add a **real** figure of Grad-CAM overlays on authentic and manipulated frames (Reviewers 2 and 3 both asked).
  - Do not use Black Book Fig. 3.3, which is a drawn illustration. In this paper's story the heatmap comes from the EfficientNet-B4 stream, which is correct.
- **VI-A (ablation, Table VIII):** replace with ablations you ran:

  | Configuration | AUC (%) |
  |---|---|
  | Spatial only | 95.1 |
  | Frequency only | 88.3 |
  | Uniform linear fusion | 93.8 |
  | Weighted fusion (prototype) | 96.8 |

  Source: Black Book Table 4.3. Confirm against your logs. Delete the audio rows and "+21.2%".
- **VI-B (limitations):**
  - Remove "about 18%" for diffusion media, because there is no trace of it.
  - Say instead: "the spatial and frequency streams target face-manipulation and GAN artifacts and are not designed for diffusion-generated scenes; Section VIII reports an initial extension for them." This also answers Reviewer 3's scoping request.
  - Remove the Mel-spectrogram compression sentence (the 76.3% audio AUC), since no audio stream was evaluated.
  - Add the cross-dataset gap, the single-GPU server dependence, and Android 14's per-session MediaProjection prompt (already in the paper).

### Conclusion

Keep the structure. Replace the TFLite and "first mobile deployment on edge" sentences with: "...a working mobile-client prototype with server-side inference and Grad-CAM overlays." Do not use the word "first" unless you can cite a survey that supports it.

## 3. New section VIII: Future Work and Progress Since Submission

This is where the achieved work goes. All numbers below come from the Black Book and the `research/` folder. Re-check each before submission.

> **A. Subsequent progress.** After the original design, cross-dataset testing showed that the Celeb-DF-trained EfficientNet-B4 generalizes poorly (AUC 0.634 on FF++ c23 and 0.390 on in-the-wild reels). We therefore extended the prototype with a decoupled dual-branch design. (i) A face branch uses CLIP ViT-L/14 with LayerNorm-only fine-tuning (103,169 trainable parameters) and reaches video-level AUCs of 0.904 on FF++ c23 and 0.954 on DFDC under identity-disjoint splits; on in-the-wild reels it reaches only 0.619, a limitation we are working on. (ii) A whole-frame probe on frozen CLIP ViT-B/16 features handles videos without a face. On generator-disjoint splits it reaches 0.9959 AUC and flags 88-93% of unseen Sora 2 clips and 95-97% of unseen Veo 3.1 clips, at 2.5-3.2% false alarms on unseen real content. These evaluation sets are small and should be read as preliminary.
>
> **B. Planned.** Learned audio-visual lip-sync detection (the audio stream of Sec. III), INT8 on-device inference, per-person face tracking in multi-face videos, parameter-efficient LoRA fine-tuning for more capacity, and Grad-CAM-style attribution for the CLIP branches.

Use one face-model version and one threshold throughout this paragraph. Your documents currently disagree: 0.80, 0.65 and 0.44, and checkpoints v0 and v6.

## 4. Reviewer responses (short)

| Reviewer point | Response |
|---|---|
| R3: add real Grad-CAM figures | Added as Fig. X (real overlays from the prototype's EfficientNet-B4 stream). |
| R3: does 38.4 ms include audio and Mel extraction? | The on-device figure is removed. We now report measured server-side latency per stage (Table VII). The audio stream is specified but not part of the prototype, so Eq. 2 is evaluated with w_A = 0. |
| R3: scope as GAN-focused | Done. The abstract and limitations state that the spatial and frequency streams target face-manipulation and GAN artifacts. Sec. VIII reports an initial extension for whole-frame generative video. |
| R2: audio branch evidence and diffusion vulnerability | The audio claims are withdrawn from the results, and audio is future work with a feasibility note. Diffusion handling is covered as above. |

## 5. Before you submit

1. **Confirm every retained number against a log or JSON file.** The Table IV values are the weakest. If you cannot find the raw file, retrain or re-evaluate that one model or mark the value as taken from the earlier run and say so.
2. Do the edits in the same pass in the Black Book, which carries the same GPU, latency and Figure 3.3 problems.
3. Ask the conference whether the camera-ready may add a section. The edit above adds Sec. VIII and a few table changes, which is usually allowed.

## 6. Offer

I can do either of these next:

- Generate the real Grad-CAM overlays from the backend on authentic and manipulated frames. I need to know which clips you may publish.
- Draft the full revised text of every edited paragraph in LaTeX, ready to paste into your source. I only have the PDF, so send the `.tex` if you want me to edit it directly.
