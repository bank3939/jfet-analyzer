# FET Bias & Q-Point Analyzer (Lab 05 → Lab 06)

โปรเจกต์วิเคราะห์วงจรไบอัส DC ของ FET (N-channel):
- **Lab 05 (CLI):** JFET Transfer Characteristic และ Self-Bias Q-point (`python main.py ...`)
- **Lab 06 (Web UI):** ต่อยอดเป็นเว็บแอปวิเคราะห์ **JFET, d-MOSFET, e-MOSFET** ครบ 9 กรณี **EE01–EE09** (Fixed / Self / Voltage-Divider / Drain-to-Gate Feedback) พร้อม Schematic, Transfer × Bias Line, DC Drain Load Line และตรวจ Operating Region

> งานเดี่ยว ENG29 2121 — เริ่มโปรเจกต์ใหม่จาก Lab 5 (ไม่ต่อจาก BJT Simulator)

## Requirements
- Python 3.10+ (ทดสอบด้วย Python 3.12)
- `matplotlib` (สำหรับ CLI plot ใน Lab 05)
- `flask` (สำหรับ Web UI ใน Lab 06)

## Setup
```bash
python --version
python -m pip install matplotlib flask
```

## Project structure
```text
jfet-analyzer/
├── README.md
├── app.py               # Lab 06 Flask Web UI + /api/analyze
├── main.py              # Lab 05 CLI
├── src/
│   ├── __init__.py
│   ├── jfet_model.py    # Shockley transfer model (Lab 05)
│   ├── self_bias.py     # JFET self-bias solver (Lab 05)
│   ├── fet_engine.py    # Lab 06: 3 FET families x 4 bias methods, EE01-EE09
│   └── schematic.py     # Lab 06: DC bias schematic SVG generator
├── templates/index.html # Web UI
├── static/              # style.css
├── docs/
│   ├── ideas.md         # Lab 05 Before AI + AI review
│   ├── design.md        # Lab 05 requirements, contract, architecture
│   ├── validation.md    # Lab 05 manual reference + observed test cases
│   └── lab06_validation.md  # Lab 06 coverage, equations, graphs, sensitivity, limits
└── outputs/
    ├── transfer_curve.png           # Lab 05 CLI plot (Shockley + Q + load line)
    └── lab06_web_ui_ee02.jpeg       # Lab 06 Web UI evidence (EE02)
```

## Lab 06 — Web UI (เปิดระบบ)
```bash
python app.py
# เปิด http://127.0.0.1:5000
```
ในหน้าเว็บเลือก **Reference Case EE01–EE09** หรือเลือกชนิด FET/วงจรและปรับพารามิเตอร์ได้เลย ผล `IDQ, VGSQ, VDSQ, VG, VS, VD`, สถานะ/คำเตือน, สมการที่ใช้, Schematic, กราฟ Transfer × Bias Line และ DC Drain Load Line จะอัปเดตจาก Input ปัจจุบันทุกครั้ง

Validation และผลรันครบ 9 กรณี: `docs/lab06_validation.md`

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
