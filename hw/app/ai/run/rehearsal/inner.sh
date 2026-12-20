#!/usr/bin/env bash
# ทำงานใน container ซ้อม · HOME=/root คือ HOME จำลอง (mount จาก /tmp นอก repo) · ผลทั้งหมดอยู่ใน HOME จำลอง
set -uo pipefail
export HOME=/root FAKE_MODEL=1 NONCE=6ne9uhrehrs1 STUDENT_TAG=hw-6a-6ne9uh
export FAKE_INFER_MS=150 FAKE_PER_IMAGE_MS=40                    # server ปลอมช้าพอให้แต่ละแบบถึงกติกาหยุดเร็ว
export REH_WARMUP_S=2 REH_MEASURE_S=8                            # ย่อเวลา load (ซ้อมเท่านั้น)
export FAKE_EPOCHS=150 FAKE_IMGSZ=256                            # recorder จริงเขียนทุก 60 s ช่วง train → เทรน ~4 นาทีให้มัธยฐาน util ของช่วง train ไม่ใช่ 0 (K4)
RECORDER_SHA256=954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a
S="bash /root/hw/app/ai/run/session.sh"
step() { local t0=$SECONDS; echo; echo "################ $* ################"; "$@"; local rc=$?; echo "################ exit $rc · $((SECONDS - t0)) s ################"; echo "$* => $rc" >>/out/steps.txt; return $rc; }

: >/out/steps.txt
mkdir -p /root/hw/results /root/hw-run
echo setup >/root/hw/PHASE
# evidence-live: remote เปล่า (แทน GitHub) + clone แบบ README ขั้นที่ 1–2
git init -q --bare /root/remote.git
git -C /root init -q -b evidence-live evidence
mkdir -p /root/evidence/evidence/live && echo "$STUDENT_TAG" >/root/evidence/evidence/live/TAG
git -C /root/evidence add -A && git -C /root/evidence -c user.name=reh -c user.email=reh@x commit -q -m "evidence-live: init"
git -C /root/evidence remote add origin /root/remote.git && git -C /root/evidence push -q -u origin evidence-live
python3 /reh/make_hidden.py --out /root/hidden_eval --truth /out/hidden_truth.csv --n 200
printf 'NONCE=%s\nSTUDENT_TAG=%s\nAI_API_KEY=%s\n' "$NONCE" "$STUDENT_TAG" "rehearsal-only-key-0123456789" >/root/hw-run/session.env
chmod 600 /root/hw-run/session.env
# recorder.py ตัวจริงของผู้สอน (rehearse.sh คัดลอกไว้ที่ ~/recorder.py) · ตรวจ sha256 ก่อนเปิดแบบ README ขั้นที่ 2
got="$(sha256sum /root/recorder.py | cut -d' ' -f1)"
[[ "$got" == "$RECORDER_SHA256" ]] || { echo "recorder.py sha256 $got ≠ $RECORDER_SHA256 · หยุดซ้อม" | tee -a /out/steps.txt; exit 3; }
echo "recorder.py sha256 = ของผู้สอน" | tee -a /out/steps.txt
cd /root
# CONTAINER_ID แทน instance id ของ Vast.ai (recorder อ่านจาก env) · ไม่มีค่านี้จะได้ instance_id=null
CONTAINER_ID=C.99999999 setsid nohup python3 recorder.py --nonce "$NONCE" --examinee 6a --repo ~/evidence \
    --watch ~/hw/results --phase-file ~/hw/PHASE >~/recorder.log 2>&1 </dev/null &
REC_PID=$!
echo "$REC_PID" >/root/recorder.pid
setsid nohup python3 /reh/frame_feeder.py --hw-root /root/hw --live /root/evidence/evidence/live >/out/feeder.log 2>&1 </dev/null &
FEEDER=$!
sleep 3

