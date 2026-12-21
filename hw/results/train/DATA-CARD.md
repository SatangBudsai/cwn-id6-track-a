# DATA-CARD · CoolerCheck · `hw-6a-6ne9uh`

| เรื่อง | ค่า |
|---|---|
| Dataset | `soda-bottles` v4 · Roboflow 100 · CC BY 4.0 · source: Roboflow API roboflow-100/soda-bottles/4 (yolov8) |
| seed (`SEED` จาก NONCE) | `4086300790` |
| ชุดที่ใช้ | Training Set ทั้งหมด → `train` · Validation Set ทั้งหมด → `val` (เลือก checkpoint และ `conf_threshold`) |
| Test Set | **ไม่ใช้** · ลบทันทีหลังดาวน์โหลด (zip: ไม่แตกไฟล์ test/ เลย) · คำนวณเฉพาะ sha256 ของภาพ 216 ภาพในหน่วยความจำเพื่อตรวจภาพซ้ำ (K6) |
| ชุดวัดผลลับที่ใช้กันซ้ำ | `/root/hidden_eval/manifest.csv` |
| ชื่อคลาสใน data.yaml ต้นฉบับ | `['coca-cola', 'fanta', 'sprite']` → จับคู่ด้วยชื่อ: coca-cola→0 (`cola`) · fanta→1 · sprite→2 |

## จำนวนภาพและกรอบแยกตามคลาส

| split | ภาพ | ที่ไฟล์โจทย์กำหนด | กรอบ cola | กรอบ fanta | กรอบ sprite | กรอบรวม | เฉลี่ยขวด/ภาพ | ภาพที่มี cola | มี fanta | มี sprite |
|---|---|---|---|---|---|---|---|---|---|---|
| train | 1547 | 1547 | 14556 | 13535 | 14665 | 42756 | 27.6 | 1489 | 1494 | 1495 |
| val | 486 | 486 | 3144 | 2993 | 3207 | 9344 | 19.2 | 480 | 477 | 480 |

## การกระจายสถานะจากเฉลย (R1–R4 + G7)

| split | OK | WARN | ALERT | INVALID |
|---|---|---|---|---|
| train | 1253 (81.0%) | 191 (12.3%) | 103 (6.7%) | 0 (0.0%) |
| val | 217 (44.7%) | 120 (24.7%) | 149 (30.7%) | 0 (0.0%) |

ภาพ train ส่วนใหญ่เป็นตู้เต็ม ส่วน val มีตู้ที่ของเหลือน้อยมากกว่า (distribution shift) จึงเลือก checkpoint และ `conf_threshold` ด้วย `status_agreement` บน val ไม่ใช่ mAP

## ขนาดภาพ

- train: 1920x1080 × 1547
- val: 1920x1080 × 486

## รายการที่ตัดออก

- train: 0 ภาพที่ sha256 ตรงกับ Test Set/ชุดวัดผลลับ · label ที่ไม่ใช่ 3 คลาส 0 บรรทัด
- val: 0 ภาพที่ sha256 ตรงกับ Test Set/ชุดวัดผลลับ · label ที่ไม่ใช่ 3 คลาส 0 บรรทัด

รายการและ sha256 ของทุกภาพอยู่ใน `split.json` · ตัวเลขทั้งหมดสร้างโดย `ai/train/prepare_data.py`
