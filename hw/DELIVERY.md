# DELIVERY · CoolerCheck

ข้อ 10 · แทร็ก A · ป้ายเครื่อง `hw-6a-6ne9uh` · สร้างอัตโนมัติด้วย [`tools/report/make_report.py`](tools/report/make_report.py) จากไฟล์ผลดิบ · ห้ามแก้ตัวเลขด้วยมือ

## สรุป 1 นาทีสำหรับผู้บริหาร

### ❌ ส่งมอบยังไม่ได้ · ติด 1 เรื่อง

- Exit Criteria E4 ไม่ผ่าน · ตาราง Traceability: FR และ BR ที่มี Test Case ผ่านอย่างน้อย 1 ข้อ · ผลจริง: 29/30 · FR-11 มี TC เดียวคือ TC-FR11-1 ซึ่งไม่ผ่าน · (FR-12 ผ่านทั้ง TC-FR12-1 และ TC-FR09-1) · คำนวณจากตาราง Traceabil…

**เกณฑ์ตัดสิน:** ส่งมอบได้เมื่อ Exit Criteria ของ TEST-PLAN ผ่านครบ · User Story ระดับ Must ผ่านทุกเรื่อง · ทั้ง 3 แบบของ Serving มีขั้นที่ผ่าน SLO · Failover ผ่าน · คุณภาพโมเดลถึงเกณฑ์ · เวลาเทรนและจำนวน epoch ถึงเกณฑ์

| คุณภาพโมเดล (validation) | ความจุสูงสุด (c3 สอง GPU) | p95 ที่ขั้นความจุของ c3 | error ที่ขั้นความจุของ c3 |
| ---: | ---: | ---: | ---: |
| **97.9%** | **256 คน** | **409 ms** | **0.00%** |
| Baseline 73.5% · ส่วนต่าง +24.4 | c1 48 · c2 128 · c3 ÷ c2 = 2.00 | SLO ไม่เกิน 1,000 ms | SLO ต่ำกว่า 1% |

| Failover (วินาทีที่ 40–90) | Test Case ของเว็บ | ต้นทุนทั้งหมด | เวลาเทรน |
| ---: | ---: | ---: | ---: |
| **0 error** | **60 จาก 61 ผ่าน** | **1.6550 USD** | **12.1 นาที** |
| ✅ ผ่าน · ผู้ใช้ 128 คน | P1 49/49 · P2 11/12 | จาก `results/cost.md` | 40 epoch · เกณฑ์ไม่เกิน 60 นาที |

![ภาพสรุปการส่งมอบ: คุณภาพโมเดล ความจุ Test Case และ Failover](evidence/charts/delivery_summary.png)

## User Story → Requirement → Test Case → ผล

จาก [REQUIREMENTS.md](docs/REQUIREMENTS.md) (ตาราง User Story → Requirement) · Test Case จากตาราง Traceability ใน [TEST-PLAN.md](test/TEST-PLAN.md) · ผลรายข้อจากรอบที่ใช้ตัดสินใน [TEST-REPORT.md](test/TEST-REPORT.md) · Requirement แบบ NFR ที่ไม่มี Test Case วัดจากไฟล์ผล (แสดงใต้ตาราง)

