# md_docs index (read this first)

Converted from `docs/` for humans and AI. PDF body text is page-wise; equations in the PDF dumps are often mis-ordered. **Implement from `关键公式与指标.md`.**

## Read order

1. `chat.md` -- people, background, Luo's assignment to the algorithm engineer
2. `算法工程师工作指南.md` -- what Cheng Long does in the next two days, and the development schedule
3. `关键公式与指标.md` -- GR / NDR / NOGR / project iGR, ready to code
4. Internal Word conversions (below)
5. Four paper conversions (below)

## Internal documents

| File | Source | Role |
| --- | --- | --- |
| `类器官药敏_CTG联合AI图像分析.md` | docs/*.docx | Technical path: keep CTG as endpoint anchor; brightfield whole-well imaging for process and heterogeneity |
| `类器官药敏_CTG联合AI图像分析_虚拟药敏结果示例.md` | docs/*.docx | **Target report template**: fields, iGR bins, QC, joint readout, appendix formulas |
| `数据收集方案.md` | docs/*.docx | Pilot: 2 vacuolated PDOs, gemcitabine/paclitaxel, 0-72 h imaging + T0/T72 CTG |
| `算法部门任务讨论稿.md` | written for meeting | Algorithm-team discussion: table-5 step 5 tasks vs pilot data, decisions on scope/timeline |

Figures for the virtual report: `assets/` + stem of `类器官药敏_CTG联合AI图像分析_虚拟药敏结果示例.md`

## Papers (from Li Junhui)

Li: **Hafner GR is the methodology**. The other three are applications by different means. **NOGR is the AI-imaging paper**.

| File | Source | Role here |
| --- | --- | --- |
| `Growth_rate_inhibition_metrics_....md` | Hafner et al., Nat Methods 2016 | Origin: IC50/Emax confounded by division number; GR, GR50, GRmax |
| `A_normalized_drug_response_metric_....md` | Gupta et al., Commun Biol 2020 | Adds positive control; NDR covers kill vs inhibition |
| `Development_and_validation_of_the_Normalized_Organoid_Growth_Rate_....md` | Deben et al., Commun Biol 2024 | Closest to this project: BF AI segmentation + label-free death + NOGR |
| `Head_and_neck_tumor_organoid_biobank_....md` | Issing et al., 2025 | Application: organoid biobank + individualized response (radiation), not the core algorithm |

PDF figures: `assets/<matching prefix>/`

## Conversion notes

- Word: paragraphs, headings, tables, embedded figures extracted.
- PDF: per-page text, auto tables, bitmaps. Skip repeating "Author Manuscript" headers. Use the formula file for equations.
- Re-run Word conversion: `_convert_docx.py`
