แบบทดสอบจบการศึกษา Teaching CWN

ชื่อ-นามสกุล: สตางค์ บุตรสัย
รหัสพนักงาน: 33455
เลขผู้สอบ: 6
repository นี้: แทร็ก A ข้อ 10 CoolerCheck

แทร็ก A: ข้อ 10 CoolerCheck
github.com/SatangBudsai/cwn-id6-track-a

แทร็ก B: ข้อ 5 SupportTriage
github.com/SatangBudsai/cwn-id6-track-b

---

## สรุปผล (แทร็ก A · ข้อ 10 CoolerCheck · ป้ายเครื่อง `hw-6a-6ne9uh`)

| เรื่อง | ผล | ไฟล์ |
|---|---|---|
| เทรน YOLO11s บน 2× RTX 3090 (instance 67060892) | 40 epoch ใน 12.1 นาที · status_agreement บน validation 97.9% (Baseline 73.5%) | [COMPARE.md](hw/results/train/COMPARE.md) |
| ชุดลับ 200 ภาพ | baseline และ trained ครบ 200/200 · error 0 | `hw/results/quality/` |
| Serving c1 → c2 → c3 | ความจุ c1 48 · c2 128 · c3 256 คน · p95 ที่ความจุ c3 409 ms · error 0% | [SERVING.md](hw/results/serving/SERVING.md) |
| Failover (หยุด GPU 1 ที่วินาทีที่ 30) | error [0,30) 0 · [30,40) 0 · [40,90) 0 | `hw/results/serving/failover_timeline.json` |
| เว็บโหมด GPU (C1) | 10 รายการผ่านเว็บได้สถานะครบ · upstream ทั้ง 2 กลุ่ม | [E2E.md](hw/results/deploy/E2E.md) · [gpu-e2e.gif](hw/evidence/gif/gpu-e2e.gif) · [gpu-load.gif](hw/evidence/gif/gpu-load.gif) · [gpu-failover.gif](hw/evidence/gif/gpu-failover.gif) |
| Test Case ของเว็บ | 61/61 ผ่าน · ครบ Exit Criteria | [TEST-REPORT.md](hw/test/TEST-REPORT.md) |
| ค่าเช่า GPU จริง | 1.6550 USD | [cost.md](hw/results/cost.md) |
| ข้อสรุปส่งมอบ | ส่งมอบได้ | [DELIVERY.md](hw/DELIVERY.md) |

### สิ่งที่ไม่เป็นไปตามแผน

- `requirements-gpu.txt` ขาด `matplotlib` · เทรนจบแล้วแต่ `plot_curves` ล้ม · ติดตั้งบนเครื่องเช่าแล้วสร้างกราฟจาก log เดิม (ไม่ได้เทรนใหม่)
- `loadgen_raw.jsonl` (160 MB) และ `nginx_access.log` (52 MB) บีบอัดเป็น `.gz` ตามโจทย์ · sha256 ใน heartbeat เป็นของไฟล์ก่อนบีบอัด
- `check_evidence.py` บนเครื่องเช่าให้ K15 ไม่ผ่าน 1 ภาพ (`eval_0010.jpg` ถ่ายตรงรอยต่อ eval → serve) · ตรวจซ้ำบนเครื่องเราจากสาขา `evidence-live` ผ่าน
- `vast_backcheck.mp4` ไม่มี: ต้องล็อกอิน Vast.ai ในเบราว์เซอร์ภายใน 60 นาทีหลังลบเครื่อง (07:05Z) แต่ไม่ได้ล็อกอินทัน
- `vast_billing.csv` ดึงด้วย `vastai show invoices-v1 --charges` (API เดียวกับหน้า Billing) หลังลบเครื่อง 1–24 ชั่วโมง เพราะไม่ได้ล็อกอินหน้าเว็บ
