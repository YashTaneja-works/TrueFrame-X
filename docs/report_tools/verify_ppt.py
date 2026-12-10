from generate_swot_johari_final import *
from pptx import Presentation

prs = Presentation('SWOT_Johari_3_Students_Final.pptx')
for i, slide in enumerate(prs.slides):
    print(f'=== Slide {i+1} ===')
    for s in iter_shapes(slide):
        if s.has_text_frame and s.text_frame.text.strip():
            txt = s.text_frame.text.replace('\n', ' | ')
            print(f'  [{s.name}]: {txt}')
