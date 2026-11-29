from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image


BASE = Path(__file__).parent
ANALYSIS = BASE / "q2_analysis"
FIGURES = ANALYSIS / "docx_figures"
EQUATIONS = FIGURES / "equations"
OUTPUT = BASE / "Q2_声学传播与行为一致性完整报告.docx"

BLACK = RGBColor(0, 0, 0)
WHITE = RGBColor(255, 255, 255)
INK = "1F2937"
NAVY = "1F3864"
LIGHT_BLUE = "EAF0F7"
MID_GRAY = "D9D9D9"

CALL_LABEL = {"flat": "平直型 flat", "mod": "调制型 mod", "tv": "双声部 tv"}
BEHAVIOR_LABEL = {
    "vocal": "发声响应",
    "head_up": "抬头",
    "approach": "接近",
}


def set_run_font(run, east_asia="Microsoft YaHei", latin="Calibri", size=None):
    run.font.name = latin
    run.font.color.rgb = BLACK
    if size:
        run.font.size = Pt(size)
    fonts = run._element.get_or_add_rPr().rFonts
    fonts.set(qn("w:ascii"), latin)
    fonts.set(qn("w:hAnsi"), latin)
    fonts.set(qn("w:eastAsia"), east_asia)


def configure_styles(doc):
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = BLACK
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.12
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")

    for style_name, size in (
        ("Title", 24),
        ("Subtitle", 13),
        ("Heading 1", 15),
        ("Heading 2", 12),
        ("Heading 3", 10.5),
    ):
        style = styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.bold = style_name != "Subtitle"
        style.font.color.rgb = BLACK
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.paragraph_format.keep_with_next = True

    styles["Title"].paragraph_format.space_before = Pt(0)
    styles["Title"].paragraph_format.space_after = Pt(12)
    styles["Heading 1"].paragraph_format.space_before = Pt(14)
    styles["Heading 1"].paragraph_format.space_after = Pt(6)
    styles["Heading 2"].paragraph_format.space_before = Pt(10)
    styles["Heading 2"].paragraph_format.space_after = Pt(4)
    title_properties = styles["Title"]._element.get_or_add_pPr()
    title_border = title_properties.find(qn("w:pBdr"))
    if title_border is not None:
        title_properties.remove(title_border)


def configure_section(section):
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.64)
    section.bottom_margin = Inches(0.64)
    section.left_margin = Inches(0.70)
    section.right_margin = Inches(0.70)
    section.header_distance = Inches(0.28)
    section.footer_distance = Inches(0.30)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, separate, end])
    set_run_font(run, size=8.5)


def remove_paragraph_border(paragraph):
    properties = paragraph._p.get_or_add_pPr()
    border = properties.find(qn("w:pBdr"))
    if border is None:
        border = OxmlElement("w:pBdr")
        properties.append(border)
    for edge in ("top", "left", "bottom", "right", "between", "bar"):
        tag = border.find(qn(f"w:{edge}"))
        if tag is None:
            tag = OxmlElement(f"w:{edge}")
            border.append(tag)
        tag.set(qn("w:val"), "nil")


def sanitize_title_style(source_path, output_path):
    with zipfile.ZipFile(source_path, "r") as source, zipfile.ZipFile(
        output_path, "w", compression=zipfile.ZIP_DEFLATED
    ) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename == "word/stylesWithEffects.xml":
                text = data.decode("utf-8")
                pattern = re.compile(
                    r'(<w:style[^>]+w:styleId="Title".*?<w:pPr>)(.*?)(</w:pPr>)',
                    re.DOTALL,
                )

                def remove_border(match):
                    body = re.sub(
                        r"<w:pBdr>.*?</w:pBdr>",
                        "",
                        match.group(2),
                        flags=re.DOTALL,
                    )
                    return match.group(1) + body + match.group(3)

                text = pattern.sub(remove_border, text, count=1)
                data = text.encode("utf-8")
            target.writestr(item, data)


def set_cell_shading(cell, fill):
    properties = cell._tc.get_or_add_tcPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=80, start=100, bottom=80, end=100):
    properties = cell._tc.get_or_add_tcPr()
    margins = properties.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        properties.append(margins)
    for key, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        element = margins.find(qn(f"w:{key}"))
        if element is None:
            element = OxmlElement(f"w:{key}")
            margins.append(element)
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")


