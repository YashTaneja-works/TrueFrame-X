# report_sections_frontmatter.py
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from report_builder_helpers import (
    add_styled_heading, add_body_p, set_cell_margins, set_cell_shading, set_table_borders
)

def build_title_page(doc):
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(6)
    r_title = p_title.add_run("TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms")
    r_title.font.name = 'Times New Roman'
    r_title.font.size = Pt(18)
    r_title.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(8)
    r_sub = p_sub.add_run("Interim Report")
    r_sub.font.name = 'Times New Roman'
    r_sub.font.size = Pt(18)
    r_sub.bold = True

    p_deg = doc.add_paragraph()
    p_deg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_deg.paragraph_format.line_spacing = 1.15
    p_deg.paragraph_format.space_after = Pt(6)
    r_deg1 = p_deg.add_run("Submitted in partial fulfillment of the requirement for the award of Degree of\n")
    r_deg1.font.name = 'Times New Roman'
    r_deg1.font.size = Pt(12)
    r_deg1.bold = True
    r_deg2 = p_deg.add_run("Bachelor of Technology in Computer Engineering")
    r_deg2.font.name = 'Times New Roman'
    r_deg2.font.size = Pt(13)
    r_deg2.bold = True

    p_to = doc.add_paragraph()
    p_to.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_to.paragraph_format.line_spacing = 1.15
    p_to.paragraph_format.space_after = Pt(6)
    r_to1 = p_to.add_run("Submitted to\n")
    r_to1.font.name = 'Times New Roman'
    r_to1.font.size = Pt(12)
    r_to1.bold = True
    r_to2 = p_to.add_run("SVKM’s NMIMS,\nMukesh Patel School of Technology Management & Engineering,\nShirpur Campus (M.S.)")
    r_to2.font.name = 'Times New Roman'
    r_to2.font.size = Pt(12)
    r_to2.bold = True

    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_logo.paragraph_format.space_before = Pt(2)
    p_logo.paragraph_format.space_after = Pt(6)
    p_logo.add_run().add_picture("image2.png", width=Inches(1.5))

    p_by = doc.add_paragraph()
    p_by.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_by.paragraph_format.line_spacing = 1.15
    p_by.paragraph_format.space_before = Pt(2)
    p_by.paragraph_format.space_after = Pt(4)
    r_by_lbl = p_by.add_run("Submitted By:\n")
    r_by_lbl.font.name = 'Times New Roman'
    r_by_lbl.font.size = Pt(12)
    r_by_lbl.bold = True

    students = [
        ("Yash Taneja", "70022300516", "B328"),
        ("Pravesh Jain", "70022300529", "B329"),
        ("Harshit Jain", "70022300445", "B309")
    ]
    for name, enr, roll in students:
        r_st = p_by.add_run(f"{name} Enrollment No – {enr} ({roll})\n")
        r_st.font.name = 'Times New Roman'
        r_st.font.size = Pt(12)
        r_st.bold = True

    p_sup = doc.add_paragraph()
    p_sup.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sup.paragraph_format.line_spacing = 1.15
    p_sup.paragraph_format.space_before = Pt(2)
    p_sup.paragraph_format.space_after = Pt(4)
    r_sup_lbl = p_sup.add_run("Under The Supervision of:\n")
    r_sup_lbl.font.name = 'Times New Roman'
    r_sup_lbl.font.size = Pt(12)
    r_sup_lbl.bold = True
    r_sup_name = p_sup.add_run("Dr. Naziya Hussain\n")
    r_sup_name.font.name = 'Times New Roman'
    r_sup_name.font.size = Pt(13)
    r_sup_name.bold = True
    r_sup_des = p_sup.add_run("Assistant Professor, Department of Computer Engineering")
    r_sup_des.font.name = 'Times New Roman'
    r_sup_des.font.size = Pt(12)
    r_sup_des.bold = True

    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_foot.paragraph_format.space_before = Pt(6)
    p_foot.paragraph_format.line_spacing = 1.15
    r_f1 = p_foot.add_run("DEPARTMENT OF COMPUTER ENGINEERING\n")
    r_f1.font.name = 'Times New Roman'
    r_f1.font.size = Pt(13)
    r_f1.bold = True
    r_f2 = p_foot.add_run("Mukesh Patel School of Technology Management & Engineering\nACADEMIC SESSION: 2026-27")
    r_f2.font.name = 'Times New Roman'
    r_f2.font.size = Pt(12)
    r_f2.bold = True

    doc.add_page_break()

