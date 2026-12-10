# Data the team needs to collect for the face-deepfake model

Why: the face model is good on lab benchmarks but unsure on real phone and Reel faces, and it was trained on
2019–2020 face-swap methods. The fix is data from the world the app actually works in.
No filming is needed: the jobs below are sign-ups and download requests. Tell Claude when each one is done.

All files go on **D:** (C: is nearly full). Base folder: `D:\Capstone Project\datasets\`.

Already handled by Claude without your help: real faces from the 2,760 Kinetics-700 YouTube clips on disk
(thousands of ordinary people), the remaining DFDC face crops, and real Instagram Reel faces from SocialDF.

---

## Job 1 — Two quick sign-ups (5 minutes each, do these first)

### 1a. Kaggle → full DFDC dataset
DFDC was filmed by ~3,400 paid actors, mostly on their own phones at home: the best available substitute for
recording our own real phone videos, plus matching face-swaps of the same people.
1. Make a free account at kaggle.com and verify your phone number.
2. Open the competition page "Deepfake Detection Challenge" and click **Join / I Understand and Accept** on the Rules tab
   (the competition has ended; joining still unlocks the data).
3. Kaggle → profile picture → **Settings** → **API** → **Create New Token**. This downloads `kaggle.json`.
4. Put that file at `D:\Capstone Project\datasets\_incoming\kaggle.json` and tell Claude.
   (It is a password-like key: do not share it in chats or commit it anywhere.)

### 1b. Hugging Face → Deepfake-Eval-2024
An in-the-wild benchmark of real and fake media collected from social platforms in 2024, i.e. what the app meets today.
1. Make a free account at huggingface.co.
2. Search the datasets for **Deepfake-Eval-2024**, open it, fill the short access form and accept the terms.
3. Profile → **Settings** → **Access Tokens** → **Create new token**, type **Read**. Copy it.
4. Save it in a text file `D:\Capstone Project\datasets\_incoming\hf_token.txt` and tell Claude.

Claude checks the licence and contents after access is granted and only uses what the terms allow.

---

## Job 2 — Request the research datasets (needs approval, send today)

Each needs a request form or licence agreement; approval takes a few days to two weeks.
**Apply with your guide's or the university email**, mention the project title and Dr. Naziya Hussain as
supervisor. If a link has moved, search the dataset name + "GitHub".

| # | Dataset | Where to request | What it adds |
|---|---|---|---|
| 1 | **WildDeepfake** | search "WildDeepfake dataset GitHub" | 707 deepfakes collected from the internet — closest public match to Reels |
| 2 | **DF40** | github.com/YZY-stack/DF40 | 40 modern forgery methods (2024) — newer face-swap tools than our 2019–2020 data |
| 3 | **FaceForensics++ (DeepFakeDetection + FaceShifter)** | github.com/ondyari/FaceForensics (form in README) | more actors and a harder swap method, same format we already use |
| 4 | **DeeperForensics-1.0** | github.com/EndlessSora/DeeperForensics-1.0 | fakes with real-world damage (blur, noise, compression) |

Celeb-DF v2 is deliberately left out: the old EfficientNet trained only on it scored ~97% on Celeb-DF but 0.39 AUC on
real Reels. It would add only 59 identities to today's multi-source training, so it is the lowest priority.

**When a download link arrives:** put the archive (do not extract) in `datasets\_incoming\<dataset-name>\` and tell
Claude the dataset name.

Suggested request text:
> Dear authors, I am a final-year student at <university> working on a capstone project "TrueFrame-X: real-time
> detection of deepfake and AI-generated media in short videos", supervised by Dr. Naziya Hussain. We would like to use
> <dataset> for non-commercial research and evaluation only, and will cite your paper. Thank you.

---

## Optional — if you ever can add your own material

- Real clips of people who agree to it: `datasets\own_videos\real\<person>\*.mp4` (one folder per person).
- Real Urdu/Hindi Reels: `datasets\own_videos\real\reel-<account>\*.mp4` (one folder per account; research use only).
- Then run from the `backend` folder: `venv\Scripts\python.exe -I training\ingest_own_videos.py`

---

## What happens after each delivery

1. Claude turns the videos into face crops with the same face detector the app uses.
2. Retrains the face model and runs the same held-out tests (`training/eval_face_suite.py`, `training/eval_video_e2e.py`).
3. A new model goes live **only if** it beats the current one on FF++ and DFDC **and** does not raise false alarms on
   real Reels. Every run is logged in `remaining.md`.
