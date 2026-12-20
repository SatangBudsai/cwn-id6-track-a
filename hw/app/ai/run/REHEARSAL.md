# ซ้อม session.sh ด้วย FAKE_MODEL=1 + recorder.py ตัวจริง · ผลที่รันจริง (รอบ 2 · 2026-12-20 UTC)

`bash hw/app/ai/run/rehearsal/rehearse.sh` (แล้วตามด้วย `rehearse.sh clean`) · container แยก (python:3.12-slim + nginx 1.26.3 +
ffmpeg) · HOME จำลองอยู่นอก repo (รอบนี้ `REH=/tmp/cwn6a-reh2`) · ไม่มี GPU · ไม่เรียกบริการที่เสียเงิน · push ไป bare repo ในเครื่องแทน GitHub

รอบ 1 (2026-12-20 ก่อนหน้า) ใช้ recorder จำลอง จึงยืนยันรูปแบบ heartbeat ไม่ได้ · รอบ 2 ใช้ **`recorder.py` ของผู้สอน (1.0-rc1 ·
sha256 `954d3c36…4f3a`)** ที่ไม่ได้แก้ และไม่ได้เก็บสำเนาไว้ใน repo: `rehearse.sh` อ่านจาก `RECORDER_PY` (ค่าเริ่ม `../spec/recorder.py` ข้าง repo)
ตรวจ sha256 แล้วคัดลอกเป็น `~/recorder.py` ของ HOME จำลอง · `inner.sh` ตรวจ sha256 ซ้ำก่อนเปิดตาม README ขั้นที่ 2

| ส่วนที่จำลอง | ทำอย่างไร |
|---|---|
| GPU | `rehearsal/nvidia-smi` mount เป็น `/usr/bin/nvidia-smi`: 2× "RTX 3090" 24 GB · util/mem คิดจาก process ที่ทำงานจริง (train.py/eval_val.py → GPU 0 · server พอร์ต 81xx/82xx → GPU 0/1) |
| recorder | `recorder.py` ตัวจริง · `--examinee 6a` · `CONTAINER_ID=C.99999999` แทน instance id ของ Vast.ai · ช่วงเวลาตามจริง (60 s · 5 s ในช่วง eval load failover teardown · push ทุก 600 s) · ปิดด้วย `kill <pid>` (SIGTERM) |
| ข้อมูล | `prepare_data.py --smoke` (train 24 · val 16) · ชุดลับสังเคราะห์ 200 ภาพ 1920×1080 + manifest.csv (`make_hidden.py`) |
| โมเดล | train.py / eval_val.py ของจริงบน CPU (ultralytics 8.4.250 · torch 2.16.0+cpu · **150 epoch** · imgsz 256) · serving ใช้ `FAKE_MODEL=1` ของ server.py |
| timelapse | `rehearsal/frame_feeder.py` แทน capture.py: ภาพทุก 20 s ช่วง train/eval ลง `~/evidence/evidence/live/timelapse/frames/` |
| เวลา load | `REH_WARMUP_S=2 REH_MEASURE_S=8` (เฉพาะ FAKE_MODEL=1) · failover 90 s / หยุดที่วินาทีที่ 30 ตามจริง |

## รูปแบบ heartbeat ของ recorder.py ที่ยืนยันแล้ว

- 1 บรรทัด JSON: `seq` · `ts_utc` (ISO ms Z) · `nonce` · `tag` = `hw-<examinee>-<nonce[:6]>` · `instance_id` · `phase` ·
  `reason` (`start` · `interval` · `phase-change` · `exit`) · `gpus[]` {`index` `uuid` `model` `util_pct` `mem_used_mb` `mem_total_mb` `power_w` `temp_c`} ·
  `files` {`"results/<path>"` หรือ `"live/<path>"`: {`sha256`, `bytes`}} **เฉพาะไฟล์ใหม่/เปลี่ยน** · `last_push` · `last_push_ok_utc` · `prev_hash`
- `static` {`recorder_sha256` `recorder_version` `nvidia_smi_path` `nvidia_smi_sha256` …} มีเฉพาะบรรทัดแรก · ทุก 60 บรรทัด · phase-change · exit
- ไม่มีช่อง `label` (nonce ใน label ของเครื่องตรวจจาก `vast_instance_start.json`) · เปลี่ยน PHASE แล้วได้บรรทัดใหม่ภายใน ~0.2 s
- `last_push` ของบรรทัดหนึ่งคือผลของ push ครั้งก่อน: บรรทัดแรกเป็น `none` เสมอ · push ตอนเข้า teardown ไปปรากฏเป็น `ok` ในบรรทัดถัดไป (5 s)
- push: หลังบรรทัดแรก · ทุก 600 s · ทันทีเมื่อเข้า teardown และเมื่อไฟล์เปลี่ยนในช่วง teardown · SIGTERM → รอ push ที่ค้าง ≤ 65 s → บรรทัด `exit`
  → push สุดท้าย → `exit on signal 15 final_push=ok lines=N` (exit code 0 · ไม่ ok = 1) · commit ใช้ชื่อ `cwn-recorder`

