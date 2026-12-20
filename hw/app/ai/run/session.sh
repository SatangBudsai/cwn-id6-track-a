#!/usr/bin/env bash
# CoolerCheck · GPU session บนเครื่องที่เช่า (แทร็ก A · hw-6a-6ne9uh) · รันทีละขั้น รันซ้ำได้ · รันผ่าน nohup/tmux ได้
#
#   bash ~/hw/app/ai/run/session.sh <step>
#
#   step          PHASE ที่เขียนก่อนเริ่ม   ทำอะไร
#   install       setup                   apt (nginx ffmpeg …) · pip ตาม requirements-gpu.txt (pin) · โหลด yolo11s.pt/yolo11n.pt/Arial.ttf ล่วงหน้า
#   preflight     setup (ถ้ายังอยู่ setup) ตรวจ GPU 2 ใบ · /usr/bin/nvidia-smi · ดิสก์ · nginx ffmpeg · recorder + push ล่าสุด · nonce/tag · hidden_eval sha256
#   data          setup                   prepare_data.py (Roboflow → split.json · DATA-CARD.md · data.yaml) กันภาพชุดลับออก (K6)
#   train         train                   train.py (ทั้งช่วง train ≤ TRAIN_PHASE_MAX_MIN=55 นาที) แล้วย้าย PHASE เป็น eval ทันทีเพื่อปิดช่วง train
#   eval          eval                    eval_val.py (validation · status_agreement) → ชุดลับ baseline → trained ผ่าน NGINX แบบที่ 3 (รวม ≤ 60 นาที) แล้วย้าย PHASE เป็น serve
#   serve         serve                   เปิดแบบที่ 3 ด้วย best.pt · เตรียม 10 รายการแรกของ ORDER (ขั้น C1) ไว้ใน ~/hw-run/c1
#   load          load                    loadgen.py --config all (c1 → c2 → c3 ตามกติกาหยุด) แล้ว summarize.py --check
#   failover      failover                failover.py (แบบที่ 3 · หยุดกลุ่ม GPU 1 ที่วินาทีที่ 30) แล้ว summarize.py --check
#   pack          failover → teardown     ffmpeg train.mp4/eval.mp4 · ตรวจไฟล์ผลครบ · sha256 ของ weights อยู่ใน heartbeat แล้ว → เขียน teardown
#   all-until-serve                       install → preflight → data → train → eval → serve (หยุดที่ขั้นแรกที่ล้ม)
#   status                                สรุปว่าขั้นไหนเสร็จแล้ว · phase ปัจจุบัน (ไม่เขียนอะไร)
#
# รันซ้ำหลังหลุด: ขั้นที่ผลครบแล้วจะข้าม (ไม่เขียนทับ) · ขั้นที่ค้างครึ่งทางจะไม่เขียนทับเอง ต้องสั่ง FORCE=1 ·
#   ถ้ายังมีขั้นอื่นรันอยู่ (lock) จะไม่เริ่มซ้อน · ไม่ถอย PHASE ย้อนหลัง (เว้นแต่ FORCE=1)
# ล็อก: ~/hw-run/logs/<step>-<UTC>.log (นอก results) · สรุปทุกขั้นใน ~/hw-run/logs/session.log
# exit code: 0 สำเร็จ · 1 ล้ม · 2 ใช้คำสั่งผิด · 3 failover รันครบแต่ไม่ผ่าน (error ช่วง [40,90) > 0) · 75 มีขั้นอื่นรันอยู่
#
# ค่าตั้ง (environment หรือไฟล์ ~/hw-run/session.env · chmod 600 · อยู่บนเครื่องที่เช่าเท่านั้น):
#   NONCE (จำเป็น)  STUDENT_TAG=hw-6a-6ne9uh  AI_API_KEY (จำเป็นตั้งแต่ eval)  ROBOFLOW_API_KEY (ขั้น data)
#   HW_ROOT=~/hw  EVIDENCE_REPO=~/evidence  HIDDEN_EVAL=~/hidden_eval  CC_WORK=~/cc-work  RUN_HOME=~/hw-run
#   EPOCHS=40 IMGSZ=960 BATCH=16 WORKERS=auto TRAIN_BUDGET_MIN=50 TRAIN_PHASE_MAX_MIN=55 EVAL_MAX_MIN=60
#   HB_WAIT_S (รอ heartbeat ที่มี phase ใหม่ · ค่าเริ่ม 90 · recorder.py เขียนทันทีเมื่อ PHASE เปลี่ยน · ช่วง train/serve ทุก 60 s)
#   PACK_PUSH_WAIT_S=180 (รอ push สำเร็จหลังเข้า teardown) · NO_PHASE_ADVANCE=1 (train/eval ไม่ย้าย PHASE ไปขั้นถัดไปตอนจบ)
#   FAKE_MODEL=1  ซ้อมโดยไม่มี GPU: ข้อมูลสังเคราะห์ · เทรนบน CPU ภาพเล็ก · server ปลอม · ย่อเวลาได้ด้วย
#                 REH_WARMUP_S / REH_MEASURE_S · FAKE_EPOCHS / FAKE_IMGSZ (ใช้ได้เฉพาะ FAKE_MODEL=1 · ผลจริงใช้ protocol 10 s + 60 s เสมอ)
set -Eeuo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AI="$(dirname "$HERE")"
APP="$(dirname "$AI")"

