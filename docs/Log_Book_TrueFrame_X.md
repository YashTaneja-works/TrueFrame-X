# Capstone Project Log Book (Weeks 1 to 15)

**Department:** Computer Engineering  
**Program:** B.Tech in Computer Engineering  
**Semester:** 7th  
**Title of the Project:** TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms  
**Name of the Faculty Mentor:** Dr. Naziya Hussain  

---

### Student Details
| Student | Name | Roll No. | SAP ID |
| :--- | :--- | :--- | :--- |
| **Student 1** | Yash Taneja | B328 | 70022300516 |
| **Student 2** | Pravesh Jain | B329 | 70022300529 |
| **Student 3** | Harshit Jain | B309 | 70022300445 |

---

## 📝 Weekly Log Book Entries (Weeks 1 – 15)

---

### **Week 1**
* **From:** 13/07/26 **to** 18/07/26
* **Date of Reporting:** 18/07/2026
* **Work carried out:**  
  Finalized TrueFrame-X project requirements and reviewed the proposed multi-modal architecture. Set up the development environment (PyTorch, TensorFlow, OpenCV, FastAPI), directory structure, and baseline library dependencies for model implementation.

---

### **Week 2**
* **From:** 20/07/26 **to** 25/07/26
* **Date of Reporting:** 25/07/2026
* **Work carried out:**  
  Conducted an extensive literature review of 30 research papers on deepfake detection. Categorized existing methodologies into visual spatial, frequency domain, temporal, audio, multi-modal fusion, and explainable AI (XAI) frameworks.

---

### **Week 3**
* **From:** 27/07/26 **to** 01/08/26
* **Date of Reporting:** 01/08/2026
* **Work carried out:**  
  Compiled the IEEE-format Literature Review paper and created the Review 1 presentation deck. Evaluated deepfake datasets (FaceForensics++, DFDC, Celeb-DF v2) and justified selecting Celeb-DF v2 for baseline visual training.

---

### **Week 4**
* **From:** 03/08/26 **to** 08/08/26
* **Date of Reporting:** 08/08/2026
* **Work carried out:**  
  Designed the spatial feature extraction branch using EfficientNet-B4. Preprocessed Celeb-DF v2 video frames by extracting face bounding boxes using MTCNN and normalizing spatial image inputs.

---

### **Week 5**
* **From:** 10/08/26 **to** 15/08/26
* **Date of Reporting:** 15/08/2026
* **Work carried out:**  
  Implemented the 2D-FFT (Fast Fourier Transform) frequency analysis branch to capture high-frequency spectral artifacts and grid anomalies left behind by GAN/Diffusion synthesis models.

---

### **Week 6**
* **From:** 17/08/26 **to** 22/08/26
* **Date of Reporting:** 22/08/2026
* **Work carried out:**  
  Developed the audio detection pipeline by extracting Mel-spectrograms from video audio tracks using Librosa and training a 2D-CNN classifier to identify synthetic voice cloning patterns.

---

### **Week 7**
* **From:** 24/08/26 **to** 29/08/26
* **Date of Reporting:** 29/08/2026
* **Work carried out:**  
  Implemented the late-fusion ensemble mechanism to aggregate prediction probabilities from the Spatial, Frequency, and Audio branches into a unified authenticity score.

---

### **Week 8**
* **From:** 31/08/26 **to** 05/09/26
* **Date of Reporting:** 05/09/2026
* **Work carried out:**  
  Integrated Grad-CAM (Gradient-weighted Class Activation Mapping) to generate visual heatmaps explaining the spatial regions contributing to a "Fake" prediction for model transparency.

---

### **Week 9**
* **From:** 07/09/26 **to** 12/09/26
* **Date of Reporting:** 12/09/2026
* **Work carried out:**  
  Built the backend REST API using FastAPI to serve model inference endpoints and integrated an asynchronous SQLite database for logging detection history and confidence metrics.

---

### **Week 10**
* **From:** 14/09/26 **to** 19/09/26
* **Date of Reporting:** 19/09/2026
* **Work carried out:**  
  Developed the Flutter mobile application frontend interface and React web dashboard. Configured platform channels, background service handlers, and verified local device connectivity.

---

### **Week 11**
* **From:** 21/09/26 **to** 26/09/26
* **Date of Reporting:** 26/09/2026
* **Work carried out:**  
  Benchmarked baseline models against cross-dataset validation sets (FaceForensics++ and DFDC), identifying cross-domain generalization drop-offs. Researched foundation model architectures and initiated fine-tuning of OpenAI CLIP ViT-L/14 with contrastive visual representations to enhance detection robustness on facial swaps and boundary artifacts.

---

### **Week 12**
* **From:** 28/09/26 **to** 03/10/26
* **Date of Reporting:** 03/10/2026
* **Work carried out:**  
  Addressed the emerging challenge of fully AI-generated/diffusion synthetic video (Sora, Kling, Runway Gen-2). Integrated the Indian-contextual Kahani AI video dataset, trained a high-precision linear probe on frozen ViT-L/14 visual tokens, and achieved 0.9959 ROC-AUC in distinguishing authentic camera footage from AI-generated media.

---

### **Week 13**
* **From:** 05/10/26 **to** 10/10/26
* **Date of Reporting:** 10/10/2026
* **Work carried out:**  
  Engineered the real-time background Android screen monitoring architecture using Android `MediaProjection` and Flutter Platform Channels. Implemented an adaptive frame sampling policy (1 frame/sec baseline, dynamically bursting on user interaction/scroll events) to optimize mobile battery life and prevent device thermal throttling.

---

### **Week 14**
* **From:** 12/10/26 **to** 17/10/26
* **Date of Reporting:** 17/10/2026
* **Work carried out:**  
  Built the unified dual-detector backend orchestration in FastAPI, integrating dynamic routing for face deepfake analysis and AI video detection (`face_enabled`, `ai_enabled`). Upgraded the React forensic web dashboard with live threat telemetry, historical audit logs, confidence distribution charts, and a continuous user feedback loop for active learning.

---

### **Week 15**
* **From:** 19/10/26 **to** 24/10/26
* **Date of Reporting:** 24/10/2026
* **Work carried out:**  
  Enhanced the Flutter mobile app with an interactive Detection Target selector (Both / Face Deepfakes / AI Video) across Live Monitoring, Image Scan, and Video Analyzer tabs. Compiled the comprehensive 53-page Capstone Black Book report adhering strictly to NMIMS MPSTME formatting guidelines. Deployed the backend on local CUDA hardware with secure public ngrok tunneling, and conducted end-to-end practice rehearsal runs ahead of internal and external project evaluations.

---

## 📌 Mid-Semester & Final Progress Sign-Off

| Review Milestone | Status | Mentor Remarks | Mentor Signature | Date |
| :--- | :--- | :--- | :--- | :--- |
| **Review 1** (Literature Review & Scope) | Completed | Approved baseline scope and dataset selection. | ____________________ | ___/___/2026 |
| **Review 2** (Architecture & Model Dev) | Completed | Good progress on multi-modal feature extraction. | ____________________ | ___/___/2026 |
| **Review 3** (Integration & Testing) | Completed | Mobile capture & dual-detector pipeline validated. | ____________________ | ___/___/2026 |
| **Final Practice Demo** (Report & System Demo) | Ready | 53-page Black Book compiled; full pipeline functional. | ____________________ | ___/___/2026 |

<br>

**Faculty Mentor:** Dr. Naziya Hussain  
**Signature:** ___________________________ &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; **Date:** ___________________________