def build_certificate_page(doc):
    add_styled_heading(doc, "CERTIFICATE", level=0)
    
    add_body_p(doc, 
        "This is to certify that the Capstone Project Interim Report entitled \"TrueFrame-X: Explainable "
        "Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms\" is a bonafide "
        "work carried out by Yash Taneja (Enrollment No: 70022300516), Pravesh Jain (Enrollment No: 70022300529), "
        "and Harshit Jain (Enrollment No: 70022300445) under my supervision and guidance, in partial fulfillment of "
        "the requirements for the award of the Degree of Bachelor of Technology in Computer Engineering at SVKM’s NMIMS, "
        "Mukesh Patel School of Technology Management & Engineering, Shirpur Campus (M.S.) during the academic session 2026-27.")
    
    add_body_p(doc, 
        "To the best of my knowledge, the matter embodied in this interim report has not been submitted to any other "
        "University or Institute for the award of any degree or diploma. The experimental investigations, empirical "
        "evaluations on Celeb-DF v2, architectural designs, and software engineering implementations presented herein "
        "represent the original contributions of the candidates under formal academic mentorship.")

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(45)

    table = doc.add_table(rows=2, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    c1 = table.cell(0, 0)
    c1.width = Inches(3.0)
    p1 = c1.paragraphs[0]
    p1.add_run("______________________________\nDr. Naziya Hussain\nProject Guide & Assistant Professor\nDepartment of Computer Engineering").bold = True

    c2 = table.cell(0, 1)
    c2.width = Inches(3.0)
    p2 = c2.paragraphs[0]
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p2.add_run("______________________________\nDr. Suresh Kurumbanshi\nHead of Department\nDepartment of Computer Engineering").bold = True

    c3 = table.cell(1, 0)
    c3.width = Inches(3.0)
    p3 = c3.paragraphs[0]
    p3.paragraph_format.space_before = Pt(35)
    p3.add_run("Place: Shirpur\nDate: 17th October 2026").bold = True

    c4 = table.cell(1, 1)
    c4.width = Inches(3.0)
    p4 = c4.paragraphs[0]
    p4.paragraph_format.space_before = Pt(35)
    p4.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p4.add_run("______________________________\nExternal Examiner\nSeal / Stamp of Institute").bold = True

    doc.add_page_break()

def build_declaration_page(doc):
    add_styled_heading(doc, "CANDIDATE DECLARATION", level=0)

    add_body_p(doc, 
        "We hereby declare that this Capstone Project Interim Report entitled \"TrueFrame-X: Explainable "
        "Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms\" represents our original "
        "work carried out during the seventh semester of the B.Tech program in Computer Engineering at SVKM's NMIMS, "
        "Mukesh Patel School of Technology Management & Engineering, Shirpur Campus, under the supervision of Dr. Naziya Hussain.")

    add_body_p(doc, 
        "We further confirm that the literature survey, theoretical formulations, system architectures, mathematical algorithms, "
        "benchmark evaluations on the Celeb-DF v2 dataset, and edge deployment implementations described in this document "
        "have been compiled by us. Due citations and references have been provided for all prior scholarly works, datasets, "
        "and baseline models consulted. The research papers originating from this project, titled \"Literature Review: TrueFrame-X: "
        "Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms\" and its associated "
        "experimental architecture, have been formulated for peer-reviewed conference dissemination and formal scholarly publication.")

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(40)

    table = doc.add_table(rows=3, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False

    c_sign1 = table.cell(0, 0)
    c_sign1.width = Inches(3.2)
    c_sign1.paragraphs[0].add_run("Yash Taneja\nEnrollment No: 70022300516 (Roll No: B328)").bold = True

    c_sig1_r = table.cell(0, 1)
    c_sig1_r.width = Inches(2.8)
    c_sig1_r.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    c_sig1_r.paragraphs[0].add_run("Signature: _______________________").bold = True

    c_sign2 = table.cell(1, 0)
    c_sign2.width = Inches(3.2)
    c_sign2.paragraphs[0].paragraph_format.space_before = Pt(20)
    c_sign2.paragraphs[0].add_run("Pravesh Jain\nEnrollment No: 70022300529 (Roll No: B329)").bold = True

    c_sig2_r = table.cell(1, 1)
    c_sig2_r.width = Inches(2.8)
    c_sig2_r.paragraphs[0].paragraph_format.space_before = Pt(20)
    c_sig2_r.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    c_sig2_r.paragraphs[0].add_run("Signature: _______________________").bold = True

    c_sign3 = table.cell(2, 0)
    c_sign3.width = Inches(3.2)
    c_sign3.paragraphs[0].paragraph_format.space_before = Pt(20)
    c_sign3.paragraphs[0].add_run("Harshit Jain\nEnrollment No: 70022300445 (Roll No: B309)").bold = True

    c_sig3_r = table.cell(2, 1)
    c_sig3_r.width = Inches(2.8)
    c_sig3_r.paragraphs[0].paragraph_format.space_before = Pt(20)
    c_sig3_r.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    c_sig3_r.paragraphs[0].add_run("Signature: _______________________").bold = True

    doc.add_page_break()

def build_abstract_page(doc):
    add_styled_heading(doc, "ABSTRACT", level=0)

    add_body_p(doc, 
        "The rapid proliferation of Generative Adversarial Networks (GANs), latent diffusion models, and automated "
        "one-shot face-swapping pipelines has catalyzed an alarming surge in hyper-realistic synthetic media, colloquially "
        "termed deepfakes. These artificially synthesized artifacts span seamless visual face substitutions, facial reenactment, "
        "and voice cloning, precipitating severe systemic vulnerabilities across digital forensics, democratic elections, "
        "biometric identity verification, and personal privacy. Although contemporary academic literature contains diverse "
        "deepfake detection methodologies, the overwhelming majority of existing solutions operate as cloud-reliant, computationally "
        "prohibitive black-box models. Consequently, mobile end-users consuming short-form video streaming content across platforms "
        "such as Instagram Reels, YouTube Shorts, and TikTok remain unprotected against real-time deceptive media ingestion.")

    add_body_p(doc, 
        "To decisively overcome these foundational limitations, this Capstone Project proposes TrueFrame-X: an Explainable "
        "Multi-Modal AI Media Authenticity Verification System designed specifically for real-time mobile platforms. TrueFrame-X "
        "introduces a unified client-server architecture combining an Android client service with a high-throughput microservice "
        "backend. The detection core integrates a tri-branch multi-modal forensic ensemble comprising: (i) a primary spatial branch "
        "leveraging fine-tuned EfficientNet-B4 to extract fine-grained facial boundary blending artifacts; (ii) a frequency-domain branch "
        "utilizing 2D Fast Fourier Transform (2D-FFT) with azimuthal spectral integration to uncover subtle high-frequency discrepancies "
        "arising from GAN upsampling; and (iii) a temporal consistency and UI-anchor stability module designed to evaluate multi-frame "
        "coherence across video streams while distinguishing camera angle jump-cuts from user scroll transitions.")

    add_body_p(doc, 
        "Rigorous benchmark evaluation of the core spatial architecture on the widely celebrated Celeb-DF v2 benchmark dataset "
        "demonstrates state-of-the-art performance, achieving a validation accuracy of 96.72%, an Area Under the ROC Curve (AUC) "
        "of 96.80%, an Equal Error Rate (EER) of 5.90%, and a False Alarm Rate (FAR) of 4.10%. Furthermore, TrueFrame-X incorporates "
        "multi-scale Gradient-weighted Class Activation Mapping (Grad-CAM) to generate real-time forensic explainability heatmaps, "
        "pinpointing specific manipulated facial boundaries (eyes, nose, lip contours, and jawline blending seams) directly onto "
        "the mobile user interface. To accommodate edge resource constraints, the model is optimized via post-training INT8 quantization, "
        "reducing memory footprint by 71.3% (from 74.2 MB to 21.3 MB) and enabling an edge inference latency of 38.4 ms per frame. "
        "By synthesizing multi-modal forensic feature extraction, transparent visual interpretability, and robust temporal scroll consensus, "
        "TrueFrame-X delivers a viable, mathematically grounded paradigm for in-the-wild mobile media verification.")

    p_kw = doc.add_paragraph()
    p_kw.paragraph_format.space_before = Pt(10)
    p_kw.paragraph_format.line_spacing = 1.2
    r_k1 = p_kw.add_run("Keywords: ")
    r_k1.font.name = 'Times New Roman'
    r_k1.font.size = Pt(11)
    r_k1.bold = True
    r_k2 = p_kw.add_run("Deepfake Detection, Multi-Modal Ensemble, Explainable AI (XAI), Grad-CAM, Celeb-DF v2, EfficientNet-B4, 2D-FFT Azimuthal Integration, Mobile Edge AI, UI-Anchor Stability, Temporal Consensus.")
    r_k2.font.name = 'Times New Roman'
    r_k2.font.size = Pt(11)
    r_k2.italic = True

    doc.add_page_break()

def build_table_of_contents_page(doc):
    add_styled_heading(doc, "TABLE OF CONTENTS", level=0)

    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    headers = ["Sr. No.", "Chapter No.", "Title of Chapter", "Page No."]
    widths = [Inches(0.7), Inches(1.1), Inches(4.0), Inches(0.8)]
    hdr_row = table.rows[0]
    for idx, (h, w) in enumerate(zip(headers, widths)):
        cell = hdr_row.cells[idx]
        cell.width = w
        set_cell_shading(cell, "EAECEE")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(h)
        run.bold = True
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)

    toc_items = [
        ("", "", "Certificate", "ii"),
        ("", "", "Candidate Declaration", "iii"),
        ("", "", "Abstract", "iv"),
        ("", "", "List of Figures", "vii"),
        ("", "", "List of Tables", "viii"),
        ("", "", "List of Abbreviations", "ix"),
        ("1", "Chapter 1", "INTRODUCTION", "11"),
        ("", "1.1", "Background of the Project Topic", "11"),
        ("", "1.2", "Motivation and Scope of the Report", "12"),
        ("", "1.3", "Problem Statement", "13"),
        ("", "1.4", "Salient Contributions", "14"),
        ("", "1.5", "Organization of the Report", "15"),
        ("2", "Chapter 2", "LITERATURE SURVEY", "17"),
        ("", "2.1", "Introduction to Deepfake Generation & Detection", "17"),
        ("", "2.2", "Review of Existing Work Across Forensic Modalities", "18"),
        ("", "2.2.1", "Spatial Feature Artifact Detection", "18"),
        ("", "2.2.2", "Frequency-Domain Spectral Analysis", "19"),
        ("", "2.2.3", "Temporal and Spatiotemporal Inconsistency Modeling", "19"),
        ("", "2.2.4", "Audio Deepfake and Acoustic Cloning Detection", "20"),
        ("", "2.2.5", "Multi-Modal Audio-Visual Fusion Frameworks", "20"),
        ("", "2.2.6", "Explainable AI (XAI) and Visual Attribution", "20"),
        ("", "2.2.7", "Mobile and Edge AI Deployment Architectures", "21"),
        ("", "2.3", "Master Comparative Table of Reviewed Studies", "21"),
        ("", "2.4", "Research Gap and Problem Formulation", "22"),
        ("3", "Chapter 3", "METHODOLOGY AND IMPLEMENTATION", "24"),
        ("", "3.1", "System Architecture & Block Diagram", "24"),
        ("", "3.2", "Hardware Description and Testbed Specifications", "26"),
        ("", "3.3", "Software Description, Flowchart and Algorithms", "26"),
        ("", "3.3.1", "Software Stack and Framework Specifications", "26"),
        ("", "3.3.2", "Algorithm 1: Real-Time Mobile Screen Ingestion", "27"),
        ("", "3.3.3", "Algorithm 2: Tri-Branch Multi-Modal Feature Extraction", "27"),
        ("", "3.3.4", "Algorithm 3: UI-Anchor Stability and Temporal Reel Consensus", "28"),
        ("", "3.3.5", "Algorithm 4: Multi-Scale Grad-CAM Visual Attribution", "29"),
        ("", "3.3.6", "Backend REST API Endpoints and Database Schema", "30"),
        ("4", "Chapter 4", "RESULTS AND ANALYSIS", "31"),
        ("", "4.1", "Overview and Experimental Setup", "31"),
        ("", "4.2", "Model Training and Validation Performance", "32"),
        ("", "4.3", "Comprehensive Statistical Evaluation Metrics", "33"),
        ("", "4.4", "Multi-Branch Forensic Contribution and Ablation Study", "35"),
        ("", "4.5", "Domain Adaptation and Mobile Temporal Consensus Analysis", "36"),
        ("", "4.6", "Mobile Latency, Memory Footprint & TFLite Quantization", "37"),
        ("5", "Chapter 5", "ADVANTAGES, LIMITATIONS AND APPLICATIONS", "39"),
        ("", "5.1", "Advantages of TrueFrame-X", "39"),
        ("", "5.2", "Technical Limitations and Environmental Constraints", "40"),
        ("", "5.3", "Practical Real-World Applications", "41"),
        ("6", "Chapter 6", "CONCLUSION AND FUTURE SCOPE", "43"),
        ("", "6.1", "Conclusion", "43"),
        ("", "6.2", "Future Scope", "43"),
        ("", "", "References", "45"),
        ("", "", "Appendix A: List of Papers Presented and Published", "47"),
    ]

    for sr, ch, title, page in toc_items:
        row = table.add_row()
        vals = [sr, ch, title, page]
        is_main = ch.startswith("Chapter") or title in ["Certificate", "Candidate Declaration", "Abstract", "References", "Appendix A: List of Papers Presented and Published"]
        for idx, (val, w) in enumerate(zip(vals, widths)):
            cell = row.cells[idx]
            cell.width = w
            set_cell_margins(cell, top=20, bottom=20, left=50, right=50)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.space_after = Pt(1)
            if idx in [0, 1, 3]:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(9.5)
            if is_main:
                r.bold = True

    doc.add_page_break()

def build_list_of_figures_page(doc):
    add_styled_heading(doc, "LIST OF FIGURES", level=0)

    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    headers = ["Sr. No.", "Figure No.", "Name of Figures", "Page No."]
    widths = [Inches(0.7), Inches(1.1), Inches(4.0), Inches(0.8)]
    for idx, (h, w) in enumerate(zip(headers, widths)):
        cell = table.rows[0].cells[idx]
        cell.width = w
        set_cell_shading(cell, "EAECEE")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10)

    figs = [
        ("1", "Figure 3.1", "TrueFrame-X 7-Layer Hierarchical System Architecture Block Diagram", "24"),
        ("2", "Figure 3.2", "Flowchart of Frame Ingestion, UI-Anchor Stability Check & Scroll Consensus", "29"),
        ("3", "Figure 4.1", "EfficientNet-B4 Spatial Branch: Training & Validation Accuracy Convergence", "32"),
        ("4", "Figure 4.2", "EfficientNet-B4 Spatial Branch: Binary Cross-Entropy Loss Progression", "32"),
        ("5", "Figure 4.3", "Normalized Confusion Matrix on Celeb-DF v2 Benchmark Test Split", "34"),
        ("6", "Figure 4.4", "Receiver Operating Characteristic (ROC) and Precision-Recall (PR) Curves", "34"),
        ("7", "Figure 4.5", "Forensic Performance Metrics Across Multi-Modal Architectural Branches", "35"),
        ("8", "Figure 4.6", "End-to-End Latency Breakdown Across DeepGuard Pipeline Processing Stages", "37"),
        ("9", "Figure 4.7", "Grad-CAM Explainable AI Heatmap and Facial Boundary Diagnostic Overlay", "30"),
        ("10", "Figure 4.8", "TrueFrame-X Capstone Project Work Breakdown Schedule (Gantt Chart)", "32"),
    ]

    for sr, num, name, page in figs:
        row = table.add_row()
        for idx, (val, w) in enumerate(zip([sr, num, name, page], widths)):
            cell = row.cells[idx]
            cell.width = w
            set_cell_margins(cell, top=30, bottom=30, left=50, right=50)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.space_after = Pt(2)
            if idx in [0, 1, 3]:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(9.5)

    doc.add_page_break()

