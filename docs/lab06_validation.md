# Lab 06 — Engineering Validation: FET Bias & Q-Point Analyzer

หน่วยทั้งหมด: V, kΩ, mA และ K ใน mA/V²  
ผลด้านล่างเป็นผลรันจริงจาก `src/fet_engine.py` ผ่าน Web UI (`/api/analyze`)

## 1) Coverage — ครบ EE01–EE09

| Case | Device / Bias | Input | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status |
|---|---|---|---:|---:|---:|---|
| EE01 | JFET Fixed | VDD=15, RD=2, RS=0, IDSS=8, VP=−4, VG=−2 | 2.0000 | −2.0000 | 11.0000 | valid |
| EE02 | JFET Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 9.0000 | valid |
| EE03 | JFET Divider | VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100 | 4.1270 | −1.1270 | 6.7460 | valid |
| EE04 | d-MOSFET Fixed | VDD=15, RD=0.5, RS=0, IDSS=8, VP=−4, VG=+1 | 12.5000 | +1.0000 | 8.7500 | valid |
| EE05 | d-MOSFET Self | VDD=15, RD=0.5, RS=1, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 12.0000 | valid |
| EE06 | d-MOSFET Divider | VDD=15, RD=0.5, RS=0.2, IDSS=8, VP=−4, R1=400, R2=100 | 11.2660 | +0.7468 | 7.1138 | valid |
| EE07 | e-MOSFET Fixed | VDD=15, RD=2, RS=0, VT=2, K=1, VG=+4 | 4.0000 | +4.0000 | 7.0000 | valid |
| EE08 | e-MOSFET Divider | VDD=15, RD=2, RS=0.5, VT=2, K=0.5, R1=200, R2=100 | 2.0000 | +4.0000 | 10.0000 | valid |
| EE09 | e-MOSFET Feedback | VDD=12, RD=2, RS=0, VT=2, K=1, Gate→Drain via RG | 4.0000 | +4.0000 | 4.0000 | valid |

## 2) Equation Consistency — เปรียบเทียบสมการมือ 3 ตระกูล

### JFET — EE02 (Self-Bias)
- `VGS = −ID·RS = −ID·1`
- Shockley: `ID = 8(1 − VGS/(−4))² = 8(1 − ID/4)²`
- แทน `x=VGS` ได้ `x² + 10x + 16 = 0` → ราก `x = −2`, `x = −8`
- เลือก **physical root** `VGSQ = −2 V` (อยู่ใน `[VP,0]=[−4,0]`; ตัด `−8 V`)
- `IDQ = 2 mA`, `VDSQ = 15 − 2(2+1) = 9 V`, ตรวจ `9 ≥ −2−(−4)=2` ผ่าน
- ตรงกับโปรแกรม: `IDQ=2.0000, VGSQ=−2.0000, VDSQ=9.0000`

### d-MOSFET — EE04 (Fixed Bias, VGS บวก)
- `VGS = VG = +1 V` (RS=0)
- `ID = 8(1 − 1/(−4))² = 8(1.25)² = 12.5 mA`
- `VDS = 15 − 12.5·0.5 = 8.75 V`, ตรวจ `8.75 ≥ 1−(−4)=5 V` ผ่าน
- ตรงกับโปรแกรม: `IDQ=12.5000, VGSQ=1.0000, VDSQ=8.7500`

### e-MOSFET — EE09 (Drain-to-Gate Feedback)
- `IG≈0 → VG≈VD`; RS=0 → `VGS = VD = 12 − 2·ID`
- Square-law: `ID = K(VGS−VT)² = (12−2ID−2)² = (10−2ID)²`
- `4ID² − 41ID + 100 = 0` → ราก `ID = 4`, `ID = 6.25`
- ตรวจราก: `ID=6.25` ให้ `VGS = 12−12.5 = −0.5 V < VT=2` (ตัด); เลือก **`ID=4 mA`**
- `VGSQ = 4 V`, `VDSQ = 4 V`, ตรวจ `4 ≥ 4−2=2` ผ่าน
- ตรงกับโปรแกรม: `IDQ=4.0000, VGSQ=4.0000, VDSQ=4.0000`

