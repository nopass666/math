from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image


BASE = Path(__file__).with_name("q2_analysis")
FIG = BASE / "docx_figures"
OUTPUT = Path(__file__).with_name("Q2_声学保真度与有效通讯距离完整说明.docx")

CALL_LABEL = {
    "flat": "平直型 flat",
    "mod": "调制型 mod",
    "tv": "双声部 tv",
}
MODEL_LABEL = {
    "logistic4": "Logistic（4 参数）",
    "hill4": "Hill-logistic（4 参数）",
    "weibull4": "Weibull（4 参数）",
    "gompertz4": "Gompertz（4 参数）",
    "logistic3_upper1": "Logistic（上界固定为 1）",
    "exp2": "指数（2 参数）",
    "exp3_floor": "带地板的指数",
    "power2": "幂律",
}
SCHEME_LABEL = {
    "equal_fisher": "等权 Fisher-z",
    "complete_fisher": "完整案例 Fisher-z",
    "info_fisher": "Q1 信息权重 Fisher-z",
    "critic_arithmetic": "CRITIC 算术融合",
    "entropy_geometric": "熵权几何融合",
    "spectrogram_only": "仅频谱图",
    "amplitude_only": "仅幅度谱",
    "envelope_only": "仅包络",
}


def set_run_font(run, name="Microsoft YaHei", size=11, bold=None):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    if bold is not None:
        run.bold = bold


def set_style_font(style, size, bold=False):
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    style._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), "Microsoft YaHei")
    style._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), "Microsoft YaHei")
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")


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
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for side, value in (
        ("top", top),
        ("start", start),
        ("bottom", bottom),
        ("end", end),
    ):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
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
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), size)
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), color)


def repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))


def add_table(
    doc,
    headers,
    rows,
    widths,
    font_size=9.0,
    center_columns=None,
):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_ALIGN_PARAGRAPH.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tbl_pr.append(layout)

    center_columns = set(center_columns or [])
    for index, (cell, text, width) in enumerate(
        zip(table.rows[0].cells, headers, widths)
    ):
        cell.width = Inches(width)
        set_cell_shading(cell, "1F4E79")
        set_cell_border(cell)
        set_cell_margins(cell, top=115, start=95, bottom=115, end=95)
        p = cell.paragraphs[0]
        p.alignment = (
            WD_ALIGN_PARAGRAPH.CENTER
            if index in center_columns
            else WD_ALIGN_PARAGRAPH.LEFT
        )
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(str(text))
        set_run_font(run, size=font_size, bold=True)
        run.font.color.rgb = RGBColor(255, 255, 255)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    repeat_table_header(table.rows[0])
    prevent_row_split(table.rows[0])

    for row_index, values in enumerate(rows, start=1):
        row = table.add_row()
        prevent_row_split(row)
        for col_index, (cell, text, width) in enumerate(
            zip(row.cells, values, widths)
        ):
            cell.width = Inches(width)
            set_cell_shading(
                cell, "EAF1F8" if row_index % 2 == 1 else "FFFFFF"
            )
            set_cell_border(cell)
            set_cell_margins(cell, top=100, start=90, bottom=100, end=90)
            p = cell.paragraphs[0]
            p.alignment = (
                WD_ALIGN_PARAGRAPH.CENTER
                if col_index in center_columns
                else WD_ALIGN_PARAGRAPH.LEFT
            )
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            run = p.add_run(str(text))
            set_run_font(run, size=font_size)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = Inches(width)
    for grid_col, width in zip(table._tbl.tblGrid.gridCol_lst, widths):
        grid_col.set(qn("w:w"), str(int(width * 1440)))
    return table


def body(doc, text, bold_lead=None, space_after=7):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.2
    if bold_lead and text.startswith(bold_lead):
        run = p.add_run(bold_lead)
        set_run_font(run, size=11, bold=True)
        run2 = p.add_run(text[len(bold_lead) :])
        set_run_font(run2, size=11)
    else:
        run = p.add_run(text)
        set_run_font(run, size=11)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.16
    run = p.add_run(text)
    set_run_font(run, size=10.5)
    return p