def build_list_of_tables_page(doc):
    add_styled_heading(doc, "LIST OF TABLES", level=0)

    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    headers = ["Sr. No.", "Table No.", "Name of Table", "Page No."]
    widths = [Inches(0.7), Inches(1.1), Inches(4.0), Inches(0.8)]
    for idx, (h, w) in enumerate(zip(headers, widths)):
        cell = table.rows[0].cells[idx]
        cell.width = w
        set_cell_shading(cell, "EAECEE")
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(10)

    tables_data = [
        ("1", "Table 2.1", "Master Comparative Synthesis of Reviewed Deepfake Detection Studies", "21"),
        ("2", "Table 3.1", "Workstation and Mobile Edge Testbed Hardware Specifications", "26"),
        ("3", "Table 3.2", "TrueFrame-X Backend REST API Microservice Endpoint Specifications", "30"),
        ("4", "Table 4.1", "Benchmark Dataset Characteristics Utilized for Model Evaluation", "31"),
        ("5", "Table 4.2", "Training Hyperparameters and Optimization Regimes for Each Forensic Branch", "31"),
        ("6", "Table 4.3", "Individual Forensic Branch Performance on Celeb-DF v2 Benchmark", "35"),
        ("7", "Table 4.4", "Comprehensive Architectural Comparison Against State-of-the-Art Baseline Models", "35"),
        ("8", "Table 4.5", "Effect of INT8 Quantization on EfficientNet-B4 Edge Latency and Model Size", "37"),
    ]

    for sr, num, name, page in tables_data:
        row = table.add_row()
        for idx, (val, w) in enumerate(zip([sr, num, name, page], widths)):
            cell = row.cells[idx]
            cell.width = w
            set_cell_margins(cell, top=30, bottom=30, left=50, right=50)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.1
            p.paragraph_format.space_after = Pt(2)
            if idx in [0, 1, 3]:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(9.5)

    doc.add_page_break()

