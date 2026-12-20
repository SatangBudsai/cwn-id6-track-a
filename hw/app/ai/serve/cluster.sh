#!/usr/bin/env bash
# CoolerCheck · คุม serving บนเครื่องที่เช่า (1 โหนด × 2 GPU) · แทร็ก A · ป้ายเครื่อง hw-6a-6ne9uh
#
#   ai/serve/cluster.sh up-c1      แบบที่ 1: 1 process บน GPU 0 (8101) · MAX_BATCH=1        · nginx_c1.conf
#   ai/serve/cluster.sh up-c2      แบบที่ 2: 1 process บน GPU 0 (8101) · micro-batching      · nginx_c2.conf
#   ai/serve/cluster.sh up-c3      แบบที่ 3: PROCS process ต่อ GPU (8101.. · 8201..)          · nginx.conf
#   ai/serve/cluster.sh stop-gpu1  หยุด process ทั้งหมดของกลุ่ม GPU 1 (82xx) · พิมพ์ stop_utc (ใช้ใน Failover)
#   ai/serve/cluster.sh start-gpu1 เปิดกลุ่ม GPU 1 กลับ (แบบที่ 3) · พิมพ์ restart_utc
#   ai/serve/cluster.sh down       หยุด NGINX และ server ทั้งหมด
#   ai/serve/cluster.sh status     สถานะ process · NGINX
#   ai/serve/cluster.sh check      nginx -t ทั้ง 3 ไฟล์ (ไม่เปิดอะไร)
#
# คำสั่ง up-* และ start-gpu1 รอจนทุก upstream ตอบ /healthz (โหลดโมเดล + warm-up เสร็จ) แล้ว NGINX
# ตอบ /healthz และคำขอทดสอบผ่าน key ได้ 200 · ไม่มี key ได้ 401 จึงจบ (ไม่ทันใน WAIT_SECS -> exit 1)
#
# ค่าตั้ง (environment หรือไฟล์ ai/serve/serve.env ที่ไม่ commit):
#   AI_API_KEY      ใช้สร้าง KEY_FILE ครั้งแรก (ตัวอักษร A-Z a-z 0-9 . _ ~ + / = - เท่านั้น) · ไม่พิมพ์ออกจอ
#   KEY_FILE        /etc/nginx/api_key.conf (include ใน nginx*.conf · chmod 600 · ไม่ commit)
#   HW_ROOT         /root/hw        SERVING_DIR  $HW_ROOT/results/serving (nginx_access.log · nginx_error.log · สำเนา conf)
#   RUN_DIR         /tmp/hw-serve   (pid · ล็อกของ server · conf ที่ render แล้ว)
#   PROCS=4 (1–4 process ต่อ GPU · เท่ากันทั้ง 2 ใบ)   MAX_BATCH=32   BATCH_WAIT_MS=5
#   MODEL_PATH ($HW_ROOT/results/train/weights/best.pt · ที่ train.py/eval_val.py เขียน)  TRAIN_CONFIG (train-config.json)  FAKE_MODEL=1 (ทดสอบโดยไม่มี GPU)
#   PYTHON=python3  NGINX_BIN=nginx  NGINX_PORT=8080  WAIT_SECS=300  STOP_GRACE=5
#
# process ของกลุ่ม GPU 0 ได้ CUDA_VISIBLE_DEVICES=0 · กลุ่ม GPU 1 ได้ CUDA_VISIBLE_DEVICES=1
set -Eeuo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="${ENV_FILE:-$HERE/serve.env}"
if [[ -f "$ENV_FILE" ]]; then
    set -a
    # shellcheck disable=SC1090
    . "$ENV_FILE"
    set +a
fi

HW_ROOT="${HW_ROOT:-/root/hw}"
SERVING_DIR="${SERVING_DIR:-$HW_ROOT/results/serving}"
RUN_DIR="${RUN_DIR:-/tmp/hw-serve}"
KEY_FILE="${KEY_FILE:-/etc/nginx/api_key.conf}"
PROCS="${PROCS:-4}"
MAX_BATCH="${MAX_BATCH:-32}"
BATCH_WAIT_MS="${BATCH_WAIT_MS:-5}"
PYTHON="${PYTHON:-python3}"
NGINX_BIN="${NGINX_BIN:-nginx}"
NGINX_PORT="${NGINX_PORT:-8080}"
WAIT_SECS="${WAIT_SECS:-300}"
STOP_GRACE="${STOP_GRACE:-5}"
FAKE_MODEL="${FAKE_MODEL:-0}"
export MODEL_PATH="${MODEL_PATH:-$HW_ROOT/results/train/weights/best.pt}"
export FAKE_MODEL BATCH_WAIT_MS