def caption_before(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, size=9.5, bold=True)
    return p


def figure_page(doc, title, image_path, caption, alt_text):
    doc.add_page_break()
    p = doc.add_paragraph(style="Heading 1")
    p.paragraph_format.space_before = Pt(0)
    run = p.add_run(title)
    set_run_font(run, size=15, bold=True)

    with Image.open(image_path) as image:
        width_px, height_px = image.size
    image_width = 6.55
    image_height = image_width * height_px / width_px

    p_image = doc.add_paragraph()
    p_image.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_image.paragraph_format.space_before = Pt(7)
    p_image.paragraph_format.space_after = Pt(7)
    p_image.paragraph_format.keep_with_next = True
    inline = p_image.add_run().add_picture(
        str(image_path), width=Inches(image_width)
    )
    inline._inline.docPr.set("name", Path(image_path).name)
    inline._inline.docPr.set("descr", alt_text)

    p_caption = doc.add_paragraph()
    p_caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_caption.paragraph_format.space_after = Pt(0)
    p_caption.paragraph_format.line_spacing = 1.12
    run = p_caption.add_run(caption)
    set_run_font(run, size=9.5)


def format_numeric(value, digits):
    return f"{float(value):.{digits}f}"


long = pd.read_csv(BASE / "q2_long.csv")
model_summary = pd.read_csv(BASE / "q2_model_global_summary.csv")
params = pd.read_csv(BASE / "q2_selected_parameters.csv")
distance_table = pd.read_csv(BASE / "q2_distance_table.csv")
ranking = pd.read_csv(BASE / "q2_ranking.csv")
weights = pd.read_csv(BASE / "q2_weight_schemes.csv")
sensitivity = pd.read_csv(BASE / "q2_sensitivity_distances.csv")
rank_stability = pd.read_csv(BASE / "q2_rank_stability.csv")
comparison = pd.read_csv(BASE / "q2_model_comparison.csv")
all_model_distances = pd.read_csv(BASE / "q2_all_model_distances.csv")
behavior = pd.read_csv(BASE / "q2_behavior_threshold_distances.csv")
model_uncertainty = pd.read_csv(BASE / "q2_model_uncertainty.csv")
transition = pd.read_csv(BASE / "q2_transition_evidence.csv")
profile_k = pd.read_csv(BASE / "q2_profile_k.csv")

doc = Document()
section = doc.sections[0]
section.orientation = WD_ORIENT.PORTRAIT
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = Inches(0.72)
section.bottom_margin = Inches(0.72)
section.left_margin = Inches(0.82)
section.right_margin = Inches(0.82)

set_style_font(doc.styles["Normal"], 11)
doc.styles["Normal"].paragraph_format.space_after = Pt(7)
doc.styles["Normal"].paragraph_format.line_spacing = 1.2
set_style_font(doc.styles["Title"], 24, True)
doc.styles["Title"].paragraph_format.space_after = Pt(9)
remove_paragraph_borders(doc.styles["Title"])
set_style_font(doc.styles["Heading 1"], 15, True)
doc.styles["Heading 1"].paragraph_format.space_before = Pt(11)
doc.styles["Heading 1"].paragraph_format.space_after = Pt(5)
doc.styles["Heading 1"].paragraph_format.keep_with_next = True
set_style_font(doc.styles["Heading 2"], 12, True)
doc.styles["Heading 2"].paragraph_format.space_before = Pt(8)
doc.styles["Heading 2"].paragraph_format.space_after = Pt(4)
doc.styles["Heading 2"].paragraph_format.keep_with_next = True
set_style_font(doc.styles["List Bullet"], 10.5)

doc.core_properties.title = "Q2 声学保真度与有效通讯距离"
doc.core_properties.subject = "Q2 数据处理、模型比较、距离与敏感性分析"
doc.core_properties.author = "APMCM C题研究团队"

