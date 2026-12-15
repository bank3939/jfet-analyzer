# Validation — JFET Analyzer

ทดสอบด้วยการรันโปรแกรมจริง (`python main.py ...`) และเทียบกับการคำนวณสมการมือ
หน่วยที่ใช้: mA, kΩ, V

## Manual reference calculations (shown)

### Transfer case (J3) — Shockley equation
สูตร: `ID = IDSS * (1 - VGS/VP)^2` (ใช้เมื่อ `VP <= VGS <= 0`)

กำหนด `IDSS = 8 mA, VP = -4 V, VGS = -2 V`
- `1 - VGS/VP = 1 - (-2 / -4) = 1 - 0.5 = 0.5`
- `ID = 8 * (0.5)^2 = 8 * 0.25 = 2 mA`

ผลคำนวณมือ: **ID = 2 mA**

### Self-bias case (J4) — physical root selection
สูตร:
- `VGS = -ID * RS`
- `ID = IDSS * (1 - VGS/VP)^2`
- `VDS = VDD - ID*(RD + RS)`

กำหนด `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`
- จาก `RS=1 kΩ`: `VGS = -ID*1 = -ID` (หน่วย mA*kΩ = V)
- แทนใน Shockley: `ID = 8*(1 - (-ID)/(-4))^2 = 8*(1 - ID/4)^2`
- ให้ `x = VGS = -ID` => `-x = 8*(1 + x/4)^2 = 8 + 4x + x^2/2`
- จัดรูป: `x^2/2 + 5x + 8 = 0` => `x^2 + 10x + 16 = 0`
- แยกตัวประกอบ: `(x + 2)(x + 8) = 0` => ราก `x = -2`, `x = -8`
- **เลือก physical root:** ต้องอยู่ในช่วง `[VP, 0] = [-4, 0]` ดังนั้นเลือก `VGSQ = -2 V` (ทิ้ง `-8 V` เพราะนอกช่วง)
- `IDQ = -VGSQ/RS = 2 mA`
- `VD = VDD - IDQ*RD = 15 - 2*2 = 11 V`
- `VS = IDQ*RS = 2 V`
- `VDSQ = VD - VS = 9 V` (หรือ `15 - 2*(2+1)=9 V`)
- ตรวจ saturation (N-JFET): `VDS >= VGS - VP` => `9 >= -2 - (-4)` => `9 >= 2` ผ่าน

ผลคำนวณมือ: **IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, saturation**

## Test cases (actual runs)

| Case | Input / Condition | Expected | Observed (from program) | PASS/FAIL |
|---|---|---|---|---|
| J1 Transfer boundary | `IDSS=8 mA, VP=-4 V, VGS=0 V` | `ID = IDSS = 8 mA` (active) | `python main.py transfer --idss 8 --vp -4` แสดงแถว `VGS=0.000, ID=8.0000, active` | PASS |
| J2 Cutoff boundary | `IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP)` | `ID ~ 0 mA` (cutoff) | transfer output แสดง `VGS=-4.000, ID=0.0000, cutoff`; direct check `shockley_id(-4,8,-4)=TransferPoint(vgs_v=-4, id_ma=0.0, region='cutoff')` | PASS |
| J3 Transfer point | `IDSS=8 mA, VP=-4 V, VGS=-2 V` | `ID = 2 mA` โดย Shockley (คำนวณมือด้านบน) | transfer output แสดง `VGS=-2.000, ID=2.0000, active`; direct check ให้ `id_ma=2.0` | PASS |
| J4 Self-bias normal | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` | `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V`, อยู่ใน saturation (`VDS >= VGS-VP` => `9>=2`) | `python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4` => `IDQ=2 mA, VGSQ=-2 V, VS=2 V, VD=11 V, VDSQ=9 V, Region=saturation, Valid=True`, check `-IDQ*RS=-2 V` | PASS |
| J5 Low VDD warning | `VDD=6 V` (อื่นเหมือน J4) | ได้ root เดิมทางสมการ (`VGSQ=-2, IDQ=2`) แต่ `VDSQ=0 V < 2 V` จึงต้องเตือน model not applicable / not_saturation | `python main.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4` => `IDQ=2 mA, VGSQ=-2 V, VDSQ=0 V, Region=not_saturation, Valid=False`, WARNING: `Need VDS >= VGS-VP (2 V) but got VDS=0 V` | PASS |
| J6 Invalid input | `VGS > 0` หรือ `VP >= 0` | ต้อง reject ด้วย error ชัดเจน ไม่คำนวณต่อ | `shockley_id(0.5,8,-4)` => `ValueError: VGS=0.5 V is outside this lab model...`; `validate_jfet_params(8,2)` => `ValueError: VP (VGS(off)) must be negative...` | PASS |

## Command evidence

```text
python main.py transfer --idss 8 --vp -4 --out outputs/transfer_curve.png
python main.py bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
python main.py bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

Observed key outputs:
- Transfer: จุดปลาย `VGS=-4 -> ID=0.0000 (cutoff)`, `VGS=-2 -> ID=2.0000`, `VGS=0 -> ID=8.0000`; บันทึกกราฟที่ `outputs/transfer_curve.png`
- Bias J4: `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, saturation, Valid=True`
- Bias J5: `IDQ=2 mA, VGSQ=-2 V, VDSQ=0 V, not_saturation, Valid=False` พร้อม warning

## Notes
- ทุกกรณีที่ทดสอบให้ผลสอดคล้องกับสมการมือ/เงื่อนไขโมเดล (PASS)
- กรณี J5 แสดงให้เห็นว่าผ่านสมการ Shockley+KVL ไม่ได้แปลว่าใช้งานได้เสมอ ต้องผ่านเงื่อนไข saturation ด้วย
- กรณี invalid input ถูก reject ก่อนให้ผลคำนวณ
