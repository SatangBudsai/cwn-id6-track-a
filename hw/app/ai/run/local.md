# ลำดับคำสั่งฝั่งเครื่องเรา · CoolerCheck (แทร็ก A · `hw-6a-6ne9uh`)

เครื่องเรา: Windows 11 + **Git Bash** (มี `python` `node` `ssh` `scp` `tar` `sha256sum` · `vastai` `gh` `docker` ติดตั้งแล้ว)
เครื่องที่เช่า: image `pytorch/pytorch:<รุ่น>-cuda12.x-cudnn9-runtime` · 2 GPU 24 GB รุ่นเดียวกัน · งานบนเครื่องนั้นสั่งผ่าน
`hw/app/ai/run/session.sh` ทั้งหมด (ดูหัวไฟล์ session.sh)

- ทุกคำสั่งรันใน Git Bash ที่ root ของ repository `cwn-id6-track-a` เว้นแต่บอกไว้
- **ไม่มี key จริงในไฟล์นี้** ทุกค่าลับอ่านจาก `.env` ของเครื่องเรา (ไม่ commit) ผ่านตัวแปร shell
- กล่อง `[เครื่องที่เช่า]` คือคำสั่งที่ส่งผ่าน `$SSH '…'` · กล่องอื่นรันบนเครื่องเรา
- ลำดับเวลาโดยประมาณ (2× RTX 3090): setup 10–15 นาที · train 25–40 นาที (เพดาน 55) · eval 5–15 นาที · serve 15 นาที · load + failover 35–50 นาที · teardown 10 นาที

## 0 · ตัวแปรของ session (เปิด Git Bash ใหม่ทุกครั้งให้รันบล็อกนี้ก่อน)

```bash
cd /c/work/cwn-id6-track-a                       # ← ที่อยู่ของ repository บนเครื่องเรา
set -a; . ./.env; set +a                          # VAST_API_KEY ROBOFLOW_API_KEY HF_TOKEN GH_EVIDENCE_TOKEN AI_API_KEY (ไม่ commit)
export TAG=hw-6a-6ne9uh
export NONCE="<nonce 12 ตัวจาก Google Sheet>"     # 6 ตัวแรกต้องเป็น 6ne9uh
export GH_OWNER="<github owner>"
export VAST_STATE="$HOME/secrets/vast-state.json" # storage state ของ Playwright ที่ล็อกอิน Vast.ai แล้ว (นอก repo)
export WORK_OUT="$HOME/cwn-gpu-run"              # ที่เก็บของนอก repo: ล็อก · ภาพ C1 ของชุดลับ · json ดิบ
mkdir -p "$WORK_OUT"
[ "${NONCE:0:6}" = "${TAG##*-}" ] && echo "nonce ตรงป้ายเครื่อง" || echo "!! nonce ไม่ตรงป้ายเครื่อง"
```

ครั้งแรกเท่านั้น: สร้าง `AI_API_KEY` (key ระหว่างเว็บกับ NGINX) แล้วเก็บใน `.env`

```bash
grep -q '^AI_API_KEY=' .env || echo "AI_API_KEY=$(python -c 'import secrets;print(secrets.token_urlsafe(32))')" >> .env
git check-ignore -q .env && echo ".env ถูก ignore แล้ว" || echo "!! .env ไม่ถูก ignore ห้าม commit"
```

## 1 · ก่อนเช่า (ทำครั้งเดียว · README ขั้นที่ 1)

```bash
# 1.1 recorder.py ของผู้สอน: sha256 ต้องเป็น 954d3c36…4f3a
sha256sum "$WORK_OUT/recorder.py"
# 1.2 ชุดวัดผลลับของข้อ 10 แตกไว้นอก repo · ตรวจ sha256 ทุกไฟล์กับ manifest.csv
python - "$WORK_OUT/hidden_eval" <<'PY'
import csv, hashlib, sys, pathlib
d = pathlib.Path(sys.argv[1]); rows = list(csv.DictReader(open(d / "manifest.csv", encoding="utf-8-sig")))
bad = [r["id"] for r in rows if hashlib.sha256(next(d.glob(r["id"] + ".*")).read_bytes()).hexdigest() != r["sha256"]]
print(len(rows), "รายการ · sha256 ไม่ตรง", bad)
PY
# 1.3 branch evidence-live (ถ้ายังไม่มี) ตาม README ขั้นที่ 1 ข้อ 1 · token แบบ fine-grained อยู่ใน .env เท่านั้น
git ls-remote --heads origin evidence-live
# 1.4 ติดตั้งเครื่องมือ dashboard (ครั้งเดียว)
pip install -r hw/app/dashboard/requirements.txt && python -m playwright install chromium
```

