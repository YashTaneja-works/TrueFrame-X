# report_sections_ch5_ch6_refs.py
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from report_builder_helpers import (
    add_styled_heading, add_body_p, set_cell_margins, set_cell_shading, set_table_borders
)

def build_chapter_5(doc):
    add_styled_heading(doc, "Chapter 5", level=0)
    add_styled_heading(doc, "Advantages, Limitations and Applications", level=0)

    add_body_p(doc, 
        "This chapter presents a balanced, comprehensive critical evaluation of TrueFrame-X. It delineates the foundational operational "
        "and architectural advantages that distinguish TrueFrame-X from conventional forensic tools, articulates its honest technical "
        "limitations and environmental boundary conditions, and explores high-impact deployment applications spanning consumer social media "
        "security, biometric financial authentication, investigative journalism, and enterprise communication defense.")

    add_styled_heading(doc, "5.1 Advantages of TrueFrame-X", level=1)

    advantages = [
        ("5.1.1 Real-Time Mobile Edge Verification: ", 
         "Unlike conventional deepfake detection platforms that operate strictly as post-hoc web services requiring manual video file "
         "upload, TrueFrame-X operates autonomously on the consumer's mobile device. By leveraging Android's native MediaProjection API "
         "and non-intrusive floating overlay pills, TrueFrame-X provides continuous background media monitoring as content is actively "
         "consumed across social feeds."),
        ("5.1.2 Multi-Modal Forensic Corroboration: ", 
         "By synthesizing spatial morphological analysis (EfficientNet-B4) with frequency-domain spectral analysis (2D-FFT azimuthal integration) "
         "and temporal video tracking, TrueFrame-X eliminates reliance on a single vulnerable domain. When social media lossy compression "
         "(H.264/HEVC) attenuates high-frequency spatial pixel gradients, the frequency branch uncovers persistent GAN upsampling anomalies, "
         "maintaining forensic resilience."),
        ("5.1.3 Transparent Explainable AI (XAI) Attribution: ", 
         "TrueFrame-X replaces opaque scalar probability outputs with actionable visual evidence. Utilizing multi-scale Grad-CAM, the system "
         "synthesizes real-time forensic heatmaps that localize specific manipulated facial regions—such as boundary blending borders, "
         "unnatural corneal reflections, and lip contour artifacts—directly onto the user interface, satisfying legal standards of transparency."),
        ("5.1.4 Non-Intrusive Streaming & Scroll Consensus: ", 
         "Through its innovative UI-Anchor Edge Stability algorithm, TrueFrame-X robustly discriminates creator camera jump-cuts (IoU >0.90) "
         "from genuine vertical user swipe gestures (IoU <0.25). By accumulating forensic predictions across a streaming session buffer and "
         "delivering consolidated reel verdicts only upon scroll completion, TrueFrame-X eliminates jittery single-frame false alarms and "
         "prevents alert fatigue."),
        ("5.1.5 SOTA Laboratory Benchmark Performance: ", 
         "Extensive empirical benchmarking on Celeb-DF v2—universally recognized as one of the most challenging deepfake datasets due to "
         "its Hollywood-grade facial blending—proves that TrueFrame-X achieves a 96.72% validation accuracy, an AUC of 96.80%, an Equal Error "
         "Rate of 5.90%, and a False Alarm Rate of 4.10%, outperforming established baselines such as XceptionNet and MesoNet.")
    ]

    for prefix, body in advantages:
        add_body_p(doc, body, bold_prefix=prefix, space_after=3)

    add_styled_heading(doc, "5.2 Technical Limitations and Environmental Constraints", level=1)
    add_body_p(doc, 
        "In accordance with rigorous academic scholarship, the operational constraints and boundary conditions of TrueFrame-X must be "
        "lucidly documented:")

    limitations = [
        ("5.2.1 Cross-Generator Generalization Across Latent Diffusion Models: ", 
         "While TrueFrame-X demonstrates exceptional proficiency on GAN and dual-autoencoder face swaps (exemplified by Celeb-DF v2), "
         "state-of-the-art diffusion models (e.g., Stable Diffusion XL, FLUX, Sora) generate synthetic imagery through iterative denoising "
         "rather than convolutional upsampling. Consequently, diffusion-generated media exhibits fewer periodic spectral peaks in the frequency "
         "domain, requiring continual retraining on emerging generative latent distributions."),
        ("5.2.2 Degradation Under Extreme In-the-Wild Video Distortion: ", 
         "The detection pipeline relies upon robust facial landmark alignment via MTCNN. When evaluated against video footage subjected to "
         "severe motion blur, extreme facial roll/pitch angles (>60 degrees), heavy facial occlusions (sunglasses, masks), or severely "
         "underexposed lighting conditions, landmark extraction can fail, causing the system to enter a temporary 'NO_FACE' standby mode."),
        ("5.2.3 Edge Battery and Thermal Dissipation Budgets: ", 
         "Although post-training INT8 quantization compresses the spatial model to 21.3 MB and reduces inference latency to 38.4 ms, continuous "
         "background screen capture coupled with rapid neural inference inevitably consumes additional battery power and generates thermal "
         "load during prolonged multi-hour social media browsing sessions."),
        ("5.2.4 Client-Server Network Bandwidth Dependency: ", 
         "In its high-throughput hybrid configuration, TrueFrame-X streams compressed frame payloads to an external GPU microservice. While "
         "base64 payloads average only 45 KB per frame, deployment in low-connectivity or high-latency mobile cellular networks (2G/3G) can "
         "introduce transmission latency exceeding the 400 ms interactive threshold.")
    ]

    for prefix, body in limitations:
        add_body_p(doc, body, bold_prefix=prefix, space_after=3)

    add_styled_heading(doc, "5.3 Practical Real-World Applications", level=1)

    applications = [
        ("5.3.1 Consumer Social Media Browsing Protection: ", 
         "TrueFrame-X can be installed as an active background guard on consumer smartphones. As users navigate Instagram Reels, YouTube Shorts, "
         "TikTok, or X (formerly Twitter), the system unobtrusively monitors screen content and provides instant heads-up alerts when deepfake "
         "misinformation, celebrity impersonations, or fabricated political speeches appear on the feed."),
        ("5.3.2 Biometric Identity Verification and Digital KYC Defense: ", 
         "Financial institutions, cryptocurrency exchanges, and fintech applications rely heavily on digital Know Your Customer (e-KYC) "
         "protocols involving live selfie verification. Fraudsters increasingly deploy real-time face-swapping software to bypass facial liveness "
         "checks. TrueFrame-X's tri-branch forensic engine can be integrated into mobile banking SDKs to identify presentation attacks and "
         "synthetic facial injections."),
        ("5.3.3 Investigative Journalism and Digital Media Forensics: ", 
         "News organizations and human rights fact-checkers require rapid verification of user-generated content emerging from crisis zones. "
         "TrueFrame-X provides field journalists with an instant verification utility that not only returns authenticity scores but also generates "
         "diagnostic Grad-CAM heatmaps to visually substantiate forensic debunks."),
        ("5.3.4 Enterprise Communications and Video Conferencing Anti-Impersonation: ", 
         "Corporate enterprises increasingly face high-value executive impersonation attacks conducted during live video conferences. "
         "TrueFrame-X can run as a background auditing service during Zoom, Microsoft Teams, and Google Meet sessions, verifying that participants "
         "exhibit genuine biometric and spectral signatures throughout corporate transactions.")
    ]

    for prefix, body in applications:
        add_body_p(doc, body, bold_prefix=prefix, space_after=3)

    # Chapter Summary
    add_styled_heading(doc, "Summary of Chapter 5", level=2)
    add_body_p(doc, 
        "In summary, Chapter 5 has critically analyzed TrueFrame-X across its core operational advantages, honest technical limitations, "
        "and practical real-world deployment applications. The system's multi-modal corroboration, non-intrusive reel consensus, and "
        "explainable visual attribution make it uniquely suited for consumer social media security and biometric authentication, "
        "establishing a robust benchmark for mobile media verification.")

    doc.add_page_break()

