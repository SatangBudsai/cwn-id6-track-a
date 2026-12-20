# Live Training Dashboard (ขั้นที่ 4 · timelapse)

หน้า 1280 × 720 แบ่ง 4 ช่องตาม README_hw.md ขั้นที่ 4:

| ช่อง | เนื้อหา | มาจาก |
|---|---|---|
| 1 ซ้ายบน | ภาพล่าสุดของหน้า Instances ของ Vast.ai (เบลออีเมล ยอดเงิน key · ไม่เบลอราคา `$/hr`) | `capture.py` -> `state/vast.jpg` |
| 2 ขวาบน | `nvidia-smi` ของ GPU ทั้ง 2 ใบ (util · หน่วยความจำ · W · °C) + กราฟ util 5 นาที · อัปเดตทุก 2 วินาที | `agent.py` บนเครื่องที่เช่า |
| 3 ซ้ายล่าง | ค่าล่าสุด (step · epoch · train_loss · lr · val_loss · mAP50) + กราฟ train/val loss ต่อ step และ mAP50 ต่อ epoch | `train-log.csv` · `val-log.csv` |
| 4 ขวาล่าง | ตอบแล้ว ÷ ทั้งหมด · error · คำตอบต่อ upstream ของ `baseline_predictions.jsonl` · `predictions.jsonl` (+ `val_predictions.jsonl`) | `results/quality/` · `results/train/` |
| มุมบน | นาฬิกา UTC (วินาที) · nonce · sha สั้นของ commit ล่าสุดใน `~/evidence` · `phase` | agent + นาฬิกาเครื่องเรา |

## เปิดใช้

บนเครื่องที่เช่า (ฟังเฉพาะ 127.0.0.1 · อ่านอย่างเดียว · standard library):

```bash
NONCE=... nohup python3 ~/repo/hw/app/dashboard/agent.py --hw-root ~/hw --evidence ~/evidence > ~/dash-agent.log 2>&1 &
```

บนเครื่องเรา:

```bash
ssh -N -L 8765:127.0.0.1:8765 -p <ssh_port> root@<host> &          # tunnel ไป agent
python3 hw/app/dashboard/server.py &                                  # http://127.0.0.1:8770/
pip install -r hw/app/dashboard/requirements.txt && python3 -m playwright install chromium
python3 hw/app/dashboard/capture.py --storage-state ~/secrets/vast-state.json \
    --remote root@<host> --ssh-port <ssh_port>                        # ทุก 20 s ช่วง train และ eval
```

- `capture.py` ทำงานตามเวลาคงที่ t0 + k × 20 s: จับหน้า dashboard เป็น JPEG quality 70 กว้าง 1280 px ชื่อ
  `train_0001.jpg` … / `eval_0001.jpg` … (เลขต่อจากไฟล์ใน `frames/`) แล้ว `scp` ขึ้น
  `~/evidence/evidence/live/timelapse/frames/` ทันที (ลองซ้ำได้ถึง 45 s) จากนั้นเปิดหน้า Vast.ai ใหม่ ฉีด CSS/JS
  เบลอ แล้วเขียน `state/vast.jpg` ให้รอบถัดไป · phase อื่นไม่จับภาพ
- เบลอด้วย 2 ชั้น: selector (`input[type=password]`, class ที่มี email/balance/credit/api-key) และการไล่ข้อความ
  (อีเมล · จำนวนเงินที่ไม่ใช่ `/hr` · key ฐาน 16 ≥ 32 ตัว หรือ `github_pat_…` · กล่องเล็กที่มีคำว่า Balance/Credit)
  ทดสอบกับหน้าจำลองแล้ว แต่หน้าจริงของ Vast.ai เปลี่ยนได้ ให้ **เปิด `state/vast.jpg` ดูด้วยตา 1 ครั้งก่อนเริ่มช่วง train**
  และใช้ `--vast-clip x,y,w,h` ตัดเฉพาะส่วนตารางของ instance ถ้าต้องการให้ช่อง 1 อ่านง่ายขึ้น
- storage state ของ Vast.ai อยู่นอก repository ห้าม commit และห้ามคัดลอกขึ้นเครื่องที่เช่า
- `state/` และ `frames/` เป็นผลของการรัน ไม่ต้อง commit (ภาพที่ส่งอยู่ใน branch `evidence-live`)
- ภาพทดสอบ: `python3 capture.py --no-vast --once --phases any`
- หลังจบช่วงให้รวมเป็นวิดีโอบนเครื่องที่เช่าด้วยคำสั่ง ffmpeg ในขั้นที่ 4 ข้อ 5