## 2 · เช่าเครื่อง (ใช้สกิล `vastai` · ตั้ง label = `$TAG`)

ค้นเครื่อง 2 GPU รุ่นเดียวกัน ≥ 24 GB · disk ≥ 80 GB · เปิดพอร์ต 8080 · image pytorch/pytorch CUDA 12.x
(คำสั่งค้นและราคาเพดานใช้ตามสกิล `vastai` · `<OFFER_ID>` มาจากผลค้น)

```bash
vastai create instance <OFFER_ID> --image pytorch/pytorch:2.5.1-cuda12.4-cudnn9-runtime --disk 80 \
    --label "$TAG" --env '-p 8080:8080' --ssh --direct
export VAST_ID="<instance id ที่ได้>"
# รอสถานะ running แล้วอ่าน ssh และพอร์ตสาธารณะของ 8080
vastai show instance "$VAST_ID" --raw > "$WORK_OUT/vast_raw_start.json"
eval "$(python - "$WORK_OUT/vast_raw_start.json" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))
print(f"export SSH_HOST={j.get('ssh_host')} SSH_PORT={j.get('ssh_port')} PUB_IP={j.get('public_ipaddr','').strip()}")
p = (j.get('ports') or {}).get('8080/tcp') or [{}]
print(f"export NGINX_PUB_PORT={p[0].get('HostPort', '')}")
PY
)"
export SSH="ssh -o ServerAliveInterval=30 -p $SSH_PORT root@$SSH_HOST"
echo "ssh $SSH_HOST:$SSH_PORT · NGINX สาธารณะ http://$PUB_IP:$NGINX_PUB_PORT"
# vast_instance_start.json: ลบค่าลับ (extra_env · jupyter_token · onstart · ssh_key) ก่อนเก็บ
python - "$WORK_OUT/vast_raw_start.json" "$WORK_OUT/vast_instance_start.json" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))
for k in ("extra_env", "jupyter_token", "onstart", "ssh_key"):
    j.pop(k, None)
json.dump(j, open(sys.argv[2], "w"), indent=1)
print("label:", j.get("label"), "· gpus:", j.get("num_gpus"), j.get("gpu_name"))
PY
```

## 3 · ส่งไฟล์และเปิด recorder (README ขั้นที่ 2 · recorder ต้องเป็นงานแรกบนเครื่อง)

```bash
# 3.1 evidence-live + recorder เป็นงานแรก (token พิมพ์ผ่าน env ของคำสั่ง ไม่เขียนลงไฟล์บนเครื่องที่เช่า)
scp -P "$SSH_PORT" "$WORK_OUT/recorder.py" root@"$SSH_HOST":~/recorder.py
$SSH "export GH_EVIDENCE_TOKEN='$GH_EVIDENCE_TOKEN' NONCE='$NONCE';
  git clone -q --branch evidence-live --single-branch https://x-access-token:\${GH_EVIDENCE_TOKEN}@github.com/$GH_OWNER/cwn-id6-track-a.git ~/evidence &&
  mkdir -p ~/hw/results && echo setup > ~/hw/PHASE &&
  cd ~ && sha256sum recorder.py &&
  nohup python3 recorder.py --nonce \"\$NONCE\" --examinee 6a --repo ~/evidence --watch ~/hw/results --phase-file ~/hw/PHASE > ~/recorder.log 2>&1 &
  sleep 5; tail -n 3 ~/recorder.log"
scp -P "$SSH_PORT" "$WORK_OUT/vast_instance_start.json" root@"$SSH_HOST":~/evidence/evidence/live/

# 3.2 โค้ด (ai · dashboard · .env.example) + ชุดวัดผลลับ (นอก results)
tar czf - --exclude=__pycache__ -C hw app/ai app/dashboard app/.env.example | $SSH 'mkdir -p ~/hw && tar xzf - -C ~/hw'
tar czf - -C "$WORK_OUT" hidden_eval | $SSH 'tar xzf - -C ~'

# 3.3 ค่าตั้งของ session (ไฟล์ chmod 600 บนเครื่องที่เช่าเท่านั้น · หายไปพร้อมเครื่อง)
$SSH 'mkdir -p ~/hw-run && umask 077 && cat > ~/hw-run/session.env' <<EOF
NONCE=$NONCE
STUDENT_TAG=$TAG
AI_API_KEY=$AI_API_KEY
ROBOFLOW_API_KEY=$ROBOFLOW_API_KEY
EOF
```

