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

### d-MOSFET Fixed Bias: กรณี VGS ลบ / ศูนย์ / บวก (EE04)
เปลี่ยนเฉพาะ `VG` จากชุด EE04 (`VDD=15, RD=0.5, RS=0, IDSS=8, VP=−4`) ใช้ Shockley ได้ทั้งสามกรณี:

| VG = VGS (V) | การคำนวณ ID | IDQ (mA) | VDSQ (V) | ตรวจ VDS ≥ VGS−VP |
|---:|---|---:|---:|---|
| −2 | `8(1 − (−2)/(−4))² = 2` | 2.0000 | 14.0000 | `14 ≥ 2` ผ่าน |
| 0 (Zero-Bias) | `8(1 − 0)² = 8` | 8.0000 | 11.0000 | `11 ≥ 4` ผ่าน |
| +1 (EE04) | `8(1 − 1/(−4))² = 12.5` | 12.5000 | 8.7500 | `8.75 ≥ 5` ผ่าน |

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
| EE07 | VT = 1.5 V (อื่นเหมือนเดิม, VG=4) | 6.2500 | 4.0000 | 2.5000 | `VT` ลด → `(VGS−VT)²` เพิ่ม → ID เพิ่ม, VDS ลด (`2.5 ≥ 4−1.5=2.5` ผ่านพอดี) |
| EE07 | VT = 2 V (เดิม) | 4.0000 | 4.0000 | 7.0000 | — |
| EE07 | VT = 2.5 V | 2.2500 | 4.0000 | 10.5000 | `VT` เพิ่ม → ID ลด, VDS เพิ่ม |

### ตัวอย่าง sensitivity ครบทุกกลุ่มพารามิเตอร์ (ผ่าน `/api/analyze` ทุกแถว Q กราฟตรงกับผลคำนวณ)

| กรณี | เปลี่ยนค่า | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status | ความหมายทางวงจร |
|---|---|---:|---:|---:|---|---|
| EE02 | VDD = 9 / 12 / 15 V | 2.0000 | −2.0000 | 3 / 6 / 9 | valid | Self-Bias ไม่เปลี่ยน ID/VGS (อิสระจาก VDD) แต่ VDS เพิ่มตาม VDD จนถึงขีดจำกัด Region |
| EE02 | IDSS = 6 / 8 / 10 mA | 1.8057 / 2.0000 / 2.1467 | −1.8057 / −2 / −2.1467 | 9.5830 / 9 / 8.5599 | valid | IDSS เพิ่ม → จุดตัด Shockley เลื่อนขึ้น ID เพิ่ม |
| EE02 | VP = −3 / −4 / −5 V | 1.6412 / 2.0000 / 2.3120 | −1.6412 / −2 / −2.3120 | 10.0764 / 9 / 8.0639 | valid | `|VP|` เพิ่ม → เปลี่ยนความโค้ง Shockley → ID เพิ่ม |
| EE01 | VG = −3 / −2 / −1 V | 0.5000 / 2.0000 / 4.5000 | −3 / −2 / −1 | 14 / 11 / 6 | valid | Fixed Bias เส้นตั้งเลื่อนตาม VG; VG ลบน้อยลง → ID เพิ่ม, VDS ลด |
| EE03 | R2 = 50 / 100 / 200 kΩ | 3.1548 / 4.1270 / 5.6411 | −1.4881 / −1.1270 / −0.6411 | 8.6904 / 6.7460 / 3.7178 | valid | R2 เพิ่ม → VG สูงขึ้น → ID เพิ่ม, VGS ลบน้อยลง |
| EE07 | K = 0.5 / 1 / 2 mA/V² | 2.0000 / 4.0000 / 8.0000 | 4 / 4 / 4 | 11 / 7 / −1 | valid / valid / **model_not_applicable** | K เพิ่ม → ID เพิ่มตาม `(VGS−VT)²`; ที่ K=2 ทำให้ `VDS=−1 V` → ปฏิเสธ Q |
| EE08 | R1 = 100 / 200 / 400 kΩ | 4.8020 / 2.0000 / 0.3431 | 5.0990 / 4 / 2.8284 | 2.9951 / 10 / 14.1421 | **model_not_applicable** / valid / valid | R1 น้อยเกิน → VG สูง → ID สูงจน `VDS < VGS−VT` |
| EE09 | RD = 1 / 2 / 3 kΩ | 7.2984 / 4.0000 / 2.7778 | 4.7016 / 4 / 3.6667 | 4.7016 / 4 / 3.6667 | valid | Feedback `VGS=VDD−ID·RD`; RD เพิ่ม → ID ลด, VGS/VDS ลด |

