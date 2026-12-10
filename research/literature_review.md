# Literature Review — DeepGuard Capstone Project

## Real-Time AI-Generated Media Detection System for Mobile Social Media Content

---

## 1. Introduction to Deepfake Technology

Deepfake technology refers to synthetic media—particularly video and audio—generated using deep learning models such as Generative Adversarial Networks (GANs) and diffusion models. The term "deepfake" originates from a combination of "deep learning" and "fake." Since the release of landmark GAN architectures (Goodfellow et al., 2014), the quality and accessibility of synthetic media generation has accelerated dramatically.

The proliferation of deepfake content on social media platforms presents a significant threat to:
- **Information integrity** — fabricated news, political disinformation
- **Personal reputation** — non-consensual face-swapped videos
- **Financial fraud** — synthetic audio/video impersonation
- **Social trust** — erosion of confidence in video authenticity

---

## 2. Deepfake Generation Techniques

### 2.1 Face-Swapping (Identity Manipulation)
The earliest and most prevalent category. Methods include:

- **DeepFaceLab (DFL)** — encoder-decoder architecture with shared latent space
- **FaceSwap** — open-source landmark-based face replacement
- **SimSwap** (Chen et al., 2020) — identity-preserving face swapping via attribute-preserving network
- **InsightFace** — ArcFace-based high-fidelity face synthesis

### 2.2 Face Re-enactment (Expression Manipulation)
- **Face2Face** (Thies et al., 2016) — real-time facial expression transfer between video sequences
- **NeuralTextures** (Thies et al., 2019) — neural rendering for photorealistic face re-enactment
- **First Order Motion Model** (Siarohin et al., 2019) — keypoint-based self-supervised motion transfer

### 2.3 Generative Adversarial Networks (GANs)
- **ProGAN** — progressive growing for high-resolution synthesis (Karras et al., 2018)
- **StyleGAN/StyleGAN2/StyleGAN3** — style-based generator producing photorealistic faces (Karras et al., 2019, 2020, 2021)
- **CycleGAN** — unpaired image-to-image translation for identity manipulation

### 2.4 Diffusion Models (Emerging Threat)
- **DALL-E 2, Stable Diffusion, Midjourney** — text-to-image generation with photorealistic output
- **Sora (OpenAI)** — text-to-video synthesis posing new detection challenges
- **DiffSwap** — diffusion-based face swapping with improved consistency

---

## 3. Deepfake Detection: Traditional Methods

### 3.1 Frequency Domain Analysis
- Analyzing DCT (Discrete Cosine Transform) artifacts introduced by GAN generation
- Frank et al. (2020) demonstrated that GAN-generated images leave spectral signatures detectable in the frequency domain
- **Limitation**: Robust to lossy compression (JPEG/H.264) common in social media

### 3.2 Facial Landmark Inconsistencies
- Detecting irregular blinking patterns (Li et al., 2018)
- Analyzing lip-sync mismatch between audio and video
- Head pose estimation and inconsistency detection

### 3.3 Physiological Signal Analysis
- Detecting absence of photoplethysmographic (PPG) signals in synthetic videos
- GAN-generated faces lack realistic blood flow patterns under skin
- **Limitation**: Requires high-resolution video, fails on compressed social media content

### 3.4 Compression Artifact Analysis
- Social media platforms apply aggressive H.264/H.265 compression to uploaded videos
- Wang et al. (2020) — DFDC challenge highlighted failures of existing detectors on compressed content

---

## 4. Deep Learning-Based Detection Methods

### 4.1 CNN-Based Approaches

**MesoNet** (Afchar et al., 2018)
- Shallow CNN (Meso-4, MesoInception-4) designed for mesoscopic properties
- Fast inference, low accuracy on challenging datasets

**XceptionNet** (Chollet, 2017; Rossler et al., 2019)
- Depthwise separable convolutions applied to FaceForensics++ detection
- Achieved 99.26% accuracy on high-quality FaceForensics++ but dropped to ~65% on heavily compressed videos

**EfficientNet** (Tan & Le, 2019)
- Compound scaling of width, depth, and resolution
- EfficientNet-B4 achieves state-of-the-art on multiple detection benchmarks
- Superior accuracy-to-parameter ratio

### 4.2 Transformer-Based Approaches

**BERT for Video** and **ViT-based detectors** (Shao et al., 2021)
- Self-attention mechanisms for temporal consistency analysis
- High accuracy but computationally expensive for mobile deployment

**M2TR** (Wang et al., 2022)
- Multi-modal multi-scale transformer for deepfake detection
- Achieves 91%+ AUC on Celeb-DF v2

### 4.3 Temporal/Video-Level Detectors

**RNN/LSTM-based temporal analysis** (Güera & Delp, 2018)
- CNN feature extraction + LSTM for temporal inconsistency detection
- Cannot analyze single frames