## ผลแต่ละขั้น (`~/hw-run/logs/session.log`)

| ขั้น | exit | เวลา | หมายเหตุ |
|---|---|---|---|
| recorder | — | — | `recorder.py sha256 = ของผู้สอน` · `instance_id=99999999 (env)` · push แรก ok |
| install | 0 | 11 s | |
| preflight | 0 | 2 s | PASS 33 · FAIL 0 · WARN 1 (`last_push: none` ของบรรทัดแรก ตามรูปแบบข้างบน) · SKIP 1 (torch.cuda) · รอบหลัง PASS 35 · WARN 0 |
| data | 0 | 1 s | |
| train | 0 | 241 s | 150 epoch · 450 step · 234 s · ช่วง train ใน heartbeat 4.0 นาที 5 บรรทัด |
| eval | 0 | 52 s | เลือก e150 · conf_threshold 0.50 · baseline/trained 200 บรรทัดผ่าน NGINX แบบที่ 3 |
| serve | 0 | 2 s | |
| all-until-serve ซ้ำ | 0 | 2 s | ทุกขั้นข้าม · sha256 ของ train-log.csv และ predictions.jsonl เท่าเดิม |
| eval ระหว่าง load รันอยู่ | **75** | 0 s | lock กันขั้นซ้อน |
| load (ถูก kill -9 ที่ 22 s แล้วรันซ้ำ) | 0 | 235 s | ทำต่อจาก 83 บรรทัด (`--resume`) · c1 = 4 · c2 = 8 · c3 = 96 · `summarize.py --check` OK |
| failover | 0 | 104 s | N_f = 48 · หยุด GPU 1 ที่วินาทีที่ 30.01 · error [0,30) 0 · [30,40) 0 · [40,90) 0 |
| pack | 0 | 7 s | weights อยู่ใน heartbeat (baseline.pt บรรทัด 3 ช่วง train · best.pt บรรทัด 8 ช่วง eval) → teardown → `push สำเร็จ` ในบรรทัดถัดไป |
| ปิด recorder | 0 | — | `kill <pid>` → `exit on signal 15 final_push=ok lines=94` |

push ที่ remote (commit ของ `cwn-recorder`): 21:32:16 (หลังบรรทัดแรก) · 21:42:19 (ครบ 600 s) · 21:43:33 (เข้า teardown) · 21:43:39 (exit)
· ห่างสูงสุด 10.1 นาที · clone ใหม่จาก remote ได้ heartbeat ตรงกับ working copy ทุกไบต์

## check_evidence.py กับผลซ้อม

- working copy `~/evidence` และ clone ใหม่จาก remote: **K1 K2 K3 K4 K5 K7 K8 K9 K10 K11 K15 = PASS** (exit 0 ทั้งคู่)
- K1: hash chain 94 บรรทัด · `static.recorder_sha256` = ของผู้สอนใน 9 บรรทัด · K3 (ประมาณจาก `last_push_ok_utc` + เวลา commit · ของจริงใช้เวลาฝั่ง GitHub)
- WARN ที่เหลือ: ไม่มี `vast_instance_start.json` (ป้ายเครื่อง · K2) · eval มี 1–2 บรรทัดที่ mem < 500 MB (บรรทัด phase-change ก่อนโหลดโมเดล) ·
  load GPU 1 mem < 500 MB 26 บรรทัด (c1/c2 ใช้ GPU 0 อย่างเดียว) · summary.json ใช้ 2 + 8 s (ซ้อม)

## บั๊ก/ช่องว่างที่พบจากรอบ 2 และแก้แล้ว

- **K4 ช่วง train ล้มเมื่อเทรนสั้น**: recorder จริงเขียนทุก 60 s ช่วง train · บรรทัด phase-change (ก่อน train.py เริ่ม) และบรรทัดปิดช่วง
  (หลัง train-log บรรทัดสุดท้าย) util = 0 เสมอ · ครั้งแรกเทรน 40 epoch 61 s ได้ 3 บรรทัด [0, 85, 0] มัธยฐาน 0 → FAIL ·
  ซ้อมใหม่ 150 epoch (5 บรรทัด มัธยฐาน 85) ผ่าน · เครื่องจริงเทรน 25–40 นาที (~30–40 บรรทัด มี 2 บรรทัดว่าง) ไม่กระทบ · ข้อความ K4 บอกจำนวนบรรทัดแล้ว
