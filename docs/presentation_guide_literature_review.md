# TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System

**Authors:** Yash Taneja, Pravesh Jain, Harshit Jain  
**Institution:** Department of Computer Engineering, SVKM's NMIMS, MPSTME, Shirpur, India

---

## 🎯 Purpose of this Document
This `README.md` serves as a presentation guide. It breaks down all the complex technical terms from our IEEE Literature Review into **simple, easy-to-understand concepts** so you can confidently present and explain them to any audience.

---

## 📖 Glossary: Understanding the Technical Terms from Scratch

Before diving into the literature review, here is a simplified explanation of every major technical term used in our project:

### 1. Generation Techniques (How Deepfakes are made)
* **GANs (Generative Adversarial Networks):** Imagine a counterfeiter (Generator) trying to make fake money, and a police officer (Discriminator) trying to catch the fakes. They train against each other until the counterfeiter makes perfectly realistic fakes. This is how early deepfakes were made.
* **Diffusion Models:** A newer AI technique (used in Midjourney, Sora). It starts with a screen of pure static noise and slowly "sculpts" or refines that noise step-by-step until it becomes a highly realistic, flawless image.

### 2. Visual AI Models (How we look at Images)
* **CNN (Convolutional Neural Network):** An AI specifically built to process images. It scans an image in small chunks to find patterns like edges, textures, and unnatural blending lines. 
  * *Examples:* **ResNet**, **EfficientNet**. We use **EfficientNet-B4** because it offers high accuracy without being too heavy for mobile phones.
* **ViT (Vision Transformer):** A newer AI approach that doesn't just scan small chunks, but looks at the *entire image at once* to understand the global context. (Very powerful, but heavily drains computer resources).

### 3. Frequency & Time Analysis
* **FFT / DCT (Fast Fourier Transform / Discrete Cosine Transform):** Think of this as taking an "X-ray" of an image. Instead of looking at pixels and colors (spatial domain), it looks at the hidden frequencies (waves). GANs often leave invisible, repetitive upsampling patterns that we can only see in the frequency domain.
* **LSTM (Long Short-Term Memory):** An AI that remembers the past. In video, we use it to track temporal (time-based) consistency across multiple frames. If a person blinks unnaturally fast or their head pose skips, the LSTM catches it.

### 4. Audio & Multi-Modal Analysis
* **Mel-Spectrogram:** A visual representation (a picture) of an audio clip's frequencies over time. We convert audio into this picture so an image-processing AI (CNN) can look for robotic or cloned voice patterns.
* **Multi-Modal AI:** An AI system that processes more than one type of data at the same time. Instead of just looking at the video (Visual) or just listening to the audio (Audio), it combines both to see if the lips match the words being spoken (Audio-Visual Fusion).