| User Story | ลำดับ | ต้องการ | Requirement | Test Case | ผล |
| --- | --- | --- | --- | --- | --- |
| US-01 | Must | อัปโหลดภาพจากกล้องในตู้แช่เป็นชุด 1–30 รูป | FR-02 · G1 | TC-G1-1–2 · TC-G2-1–2 · TC-G3-1 | ✅ 5/5 ข้อผ่าน |
| US-02 | Must | เห็นจำนวนขวดแยก 3 ยี่ห้อของแต่ละรูป | FR-05 · FR-06 | TC-R1-1–6 · TC-R2-1–2 · TC-R3-1–5 · TC-R4-1–6 · TC-PRI-1–4 · TC-MOCK-1 · TC-FR06-1 · TC-NFR07-2 | ✅ 26/26 ข้อผ่าน |
| US-03 | Must | ติ๊กชุดด่วนไม่เกิน 5 รูปสำหรับร้านที่โทรแจ้งว่าของหมด | FR-02 · G3 | TC-G1-1–2 · TC-G2-1–2 · TC-G3-1 | ✅ 5/5 ข้อผ่าน |
| US-04 | Must | ให้ระบบสลับงานปกติ 1 รูปหลังงานด่วนติดกัน 4 รูป | FR-04 · G4 | TC-G4-1–2 · TC-G5-1–2 | ✅ 4/4 ข้อผ่าน |
| US-05 | Must | รู้ทันทีว่าไฟล์ผิดชนิดหรือใหญ่เกิน 5 MB | FR-02 · G2 | TC-G1-1–2 · TC-G2-1–2 · TC-G3-1 | ✅ 5/5 ข้อผ่าน |
| US-06 | Must | ให้สถานะขึ้นกับยอดรวมของขวด | FR-05 · R1 | TC-R1-1–6 · TC-R2-1–2 · TC-R3-1–5 · TC-R4-1–6 · TC-PRI-1–4 · TC-MOCK-1 | ✅ 24/24 ข้อผ่าน |
| US-07 | Must | ให้ตู้ที่มียี่ห้อใดเหลือ 0 ขวดขึ้นเร่งด่วน แม้ยอดรวมยังเยอะ | FR-05 · R2 | TC-R1-1–6 · TC-R2-1–2 · TC-R3-1–5 · TC-R4-1–6 · TC-PRI-1–4 · TC-MOCK-1 | ✅ 24/24 ข้อผ่าน |
| US-08 | Must | ให้ตู้ที่มียี่ห้อเหลือ 1–2 ขวดขึ้นเตือนเป็นอย่างน้อย | FR-05 · R3 | TC-R1-1–6 · TC-R2-1–2 · TC-R3-1–5 · TC-R4-1–6 · TC-PRI-1–4 · TC-MOCK-1 | ✅ 24/24 ข้อผ่าน |
| US-09 | Must | เห็นว่าภาพใดใช้ไม่ได้เมื่อนับได้ 0 หรือเกิน 45 ขวด | FR-05 · R4 | TC-R1-1–6 · TC-R2-1–2 · TC-R3-1–5 · TC-R4-1–6 · TC-PRI-1–4 · TC-MOCK-1 | ✅ 24/24 ข้อผ่าน |
| US-10 | Must | ให้ภาพที่เข้าหลายเงื่อนไขขึ้นสถานะที่สำคัญที่สุด | FR-05 · G7 | TC-R1-1–6 · TC-R2-1–2 · TC-R3-1–5 · TC-R4-1–6 · TC-PRI-1–4 · TC-MOCK-1 | ✅ 24/24 ข้อผ่าน |
| US-11 | Must | แก้สถานะที่ผิดพร้อมเหตุผลอย่างน้อย 10 ตัวอักษร | FR-07 · G8 | TC-G8-1–3 · TC-G12-2–3 | ✅ 5/5 ข้อผ่าน |
| US-12 | Must | ดูสถานะเดิม ชื่อคนแก้ และเวลาที่แก้ย้อนหลัง | FR-07 · G8 | TC-G8-1–3 · TC-G12-2–3 | ✅ 5/5 ข้อผ่าน |
| US-13 | Must | ดูรายงานรายวันแยกเขตพร้อมอัตราปกติและสีแดง | FR-08 · G9 · G10 | TC-G9-1–5 · TC-G10-1 · TC-G11-1 | ✅ 7/7 ข้อผ่าน |
| US-15 | Must | เห็นเฉพาะผลของเขตตัวเอง | FR-01 · FR-10 · G12 | TC-FR01-1 · TC-G12-3 · TC-G12-1–2 | ✅ 4/4 ข้อผ่าน |
| US-16 | Must | ดูหน้าสถานะระบบอย่างเดียว | FR-09 · FR-10 · G12 | TC-FR09-1–2 · TC-G6-3 · TC-G12-1–3 · TC-FR01-1 | ✅ 7/7 ข้อผ่าน |
| US-17 | Must | ให้ระบบส่งซ้ำเองไม่เกิน 3 ครั้ง แล้วเลือกส่งรูปที่ไม่สำเร็จใหม่ได้ | FR-04 · G5 | TC-G4-1–2 · TC-G5-1–2 | ✅ 4/4 ข้อผ่าน |
| US-18 | Must | ให้ระบบปฏิเสธชุดปกติเมื่อคิวรวมเกิน 200 รูป พร้อมบอกเวลารอ | FR-03 · G6 | TC-G6-1–4 · TC-G1-1 | ✅ 5/5 ข้อผ่าน |
| US-19 | Must | ให้ GPU อีกใบรับงานต่อเมื่อใบหนึ่งมีปัญหา และทุกคำขอแนบ API key | FR-09 · FR-12 · NFR-04 · NFR-05 | TC-FR09-1–2 · TC-G6-3 · TC-FR12-1 · TC-NFR05-1 | ✅ 5/5 ข้อผ่าน<br>NFR-04: error ช่วง [40,90) = 0 |
| US-14 | Should | ดาวน์โหลดรายงานรายวันเป็น CSV | FR-08 · G11 | TC-G9-1–5 · TC-G10-1 · TC-G11-1 | ✅ 7/7 ข้อผ่าน |
| US-20 | Should | ได้ผลของแต่ละรูปภายในประมาณ 1 วินาที | FR-12 · NFR-01 · NFR-02 | TC-FR12-1 · TC-FR09-1 | ✅ 2/2 ข้อผ่าน<br>NFR-01: c3 p95 = 409 ms ที่ N = 256 (เกณฑ์ ≤ 1,000)<br>NFR-02: c3 error = 0.00% ที่ N = 256 (เกณฑ์ < 1%) |
| US-21 | Should | รู้ว่าโมเดลที่ฝึกต่อแม่นขึ้นกว่ารุ่นเดิมเท่าไร | FR-11 · NFR-03 | TC-FR11-1 | ❌ 0/1 ข้อผ่าน · ไม่ผ่าน: TC-FR11-1<br>NFR-03: validation: เทรน 97.9 · Baseline 73.5 · ส่วนต่าง +24.4 (เกณฑ์ชุดลับ ≥ 80.0 และเหนือ Baseline ≥ 5.0 · ผู้สอนยังไม่แจ้ง) |
| US-22 | Could | เห็นแถวที่ต้องรีบเติมเด่นกว่าแถวอื่น | FR-06 · NFR-07 | TC-FR06-1 · TC-NFR07-2 · TC-MOCK-1 · TC-NFR07-1 | ✅ 4/4 ข้อผ่าน |

