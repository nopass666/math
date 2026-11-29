# 2026 APMCM C题协作仓库

本仓库用于汇总 2026 APMCM C题的研究材料并支持队员协作。当前已上传 Q2 的完整分析代码、处理结果、矢量图、Word 说明和复现文档。

## 当前目录

- [`q2 yazeli/`](q2%20yazeli/)：Q2 声信传播退化与有效通讯距离
- [`q2 yazeli/README.md`](q2%20yazeli/README.md)：Q2 方法、结果和运行说明
- [`q2 yazeli/q2_analysis/`](q2%20yazeli/q2_analysis/)：结果表、作图数据和图表

## Q2 主要内容

Q2 对官方 Data03–11 中 `flat`、`mod`、`tv` 三类叫声分别计算频谱图相关、幅度谱相关和包络相关，并通过 Fisher-z 变换融合为综合保真度。随后比较 17 个退化模型变体，以四参数 logistic 曲线描述保真度随距离的下降，并输出 0.50、0.60、0.70 三档阈值下的有效通讯距离、bootstrap 区间及敏感性结果。

优化版还用 Data02 的 278 条配对播放/对照记录建立行为一致性模型。对照组定义为零声学输入，播放组映射到其叫声类型和距离对应的 Q2 保真度；三类行为均选择“保真度 + 群体规模”模型，并通过按实验整体留出的交叉验证和分层 bootstrap 检验。该层用于避免把声学相似度直接误称为企鹅识别概率。

完整结果和复现步骤请直接进入 [`q2 yazeli/README.md`](q2%20yazeli/README.md)。

## 协作方式

每名队员建议创建独立分支，例如：

```powershell
git switch -c p2-propagation
git fetch origin
git merge origin/main
```

不要提交账号、密码、Personal Access Token、`.env`、官方原始音频/视频或本机渲染缓存。官方数据来源、对应论文及使用边界已记录在 Q2 说明中。