### 5. Explainability & Mobile Optimization
* **XAI (Explainable AI):** AI is often a "black-box" (it gives an answer, but doesn't explain why). XAI changes that.
* **Grad-CAM (Gradient-weighted Class Activation Mapping):** A type of XAI that generates a visual **heatmap** over the video frame. If the AI says a video is fake, Grad-CAM will highlight the exact area (like the jawline or eyes) in red to show *why* it thinks it's fake.
* **Edge AI / Quantization (INT8):** Running massive AI models on a cloud server is expensive and slow. "Edge AI" means running the AI directly on the edge device (the user's mobile phone). "Quantization" is the process of compressing a massive AI model by lowering its mathematical precision (from 32-bit to 8-bit integers) so it can fit on a smartphone without crashing it.

---

## 📌 1. Introduction & Motivation
* **The Threat:** The rise of GANs and Diffusion models has made creating hyper-realistic synthetic media highly accessible. This poses severe threats to digital security, political integrity, and personal privacy.
* **The Problem with Current Solutions:**
  * **Poor Generalization:** Models overfit (memorize) specific datasets and fail when tested on new, real-world deepfakes.
  * **Black-Box Operations:** Lack of explainability (XAI)—systems just say "Fake" without showing *why*.
  * **Cloud-dependency:** High computational costs make real-time mobile deployment impossible.

## 📚 2. Literature Review Breakdown
*We evaluated 30 high-impact research papers (2020–2026), classifying detection methods into these categories:*

1. **Spatial Representation (Visual):** Uses CNNs (like EfficientNet) to find visual blending artifacts. 
   * *Limitation: Fails on unseen datasets.*
2. **Frequency Domain:** Uses FFT to detect invisible GAN upsampling anomalies. 
   * *Limitation: Highly sensitive to video compression (like WhatsApp compression, which destroys frequencies).*
3. **Temporal Consistency:** Uses LSTMs to track jitter across frames. 
   * *Limitation: Extremely high latency; too slow for mobile.*
4. **Audio Deepfakes:** Analyzes spectrograms to detect synthetic speech.
5. **Multi-Modal (Audio-Visual):** The most robust approach, finding lip-sync dissonance. 
   * *Limitation: Heavy synchronization requirements.*
6. **Explainable AI (XAI):** Utilizing Grad-CAM to highlight exactly *where* the image is forged.
7. **Mobile/Edge AI:** Shows the critical need for compressed/quantized models for smartphones. *(Highly under-researched area).*

## 📊 3. Dataset Justification: Why Celeb-DF v2?
After comparing older datasets like FaceForensics++ (which has very obvious, bad fakes) and DFDC, we selected **Celeb-DF v2** for our visual training because:
* **Superior Quality:** It features highly refined, Hollywood-quality fakes with minimal obvious blending flaws.
* **Better Generalization:** Models trained on Celeb-DF generalize much better to real-world unseen deepfakes.

## 🔍 4. Key Research Gaps Identified (Crucial Presentation Point)
* **Visual-only Vulnerability:** Most systems ignore audio. A hacker could take a real video and just dub a cloned voice over it, completely bypassing visual detectors.
* **Lack of Transparency:** Binary outputs (Real/Fake) are not trustworthy enough for legal or forensic use. Users need visual proof.
* **Mobile AI Void:** Most state-of-the-art models require massive cloud GPUs, making on-device real-time detection on mobile impossible.

## 💡 5. Proposed Solution: TrueFrame-X
*To bridge these gaps, we propose TrueFrame-X, a mobile-first, multi-modal detection system:*
* **Mobile Ingestion:** Extracts the face and audio directly on the user's phone.
* **Multi-Branch Extraction:** 
  * Lightweight **EfficientNet-B4** (Checks the spatial/visual pixels)
  * **2D-FFT** (Checks the invisible frequencies)
  * **CNN on Mel-spectrograms** (Checks the audio)
* **Multi-Modal Fusion:** Combines all three checks together to make a final decision.
* **Explainability:** Generates a **Grad-CAM heatmap** on the mobile UI so the user clearly sees *why* it's a deepfake.

---

## 🚀 6. How to Run the Application (Interface Preview)

Since the AI models are not fully trained yet, you can still boot up the system to view the dashboard interface, test the backend API endpoints, and ensure your environment is working.

**Option 1: The Docker Way (Easiest)**
If you have Docker Desktop installed, open a terminal in the root directory and run:
```bash
docker-compose up --build
```
This will automatically build and start both the backend API (port 8000) and the web dashboard (port 3000).

**Option 2: The Local Way (Running Manually)**
If you want to run things directly on your machine without Docker:

1. **Start the Backend API:**
   Open a new terminal and run:
   ```cmd
   cd backend
   venv\Scripts\activate
   python main.py
   ```
   *(The backend API is now running at `http://localhost:8000`)*

2. **Start the Web Dashboard:**
   Open a second terminal and run:
   ```cmd
   cd dashboard
   npm run dev
   ```
   *(The interface is now running at `http://localhost:3000`)*

3. **Start the Android App (Flutter):**
   Open a third terminal window. Make sure you have an Android device connected via USB or an Android Emulator running, and run:
   ```cmd
   cd android_app
   flutter pub get
   flutter run
   ```
   *(This will compile and install the TrueFrame-X app onto your device)*

---
### 🎤 Presentation Tips for You
* **Slide 1-2:** Hook the audience with the threat of Deepfakes. Use the GAN/Diffusion simple explanation.
* **Slide 3-4:** Briefly cover the LR categories. Use the simple glossary terms to explain how AI looks at Spatial, Frequency, and Audio data.
* **Slide 5:** Highlight the "Research Gaps" (Explain that current AI is a black box and ignores audio/mobile).
* **Slide 6:** Introduce *TrueFrame-X*. Explain how it solves the gaps by combining all modes and running directly on the mobile edge.
* **Slide 7:** Explain Grad-CAM. Emphasize that showing the user a *heatmap* builds trust.