## 4 · setup: ติดตั้ง · ข้อมูล · preflight

```bash
$SSH 'tmux new -d -s hw "bash ~/hw/app/ai/run/session.sh install && bash ~/hw/app/ai/run/session.sh data && bash ~/hw/app/ai/run/session.sh preflight"'
$SSH 'tail -f ~/hw-run/logs/preflight.log'          # Ctrl-C เมื่อเห็น "preflight: PASS … FAIL 0"
$SSH 'bash ~/hw/app/ai/run/session.sh status'
```

ไม่มี tmux ใช้ `nohup` แทน: `$SSH 'nohup bash ~/hw/app/ai/run/session.sh install > /dev/null 2>&1 &'`
(ล็อกทุกขั้นอยู่ที่ `~/hw-run/logs/<ขั้น>.log` · exit code ทุกขั้นสรุปใน `~/hw-run/logs/session.log`)

## 5 · tunnel + dashboard + capture (เปิดก่อนเริ่ม train · ค้างไว้ถึงจบ eval)

เปิด Git Bash 3 หน้าต่าง (รันบล็อก 0 ในแต่ละหน้าต่างก่อน)

```bash
# หน้าต่าง A · tunnel ไป dashboard agent (session.sh preflight เปิด agent ที่ 127.0.0.1:8765 ให้แล้ว)
ssh -N -o ServerAliveInterval=30 -L 8765:127.0.0.1:8765 -p "$SSH_PORT" root@"$SSH_HOST"
```

```bash
# หน้าต่าง B · หน้า Live Training Dashboard ที่ http://127.0.0.1:8770/
python hw/app/dashboard/server.py
```

```bash
# หน้าต่าง C · จับภาพทุก 20 วินาทีช่วง train/eval แล้ว scp ขึ้น ~/evidence/evidence/live/timelapse/frames/
python hw/app/dashboard/capture.py --storage-state "$VAST_STATE" --remote root@"$SSH_HOST" --ssh-port "$SSH_PORT"
```

ก่อนไปข้อ 6 เปิด `hw/app/dashboard/state/vast.jpg` ดูด้วยตา 1 ครั้ง: อีเมล ยอดเงิน key ต้องเบลอ · เห็นป้าย `$TAG` และ 2 GPU

## 6 · train → eval → serve (ต่อกันอัตโนมัติ · หลุดแล้วต่อได้)

```bash
$SSH 'tmux new -d -s hw "bash ~/hw/app/ai/run/session.sh all-until-serve"'
$SSH 'tail -f ~/hw-run/logs/all-until-serve.log'   # ssh หลุดได้ งานใน tmux ทำต่อ · ต่อใหม่แล้ว tail อีกครั้ง
```

- train จบเองภายใน 55 นาทีของช่วง train (ค่าเริ่ม 40 epoch · imgsz 960 · batch 16 · งบ train.py 50 นาที) แล้วย้าย PHASE เป็น eval ทันที
- eval: validation → ชุดลับ baseline → trained ผ่าน NGINX แบบที่ 3 (≤ 60 นาที) แล้วย้าย PHASE เป็น serve
- ถ้าล้มกลางทาง: อ่าน `~/hw-run/logs/all-until-serve.log` แก้สาเหตุ แล้วรันคำสั่งเดิมซ้ำ (ขั้นที่ครบแล้วข้าม · ขั้นที่ค้างครึ่งทางจะหยุดและบอกให้ใช้ `FORCE=1` ถ้าตั้งใจทำใหม่)
- จบ eval แล้วหยุด capture.py (หน้าต่าง C · Ctrl-C) ได้

