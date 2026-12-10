import sys, io
sys.path.insert(0, "D:/Capstone Project/backend")
import torch
torch.cuda.is_available = lambda: False
import cv2
from PIL import Image
from detection.pipeline import DeepfakeDetectionPipeline
p = DeepfakeDetectionPipeline()
V = "D:/Capstone Project/Video/AI.mp4"   # AI clip with a face
cap = cv2.VideoCapture(V); cap.set(cv2.CAP_PROP_POS_FRAMES, 200); ok, fr = cap.read()
b = io.BytesIO(); Image.fromarray(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)).save(b, "JPEG", quality=90)
for photo in (False, True):
    r = p.analyze_frame(b.getvalue(), still_photo=photo, explain=False)
    print("still_photo", photo, "->", r.label, r.confidence, "fake_type", r.fake_type, "ai", r.ai_frame_score, "|", r.notes[:110])
# faceless frame path
noface = Image.new("RGB", (640, 360), (40, 120, 200)); b2 = io.BytesIO(); noface.save(b2, "JPEG")
for photo in (False, True):
    r = p.analyze_frame(b2.getvalue(), still_photo=photo, explain=False)
    print("noface still_photo", photo, "->", r.label, r.ai_frame_score)
