# build_full_interim_report.py
import docx
from docx.shared import Inches, Pt, RGBColor
from report_builder_helpers import setup_header_and_footer
from report_sections_frontmatter import (
    build_title_page, build_certificate_page, build_declaration_page,
    build_abstract_page, build_table_of_contents_page,
    build_list_of_figures_page, build_list_of_tables_page, build_list_of_abbreviations_page
)
from report_sections_ch1_ch2 import build_chapter_1, build_chapter_2
from report_sections_ch3_ch4 import build_chapter_3, build_chapter_4
from report_sections_ch5_ch6_refs import build_chapter_5, build_chapter_6, build_references, build_appendix_a

def main():
    print("Initializing document...")
    doc = docx.Document()

    # Configure A4 dimensions & Margins (1.5 in Left for binding, 1.0 in Right, Top, Bottom)
    for section in doc.sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.left_margin = Inches(1.5)
        section.right_margin = Inches(1.0)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        setup_header_and_footer(section, project_title="TrueFrame-X", academic_year="Academic Year: 2026-27")

    # Set normal style default font to Times New Roman 12pt
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(12)
    font.color.rgb = RGBColor(0x11, 0x11, 0x11)

    print("Building Title Page...")
    build_title_page(doc)

    print("Building Certificate...")
    build_certificate_page(doc)

    print("Building Declaration...")
    build_declaration_page(doc)

    print("Building Abstract...")
    build_abstract_page(doc)

    print("Building Table of Contents...")
    build_table_of_contents_page(doc)

    print("Building List of Figures...")
    build_list_of_figures_page(doc)

    print("Building List of Tables...")
    build_list_of_tables_page(doc)

    print("Building List of Abbreviations...")
    build_list_of_abbreviations_page(doc)

    print("Building Chapter 1: Introduction...")
    build_chapter_1(doc)

    print("Building Chapter 2: Literature Survey...")
    build_chapter_2(doc)

    print("Building Chapter 3: Methodology and Implementation...")
    build_chapter_3(doc)

    print("Building Chapter 4: Results and Analysis...")
    build_chapter_4(doc)

    print("Building Chapter 5: Advantages, Limitations and Applications...")
    build_chapter_5(doc)

    print("Building Chapter 6: Conclusion and Future Scope...")
    build_chapter_6(doc)

    print("Building References...")
    build_references(doc)

    print("Building Appendix A...")
    build_appendix_a(doc)

    output_filename = "TrueFrame_X_Capstone_Interim_Report.docx"
    doc.save(output_filename)
    print(f"Report successfully generated and saved to: {output_filename}")

if __name__ == "__main__":
    main()
