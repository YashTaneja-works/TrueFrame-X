import sys, types, cv2, numpy as np
sys.path.insert(0, "D:/Capstone Project/backend")

# --- stub heavy modules so nothing loads models / needs GPU -----------------
from dataclasses import dataclass
from typing import Optional

@dataclass
class R:
    faces_detected: int = 0
    quality_valid: bool = True
    face_swap_risk: float = 0.0
    ai_frame_score: Optional[float] = None
    cnn_score: float = 0.0
    frequency_artifact_score: float = 0.0
    blending_score: float = 0.0
    spatial_artifact_score: float = 0.0
    ai_generated_score: float = 0.0

class StubDetector:
    def __init__(self, loaded): self.is_loaded = loaded

class StubPipeline:
    """face/ai scores are set per test; honours the enable flags like the real pipeline."""
    def __init__(self, face, ai, ai_loaded=True, faces=1):
        self.face, self.ai, self.faces = face, ai, faces
        self.ai_frame_detector = StubDetector(ai_loaded)
        self.calls = []
    def analyze_frame(self, img, face_enabled=True, ai_enabled=True, explain=True):
        self.calls.append((face_enabled, ai_enabled))
        return R(faces_detected=self.faces if face_enabled else 0, quality_valid=True,
                 face_swap_risk=self.face if face_enabled else 0.0,
                 ai_frame_score=self.ai if ai_enabled else None)

stub_mod = types.ModuleType("detection.pipeline")
holder = {}
stub_mod.get_pipeline = lambda: holder["p"]
sys.modules["detection.pipeline"] = stub_mod

from detection.video_analyzer import analyze_video
S = "D:/tmp_tf"
path = S + "/clip.mp4"
w = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (180, 320))
for _ in range(60): w.write(np.zeros((320, 180, 3), np.uint8))
w.release()

def run(name, p, expect, **kw):
    v = analyze_video(path, p, **kw)
    ok = v.state == expect
    print(("PASS" if ok else "FAIL"), name, "->", v.state, v.confidence, "| face", v.face.score, v.face.valid_frames, "| ai", v.ai.score, v.ai.note)
    return ok

res = []
res.append(run("face fake",           StubPipeline(0.91, 0.12), "FACE_DEEPFAKE"))
res.append(run("ai fake",             StubPipeline(0.09, 0.93), "AI_GENERATED"))
res.append(run("authentic",           StubPipeline(0.11, 0.13), "AUTHENTIC"))
res.append(run("face off, ai on",     StubPipeline(0.91, 0.93), "AI_GENERATED", face_enabled=False))
res.append(run("ai off, face on",     StubPipeline(0.91, 0.93), "FACE_DEEPFAKE", ai_enabled=False))
res.append(run("no faces, ai low",    StubPipeline(0.0, 0.1, faces=0), "AUTHENTIC"))
res.append(run("no faces, face only", StubPipeline(0.0, 0.1, faces=0), "INSUFFICIENT", ai_enabled=False))
res.append(run("ai probe untrained",  StubPipeline(0.1, 0.9, ai_loaded=False, faces=0), "INSUFFICIENT"))
res.append(run("both off",            StubPipeline(0.9, 0.9), "INSUFFICIENT", face_enabled=False, ai_enabled=False))
res.append(run("borderline low sens", StubPipeline(0.85, 0.1), "AUTHENTIC", sensitivity="low"))
res.append(run("borderline high sens",StubPipeline(0.75, 0.1), "FACE_DEEPFAKE", sensitivity="high"))

# independence: a disabled detector is never invoked
p = StubPipeline(0.5, 0.5); analyze_video(path, p, face_enabled=False, ai_enabled=True)
res.append(all(c == (False, True) for c in p.calls)); print("PASS" if res[-1] else "FAIL", "face-off never runs face:", set(p.calls))
p = StubPipeline(0.5, 0.5); analyze_video(path, p, face_enabled=True, ai_enabled=False)
res.append(all(c == (True, False) for c in p.calls)); print("PASS" if res[-1] else "FAIL", "ai-off never runs ai:", set(p.calls))

# --- HTTP layer: multipart upload, flags, size/validation errors -------------
from fastapi import FastAPI
from fastapi.testclient import TestClient
from api.routes import video
app = FastAPI(); app.include_router(video.router)
c = TestClient(app)
holder["p"] = StubPipeline(0.93, 0.1)
def post(**data):
    return c.post("/api/v1/analyze/video", files={"file": ("a.mp4", open(path, "rb"), "video/mp4")}, data=data)
r = post(face_enabled="true", ai_enabled="true", mode="fast"); j = r.json()
res.append(r.status_code == 200 and j["state"] == "FACE_DEEPFAKE" and j["mode"] == "fast"); print("PASS" if res[-1] else "FAIL", "HTTP 200", r.status_code, j.get("state"))
r = post(face_enabled="false", ai_enabled="false")
res.append(r.status_code == 400); print("PASS" if res[-1] else "FAIL", "HTTP both off ->", r.status_code)
print("ALL PASS" if all(res) else "SOME FAILED", sum(res), "/", len(res))