- check_evidence: อ่าน sha256 จาก `files` เท่านั้นเมื่อมี (ไม่นับ sha256 ของ recorder/nvidia-smi ใน `static`) · K2 ตรวจ `tag` ทุกบรรทัดของ heartbeat
  และเตือน `instance_id` ว่าง · เพิ่ม K1 และ K3 · K3 เป็น WARN (ไม่ FAIL) ถ้ายังไม่มีบรรทัด `exit` (ตรวจบนเครื่องก่อน kill ตาม local.md 9.3)
- session.sh pack: หลังเข้า teardown รอ `last_push = ok` ที่ `last_push_ok_utc` ≥ เวลาเข้า teardown (`sessionlib.py push-wait`) · `status` แสดง push ล่าสุด
- preflight: ตรวจ `tag` · `static.recorder_sha256` · `nvidia_smi_path` · `instance_id` · `last_push` จาก heartbeat (`none` ของบรรทัดแรก = WARN)
- local.md 9.3/9.5: รอ final_push ได้ถึง 150 s แล้วดูบรรทัด `final_push=ok` · บรรทัดสุดท้ายบน GitHub ต้องเป็น `teardown exit`
- make_report.py: เส้นเวลา Failover นับ error ตาม `t_start` ล้วน แต่ summary.json (และ hw_checker) นับคำขอที่เริ่มก่อนวินาทีที่ 30 แต่จบหลังหยุด
  upstream เป็นช่วง [30, 40) → เส้นเวลาไม่ตรงการ์ด/ตาราง · แก้ให้ใช้กติกาเดียวกัน (วางในช่อง 30–35) พร้อมป้าย "รวม N" ต่อช่วงและเตือนเมื่อไม่ตรง ·
  ทดสอบด้วยสำเนาผลซ้อมที่ใส่ error ที่ขอบช่วงแล้วสร้าง summary.json ใหม่ด้วย summarize.py: แบบเดิมเส้นเวลาได้ 10 · 3 · 1 เทียบการ์ด 2 · 11 · 1 ·
  แบบแก้ได้ 2 · 11 · 1 ตรงกัน
- เลิกใช้ `mock_recorder.py` (ลบแล้ว) · `inner.sh` ปิด recorder ด้วย `kill <pid>` แล้ว `wait` เอา exit code

## make_report.py กับผลซ้อม

`make_report.py --hw <hw ชั่วคราวนอก repo> --charts-dir <ชั่วคราว>` (results จากผลซ้อม · docs/test จาก repo · cost.md เป็นตัวแทน 0.00 เพราะไม่มีบิล)
แล้วเทียบตัวเลขที่เขียนจริงกับ summary.json และค่าที่คำนวณซ้ำจาก loadgen_raw.jsonl ด้วยโค้ดของ check_evidence (อ่านค่าจากกราฟผ่าน artist ของ matplotlib):
ความจุ · p95 · throughput · requests ทุกขั้นใน SERVING.md · การ์ดและบรรทัด Failover ใน DELIVERY.md · แท่ง error ต่อช่วง · ผลรวมเส้นเวลาต่อช่วง
(คำขอและ error) · ป้ายรวม · กราฟ capacity/delivery → **ตรง 148 รายการ · ไม่ตรง 0** ทั้งผลซ้อมจริง (error 0 · 0 · 0) และสำเนาที่ใส่ error (2 · 11 · 1)

## สิ่งที่การซ้อมนี้ยืนยันไม่ได้

- เวลาเทรนจริงบน RTX 3090 (ค่าเริ่ม 40 epoch · imgsz 960 · batch 16 คาดว่า 25–40 นาทีจากการประมาณ ไม่ได้วัด) และ util จริงของ GPU ช่วง train (K4 ≥ 30%)
- K3 ตามเวลา push ฝั่ง GitHub · push ผ่าน HTTPS + token (รอบนี้ push ไป bare repo ในเครื่อง) · `instance_id` จาก env ของ Vast.ai จริง
- `backcheck.py` และ capture.py กับหน้า Vast.ai จริง (ต้องเปิดดูวิดีโอด้วยตา) · การติดตั้ง apt/pip บน image pytorch/pytorch จริง
