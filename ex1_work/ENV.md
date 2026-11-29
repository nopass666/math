# EX1 运行环境（已锁定）

- 解释器：`C:\ProgramData\Anaconda3\python.exe`（Python 3.14.6）
- 原因：系统 Python 3.15 无 pandas/scipy/sklearn 预编译轮子，源码编译缺 C 工具链
- 版本：numpy 2.4.6 / pandas 3.0.3 / scipy 1.18.0 / scikit-learn 1.9.0 / statsmodels 0.14.6 / matplotlib 3.11.0 / seaborn 0.13.2
- Q1 不需要 lifelines（仅 Q3 潜时模型使用）
- 原始数据：`2026APMCM_C_Q1Q3/data/raw/`（11 个官方 CSV，已被 .gitignore 忽略）

## 补充（2026-11-29）
- reportlab 5.1.2 已安装到用户 site-packages：`C:\Users\admin\AppData\Roaming\Python\Python314\site-packages`
- 注意：`python -I` 会屏蔽用户 site-packages，导致 `import reportlab` 失败；需要 reportlab 的脚本请用普通模式（不加 `-I`），项目代码为可信代码。
- 该安装未改动 Anaconda 主环境，不影响已有依赖。