RUN_HOME="${RUN_HOME:-$HOME/hw-run}"
if [[ -f "$RUN_HOME/session.env" ]]; then
    set -a
    # shellcheck disable=SC1091
    . "$RUN_HOME/session.env"
    set +a
fi

export HW_ROOT="${HW_ROOT:-$HOME/hw}"
export PHASE_FILE="${PHASE_FILE:-$HW_ROOT/PHASE}"
export EVIDENCE_REPO="${EVIDENCE_REPO:-$HOME/evidence}"
export HIDDEN_EVAL="${HIDDEN_EVAL:-$HOME/hidden_eval}"
export CC_WORK="${CC_WORK:-$HOME/cc-work}"
export STUDENT_TAG="${STUDENT_TAG:-hw-6a-6ne9uh}"
export FAKE_MODEL="${FAKE_MODEL:-0}"
export PYTHON="${PYTHON:-python3}"
export PYTHONUNBUFFERED=1
if [[ -z "${KEY_FILE:-}" ]]; then
    if [[ "$(id -u)" == 0 ]]; then KEY_FILE=/etc/nginx/api_key.conf; else KEY_FILE="$RUN_HOME/api_key.conf"; fi
fi
export KEY_FILE
RESULTS="$HW_ROOT/results"
LIVE="$EVIDENCE_REPO/evidence/live"
HB="$LIVE/heartbeat.jsonl"
LOG_DIR="$RUN_HOME/logs"
STATE="$RUN_HOME/state"
WEIGHTS="$RESULTS/train/weights"
export TRAIN_CONFIG="$RESULTS/train/train-config.json"

EPOCHS="${EPOCHS:-40}"
IMGSZ="${IMGSZ:-960}"
BATCH="${BATCH:-16}"
WORKERS="${WORKERS:-auto}"
TRAIN_BUDGET_MIN="${TRAIN_BUDGET_MIN:-50}"
TRAIN_PHASE_MAX_MIN="${TRAIN_PHASE_MAX_MIN:-55}"
EVAL_MAX_MIN="${EVAL_MAX_MIN:-60}"
HB_WAIT_S="${HB_WAIT_S:-90}"
MIN_FREE_GB="${MIN_FREE_GB:-20}"
FORCE="${FORCE:-0}"
NO_PHASE_ADVANCE="${NO_PHASE_ADVANCE:-0}"

PHASES=(setup train eval serve load failover teardown)
SL=("$PYTHON" "$HERE/sessionlib.py")

mkdir -p "$LOG_DIR" "$STATE"

