import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

print("Generating PPT...")
template_path = r'LR/Sample PPT - Review 1.pptx'
if not os.path.exists(template_path):
    print(f"Error: Template not found at {template_path}")
    exit(1)

prs = Presentation(template_path)

# Clear existing slides
xml_slides = prs.slides._sldIdLst  
slides = list(xml_slides)
for slide in slides:
    xml_slides.remove(slide)

def add_bullet_slide(prs, title, bullets):
    slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(slide_layout)
    slide.shapes.title.text = title
    tf = slide.placeholders[1].text_frame
    tf.text = bullets[0]
    for bullet in bullets[1:]:
        p = tf.add_paragraph()
        p.text = bullet
        p.level = 0
    return slide

# 1. Title Slide
slide_layout = prs.slide_layouts[0]
slide = prs.slides.add_slide(slide_layout)
slide.shapes.title.text = "TrueFrame-X"
slide.placeholders[1].text = "Explainable Multi-Modal AI Media Authenticity Verification System\n\nYash Taneja, Pravesh Jain, Harshit Jain\nSVKM's NMIMS, MPSTME"

# 2. Outline
add_bullet_slide(prs, "Outline", [
    "Objective of Project",
    "Literature Survey",
    "Problem Statement",
    "Proposed Solution",
    "Software and Hardware Requirements",
    "Project Development Timeline (Gantt Chart)",
    "References"
])

# 3. Objective of Project
add_bullet_slide(prs, "Objective of Project", [
    "To develop TrueFrame-X, a robust, real-time media authenticity verification system.",
    "To integrate spatial, frequency, and audio modalities to detect highly sophisticated deepfakes.",
    "To provide transparent explainability (XAI) using Grad-CAM heatmaps to build user trust.",
    "To optimize the architecture for edge deployment on mobile platforms (Android/iOS)."
])

# 4. Problem Statement (The Threat)
add_bullet_slide(prs, "Problem Statement: The Threat", [
    "The rapid rise of GANs and Diffusion models has made creating hyper-realistic synthetic media highly accessible.",
    "Deepfakes are actively weaponized for:",
    "  - Social engineering and political misinformation.",
    "  - Bypassing biometric authentication systems.",
    "  - Financial fraud via voice cloning and face reenactment."
])

# 5. Problem Statement (Existing Flaws)
slide = prs.slides.add_slide(prs.slide_layouts[5])
slide.shapes.title.text = "Problem Statement: Research Gaps"
rows, cols = 4, 3
table = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1.5), Inches(9.0), Inches(3.0)).table
headers = ["Identified Gap", "Existing Limitation", "Proposed Solution (TrueFrame-X)"]
for i, h in enumerate(headers): table.cell(0, i).text = h
data = [
    ["Visual-only focus", "Easily bypassed by dubbing a cloned voice", "Integrated Audio-Visual multi-modal fusion"],
    ["Lack of Explainability", "Black-box predictions are untrustworthy", "Grad-CAM spatial heatmap generation"],
    ["Weak Edge Deployment", "Requires heavy cloud GPUs (Latency issues)", "TFLite Edge optimizations for smartphones"]
]
for row_idx, row in enumerate(data):
    for col_idx, val in enumerate(row):
        table.cell(row_idx+1, col_idx).text = val

# 6. Literature Survey - Intro
add_bullet_slide(prs, "Literature Survey: Overview", [
    "Reviewed 30 high-impact papers (2020–2026) from IEEE, Springer, and SCI-indexed journals.",
    "Focused on state-of-the-art Deepfake Detection methodologies.",
    "Categorized existing research into 7 domains:",
    "  - Spatial, Frequency, Temporal, Audio",
    "  - Multi-Modal, Explainable AI, Edge/Mobile AI"
])

# 7. Literature Survey - Visual & Frequency
add_bullet_slide(prs, "Literature Survey: Visual & Frequency", [
    "Spatial (Visual) Representation:",
    "  - Uses CNNs (EfficientNet) and ViTs to find blending artifacts.",
    "  - Limitation: Overfits to training data, poor generalization.",
    "Frequency Representation:",
    "  - Uses FFT/DCT to detect invisible GAN upsampling anomalies.",
    "  - Limitation: Highly sensitive to social media video compression."
])

# 8. Literature Survey - Temporal & Audio
add_bullet_slide(prs, "Literature Survey: Temporal & Audio", [
    "Temporal Consistency:",
    "  - Uses LSTMs to track jitter or irregular blinking across frames.",
    "  - Limitation: Extremely high latency; unsuitable for mobile.",
    "Audio Deepfakes:",
    "  - Analyzes Mel-spectrograms to detect synthetic speech.",
    "  - Limitation: Highly sensitive to environmental background noise."
])

# 9. Literature Survey - Multi-Modal & XAI
add_bullet_slide(prs, "Literature Survey: Multi-Modal & XAI", [
    "Multi-Modal (Audio-Visual):",
    "  - Detects lip-sync dissonance and cross-modal mismatch.",
    "  - Limitation: Heavy synchronization and computational requirements.",
    "Explainable AI (XAI):",
    "  - Uses Grad-CAM to highlight exactly where the image is forged.",
    "  - Currently underutilized in mobile deepfake detection applications."
])