title = doc.add_paragraph(style="Title")
run = title.add_run("Q2 声学保真度与有效通讯距离")
set_run_font(run, size=24, bold=True)
subtitle = doc.add_paragraph()
subtitle.paragraph_format.space_after = Pt(12)
run = subtitle.add_run("数据处理、模型选择与结果说明")
set_run_font(run, size=12, bold=True)

body(
    doc,
    "本说明汇总 Q2 的完整计算流程和结果，覆盖三种声学相关表示的融合、三类叫声的退化模型、"
    "三档识别阈值下的有效通讯距离、不确定区间和敏感性分析。最终结果表明，"
    "平直型叫声的有效距离最短；低阈值下调制型可能传播更远，而严格阈值下双声部叫声更稳健。",
    bold_lead="核心结论：",
)

doc.add_heading("一、Q2 完成了什么", level=1)
bullet(doc, "将 Data03-11 整理为 18,900 行三族相关长表，并保留全部缺失位置。")
bullet(doc, "用 Fisher-z 变换构造综合保真度 F(d)，主分析采用等权，并比较 Q1 信息权重、CRITIC、熵权和单族表示。")
bullet(doc, "比较 7 类、17 个退化模型变体，最终选择四参数 logistic 模型。")
bullet(doc, "计算 0.50、0.60、0.70 三档阈值下的距离和 95% bootstrap 不确定区间。")
bullet(doc, "比较三类叫声的排序、模型形式和权重敏感性，并分析行为标定阈值和双声部过渡带。")

doc.add_heading("二、数据处理与缺失情况", level=1)
body(
    doc,
    "每个观测按“叫声类型 × 重复编号 × 距离”对齐。18,900 行长表中包含 1,350 个缺失相关值；"
    "缺失不插补，综合保真度只在当前可用的声学表示上重新归一化权重。"
    "300 行是重复或 bootstrap 层观测，不应解释为 300 次独立野外实验。",
)

missing = (
    long.assign(missing=long["correlation"].isna())
    .groupby(["call_type", "distance_m"])["missing"]
    .sum()
    .unstack(fill_value=0)
    .reindex(["flat", "mod", "tv"])
)
missing_rows = []
for call_type, row in missing.iterrows():
    missing_rows.append(
        [CALL_LABEL[call_type]]
        + [str(int(row[int(distance)])) for distance in [4, 8, 16, 32, 64, 128, 256]]
    )
caption_before(doc, "表 1  各距离的三族相关缺失值总数")
add_table(
    doc,
    ["叫声类型", "4 m", "8 m", "16 m", "32 m", "64 m", "128 m", "256 m"],
    missing_rows,
    [1.35, 0.64, 0.64, 0.64, 0.64, 0.64, 0.68, 0.72],
    font_size=8.7,
    center_columns=range(1, 8),
)

doc.add_heading("三、综合保真度", level=1)
body(
    doc,
    "先对三种相关系数分别做 Fisher 变换，在可用表示之间求加权平均，再反变换回相关系数尺度。"
    "主分析采用等权，以避免在没有外部行为标定时预先认定某一种声学表示更重要。"
    "Q1 信息权重、CRITIC 和熵权结果用于敏感性分析。",
)
weight_rows = []
for _, row in weights.iterrows():
    weight_rows.append(
        [
            {"spectrogram": "频谱图", "amplitude": "幅度谱", "envelope": "包络"}[
                row["family"]
            ],
            format_numeric(row["equal"], 4),
            format_numeric(row["q1_information"], 4),
            format_numeric(row["critic"], 4),
            format_numeric(row["entropy"], 4),
        ]
    )
caption_before(doc, "表 2  不同融合方案的声学表示权重")
add_table(
    doc,
    ["声学表示", "等权", "Q1 信息", "CRITIC", "熵权"],
    weight_rows,
    [1.65, 1.0, 1.0, 1.0, 1.0],
    font_size=9.2,
    center_columns=[1, 2, 3, 4],
)
body(
    doc,
    "Fisher-z 是本文采用的方法，不是题面强制规定。它保留了 0 到 1 的相关尺度，"
    "因此 0.50、0.60、0.70 仍可直接作为相关阈值使用。",
)