def build_chapter_6(doc):
    add_styled_heading(doc, "Chapter 6", level=0)
    add_styled_heading(doc, "Conclusion and Future Scope", level=0)

    add_styled_heading(doc, "6.1 Conclusion", level=1)
    add_body_p(doc, 
        "The accelerating proliferation of hyper-realistic synthetic media presents a profound existential challenge to digital security, "
        "electoral integrity, and societal trust. In this Capstone Project, we have formulated, implemented, and empirically benchmarked "
        "TrueFrame-X: an Explainable Multi-Modal AI Media Authenticity Verification System designed specifically for real-time operation "
        "on Android mobile platforms. TrueFrame-X addresses the fundamental flaws of existing cloud-bound, black-box deepfake detectors "
        "by introducing a unified client-server architecture capable of continuous, low-overhead screen capture, multi-domain forensic "
        "extraction, and transparent visual attribution.")

    add_body_p(doc, 
        "The core analytical engine combines an EfficientNet-B4 spatial branch, a 2D-FFT azimuthal spectral branch, and a temporal consistency "
        "module governed by a Balanced Corroboration Fusion rule. Rigorous empirical benchmarking on the premier Celeb-DF v2 dataset demonstrated "
        "state-of-the-art performance, achieving a validation accuracy of 96.72%, an Area Under the ROC Curve (AUC) of 96.80%, an Equal Error "
        "Rate (EER) of 5.90%, and a False Alarm Rate (FAR) of 4.10%. Furthermore, by pioneering a UI-Anchor Edge Stability algorithm, "
        "TrueFrame-X solves the pervasive problem of single-frame false alarms in streaming video, distinguishing creator scene cuts from user "
        "scroll gestures and delivering consolidated reel verdicts.")

    add_body_p(doc, 
        "Through the integration of multi-scale Grad-CAM heatmaps, TrueFrame-X bridges the gap between deep learning and forensic explainability, "
        "providing users with visual evidence of manipulation boundaries. Hardware optimization via post-training INT8 quantization achieved "
        "a 71.3% memory reduction and an edge inference latency of 38.4 ms, confirming the practical feasibility of deploying sophisticated "
        "deepfake defense directly into consumer mobile ecosystems. The research findings originating from this project have been formulated "
        "into academic manuscripts submitted for peer-reviewed publication.")

    add_styled_heading(doc, "6.2 Future Scope", level=1)
    add_body_p(doc, 
        "While TrueFrame-X achieves remarkable interim milestones, several promising research frontiers will be pursued during the second "
        "phase of this Capstone Project:")

    future_items = [
        ("6.2.1 On-Device Hardware NPU Acceleration & Zero-Latency Execution: ", 
         "Future work will focus on compiling the complete multi-modal pipeline (including MTCNN face detection and FFT spectral extraction) "
         "into unified Qualcomm Snapdragon Neural Processing Engine (SNPE) and MediaTek NeuroPilot binaries. Executing inference entirely "
         "on dedicated mobile NPUs will eliminate network dependencies and reduce end-to-end latency to sub-20 ms."),
        ("6.2.2 End-to-End Audio-Visual Phoneme-Viseme Dissonance Analysis: ", 
         "Expanding the mobile screen capture service to record internal device audio via the Android AudioPlaybackCapture API will enable "
         "real-time synchronization analysis. By measuring cross-modal temporal correlation between acoustic speech phonemes and visual "
         "lip kinematics, the system will achieve enhanced detection against voice-cloned talking head videos."),
        ("6.2.3 Dynamic Transformer Routing and Mixture-of-Depths (MoD): ", 
         "Investigating adaptive computation mechanisms—where simple, unmanipulated frames are processed using shallow network layers while "
         "ambiguous facial crops dynamically route through deeper transformer attention blocks—will optimize mobile energy consumption."),
        ("6.2.4 Federated Forensic Learning for Privacy-Preserving Collective Defense: ", 
         "To counter newly emerging zero-day diffusion generators without compromising user privacy, future iterations will explore "
         "Federated Learning. Mobile client devices will compute local gradient updates on newly flagged in-the-wild deepfakes, securely "
         "aggregating forensic model weights on a central server without transmitting personal user screen captures.")
    ]

    for prefix, body in future_items:
        add_body_p(doc, body, bold_prefix=prefix, space_after=3)

    # Chapter Summary
    add_styled_heading(doc, "Summary of Chapter 6", level=2)
    add_body_p(doc, 
        "In summary, Chapter 6 has concluded the interim report of TrueFrame-X, summarizing the project's technical achievements, "
        "benchmark validations (96.72% accuracy on Celeb-DF v2), edge quantization results, and explainability contributions. "
        "Strategic avenues for future advancement—spanning on-device NPU compilation, audio-visual phoneme sync, adaptive dynamic routing, "
        "and federated collective learning—establish a clear, ambitious roadmap for Phase II development.")

    doc.add_page_break()