# 10. Literature Survey - Methodologies Comparison (Table)
slide = prs.slides.add_slide(prs.slide_layouts[5])
slide.shapes.title.text = "Detection Methodologies Comparison"
rows, cols = 5, 3
table = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1.5), Inches(9.0), Inches(3.0)).table
headers = ["Representation", "Key Advantages", "Limitations"]
for i, h in enumerate(headers): table.cell(0, i).text = h
data = [
    ["Spatial (CNN/ViT)", "High local accuracy", "Poor cross-dataset generalization"],
    ["Frequency (FFT)", "Finds invisible GAN flaws", "Fails on WhatsApp compression"],
    ["Audio (Wav2Vec2)", "Accurate voice cloning detection", "Sensitive to background noise"],
    ["Explainable (Grad-CAM)", "Builds high user trust", "Requires spatial mapping"]
]
for row_idx, row in enumerate(data):
    for col_idx, val in enumerate(row):
        table.cell(row_idx+1, col_idx).text = val

# 11. Dataset Selection
slide = prs.slides.add_slide(prs.slide_layouts[5])
slide.shapes.title.text = "Dataset Selection: Why Celeb-DF v2?"
rows, cols = 4, 4
table = slide.shapes.add_table(rows, cols, Inches(0.5), Inches(1.5), Inches(9.0), Inches(2.5)).table
headers = ["Dataset", "Media Type", "Difficulty", "Advantage / Limitation"]
for i, h in enumerate(headers): table.cell(0, i).text = h
data = [
    ["FaceForensics++", "Video Only", "Medium", "Noticeable blending flaws"],
    ["DFDC", "Video+Audio", "High", "Massive scale, noisy labels"],
    ["Celeb-DF v2", "Video Only", "Very High", "Hollywood-quality fakes, excellent baseline"]
]
for row_idx, row in enumerate(data):
    for col_idx, val in enumerate(row):
        table.cell(row_idx+1, col_idx).text = val
# Add extra text
txBox = slide.shapes.add_textbox(Inches(0.5), Inches(4.5), Inches(9.0), Inches(1.0))
tf = txBox.text_frame
tf.text = "Conclusion: Celeb-DF v2 was selected as the primary visual dataset due to its high-quality manipulations and superior benchmark for cross-dataset generalization."

# 12. Proposed Solution - Architecture Overview
add_bullet_slide(prs, "Proposed Solution: Architecture Overview", [
    "A hybrid edge-cloud pipeline balancing processing power and latency:",
    "1. Media Ingestion: Mobile app extracts facial bounding boxes via MTCNN.",
    "2. Spatial Branch: EfficientNet-B4 extracts visual abnormalities.",
    "3. Frequency Branch: 2D-FFT analyzes anomalous high-frequency spectrums.",
    "4. Audio Branch: Mel-spectrogram CNN evaluates vocoder artifacts."
])

# 13. Proposed Solution - Fusion & XAI
add_bullet_slide(prs, "Proposed Solution: Fusion & XAI", [
    "Multi-Modal Fusion:",
    "  - A late-fusion weighted ensemble mechanism aggregates scores from Spatial, Frequency, and Audio branches.",
    "Explainability Generation (XAI):",
    "  - Gradients from EfficientNet-B4 are extracted using Grad-CAM.",
    "  - Heatmaps are overlaid on the original frame in the mobile UI to visually explain the 'Fake' classification."
])

# 14. Software and Hardware Requirements
add_bullet_slide(prs, "Software and Hardware Requirements", [
    "Software Requirements:",
    "  - Backend: Python 3.10+, FastAPI, TensorFlow/Keras, Librosa.",
    "  - Frontend: Flutter (Dart) for Android/iOS.",
    "  - Dashboard: React.js, Node.js.",
    "Hardware Requirements (Development):",
    "  - Minimum 16GB RAM, NVIDIA GPU (RTX 3060 or higher) for model training.",
    "Hardware Requirements (Deployment):",
    "  - Standard Smartphone (Snapdragon 7 series) for TFLite edge inference."
])

# 15. Project Timeline
slide = prs.slides.add_slide(prs.slide_layouts[5])
slide.shapes.title.text = "Project Development Timeline (Gantt Chart)"
slide.shapes.add_picture('gantt.png', Inches(0.5), Inches(1.5), width=Inches(9))

# 16. References
add_bullet_slide(prs, "References", [
    "[1] Y. Li et al., 'Celeb-DF: A Large-scale Challenging Dataset for DeepFake Forensics', CVPR 2020.",
    "[2] D. A. Coccomini et al., 'Combining EfficientNet and Vision Transformers for Video Deepfake Detection', Image and Vision Computing, 2022.",
    "[3] H. Khalid et al., 'FakeAVCeleb: A Novel Audio-Video Multimodal Deepfake Dataset', NeurIPS 2021.",
    "[4] Q. Bammey et al., 'Explainable Deepfake Detection', IEEE Access, 2023.",
    "[5] K. Patel et al., 'Edge-based Deepfake Detection using Quantized EfficientNet', IEEE Access, 2024."
])

output_name = 'TrueFrame_X_Presentation.pptx'
prs.save(output_name)
print(f"Presentation saved successfully as {output_name}")