doc.add_heading("四、退化模型比较与选择", level=1)
body(
    doc,
    "模型比较覆盖指数、幂律、带噪声地板指数、Weibull、logistic、Hill-logistic 和 Gompertz，"
    "并测试了强制近场平台、强制 1 米处相关为 1 等变体。所有候选曲线均检查单调性、"
    "是否保持在 0 到 1 以及远距离尾部行为。",
)

selected_models = [
    "logistic4",
    "hill4",
    "weibull4",
    "gompertz4",
    "logistic3_upper1",
    "exp2",
    "exp3_floor",
    "power2",
]
model_rows = []
for model in selected_models:
    row = model_summary[model_summary["model"] == model].iloc[0]
    status = (
        "候选主模型"
        if model == "logistic4"
        else (
            "通过指标筛选"
            if row["min_r2"] >= 0.94 and row["max_loo_rmse"] <= 0.10
            else "未选"
        )
    )
    model_rows.append(
        [
            MODEL_LABEL[model],
            str(int(row["n_parameters"])),
            format_numeric(row["mean_r2"], 3),
            format_numeric(row["min_r2"], 3),
            format_numeric(row["mean_loo_rmse"], 3),
            format_numeric(row["max_loo_rmse"], 3),
            status,
        ]
    )
caption_before(doc, "表 3  主要候选模型的综合比较结果")
add_table(
    doc,
    ["模型", "参数数", "平均 R²", "最小 R²", "平均 LOO", "最大 LOO", "结果"],
    model_rows,
    [1.75, 0.65, 0.8, 0.8, 0.9, 0.9, 1.2],
    font_size=8.2,
    center_columns=[1, 2, 3, 4, 5, 6],
)
body(
    doc,
    "最终选择四参数 logistic 模型。它同时具有近距离平台 U、远距离噪声地板 L、"
    "中点位置 d50 和衰减陡度 k，并满足单调、有界和可反解阈值的条件。"
    "主模型选择使用 7 个距离均值的 AICc、留一距离误差、边界与单调性共同判断；"
    "重复层 AICc 仅作为次级平局判据，不能解释为独立样本似然。",
    bold_lead="选择理由：",
)

param_rows = []
for _, row in params.iterrows():
    values = json.loads(row["parameters_json"])
    param_rows.append(
        [
            CALL_LABEL[row["call_type"]],
            format_numeric(values["L"], 4),
            format_numeric(values["U"], 4),
            format_numeric(values["d50"], 2),
            format_numeric(values["k"], 5),
        ]
    )
caption_before(doc, "表 4  四参数 logistic 模型的最终参数")
add_table(
    doc,
    ["叫声类型", "L", "U", "d50 (m)", "k"],
    param_rows,
    [1.7, 1.0, 1.0, 1.2, 1.2],
    font_size=9.2,
    center_columns=[1, 2, 3, 4],
)

doc.add_heading("五、有效通讯距离与不确定区间", level=1)
body(
    doc,
    "有效距离定义为 4 到 256 米范围内，拟合保真度保持不低于给定阈值的最大距离。"
    "对 300 个重复分别重拟合曲线并反求距离，再取 2.5% 和 97.5% 分位，"
    "形成 95% bootstrap 不确定区间。",
)

distance_rows = []
for _, row in distance_table.iterrows():
    upper = ">=256" if bool(row["ci_high_censored"]) else format_numeric(row["ci_high"], 1)
    distance_rows.append(
        [
            CALL_LABEL[row["call_type"]],
            format_numeric(row["threshold"], 2),
            format_numeric(row["distance_m"], 1),
            f"{format_numeric(row['ci_low'], 1)} 至 {upper}",
            str(int(row["n_bootstrap_fits"])),
        ]
    )