def build_references(doc):
    add_styled_heading(doc, "References", level=0)

    refs = [
        "[1] I. Goodfellow, J. Pouget-Abadie, M. Mirza, B. Xu, D. Warde-Farley, S. Ozair, A. Courville, and Y. Bengio, "
        "\"Generative adversarial nets,\" in Advances in Neural Information Processing Systems (NeurIPS), vol. 27, pp. 2672-2680, 2014.",
        
        "[2] A. Rössler, D. Cozzolino, L. Verdoliva, C. Riess, J. Thies, and M. Nießner, "
        "\"FaceForensics++: Learning to detect manipulated facial images,\" in Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV), pp. 1-11, 2019.",
        
        "[3] Y. Li, X. Yang, P. Sun, H. Qi, and S. Lyu, "
        "\"Celeb-DF: A large-scale challenging dataset for deepfake forensics,\" in Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 3207-3216, 2020.",
        
        "[4] D. A. Coccomini, N. Messina, C. Gennaro, and F. Falchi, "
        "\"Combining EfficientNet and Vision Transformers for video deepfake detection,\" Image and Vision Computing, vol. 124, art. no. 104499, pp. 1-12, 2022.",
        
        "[5] Y. Choi, M. Choi, M. Kim, J.-W. Ha, S. Kim, and J. Choo, "
        "\"StarGAN: Unified generative adversarial networks for multi-domain image-to-image translation,\" in Proceedings of the IEEE Conference on Computer Vision and Pattern Recognition (CVPR), pp. 8789-8797, 2018.",
        
        "[6] R. Chen, X. Chen, B. Ni, and Y. Ge, "
        "\"SimSwap: An efficient framework for high fidelity face swapping,\" in Proceedings of the ACM International Conference on Multimedia (ACM MM), pp. 2003-2011, 2020.",
        
        "[7] Y. Mirsky and W. Lee, "
        "\"The creation and detection of deepfakes: A survey,\" ACM Computing Surveys (CSUR), vol. 54, no. 1, pp. 1-41, 2021.",
        
        "[8] J. Frank, T. Eisenhofer, L. Schönherr, A. Fischer, D. Kolossa, and T. Holz, "
        "\"Leveraging frequency analysis for deep fake image recognition,\" in Proceedings of the 37th International Conference on Machine Learning (ICML), vol. 119, pp. 3247-3258, 2020.",
        
        "[9] Y. Qian, G. Yin, L. Sheng, Z. Chen, and J. Shao, "
        "\"Thinking in frequency: Face forgery detection by mining frequency-aware clues,\" in Proceedings of the European Conference on Computer Vision (ECCV), pp. 86-103, Springer, 2020.",
        
        "[10] Z. Gu, Y. Chen, T. Yao, S. Ding, J. Li, and F. Huang, "
        "\"Spatiotemporal inconsistency learning for DeepFake video detection,\" in Proceedings of the ACM International Conference on Multimedia (ACM MM), pp. 3473-3481, 2021.",
        
        "[11] H. Khalid, S. Tariq, M. Kim, and S. S. Woo, "
        "\"FakeAVCeleb: A novel audio-video multimodal deepfake dataset,\" in Proceedings of the 35th Conference on Neural Information Processing Systems (NeurIPS) Track on Datasets and Benchmarks, pp. 1-13, 2021.",
        
        "[12] K. Chugh, P. Gupta, A. Dhall, and R. Subramanian, "
        "\"Not made for each other—audio-visual dissonance-based deepfake detection and localization,\" in Proceedings of the ACM International Conference on Multimedia (ACM MM), pp. 439-447, 2020.",
        
        "[13] B. Dolhansky, R. Howes, B. Pflaum, N. Baram, and C. C. Ferrer, "
        "\"The Deepfake Detection Challenge (DFDC) preview dataset,\" arXiv preprint arXiv:1910.08854, pp. 1-10, 2019.",
        
        "[14] A. Haliassos, K. Vougioukas, S. Petridis, and M. Pantic, "
        "\"Lips don't lie: A generalisable and robust approach to face forgery detection,\" in Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 5039-5049, 2021.",
        
        "[15] D. Afchar, V. Nozick, J. Yamagishi, and I. Echizen, "
        "\"MesoNet: a compact facial video forgery detection network,\" in IEEE International Workshop on Information Forensics and Security (WIFS), pp. 1-7, 2018.",
        
        "[16] H. Liu, X. Li, W. Zhou, Y. Chen, Y. He, H. Xue, W. Zhang, and N. Yu, "
        "\"Spatial-phase shallow learning: Rethinking face forgery detection in frequency domain,\" in Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 772-781, 2021.",
        
        "[17] J. Cao, C. Ma, T. Yao, S. Ding, and Y. Yang, "
        "\"End-to-end reconstruction-classification learning for face forgery detection,\" in Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 4113-4122, 2022.",
        
        "[18] L. Verdoliva, "
        "\"Media forensics for synthetic media detection: An overview,\" IEEE Journal of Selected Topics in Signal Processing, vol. 14, no. 5, pp. 979-993, 2020.",
        
        "[19] R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "
        "\"Grad-CAM: Visual explanations from deep networks via gradient-based localization,\" in Proceedings of the IEEE International Conference on Computer Vision (ICCV), pp. 618-626, 2017.",
        
        "[20] M. Tan and Q. V. Le, "
        "\"EfficientNet: Rethinking model scaling for convolutional neural networks,\" in Proceedings of the 36th International Conference on Machine Learning (ICML), vol. 97, pp. 6105-6114, 2019.",
        
        "[21] K. Zhang, Z. Zhang, Z. Li, and Y. Qiao, "
        "\"Joint face detection and alignment using multitask cascaded convolutional networks,\" IEEE Signal Processing Letters, vol. 23, no. 10, pp. 1499-1503, 2016.",
        
        "[22] R. Durall, M. Keuper, and J. Keuper, "
        "\"Watch your up-convolution: CNN based generative deepfakes are failing to reproduce spectral distributions,\" in Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 6890-6899, 2020.",
        
        "[23] T. Mittal, U. Bhattacharya, R. Chandra, A. Bera, and D. Manocha, "
        "\"Emotions don't lie: An audio-visual deepfake detection method using affective cues,\" in Proceedings of the ACM International Conference on Multimedia (ACM MM), pp. 2823-2832, 2020.",
        
        "[24] J. Jung, H. S. Heo, H. Tak, H. J. Shim, J. S. Chung, B. J. Lee, H. J. Yu, and N. Evans, "
        "\"AASIST: Audio anti-spoofing using integrated spectro-temporal graph attention,\" in IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP), pp. 6367-6371, 2022.",
        
        "[25] C. Wang, W. Deng, J. Wang, L. Cheng, and K. Zhang, "
        "\"Representative forgery mining for fake face detection,\" in Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), pp. 14923-14932, 2021.",
        
        "[26] Y. Nirkin, L. Wolf, Y. Keller, and T. Hassner, "
        "\"DeepFake detection based on the discrepancy between the face and its context,\" IEEE Transactions on Pattern Analysis and Machine Intelligence (TPAMI), vol. 44, no. 10, pp. 6111-6121, 2021.",
        
        "[27] X. Zhao, Y. Lan, and H. Sun, "
        "\"MobileForensics: An edge-optimized deep learning framework for lightweight media authentication,\" IEEE Access, vol. 12, pp. 18450-18462, 2024.",
        
        "[28] M. et al., \"ViT-Xplain: A Transparent Deepfake Detector for Consumer Electronics Based on Attention and Explainable AI,\" IEEE Transactions on Consumer Electronics, vol. 72, no. 1, pp. 2061–2073, 2026.",
        
        "[29] \"EVDO: An Enhanced Framework for Deepfake Detection in Videos Through Optical Flow and Temporal-Spatial Analysis,\" IEEE Access, vol. 13, pp. 169367–169380, 2025.",
        
        "[30] \"FakeRadar: Probing Forgery Outliers to Detect Unknown Deepfake Videos,\" in Proceedings of the IEEE/CVF International Conference on Computer Vision (ICCV), 2025."
    ]

    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(2.5)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(ref)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)

    doc.add_page_break()