## 7 · serve: ต่อเว็บ AI_MODE=gpu และขั้น C1 (10 รายการแรกของ ORDER)

```bash
# 7.1 ตั้ง .env ของเว็บเป็นโหมด GPU (ใช้ NGINX พอร์ต 8080 ของเครื่องที่เช่า · key เดียวกัน)
cd hw/app
[ -f .env ] || cp .env.example .env
AI_MODE=gpu AI_BASE_URL="http://$PUB_IP:$NGINX_PUB_PORT" VAST_INSTANCE_ID="$VAST_ID" STUDENT_TAG="$TAG" python - <<'PY'
import os, re, pathlib
p = pathlib.Path(".env"); s = p.read_text()
for k in ("AI_MODE", "AI_BASE_URL", "AI_API_KEY", "VAST_INSTANCE_ID", "STUDENT_TAG"):
    line = f"{k}={os.environ[k]}"
    s = re.sub(rf"^{k}=.*$", lambda _m: line, s, flags=re.M) if re.search(rf"^{k}=", s, re.M) else s.rstrip("\n") + "\n" + line + "\n"
p.write_text(s); print("ตั้ง hw/app/.env เป็นโหมด GPU แล้ว · AI_BASE_URL =", os.environ["AI_BASE_URL"])
PY
curl -s -o /dev/null -w 'healthz %{http_code}\n' "http://$PUB_IP:$NGINX_PUB_PORT/healthz"
curl -s -o /dev/null -w 'ไม่มี key %{http_code} (ต้อง 401)\n' -X POST "http://$PUB_IP:$NGINX_PUB_PORT/v1/detect"
docker compose up -d --build
cd ../..
# 7.2 ดึง 10 รายการแรกของ ORDER มาไว้นอก repo (ภาพชุดลับ ห้าม commit) แล้วส่งผ่านหน้า /submit ด้วย staff1
scp -P "$SSH_PORT" -r root@"$SSH_HOST":~/hw-run/c1 "$WORK_OUT/c1"
cat "$WORK_OUT/c1/ORDER10.tsv"
```

- พอร์ต 8080 สาธารณะเข้าไม่ได้ → ใช้ tunnel แทน: `ssh -N -L 18080:127.0.0.1:8080 -p "$SSH_PORT" root@"$SSH_HOST"` แล้วตั้ง `AI_BASE_URL=http://host.docker.internal:18080` ใน `hw/app/.env` และ `docker compose up -d web`
- อัด `evidence/gif/gpu-e2e.gif` ระหว่างส่ง 10 ภาพจนได้สถานะ + หน้า `/telemetry` (admin1) ที่ upstream ทั้ง 2 กลุ่ม `up` · เห็น `build-stamp`
- เขียน `hw/results/deploy/E2E.md` จากหน้า `/results` (`data-request-id` · `data-upstream` · `data-status`) แล้วตรวจว่า request_id อยู่ใน `nginx_access.log` หลังดึงผลกลับ (ข้อ 9)

## 8 · load → failover (อย่าส่งงานผ่านเว็บระหว่างนี้)

```bash
$SSH 'tmux new -d -s hw "bash ~/hw/app/ai/run/session.sh load && bash ~/hw/app/ai/run/session.sh failover; echo exit \$? >> ~/hw-run/logs/load-failover.rc"'
$SSH 'tail -f ~/hw-run/logs/load.log'               # c1 → c2 → c3 · จบด้วย "CHECK OK"
$SSH 'tail -f ~/hw-run/logs/failover.log'           # 90 s · หยุดกลุ่ม GPU 1 ที่วินาทีที่ 30
```

- ระหว่าง c3 อัด `evidence/gif/gpu-load.gif` หน้า `/telemetry` (ตัวนับทั้ง 2 กลุ่มเพิ่ม) · ระหว่าง failover อัด `gpu-failover.gif` ช่วงวินาทีที่ 25–45 (กลุ่ม GPU 1 เป็น `down`)
- load ถูกตัดกลางทาง → รัน `session.sh load` ซ้ำ จะทำต่อจากขั้นที่ค้าง (`--resume`) · failover มีผลแล้วจะไม่ยิงซ้ำ
- exit 3 ของ failover = ยิงครบแต่ error ช่วง [40,90) > 0 · เก็บผลตามจริง ไม่ยิงใหม่