caption_before(doc, "表 5  三档阈值下的有效通讯距离及 95% 不确定区间")
add_table(
    doc,
    ["叫声类型", "阈值", "距离 (m)", "95% 区间 (m)", "有效拟合数"],
    distance_rows,
    [1.7, 0.8, 1.0, 1.65, 1.1],
    font_size=8.9,
    center_columns=[1, 2, 3, 4],
)
body(
    doc,
    "双声部叫声在 0.50 和 0.60 阈值下的区间上端为 256 米删失，表示部分重复曲线到实验最远距离仍未低于阈值。"
    "因此这些区间应解释为“至少 256 米”，不能作为精确上限。",
)

doc.add_page_break()

doc.add_heading("六、行为标定阈值情景", level=1)
body(
    doc,
    "除主分析的 0.50、0.60、0.70 名义阈值外，另用行为数据对应的 0.30、0.44、0.69 "
    "作为次级情景：分别对应发声、抬头和接近。该情景不替代主结果。"
    "当阈值距离噪声地板过近时，距离反解不稳定，因此不报告数值。",
)
behavior_rows = []
for _, row in behavior.iterrows():
    if row["status"] == "estimated":
        distance_text = format_numeric(row["distance_m"], 1)
    else:
        distance_text = "不适用"
    behavior_rows.append(
        [
            CALL_LABEL[row["call_type"]],
            {"vocal": "发声", "head_up": "抬头", "approach": "接近"}[row["behavior"]],
            format_numeric(row["threshold"], 2),
            distance_text,
            format_numeric(row["relative_height_above_floor"], 3),
        ]
    )
caption_before(doc, "表 6  行为标定阈值下的通讯距离情景")
add_table(
    doc,
    ["叫声类型", "行为", "阈值", "距离 (m)", "地板以上相对高度"],
    behavior_rows,
    [1.55, 0.9, 0.8, 1.0, 1.35],
    font_size=8.8,
    center_columns=[2, 3, 4],
)
body(
    doc,
    "双声部在 0.30 阈值上只比其噪声地板高约 0.021，占动态范围的 4.3%，"
    "该阈值下的交点对模型尾部非常敏感，因此标为不适用，避免给出伪精确距离。",
)

doc.add_page_break()

doc.add_heading("七、模型形式不确定性", level=1)
body(
    doc,
    "最终结论使用 logistic 曲线，同时将 Hill 和 Weibull 作为合理模型形式，"
    "用三个模型对应的阈值距离范围表示模型形式不确定性。",
)
uncertainty_rows = []
for _, row in model_uncertainty.iterrows():
    uncertainty_rows.append(
        [
            CALL_LABEL[row["call_type"]],
            format_numeric(row["threshold"], 2),
            format_numeric(row["logistic_distance_m"], 1),
            f"{format_numeric(row['range_low_m'], 1)} - {format_numeric(row['range_high_m'], 1)}",
        ]
    )
caption_before(doc, "表 7  logistic、Hill 和 Weibull 的阈值距离范围")
add_table(
    doc,
    ["叫声类型", "阈值", "logistic (m)", "三模型范围 (m)"],
    uncertainty_rows,
    [1.55, 0.8, 1.25, 1.7],
    font_size=8.8,
    center_columns=[1, 2, 3],
)

doc.add_page_break()

doc.add_heading("八、远距离过渡带与参数可辨识性", level=1)
body(
    doc,
    "双声部保真度在 64 到 128 米之间变化最快，但实验没有在这一区间设置中间观测点。"
    "因此 logistic 的陡度参数 k 可以描述曲线，但其精确数值受尾部形状假设影响。",
)
transition_rows = []
for _, row in transition.iterrows():
    if int(row["distance_m"]) not in (64, 128, 256):
        continue
    transition_rows.append(
        [
            CALL_LABEL[row["call_type"]],
            str(int(row["distance_m"])),
            format_numeric(row["mean_correlation"], 3),
            format_numeric(row["sd_correlation"], 3),
            str(int(row["n_correlation_values"])),
        ]
    )
caption_before(doc, "表 8  64、128、256 米处三种相关表示的均值与标准差")
add_table(
    doc,
    ["叫声类型", "距离 (m)", "平均相关", "标准差", "有效值数"],
    transition_rows,
    [1.65, 1.0, 1.2, 1.1, 1.05],
    font_size=8.8,
    center_columns=[1, 2, 3, 4],
)

