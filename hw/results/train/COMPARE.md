# เปรียบเทียบ Baseline กับโมเดลที่เทรน · CoolerCheck

ข้อ 10 · แทร็ก A · ป้ายเครื่อง `hw-6a-6ne9uh` · เอกสารนี้สร้างอัตโนมัติด้วย [`hw/tools/report/make_report.py`](../../tools/report/make_report.py) จากไฟล์ผลดิบ · **ห้ามแก้ตัวเลขด้วยมือ** (รันสคริปต์ใหม่แทน)

## 1. สรุป

- **status_agreement บน validation** (ตัวชี้วัดหลัก): Baseline **73.5** → โมเดลที่เทรน **97.9** (ส่วนต่าง **+24.4** จุดร้อยละ)
- **wape_total**: Baseline 15.9% → โมเดลที่เทรน 4.3% (ส่วนต่าง -11.6 · ยิ่งต่ำยิ่งดี)
- เกณฑ์ของโจทย์วัดบน **ชุดลับ** (โมเดลที่เทรน − Baseline ≥ 5.0 และโมเดลที่เทรน ≥ 80.0) · ตัวเลขข้างบนเป็นผลบน validation เท่านั้น ใช้เป็นตัวแทน ไม่ใช่ผลตัดสิน (ชุดเทรนส่วนมากเป็นตู้เต็ม ส่วน validation มีตู้ที่ของเหลือน้อยมาก การกระจายต่างกัน)

## 2. ตารางบน validation

คำนวณใหม่จาก `val_predictions.jsonl` ตามสูตร PROBLEM §6 · M = **486** ภาพ · ปัดครึ่งขึ้นทศนิยม 1 ตำแหน่ง · บรรทัดที่ `answer` เป็น `null` นับเป็นสถานะไม่ตรงและใช้จำนวน 0

| ตัวชี้วัด | ทิศทาง | Baseline (จบ epoch 3) | โมเดลที่เทรน (best.pt) | ส่วนต่าง (เทรน − Baseline) |
| --- | --- | ---: | ---: | ---: |
| `status_agreement` (%) | ยิ่งสูงยิ่งดี | 73.5 | 97.9 | +24.4 (ดีขึ้น) |
| `wape_cola` (%) | ยิ่งต่ำยิ่งดี | 37.7 | 5.6 | -32.1 (ดีขึ้น) |
| `wape_fanta` (%) | ยิ่งต่ำยิ่งดี | 12.0 | 3.8 | -8.2 (ดีขึ้น) |
| `wape_sprite` (%) | ยิ่งต่ำยิ่งดี | 14.6 | 5.2 | -9.4 (ดีขึ้น) |
| `wape_total` (%) | ยิ่งต่ำยิ่งดี | 15.9 | 4.3 | -11.6 (ดีขึ้น) |

จำนวนภาพที่สถานะตรงเฉลย: Baseline 357 จาก 486 · โมเดลที่เทรน 476 จาก 486

![ภาพเปรียบเทียบ Baseline กับโมเดลที่เทรนบน validation: status_agreement, WAPE และจำนวนภาพในแต่ละสถานะ](../../evidence/charts/val_compare.png)

**ค่าที่ใช้เทรนและวัด** (จาก `train-config.json` · `model-card.json` · `val_predictions.jsonl`)

| รายการ | ค่า |
| --- | --- |
| โมเดลตั้งต้น | yolo11s.pt |
| จำนวน epoch | 40 |
| batch size | 16 |
| learning rate | 0.01 |
| `imgsz` (เทรน) | 960 |
| `imgsz` ที่ใช้วัด (Baseline · โมเดลที่เทรน) | 960 · 960 |
| `conf_threshold` ที่ใช้ (ใน train-config · ใน raw ทุกบรรทัด) | 0.4 · 0.4 |
| checkpoint ที่เลือก (เลือกจาก validation) | e038.pt (epoch 38, val status_agreement) |
| `best_epoch` | 38 |
| seed | 4086300790 |
| เวลาเทรน | 723.4 วินาที (12.1 นาที) |
| จำนวน optimizer step ในล็อก | 3,880 |

**ตรวจความสอดคล้องของไฟล์** (นับจากไฟล์จริง)

| รายการตรวจ | ผล | รายละเอียด |
| --- | --- | --- |
| ครบ 486 ภาพ ทั้ง 2 โมเดล | ✅ | id ที่มีทั้งสองโมเดล 486 · บรรทัด Baseline 486 · โมเดลที่เทรน 486 |
| ไม่มี id ซ้ำ | ✅ | ซ้ำ 0 บรรทัด |
| `answer` = นับกรอบ `conf` ≥ `conf_threshold` จาก `raw` | ✅ | ไม่ตรง: Baseline 0 · โมเดลที่เทรน 0 บรรทัด |
| ใช้ `conf_threshold` ค่าเดียวทั้งไฟล์ | ✅ | พบ 1 ค่า: 0.4 |
| `imgsz` เท่ากันทั้ง 2 โมเดล | ✅ | [960] · [960] |
| เฉลย (`truth`) ตรงกันทั้ง 2 โมเดล | ✅ | ต่างกัน 0 ภาพ |
| `answer` เป็น `null` | ✅ | Baseline 0 · โมเดลที่เทรน 0 บรรทัด (นับเป็นผิด) |

## 3. กราฟ loss และ metric

![train_loss และ val_loss ต่อ epoch พร้อมเส้นแสดงจุดที่ได้ baseline.pt](../../evidence/charts/train_loss.png)