## 5) Model Limits & Warning (ER-02)

| กรณี | Input | Status | เหตุผลทางวงจร |
|---|---|---|---|
| EE02 VDD ต่ำ | VDD=6 (อื่นเหมือน EE02) | `model_not_applicable`, valid=False | root Shockley ให้ `VDS≈0 V < VGS−VP=2 V` → อยู่นอก Saturation ต้องใช้โมเดล Other Region จึงไม่ยืนยัน Q |
| EE07 VDD ต่ำ | VDD=6 (อื่นเหมือน EE07) | `model_not_applicable`, valid=False | `VDS < VGS−VT` หรือ `VDS≤0` → อยู่นอกแบบจำลอง Saturation |
| EE07 / JFET / d-MOSFET Cutoff | `VG=1.5<VT` / `VG=−4=VP` / `VG=−4=VP` | `cutoff`, valid=True | `VGS≤VT` หรือ `VGS≤VP` → `ID≈0`, `VDS=VDD` (รายงาน Cutoff ไม่ใช้ Shockley ต่อ) |
| JFET VG บวก | VG=+2 V, Fixed | `invalid_input`, valid=False | อยู่นอกข้อจำกัด Gate reverse-bias ของ N-JFET ใน Lab นี้ |
| Input ผิดช่วง | `VP≥0`, `IDSS≤0`, `VT≤0`, `K≤0`, `VDD≤0`, Self-bias `RS=0`, Divider `R1/R2=0` | `invalid_input`, valid=False | ตรวจ `validate_inputs()` ปฏิเสธก่อนคำนวณ พร้อมข้อความ error ชัดเจน |
| วงจรไม่เหมาะสม | JFET + Feedback, e-MOSFET + Self-Bias | `invalid_input`, valid=False | ไม่อยู่ในตาราง Device–Bias ที่เรียนใน Lab นี้ |

## 6) บทบาทของ RG และการอ่าน Schematic
- **RG ในแบบจำลอง DC อุดมคติ:** เพราะ gate current `IG ≈ 0` แรงดันตกคร่อม `RG` เท่ากับ `IG·RG ≈ 0 V` ดังนั้นค่า `RG` **ไม่เปลี่ยน** `VG`, `VGS` หรือ Q-point ในแบบจำลอง DC นี้ (จึงไม่ได้ใส่ `RG` เป็น Input ที่ต้องปรับ); หน้าที่จริงของ `RG` คือกำหนด input resistance และเป็นเส้นทางเบียส์เกตในวงจรจริง เช่น ป้องกัน gate ลอย และมีผลต่อเสถียรภาพ/สัญญาณ AC
- **สัญลักษณ์ใน Schematic:** JFET มีลูกศรเกตชี้เข้าช่องนำ (N-channel) และเกตแตะช่องนำโดยตรง ส่วน d-/e-MOSFET มีช่องว่างออกไซด์ระหว่างเกตกับช่องนำและ **ไม่มีลูกศรที่เกต** (IG≈0): d-MOSFET แสดงช่องนำเส้นทึบ, e-MOSFET แสดงช่องนำขาดเป็นช่วงพร้อมเส้นช่องนำเหนี่ยวนำแบบเส้นประ

## 7) คำตอบสรุปการเรียนรู้ (Lab 06)
1. **จุดตัด Transfer Characteristic กับ Bias Line ให้ผลทางวิศวกรรมอะไร?**  
   คือจุดที่สมการของอุปกรณ์ (`ID = IDSS(1−VGS/VP)²` หรือ `ID = K(VGS−VT)²`) สอดคล้องกับสมการวงจรไบอัส (`VGS = Vbias0 − ID·Reff`) พร้อมกัน จึงเป็นคำตอบเดียวที่เป็นไปได้ของ `VGSQ, IDQ` ( physical root ) แล้วนำไปหา `VDSQ = VDD − IDQ(RD+RS)` และตรวจ Region ต่อ