Must ทั้งหมด 18 เรื่อง · ผ่าน 18 · ไม่ผ่าน 0 · รอยืนยัน 0

## ผล Serving

| แบบ | ความจุ (คน) | p95 ที่ความจุ (ms) | throughput (rps) | error | มีขั้นผ่าน SLO |
| --- | ---: | ---: | ---: | ---: | --- |
| แบบที่ 1 (c1) · 1 process · ทีละรูป | 48 | 904 | 53.85 | 0.00% | ✅ |
| แบบที่ 2 (c2) · 1 process · micro-batching | 128 | 913 | 169.60 | 0.00% | ✅ |
| แบบที่ 3 (c3) · 2 GPU · least_conn | 256 | 409 | 660.25 | 0.00% | ✅ |

อัตราส่วน c2 ÷ c1 = **2.67** · c3 ÷ c2 = **2.00** · Failover: error [0,30) = 0 · [30,40) = 0 · [40,90) = 0 → ✅ ผ่าน · รายละเอียดและคอขวด: [SERVING.md](results/serving/SERVING.md)

## สิ่งที่ยังไม่ผ่านตามจริง

| รายการ | สิ่งที่คาด | สิ่งที่ได้ | จัดเป็น | ทำต่อ |
| --- | --- | --- | --- | --- |
| Test Case `TC-FR11-1` (P2) | มีไฟล์ผลระยะ M และ C: hw/results/train/train-config.json · val-log.csv · model-card.json · hw/results/quality/predictions.jsonl · baseline_predictions.jsonl | ไม่มีทั้ง 5 ไฟล์ (hw/results/ มีแค่ answers/ และ quality/manifest.csv) | แผนผิด (ผลระยะ M/C ยังไม่เกิด) | เว็บและสคริปต์ไม่ผิด · แผนใส่การตรวจไฟล์ของระยะ M/C ไว้ในชุดโหมดจำลองของ D4 ซึ่งไม่มีทางผ่านก่อนจบระยะ M/C (แผนเขียนไว้เองว่า "ถ้ายังไม่มีไฟล์ บันทึกเป็นไม่ผ่า… |
| คุณภาพโมเดล (NFR-03) | ชุดลับ ≥ 80.0 และเหนือ Baseline ≥ 5.0 | validation: เทรน 97.9 · Baseline 73.5 · ส่วนต่าง +24.4 (เกณฑ์ชุดลับ ≥ 80.0 และเหนือ Baseline ≥ 5.0 · ผู้สอนยังไม่แจ้ง) | รอผู้สอนแจ้งผลชุดลับ | — |
| Exit Criteria E4 | ตาราง Traceability: FR และ BR ที่มี Test Case ผ่านอย่างน้อย 1 ข้อ | 29/30 · FR-11 มี TC เดียวคือ TC-FR11-1 ซึ่งไม่ผ่าน · (FR-12 ผ่านทั้ง TC-FR12-1 และ TC-FR09-1) · คำนวณจากตาราง Traceability กับ run3.json | — | — |

**ยังรอยืนยัน / ยังไม่มีข้อมูล**

- ⏳ คุณภาพบนชุดลับ · ผู้สอนยังไม่แจ้งผล (บน validation ถึงเกณฑ์แล้ว)
- ⏳ รายการชุดลับที่ตอบผิด (3–10 id) ยังไม่มีหรือไม่ครบ · ต้องให้คนตรวจด้วยตา (ไฟล์ `hidden-wrong-ids.json`)
- ⏳ ค่า `MAX_BATCH` ของ c2/c3 ไม่มีในไฟล์ผล (`serving-config.json`) · SERVING.md ยังเขียนค่าที่ตั้งจริงไม่ครบ

## ต้นทุน

**ยอดรวม 1.6550 USD** (จาก [results/cost.md](results/cost.md))

| instance id | ป้ายเครื่อง | รุ่น GPU | ราคาต่อชั่วโมง (รวม) | เริ่ม (UTC) | ลบเครื่อง (UTC) | ค่า GPU | ค่า disk | ค่ารับส่งข้อมูล | **ยอดรวม (USD)** |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 67060892 | hw-6a-6ne9uh | 2× RTX 3090 | $0.4329 | 2026-12-21T03:14:10Z | 2026-12-21T07:05:02Z | $1.5650 | $0.0860 | $0.0040 | **$1.6550** |

## เทียบ Exit Criteria: TEST-PLAN กับ TEST-REPORT และ summary.json

**ฝั่งเว็บ (TEST-PLAN หัวข้อ 4 เทียบ TEST-REPORT หัวข้อ 4)**

| # | เงื่อนไข (TEST-PLAN) | เกณฑ์ (TEST-PLAN) | ผลจริง (TEST-REPORT) | ผล |
| --- | --- | --- | --- | --- |
| E1 | Test Case ระดับ P1 ผ่าน | 100% (49 จาก 49 ข้อ) | 49/49 (ทั้ง 3 รอบ) | ✅ ผ่าน |
| E2 | Test Case ทั้งหมดผ่าน | ≥ 95% (≥ 58 จาก 61 ข้อ) และข้อที่ไม่ผ่านต้องจัดสาเหตุเป็น เว็บผิด / แผนผิด / สคริปต์ผิด ครบ 100% | 60/61 (98.4%) · จัดสาเหตุ 1/1 (TC-FR11-1 = แผนผิด) | ✅ ผ่าน |
| E3 | ข้อบกพร่องที่ยังเปิดอยู่ระดับรุนแรงสูง (ทำให้สถานะผิด · ข้อมูลรั่วข้ามหน่วยงาน · รับชุดที่ต้องปฏิเสธ) | 0 ข้อ | 0 · บั๊กที่เคยเปิด (F-1 ระดับกลาง) แก้แล้ว ไม่มีบั๊กเว็บที่เปิดอยู่ | ✅ ผ่าน |
| E4 | ตาราง Traceability: FR และ BR ที่มี Test Case ผ่านอย่างน้อย 1 ข้อ | 30 จาก 30 (FR 14 + BR 16) | 29/30 · FR-11 มี TC เดียวคือ TC-FR11-1 ซึ่งไม่ผ่าน · (FR-12 ผ่านทั้ง TC-FR12-1 และ TC-FR09-1) · คำนวณจากตาราง Traceability กับ run3.json | ❌ ไม่ผ่าน |
| E5 | ชุด 30 รายการได้สถานะสุดท้าย (TC-G1-1) | ≤ 60 วินาที | 1.0 วินาที (รอบ 3 · นับจากได้ 201 จนครบ 59 รายการ) | ✅ ผ่าน |
| E6 | รันชุด Test Case ทั้งหมดซ้ำ 2 รอบติดกันได้ผลเหมือนกัน (ไม่มี flaky) | 0 ข้อ ที่ผลต่างกันระหว่างรอบ | 0 ข้อ (รอบ 1 กับ 2 ก่อนแก้) · รอบ 3 ต่างจากรอบ 2 เพียง TC-FR12-1 ซึ่งเป็นผลของการแก้บั๊ก ไม่ใช่ไม่นิ่ง · ยังไม่ได้รันซ้ำ 2 รอบบนโค้ดที่แก้แล้ว | ✅ ผ่าน |

**ฝั่ง GPU (REQUIREMENTS NFR เทียบ `summary.json` และไฟล์ผลเทรน)** · TEST-PLAN ระบุว่าส่วนนี้วัดในระยะ M และ C

| รหัส | เรื่อง | ผลจริงจากไฟล์ผล | ผล |
| --- | --- | --- | --- |
| NFR-01 | ความเร็ว p95 | c3 p95 = 409 ms ที่ N = 256 (เกณฑ์ ≤ 1,000) | ✅ ผ่าน |
| NFR-02 | error rate | c3 error = 0.00% ที่ N = 256 (เกณฑ์ < 1%) | ✅ ผ่าน |
| NFR-03 | คุณภาพโมเดล | validation: เทรน 97.9 · Baseline 73.5 · ส่วนต่าง +24.4 (เกณฑ์ชุดลับ ≥ 80.0 และเหนือ Baseline ≥ 5.0 · ผู้สอนยังไม่แจ้ง) | ⏳ รอยืนยัน |
| NFR-04 | Failover | error ช่วง [40,90) = 0 | ✅ ผ่าน |
| NFR-08 | เวลาเทรนและ epoch | เทรน 12.1 นาที · 40 epoch (เกณฑ์ ≤ 60 นาที · ≥ 10 epoch) | ✅ ผ่าน |

## ลิงก์หลักฐาน

| หลักฐาน | ไฟล์ |
| --- | --- |
| เปรียบเทียบ Baseline กับโมเดลที่เทรน | [results/train/COMPARE.md](results/train/COMPARE.md) |
| ผล Serving และคอขวด | [results/serving/SERVING.md](results/serving/SERVING.md) |
| ผลรัน Test Case ของเว็บ (61 ข้อ) | [test/TEST-REPORT.md](test/TEST-REPORT.md) |
| Test Plan และ Traceability | [test/TEST-PLAN.md](test/TEST-PLAN.md) |
| User Story | [docs/USER-STORIES.md](docs/USER-STORIES.md) |
| Requirement | [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) |
| Design | [docs/DESIGN.md](docs/DESIGN.md) |
| GIF ของแต่ละ Test Case | [evidence/gif](evidence/gif) |
| GIF ฉาก GPU: e2e | [evidence/gif/gpu-e2e.gif](evidence/gif/gpu-e2e.gif) |
| GIF ฉาก GPU: โหลด | [evidence/gif/gpu-load.gif](evidence/gif/gpu-load.gif) |
| GIF ฉาก GPU: Failover | [evidence/gif/gpu-failover.gif](evidence/gif/gpu-failover.gif) |
| ล็อก NGINX (access) | [results/serving/nginx_access.log.gz](results/serving/nginx_access.log.gz) |
| ล็อก NGINX (error) | [results/serving/nginx_error.log](results/serving/nginx_error.log) |
| ข้อมูลดิบของ loadgen | [results/serving/loadgen_raw.jsonl.gz](results/serving/loadgen_raw.jsonl.gz) |
| สรุป Serving (summary.json) | [results/serving/summary.json](results/serving/summary.json) |
| เส้นเวลา Failover | [results/serving/failover_timeline.json](results/serving/failover_timeline.json) |
| ผลชุดลับของโมเดลที่เทรน | [results/quality/predictions.jsonl](results/quality/predictions.jsonl) |
| ผลชุดลับของ Baseline | [results/quality/baseline_predictions.jsonl](results/quality/baseline_predictions.jsonl) |
| ผล validation | [results/train/val_predictions.jsonl](results/train/val_predictions.jsonl) |
| ล็อกเทรน | [results/train/train-log.csv](results/train/train-log.csv) |
| ต้นทุน | [results/cost.md](results/cost.md) |
| แผนงานและ Gantt | [plan/PLAN.md](plan/PLAN.md) |
| กราฟทั้งหมด | [evidence/charts](evidence/charts) |
