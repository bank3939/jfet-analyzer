# JFET Analyzer (Lab 05)

โปรเจกต์ Python สำหรับวิเคราะห์ N-channel JFET (DC):
- **Transfer Characteristic**: คำนวณและพล็อตกราฟ `ID vs VGS` ด้วยสมการ Shockley
- **Self-Bias Q-point**: หาจุดทำงาน DC (`IDQ, VGSQ, VDSQ`) และตรวจเงื่อนไข saturation

> งานเดี่ยว Lab 05 (ENG29 2121) — เริ่มโปรเจกต์ใหม่ ไม่ต่อจาก BJT Simulator

## Requirements
- Python 3.10+ (ทดสอบด้วย Python 3.12)
- `matplotlib` (สำหรับพล็อตกราฟ)

## Setup
```bash
python --version
python -m pip install matplotlib
```

## Project structure
```text
jfet-analyzer/
├── README.md
├── main.py
├── src/
│   ├── __init__.py
│   ├── jfet_model.py    # Shockley transfer model + curve generation
│   └── self_bias.py     # Self-bias Q-point solver (bisection) + checks
├── docs/
│   ├── ideas.md         # Before AI + AI review
│   ├── design.md        # Requirements, contract, architecture
│   └── validation.md    # Manual reference + observed test cases
└── outputs/
    └── transfer_curve.png
```

## Units convention
ใช้หน่วยคงที่ทั้งระบบ: **mA, kΩ, V** (เพราะ `mA * kΩ = V`)  
สัญลักษณ์: `VP = VGS(off) < 0` สำหรับ N-channel JFET ตามใบงาน

## How to run

### 1) Transfer characteristic (generate table + plot)
```bash
python main.py transfer --idss 8 --vp -4 --out outputs/transfer_curve.png

# plot with self-bias load line + Q-point intersection (จุดตัด)
python main.py transfer --idss 8 --vp -4 --rs 1 --out outputs/transfer_curve.png
```

ตัวอย่าง output (ย่อ):
```text
Transfer Characteristic (N-channel JFET, Shockley model)
IDSS = 8.0 mA, VP = -4.0 V, step = 0.1 V

   VGS (V)      ID (mA)     Region
------------------------------------
    -4.000       0.0000     cutoff
    ...
    -2.000       2.0000     active
    ...
     0.000       8.0000     active

Plot saved to: outputs\transfer_curve.png
```

### 2) Self-bias Q-point (normal case)
```bash
python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

ตัวอย่าง output:
```text
Self-Bias Q-Point (N-channel JFET)
Inputs: VDD=15.0 V, RD=2.0 kOhm, RS=1.0 kOhm, IDSS=8.0 mA, VP=-4.0 V

IDQ  = 2 mA
VGSQ = -2 V
VS   = 2 V
VD   = 11 V
VDSQ = 9 V
Region/Status = saturation
Valid (model assumptions hold) = True

OK: Q-point is within model assumptions (saturation).
Check: -IDQ*RS = -2 V (should match VGSQ)
```

### 3) Low-VDD case (model warning)
```bash
python main.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

ตัวอย่าง output:
```text
...
VDSQ = 0 V
Region/Status = not_saturation
Valid (model assumptions hold) = False

WARNING: Model not applicable (triode/ohmic region). Need VDS >= VGS-VP (2 V) but got VDS=0 V.
```

## Notes / model limits
- ใช้ Shockley equation เฉพาะช่วง `VP <= VGS <= 0` (N-channel JFET)
- `VGS <= VP` ถือเป็น cutoff (`ID ~ 0`)
- `VGS > 0` หรือ `VP >= 0` เป็น input/model-invalid สำหรับ scope นี้ (โปรแกรมจะ error)
- Q-point จะรายงาน `valid=True` เฉพาะเมื่อผ่านเงื่อนไข saturation: `VDS >= VGS - VP`

## Evidence
- Design: `docs/design.md`
- Ideas/review: `docs/ideas.md`
- Validation (manual + observed): `docs/validation.md`
- Transfer plot: `outputs/transfer_curve.png`
