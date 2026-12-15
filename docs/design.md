# Design — JFET Analyzer (Lab 05)

Design reviewed and approved by me.  
เหตุผลการอนุมัติ: ขอบเขตเล็กพอสำหรับ 1 คาบ (CLI + กราฟ + Q-point), โมดูลแยกตามหน้าที่ชัด, มี validation/หน่วยครบ และตรวจผลเทียบสมการมือได้

## 1) Problem Statement
นักศึกษาวิศวกรรมไฟฟ้าต้องการเครื่องมือ Python สำหรับคำนวณ Transfer Characteristic ของ N-channel JFET และหาจุดทำงาน DC Self-Bias จากพารามิเตอร์ที่กำหนด เพื่อให้เห็นความสัมพันธ์ของค่าไฟฟ้าและตรวจคำตอบที่คำนวณด้วยมือได้อย่างรวดเร็ว ลดความผิดพลาดจากการแทนค่าผิดช่วง/ผิดหน่วย

## 2) Functional Requirements
- **FR-01 (Transfer curve data):** โปรแกรมรับ `IDSS (mA)` และ `VP (V, < 0)` แล้วสร้างชุดข้อมูล `VGS -> ID` ในช่วง `VP <= VGS <= 0` โดยใช้สมการ Shockley
  - Input: `IDSS`, `VP`, `step`
  - Output: ตารางจุดข้อมูล (VGS, ID, region) และกราฟ `ID (mA)` vs `VGS (V)`
- **FR-02 (Self-bias Q-point):** โปรแกรมรับ `VDD, RD, RS, IDSS, VP` แล้วคำนวณจุดทำงาน self-bias
  - Input: `VDD (V)`, `RD (kΩ)`, `RS (kΩ)`, `IDSS (mA)`, `VP (V)`
  - Output: `IDQ (mA)`, `VGSQ (V)`, `VS (V)`, `VD (V)`, `VDSQ (V)`, `region/status`, `valid`
- **FR-03 (Validation & warning):** โปรแกรมตรวจพารามิเตอร์และช่วงโมเดล
  - Input: ค่าที่ผู้ใช้ป้อนทุกค่า
  - Output: ข้อความ error สำหรับ input/model-invalid (เช่น `VP>=0`, `VGS>0`, `IDSS<=0`) และ warning เมื่อ `VDS < VGS-VP` (ไม่อยู่ใน saturation ตามสมมติฐาน)

## 3) Non-functional Requirements
- **NFR-01 (Units clarity):** ทุกค่าแสดงหน่วยชัดเจน และระบบใช้หน่วยคงที่ `mA, kΩ, V` (mA*kΩ = V)
- **NFR-02 (Reproducibility/checkability):** รันซ้ำได้ด้วยคำสั่งที่ระบุใน README และให้ผลที่ตรวจเทียบสมการมือได้ (deterministic)
- **NFR-03 (Safe failure):** กรณี input/สภาวะนอกโมเดลต้องไม่รายงานว่าเป็นผลสำเร็จที่เชื่อถือได้

## 4) Acceptance Criteria
- **AC-01:** `IDSS=8 mA, VP=-4 V, VGS=0 V` -> ได้ `ID = 8 mA` (active)
- **AC-02:** `IDSS=8 mA, VP=-4 V, VGS=-4 V` -> ได้ `ID = 0 mA` (cutoff boundary)
- **AC-03:** `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` -> ได้ `IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V` และสถานะ saturation/valid
- **AC-04:** `VDD=6 V` (ค่าอื่นเหมือน AC-03) -> โปรแกรมต้องแสดง warning/not_saturation เพราะ `VDS < VGS-VP`
- **AC-05 (invalid):** `VP>=0` หรือ `VGS>0` -> โปรแกรมแสดง error ชัดเจนและไม่คำนวณผลหลอก

## 5) Out of Scope
- AC small-signal analysis, frequency response
- MOSFET/BJT models
- Web UI/Flask, ngspice integration, Playwright/MCP
- Automated unit test framework (ใช้การรันจริง + validation table ในคาบนี้)

## 6) Input / Output Contract

| Name | Type | Unit | Range / Rule | Notes |
|---|---:|---|---|---|
| IDSS | float | mA | > 0 | JFET drain saturation current |
| VP (VGS(off)) | float | V | < 0 | N-channel convention in this lab |
| VGS | float | V | VP <= VGS <= 0 (model) | VGS>0 invalid for this scope; VGS<=VP => cutoff |
| VDD | float | V | > 0 | Self-bias supply |
| RD | float | kΩ | >= 0 | Drain resistor |
| RS | float | kΩ | > 0 | Source resistor (self-bias needs RS>0) |

**Outputs (transfer):** list/table of `{VGS_V, ID_mA, region}` and plot image `outputs/transfer_curve.png` (axes labeled with units).  
**Outputs (self-bias):** `{IDQ_mA, VGSQ_V, VS_V, VD_V, VDSQ_V, region, valid, warning}`.  
**Invalid/untrusted case behavior:** raise/print clear error (invalid input) or return `valid=false` + warning (model not applicable) — never report false success.

## 7) Architecture / Data Flow

```text
+-------------------+      +--------------------+      +-------------------------+
| User Inputs (CLI) | ---> | Validate Inputs    | ---> | Transfer Model          |
| IDSS,VP,VGS sweep |      | units/ranges/signs |      | ID = IDSS*(1-VGS/VP)^2  |
| VDD,RD,RS         |      |                    |      | sweep VP..0 (loop)      |
+-------------------+      +--------------------+      +-----------+-------------+
                                         |                          |
                                         |                          v
                                         |              +-------------------------+
                                         |              | Results: table + plot   |
                                         |              | outputs/transfer_curve   |
                                         |              +-------------------------+
                                         |
                                         +-----------> +-------------------------+
                                                       | Self-Bias Solver        |
                                                       | bisection on VGS in     |
                                                       | [VP,0], compute VDS     |
                                                       | check saturation        |
                                                       +-----------+-------------+
                                                                   |
                                                                   v
                                                       +-------------------------+
                                                       | Results + Warning       |
                                                       | IDQ,VGSQ,VDSQ,status    |
                                                       +-----------+-------------+
                                                                   |
                                                                   v
                                                       +-------------------------+
                                                       | Student Verify          |
                                                       | hand calc + cases       |
                                                       +-------------------------+
```

**Module responsibilities:**
- `src/jfet_model.py`: validate JFET params, compute Shockley ID for one VGS, generate transfer curve points (loop)
- `src/self_bias.py`: validate bias inputs, solve Q-point by bisection in `[VP,0]`, compute voltages, check saturation/model validity
- `main.py`: CLI parsing, print results, save plot
- `docs/validation.md`: manual reference calculations and observed run results

## 8) Design Decisions / Trade-offs
- ใช้ **bisection** แทนการเลือกสูตรรากกำลังสองโดยตรง เพราะบังคับช่วงราก `[VP,0]` ได้ชัดและอธิบายง่าย
- ใช้ **CLI + matplotlib plot** (ไม่ใช้ web/GUI) เพื่อลด dependency และตรง scope
- หน่วย **mA, kΩ, V** เพื่อตรงกับตัวเลขในใบงานและลดการแปลงหน่วยตอนคำนวณมือ
- เมื่อไม่ผ่านเงื่อนไข saturation จะ **warning + valid=false** แทนการแสดงผลปลอมว่าใช้งานได้