2. **เหตุใด e-MOSFET ต้องพิจารณา VT และวงจร Gate Bias ต่างจาก JFET?**  
   JFET/d-MOSFET เป็นอุปกรณ์ depletion ที่นำกระแสที่ `VGS=0` และใช้ `VP=VGS(off)<0` ในสมการ Shockley ส่วน e-MOSFET ต้องมี `VGS > VT > 0` ก่อนจึงเหนี่ยวนำช่องนำ แล้วใช้ square-law `ID=K(VGS−VT)²` และเมื่อ `VGS ≤ VT` ต้องรายงาน **Cutoff** ไม่ใช้ Shockley แทน ดังนั้น Gate Bias ของ e-MOSFET ต้องทำให้ `VG` สูงพอ (เช่น Divider หรือ Drain-to-Gate Feedback) มากกว่า `VT`

3. **การเปลี่ยน RS ส่งผลต่อเส้น Bias และ Q อย่างไร?**  
   เส้น Bias ในรูป `ID = (Vbias0 − VGS)/RS` มีความชัน `dID/dVGS = −1/RS` เมื่อ `RS` เพิ่ม ขนาดความชัน `1/RS` ลดลง (เส้น Bias ราบลงบนแกน `VGS–ID`) ทำให้จุดตัดเลื่อนไปทาง `IDQ` ลดลง, `VGSQ` ลบมากขึ้น (Self/Divider) และ `VDSQ = VDD − IDQ(RD+RS)` เพิ่มขึ้น; ตรงกับตาราง Sensitivity EE02 (`RS=0.5 → 1 → 2 kΩ` ได้ `IDQ=3.0557 → 2.0000 → 1.2192 mA`)

4. **Feedback Bias และ Self-Bias ต่างกันอย่างไรในการกำหนด VGS?**  
   Self-Bias ใช้ `VG ≈ 0` through `RG` ลงกราวด์ แล้ว `VGS = −ID·RS` (VGS เป็นลบเสมอ เหมาะกับ JFET/d-MOSFET) ส่วน Drain-to-Gate Feedback ต่อ Gate ผ่าน `RG` ไปที่ Drain (`IG≈0 → VG≈VD`) จึงได้ `VGS = VDD − ID(RD+RS)` ซึ่งเป็นลูปป้อนกลับจากกระแส Drain ทำให้ `VGS` บวกและสัมพันธ์กับ `ID` โดยตรง เหมาะกับ e-MOSFET ที่ต้องการ `VGS > VT`

5. **เพราะเหตุใดผล Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?**  
   สมการอุปกรณ์เป็นแบบจำลองเฉพาะบริเวณ (Saturation/Pinch-off) เท่านั้น รากทางคณิตศาสตร์อาจอยู่นอกช่วงฟิสิกส์ (`VP ≤ VGS ≤ 0` หรือ `VGS > VT`) หรือให้ `VDS` ไม่ผ่าน `VDS ≥ VGS−VP` / `VDS ≥ VGS−VT` / `VDS ≤ 0` เช่น EE02 ที่ `VDD=6 V` แม้แก้ Shockley+KVL ได้ `ID=2 mA, VGS=−2 V` แต่ `VDS=0 V < 2 V` จึงต้องแจ้ง `model_not_applicable` และไม่ยืนยัน Q นี้ (ต้องใช้โมเดล Other Region) รวมถึงกรณี `VGS ≤ VP` หรือ `VGS ≤ VT` ที่เป็น Cutoff

## 8) วิธีเปิดและตรวจซ้ำ
```bash
cd C:\Users\B6821241\Desktop\jfet-analyzer
python -m pip install flask
python app.py
# เปิด http://127.0.0.1:5000 เลือก EE01–EE09 หรือปรับพารามิเตอร์ได้ทันที
```

คำอธิบายทางวิศวกรรมเพิ่มเติมอยู่ใน `docs/design.md`, คำตอบ Lab 5 ใน `docs/validation.md`, กราฟ CLI `outputs/transfer_curve.png` และภาพหลักฐานการใช้งาน Web UI กรณี EE02 ที่ `outputs/lab06_web_ui_ee02.jpeg`
