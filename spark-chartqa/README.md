# DGX Spark 上中文柱状图问答的标题干扰与柱顶局部放大研究

本目录包含一台 DGX Spark 上的受控实验。问题固定为从六根柱中选出最高的一组。输入图由程序生成，图中嵌入的标题可能与数据矛盾。实验评估同一个模型在不同标题、尺寸和图像预处理下的表现。各版共用中文主实验记录，CVPR中文版另含96张新图上的两组实验。

- CVPR中文版（7页）参照[CVPR 2026论文集版式](https://github.com/cvpr-org/author-kit/tree/CVPR2026-v1%28latex%29)排版，按作者排序，蓝色引用编号与文献末尾的页码可双向跳转。[PDF](paper/CVPR-2026-zh/CV%20coursework.pdf) · [可编辑Word](paper/CVPR-2026-zh/CV%20coursework.docx)
- ICIP中文版（5页）沿用英文版的版面，正文和图表使用中文，参考文献保留原题。[PDF](paper/ICIP-2026-zh/CV%20coursework.pdf) · [可编辑Word](paper/ICIP-2026-zh/CV%20coursework.docx)
- 英文版（5 页）使用 [IEEE ICIP 2026 官方 Word 模板](https://2026.ieeeicip.org/wp-content/uploads/sites/4/2025/11/WordTemplate.docx)，按[匿名审稿版格式](https://2026.ieeeicip.org/author-kit/)排版。[PDF](paper/ICIP-2026/CV%20coursework.pdf) · [可编辑 Word](paper/ICIP-2026/CV%20coursework.docx)
- 中文版（7 页）沿用课程样稿格式。[PDF](paper/CV%20coursework.pdf) · [可编辑 Word](paper/CV%20coursework.docx)
- [参考文献及原文链接](paper/references.md) · [实验环境和文件哈希](environment.json)

## 实验记录

| 文件 | 包含的内容 |
|---|---|
| [预实验](results/pilot.jsonl) | 单独的 4 张图 × 10 条件。原始柱高差较大，用来确定正式实验的难度 |
| [主实验原始输出](results/trials.jsonl) | 192 张基础图 × 10 条件。每条包含生成参数、真实答案、模型原文、输入哈希、UTC 时间和计时 |
| [逐图预测](results/predictions.csv) | 同一张图的十个回答排在一行，可按图编号核对 |
| [分档准确率与时延](results/summary.csv) | 每个条件 192 次，g1、g3、g10、g40 是相应 48 张图中的答对数 |
| [服务端分项计时](results/profile.csv) | 输入处理与生成阶段的耗时中位数，以及按主实验顺序每 480 次划分时段后的 HTTP 耗时中位数 |
| [配对统计](results/paired.csv) | 同图改对数、改错数、净变化（百分点）、双侧精确 McNemar 检验及 Holm 校正 |
| [读标题对照](results/read_title.jsonl) | 各档前 12 张图 × 两尺寸，问题改为只读标题，答案改为第二名 |
| [模板识别对照](results/template.jsonl) | 已知版式、字体和柱色条件下的像素扫描与字形匹配，无模型调用 |
| [样式测试](results/shift.jsonl) · [汇总](results/shift_summary.csv) | 48 张新生成的近似等高图 × 5 条件，改变字体、柱宽、颜色、网格、标题和 JPEG 压缩 |
| [校验摘要](results/audit.json) · [逐图重绘检查](results/image-checks.txt) | 样本数量、格式、匹配关系及同一软件环境下的 PNG 字节复现 |

每个条件代号的首字母表示尺寸，S 为 320 × 224，L 为 960 × 672。第二个字母表示 N 中性标题、T 正确标题、F 误导标题、M 遮挡标题、L 去留白后统一拉伸、Z 柱顶局部放大。最后三种都从误导标题图出发。预处理读取原始分辨率的图像，在送入视觉模型前完成变换。SZ 无法恢复已经在低分辨率图像中丢失的信息。

## CVPR中文版第5、6节的补充实验

另用种子2712生成96张图，前两柱相差1、3个源像素的各48张。沿用主实验的模型、权重、视觉组件和解码设置。每张图有10个条件，共960次独立请求，另有4次预热。这里的代码都对应320×224像素输入，仅在补充实验内使用。

- 表5中N、T、F、D分别表示中性标题和指向第一、第二、第三名的标题。RF与RD沿用F与D的图像，改问标题声称谁居首。排序看answer，复述看stated，两者都以target记录评分标准。
- 表6中Z为遮挡标题后局部放大的基准，K在第74行添加16×16像素的同色色块。H沿用K的窗口，重采样前移除色块。R保留色块并改用每行至少32个高色差像素定位。Z和R最终输入逐图相同。图5与图6来自样本probe-g01-000，分别展示F、D和K、R在最后一次缩小前的图像。
- [原始输出](results/probes.jsonl) · [逐图答案](results/probe_predictions.csv) · [表5、6的计数](results/probe_summary.csv) · [六组独立于主实验进行Holm校正的配对检验](results/probe_paired.csv) · [一致性核验](results/probe_audit.json) · [图例宽度测试](results/probe_width.csv) · [样图](results/probe_examples)
- 宽度实验只运行定位程序，7种宽度共672次检查。one_pixel和count_32分别统计两条规则找对柱顶的图数。宽度达到32像素时两者都失效。补充问答不用于主实验时延估计。

从归档输出离线重算统计可执行 `python3 src/analyze_probes.py --folder results`。在原绘图环境添加 `--images` 可重绘并核验960个输入哈希，同时生成宽度测试结果和样图。按下文第1至3步启动推理服务后，可在第二个终端单独重跑补充实验，使用新的输出目录。

```bash
python3 src/probes.py --out rerun-probes
python3 src/analyze_probes.py --folder rerun-probes --images
```

## 不运行模型，复核统计结果

在本目录操作。Python 3.12 及 Pillow、requests 足以从原始记录重算指标，无需 GPU、网络或字体。分析脚本会重写本目录结果文件夹中的汇总文件，原始 JSONL 保持不变。若要保留全部归档文件不动，可先复制 results 到新目录并传入 `--folder`。

```bash
python3 src/analysis.py
```

## 重新运行推理

1. 在 Ubuntu 24.04 上准备 Python 3.12、系统包 python3-pil、python3-requests 和 fonts-noto-cjk。软件、字体及权重哈希详见 [environment.json](environment.json)。其他平台可通过 `CHART_FONT_DIR` 指向含相同字体的目录。字体栅格化、JPEG 和 PNG 压缩库的差异可能改变图片哈希。
2. 准备与记录一致的 CUDA 版 [llama.cpp](https://github.com/ggml-org/llama.cpp) 和 [MTP 版语言权重](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF/blob/5bc3e238d916f48a861bac2f8a1990a0e9b7e98d/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf)，另取 [F16 视觉组件](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF/blob/a483e9e6cbd595906af30beda3187c2663a1118c/mmproj-F16.gguf)。普通语言权重仓库有同名文件，请按 SHA-256 区分。实验不开启推测解码。仓库不含权重。
3. 在第一个终端指定文件路径，启动仅监听回环地址的实验服务。若服务端口已被使用，可同时修改启动脚本与推理脚本中的端口。

```bash
export LLAMA_SERVER=/path/to/llama-server
export MODEL=/path/to/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf
export MMPROJ=/path/to/mmproj-F16.gguf
bash src/serve.sh
```

4. 等待模型就绪，在第二个终端从本目录执行下列命令。脚本只使用新的输出路径，默认写入 rerun。结束后在第一个终端按 Ctrl+C 停止本次启动的服务。

```bash
bash src/reproduce.sh rerun
```

单独运行 `python3 src/charts.py` 可以检查各标题在相同处理后是否逐像素一致。使用 `python3 src/examples.py` 可重绘论文样例。使用 `python3 src/check_images.py` 可在原始字体与软件版本下验证归档图片哈希。预实验沿用较大的柱间距和较宽的放大窗口。服务器预热不计入任何实验行。计时在设备本地进行，其他任务、运行时版本和温度均可影响时延。

## 论文和插图

CVPR中文版包含六张Word原生表格，其他版本包含四张。表1的答对数和表3的客户端耗时见summary.csv，表2的配对差值见paired.csv，表4的样式测试见shift_summary.csv。服务端计时见profile.csv。CVPR版和ICIP版采用Letter双栏排版，不列作者或页脚页码。PDF从Word导出，并按原位置嵌入较高分辨率的插图。

CVPR版和ICIP版的第4.1和4.3节进一步分析了[predictions.csv](results/predictions.csv)中的同图回答。比较ST和SF可以找到10张回答改变的小图。筛选SF和SM都与answer不同的行可得到13个错误仍然存在的样本，其中12行的SZ与answer相同。

7 页课程样稿版的插图复现脚本为 [paper_figures.py](src/paper_figures.py)。先从项目目录运行 python3 src/examples.py 取得样图，归档也附有样图。安装 ReportLab、Pillow 和 Arial 字体，运行 python3 src/paper_figures.py 即可在 rerun-figures 生成六幅矢量图。非 Windows 环境可将 FIGURE_FONT_DIR 设为含 arial.ttf、arialbd.ttf 的目录。

## 适用范围

只处理共同零基线、单系列、固定版式的合成柱图。局部放大保持柱高顺序，但破坏比例关系，不应用于读出具体数值或比较倍率。图中遮挡区域、色差阈值和坐标采用已知版式参数。测试没有比较不同硬件、模型或量化等级。报告的链路时间包含图像预处理、编码、回环请求与响应解析，不包含模型加载和数据集绘制。