### ตัวอย่างกรณี Divider (EE03)
- `VG = 15·100/(400+100) = 3 V` (ไม่เท่ากับ VGSQ)
- `VGS = 3 − ID·1`, `ID = 8(1 − VGS/(−4))²` → `ID² − 16ID + 49 = 0` → ราก `8 ± √15`
- เลือกรากที่อยู่ในช่วง `[−4,0]`: `IDQ = 8 − √15 ≈ 4.1270 mA`, `VGSQ ≈ −1.1270 V`
- `VDSQ = 15 − 4.1270(1+1) ≈ 6.7460 V ≥ VGS−VP ≈ 2.8730 V` ผ่าน

## 3) Graphical Q-point
- **กราฟ A (Transfer × Bias Line)** วาดจาก `graph_data()` ชุดเดียวกับผลคำนวณ: เส้น Transfer ตามสมการอุปกรณ์ และเส้น Bias `VGS = Vbias0 − ID·Reff` (Fixed RS=0 เป็นเส้นตั้ง) ตัดกันที่ `(VGSQ, IDQ)` ตรงกับตารางผลลัพธ์
- **กราฟ B (DC Drain Load Line)** วาดบนแกน `VDS–ID` ด้วย `ID = (VDD − VDS)/(RD + RS)` และวางจุด `Q = (VDSQ, IDQ)` ตรงกับผลคำนวณ (ไม่ได้นำ Shockley ไปตัดกับ Drain Load Line บนแกนคนละชุด)

## 4) Sensitivity — ปรับค่าแล้ว Q เปลี่ยนตามสมการ

| กรณี | การเปลี่ยน | IDQ | VGSQ | VDSQ | ทิศทาง/คำอธิบาย |
|---|---|---:|---:|---:|---|
| EE02 | RS = 0.5 kΩ | 3.0557 | −1.5279 | 7.3607 | RS ลด → เส้น Bias ชันขึ้น → ID เพิ่ม, VGS ลบน้อยลง |
| EE02 | RS = 1 kΩ (เดิม) | 2.0000 | −2.0000 | 9.0000 | — |
| EE02 | RS = 2 kΩ | 1.2192 | −2.4384 | 10.1231 | RS เพิ่ม → ID ลด, VGS ลบมากขึ้น, VDS เพิ่ม |
| EE07 | VG = 4 V (เดิม) | 4.0000 | 4.0000 | 7.0000 | — |
| EE07 | VG = 2.5 V | 0.2500 | 2.5000 | 14.5000 | VG ลด → ID ลดตาม (VGS−VT)² |
| EE07 | VG = 1.5 V | 0.0000 | 1.5000 | 15.0000 | `VGS ≤ VT` → **Cutoff** |

## 5) Model Limits & Warning (ER-02)

| กรณี | Input | Status | เหตุผลทางวงจร |
|---|---|---|---|
| EE02 VDD ต่ำ | VDD=6 (อื่นเหมือน EE02) | `model_not_applicable`, valid=False | root Shockley ให้ `VDS≈0 V < VGS−VP=2 V` → อยู่นอก Saturation ต้องใช้โมเดล Other Region จึงไม่ยืนยัน Q |
| EE07 VG ต่ำกว่า VT | VG=1.5 V | `cutoff`, valid=True | `VGS=1.5 V ≤ VT=2 V` → `ID≈0`, `VDS=VDD` |
| JFET VG บวก | VG=+2 V, Fixed | `invalid_input`, valid=False | อยู่นอกข้อจำกัด Gate reverse-bias ของ N-JFET ใน Lab นี้ |
| วงจรไม่เหมาะสม | JFET + Feedback | `invalid_input`, valid=False | Drain-to-Gate Feedback เป็นวิธีของ e-MOSFET ตามขอบเขตที่เรียน |

## 6) วิธีเปิดและตรวจซ้ำ
```bash
cd C:\Users\B6821241\Desktop\jfet-analyzer
python -m pip install flask
python app.py
# เปิด http://127.0.0.1:5000 เลือก EE01–EE09 หรือปรับพารามิเตอร์ได้ทันที
```

คำอธิบายทางวิศวกรรมเพิ่มเติมอยู่ใน `docs/design.md` และคำตอบLab 5 ใน `docs/validation.md`
