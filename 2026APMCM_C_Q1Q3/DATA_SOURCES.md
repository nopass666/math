# 原始数据来源

本交接包**不包含**官方竞赛原始数据（避免在代码仓库中重复大体积或受版权约束的文件）。复现时需要从原处获取。

## 1. 官方赛题数据包

来源：2026 亚太杯官方网盘（官网 `http://www.apmcm.org` 比赛公告页给出）
本地解压路径示例：

```
C:\Users\86136\Downloads\2026 APMCM Problems B&C&D\...\2026 APMCM Problem C\date\
```

需要的文件（11 个 CSV + 2 个 R 脚本）：

| 文件 | 内容 |
|---|---|
| `Data01_AfricanPenguins_seasurface_calls_acoustics.csv` | 108 条叫声 × 11 列 |
| `Data02_AfricanPenguins_playbacks_data.csv` | 278 行回放实验 |
| `Data03`–`Data05` | 三类叫声的**频谱图**相关性（300×7） |
| `Data06`–`Data08` | 三类叫声的**幅度谱**相关性（300×7） |
| `Data09`–`Data11` | 三类叫声的**包络**相关性（300×7） |
| `Code1_AfricanPenguins_playbacks_analyses.R` | 原论文回放分析代码（brms） |
| `Code2_AfricanPenguins_signal_degradation.R` | 原论文退化分析代码 |

> 注意：该文件夹在 Windows 上的中文名可能是乱码（解压编码问题），用 `os.walk` 按 ASCII 前缀匹配定位，不要硬拼中文路径。

## 2. 数据原始出处

题面标注的数据来源：

```
https://zenodo.org/records/21376649
```

对应论文：

> Thiebault A., Huetz C., Aubin T., Pichegru L., Carpenter-Kling T., McInnes A., Charrier I.
> *Contact and recruit — the importance of acoustic communication in the foraging strategy of a flightless seabird.*
> Open Research Europe, 6: 343 (2026). DOI: 10.12688/openreseurope.24618.1

## 3. 本项目派生数据的目录约定

复现脚本预期：

```
data/raw/     ← 上述 11 个 CSV 放这里
out/tables/   ← 派生的 CSV 输出到这里
out/figures/  ← 图表 PDF 输出到这里
```

`code/` 下的脚本用 `Path(__file__).resolve().parents[1]` 定位项目根，不依赖绝对路径。