**Two-Stream Networks**
- Combining spatial and temporal stream analysis
- Better capture of optical flow discontinuities in deepfakes

---

## 5. Key Datasets

### 5.1 FaceForensics++ (FF++)
- Rossler et al., ICCV 2019
- 1,000 original + 4,000 manipulated videos using 4 methods (Deepfakes, Face2Face, FaceSwap, NeuralTextures)
- Most widely used benchmark
- Limitation: manipulations are older generation; modern deepfakes are harder

### 5.2 Celeb-DF v2 (Our Dataset)
- Li et al., CVPR 2020
- 590 real celebrity videos + 5,639 synthesized deepfake videos
- Higher realism than FF++
- Specifically designed to be more challenging (better lighting, resolution)
- Standard AUC benchmark: ~73-93% depending on method

### 5.3 DFDC (DeepFake Detection Challenge)
- Facebook AI, 2020
- ~470 GB, largest public dataset
- 128,154 videos from 3,426 actors
- Most realistic in-the-wild conditions

### 5.4 WildDeepfake
- Zi et al. (2020)
- 7,314 real and deepfake clips collected from the internet
- Tests detector robustness to unknown manipulation methods

---

## 6. Existing Deepfake Detection Systems

### 6.1 FakeCatcher (Intel)
- Real-time deepfake detector analyzing biological signals (PPG)
- Detects absence of natural blood flow patterns
- Limitation: requires high-resolution, uncompressed video streams
- Not mobile-optimized

### 6.2 Microsoft Video Authenticator
- Analyzes facial blending boundaries at pixel level
- Confidence score output
- Web/cloud-based, requires manual upload

### 6.3 Sensity AI
- Enterprise-grade deepfake detection API
- Paid service, not accessible for individual users
- No real-time capability for mobile social media

### 6.4 Deepware Scanner
- Mobile app for deepfake video detection
- Requires manual video upload and analysis
- No real-time passive monitoring
- Limited to complete video files, not stream frames

---

## 7. Research Gaps Identified

The comprehensive literature review reveals the following critical gaps that motivate this research:

| Gap | Description |
|---|---|
| **No Real-Time Mobile Detection** | All current systems require manual video upload; none passively monitor mobile social media consumption |
| **Social Media Optimization** | Existing detectors perform poorly on JPEG/H.264 compressed short-form video content (TikTok, Reels, Shorts) |
| **No Overlay Warning System** | No system provides on-screen warnings while users are actively scrolling content |
| **Desktop-Centric Design** | All significant solutions target desktop/server environments, not mobile users |
| **Batch Processing Only** | Systems analyze complete videos, not individual frames in real-time streams |
| **Passive User Experience** | Users must actively seek verification; no proactive, continuous protection |
| **Edge-Cloud Hybrid Architecture** | No lightweight mobile-edge-cloud pipeline optimized for mobile constraints |

---

## 8. Proposed Solution Positioning

DeepGuard addresses all identified gaps through:

1. **Mobile-First Architecture** — Flutter app with persistent background monitoring
2. **Frame-Level Real-Time Analysis** — 2-3 FPS sampling via MediaProjection API
3. **Edge-Assisted Inference** — Lightweight frontend + powerful backend inference
4. **Compressed Media Handling** — Training includes JPEG compression augmentation
5. **Proactive Overlay Alerts** — Android system overlay warning during browsing
6. **No Manual Intervention** — Fully automated detection pipeline

---

## 9. Key References

1. Goodfellow, I. et al. (2014). "Generative Adversarial Nets." NeurIPS.
2. Rossler, A. et al. (2019). "FaceForensics++: Learning to Detect Manipulated Facial Images." ICCV.
3. Li, Y. et al. (2020). "Celeb-DF: A Large-Scale Challenging Dataset for DeepFake Forensics." CVPR.
4. Tan, M. & Le, Q.V. (2019). "EfficientNet: Rethinking Model Scaling for CNNs." ICML.
5. Afchar, D. et al. (2018). "MesoNet: a Compact Facial Video Forgery Detection Network." IEEE WIFS.
6. Thies, J. et al. (2016). "Face2Face: Real-time Face Capture and Reenactment." CVPR.
7. Guera, D. & Delp, E. (2018). "Deepfake Video Detection Using Recurrent Neural Networks." AVSS.
8. Tolosana, R. et al. (2020). "Deepfakes and Beyond: A Survey of Face Manipulation." Information Fusion.
9. Wang, S. et al. (2020). "CNN-generated images are surprisingly easy to spot...for now." CVPR.
10. Zhang, K. et al. (2016). "Joint Face Detection and Alignment Using Multi-task Cascaded CNNs." IEEE SPL.
11. Selvaraju, R. et al. (2017). "Grad-CAM: Visual Explanations from Deep Networks via Gradient-based Localization." ICCV.
12. Dolhansky, B. et al. (2020). "The DeepFake Detection Challenge (DFDC) Dataset." arXiv.