ts() { date -u +%Y-%m-%dT%H:%M:%SZ; }
log() { printf '[session %s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
warn() { log "WARN: $*"; }
die() { log "ERROR: $*"; return 1; }
is_fake() { [[ "$FAKE_MODEL" == 1 ]]; }

phase_idx() {
    local i
    for i in "${!PHASES[@]}"; do [[ "${PHASES[$i]}" == "$1" ]] && { echo "$i"; return; }; done
    echo -1
}
cur_phase() { tr -d ' \n\r' <"$PHASE_FILE" 2>/dev/null || true; }

write_phase() { # atomic · บันทึกเวลาเปลี่ยนใน state/phases.log
    mkdir -p "$(dirname "$PHASE_FILE")"
    printf '%s\n' "$1" >"$PHASE_FILE.tmp"
    mv -f "$PHASE_FILE.tmp" "$PHASE_FILE"
    printf '%s %s %s\n' "$(ts)" "$(date +%s)" "$1" >>"$STATE/phases.log"
    log "PHASE = $1"
}

enter_phase() { # ไม่ถอย phase ย้อนหลัง (ช่วงเวลาใน heartbeat จะเพี้ยน) เว้นแต่ FORCE=1
    local want="$1" cur ci wi
    cur="$(cur_phase)"
    ci="$(phase_idx "${cur:-setup}")"
    wi="$(phase_idx "$want")"
    if ((ci > wi)) && [[ "$FORCE" != 1 ]]; then
        die "PHASE ปัจจุบัน = $cur อยู่หลัง $want แล้ว · ถ้าตั้งใจทำขั้นนี้ซ้ำจริงให้ใช้ FORCE=1 (ช่วงเวลาใน heartbeat จะซ้อน)"
        return 1
    fi
    [[ "$cur" == "$want" ]] && log "PHASE = $want (คงเดิม)" || write_phase "$want"
}

advance_phase() { # ปิดช่วงงานที่เพิ่งจบ (train/eval ไม่ให้ช่วงยืดเกินกำหนด)
    if [[ "$NO_PHASE_ADVANCE" == 1 ]]; then
        warn "NO_PHASE_ADVANCE=1 · PHASE ยังเป็น $(cur_phase) · ช่วงนี้นับเวลาต่อจนกว่าจะเขียน phase ใหม่"
        return 0
    fi
    write_phase "$1"
}

wait_hb() { # PHASE AFTER_EPOCH [TIMEOUT] -> รอ heartbeat ที่มี phase นี้และเวลา ≥ AFTER (เตือนเมื่อหมดเวลา ไม่ล้ม)
    local p="$1" after="$2" to="${3:-$HB_WAIT_S}"
    if "${SL[@]}" hb-wait --hb "$HB" --phase "$p" --after "$after" --timeout "$to"; then
        return 0
    fi
    warn "ไม่เห็น heartbeat phase=$p ที่เวลา ≥ $(date -u -d "@$after" +%H:%M:%S) ภายใน ${to}s · ตรวจ recorder (~/recorder.log)"
    return 0
}

ensure_agent() { # dashboard agent (ช่อง 2–4 ของ Live Training Dashboard) · อ่านอย่างเดียว · 127.0.0.1:8765
    if curl -s -m 2 -o /dev/null http://127.0.0.1:8765/api/state 2>/dev/null; then return 0; fi
    log "เปิด dashboard agent 127.0.0.1:8765 (ล็อก $LOG_DIR/dash-agent.log)"
    setsid nohup "$PYTHON" "$APP/dashboard/agent.py" --hw-root "$HW_ROOT" --evidence "$EVIDENCE_REPO" \
        --manifest "$HIDDEN_EVAL/manifest.csv" >>"$LOG_DIR/dash-agent.log" 2>&1 </dev/null &
    sleep 1
}

need_nonce() {
    [[ "${NONCE:-}" =~ ^[a-z0-9]{12}$ ]] || { die "ต้องตั้ง NONCE (12 ตัว a-z0-9) ใน env หรือ $RUN_HOME/session.env"; return 1; }
    [[ "${STUDENT_TAG##*-}" == "${NONCE:0:6}" ]] || { die "NONCE 6 ตัวแรกไม่ตรงกับ STUDENT_TAG=$STUDENT_TAG"; return 1; }
    export NONCE
}

need_key() {
    if [[ -z "${AI_API_KEY:-}" && ! -f "$KEY_FILE" ]]; then
        die "ต้องมี AI_API_KEY (env หรือ $RUN_HOME/session.env) ก่อนเปิด NGINX"
        return 1
    fi
}

cluster() { MODEL_PATH="${MODEL_PATH:-$WEIGHTS/best.pt}" bash "$AI/serve/cluster.sh" "$@"; }

cluster_c3() { # MODEL -> เปิด/คงแบบที่ 3 ด้วย weights นี้ · server เดิมที่ conf/imgsz ไม่ตรง train-config ถูกปิดก่อน
    local model="$1"
    if ! "${SL[@]}" cluster-conf --train-config "$TRAIN_CONFIG" --model "$model"; then
        log "server ที่เปิดอยู่ใช้ค่าไม่ตรง train-config/weights · ปิดก่อนเปิดใหม่"
        cluster down || true
    fi
    MODEL_PATH="$model" cluster up-c3
}

now() { date +%s; }
remaining_s() { echo $(($1 - $(now))); }

# ======================================================================== steps

step_install() {
    if [[ -f "$STATE/install.done" && "$FORCE" != 1 ]] && "${SL[@]}" install-ok; then
        log "install: เสร็จแล้ว ($(cat "$STATE/install.done")) → ข้าม"
        return 0
    fi
    enter_phase setup
    local missing=() b
    for b in nginx ffmpeg git curl flock setsid timeout; do command -v "$b" >/dev/null 2>&1 || missing+=("$b"); done
    if ! is_fake && ! ldconfig -p 2>/dev/null | grep -q 'libGL.so.1'; then missing+=(libgl1); fi
    if ((${#missing[@]})); then
        command -v apt-get >/dev/null 2>&1 || { die "ขาด ${missing[*]} และไม่มี apt-get"; return 1; }
        log "apt-get install (ขาด: ${missing[*]})"
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq
        apt-get install -y -qq --no-install-recommends nginx ffmpeg git curl util-linux procps tmux \
            libgl1 libglib2.0-0 ca-certificates >/dev/null
    fi
    local cons="$STATE/constraints.txt"
    if is_fake; then
        log "FAKE_MODEL=1: ติดตั้งเฉพาะ FastAPI/uvicorn ของ server ปลอม (ไม่แตะ torch)"
        "$PYTHON" -m pip install -q --root-user-action=ignore -r "$AI/serve/requirements-fake.txt"
    else
        # คง torch/torchvision ของ image pytorch/pytorch (CUDA 12.x) ไว้ · ห้าม pip ดึง torch รุ่นอื่นมาทับ
        # อ่านรุ่นด้วย importlib.metadata (pip freeze ของ conda อาจพิมพ์ "torch @ file://…" ซึ่ง grep '==' ไม่เจอ)
        "$PYTHON" -c 'import importlib.metadata as m
for p in ("torch", "torchvision", "torchaudio"):
    try: print(f"{p}=={m.version(p)}")
    except m.PackageNotFoundError: pass' >"$cons"
        grep -q '^torch==' "$cons" || { die "ไม่พบ torch ใน image (ต้องใช้ image pytorch/pytorch CUDA 12.x)"; return 1; }
        log "pin จาก image: $(tr '\n' ' ' <"$cons")"
        "$PYTHON" -m pip install -q --root-user-action=ignore -r "$HERE/requirements-gpu.txt" -c "$cons"
        "$PYTHON" -c "import torch,sys; ok=torch.cuda.is_available(); print('torch', torch.__version__, 'cuda', torch.version.cuda, 'available', ok, 'gpus', torch.cuda.device_count()); sys.exit(0 if ok else 1)" ||
            { die "torch.cuda.is_available() = False หลังติดตั้ง"; return 1; }
    fi
    mkdir -p "$CC_WORK"
    if "$PYTHON" -c "import ultralytics" 2>/dev/null; then
        log "โหลด yolo11s.pt (โมเดลตั้งต้น) · yolo11n.pt (AMP check) · Arial.ttf ล่วงหน้าไว้ที่ $CC_WORK"
        (cd "$CC_WORK" && "$PYTHON" "$HERE/sessionlib.py" fetch-models --dir "$CC_WORK")
    elif is_fake; then
        warn "FAKE_MODEL=1 และไม่มี ultralytics → ขั้น train จะใช้ไม่ได้"
    else
        die "import ultralytics ไม่ได้"
        return 1
    fi
    "${SL[@]}" install-ok --verbose
    printf '%s %s\n' "$(ts)" "$("$PYTHON" -c 'import importlib.metadata as m;print(" ".join(f"{p}=={m.version(p)}" for p in ("ultralytics","fastapi","uvicorn") if __import__("importlib.util").util.find_spec(p.replace("-","_"))))' 2>/dev/null)" >"$STATE/install.done"
    log "install: เสร็จ · $(cat "$STATE/install.done")"
}

step_preflight() {
    local cur
    cur="$(cur_phase)"
    if [[ -z "$cur" || "$cur" == setup ]]; then enter_phase setup; else log "preflight: PHASE = $cur (ไม่เปลี่ยน · ตรวจอย่างเดียว)"; fi
    need_nonce || return 1
    ensure_agent || true
    "$PYTHON" "$HERE/preflight.py" --min-free-gb "$MIN_FREE_GB"
}

step_data() {
    need_nonce || return 1
    if "${SL[@]}" data-done --out "$RESULTS/train" --work "$CC_WORK"; then
        log "data: split.json · DATA-CARD.md · data.yaml · dataset ครบแล้ว → ข้าม"
        return 0
    fi
    enter_phase setup
    local args=(--work "$CC_WORK" --out "$RESULTS/train" --exclude-manifest "$HIDDEN_EVAL/manifest.csv")
    if is_fake; then
        args+=(--smoke)
    else
        [[ -n "${ROBOFLOW_API_KEY:-}" ]] || { die "ต้องตั้ง ROBOFLOW_API_KEY (ใน $RUN_HOME/session.env)"; return 1; }
        [[ -f "$HIDDEN_EVAL/manifest.csv" ]] || { die "ไม่พบ $HIDDEN_EVAL/manifest.csv (ต้องกันภาพชุดลับออกจาก split · K6)"; return 1; }
    fi
    "$PYTHON" "$AI/train/prepare_data.py" "${args[@]}"
    "${SL[@]}" data-done --out "$RESULTS/train" --work "$CC_WORK" --verbose
}

step_train() {
    need_nonce || return 1
    local out="$RESULTS/train"
    if "${SL[@]}" train-done --out "$out"; then
        log "train: train-config (train_seconds) · train-log · val-log · weights/best.pt · baseline.pt ครบแล้ว → ข้าม (ไม่เทรนซ้ำ)"
        return 0
    fi
    "${SL[@]}" data-done --out "$out" --work "$CC_WORK" || { die "ยังไม่มีข้อมูล · รัน data ก่อน"; return 1; }
    if [[ -s "$out/train-log.csv" && "$FORCE" != 1 ]]; then
        die "มี train-log.csv ค้างจากรอบที่ไม่จบ · การเทรนใหม่จะเขียนทับและนับเวลาในช่วง train ต่อจากเดิม ($(cat "$STATE/train.t0" 2>/dev/null || echo ?)) · ยืนยันด้วย FORCE=1"
        return 1
    fi
    ensure_agent || true
    enter_phase train
    [[ -f "$STATE/train.t0" ]] || now >"$STATE/train.t0"
    local t0 hard rem budget dev workers rc=0
    t0="$(cat "$STATE/train.t0")"
    hard=$((t0 + TRAIN_PHASE_MAX_MIN * 60)) # ช่วง train ทั้งช่วง (รวมรอ heartbeat ต้นและท้าย) ไม่เกินเวลานี้
    wait_hb train "$t0"
    rem=$(($(remaining_s "$hard") - 150)) # เผื่อ 150 s: รอ heartbeat ท้ายช่วง + เขียนไฟล์
    budget="$("$PYTHON" -c "print(round(min(float('$TRAIN_BUDGET_MIN'), $rem/60), 1))")"
    if "$PYTHON" -c "import sys; sys.exit(0 if $rem/60 >= 12 else 1)"; then :; else
        die "เหลือเวลาในช่วง train เพียง $((rem / 60)) นาที (< 12) · ไม่เริ่มเทรน"
        return 1
    fi
    workers="$WORKERS"
    [[ "$workers" == auto ]] && workers=$(($(nproc) > 8 ? 8 : $(nproc)))
    local args=(--work "$CC_WORK" --out "$out" --data "$CC_WORK/dataset/data.yaml" --time-budget-min "$budget")
    if is_fake; then
        args+=(--device cpu --epochs "${FAKE_EPOCHS:-10}" --imgsz "${FAKE_IMGSZ:-192}" --batch 8 --workers 2 --cache none)
    else
        args+=(--device 0 --epochs "$EPOCHS" --imgsz "$IMGSZ" --batch "$BATCH" --workers "$workers" --cache ram)
    fi
    log "train.py ${args[*]} · งบเวลา train.py ${budget} นาที · เส้นตายช่วง train $(date -u -d "@$hard" +%H:%M:%S)Z"
    timeout --signal=INT --kill-after=30 "$((rem + 60))" "$PYTHON" "$AI/train/train.py" "${args[@]}" || rc=$?
    if ((rc != 0)); then
        die "train.py ล้ม (exit $rc) · PHASE ยังเป็น train (ใช้เวลาไป $((($(now) - t0) / 60)) นาที จาก $TRAIN_PHASE_MAX_MIN)"
        return 1
    fi
    "${SL[@]}" train-done --out "$out" --verbose || { die "ไฟล์ผลของ train ไม่ครบ"; return 1; }
    # ปิดช่วง train: รอ heartbeat ที่บันทึก phase=train หลังบรรทัดสุดท้ายของ train-log.csv (K5) แล้วย้าย PHASE
    local last
    last="$("${SL[@]}" last-ts --file "$out/train-log.csv")"
    wait_hb train "$last" "$(($(remaining_s "$hard") > 20 ? $(remaining_s "$hard") - 10 : 10))"
    log "train: ช่วง train ใช้ $((($(now) - t0) / 60)) นาที $((($(now) - t0) % 60)) วินาที"
    advance_phase eval
}

step_eval() {
    need_nonce || return 1
    need_key || return 1
    local tr="$RESULTS/train" q="$RESULTS/quality" man="$HIDDEN_EVAL/manifest.csv"
    if "${SL[@]}" eval-done --results "$RESULTS" --manifest "$man"; then
        log "eval: val_predictions · baseline_predictions · predictions ครบแล้ว → ข้าม"
        "${SL[@]}" eval-report --results "$RESULTS" || true
        return 0
    fi
    "${SL[@]}" train-done --out "$tr" || { die "ยังเทรนไม่เสร็จ"; return 1; }
    ensure_agent || true
    enter_phase eval
    [[ -f "$STATE/eval.t0" ]] || now >"$STATE/eval.t0"
    local t0 deadline dev rc=0 m f w flags
    t0="$(cat "$STATE/eval.t0")"
    deadline=$((t0 + EVAL_MAX_MIN * 60 - 120))
    wait_hb eval "$t0" 30
    dev=0
    is_fake && dev=cpu
    # 1) validation: เลือก checkpoint + conf_threshold ด้วย status_agreement · val_predictions.jsonl
    if "${SL[@]}" val-done --out "$tr"; then
        log "eval: validation ครบแล้ว → ข้าม eval_val.py"
    else
        if [[ -s "$tr/val_predictions.jsonl" && "$FORCE" != 1 ]]; then
            die "val_predictions.jsonl ค้างครึ่งทาง · ยืนยันการรัน eval_val.py ใหม่ด้วย FORCE=1"
            return 1
        fi
        log "eval_val.py (device $dev) · เหลือเวลา $(($(remaining_s "$deadline") / 60)) นาที"
        timeout --signal=INT --kill-after=20 "$(remaining_s "$deadline")" \
            "$PYTHON" "$AI/train/eval_val.py" --work "$CC_WORK" --out "$tr" --device "$dev" || rc=$?
        ((rc == 0)) || { die "eval_val.py ล้ม (exit $rc)"; return 1; }
        "${SL[@]}" val-done --out "$tr" --verbose || { die "val_predictions.jsonl ไม่ครบ"; return 1; }
    fi
    # 2) ชุดลับ: baseline แล้ว trained · ผ่าน NGINX แบบที่ 3 · conf_threshold/imgsz เดียวกัน (server อ่านจาก train-config.json)
    for m in baseline trained; do
        if [[ "$m" == baseline ]]; then f="$q/baseline_predictions.jsonl" w="$WEIGHTS/baseline.pt"; else f="$q/predictions.jsonl" w="$WEIGHTS/best.pt"; fi
        if "${SL[@]}" pred-done --file "$f" --manifest "$man"; then
            log "eval: $(basename "$f") ครบแล้ว → ข้าม"
            continue
        fi
        flags=()
        if [[ -s "$f" ]]; then
            if [[ "$FORCE" != 1 ]]; then
                die "$(basename "$f") ค้างครึ่งทาง (รอบเดิมไม่จบ) · ส่งใหม่ทั้งรอบได้เมื่อรอบเดิมใช้ไม่ได้ทั้งรอบเท่านั้น · ยืนยันด้วย FORCE=1 (สำเนาเดิมเก็บใน $RUN_HOME/backup)"
                return 1
            fi
            mkdir -p "$RUN_HOME/backup"
            cp -p "$f" "$RUN_HOME/backup/$(basename "$f").$(date -u +%Y%m%dT%H%M%SZ)"
            flags=(--overwrite)
        fi
        ((($(remaining_s "$deadline")) > 60)) || { die "เกินงบเวลาช่วง eval ($EVAL_MAX_MIN นาที)"; return 1; }
        cluster_c3 "$w" || { die "เปิดแบบที่ 3 ด้วย $(basename "$w") ไม่ได้"; return 1; }
        rc=0
        timeout --signal=INT --kill-after=20 "$(remaining_s "$deadline")" \
            "$PYTHON" "$AI/eval/eval_hidden.py" --model "$m" "${flags[@]}" || rc=$?
        ((rc == 0)) || { die "eval_hidden.py --model $m ล้ม (exit $rc)"; return 1; }
    done
    "${SL[@]}" eval-done --results "$RESULTS" --manifest "$man" --verbose || { die "ไฟล์ผลช่วง eval ไม่ครบ"; return 1; }
    "${SL[@]}" eval-report --results "$RESULTS" || true
    wait_hb eval "$(now)" 30
    log "eval: ช่วง eval ใช้ $((($(now) - t0) / 60)) นาที $((($(now) - t0) % 60)) วินาที"
    advance_phase serve
}

step_serve() {
    need_nonce || return 1
    need_key || return 1
    local man="$HIDDEN_EVAL/manifest.csv"
    if ! "${SL[@]}" eval-done --results "$RESULTS" --manifest "$man" && [[ "$FORCE" != 1 ]]; then
        die "ช่วง eval ยังไม่ครบ (รัน eval ก่อน หรือ FORCE=1)"
        return 1
    fi
    enter_phase serve
    cluster_c3 "$WEIGHTS/best.pt"
    cluster status
    "${SL[@]}" c1-pack --hidden "$HIDDEN_EVAL" --dest "$RUN_HOME/c1"
    log "serve: แบบที่ 3 พร้อมที่ 127.0.0.1:8080 · ขั้น C1 ทำจากเครื่องเรา (local.md ข้อ 6) · ไฟล์ 10 รายการแรกของ ORDER: $RUN_HOME/c1"
}

step_load() {
    need_nonce || return 1
    need_key || return 1
    local sv="$RESULTS/serving" rc=0 extra=()
    if "${SL[@]}" load-done --serving "$sv"; then
        log "load: c1 · c2 · c3 ครบตามกติกาหยุดแล้ว → ข้าม"
        "$PYTHON" "$AI/loadgen/summarize.py" --dir "$sv" --check
        return
    fi
    "${SL[@]}" eval-done --results "$RESULTS" --manifest "$HIDDEN_EVAL/manifest.csv" || [[ "$FORCE" == 1 ]] ||
        { die "ช่วง eval ยังไม่ครบ"; return 1; }
    enter_phase load
    wait_hb load "$(now)" 30
    if is_fake && [[ -n "${REH_WARMUP_S:-}${REH_MEASURE_S:-}" ]]; then
        extra=(--warmup-s "${REH_WARMUP_S:-10}" --measure-s "${REH_MEASURE_S:-60}")
        warn "FAKE_MODEL=1: ย่อเวลาต่อขั้นเป็น ${extra[*]} (ซ้อมเท่านั้น)"
    fi
    export MODEL_PATH="$WEIGHTS/best.pt"
    "${SL[@]}" cluster-conf --train-config "$TRAIN_CONFIG" --model "$MODEL_PATH" || cluster down || true
    "$PYTHON" "$AI/loadgen/loadgen.py" --config all --up --resume "${extra[@]}" || rc=$?
    ((rc == 0)) || { die "loadgen.py ล้ม (exit $rc) · รันขั้น load ซ้ำเพื่อทำต่อจากขั้นที่ค้าง (--resume)"; return 1; }
    "${SL[@]}" load-done --serving "$sv" --verbose || { die "ยังไม่ครบกติกาหยุดทั้ง 3 แบบ"; return 1; }
    "$PYTHON" "$AI/loadgen/summarize.py" --dir "$sv" --check || { die "summarize.py --check ไม่ผ่าน"; return 1; }
    wait_hb load "$(now)" 30
}

step_failover() {
    need_nonce || return 1
    need_key || return 1
    local sv="$RESULTS/serving" rc=0
    if "${SL[@]}" failover-done --serving "$sv"; then
        log "failover: มีผลแล้ว → ข้าม (ไม่ยิงซ้ำ · hw_checker ใช้รอบแรก)"
    else
        "${SL[@]}" load-done --serving "$sv" || [[ "$FORCE" == 1 ]] || { die "ช่วง load ยังไม่ครบ"; return 1; }
        enter_phase failover
        wait_hb failover "$(now)" 30
        export MODEL_PATH="$WEIGHTS/best.pt"
        "$PYTHON" "$AI/loadgen/failover.py" --up || rc=$?
        ((rc <= 1)) || { die "failover.py ล้ม (exit $rc)"; return 1; }
        wait_hb failover "$(now)" 30
    fi
    "$PYTHON" "$AI/loadgen/summarize.py" --dir "$sv" --check || { die "summarize.py --check ไม่ผ่าน"; return 1; }
    "$PYTHON" "$HERE/check_evidence.py" --results "$RESULTS" --evidence "$EVIDENCE_REPO" --only K10,K11 || true
    if ! "${SL[@]}" failover-pass --serving "$sv"; then
        warn "failover รันครบแต่ไม่ผ่าน (error ช่วง [40,90) > 0) · ผลถูกเก็บตามจริง ห้ามยิงซ้ำเพื่อแก้ตัวเลข"
        return 3
    fi
}

step_pack() {
    need_nonce || return 1
    local cur rc=0
    cur="$(cur_phase)"
    if [[ "$cur" == teardown ]]; then
        log "pack: PHASE = teardown แล้ว → ตรวจซ้ำอย่างเดียว"
    else
        "${SL[@]}" failover-done --serving "$RESULTS/serving" || [[ "$FORCE" == 1 ]] || { die "ยังไม่มีผล failover"; return 1; }
        enter_phase failover # งาน pack อยู่ในช่วงสุดท้ายก่อน teardown
    fi
    "${SL[@]}" timelapse --live "$LIVE" || rc=$?
    ((rc == 0)) || { die "สร้าง train.mp4 / eval.mp4 ไม่สำเร็จ"; return 1; }
    "$PYTHON" "$AI/loadgen/summarize.py" --dir "$RESULTS/serving" --check >/dev/null || { die "summarize.py --check ไม่ผ่าน"; return 1; }
    "${SL[@]}" results-complete --results "$RESULTS" --verbose || { die "ไฟล์ผลไม่ครบ"; return 1; }
    "${SL[@]}" weights-in-hb --results "$RESULTS" --hb "$HB" --wait "${PACK_HB_WAIT_S:-240}" ||
        { die "sha256 ของ weights ยังไม่อยู่ใน heartbeat · ห้ามเข้า teardown (K5)"; return 1; }
    local td
    if [[ "$cur" != teardown ]]; then
        td="$(now)"
        write_phase teardown
        echo "$td" >"$STATE/teardown.t0"
        wait_hb teardown "$td" 120
    fi
    td="$(cat "$STATE/teardown.t0" 2>/dev/null || now)"
    # recorder.py push ทันทีเมื่อเข้า teardown · ผลปรากฏในบรรทัดถัดไป (ทุก 5 s): last_push="ok" · last_push_ok_utc ≥ เวลาเข้า teardown
    "${SL[@]}" push-wait --hb "$HB" --after "$td" --timeout "${PACK_PUSH_WAIT_S:-180}" ||
        warn "ยังไม่เห็น push สำเร็จหลังเข้า teardown · ตรวจ ~/recorder.log (push: …) ก่อนปิด recorder"
    log "pack: เสร็จ · ต่อด้วย local.md ข้อ 9 (vast_instance_end.json → ปิด recorder ด้วย kill (SIGTERM) รอ final_push=ok → ดึงผลกลับ → ลบเครื่อง)"
}

step_status() {
    log "PHASE = $(cur_phase) · NONCE ${NONCE:+ตั้งแล้ว} · tag $STUDENT_TAG · FAKE_MODEL=$FAKE_MODEL"
    "${SL[@]}" status --results "$RESULTS" --work "$CC_WORK" --manifest "$HIDDEN_EVAL/manifest.csv" --hb "$HB" || true
    tail -n 12 "$STATE/phases.log" 2>/dev/null || true
}

# ======================================================================== main

run_one() { # STEP -> exit code ของขั้น (errexit ทำงานภายใน subshell)
    local s="$1" rc t0
    t0="$(now)"
    log "===== เริ่ม $s · PHASE=$(cur_phase) · FAKE_MODEL=$FAKE_MODEL"
    set +e
    (
        set -Eeuo pipefail
        "step_$s"
    )
    rc=$?
    set -e
    log "===== จบ $s · exit $rc · $(($(now) - t0)) s"
    printf '%s step=%s exit=%s secs=%s phase=%s log=%s\n' "$(ts)" "$s" "$rc" "$(($(now) - t0))" "$(cur_phase)" "$LOG_FILE" >>"$LOG_DIR/session.log"
    return "$rc"
}

main() {
    local step="${1:-}" rc=0 s
    case "$step" in
    install | preflight | data | train | eval | serve | load | failover | pack | all-until-serve | status) ;;
    -h | --help | help | "")
        sed -n '2,33p' "$0" | sed 's/^# \{0,1\}//'
        [[ -n "$step" ]] && return 0 || return 2
        ;;
    *) echo "ไม่รู้จักขั้น '$step'" >&2; return 2 ;;
    esac
    LOG_FILE="$LOG_DIR/$step-$(date -u +%Y%m%dT%H%M%SZ).log"
    ln -sfn "$(basename "$LOG_FILE")" "$LOG_DIR/$step.log"
    exec > >(tee -a "$LOG_FILE") 2>&1
    if [[ "$step" == status ]]; then
        step_status
        return 0
    fi
    if ! acquire_lock "$step"; then
        log "มีขั้นอื่นรันอยู่: $(cat "$STATE/running" 2>/dev/null) · ดูล็อก: tail -f $LOG_DIR/<step>.log"
        return 75
    fi
    trap release_lock EXIT
    log "ล็อกของรอบนี้: $LOG_FILE"
    if [[ "$step" == all-until-serve ]]; then
        for s in install preflight data train eval serve; do
            run_one "$s" || { rc=$?; log "หยุดที่ขั้น $s (exit $rc) · แก้แล้วรัน all-until-serve ซ้ำได้ (ขั้นที่ครบแล้วจะข้าม)"; break; }
        done
    else
        run_one "$step" || rc=$?
    fi
    return "$rc"
}

# lock = ไฟล์ state/running ที่มี pid ของ session.sh ที่ยังมีชีวิต · flock ใช้เฉพาะช่วงตรวจ/เขียนสั้น ๆ แล้วปิด fd ทันที
# (ถ้าถือ fd ของ flock ไว้ตลอด process ลูกที่ทำงานต่อ เช่น nginx · server · dashboard agent จะสืบทอด fd และถือ lock ค้าง)
acquire_lock() {
    local f="$STATE/running" pid ok=0
    exec 8>"$STATE/lock"
    flock 8
    pid="$(sed -n 's/.* pid=\([0-9]*\) .*/\1/p' "$f" 2>/dev/null || true)"
    if [[ -n "$pid" && "$pid" != "$$" ]] && kill -0 "$pid" 2>/dev/null &&
        tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null | grep -q 'session\.sh'; then
        ok=1
    else
        printf '%s pid=%s since=%s\n' "$1" "$$" "$(ts)" >"$f"
    fi
    flock -u 8
    exec 8>&-
    return "$ok"
}

release_lock() {
    local f="$STATE/running"
    grep -q " pid=$$ " "$f" 2>/dev/null && rm -f "$f"
    return 0
}

main "$@"