profile_rows = []
for _, row in profile_k.iterrows():
    if row["touches_grid_boundary"] and row["k_high"] >= row["grid_high"] - 1e-9:
        high_text = f">={format_numeric(row['grid_high'], 1)}"
    else:
        high_text = format_numeric(row["k_high"], 4)
    profile_rows.append(
        [
            CALL_LABEL[row["call_type"]],
            format_numeric(row["k_mle"], 4),
            f"{format_numeric(row['k_low'], 4)} 至 {high_text}",
        ]
    )
caption_before(doc, "表 9  logistic 陡度 k 的 profile likelihood 区间")
add_table(
    doc,
    ["叫声类型", "k 点估计", "profile 区间"],
    profile_rows,
    [2.0, 1.25, 2.3],
    font_size=9.0,
    center_columns=[1, 2],
)

prob_rows = []
for comparison in ("tv-flat", "mod-flat", "tv-mod"):
    values = []
    for threshold in (0.50, 0.60, 0.70):
        row = ranking[
            (ranking["comparison"] == comparison)
            & (ranking["threshold"] == threshold)
        ].iloc[0]
        values.append(format_numeric(row["probability_left_greater"], 3))
    prob_rows.append([comparison.replace("-", " > "), *values])
caption_before(doc, "表 10  bootstrap 重复中前一类叫声距离更长的比例")
add_table(
    doc,
    ["比较", "阈值 0.50", "阈值 0.60", "阈值 0.70"],
    prob_rows,
    [1.8, 1.35, 1.35, 1.35],
    font_size=9.2,
    center_columns=[1, 2, 3],
)

doc.add_heading("九、敏感性分析与结论边界", level=1)
body(
    doc,
    "权重敏感性表明，平直型在全部方案和阈值下都排在最短位置。"
    "调制型与双声部的排序会随阈值与融合方案变化：低阈值下调制型更容易排第一，"
    "严格阈值下双声部更常排第一。因此不能把两者的差异解释为绝对优劣。",
)

sensitivity_wide = sensitivity.pivot_table(
    index="scheme",
    columns=["threshold", "call_type"],
    values="distance_m",
).reindex(SCHEME_LABEL)
sens_rows = []
for scheme in SCHEME_LABEL:
    values = sensitivity_wide.loc[scheme]
    sens_rows.append(
        [
            SCHEME_LABEL[scheme],
            *[
                (
                    format_numeric(values[(threshold, call_type)], 1)
                    if pd.notna(values[(threshold, call_type)])
                    else "<4"
                )
                for threshold in (0.50, 0.70)
                for call_type in ("flat", "mod", "tv")
            ],
        ]
    )
caption_before(doc, "表 11  不同融合方案在 0.50 和 0.70 阈值下的距离")
add_table(
    doc,
    ["融合方案", "0.50 flat", "0.50 mod", "0.50 tv", "0.70 flat", "0.70 mod", "0.70 tv"],
    sens_rows,
    [1.55, 0.82, 0.82, 0.82, 0.82, 0.82, 0.82],
    font_size=7.9,
    center_columns=range(1, 7),
)

first_counts = (
    rank_stability.groupby(["threshold", "first"]).size().unstack(fill_value=0)
)
rank_rows = []
for threshold in (0.50, 0.60, 0.70):
    row = first_counts.loc[threshold]
    rank_rows.append(
        [
            format_numeric(threshold, 2),
            str(int(row.get("flat", 0))),
            str(int(row.get("mod", 0))),
            str(int(row.get("tv", 0))),
            str(int(row.get("unreachable", 0))),
        ]
    )

doc.add_page_break()

caption_before(doc, "表 12  各融合方案中排名第一的次数")
add_table(
    doc,
    ["阈值", "flat 第一", "mod 第一", "tv 第一", "不可达"],
    rank_rows,
    [1.0, 1.3, 1.3, 1.3, 1.1],
    font_size=9.2,
    center_columns=[0, 1, 2, 3, 4],
)

