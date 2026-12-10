"""
build_log_book_docx.py
Generates an official NMIMS MPSTME Capstone Project Log Book (Weeks 1 to 15)
in DOCX format.
"""

import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shd)

def create_log_book():
    doc = Document()
    
    # 1-inch margins
    for sec in doc.sections:
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)

    # Base style
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0, 0, 0)

    # Header / Title Block
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_run = title_p.add_run("MUKESH PATEL SCHOOL OF TECHNOLOGY MANAGEMENT & ENGINEERING\n")
    title_run.bold = True
    title_run.font.size = Pt(13)
    
    dept_run = title_p.add_run("DEPARTMENT OF COMPUTER ENGINEERING\n")
    dept_run.bold = True
    dept_run.font.size = Pt(12)
    
    sub_run = title_p.add_run("CAPSTONE PROJECT LOG BOOK — SEMESTER VII (2026–2027)\n")
    sub_run.bold = True
    sub_run.font.size = Pt(12)
    sub_run.font.color.rgb = RGBColor(15, 23, 42)

    doc.add_paragraph() # spacer

    # Project Details Box
    tbl_proj = doc.add_table(rows=3, cols=2)
    tbl_proj.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_proj.autofit = False

    details = [
        ("Project Title:", "TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms"),
        ("Faculty Mentor:", "Dr. Naziya Hussain (Associate Professor, Department of Computer Engineering)"),
        ("Program / Academic Year:", "B.Tech Computer Engineering | Final Year (Semester VII, 2026–2027)")
    ]

    for idx, (label, val) in enumerate(details):
        c0 = tbl_proj.cell(idx, 0)
        c1 = tbl_proj.cell(idx, 1)
        c0.width = Inches(1.8)
        c1.width = Inches(4.7)
        set_cell_margins(c0, 80, 80, 100, 100)
        set_cell_margins(c1, 80, 80, 100, 100)
        set_cell_shading(c0, "F1F5F9")
        
        p0 = c0.paragraphs[0]
        p0.add_run(label).bold = True
        p0.runs[0].font.size = Pt(10)
        
        p1 = c1.paragraphs[0]
        p1.add_run(val)
        p1.runs[0].font.size = Pt(10)

    doc.add_paragraph()

    # Student Details Table
    p_std = doc.add_paragraph()
    p_std.add_run("Student Project Batch Details:").bold = True
    p_std.runs[0].font.size = Pt(11)

    tbl_std = doc.add_table(rows=4, cols=4)
    tbl_std.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_std.autofit = False

    headers = ["Sr. No.", "Student Name", "Roll No.", "SAP ID"]
    col_widths = [Inches(0.8), Inches(2.7), Inches(1.4), Inches(1.6)]
    for j, h in enumerate(headers):
        c = tbl_std.cell(0, j)
        c.width = col_widths[j]
        set_cell_margins(c, 80, 80, 100, 100)
        set_cell_shading(c, "E2E8F0")
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(10)

    students = [
        ("1", "Yash Taneja", "B328", "70022300516"),
        ("2", "Pravesh Jain", "B329", "70022300529"),
        ("3", "Harshit Jain", "B309", "70022300445")
    ]
    for i, row in enumerate(students, start=1):
        for j, val in enumerate(row):
            c = tbl_std.cell(i, j)
            c.width = col_widths[j]
            set_cell_margins(c, 60, 60, 100, 100)
            p = c.paragraphs[0]
            if j in (0, 2, 3):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(val)
            r.font.size = Pt(10)

    doc.add_paragraph()

    # Weekly Entries Section
    p_entries = doc.add_paragraph()
    p_entries.add_run("Weekly Work Log Entries (Weeks 1 to 15):").bold = True
    p_entries.runs[0].font.size = Pt(11)

    weeks_data = [
        ("Week 1", "13/07/2026\nto\n18/07/2026", "18/07/2026",
         "Finalized TrueFrame-X project scope, requirements, and system architecture. Set up the development environment (PyTorch, OpenCV, FastAPI, CUDA) and established initial repository structure and baseline dependency configurations."),
        ("Week 2", "20/07/2026\nto\n25/07/2026", "25/07/2026",
         "Conducted an extensive literature review of 30 research publications on deepfake detection. Categorized existing methodologies into visual spatial, frequency domain, temporal, audio, multi-modal fusion, and explainable AI (XAI) frameworks."),
        ("Week 3", "27/07/2026\nto\n01/08/2026", "01/08/2026",
         "Compiled the IEEE-format Literature Review paper and created the Review 1 presentation deck. Evaluated benchmark deepfake datasets (FaceForensics++, DFDC, Celeb-DF v2) and justified selecting Celeb-DF v2 for baseline spatial training."),
        ("Week 4", "03/08/2026\nto\n08/08/2026", "08/08/2026",
         "Implemented the spatial feature extraction branch using EfficientNet-B4. Preprocessed Celeb-DF v2 video frames by extracting face bounding boxes using MTCNN and normalizing facial crops for feature analysis."),
        ("Week 5", "10/08/2026\nto\n15/08/2026", "15/08/2026",
         "Implemented the 2D-FFT (Fast Fourier Transform) frequency analysis branch to capture high-frequency spectral artifacts, periodic checkerboard patterns, and grid anomalies left behind by generative image synthesis models."),
        ("Week 6", "17/08/2026\nto\n22/08/2026", "22/08/2026",
         "Developed the audio detection pipeline by extracting Mel-spectrograms from video audio tracks using Librosa and training a 2D-CNN classifier to identify synthetic voice cloning patterns and spectral harmonics."),
        ("Week 7", "24/08/2026\nto\n29/08/2026", "29/08/2026",
         "Implemented the multi-modal late-fusion ensemble mechanism to aggregate prediction probabilities from the Spatial, Frequency, and Audio branches into a calibrated authenticity confidence score."),
        ("Week 8", "31/08/2026\nto\n05/09/2026", "05/09/2026",
         "Integrated Grad-CAM (Gradient-weighted Class Activation Mapping) to generate visual heatmaps explaining the spatial regions contributing to a manipulated prediction, supporting model transparency and trust."),
        ("Week 9", "07/09/2026\nto\n12/09/2026", "12/09/2026",
         "Built the backend REST API using FastAPI to serve model inference endpoints and integrated an asynchronous SQLite database for logging detection history, forensic records, and metadata telemetry."),
        ("Week 10", "14/09/2026\nto\n19/09/2026", "19/09/2026",
         "Developed the Flutter mobile application frontend interface and React web forensic dashboard. Configured platform channels, background service handlers, and verified local device connectivity."),
        ("Week 11", "21/09/2026\nto\n26/09/2026", "26/09/2026",
         "Benchmarked baseline models against cross-dataset validation sets (FaceForensics++ and DFDC), identifying cross-domain generalization drop-offs. Researched foundation model architectures and initiated fine-tuning of OpenAI CLIP ViT-L/14 with contrastive visual representations to enhance detection robustness on facial swaps and boundary artifacts."),
        ("Week 12", "28/09/2026\nto\n03/10/2026", "03/10/2026",
         "Addressed the emerging challenge of fully AI-generated/diffusion synthetic video (Sora, Kling, Runway Gen-2). Integrated the Indian-contextual Kahani AI video dataset, trained a high-precision linear probe on frozen ViT-L/14 visual tokens, and achieved 0.9959 ROC-AUC in distinguishing authentic camera footage from AI-generated media."),
        ("Week 13", "05/10/2026\nto\n10/10/2026", "10/10/2026",
         "Engineered the real-time background Android screen monitoring architecture using Android MediaProjection and Flutter Platform Channels. Implemented an adaptive frame sampling policy (1 frame/sec baseline, dynamically bursting on user interaction/scroll events) to optimize mobile battery life and prevent device thermal throttling."),
        ("Week 14", "12/10/2026\nto\n17/10/2026", "17/10/2026",
         "Built the unified dual-detector backend orchestration in FastAPI, integrating dynamic routing for face deepfake analysis and AI video detection (face_enabled, ai_enabled). Upgraded the React forensic web dashboard with live threat telemetry, historical audit logs, confidence distribution charts, and a continuous user feedback loop for active learning."),
        ("Week 15", "19/10/2026\nto\n24/10/2026", "24/10/2026",
         "Enhanced the Flutter mobile app with an interactive Detection Target selector (Both / Face Deepfakes / AI Video) across Live Monitoring, Image Scan, and Video Analyzer tabs. Compiled the comprehensive 53-page Capstone Black Book report adhering strictly to NMIMS MPSTME formatting guidelines. Deployed the backend on local CUDA hardware with secure public ngrok tunneling, and conducted end-to-end practice rehearsal runs ahead of internal and external project evaluations.")
    ]

    tbl_weeks = doc.add_table(rows=len(weeks_data) + 1, cols=5)
    tbl_weeks.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_weeks.autofit = False

    w_headers = ["Week", "Duration", "Date of\nReporting", "Work Carried Out", "Mentor\nSign"]
    w_widths = [Inches(0.8), Inches(1.1), Inches(1.0), Inches(3.0), Inches(0.8)]

    for j, h in enumerate(w_headers):
        c = tbl_weeks.cell(0, j)
        c.width = w_widths[j]
        set_cell_margins(c, 80, 80, 80, 80)
        set_cell_shading(c, "E2E8F0")
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)

    for i, (wk, dur, rep_date, work) in enumerate(weeks_data, start=1):
        # Week
        c0 = tbl_weeks.cell(i, 0)
        c0.width = w_widths[0]
        set_cell_margins(c0, 60, 60, 60, 60)
        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r0 = p0.add_run(wk)
        r0.bold = True
        r0.font.size = Pt(9.5)

        # Duration
        c1 = tbl_weeks.cell(i, 1)
        c1.width = w_widths[1]
        set_cell_margins(c1, 60, 60, 60, 60)
        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p1.add_run(dur)
        r1.font.size = Pt(9)

        # Rep Date
        c2 = tbl_weeks.cell(i, 2)
        c2.width = w_widths[2]
        set_cell_margins(c2, 60, 60, 60, 60)
        p2 = c2.paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r2 = p2.add_run(rep_date)
        r2.font.size = Pt(9)

        # Work
        c3 = tbl_weeks.cell(i, 3)
        c3.width = w_widths[3]
        set_cell_margins(c3, 60, 60, 80, 80)
        p3 = c3.paragraphs[0]
        p3.paragraph_format.line_spacing = 1.15
        r3 = p3.add_run(work)
        r3.font.size = Pt(9.5)

        # Sign
        c4 = tbl_weeks.cell(i, 4)
        c4.width = w_widths[4]
        set_cell_margins(c4, 60, 60, 60, 60)
        p4 = c4.paragraphs[0]
        p4.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_page_break()

    # Review Milestones Section
    p_rev = doc.add_paragraph()
    p_rev.add_run("Capstone Project Review Milestone Progress Sign-Off:").bold = True
    p_rev.runs[0].font.size = Pt(11)

    tbl_rev = doc.add_table(rows=5, cols=5)
    tbl_rev.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_rev.autofit = False

    rev_headers = ["Review Milestone", "Status", "Mentor Remarks", "Mentor Signature", "Date"]
    rev_widths = [Inches(1.8), Inches(1.0), Inches(2.2), Inches(1.1), Inches(0.8)]

    for j, h in enumerate(rev_headers):
        c = tbl_rev.cell(0, j)
        c.width = rev_widths[j]
        set_cell_margins(c, 80, 80, 80, 80)
        set_cell_shading(c, "E2E8F0")
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)

    milestones = [
        ("Review 1\n(Literature Survey & Scope)", "Completed", "Approved baseline scope and dataset selection.", "", "01/08/2026"),
        ("Review 2\n(Architecture & Model Dev)", "Completed", "Good progress on multi-modal feature extraction and 2D-FFT.", "", "05/09/2026"),
        ("Review 3\n(Integration & Mobile Testing)", "Completed", "Mobile background capture and dual-detector pipeline validated.", "", "17/10/2026"),
        ("Final Practice Demo\n(Black Book & System Demo)", "Ready", "53-page Black Book compiled; full pipeline functional on CUDA.", "", "26/10/2026")
    ]

    for i, (m, stat, rem, sign, dt) in enumerate(milestones, start=1):
        for j, val in enumerate([m, stat, rem, sign, dt]):
            c = tbl_rev.cell(i, j)
            c.width = rev_widths[j]
            set_cell_margins(c, 60, 60, 60, 60)
            p = c.paragraphs[0]
            if j in (0, 1, 4):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(val)
            r.font.size = Pt(9.5)

    doc.add_paragraph()
    doc.add_paragraph()

    # Signatures
    p_sig = doc.add_paragraph()
    p_sig.paragraph_format.line_spacing = 1.3
    r_sig1 = p_sig.add_run("Student Signatures:\n\n")
    r_sig1.bold = True
    p_sig.add_run("1. Yash Taneja: __________________________        Date: ____________________\n")
    p_sig.add_run("2. Pravesh Jain: __________________________        Date: ____________________\n")
    p_sig.add_run("3. Harshit Jain: __________________________        Date: ____________________\n\n\n")
    
    r_sig2 = p_sig.add_run("Faculty Mentor Endorsement:\n\n")
    r_sig2.bold = True
    p_sig.add_run("Dr. Naziya Hussain: ___________________________        Date: ____________________\n")
    p_sig.add_run("Associate Professor, Department of Computer Engineering\nMPSTME, NMIMS University")

    out_path = r"d:\Capstone Project\docs\reports\TrueFrame_X_Log_Book_Weeks_1_to_15.docx"
    doc.save(out_path)
    print(f"Log book DOCX saved successfully: {out_path}")

if __name__ == '__main__':
    create_log_book()