![ตัวชี้วัด val_metric (mAP50) บน validation ต่อ epoch](../../evidence/charts/train_metric.png)

`train_loss` เฉลี่ยต่อ epoch จาก `train-log.csv` · `val_loss` และ `val_metric` จาก `val-log.csv` · เส้นประ = จุดที่บันทึก `baseline.pt` (จบ epoch 3) · ดาว = จุดที่ val_loss ต่ำสุด / checkpoint ที่เลือก

## 4. Overfitting

**ค่าจากล็อก** (`train_loss` = ค่าเฉลี่ยของทุก step ใน epoch นั้น · `val_loss` และ `val_metric` ต่อ epoch)

| epoch | train_loss | val_loss | val_loss − train_loss | val_metric (mAP50) | หมายเหตุ |
| ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 4.5830 | 3.6535 | -0.9295 | 0.9449 |  |
| 3 | 3.7212 | 3.9428 | +0.2216 | 0.9054 | baseline.pt |
| 6 | 3.6366 | 3.5637 | -0.0729 | 0.9362 |  |
| 11 | 3.5555 | 3.5413 | -0.0142 | 0.9314 |  |
| 16 | 3.4906 | 3.4125 | -0.0781 | 0.9538 |  |
| 21 | 3.4455 | 3.3681 | -0.0775 | 0.9565 |  |
| 26 | 3.3755 | 3.3509 | -0.0246 | 0.9558 |  |
| 28 | 3.3579 | 3.3291 | -0.0287 | 0.9578 | val_loss ต่ำสุด |
| 31 | 3.3887 | 3.3538 | -0.0349 | 0.9555 |  |
| 36 | 3.2978 | 3.3649 | +0.0671 | 0.9560 |  |
| 40 | 3.1936 | 3.3709 | +0.1772 | 0.9540 | epoch สุดท้าย |

**ข้อสรุป: ยังไม่พบสัญญาณ Overfitting ที่ชัดเจน** · `val_loss` ต่ำสุดที่ epoch 28 (3.3291) และที่ epoch 40 เป็น 3.3709 (เปลี่ยน 1.3%) ขณะที่ `train_loss` 3.3579 → 3.1936

ข้อควรระวังในการอ่าน: `train_loss` วัดระหว่างเทรนด้วย augmentation ส่วน `val_loss` วัดหลังจบ epoch ไม่มี augmentation และ validation มีตู้ที่ของเหลือน้อยมากกว่าชุดเทรน จึงเทียบระดับค่าโดยตรงไม่ได้ ดูแนวโน้มของแต่ละเส้นเป็นหลัก

**สิ่งที่ควรทำต่อ**

- เพิ่มจำนวน epoch หรือ `imgsz` แล้วดูว่า val_loss และ status_agreement ดีขึ้นอีกหรือไม่ เพราะ val_loss ยังไม่กลับขึ้นภายใน 40 epoch
- เพิ่มภาพตู้ที่ของเหลือน้อยเข้าชุดเทรน (หรือสุ่มลบขวดจากภาพตู้เต็ม) เพราะชุดเทรนส่วนมากเป็นตู้เต็ม ขณะที่สถานะ WARN/ALERT ต้องการความแม่นเมื่อมีขวดน้อย (PROBLEM §2)

## 5. ชุดวัดผลลับ · รายการที่โมเดลที่เทรนตอบผิด

สคริปต์ไม่มีเฉลยของชุดลับ จึง **ไม่เดา** ว่าข้อไหนผิด · รายการด้านล่างมาจากไฟล์ `hw/results/train/hidden-wrong-ids.json` ที่คนตรวจด้วยตาจากภาพจริงแล้วเติมเอง (แม่แบบ: [`hw/tools/report/hidden-wrong-ids.template.json`](../../tools/report/hidden-wrong-ids.template.json) · ต้องมี 3–10 id)

**ข้อเท็จจริงจากไฟล์ผลชุดลับ** (ไม่ใช่การตรวจถูกผิด)

| โมเดล | บรรทัดใน predictions | ตอบไม่สำเร็จ (`answer` เป็น null หรือมี `error`) | สถานะที่โมเดลทำนาย (จำนวนภาพ) |
| --- | ---: | ---: | --- |
| Baseline | 200 | 0 | OK 9 · WARN 156 · ALERT 35 |
| โมเดลที่เทรน | 200 | 0 | WARN 147 · ALERT 53 |

จำนวนรายการใน `manifest.csv` = 200 (โจทย์กำหนด 200) · id ที่ขาดจาก predictions: Baseline 0 · โมเดลที่เทรน 0

> ⏳ **ยังไม่มีข้อมูล** · ไม่พบ `hw/results/train/hidden-wrong-ids.json` · ต้องให้คนเปิดภาพชุดลับเทียบกับผลของโมเดลด้วยตา แล้วสร้างไฟล์ตามแม่แบบ (3–10 id พร้อมสาเหตุ) จากนั้นรัน `make_report.py` อีกครั้ง

## 6. ไฟล์ที่ใช้

`results/train/val_predictions.jsonl` · `train-log.csv` · `val-log.csv` · `train-config.json` · `model-card.json` · `results/quality/manifest.csv` · `predictions.jsonl` · `baseline_predictions.jsonl` · `hidden-wrong-ids.json` (คนเติม) · สร้างซ้ำ: `python3 hw/tools/report/make_report.py`
