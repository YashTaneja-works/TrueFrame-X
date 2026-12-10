# Project Progress Report – TrueFrame‑X

**Authors:** Yash Taneja, Pravesh Jain, Harshit Jain  
**Institution:** Department of Computer Engineering, SVKM's NMIMS, MPSTME, Shirpur, India

---

## 📁 Project Structure (Root `e:/Capstone Project`)
| Path | Description |
|------|-------------|
| `TrueFrame_X_Literature_Review.tex` | IEEE‑format LaTeX literature‑review (≈15 pages) |
| `TrueFrame_X_Presentation.pptx` | 16‑slide PowerPoint deck (tables, Gantt chart, outlines) |
| `README.md` | Presentation guide **+** run‑instructions for backend, dashboard and Flutter app |
| `docker-compose.yml` | Docker compose file to start **backend** (`8000`) and **dashboard** (`3000`) |
| `backend/` | FastAPI server, model stubs, SQLite DB, `requirements.txt` |
| `dashboard/` | React/Vite web UI (monitoring dashboard) |
| `android_app/` | Flutter mobile client (Android‑only, includes background service) |
| `gantt.png` | Gantt‑chart image used in the PPT |
| `LR/` | Folder containing the LR PDF (`LR_Capstone.pdf`) and the sample PPT (`Sample PPT - Review 1.pptx`) |
| `Celeb-DF-v2.zip` | Dataset archive (≈9.9 GB) – to be extracted into `datasets/` for training |

You can click a file name to open it directly, e.g. [README.md](file:///e:/Capstone%20Project/README.md).

---

## ✅ Completed Work
- **Literature Review** – fully written in LaTeX, compiled to PDF, references & tables are present. 
- **PowerPoint Deck** – 16 visual slides (outline, methodology, tables, dataset justification, architecture, Gantt chart). The Gantt chart matches the requested June‑Oct 2026 timeline (LR in July). 
- **README** – now contains a step‑by‑step guide for:
  1. Starting the backend & dashboard (Docker **or** manual).
  2. Running the Flutter Android app (including `flutter pub get` & `flutter run`).
- **Docker compose** – ready to spin up the API and web UI with a single command. 
- **Flutter code updates** – added try/catch guards so the app no longer crashes when launched on the web (for preview purposes). 
- **Artifacts** – `gantt.png`, `progress_report.md` (this file), and the updated `README.md` are all in the workspace.

---

## ⚠️ Current Issues (What still needs attention)
> [!WARNING] **Flutter UI only works on Android devices**
> The background service (`ScreenCaptureService`) depends on Android `MediaProjection`. When run in Chrome/Web it will show a blank screen. The try/catch guards only prevent a crash; they do **not** provide a functional UI on the web.

> [!IMPORTANT] **Model not trained** – the backend currently returns placeholder responses. No detection pipeline is active yet.

> [!CAUTION] **Dataset not extracted** – `Celeb-DF-v2.zip` must be extracted to `datasets/Celeb-DF-v2/` before any training scripts can run.

---

## 📋 Next Steps (What the teammate should work on)
1. **Extract the dataset**
   ```
   cd e:/Capstone Project
   mkdir datasets
   unzip Celeb-DF-v2.zip -d datasets
   ```
2. **Train / fine‑tune the detection models**
   - Implement the training pipeline in `backend/training/` (choose EfficientNet‑B4, FFT branch, audio branch, etc.).
   - Store the trained weights in `backend/models/`.
3. **Connect backend inference**
   - Replace the placeholder `detect()` endpoint in `backend/api/` with a call to the trained models.
   - Ensure the response JSON matches the `DetectionResult` schema used by the Flutter app.
4. **Test end‑to‑end flow**
   - Run `docker-compose up --build` (or the manual steps) to verify the API (`http://localhost:8000/health`).
   - Open the dashboard at `http://localhost:3000` and see the health check status.
   - Plug an Android phone, run `flutter run` inside `android_app/`, and verify the app shows **real‑time monitoring** (frames captured, overlay appears on deep‑fake detection).
5. **Add missing UI screens (optional)**
   - History view, settings page, and XAI heat‑map overlay are present but need polishing.
   - Implement the UI call to `ScreenCaptureService.startMonitoring()` when the user toggles the monitor.
6. **Documentation update**
   - Once training & inference are functional, update the **Literature Review** with the final model architecture and performance numbers (accuracy, latency, model size).
   - Add a new slide to the PPT summarising the experimental results.

---

## 📦 Quick‑Start Script (Optional helper for the teammate)
Create a file `setup_and_run.bat` in the root with the following content (overwrite‑safe) and ask the teammate to double‑click it:
```bat
@echo off
rem -------------------------------------------------
rem 1. Backend & Dashboard (Docker)
rem -------------------------------------------------
if not exist docker-compose.yml (
  echo Docker compose file missing – aborting.
  exit /b 1
)
Docker compose up --build

rem -------------------------------------------------
rem 2. Flutter Android app (requires Android SDK & device)
rem -------------------------------------------------
pushd android_app
call flutter pub get
call flutter run
popd
```
(The script assumes Docker Desktop and Flutter are already installed.)

---

## 📎 Attachments
- Gantt chart image: ![Gantt chart](file:///e:/Capstone%20Project/gantt.png)
- Screenshot of the current Flutter UI (as you attached): ![Flutter UI](file:///C:/Users/ASUS/.gemini/antigravity/brain/182d2bac-f9ba-444f-9966-bce8bfd2f88b/.user_uploaded/media_1789461889953.png)

---

### 🎯 Summary for the teammate
1. The core documentation and presentation assets are **finished**.
2. The **backend** and **frontend** skeletons are ready – just need the trained models and dataset preparation.
3. The **mobile app** runs on Android; you only need a device/emulator and the trained model weights in `backend/models/`.
4. Follow the “Next Steps” checklist above – each bullet can be tackled in parallel.

Feel free to reach out if anything is unclear or if you need additional scripts.
