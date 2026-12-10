import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
from datetime import datetime

# Define tasks with phases and specific standard color coding
tasks = [
    # Phase 1: Research & Planning (Indigo/Navy)
    {"Task": "Requirement Analysis & Feasibility Study", "Start": "2026-06-01", "End": "2026-06-30", "Phase": "Research & Planning", "Color": "#1E3A8A"},
    {"Task": "Comprehensive Literature Survey (30 Papers)", "Start": "2026-07-01", "End": "2026-07-31", "Phase": "Research & Planning", "Color": "#1E3A8A"},
    
    # Phase 2: System Architecture & UI Design (Sky/Teal)
    {"Task": "Multi-Modal Architecture & Pipeline Design", "Start": "2026-07-15", "End": "2026-08-15", "Phase": "Architecture & Design", "Color": "#0284C7"},
    {"Task": "Database Schema & API Contract Definition", "Start": "2026-08-01", "End": "2026-08-20", "Phase": "Architecture & Design", "Color": "#0284C7"},
    {"Task": "Mobile UI/UX & Overlay Interaction Design", "Start": "2026-08-10", "End": "2026-08-31", "Phase": "Architecture & Design", "Color": "#0284C7"},
    
    # Phase 3: AI Model Development & XAI (Emerald Green)
    {"Task": "Spatial Branch (EfficientNet-B4 + MTCNN)", "Start": "2026-08-15", "End": "2026-09-10", "Phase": "Model Development & XAI", "Color": "#059669"},
    {"Task": "Frequency Branch (2D-FFT Spectral Artifacts)", "Start": "2026-08-20", "End": "2026-09-15", "Phase": "Model Development & XAI", "Color": "#059669"},
    {"Task": "Audio Branch (Mel-Spectrogram CNN)", "Start": "2026-09-01", "End": "2026-09-25", "Phase": "Model Development & XAI", "Color": "#059669"},
    {"Task": "Multi-Modal Late Fusion & Grad-CAM XAI", "Start": "2026-09-15", "End": "2026-10-05", "Phase": "Model Development & XAI", "Color": "#059669"},
    
    # Phase 4: Integration & Partial Implementation (Amber/Orange)
    {"Task": "FastAPI Backend & Detection Pipeline", "Start": "2026-09-01", "End": "2026-09-25", "Phase": "Integration & Systems", "Color": "#D97706"},
    {"Task": "Flutter Mobile Client & Background Service", "Start": "2026-09-10", "End": "2026-10-05", "Phase": "Integration & Systems", "Color": "#D97706"},
    {"Task": "React/Vite Research Analytics Dashboard", "Start": "2026-09-15", "End": "2026-10-10", "Phase": "Integration & Systems", "Color": "#D97706"},
    
    # Phase 5: Evaluation & Optimization (Purple)
    {"Task": "Cross-Dataset Evaluation (Celeb-DF v2)", "Start": "2026-10-01", "End": "2026-10-20", "Phase": "Evaluation & Finalization", "Color": "#7C3AED"},
    {"Task": "Mobile Edge Optimization (TFLite / ONNX)", "Start": "2026-10-05", "End": "2026-10-25", "Phase": "Evaluation & Finalization", "Color": "#7C3AED"},
    {"Task": "Final Documentation & Review Presentations", "Start": "2026-10-15", "End": "2026-10-31", "Phase": "Evaluation & Finalization", "Color": "#7C3AED"}
]

df = pd.DataFrame(tasks)
df['Start'] = pd.to_datetime(df['Start'])
df['End'] = pd.to_datetime(df['End'])
df['Days'] = (df['End'] - df['Start']).dt.days

plt.style.use('seaborn-v0_8-whitegrid' if 'seaborn-v0_8-whitegrid' in plt.style.available else 'default')
fig, ax = plt.subplots(figsize=(13, 7.5), dpi=300)

y_pos = range(len(df))

# Plot bars with phase colors
for i, task in enumerate(df.itertuples()):
    ax.barh(i, task.Days, left=task.Start, color=task.Color, edgecolor='#1E293B', height=0.55, alpha=0.92, zorder=3)

ax.set_yticks(list(y_pos))
ax.set_yticklabels(df['Task'], fontsize=9.5, fontweight='500', color='#0F172A')
ax.invert_yaxis()

# Format X axis for months June to October 2026
ax.xaxis_date()
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax.set_xlim(pd.to_datetime('2026-05-25'), pd.to_datetime('2026-11-05'))

# Add today/midpoint marker or review marker
review2_date = pd.to_datetime('2026-09-19')
ax.axvline(review2_date, color='#EF4444', linestyle='--', linewidth=1.8, label='Review-II Milestone (19 Sep)', zorder=4)

# Grid styling
ax.grid(axis='x', linestyle=':', alpha=0.6, color='#94A3B8', zorder=1)
ax.grid(axis='y', linestyle='-', alpha=0.2, color='#CBD5E1', zorder=1)

# Header & styling
plt.title('TrueFrame-X: Capstone Project Work Breakdown & Timeline (Gantt Chart)', fontsize=13.5, fontweight='bold', pad=18, color='#0F172A')
plt.xlabel('Project Timeline (June 2026 – October 2026)', fontsize=10.5, fontweight='bold', labelpad=10, color='#1E293B')

# Add standard phase legend
from matplotlib.patches import Patch
legend_elements = [
    Patch(facecolor='#1E3A8A', edgecolor='#1E293B', label='Phase 1: Research & Planning'),
    Patch(facecolor='#0284C7', edgecolor='#1E293B', label='Phase 2: Architecture & Design'),
    Patch(facecolor='#059669', edgecolor='#1E293B', label='Phase 3: Model Dev & XAI'),
    Patch(facecolor='#D97706', edgecolor='#1E293B', label='Phase 4: Integration & Partial Impl.'),
    Patch(facecolor='#7C3AED', edgecolor='#1E293B', label='Phase 5: Evaluation & Finalization'),
    plt.Line2D([0], [0], color='#EF4444', linestyle='--', linewidth=1.8, label='Current Milestone (Review-II)')
]
ax.legend(handles=legend_elements, loc='upper right', bbox_to_anchor=(1.0, 1.12), ncol=3, frameon=True, facecolor='#F8FAFC', edgecolor='#CBD5E1', fontsize=8.5)

plt.tight_layout()
plt.savefig('gantt_review2.png', dpi=300)
plt.close()
print("gantt_review2.png generated successfully!")