## 9 · pack → ดึงผลกลับ → ลบเครื่อง (README ขั้นที่ 7)

```bash
# 9.1 วิดีโอ timelapse + ตรวจไฟล์ผล + sha256 ของ weights อยู่ใน heartbeat → PHASE=teardown
$SSH 'bash ~/hw/app/ai/run/session.sh pack'
# 9.2 vast_instance_end.json (ลบค่าลับ) วางใน evidence/live ให้ recorder push
vastai show instance "$VAST_ID" --raw > "$WORK_OUT/vast_raw_end.json"
python - "$WORK_OUT/vast_raw_end.json" "$WORK_OUT/vast_instance_end.json" <<'PY'
import json, sys
j = json.load(open(sys.argv[1]))
for k in ("extra_env", "jupyter_token", "onstart", "ssh_key"):
    j.pop(k, None)
json.dump(j, open(sys.argv[2], "w"), indent=1)
PY
scp -P "$SSH_PORT" "$WORK_OUT/vast_instance_end.json" root@"$SSH_HOST":~/evidence/evidence/live/
# 9.3 ตรวจหลักฐานบนเครื่องที่เช่า (ไฟล์ยังอยู่ครบ) แล้วปิด recorder ด้วย kill (ไม่ใช่ kill -9) รอ final_push=ok
$SSH 'set -a; . ~/hw-run/session.env; set +a; python3 ~/hw/app/ai/run/check_evidence.py' | tee "$WORK_OUT/check_evidence_remote.txt"
#     (K3 เตือนว่า "บรรทัดสุดท้ายยังไม่ใช่ exit" ได้ตามปกติ · recorder รอ push ที่ค้าง ≤ 65 s แล้ว push สุดท้าย ≤ 60 s → รอได้ถึง 150 s)
$SSH 'kill $(pgrep -f "python3 recorder.py"); for i in $(seq 150); do grep -q final_push ~/recorder.log && break; sleep 1; done; grep -E "push:|final_push" ~/recorder.log | tail -n 3'
#     ต้องเห็น "exit on signal 15 final_push=ok" · ถ้าเป็น push-failed: … ให้แก้ token/เครือข่ายแล้วเปิด recorder ใหม่ (ต่อโซ่เดิม) แล้ว kill อีกครั้ง
# 9.4 ดึงผลกลับแบบไบต์ตรง (tar ไม่แก้ไฟล์) · ล็อกของ session เก็บนอก repo
$SSH 'tar cf - -C ~/hw results' | tar xf - -C hw/
$SSH 'tar czf - -C ~ hw-run/logs recorder.log' > "$WORK_OUT/remote-logs.tgz"
# 9.5 evidence-live จาก GitHub ต้องมี heartbeat ช่วง teardown ก่อนลบเครื่อง
git clone -q --branch evidence-live --single-branch "https://github.com/$GH_OWNER/cwn-id6-track-a.git" "$WORK_OUT/evidence-live" 2>/dev/null || git -C "$WORK_OUT/evidence-live" pull -q
tail -n 1 "$WORK_OUT/evidence-live/evidence/live/heartbeat.jsonl" | python -c "import json,sys;d=json.loads(sys.stdin.read());print('heartbeat สุดท้าย', d['ts_utc'], d['phase'], d['reason'], '(ต้องเป็น teardown exit)')"
python hw/app/ai/run/check_evidence.py --results hw/results --evidence "$WORK_OUT/evidence-live" \
    --frames-dir hw/app/dashboard/frames --nonce "$NONCE" | tee "$WORK_OUT/check_evidence_local.txt"
# 9.6 ลบเครื่อง แล้วเก็บ instances_empty.txt (บรรทัดแรก = เวลา UTC)
vastai destroy instance "$VAST_ID"
{ date -u +%Y-%m-%dT%H:%M:%SZ; vastai show instances; } > "$WORK_OUT/evidence-live/evidence/live/instances_empty.txt"
cat "$WORK_OUT/evidence-live/evidence/live/instances_empty.txt"
```