def set_table_borders(table, color=MID_GRAY, size="6"):
    table_properties = table._tbl.tblPr
    borders = table_properties.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        table_properties.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = borders.find(qn(f"w:{edge}"))
        if tag is None:
            tag = OxmlElement(f"w:{edge}")
            borders.append(tag)
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), size)
        tag.set(qn("w:space"), "0")
        tag.set(qn("w:color"), color)


def set_cell_text(cell, text, bold=False, color=BLACK, size=9.0, align=None):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(str(text))
    run.bold = bold
    run.font.color.rgb = color
    set_run_font(run, size=size)


def add_table(doc, headers, rows, widths=None, caption=None, font_size=8.8):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        set_cell_text(
            cell,
            header,
            bold=True,
            color=WHITE,
            size=font_size,
            align=WD_ALIGN_PARAGRAPH.CENTER,
        )
        set_cell_shading(cell, NAVY)
        set_cell_margins(cell)
        if widths:
            cell.width = Inches(widths[index])
    for row_index, row in enumerate(rows):
        cells = table.add_row().cells
        table.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for column_index, value in enumerate(row):
            alignment = (
                WD_ALIGN_PARAGRAPH.LEFT
                if column_index == 0 and isinstance(value, str) and len(value) > 16
                else WD_ALIGN_PARAGRAPH.CENTER
            )
            set_cell_text(cells[column_index], value, size=font_size, align=alignment)
            set_cell_margins(cells[column_index])
            cells[column_index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if row_index % 2 == 1:
                set_cell_shading(cells[column_index], LIGHT_BLUE)
            if widths:
                cells[column_index].width = Inches(widths[column_index])
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = True
    if caption:
        add_caption(doc, caption)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return table


def add_caption(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(7)
    paragraph.paragraph_format.keep_together = True
    run = paragraph.add_run(text)
    run.italic = True
    set_run_font(run, size=8.8)


def add_image(doc, path, width_inches, alt_text, caption):
    if not path.exists():
        raise FileNotFoundError(path)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    shape = run.add_picture(str(path), width=Inches(width_inches))
    shape._inline.docPr.set("descr", alt_text)
    shape._inline.docPr.set("title", alt_text)
    add_caption(doc, caption)


def add_body(doc, text, bold_lead=None):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(5)
    if bold_lead and text.startswith(bold_lead):
        lead = paragraph.add_run(bold_lead)
        lead.bold = True
        set_run_font(lead)
        remainder = paragraph.add_run(text[len(bold_lead) :])
        set_run_font(remainder)
    else:
        run = paragraph.add_run(text)
        set_run_font(run)
    return paragraph


def add_bullets(doc, items):
    for item in items:
        paragraph = doc.add_paragraph(style="List Bullet")
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(item)
        set_run_font(run)


def add_equation(doc, path, width_inches, alt_text):
    if not path.exists():
        raise FileNotFoundError(path)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(5)
    run = paragraph.add_run()
    shape = run.add_picture(str(path), width=Inches(width_inches))
    shape._inline.docPr.set("descr", alt_text)
    shape._inline.docPr.set("title", alt_text)


def add_section_heading(doc, title, level=1):
    paragraph = doc.add_heading(title, level=level)
    for run in paragraph.runs:
        set_run_font(run, size=15 if level == 1 else 12)
        run.font.color.rgb = BLACK
        run.bold = True


def load_results():
    parameters = pd.read_csv(ANALYSIS / "q2_selected_parameters.csv")
    parameters["params"] = parameters["parameters_json"].map(json.loads)
    distances = pd.read_csv(ANALYSIS / "q2_distance_table.csv")
    model_global = pd.read_csv(ANALYSIS / "q2_model_global_summary.csv")
    behavior_params = pd.read_csv(ANALYSIS / "q2_behavior_parameters.csv")
    behavior_comparison = pd.read_csv(ANALYSIS / "q2_behavior_model_comparison.csv")
    joint = pd.read_csv(ANALYSIS / "q2_behavior_joint_summary.csv")
    return parameters, distances, model_global, behavior_params, behavior_comparison, joint


def build_report():
    (
        parameters,
        distances,
        model_global,
        behavior_params,
        behavior_comparison,
        joint,
    ) = load_results()

    doc = Document()
    configure_styles(doc)
    configure_section(doc.sections[0])
    add_page_number(doc.sections[0].footer.paragraphs[0])

    title = doc.add_paragraph(style="Title")
    title.alignment = WD_ALIGN_PARAGRAPH.LEFT
    title.paragraph_format.space_before = Pt(36)
    run = title.add_run("APMCM C题 Q2\n声学传播与行为一致性模型报告")
    set_run_font(run, size=24)
    run.bold = True
    remove_paragraph_border(title)

    subtitle = doc.add_paragraph()
    subtitle.paragraph_format.space_after = Pt(18)
    run = subtitle.add_run("声学保真度、有效通讯距离、回放行为响应及联合情景分析")
    set_run_font(run, size=13)
    run.font.color.rgb = RGBColor(55, 65, 81)

    add_body(
        doc,
        "本报告给出 Q2 的完整当前模型。研究以官方 Data03–11 的三类声学相关表示构造综合保真度，"
        "通过四参数 logistic 曲线描述三种叫声随距离的退化，并以 Data02 的配对播放和对照实验"
        "检验声学保真度与发声、抬头和接近行为的一致性。报告同时提供操作阈值距离、行为潜力"
        "保留距离、区间估计、敏感性和论文写作口径。",
    )

    add_table(
        doc,
        ["项目", "内容"],
        [
            ["研究对象", "非洲企鹅海上叫声传播与回放行为"],
            ["声学数据", "Data03–11，三类叫声 × 三种表示 × 七个距离"],
            ["行为数据", "Data02，139 组配对实验，共 278 条记录"],
            ["声学距离范围", "4–256 m"],
            ["行为距离范围", "5–200 m"],
            ["主声学模型", "四参数 logistic"],
            ["行为模型", "保真度 + 群体规模的 logistic 模型"],
            ["统计单元", "139 个实验簇，按 expID 保留 call/control 配对"],
        ],
        widths=[1.55, 5.30],
        caption="表 1  数据与模型概览",
    )

    doc.add_page_break()
    add_section_heading(doc, "1 研究目标与模型链条")
    add_body(
        doc,
        "Q2 的核心不是单纯判断哪一种叫声“更响”，而是衡量可承载信息的声学结构在传播过程中"
        "保留了多少。频谱图主要反映频率调制，幅度谱反映能量在频率上的分配，包络反映时间幅值"
        "调制。三种表示共同描述信号结构，比单一相关系数更稳定。",
    )
    add_body(
        doc,
        "建模链条为：三种声学相关系数 → Fisher-z 综合保真度 → 三种叫声的退化曲线 → "
        "操作阈值距离 → 行为一致性检验 → 行为潜力保留距离。该链条区分了“信号相似”与"
        "“动物响应”两个不同概念。",
    )
    add_bullets(
        doc,
        [
            "声学层回答：不同叫声在距离增加时保留了多少结构。",
            "操作层回答：在透明定义的保真度阈值下，最远可达到多少米。",
            "行为层回答：较高保真度是否对应更高的发声、抬头或接近概率。",
            "联合层回答：行为潜力保留一半时，对应的保真度阈值和距离是多少。",
        ],
    )

    add_section_heading(doc, "2 数据预处理")
    add_body(
        doc,
        "Data03–11 按 call_type、rep_id 和 distance 合并，形成 18,900 行理论长表。"
        "三类叫声分别在 4、8、16、32、64、128 和 256 m 上与 1 m 参考录音比较。"
        "缺失相关值保留为空，不做插补，以保持原始重复结构。",
    )
    add_body(
        doc,
        "Data02 的每条播放记录都有一条同实验、同距离和同群体的对照记录。行为模型将播放记录"
        "映射到其叫声类型和距离对应的 Q2 保真度，将对照记录定义为 F = 0。"
        "这样可以直接估计“有叫声且具有特定保真度”相对于“无叫声”的行为差异。",
    )

    add_section_heading(doc, "3 综合声学保真度")
    add_body(
        doc,
        "对第 i 个重复、第 j 个声学表示和距离 d 的相关系数 r_ij(d)，先进行 Fisher-z 变换，"
        "再按权重融合并变换回相关系数尺度。Fisher-z 是建模选择，不是题目强制要求；"
        "其作用是稳定相关系数方差，同时让综合指标仍落在 [0,1]。",
    )
    add_equation(
        doc,
        EQUATIONS / "fidelity.png",
        6.30,
        "Fisher z transformation and weighted composite fidelity equation",
    )
    add_body(
        doc,
        "主模型采用等权方案，并用 Q1 信息权重、CRITIC、熵权、完整案例和单一表示方案进行"
        "敏感性分析。不同权重方案不会改变三类叫声的主要排序。",
    )

    add_section_heading(doc, "4 距离退化模型")
    add_body(
        doc,
        "每种叫声单独拟合一个有上下边界的四参数 logistic 曲线。L 表示远距离残留保真度，"
        "U 表示近距离上平台，d50 为曲线中点，k 为下降速率。该模型比无下界指数模型更符合"
        "远距离仍保留部分声学结构的现象。",
    )
    add_equation(
        doc,
        EQUATIONS / "logistic.png",
        3.25,
        "Four parameter logistic acoustic fidelity equation",
    )

    parameter_rows = []
    for row in parameters.itertuples():
        parameter_rows.append(
            [
                CALL_LABEL[row.call_type],
                f"{row.params['L']:.4f}",
                f"{row.params['U']:.4f}",
                f"{row.params['d50']:.2f}",
                f"{row.params['k']:.5f}",
            ]
        )
    add_table(
        doc,
        ["叫声", "L", "U", "d50 / m", "k"],
        parameter_rows,
        widths=[1.55, 1.05, 1.05, 1.20, 1.20],
        caption="表 2  三类叫声的四参数 logistic 拟合结果",
    )

    add_body(
        doc,
        "共比较 7 类、17 个模型变体。模型选择同时考虑留一距离预测误差、AICc、单调性、"
        "边界合理性和不同表示下的稳定性。四参数 logistic 在拟合优度和参数可解释性之间"
        "表现最平衡。",
    )
    add_image(
        doc,
        FIGURES / "F4_signal_correlations.png",
        6.75,
        "Correlation curves for three acoustic representations and three call types",
        "图 1  三类叫声、三种声学表示随距离变化的相关系数",
    )
    add_image(
        doc,
        FIGURES / "F5_composite_fidelity_fit.png",
        6.75,
        "Composite acoustic fidelity and fitted logistic degradation curves",
        "图 2  综合声学保真度及三类叫声的 logistic 退化曲线",
    )

    add_section_heading(doc, "5 操作性有效通讯距离")
    add_body(
        doc,
        "0.50、0.60 和 0.70 是透明的操作情景，不是实测企鹅识别阈值。有效距离定义为对应"
        "保真度曲线最后一次达到阈值的距离。区间由重复拟合 bootstrap 得到；tv 的部分上界"
        "触及 256 m，按右删失报告为“至少 256 m”。",
    )
    distance_rows = []
    for row in distances.itertuples():
        upper = "≥256" if bool(row.ci_high_censored) else f"{row.ci_high:.1f}"
        distance_rows.append(
            [
                CALL_LABEL[row.call_type],
                f"{row.threshold:.2f}",
                f"{row.distance_m:.1f}",
                f"{row.ci_low:.1f}–{upper}",
            ]
        )
    add_image(
        doc,
        FIGURES / "F6_effective_distance_forest.png",
        5.75,
        "Effective communication distances with bootstrap intervals",
        "图 3  三档保真度阈值下的有效通讯距离及不确定区间",
    )
    add_table(
        doc,
        ["叫声", "阈值", "有效距离 / m", "95% 区间 / m"],
        distance_rows,
        widths=[1.55, 0.95, 1.35, 2.50],
        caption="表 3  三档操作阈值下的有效通讯距离",
    )

    add_section_heading(doc, "6 行为一致性模型")
    add_body(
        doc,
        "声学保真度只表示录音之间的结构相似度，不能直接等同于企鹅识别概率。为检验模型是否"
        "与动物反应一致，使用 278 条配对播放/对照记录，分别建模发声响应、抬头和接近。"
        "对照记录定义为零声学输入，播放记录使用对应叫声的 Q2 保真度。",
    )
    add_equation(
        doc,
        EQUATIONS / "behavior.png",
        5.55,
        "Behavior response logistic regression equation",
    )
    add_body(
        doc,
        "候选模型包含保真度、行为情境、群体规模、叫声类型及交互项。三类行为均选择"
        "“保真度 + 群体规模”模型；增加其他变量未改善泛化。模型采用 leave-one-experiment-out"
        "交叉验证，并将同一实验的 call/control 两行作为同一簇。",
    )
    fidelity_params = behavior_params[behavior_params["term"].eq("fidelity")]
    behavior_rows = []
    comparison_selected = behavior_comparison[
        behavior_comparison["candidate"].eq("F_group")
    ].set_index("behavior")
    for row in fidelity_params.itertuples():
        cv = comparison_selected.loc[row.behavior]
        behavior_rows.append(
            [
                BEHAVIOR_LABEL[row.behavior],
                f"{row.estimate:.3f}",
                f"{row.ci_low:.3f}–{row.ci_high:.3f}",
                f"{cv['bic']:.2f}",
                f"{cv['grouped_cv_auc']:.3f}",
            ]
        )
    add_table(
        doc,
        ["行为", "保真度系数 βF", "95% 聚类稳健区间", "BIC", "交叉验证 AUC"],
        behavior_rows,
        widths=[1.30, 1.20, 2.05, 1.00, 1.30],
        caption="表 4  三类行为的保真度效应与预测表现",
    )
    add_body(
        doc,
        "三个保真度系数均为正，且聚类稳健区间不包含 0。按系数大小，接近行为对保真度最敏感，"
        "发声响应次之，抬头较弱。群体规模系数均为负，说明在群体层面的观测响应概率随群体"
        "增大而降低；该结果应解释为统计关联，而不是个体因果关系。",
    )
    add_image(
        doc,
        FIGURES / "F10_behavior_fidelity_relationship.png",
        5.70,
        "Behavior response probability versus acoustic fidelity",
        "图 4  三类行为响应概率与声学保真度的关系",
    )
    add_body(
        doc,
        "三类行为曲线均随保真度提高而上升，但斜率不同。接近行为在低保真度区域的概率较低，"
        "高保真度时快速上升；发声和抬头在较宽的保真度区间内保持可见响应。"
        "该差异支持分别定义行为判据，而不是把三类行为压缩成一个未定义的识别阈值。",
    )

    add_section_heading(doc, "7 行为相关有效距离")
    add_body(
        doc,
        "将 5 m 近距叫声对应的行为概率定义为行为潜力 Pmax。主情景要求行为概率保持 Pmax 的"
        "50%，据此反求保真度阈值，再用 Q2 曲线转换为距离。该距离称为“行为潜力保留 50% 的"
        "联合距离”，不是 50% 识别概率。",
    )
    add_equation(
        doc,
        EQUATIONS / "joint.png",
        5.30,
        "Behavior-linked fidelity threshold and joint distance equation",
    )
    primary = joint[
        joint["context"].eq("pooled")
        & joint["group_scenario"].eq("median")
        & joint["relative_response_criterion"].sub(0.50).abs().lt(1e-9)
    ]
    joint_rows = []
    for behavior in ("vocal", "head_up", "approach"):
        for call_type in ("flat", "mod", "tv"):
            row = primary[
                primary["behavior"].eq(behavior)
                & primary["call_type"].eq(call_type)
            ].iloc[0]
            joint_rows.append(
                [
                    BEHAVIOR_LABEL[behavior],
                    CALL_LABEL[call_type],
                    f"{row.fidelity_threshold:.3f}",
                    f"{row.distance_m:.1f}",
                    f"{row.ci_low:.1f}–{row.ci_high:.1f}",
                ]
            )
    add_table(
        doc,
        ["行为", "叫声", "保真度阈值", "联合距离 / m", "95% bootstrap 区间 / m"],
        joint_rows,
        widths=[1.05, 1.50, 1.15, 1.25, 2.10],
        caption="表 5  中位群体规模下行为潜力保留 50% 的联合距离",
    )
    add_body(
        doc,
        "平直型叫声在三种行为上均给出最短距离。调制型在发声和抬头响应上覆盖更远，"
        "双声部在接近响应和严格保真度条件下更稳健。调制型与双声部的差距依赖行为判据，"
        "不能写成双声部在所有条件下全面占优。",
    )
    group_source = joint[
        joint["context"].eq("pooled")
        & joint["relative_response_criterion"].sub(0.50).abs().lt(1e-9)
    ].copy()
    group_table_rows = []
    for behavior in ("vocal", "head_up", "approach"):
        for call_type in ("flat", "mod", "tv"):
            subset = group_source[
                group_source["behavior"].eq(behavior)
                & group_source["call_type"].eq(call_type)
            ].set_index("group_scenario")
            group_table_rows.append(
                [
                    BEHAVIOR_LABEL[behavior],
                    CALL_LABEL[call_type],
                    f"{subset.loc['q25', 'distance_m']:.1f}",
                    f"{subset.loc['median', 'distance_m']:.1f}",
                    f"{subset.loc['q75', 'distance_m']:.1f}",
                ]
            )
    add_table(
        doc,
        ["行为", "叫声", "N=3", "N=8", "N=15"],
        group_table_rows,
        widths=[1.05, 1.55, 1.00, 1.00, 1.00],
        caption="表 6  群体规模变化下的 50% 行为潜力联合距离",
    )
    add_image(
        doc,
        FIGURES / "F11_joint_response_distance.png",
        5.30,
        "Joint acoustic fidelity and behavior response distance profiles",
        "图 5  三类叫声的声学保真度与行为响应联合距离剖面",
    )
    add_image(
        doc,
        FIGURES / "F12_behavior_linked_distance.png",
        5.30,
        "Behavior-linked effective distance with bootstrap intervals",
        "图 6  行为潜力保留 50% 的联合有效距离",
    )

    add_section_heading(doc, "8 敏感性分析")
    add_body(
        doc,
        "声学层同时考虑融合权重、单一声学表示、完整案例、退化模型形式和操作阈值。"
        "行为层同时考虑群体规模 3、8、15，行为潜力保留 30%、50%、70%，并比较"
        "不同固定效应组合和按实验留出的预测表现。",
    )
    add_body(
        doc,
        "对群体规模的敏感性最明显的是调制型发声距离：小群时为 172.0 m，中群时为 143.3 m，"
        "大群时为 130.2 m。双声部的对应距离为 134.6、132.3 和 131.4 m，变化较小。"
        "这一差异说明群体情境会改变行为层面的有效范围。",
    )
    add_image(
        doc,
        FIGURES / "F7_weight_sensitivity.png",
        5.55,
        "Sensitivity of effective distances to fidelity weighting schemes",
        "图 7  融合权重方案对有效距离的敏感性",
    )
    add_image(
        doc,
        FIGURES / "F8_model_form_uncertainty.png",
        5.55,
        "Model-form uncertainty among logistic Hill and Weibull fits",
        "图 8  logistic、Hill 与 Weibull 模型形式不确定性",
    )

    doc.add_page_break()
    add_section_heading(doc, "9 论文可用结论")
    add_body(
        doc,
        "综合保真度随距离呈有界非线性下降。四参数 logistic 模型能够同时表达近距平台、"
        "过渡区和远距噪声下限，并给出可直接解释的 d50 和下降速率。三类叫声中，平直型"
        "在所有操作和行为判据下均保持最短有效距离，结果最稳健。",
    )
    add_body(
        doc,
        "调制型叫声在较低保真度和联系/注意行为标准下覆盖更远；双声部叫声在严格保真度"
        "和接近行为中更稳定。由于 64–128 m 存在采样空档且 tv 在 256 m 附近右删失，"
        "远距离排序应强调稳健趋势，不应给出没有条件的绝对排名。",
    )
    add_body(
        doc,
        "行为一致性层表明，较高保真度与更高的发声、抬头和接近概率相关。该结果支持将"
        "声学退化指标用于通讯范围分析，同时要求把保真度与行为概率分开报告。"
        "声学有效距离描述“信息保留”，联合距离描述“在指定行为潜力标准下的有效范围”。",
    )

    add_section_heading(doc, "10 模型边界")
    add_bullets(
        doc,
        [
            "保真度是声学相似性指标，不是企鹅主观识别概率。",
            "0.50、0.60、0.70 是操作阈值，不是官方感知阈值。",
            "行为数据只覆盖 5–200 m，行为联合距离不外推到 256 m。",
            "声学数据只覆盖 4–256 m，不进行范围外预测。",
            "300 行相关数据是重复或重采样层观测，不是 300 次独立野外实验。",
            "tv 的 256 m 上界保留右删失标记。",
            "群体规模效应是观测关联，不解释为个体层面的因果规律。",
        ],
    )

    add_section_heading(doc, "11 数据来源与参考文献")
    add_body(
        doc,
        "题目数据和原论文方法来自 Zenodo 记录 21376649，论文 DOI 为 "
        "10.12688/openreseurope.24618.1。以下文献仅保留与声学特征、非洲企鹅行为响应、"
        "通讯掩蔽和统计方法直接相关的 2000 年后来源。",
    )
    references = [
        "Aubin T, Jouventin P. Localisation of an acoustic signal in a noisy environment. J Exp Biol. 2002;205:3793-3798.",
        "Favaro L, Ozella L, Pessani D. The vocal repertoire of the African penguin. PLoS One. 2014;9:e103460.",
        "Favaro L, Gamba M, Alfieri C, et al. Vocal individuality cues in the African penguin. Sci Rep. 2015;5:17255.",
        "Favaro L, Zanoli A, Ludynia K, et al. Vocal tract shape variation in African penguins. Proc R Soc B. 2023;290:20231029.",
        "Thiebault A, Charrier I, Aubin T, et al. First evidence of underwater vocalisations in hunting penguins. PeerJ. 2019;7:e8240.",
        "Thiebault A, Charrier I, Pistorius P, et al. At-sea vocal repertoire of a foraging seabird. J Avian Biol. 2019;50.",
        "McInnes AM, Thiebault A, Cloete T, et al. Social context and prey composition are associated with calling behaviour in a diving seabird. Ibis. 2020;162:1047-1059.",
        "McInnes AM, McGeorge C, Ginsberg S, et al. Group foraging increases foraging efficiency in the African penguin. R Soc Open Sci. 2017;4:170918.",
        "Thiebault A, Mullers RHE, Pistorius PA, et al. Local enhancement in a seabird. Behav Ecol. 2014;25:1302-1310.",
        "Kondo N, Watanabe S. Contact calls: information and social function. Jpn Psychol Res. 2009;51:197-208.",
        "Erbe C, Reichmuth C, Cunningham K, et al. Communication masking in marine mammals. Mar Pollut Bull. 2016;103:15-38.",
        "Sorensen K, Neumann C, Dahne M, et al. Gentoo penguins react to underwater sounds. R Soc Open Sci. 2020;7:191988.",
        "Rasmussen MS, Sorensen K, Vittrup MF, et al. Pavlovian conditioning of gentoo penguins to underwater sound. Biol Open. 2022;11.",
        "Pichegru L, Vibert L, Thiebault A, et al. Maritime traffic and marine noise pollution. Sci Total Environ. 2022;849:157878.",
        "Sherley RB, Crawford RJM, de Blocq AD, et al. Conservation status and population decline of the African penguin. Ecol Evol. 2020;10:8506-8516.",
    ]
    for index, reference in enumerate(references, 1):
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Inches(0.22)
        paragraph.paragraph_format.first_line_indent = Inches(-0.22)
        paragraph.paragraph_format.space_after = Pt(2)
        run = paragraph.add_run(f"{index}. {reference}")
        set_run_font(run, size=8.5)

    add_section_heading(doc, "12 复现与输出")
    add_body(
        doc,
        "运行顺序为：q2_model_compare.py、q2_complete_analysis.py、"
        "q2_behavior_link_analysis.py、generate_q2_equations.py 和 "
        "generate_q2_report.py。核心结果分别保存在 q2_selected_parameters.csv、"
        "q2_distance_table.csv、q2_behavior_parameters.csv 和 "
        "q2_behavior_joint_summary.csv。所有随机过程使用固定种子。",
    )

    doc.core_properties.title = "APMCM C题 Q2 声学传播与行为一致性模型报告"
    doc.core_properties.subject = "Q2 acoustic fidelity, effective distance and behavior consistency"
    doc.core_properties.author = "nopass666"
    source_path = OUTPUT.with_name(OUTPUT.stem + "_source.docx")
    doc.save(source_path)
    sanitize_title_style(source_path, OUTPUT)
    source_path.unlink()
    print(OUTPUT)


if __name__ == "__main__":
    build_report()