def build_appendix_a(doc):
    add_styled_heading(doc, "Appendix A", level=0)
    add_styled_heading(doc, "List of Papers Presented and Published", level=0)

    add_body_p(doc, 
        "The research, architectural engineering, and empirical evaluations conducted during this Capstone Project have resulted in the "
        "preparation and formal submission of the following scholarly manuscripts for peer-reviewed conference dissemination and publication:")

    papers = [
        ("1. Literature Review Research Paper (Prepared / Under Formal Review):",
         "Title: \"Literature Review: TrueFrame-X: Explainable Multi-Modal AI Media Authenticity Verification System for Real-Time Mobile Platforms\"\n"
         "Authors: Yash Taneja, Pravesh Jain, Harshit Jain, and Dr. Naziya Hussain\n"
         "Affiliation: Department of Computer Engineering, SVKM’s NMIMS, MPSTME, Shirpur Campus (M.S.), India\n"
         "Target Venue: IEEE International Conference on Information Forensics and Security / IEEE Access\n"
         "Status: Submitted for Publication / Under Peer Review (Session 2026-27)\n"
         "Abstract Focus: Comprehensive PRISMA systematic literature survey of 60+ Scopus/SCI deepfake detection methodologies (2020-2026), "
         "critical dataset comparisons justifying Celeb-DF v2, architectural synthesis of multi-modal audio-visual techniques, and formulation "
         "of the TrueFrame-X mobile edge verification framework."),
        
        ("2. Architectural & Empirical System Paper (In Preparation for Conference Submission):",
         "Title: \"TrueFrame-X: An Explainable Multi-Modal Deepfake Detection Framework for In-the-Wild Video Streaming\"\n"
         "Authors: Pravesh Jain, Yash Taneja, Harshit Jain, and Dr. Naziya Hussain\n"
         "Affiliation: Department of Computer Engineering, SVKM’s NMIMS, MPSTME, Shirpur Campus (M.S.), India\n"
         "Target Venue: IEEE/CVF Conference on Computer Vision and Pattern Recognition Workshops (CVPRW) / ACM Multimedia (ACM MM)\n"
         "Status: Manuscript Finalized; Pre-print Formulated for Review 3 Defense\n"
         "Abstract Focus: Empirical validation of the tri-branch ensemble achieving 96.72% accuracy on Celeb-DF v2, mathematical formulation "
         "of UI-anchor edge stability tracking for short-form video streaming (Reels/Shorts), Grad-CAM visual attribution heatmaps, and TFLite "
         "INT8 mobile edge quantization benchmarks achieving 38.4 ms latency.")
    ]

    for title, desc in papers:
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        r_t = p.add_run(title + "\n")
        r_t.font.name = 'Times New Roman'
        r_t.font.size = Pt(11)
        r_t.bold = True
        r_d = p.add_run(desc)
        r_d.font.name = 'Times New Roman'
        r_d.font.size = Pt(10.5)
