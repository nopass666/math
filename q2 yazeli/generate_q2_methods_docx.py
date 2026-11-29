from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUTPUT = Path(__file__).with_name("Q2_方法说明.docx")


def set_run_font(run, east_asia="Microsoft YaHei", latin="Calibri", size=11):
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), latin)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), latin)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east_asia)


def set_style_font(style, east_asia="Microsoft YaHei", latin="Calibri", size=11):
    style.font.name = latin
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), latin)
    style._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), latin)
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east_asia)


def remove_paragraph_borders(style):
    p_pr = style._element.get_or_add_pPr()
    for border in list(p_pr.findall(qn("w:pBdr"))):
        p_pr.remove(border)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top=100, start=100, bottom=100, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (
        ("top", top),
        ("start", start),
        ("bottom", bottom),
        ("end", end),
    ):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_border(cell, color="D9D9D9", size="6"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = borders.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def set_repeat_no_space_before(paragraph):
    paragraph.paragraph_format.space_before = Pt(0)


def add_body_paragraph(doc, text, bold_lead=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(7)
    p.paragraph_format.line_spacing = 1.2
    if bold_lead and text.startswith(bold_lead):
        r1 = p.add_run(bold_lead)
        set_run_font(r1, size=11)
        r1.bold = True
        r2 = p.add_run(text[len(bold_lead) :])
        set_run_font(r2, size=11)
    else:
        r = p.add_run(text)
        set_run_font(r, size=11)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.18
    r = p.add_run(text)
    set_run_font(r, size=10.5)
    return p


def add_table_cell_text(cell, text, bold=False, color=RGBColor(0, 0, 0), size=9.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    r = p.add_run(text)
    set_run_font(r, size=size)
    r.bold = bold
    r.font.color.rgb = color
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


doc = Document()
section = doc.sections[0]
section.orientation = WD_ORIENT.PORTRAIT
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = Inches(0.72)
section.bottom_margin = Inches(0.72)
section.left_margin = Inches(0.82)
section.right_margin = Inches(0.82)

styles = doc.styles
set_style_font(styles["Normal"], size=11)
styles["Normal"].paragraph_format.space_after = Pt(7)
styles["Normal"].paragraph_format.line_spacing = 1.2

set_style_font(styles["Title"], size=24)
styles["Title"].font.bold = True
styles["Title"].paragraph_format.space_after = Pt(10)
remove_paragraph_borders(styles["Title"])

set_style_font(styles["Heading 1"], size=15)
styles["Heading 1"].font.bold = True
styles["Heading 1"].paragraph_format.space_before = Pt(12)
styles["Heading 1"].paragraph_format.space_after = Pt(6)
styles["Heading 1"].paragraph_format.keep_with_next = True

set_style_font(styles["Heading 2"], size=12)
styles["Heading 2"].font.bold = True
styles["Heading 2"].paragraph_format.space_before = Pt(8)
styles["Heading 2"].paragraph_format.space_after = Pt(4)
styles["Heading 2"].paragraph_format.keep_with_next = True

set_style_font(styles["List Bullet"], size=10.5)

doc.core_properties.title = "APMCM C题 Q2 方法说明"
doc.core_properties.subject = "Q2保真度、退化模型、阈值距离与敏感性方法"
doc.core_properties.author = "APMCM C题研究团队"

title = doc.add_paragraph(style="Title")
title.alignment = WD_ALIGN_PARAGRAPH.LEFT
title.paragraph_format.space_before = Pt(0)
run = title.add_run("APMCM C题 Q2 方法说明")
set_run_font(run, size=24)
run.bold = True

subtitle = doc.add_paragraph()
subtitle.paragraph_format.space_after = Pt(12)
subtitle.paragraph_format.line_spacing = 1.1
sr = subtitle.add_run("三项研究内容与方法对应")
set_run_font(sr, size=12)
sr.bold = True

intro = (
    "本文用于统一 Q2 的统计口径，并将图片中的三项任务分别对应到可执行方法。"
    "研究主线是“三种相关融合为保真度 F(d)  ->  三类叫声分别拟合退化曲线  ->  "
    "反求分级阈值下的通讯距离并评估不确定性”。"
)
add_body_paragraph(doc, intro)

caption = doc.add_paragraph()
caption.paragraph_format.space_before = Pt(4)
caption.paragraph_format.space_after = Pt(4)
caption.paragraph_format.keep_with_next = True
cr = caption.add_run("表 1  图片三项内容与采用方法")
set_run_font(cr, size=10)
cr.bold = True

table = doc.add_table(rows=1, cols=4)
table.alignment = WD_ALIGN_PARAGRAPH.CENTER
table.autofit = False
tbl_pr = table._tbl.tblPr
tbl_layout = OxmlElement("w:tblLayout")
tbl_layout.set(qn("w:type"), "fixed")
tbl_pr.append(tbl_layout)

widths = [1.25, 1.55, 2.65, 1.25]
headers = ["图片内容", "研究目标", "采用的方法", "主要输出"]
header_row = table.rows[0]
set_repeat_table_header(header_row)
prevent_row_split(header_row)
for idx, (cell, text, width) in enumerate(zip(header_row.cells, headers, widths)):
    cell.width = Inches(width)
    set_cell_shading(cell, "1F4E79")
    set_cell_border(cell)
    set_cell_margins(cell, top=120, start=110, bottom=120, end=110)
    add_table_cell_text(
        cell,
        text,
        bold=True,
        color=RGBColor(255, 255, 255),
        size=9.5,
    )

rows = [
    (
        "融合三种相关构造保真度",
        "把频谱图相关、幅度谱相关和包络相关合成为一个随距离变化的指标。",
        "按重复编号对齐三族相关；对相关系数做 Fisher-z 变换；在可用表示上计算加权平均，再用 tanh 变换回相关尺度。主分析采用等权，CRITIC 权重和逐一剔除表示用于敏感性分析。缺失值不插补。",
        "每个叫声类型、重复和距离下的综合保真度 F(d)，以及实际使用的相关表示数量。",
    ),
    (
        "三类叫声的退化模型",
        "分别描述 flat、mod 和 tv 的保真度随距离衰减的规律。",
        "以带近场平台 U、远距离地板 L、半衰距离 d50 和陡度 b 的 Hill-logistic 为主模型；同时比较带地板的指数模型和普通四参数 logistic。采用有界非线性最小二乘拟合，并用 AICc、留一距离误差和残差结构选择模型。",
        "每类叫声的模型形式、参数估计、拟合优度与参数不确定区间。",
    ),
    (
        "分级阈值、通讯距离、不确定性、敏感性",
        "在潜在识别、一般识别和可靠识别标准下计算通讯距离，并判断排序是否稳健。",
        "采用 0.50、0.60、0.70 三档操作性阈值；在 4-256 m 观测范围内反求 F(d)=阈值；对既有重复曲线分别求交点，取 2.5% 与 97.5% 分位形成不确定区间；用重复间距离差比较三类叫声。",
        "三类叫声的三档距离表、95% 不确定区间、两两距离差、排序稳定比例与敏感性结果。",
    ),
]

for row_idx, values in enumerate(rows, start=1):
    row = table.add_row()
    prevent_row_split(row)
    for col_idx, (cell, text, width) in enumerate(zip(row.cells, values, widths)):
        cell.width = Inches(width)
        set_cell_shading(cell, "EAF1F8" if row_idx % 2 else "FFFFFF")
        set_cell_border(cell)
        set_cell_margins(cell, top=110, start=100, bottom=110, end=100)
        add_table_cell_text(cell, text, bold=(col_idx == 0), size=9.2)

doc.add_paragraph().paragraph_format.space_after = Pt(0)

doc.add_page_break()

doc.add_heading("一、保真度 F 的构造方法", level=1)
add_body_paragraph(
    doc,
    "Q2 不是直接对某一条相关系数建模，而是先形成三类相关表示的共同观测值。"
    "Fisher-z 变换能够稳定相关系数，并在还原后保持 0 到 1 的相关尺度。"
    "因此 0.50、0.60 和 0.70 仍可直接解释为原始相关水平，不需要经过 z-score。",
    bold_lead="核心判断：",
)
add_bullet(
    doc,
    "主权重采用等权，因为现有数据没有证明某一种声学表示必然更重要。",
)
add_bullet(
    doc,
    "三种相关表示按同一重复编号配对，不能把三者当作独立样本。",
)
add_bullet(
    doc,
    "某距离缺失一种表示时，仅在可用表示之间重新归一化权重；三种全缺时剔除该观测。",
)
add_bullet(
    doc,
    "CRITIC 权重、逐一剔除一种表示和严格完整案例分析作为敏感性方案。",
)

doc.add_heading("二、退化曲线及参数", level=1)
add_body_paragraph(
    doc,
    "三类叫声分别拟合退化曲线。主模型采用 Hill-logistic，因为它能同时表达近距离平台、"
    "中距离快速下降和远距离噪声地板。主模型包含四个参数：近场平台 U、远距离地板 L、"
    "半衰距离 d50 和陡度 b。参数约束为 0 < U <= 1、0 <= L < U、d50 > 0、b > 0，"
    "并要求拟合曲线随距离单调不增。",
)

model_caption = doc.add_paragraph()
model_caption.paragraph_format.space_before = Pt(4)
model_caption.paragraph_format.space_after = Pt(4)
model_caption.paragraph_format.keep_with_next = True
mcr = model_caption.add_run("表 2  候选退化模型与参数")
set_run_font(mcr, size=10)
mcr.bold = True

model_table = doc.add_table(rows=1, cols=3)
model_table.alignment = WD_ALIGN_PARAGRAPH.CENTER
model_table.autofit = False
model_headers = ["模型", "参数", "在 Q2 中的角色"]
model_widths = [1.65, 1.45, 3.55]
for cell, text, width in zip(model_table.rows[0].cells, model_headers, model_widths):
    cell.width = Inches(width)
    set_cell_shading(cell, "1F4E79")
    set_cell_border(cell)
    set_cell_margins(cell)
    add_table_cell_text(
        cell,
        text,
        bold=True,
        color=RGBColor(255, 255, 255),
        size=9.5,
    )
set_repeat_table_header(model_table.rows[0])
prevent_row_split(model_table.rows[0])

model_rows = [
    ("Hill-logistic", "U, L, d50, b", "主模型。允许近距离平台和远距离噪声地板。"),
    ("带地板的指数模型", "U, L, k", "对照模型。检验简单指数衰减是否能解释尾部。"),
    ("四参数 logistic", "U, L, d50, k", "对照模型。检验 S 形衰减是否优于幂型 S 曲线。"),
]
for idx, values in enumerate(model_rows, start=1):
    row = model_table.add_row()
    prevent_row_split(row)
    for col_idx, (cell, text, width) in enumerate(zip(row.cells, values, model_widths)):
        cell.width = Inches(width)
        set_cell_shading(cell, "EAF1F8" if idx % 2 else "FFFFFF")
        set_cell_border(cell)
        set_cell_margins(cell)
        add_table_cell_text(cell, text, bold=(col_idx == 0), size=9.5)

doc.add_heading("模型选择", level=2)
add_body_paragraph(
    doc,
    "模型先用有界非线性最小二乘拟合。选择时同时检查 AICc、留一距离预测误差、"
    "残差随距离的系统变化、单调约束和 0 到 1 边界。"
    "若两个模型的 AICc 差距小于 2，优先采用参数更少的模型；"
    "若简化模型在 128 到 256 m 出现明显系统偏差，则采用 Hill-logistic。",
)

doc.add_heading("三、阈值、通讯距离与不确定区间", level=1)
threshold_caption = doc.add_paragraph()
threshold_caption.paragraph_format.space_before = Pt(4)
threshold_caption.paragraph_format.space_after = Pt(4)
threshold_caption.paragraph_format.keep_with_next = True
tr = threshold_caption.add_run("表 3  三档操作性识别阈值")
set_run_font(tr, size=10)
tr.bold = True

threshold_table = doc.add_table(rows=2, cols=3)
threshold_table.alignment = WD_ALIGN_PARAGRAPH.CENTER
threshold_table.autofit = False
threshold_headers = ["潜在识别", "一般识别", "可靠识别"]
threshold_values = ["0.50", "0.60", "0.70"]
threshold_widths = [2.05, 2.05, 2.05]
for cell, text, width in zip(threshold_table.rows[0].cells, threshold_headers, threshold_widths):
    cell.width = Inches(width)
    set_cell_shading(cell, "1F4E79")
    set_cell_border(cell)
    set_cell_margins(cell)
    add_table_cell_text(
        cell,
        text,
        bold=True,
        color=RGBColor(255, 255, 255),
        size=9.5,
    )
set_repeat_table_header(threshold_table.rows[0])
prevent_row_split(threshold_table.rows[0])

prevent_row_split(threshold_table.rows[1])
for cell, text, width in zip(threshold_table.rows[1].cells, threshold_values, threshold_widths):
    cell.width = Inches(width)
    set_cell_shading(cell, "EAF1F8")
    set_cell_border(cell)
    set_cell_margins(cell)
    add_table_cell_text(cell, text, bold=False, size=10)
    cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

add_body_paragraph(
    doc,
    "对每个叫声类型和阈值，在 4 到 256 m 的观测范围内寻找最远的满足 F(d) >= tau 的距离。"
    "若交点在范围内，报告具体距离；若到 256 m 仍未低于阈值，报告“至少 256 m”；"
    "若 4 m 处已低于阈值，则报告“当前范围内未达到标准”。"
    "大于 256 m 的模型值只作外推说明，不作为主要观测结果。",
)

doc.add_heading("不确定区间", level=2)
add_body_paragraph(
    doc,
    "对已有 300 个重复逐一拟合同类曲线并求阈值距离，再取 2.5% 与 97.5% 分位形成 95% 不确定区间。"
    "若部分重复在 256 m 处尚未穿过阈值，则使用删失标记而不是丢弃。"
    "该区间反映重复层面的不确定性，不应表述为野生企鹅总体的严格置信区间。",
)

doc.add_heading("四、敏感性分析", level=1)
add_body_paragraph(
    doc,
    "敏感性分析用于检验“哪类叫声更适合远距离通讯”是否依赖单一方法选择。固定比较以下组合："
    "等权、CRITIC 权重和逐一剔除一种相关表示；三档识别阈值；三个候选曲线；"
    "可用权重归一化与严格完整案例分析。对每个重复计算三类叫声的两两距离差，"
    "并报告差值为正的比例。不能只比较三个单独区间是否重叠。",
)

doc.add_heading("五、解释边界", level=1)
add_bullet(
    doc,
    "0.50、0.60 和 0.70 是操作性阈值，不是企鹅听觉实验直接测得的识别概率。",
)
add_bullet(
    doc,
    "结论限于 4 到 256 m 的传播实验范围；超出范围的值必须标注为模型外推。",
)
add_bullet(
    doc,
    "三类叫声的排序由数据决定，不预设 tv、mod 或 flat 的优势顺序。",
)
add_bullet(
    doc,
    "综合保真度反映声学结构相似性，行为响应概率由 Q3 单独建模，不能混用。",
)

doc.add_heading("方法结论", level=1)
add_body_paragraph(
    doc,
    "Q2 的最终方法链为：按重复对齐三类相关表示并以 Fisher-z 等权合成 F(d)；"
    "对三类叫声分别拟合有界单调退化曲线；在 0.50、0.60 和 0.70 三档阈值下反求 4 到 256 m 内的"
    "有效通讯距离；使用重复曲线构造不确定区间，并以权重、模型和缺失处理方案完成敏感性分析。"
)

# Set table widths at the grid level so Word rendering stays deterministic.
for current_table, table_widths in (
    (table, widths),
    (model_table, model_widths),
    (threshold_table, threshold_widths),
):
    for row in current_table.rows:
        for cell, width in zip(row.cells, table_widths):
            cell.width = Inches(width)
    tbl_grid = current_table._tbl.tblGrid
    for grid_col, width in zip(tbl_grid.gridCol_lst, table_widths):
        grid_col.set(qn("w:w"), str(int(width * 1440)))

doc.save(OUTPUT)
print(f"Saved: {OUTPUT}")
