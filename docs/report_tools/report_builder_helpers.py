# report_builder_helpers.py
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, color_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_table_borders(table, color="D3D3D3", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>\n'
        f'  <w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>\n'
        f'  <w:insideV w:val="none"/>\n'
        f'  <w:left w:val="none"/>\n'
        f'  <w:right w:val="none"/>\n'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def add_styled_heading(doc, text, level):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.bold = True
    p.paragraph_format.line_spacing = 1.15
    if level == 0:  # Chapter title - Rule 8: 18pt bold
        run.font.size = Pt(18)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(4)
    elif level == 1:  # Section title - Rule 9: 14pt bold
        run.font.size = Pt(14)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
    elif level == 2:  # Subsection title - Rule 10: 12pt bold
        run.font.size = Pt(12)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(5)
        p.paragraph_format.space_after = Pt(2)
    elif level == 3:
        run.font.size = Pt(12)
        run.italic = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
    return p

def add_body_p(doc, text, bold_prefix=None, space_after=2, line_spacing=1.5):
    # Rule 2: Line spacing 1.5, Rule 13: Font size 12
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = line_spacing
    p.paragraph_format.space_after = Pt(space_after)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Times New Roman'
        r_pre.font.size = Pt(12)
        r_pre.bold = True
    run = p.add_run(text)
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    return p

def add_figure_with_caption(doc, image_path, fig_num, caption_text, width_inches=4.8):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(1)
    run_img = p_img.add_run()
    run_img.add_picture(image_path, width=Inches(width_inches))
    
    # Rule 11: Figure name below figures: Times New Roman, font size 10
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(4)
    run_label = p_cap.add_run(f"Figure {fig_num}: ")
    run_label.font.name = 'Times New Roman'
    run_label.font.size = Pt(10)
    run_label.bold = True
    run_text = p_cap.add_run(caption_text)
    run_text.font.name = 'Times New Roman'
    run_text.font.size = Pt(10)
    run_text.italic = True
    return p_img, p_cap

def add_table_caption(doc, table_num, caption_text):
    # Rule 12: Table name above table: Times New Roman, font size 10
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    r1 = p.add_run(f"Table {table_num}: ")
    r1.font.name = 'Times New Roman'
    r1.font.size = Pt(10)
    r1.bold = True
    r2 = p.add_run(caption_text)
    r2.font.name = 'Times New Roman'
    r2.font.size = Pt(10)
    r2.italic = True
    return p

def setup_header_and_footer(section, project_title="TrueFrame-X", academic_year="Academic Year: 2026-27"):
    """
    Configures document header and footer strictly matching the department rule sheet:
    - Rule 5: Header Right corner: Academic Year (Academic Year: 2026-27)
    - Rule 6: Header Left corner: Project Title (TrueFrame-X)
    - Rule 7: Footer: Right Corner: Page Number
    - First page (Title page) has different header/footer (suppressed / clean).
    """
    section.different_first_page_header_footer = True
    
    # Configure Header
    header = section.header
    p_hdr = header.paragraphs[0]
    p_hdr.text = ""
    p_hdr.paragraph_format.space_before = Pt(0)
    p_hdr.paragraph_format.space_after = Pt(2)
    # Available text width = 8.27in - 1.5in (left) - 1.0in (right) = 5.77in
    p_hdr.paragraph_format.tab_stops.add_tab_stop(Inches(5.77), WD_TAB_ALIGNMENT.RIGHT)
    
    r_left = p_hdr.add_run(project_title)
    r_left.font.name = 'Times New Roman'
    r_left.font.size = Pt(9)
    r_left.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    
    p_hdr.add_run('\t')
    
    r_right = p_hdr.add_run(academic_year)
    r_right.font.name = 'Times New Roman'
    r_right.font.size = Pt(9)
    r_right.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
    
    pPr_hdr = p_hdr._p.get_or_add_pPr()
    bdr_hdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="2" w:color="D0D0D0"/></w:pBdr>')
    pPr_hdr.append(bdr_hdr)
    
    # Configure Footer
    footer = section.footer
    p_ftr = footer.paragraphs[0]
    p_ftr.text = ""
    p_ftr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_ftr.paragraph_format.space_before = Pt(2)
    p_ftr.paragraph_format.space_after = Pt(0)
    
    pPr_ftr = p_ftr._p.get_or_add_pPr()
    bdr_ftr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:top w:val="single" w:sz="4" w:space="2" w:color="D0D0D0"/></w:pBdr>')
    pPr_ftr.append(bdr_ftr)
    
    r_ftr = p_ftr.add_run()
    r_ftr.font.name = 'Times New Roman'
    r_ftr.font.size = Pt(10)
    r_ftr.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    fld = parse_xml(f'<w:fldSimple {nsdecls("w")} w:instr="PAGE"/>')
    r_ftr._r.append(fld)