doc.add_heading("结论", level=1)
body(
    doc,
    "Four-parameter logistic degradation curves provide the most balanced description of "
    "composite acoustic fidelity. Flat calls have the shortest effective range and this "
    "ordering is stable across model and weighting sensitivities. Modulated calls can cover "
    "larger distances at the lower recognition threshold, while two-voice calls retain higher "
    "fidelity in the far-distance tail and perform best under the strictest threshold. The "
    "modulated-versus-two-voice ranking remains threshold-dependent and should not be described "
    "as a conclusive universal ordering.",
)
body(
    doc,
    "行为标定结果与主结果方向一致：flat 和 mod 在发声、抬头、接近三种行为阈值下的距离依次缩短；"
    "双声部的 0.30 阈值因过于接近噪声地板而不报告距离。"
    "Hill、logistic 和 Weibull 在三个主阈值下给出的距离范围很窄，说明主要结论不依赖单一模型形式。",
)

doc.add_heading("解释边界", level=1)
bullet(doc, "0.50、0.60、0.70 是操作性阈值，不是实测企鹅识别概率。")
bullet(doc, "有效距离只适用于 4–256 米实验范围，更远距离属于模型外推。")
bullet(doc, "300 个重复不是 300 个独立野外样本；距离均值 AICc 为主判据，重复层 AICc 仅作次级判断。")
bullet(doc, "双声部在 256 米存在右删失，区间上界必须保留“至少 256 米”的解释。")
bullet(doc, "声学保真度不能代替 Q3 的行为响应概率。")
bullet(doc, "行为标定阈值只作为情景；0.30 阈值的确定存在循环性风险。")
bullet(doc, "双声部的快速过渡位于 64–128 米采样空档，k 的 profile 区间跨越较宽范围。")

figure_page(
    doc,
    "图 4  三类叫声的三种相关表示",
    FIG / "F4_signal_correlations.png",
    "图 4  flat、mod、tv 的频谱图、幅度谱和包络相关随距离的变化。误差条表示重复观测标准差，距离轴为对数尺度。",
    "Nine panel chart of signal correlations by call type and acoustic representation.",
)
figure_page(
    doc,
    "图 5  综合保真度与 logistic 退化曲线",
    FIG / "F5_composite_fidelity_fit.png",
    "图 5  综合保真度观测值、四参数 logistic 拟合曲线及 0.50、0.60、0.70 三档阈值。",
    "Composite fidelity, fitted logistic curves, and three recognition thresholds.",
)
figure_page(
    doc,
    "图 6  有效通讯距离及不确定区间",
    FIG / "F6_effective_distance_forest.png",
    "图 6  三类叫声在三种识别阈值下的有效距离。圆点为拟合距离，横线为 95% bootstrap 不确定区间，>=256 表示右删失。",
    "Forest plot of effective communication distances and bootstrap intervals.",
)
figure_page(
    doc,
    "图 7  融合权重敏感性",
    FIG / "F7_weight_sensitivity.png",
    "图 7  不同融合方案下三类叫声的有效距离。X 表示在 4 米处仍未达到该阈值。",
    "Sensitivity of effective distance to the acoustic-fidelity weighting scheme.",
)
figure_page(
    doc,
    "图 8  模型形式不确定性",
    FIG / "F8_model_form_uncertainty.png",
    "图 8  logistic、Hill 和 Weibull 三种合理模型下的保真度曲线及最小到最大模型范围。",
    "Model-form uncertainty bands for logistic, Hill, and Weibull fidelity curves.",
)
figure_page(
    doc,
    "图 9  行为标定阈值",
    FIG / "F9_behavior_calibrated_thresholds.png",
    "图 9  发声、抬头和接近对应的 0.30、0.44、0.69 阈值。双声部的 0.30 阈值接近其噪声地板，不用于距离反解。",
    "Behavior-calibrated thresholds for vocalization, head-up, and approach responses.",
)

doc.save(OUTPUT)
print(f"Saved: {OUTPUT}")
