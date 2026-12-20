# tools/report · สร้างรายงานจากไฟล์ผลดิบ

`make_report.py` อ่านไฟล์ผลจริงใน `hw/results/` แล้วสร้างเอกสารและกราฟทั้งหมดใหม่ทุกครั้ง · **ไม่มีตัวเลขผลที่พิมพ์ด้วยมือ**

| ผลลัพธ์ | ที่อยู่ |
|---|---|
| เปรียบเทียบ Baseline กับโมเดลที่เทรน | `hw/results/train/COMPARE.md` |
| ผล Serving | `hw/results/serving/SERVING.md` |
| หน้าส่งมอบ | `hw/DELIVERY.md` |
| กราฟ 7 ภาพ | `hw/evidence/charts/*.png` |

## ใช้

```bash
pip install -r hw/tools/report/requirements.txt     # matplotlib · numpy · ต้องมีฟอนต์ไทย (fonts-thai-tlwg หรือ fonts-noto)
python3 hw/tools/report/make_report.py --check      # ตรวจว่าไฟล์ผลครบหรือไม่ (ไม่เขียนอะไร)
python3 hw/tools/report/make_report.py              # สร้างเอกสารและกราฟ
python3 hw/tools/report/make_report.py --hw /tmp/x/hw   # ชี้ hw/ อื่น (ใช้ทดสอบ)
```

ถ้าไฟล์ผลที่ต้องใช้ขาด สคริปต์หยุด (exit 2) พร้อมรายชื่อไฟล์ที่ขาด และไม่เขียนอะไรเลย

## ไฟล์ที่อ่าน (ต้องมีทั้งหมด)

`results/train/` `val_predictions.jsonl` · `train-config.json` · `train-log.csv` · `val-log.csv` · `model-card.json` ·
`results/quality/` `manifest.csv` · `predictions.jsonl` · `baseline_predictions.jsonl` ·
`results/serving/` `summary.json` · `failover_timeline.json` · `loadgen_raw.jsonl` (หรือ `.gz`) · `nginx.conf` · `nginx_c1.conf` · `nginx_c2.conf` ·
`results/cost.md` · `docs/REQUIREMENTS.md` · `test/TEST-PLAN.md` · `test/TEST-REPORT.md`

## ไฟล์ที่คนเติม (ไม่บังคับ · ไม่เดาแทน)

| ไฟล์ | เนื้อหา |
|---|---|
| `results/train/hidden-wrong-ids.json` | id ของชุดลับที่โมเดลที่เทรนตอบผิด 3–10 รายการ พร้อมสาเหตุ **ที่คนตรวจด้วยตา** · แม่แบบ: `hidden-wrong-ids.template.json` ในโฟลเดอร์นี้ · ถ้าไม่มี COMPARE.md จะแสดง "ยังไม่มีข้อมูล" |
| `results/serving/serving-config.json` | `{"c1": {"max_batch": 1, "batch_wait_ms": 5}, "c2": {...}, "c3": {...}}` จากผลของ `cluster.sh up-*` · ถ้าไม่มี SERVING.md จะเตือนว่าไม่มีบันทึก `MAX_BATCH` |
| `results/quality/teacher-score.json` | `{"trained_status_agreement": ..., "baseline_status_agreement": ...}` ที่ผู้สอนแจ้งหลังตรวจชุดลับ · ถ้าไม่มี NFR-03 แสดง "รอยืนยัน" |

## วิธีคำนวณที่ควรรู้

- `status_agreement` และ `wape_*` คำนวณใหม่จาก `val_predictions.jsonl` ตามสูตร PROBLEM §6 ปัดครึ่งขึ้นทศนิยม 1 ตำแหน่งด้วยเศษส่วนแท้ (ไม่ใช้ float) · เทียบ `answer` กับการนับกรอบจาก `raw` ด้วย
- Serving ใช้ค่าจาก `summary.json` (รอบที่ 1 ของแต่ละขั้น) · อัตราส่วนความจุปัดครึ่งขึ้น 2 ตำแหน่ง · `loadgen_raw.jsonl` ใช้วาดเส้นเวลา Failover เท่านั้น
  ด้วยกติกาเดียวกับ `summarize.py` (คำขอที่เริ่มก่อนวินาทีที่ 30 แต่จบหลังหยุด upstream หรือไม่จบ นับในช่วง [30, 40) → ช่อง 30–35) ·
  ผลรวม error ต่อช่วงในเส้นเวลาต้องเท่าตารางใน `summary.json` ไม่เท่าจะเตือนทาง stderr และเขียน ⚠ ใน SERVING.md
- ข้อสรุป "ส่งมอบได้/ไม่ได้" ใน DELIVERY.md: ได้เมื่อ Exit Criteria ใน TEST-REPORT ผ่านครบ · User Story ระดับ Must ผ่านทุกเรื่อง · ทั้ง 3 แบบมีขั้นผ่าน SLO · Failover ผ่าน · เวลาเทรน ≤ 60 นาทีและ ≥ 10 epoch · คุณภาพโมเดลไม่ต่ำกว่าเกณฑ์ (ใช้ค่าชุดลับของผู้สอนถ้ามี ไม่มีใช้ validation เป็นตัวแทนและแสดงเป็น "รอยืนยัน")
- กราฟ: ชุดสีเดียว (ตรวจด้วย validate_palette.js) · พื้นทึบ `#fcfcfb` อ่านได้ทั้งโหมดสว่างและมืดของ GitHub · ไม่มีแกน y คู่ · ฟอนต์ไทยเลือกอัตโนมัติ (Noto Sans Thai · Sarabun · Garuda · Loma · …)