ACTIVE_CONF="$RUN_DIR/nginx.active.conf"
NGINX_PID="$RUN_DIR/nginx.pid"
# PNG 1×1 สำหรับคำขอทดสอบผ่าน NGINX
PROBE_PNG_B64="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"

log() { printf '[cluster %s] %s\n' "$(date -u +%H:%M:%S)" "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }
now_utc() { date -u +%Y-%m-%dT%H:%M:%S.%3NZ; }

[[ "$PROCS" =~ ^[1-4]$ ]] || die "PROCS ต้องเป็น 1–4 (ได้ '$PROCS')"
[[ "$MAX_BATCH" =~ ^[1-9][0-9]*$ ]] || die "MAX_BATCH ต้องเป็นจำนวนเต็มบวก"
mkdir -p "$RUN_DIR"

gpu0_ports() { local i; for ((i = 1; i <= PROCS; i++)); do echo "810$i"; done; }
gpu1_ports() { local i; for ((i = 1; i <= PROCS; i++)); do echo "820$i"; done; }
all_ports() { echo 8101 8102 8103 8104 8201 8202 8203 8204; }
gpu_of() { [[ "$1" == 81* ]] && echo 0 || echo 1; }

# ---------------------------------------------------------------- HTTP (curl หรือ python)

# http_code METHOD URL [AUTH_HEADER] [BODY_FILE] -> พิมพ์รหัส HTTP (000 เมื่อเชื่อมต่อไม่ได้)
http_code() {
    local method="$1" url="$2" auth="${3:-}" body="${4:-}"
    if command -v curl >/dev/null 2>&1; then
        local args=(-s -o /dev/null -w '%{http_code}' --max-time 10 -X "$method")
        [[ -n "$auth" ]] && args+=(-H "Authorization: $auth")
        [[ -n "$body" ]] && args+=(-H 'Content-Type: image/png' -H 'X-Item-Name: cluster-probe.png' --data-binary "@$body")
        curl "${args[@]}" "$url" 2>/dev/null || true
    else
        "$PYTHON" - "$method" "$url" "$auth" "$body" <<'PY' 2>/dev/null || echo 000
import sys, urllib.request, urllib.error
m, url, auth, body = sys.argv[1:5]
data = open(body, "rb").read() if body else None
req = urllib.request.Request(url, data=data, method=m)
if auth: req.add_header("Authorization", auth)
if body: req.add_header("Content-Type", "image/png"); req.add_header("X-Item-Name", "cluster-probe.png")
try:
    print(urllib.request.urlopen(req, timeout=10).status)
except urllib.error.HTTPError as e:
    print(e.code)
except Exception:
    print("000")
PY
    fi
}

# ---------------------------------------------------------------- API key

key_value() { # อ่าน key จาก KEY_FILE (ใช้ส่งคำขอทดสอบ · ไม่พิมพ์ออกจอ)
    sed -n 's/.*"Bearer \([^"]*\)".*/\1/p' "$KEY_FILE" | head -n1
}

ensure_key() {
    if [[ -f "$KEY_FILE" ]]; then
        grep -q 'set \$key_ok' "$KEY_FILE" || die "$KEY_FILE ไม่มี 'set \$key_ok' (ดู api_key.conf.example)"
        return
    fi
    [[ -n "${AI_API_KEY:-}" ]] || die "ยังไม่มี $KEY_FILE · ตั้ง AI_API_KEY (export หรือใน $ENV_FILE) แล้วรันใหม่"
    [[ "$AI_API_KEY" =~ ^[A-Za-z0-9._~+/=-]{16,}$ ]] || die "AI_API_KEY ต้องยาว ≥ 16 ตัว และมีเฉพาะ A-Z a-z 0-9 . _ ~ + / = -"
    mkdir -p "$(dirname "$KEY_FILE")"
    (
        umask 077
        printf '# สร้างโดย cluster.sh · ห้าม commit\nset $key_ok 0;\nif ($http_authorization = "Bearer %s") { set $key_ok 1; }\n' \
            "$AI_API_KEY" >"$KEY_FILE"
    )
    log "สร้าง $KEY_FILE แล้ว (chmod 600)"
}

# ---------------------------------------------------------------- NGINX conf

# render SRC DST -> แทน path ล็อก · path key · pid · พอร์ตฟัง และตัด upstream ที่เกิน PROCS
render_conf() {
    local src="$1" dst="$2" drop="" i
    for ((i = PROCS + 1; i <= 4; i++)); do drop+="810$i|820$i|"; done
    drop="${drop%|}"
    sed -e "s#/root/hw/results/serving#${SERVING_DIR}#g" \
        -e "s#/etc/nginx/api_key.conf#${KEY_FILE}#g" \
        -e "s#^pid .*#pid ${NGINX_PID};#" \
        -e "s#listen 8080;#listen ${NGINX_PORT};#" \
        "$src" | { if [[ -n "$drop" ]]; then grep -Ev "server 127\.0\.0\.1:(${drop}) "; else cat; fi; } >"$dst.tmp"
    mv "$dst.tmp" "$dst"
}

nginx_running() { [[ -f "$NGINX_PID" ]] && kill -0 "$(cat "$NGINX_PID")" 2>/dev/null; }

nginx_apply() { # $1 = ชื่อไฟล์ conf ใน ai/serve
    local name="$1"
    command -v "$NGINX_BIN" >/dev/null 2>&1 || die "ไม่พบ $NGINX_BIN (apt install -y nginx)"
    mkdir -p "$SERVING_DIR"
    render_conf "$HERE/$name" "$RUN_DIR/$name"
    "$NGINX_BIN" -t -q -c "$RUN_DIR/$name" || die "nginx -t ไม่ผ่าน: $RUN_DIR/$name"
    cp "$RUN_DIR/$name" "$ACTIVE_CONF"
    cp "$RUN_DIR/$name" "$SERVING_DIR/$name" # สำเนาที่ commit ได้ (key อยู่ใน include)
    if nginx_running; then
        log "reload NGINX -> $name"
        "$NGINX_BIN" -c "$ACTIVE_CONF" -s reload
        sleep 1
    else
        log "เปิด NGINX ($name) พอร์ต $NGINX_PORT"
        "$NGINX_BIN" -c "$ACTIVE_CONF"
    fi
}

nginx_stop() {
    if nginx_running; then
        log "หยุด NGINX"
        "$NGINX_BIN" -c "$ACTIVE_CONF" -s quit || kill "$(cat "$NGINX_PID")" 2>/dev/null || true
        local t=0
        while nginx_running && ((t < 100)); do sleep 0.1; t=$((t + 1)); done
        nginx_running && kill -9 "$(cat "$NGINX_PID")" 2>/dev/null || true
    fi
    rm -f "$NGINX_PID"
}

wait_nginx() {
    local deadline=$((SECONDS + WAIT_SECS)) base="http://127.0.0.1:$NGINX_PORT" code probe
    until [[ "$(http_code GET "$base/healthz")" == 200 ]]; do
        ((SECONDS < deadline)) || die "NGINX ไม่ตอบ /healthz ภายใน ${WAIT_SECS}s"
        sleep 0.5
    done
    probe="$RUN_DIR/probe.png"
    "$PYTHON" -c "import base64,sys;open(sys.argv[1],'wb').write(base64.b64decode(sys.argv[2]))" "$probe" "$PROBE_PNG_B64"
    code="$(http_code POST "$base/v1/detect" "" "$probe")"
    [[ "$code" == 401 ]] || die "คำขอไม่มี key ต้องได้ 401 แต่ได้ $code"
    until [[ "$(http_code POST "$base/v1/detect" "Bearer $(key_value)" "$probe")" == 200 ]]; do
        ((SECONDS < deadline)) || die "POST /v1/detect ผ่าน NGINX ไม่ได้ 200 ภายใน ${WAIT_SECS}s"
        sleep 0.5
    done
    log "NGINX พร้อม: /healthz 200 · ไม่มี key 401 · มี key 200"
}

# ---------------------------------------------------------------- server process

pidfile() { echo "$RUN_DIR/server_$1.pid"; }
sigfile() { echo "$RUN_DIR/server_$1.sig"; }
server_running() { local f; f="$(pidfile "$1")"; [[ -f "$f" ]] && kill -0 "$(cat "$f")" 2>/dev/null; }
server_sig() { echo "gpu=$(gpu_of "$1") max_batch=$2 wait_ms=$BATCH_WAIT_MS fake=$FAKE_MODEL model=$MODEL_PATH conf=${CONF_THRESHOLD:-} imgsz=${IMGSZ:-} cfg=${TRAIN_CONFIG:-}"; }

start_server() { # PORT MAX_BATCH
    local port="$1" mb="$2" gpu sig
    gpu="$(gpu_of "$port")"
    sig="$(server_sig "$port" "$mb")"
    if server_running "$port"; then
        if [[ "$(cat "$(sigfile "$port")" 2>/dev/null)" == "$sig" ]]; then
            log "server :$port ทำงานอยู่แล้ว (GPU $gpu · MAX_BATCH=$mb)"
            return
        fi
        stop_servers "$port"
    fi
    [[ "$(http_code GET "http://127.0.0.1:$port/healthz")" == 000 ]] ||
        die "พอร์ต $port มี process อื่นใช้อยู่ (ไม่ใช่ของ cluster.sh)"
    if [[ "$FAKE_MODEL" != 1 && ! -f "$MODEL_PATH" ]]; then die "ไม่พบโมเดล MODEL_PATH=$MODEL_PATH"; fi
    log "เปิด server :$port · CUDA_VISIBLE_DEVICES=$gpu · MAX_BATCH=$mb · รอ ${BATCH_WAIT_MS} ms"
    CUDA_VISIBLE_DEVICES="$gpu" PORT="$port" HOST=127.0.0.1 MAX_BATCH="$mb" \
        INSTANCE_ID="127.0.0.1:$port" PYTHONUNBUFFERED=1 \
        setsid "$PYTHON" "$HERE/server.py" >>"$RUN_DIR/server_$port.log" 2>&1 </dev/null &
    echo $! >"$(pidfile "$port")"
    echo "$sig" >"$(sigfile "$port")"
}

wait_servers() { # PORT...
    local deadline=$((SECONDS + WAIT_SECS)) p pending
    pending=("$@")
    while ((${#pending[@]})); do
        local left=()
        for p in "${pending[@]}"; do
            if ! server_running "$p"; then
                tail -n 30 "$RUN_DIR/server_$p.log" >&2 || true
                die "server :$p ปิดตัวระหว่างโหลด (ล็อก $RUN_DIR/server_$p.log)"
            fi
            [[ "$(http_code GET "http://127.0.0.1:$p/healthz")" == 200 ]] || left+=("$p")
        done
        pending=("${left[@]+"${left[@]}"}")
        ((${#pending[@]})) || break
        ((SECONDS < deadline)) || die "server ยังไม่พร้อมภายใน ${WAIT_SECS}s: ${pending[*]}"
        sleep 1
    done
    log "upstream พร้อม: $*"
}

stop_servers() { # PORT... (TERM แล้ว KILL เมื่อเกิน STOP_GRACE วินาที)
    local p pids=() t
    for p in "$@"; do
        if server_running "$p"; then pids+=("$(cat "$(pidfile "$p")")"); fi
    done
    if ((${#pids[@]})); then
        kill -TERM "${pids[@]}" 2>/dev/null || true
        t=0
        while ((t < STOP_GRACE * 10)); do
            local alive=0 x
            for x in "${pids[@]}"; do if kill -0 "$x" 2>/dev/null; then alive=1; fi; done
            ((alive)) || break
            sleep 0.1
            t=$((t + 1))
        done
        kill -KILL "${pids[@]}" 2>/dev/null || true
    fi
    for p in "$@"; do rm -f "$(pidfile "$p")" "$(sigfile "$p")"; done
}

# ---------------------------------------------------------------- คำสั่ง

up() { # NAME CONF MAX_BATCH PORT...
    local name="$1" conf="$2" mb="$3" p keep=() surplus=()
    shift 3
    keep=("$@")
    ensure_key
    for p in "${keep[@]}"; do start_server "$p" "$mb"; done
    wait_servers "${keep[@]}"
    nginx_apply "$conf"
    for p in $(all_ports); do
        if [[ " ${keep[*]} " != *" $p "* ]] && server_running "$p"; then surplus+=("$p"); fi
    done
    if ((${#surplus[@]})); then
        log "หยุด server ที่ไม่ใช้ในแบบ $name: ${surplus[*]}"
        stop_servers "${surplus[@]}"
    fi
    wait_nginx
    printf '{"config":"%s","nginx":"%s","upstreams":[%s],"max_batch":%s,"batch_wait_ms":%s,"ready_utc":"%s"}\n' \
        "$name" "$conf" "$(printf '"127.0.0.1:%s",' "${keep[@]}" | sed 's/,$//')" "$mb" "$BATCH_WAIT_MS" "$(now_utc)"
}

cmd_stop_gpu1() {
    local ports=() p t_stop
    for p in 8201 8202 8203 8204; do if server_running "$p"; then ports+=("$p"); fi; done
    ((${#ports[@]})) || die "ไม่มี process ของกลุ่ม GPU 1 ทำงานอยู่"
    t_stop="$(now_utc)"
    log "หยุดกลุ่ม GPU 1: ${ports[*]}"
    stop_servers "${ports[@]}"
    local json
    json="$(printf '{"stop_utc":"%s","stopped_upstreams":[%s]}' "$t_stop" \
        "$(printf '"127.0.0.1:%s",' "${ports[@]}" | sed 's/,$//')")"
    echo "$json" >"$RUN_DIR/last_stop.json"
    echo "$json"
}

cmd_start_gpu1() {
    local ports=() t
    mapfile -t ports < <(gpu1_ports)
    ensure_key
    t="$(now_utc)"
    for p in "${ports[@]}"; do start_server "$p" "$MAX_BATCH"; done
    wait_servers "${ports[@]}"
    printf '{"restart_utc":"%s","ready_utc":"%s","upstreams":[%s]}\n' "$t" "$(now_utc)" \
        "$(printf '"127.0.0.1:%s",' "${ports[@]}" | sed 's/,$//')"
}

cmd_down() {
    nginx_stop
    local ports=()
    mapfile -t ports < <(all_ports | tr ' ' '\n')
    stop_servers "${ports[@]}"
    rm -f "$ACTIVE_CONF"
    log "หยุดทั้งหมดแล้ว"
}

cmd_status() {
    local p code
    if nginx_running; then
        echo "nginx  pid $(cat "$NGINX_PID") · :$NGINX_PORT · $(grep -m1 -o 'NGINX แบบที่ [0-9] ([a-z0-9]*)' "$ACTIVE_CONF" 2>/dev/null || echo '?')"
    else
        echo "nginx  stopped"
    fi
    for p in $(all_ports); do
        if server_running "$p"; then
            code="$(http_code GET "http://127.0.0.1:$p/healthz")"
            echo "server :$p pid $(cat "$(pidfile "$p")") healthz=$code · $(cat "$(sigfile "$p")" 2>/dev/null)"
        fi
    done
}

cmd_check() {
    command -v "$NGINX_BIN" >/dev/null 2>&1 || die "ไม่พบ $NGINX_BIN"
    local tmpkey="" f rc=0
    if [[ ! -f "$KEY_FILE" ]]; then # ใช้ key ชั่วคราวเพื่อ nginx -t เท่านั้น
        tmpkey="$RUN_DIR/api_key.check.conf"
        sed 's/<AI_API_KEY>/check-only-placeholder-key/' "$HERE/api_key.conf.example" >"$tmpkey"
        KEY_FILE="$tmpkey"
    fi
    mkdir -p "$SERVING_DIR"
    for f in nginx_c1.conf nginx_c2.conf nginx.conf; do
        render_conf "$HERE/$f" "$RUN_DIR/check_$f"
        if "$NGINX_BIN" -t -q -c "$RUN_DIR/check_$f"; then echo "nginx -t OK  $f"; else echo "nginx -t FAIL $f"; rc=1; fi
    done
    if [[ -n "$tmpkey" ]]; then rm -f "$tmpkey"; fi
    return "$rc"
}

usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; }

main() {
    local cmd="${1:-}"
    case "$cmd" in
    up-c1) up c1 nginx_c1.conf 1 8101 ;;
    up-c2) up c2 nginx_c2.conf "$MAX_BATCH" 8101 ;;
    up-c3) up c3 nginx.conf "$MAX_BATCH" $(gpu0_ports) $(gpu1_ports) ;;
    stop-gpu1) cmd_stop_gpu1 ;;
    start-gpu1) cmd_start_gpu1 ;;
    down) cmd_down ;;
    status) cmd_status ;;
    check) cmd_check ;;
    -h | --help | help) usage ;;
    *) usage >&2; exit 2 ;;
    esac
}

main "$@"
