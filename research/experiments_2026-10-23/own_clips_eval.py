# Runs every own clip (Video/AI_Videos + AI.mp4 + Teams) through /api/v1/analyze/video with the live models.
import sys, glob, os, json
sys.path.insert(0, "D:/Capstone Project/backend")
from fastapi.testclient import TestClient
import main
sys.stdout.reconfigure(encoding="utf-8")
V = "D:/Capstone Project/Video"
clips = (sorted(glob.glob(V + "/AI_Videos/*.mp4")) + [V + "/AI.mp4", V + "/MicrosoftTeams-video.mp4"])[int(sys.argv[1]) if len(sys.argv) > 1 else 0:]
rows = []
with TestClient(main.app) as c:
    for p in clips:
        with open(p, "rb") as f:
            j = c.post("/api/v1/analyze/video", files={"file": ("a.mp4", f, "video/mp4")},
                       data={"face_enabled": "true", "ai_enabled": "true", "mode": "balanced"}).json()
        fa, ai = j.get("face", {}), j.get("ai", {})
        r = dict(clip=os.path.basename(p)[:60], state=j.get("state"), face=fa.get("score"), face_n=fa.get("valid_frames"),
                 face_flag=fa.get("flagged"), ai=ai.get("score"), ai_n=ai.get("valid_frames"))
        rows.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
from collections import Counter
print("STATES", Counter(r["state"] for r in rows))
print("FACE_FLAGGED", [r["clip"] for r in rows if r["face_flag"]])
