#!/usr/bin/env bash
# ซ้อม session.sh ทุกขั้นด้วย FAKE_MODEL=1 ใน container แยก · HOME จำลองอยู่นอก repo (ค่าเริ่ม /tmp/cwn6a-gpurun-reh)
#   bash hw/app/ai/run/rehearsal/rehearse.sh          # build + รัน (~10–15 นาที) · ผลสรุปที่ $REH/out
#   bash hw/app/ai/run/rehearsal/rehearse.sh clean    # ลบ container · image · โฟลเดอร์ชั่วคราว
# ต้องมี torch(CPU)+ultralytics สำหรับ Python 3.12 ที่ VENV_SP (mount อ่านอย่างเดียว) เพื่อรัน train.py/eval_val.py จริงบน CPU
# recorder = recorder.py ตัวจริงของผู้สอน (RECORDER_PY · ตรวจ sha256 ก่อนคัดลอกเข้า HOME จำลอง · ไม่แก้ ไม่เก็บใน repo)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$(cd "$HERE/../../.." && pwd)"
REH="${REH:-/tmp/cwn6a-gpurun-reh}"
NAME="${NAME:-cwn6a-gpurun-reh}"
IMG="${IMG:-cwn6a-gpurun-reh:latest}"
VENV_SP="${VENV_SP:-/tmp/b09venv/lib/python3.12/site-packages}"
RECORDER_PY="${RECORDER_PY:-$(cd "$APP/../.." && pwd)/../spec/recorder.py}"   # ค่าเริ่ม: โฟลเดอร์ spec ข้าง repo
RECORDER_SHA256=954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a

if [[ "${1:-}" == clean ]]; then
    docker rm -f "$NAME" >/dev/null 2>&1 || true
    docker rmi "$IMG" >/dev/null 2>&1 || true
    rm -rf "$REH"
    echo "ลบ container $NAME · image $IMG · $REH แล้ว"
    exit 0
fi
case "$REH" in "$APP"* | "$(dirname "$(dirname "$APP")")"*) echo "REH ต้องอยู่นอก repo" >&2; exit 2 ;; esac
[[ -d "$VENV_SP/ultralytics" ]] || { echo "ไม่พบ ultralytics ใน $VENV_SP" >&2; exit 2; }
[[ -f "$RECORDER_PY" ]] || { echo "ไม่พบ recorder.py ($RECORDER_PY) · ตั้ง RECORDER_PY=<พาธ recorder.py ของผู้สอน>" >&2; exit 2; }
got="$(sha256sum "$RECORDER_PY" | cut -d' ' -f1)"
[[ "$got" == "$RECORDER_SHA256" ]] || { echo "recorder.py sha256 $got ≠ ของผู้สอน $RECORDER_SHA256" >&2; exit 2; }
docker rm -f "$NAME" >/dev/null 2>&1 || true
rm -rf "$REH"
mkdir -p "$REH/home/hw/app" "$REH/kit" "$REH/out"
cp -a "$APP/ai" "$APP/dashboard" "$APP/.env.example" "$REH/home/hw/app/"
find "$REH/home/hw/app" -name __pycache__ -prune -exec rm -rf {} +
rm -rf "$REH/home/hw/app/dashboard/state" "$REH/home/hw/app/dashboard/frames"
cp -a "$HERE/." "$REH/kit/"
cp "$RECORDER_PY" "$REH/home/recorder.py"   # HOME จำลอง ~/recorder.py (inner.sh ตรวจ sha256 ซ้ำก่อนเปิด)
docker build -q -t "$IMG" "$REH/kit" >/dev/null
echo "เริ่มซ้อม $(date -u +%H:%M:%SZ) · container $NAME · HOME จำลอง $REH/home"
docker run -d --name "$NAME" --memory 6g -e HOME=/root \
    -v "$REH/home:/root" -v "$REH/kit:/reh:ro" -v "$REH/out:/out" \
    -v "$VENV_SP:/venv-sp:ro" -v "$REH/kit/nvidia-smi:/usr/bin/nvidia-smi:ro" \
    "$IMG" bash /reh/inner.sh >/dev/null
rc="$(docker wait "$NAME")"
docker logs "$NAME" >"$REH/out/container.log" 2>&1
echo "จบ $(date -u +%H:%M:%SZ) · container exit $rc · ผล: $REH/out (steps.txt · check_evidence.txt · container.log)"
cat "$REH/out/steps.txt"
