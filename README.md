# yaomin-CTG

CTG 3D as the endpoint ATP anchor, whole-well brightfield + AI for same-well process monitoring.

## Next task (algorithm engineer, Phase A)

Luo's assignment for these two days is **not** a segmentation model. It is:

1. Understand the problem, method, and expected report (`md_docs/` work guide)
2. List questions for Junhui (work guide section 7)
3. Ship an executable schedule (work guide section 5)
4. Code metrics that do **not** need lab images, tested on the virtual report

This repo now has (4): `src/ctg_ai` computes RV, GR, NDR, **iGR**, IC50/iGR50, plate QC, and joint rules. Gold standard: **oxaliplatin must not be called net-kill**.

Image backbones wait until the first internal brightfield frames arrive.

## Setup

```bash
python3 -m pip install -e ".[dev]"
python3 -m pytest
```

## Package layout

| Module | Role |
| --- | --- |
| `ctg_ai.metrics` | RV, F, B(t), GR, NDR, iGR |
| `ctg_ai.curve_fit` | Hill / interpolation IC50 and iGR50; `DoseNotReached` for 5-FU / erlotinib |
| `ctg_ai.qc` | Z-prime, CV, virtual-report plate gates |
| `ctg_ai.rules` | Table 2 iGR bins + Table 12 joint correction (`rule_id` in JSON) |
| `ctg_ai.virtual_report` | Tables 3-11 numbers used as unit-test gold |

Formulas: implement from `md_docs/` key-formula file, not the PDF dumps.

## Red lines

- Brightfield death-like is not an apoptosis mechanism
- Patient PDO result is not a prescription
- Sensitivity grade and mode of action are separate fields
- CCK-8 / live-dead dyes stay off the primary path