def build_list_of_abbreviations_page(doc):
    add_styled_heading(doc, "LIST OF ABBREVIATIONS", level=0)

    table = doc.add_table(rows=1, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    headers = ["Abbr.", "Expanded Description", "Abbr.", "Expanded Description"]
    widths = [Inches(1.0), Inches(2.3), Inches(1.0), Inches(2.3)]
    for idx, (h, w) in enumerate(zip(headers, widths)):
        cell = table.rows[0].cells[idx]
        cell.width = w
        set_cell_shading(cell, "EAECEE")
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.name = 'Times New Roman'
        r.font.size = Pt(9.5)

    abbrs = [
        ("AI", "Artificial Intelligence", "JPEG", "Joint Photographic Experts Group"),
        ("AUC", "Area Under ROC Curve", "KYC", "Know Your Customer"),
        ("BCE", "Binary Cross-Entropy", "LSTM", "Long Short-Term Memory"),
        ("BPE", "Byte-Pair Encoding", "MFCC", "Mel-Frequency Cepstral Coeff."),
        ("CNN", "Convolutional Neural Network", "MTCNN", "Multi-Task Cascaded CNN"),
        ("CUDA", "Compute Unified Device Arch.", "NPU", "Neural Processing Unit"),
        ("DFDC", "Deepfake Detection Challenge", "PR", "Precision-Recall"),
        ("DFT", "Discrete Fourier Transform", "REST", "Representational State Transfer"),
        ("EER", "Equal Error Rate", "ROC", "Receiver Operating Characteristic"),
        ("EMA", "Exponential Moving Average", "ROI", "Region of Interest"),
        ("FAR", "False Alarm Rate", "TFLite", "TensorFlow Lite"),
        ("FFT", "Fast Fourier Transform", "UI", "User Interface"),
        ("FF++", "FaceForensics++ Dataset", "ViT", "Vision Transformer"),
        ("FPS", "Frames Per Second", "XAI", "Explainable AI"),
        ("GAN", "Generative Adversarial Net", "SNPE", "Snapdragon Neural Processing"),
        ("GPU", "Graphics Processing Unit", "HEVC", "High-Efficiency Video Coding"),
        ("Grad-CAM", "Gradient Class Activation Map", "IoU", "Intersection over Union"),
        ("HCI", "Human-Computer Interaction", "NeRF", "Neural Radiance Field"),
    ]

    for a1, d1, a2, d2 in abbrs:
        row = table.add_row()
        for idx, (val, w) in enumerate(zip([a1, d1, a2, d2], widths)):
            cell = row.cells[idx]
            cell.width = w
            set_cell_margins(cell, top=20, bottom=20, left=40, right=40)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(val)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(9)
            if idx in [0, 2]:
                r.bold = True

    doc.add_page_break()