## 10 · backcheck (ภายใน 60 นาทีหลังลบเครื่อง) · billing · ปิดงาน

```bash
# 10.1 vast_backcheck.mp4: Billing ที่เห็น instance ป้าย $TAG → Instances ว่าง · เบลออีเมล ยอดเงิน key · มุมจอมีนาฬิกา UTC และ nonce · ≤ 60 s
python hw/app/ai/run/backcheck.py --storage-state "$VAST_STATE" --nonce "$NONCE" --tag "$TAG" --instance-id "$VAST_ID" \
    --out "$WORK_OUT/evidence-live/evidence/live/vast_backcheck.mp4"
# เปิดดูวิดีโอ 1 ครั้ง: เห็นแถวของ instance (เวลาเริ่ม · จบ · ยอด) · Instances ว่าง · อีเมล/ยอดคงเหลือ/key ถูกเบลอ
# 10.2 (หลังลบเครื่อง 1–24 ชั่วโมง) export CSV จากหน้า Billing ด้วยมือ → vast_billing.csv
cp "<ไฟล์ CSV ที่ดาวน์โหลด>" "$WORK_OUT/evidence-live/evidence/live/vast_billing.csv"
# 10.3 commit ปิดงานบน evidence-live (เฉพาะ 3 ไฟล์ · ไม่แก้ไฟล์อื่น · ไม่ force push)
cd "$WORK_OUT/evidence-live"
git add evidence/live/instances_empty.txt evidence/live/vast_backcheck.mp4 evidence/live/vast_billing.csv
git commit -m "evidence-live: teardown files" && git push origin evidence-live
cd -
# 10.4 ลบ fine-grained token hw-evidence-6a บน GitHub (Settings → Developer settings → Fine-grained tokens → Delete)
# 10.5 results/cost.md จากแถวของ $VAST_ID ใน vast_billing.csv · COMPARE.md · SERVING.md · E2E.md แล้ว commit main
git status --short hw/results | head            # weights/ ไม่ถูก commit (.gitignore)
# 10.6 Release: asset best.pt + baseline.pt (sha256 ต้องตรง model-card.json)
sha256sum hw/results/train/weights/*.pt; python -c "import json;[print(f['sha256'],f['name']) for f in json.load(open('hw/results/train/model-card.json'))['files']]"
git tag hw-final && git push origin main hw-final
gh release create hw-final hw/results/train/weights/best.pt hw/results/train/weights/baseline.pt --title hw-final --notes "weights"
```

## ถ้าเกิดปัญหา

| อาการ | ทำอย่างไร |
|---|---|
| ssh หลุดระหว่างงาน | งานใน tmux/nohup ทำต่อ · ต่อใหม่ด้วย `$SSH` แล้ว `tail -f ~/hw-run/logs/<ขั้น>.log` · ห้ามสั่งขั้นเดิมซ้อน (session.sh ตอบ exit 75 ถ้ามีขั้นอื่นรันอยู่) |
| `session.sh status` | ดูว่าขั้นไหนครบ · heartbeat ล่าสุด · PHASE ที่เปลี่ยนแต่ละครั้ง |
| preflight FAIL เรื่อง push | ดู `~/recorder.log` (token หมดอายุ/เครือข่าย) · recorder push ทุก 10 นาที ห่างเกิน 15 นาทีเสีย K3 |
| train ล้มกลางทาง | อ่านล็อก แก้แล้ว `FORCE=1 bash ~/hw/app/ai/run/session.sh train` (นับเวลาช่วง train ต่อจากเดิม · เหลือ < 12 นาทีจะไม่เริ่ม) |
| eval ค้างครึ่งไฟล์ | `FORCE=1 … eval` ส่งใหม่ทั้งรอบของไฟล์นั้น (สำเนาเดิมเก็บใน `~/hw-run/backup`) |
| เว็บต่อ NGINX ไม่ได้ | `curl http://$PUB_IP:$NGINX_PUB_PORT/healthz` · ใช้ tunnel ตามข้อ 7 · key ใน `hw/app/.env` ต้องเท่ากับ `~/hw-run/session.env` |