# 1) install → serve ต่อเนื่องผ่าน nohup (แบบที่ใช้บนเครื่องจริง)
cd /root
nohup bash -c "$S all-until-serve; echo \$? > /root/hw-run/all.rc" >/root/hw-run/nohup-all.out 2>&1 &
wait $!
echo "all-until-serve exit $(cat /root/hw-run/all.rc)" | tee -a /out/steps.txt
cat /root/hw-run/nohup-all.out

# 2) รันซ้ำหลัง "หลุด": ขั้นที่ครบแล้วต้องข้าม ไม่เขียนทับ
sha256sum /root/hw/results/train/train-log.csv /root/hw/results/quality/predictions.jsonl >/out/sha_before.txt
step $S all-until-serve
sha256sum /root/hw/results/train/train-log.csv /root/hw/results/quality/predictions.jsonl >/out/sha_after.txt
diff /out/sha_before.txt /out/sha_after.txt && echo "rerun: ไฟล์ผลไม่ถูกเขียนทับ" | tee -a /out/steps.txt

# 3) load: ตัด process กลางทาง (จำลอง process ตาย) แล้วรันซ้ำต้องทำต่อ (--resume) · ระหว่างรัน lock กันขั้นซ้อน
setsid bash -c "$S load" >/out/load-killed.out 2>&1 &
LPID=$!
sleep 22
step $S eval   # ต้องได้ 75 (มีขั้นอื่นรันอยู่)
kill -KILL -- -"$LPID" 2>/dev/null; pkill -KILL -f loadgen.py; sleep 1
echo "load ถูกตัดกลางทาง: $(wc -l </root/hw/results/serving/loadgen_raw.jsonl) บรรทัดใน loadgen_raw" | tee -a /out/steps.txt
step $S load
step $S failover
step $S pack
step $S status

# 4) ปิด recorder แบบ README (SIGTERM) → final push
kill "$REC_PID"   # SIGTERM ตาม docstring ของ recorder.py (รอ push ที่ค้าง ≤ 65 s → บรรทัด exit → push สุดท้าย)
for i in $(seq 150); do kill -0 "$REC_PID" 2>/dev/null || break; sleep 1; done
wait "$REC_PID"; echo "recorder exit $?" | tee -a /out/steps.txt
grep -E "push:|final_push" /root/recorder.log | tail -n 3 | tee -a /out/steps.txt
kill "$FEEDER" 2>/dev/null
bash /root/hw/app/ai/serve/cluster.sh down >/dev/null 2>&1; pkill -f dashboard/agent.py

# 5) ตรวจหลักฐานจากไฟล์ผลจริง: clone ใหม่จาก remote (แบบผู้ตรวจ) เทียบกับ working copy
git clone -q --branch evidence-live /root/remote.git /root/evidence-check
cmp /root/evidence/evidence/live/heartbeat.jsonl /root/evidence-check/evidence/live/heartbeat.jsonl \
    && echo "remote heartbeat = working copy" | tee -a /out/steps.txt
python3 /root/hw/app/ai/run/check_evidence.py --results /root/hw/results --evidence /root/evidence \
    --frames-dir /root/evidence/evidence/live/timelapse/frames --hidden-truth /out/hidden_truth.csv \
    --app /root/hw/app --json /out/check_evidence.json | tee /out/check_evidence.txt
echo "check_evidence exit ${PIPESTATUS[0]}" | tee -a /out/steps.txt
python3 /root/hw/app/ai/run/check_evidence.py --results /root/hw/results --evidence /root/evidence-check \
    --frames-dir /root/evidence/evidence/live/timelapse/frames --hidden-truth /out/hidden_truth.csv \
    --app /root/hw/app --json /out/check_remote.json >/out/check_remote.txt 2>&1
echo "check_evidence (remote clone) exit $?" | tee -a /out/steps.txt
cp -r /root/hw-run/logs /out/session-logs; cp /root/recorder.log /out/; git -C /root/evidence-check log --format='%cI %cn %s' >/out/evidence-git-log.txt; ls -la /root/evidence/evidence/live/timelapse >/out/timelapse.txt
find /root/hw/results -type f | sort >/out/results-files.txt
