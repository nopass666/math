# 概念与示意 figure（非数据）

> 这些图用于交代背景、实验布置、声景与诊断表，**不承载统计分析结果**。
> AI 生成图（豆包）仅作示意；图注明确写 "Schematic; visual proportions are not to scale."

## 1. `fig1_scene.png` — 海上声通信（摘要页）

- 内容：发声企鹅 → 声波 → 受体企鹅；三种响应；4/32/256 m 距离标尺
- 来源：豆包生成，队员裁切与检查；图内已有英文标注
- 建议：`width=0.92\textwidth`；约 0.42 页
- 图注：

```latex
\caption{At-sea acoustic communication in the African penguin. A foraging call
travels from the caller to a receiver, which may respond by raising its head,
vocalising, or approaching. Schematic; visual proportions are not to scale.}
```

## 2. `fig2_setup.jpg` — 回放实验布置（方法节）

- 内容：科考船、船外水下扬声器、声波、海面企鹅群
- 来源：豆包生成；图内无文字，信息由图注承担
- 建议：`width=0.85\textwidth`；约 0.40 页
- 图注：

```latex
\caption{Playback set-up at sea. A research vessel lowers an underwater speaker
over the side and broadcasts either a natural penguin call or a control sound to
a group of penguins resting at the surface; the distance between vessel and group
is varied between 5 and 200~m. Each group receives both treatments, so the
comparison is paired. Schematic; visual proportions are not to scale.}
```

## 3. `F9_soundscape.pdf` — 海上声景（§6 保护建议）

- 矢量 PDF；船/引擎噪声 20–500 Hz 与企鹅叫声 200–1500 Hz 的重叠
- 图底已有 "without masking the two-voice call reaches 129 m; a 10% loss of
  fidelity cuts it to 98 m, and at 20% no effective radius remains"
- 注意：该句来自旧 Q4 情景（mod 89.1 等），与 Q4 v2 的修正值不一致；插入前应
  改为 Q4 v2 的表述（E=0.5：39.83/91.98/128.06；20% 衰减点估计均低于 0.5，
  但上界仍有半径）。
- 建议：`width=0.92\textwidth`

## 4. `F0_mockup_design.pdf` — 三类叫声诊断表（§3 Q1）

- 矢量 PDF；波形、频谱与声源结构；F02 只存在于 two-voice
- 建议：`width=0.95\textwidth`；优先级较低（正文已用文字讲清）

## 来源

- `2026APMCM_C_Q1Q3/figures_ai/fig1_scene_ai.png`
- `2026APMCM_C_Q1Q3/figures_ai/fig2_setup_ai.jpg`
- `2026APMCM_C_Q1Q3/figures/F9_soundscape.pdf`
- `2026APMCM_C_Q1Q3/figures/F0_mockup_design.pdf`
- 插入方案：`2026APMCM_C_Q1Q3/插图插入方案.md`
