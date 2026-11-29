# AI 生成插画（豆包）· 使用说明与插入位置

> 生成工具：豆包（字节跳动）网页版图像生成，2026-11-30
> 人工改动：构图底稿由本队绘制；成图由队员裁切、检查、撰写图注
> **本目录的两张图是概念示意，不含任何数据**

---

## 1. fig1_scene_ai.png — 海上声通信

| 项 | 值 |
|---|---|
| 内容 | 发声企鹅 → 声波弧 → 受体企鹅；右侧列出三种响应类型；底部 4/32/256 m 距离标尺 |
| 尺寸 | 2142 × 1004 px |
| 插入位置 | **摘要页**（第 1 页，摘要正文之后） |
| 建议宽度 | `0.92\textwidth`（约 16 cm） |
| 占页 | 约 0.42 页 |
| 图内文字 | 已有英文标题与标注，**不要在图注里重复** |

**图注（可直接用）**：

```latex
\caption{At-sea acoustic communication in the African penguin. A foraging call
travels from the caller to a receiver, which may respond by raising its head,
vocalising, or approaching. Schematic; visual proportions are not to scale.}
```

**LaTeX**：

```latex
\begin{figure}[!htbp]
  \centering
  \includegraphics[width=0.92\textwidth]{figures_ai/fig1_scene_ai.png}
  \caption{...}
  \label{fig:scene}
\end{figure}
```

---

## 2. fig2_setup_ai.jpg — 回放实验布置

| 项 | 值 |
|---|---|
| 内容 | 科考船、船外水下扬声器（连缆绳）、声波弧、海面漂浮的企鹅群 |
| 尺寸 | 2048 × 1152 px |
| 插入位置 | **方法一节**（或引言末尾，介绍实验设计处） |
| 建议宽度 | `0.85\textwidth`（约 15 cm） |
| 占页 | 约 0.40 页 |
| 图内文字 | **无文字**，标注需后期加或全靠图注 |

**图注（可直接用）**：

```latex
\caption{Playback set-up at sea. A research vessel lowers an underwater speaker
over the side and broadcasts either a natural penguin call or a control sound to
a group of penguins resting at the surface; the distance between vessel and group
is varied between 5 and 200~m. Each group receives both treatments, so the
comparison is paired. Schematic; visual proportions are not to scale.}
```

⚠️ **待办**：这张图里没有文字标注。两个选择：

1. **靠图注说明**（最省事，推荐）——图注已经写清船、扬声器、企鹅群的关系
2. **后期加矢量标注**——`research vessel` / `underwater speaker` / `playback group` / `5–200 m`；需要在对齐时手调位置

---

## 3. fig2_setup_layout_reference.png — 构图底稿（不插入论文）

本队自绘的矢量构图，用作豆包图生图的参考。**仅存档，不进论文**。

它说明了生成时的构图约定：船在左、声波居中、企鹅群在右、距离可调。

---

## 4. 来源与人工改动（供 AI 使用说明引用）

| 环节 | 谁做的 |
|---|---|
| 构图设计（元素、位置、比例关系） | 本队 |
| 矢量构图底稿 | 本队（matplotlib 绘制） |
| 文字提示词（风格、禁止项） | 本队 |
| 线条与质感的绘制 | 豆包 |
| 候选图筛选 | 本队 |
| 裁切（删除生成图自带的一行说明文字） | 本队 |
| 图注、编号、正文说明 | 本队 |

**检查过的事**：无中文、无乱码文字、无第三方标识、无数据/测量值。

---

## 5. 与数据图的关系（重要）

**这两张是唯一的 AI 生成图。** 论文中所有数据图均由本队用 matplotlib 依据计算结果绘制：

| 图 | 内容 | 来源 |
|---|---|---|
| F2 | 声学指标分布 | 数据计算 |
| F3 | 八分类器基准 | 数据计算 |
| F6 | 响应率 × 情境 | 数据计算 |
| F7 | 潜时曲线 | 数据计算 |
| F8 | 通信有效性指数 | 数据计算 |
| F9 | 海上声景 | 本队矢量绘制（示意，非 AI） |

---

## 6. 页数提示

四张示意图（本目录 2 张 + F9 声景 + F0 诊断表）合计约 **1.7 页**。正文已 23 页、上限 25 页。

**优先级**：F9（结论）> fig1（摘要）> fig2（方法）> F0（诊断表）。

方法图最容易砍，因为正文文字已把实验设计讲清楚。
