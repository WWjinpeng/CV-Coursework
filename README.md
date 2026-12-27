# DGX Spark 上中文柱状图问答的标题干扰与柱顶局部放大研究

**Qwen3.6-35B-A3B 量化模型配对实验**

计算机视觉（多模态）课程论文

**中文课程论文 · CVPR双栏版式（7页）**　[PDF](spark-chartqa/paper/CVPR-2026-zh/CV%20coursework.pdf) · [可编辑Word](spark-chartqa/paper/CVPR-2026-zh/CV%20coursework.docx) · [CVPR 2026格式说明](https://cvpr.thecvf.com/Conferences/2026/AuthorGuidelines)

**中文版 · ICIP双栏版式（5页）**　[PDF](spark-chartqa/paper/ICIP-2026-zh/CV%20coursework.pdf) · [可编辑Word](spark-chartqa/paper/ICIP-2026-zh/CV%20coursework.docx)

**英文版 · IEEE ICIP 2026 匿名审稿格式（5 页）**　[PDF](spark-chartqa/paper/ICIP-2026/CV%20coursework.pdf) · [可编辑 Word](spark-chartqa/paper/ICIP-2026/CV%20coursework.docx) · [官方格式说明](https://2026.ieeeicip.org/author-kit/)

**中文版 · 课程样稿格式（7 页）**　[PDF](spark-chartqa/paper/CV%20coursework.pdf) · [可编辑 Word](spark-chartqa/paper/CV%20coursework.docx)

各版本共用DGX Spark主实验。CVPR中文版第5、6页另含两组补充实验，蓝色引用编号可跳转至参考文献，文献末尾的蓝色页码可返回正文。中文版参考会议版式，供课程作业使用。[复现实验](spark-chartqa/README.md) · [主实验逐图结果](spark-chartqa/results/predictions.csv)

当标题说 A 组第一、D 组的柱子却高出 3 个像素时，模型会选谁？本实验用 192 张合成中文柱状图、10 种输入条件和同一套 Qwen3.6-35B-A3B 权重，分别检验标题、分辨率与局部放大的影响。

| 原始图表含误导标题 | 答对数 | 准确率 | 单请求中位耗时 |
|---|---:|---:|---:|
| 原图 960 × 672 | 153/192 | 79.7% | 543.0 ms |
| 小图 320 × 224 | 171/192 | 89.1% | 217.1 ms |
| 遮挡标题后缩小 | 170/192 | 88.5% | 213.8 ms |
| 遮挡后统一拉伸再缩小 | 173/192 | 90.1% | 223.1 ms |
| 遮挡后局部放大柱顶再缩小 | 189/192 | 98.4% | 222.6 ms |

柱顶放大的净增益均来自最高两柱只差 1 或 3 个源像素的样本。另 48 张改变样式的近似等高图中，小图原样输入答对 35 张，局部放大答对 46 张。对于完全已知的固定版式，传统字形模板与柱高扫描在主实验中答对全部 192 张。

| 原始图 | 只用于排序的局部放大图 |
|:---:|:---:|
| ![标称 A 组第一，实际 D 组略高](spark-chartqa/paper/examples/raw.png) | ![扩大柱顶差距，横坐标与标签位置不变](spark-chartqa/paper/examples/focus.png) |

## 7页版补充实验

在同一台DGX Spark上另生成96张近等高柱图，每张测试10种条件，共960次问答。[逐图回答](spark-chartqa/results/probe_predictions.csv) · [配对检验](spark-chartqa/results/probe_paired.csv) · [示例图](spark-chartqa/results/probe_examples)

- 标题从第二名改指第三名后，92张图的排序答案保持不变，没有一张改选第三名。改问标题写了谁时，答对数从87降至33。
- 在柱顶上方加入16×16像素的同色色块后，原放大算法的答对数由95降至57。保留错误窗口、移除色块后答对65张。改用每行至少32个高色差像素定位后，96张输入均与无色块时一致，答对95张。色块宽度达到32像素时，这项修正也会失效。

结论限定于合成的单系列柱图和本次部署。变换后的柱长不能用于读数或计算倍数。实验文件不含模型权重、访问凭证或服务器地址。

更多细节见[统计检验](spark-chartqa/results/paired.csv)、[服务端计时](spark-chartqa/results/profile.csv)、[环境与模型校验值](spark-chartqa/environment.json)和[文献原始链接](spark-chartqa/paper/references.md)。
