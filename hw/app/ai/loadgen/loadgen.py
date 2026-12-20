#!/usr/bin/env python3
"""CoolerCheck · loadgen · วัดความจุ Serving 3 แบบ (แทร็ก A · hw-6a-6ne9uh)

protocol ตาม README_hw.md หัวข้อ "การวัด Serving" (ตายตัว):
  - ยิงที่ http://127.0.0.1:8080 (NGINX) เสมอ · POST /v1/detect · body = ไบต์ภาพต้นฉบับ 1920×1080 (ไม่ย่อ)
  - ผู้ใช้จำลองแบบ closed-loop · think time 0 · ผู้ใช้ u ส่งคำขอครั้งที่ j ด้วยภาพ ORDER[(u + j) % len(ORDER)]
    (j เริ่ม 0 ทุกขั้น · ORDER = sorted(ids, key=sha256(f"{NONCE}:{id}")))
  - ขั้น N = 1, 2, 4, 8, 16, 32, 48, 64, 96, 128, 192, 256 · ต่อขั้น warm-up 10 s + วัด 60 s
    (ผู้ใช้หยุดส่งคำขอใหม่ที่ level_start + 70 s แล้วรอคำขอที่ค้างอยู่จบ ก่อนเริ่มขั้นถัดไป)
  - timeout ต่อคำขอ 60 s · error = HTTP ไม่ใช่ 200 · timeout · เชื่อมต่อไม่ได้ · ไม่ส่งซ้ำ
  - กติกาหยุด: รันจากขั้นแรกตามลำดับ หยุดเมื่อไม่ผ่าน SLO (p95 ≤ 1000 ms และ error < 1 %) 2 ขั้นติดกัน หรือครบทุกขั้น
  - ทุกคำขอ (รวม warm-up และ error) เขียนต่อท้าย results/serving/loadgen_raw.jsonl ทันทีที่จบ
    ช่อง: tag config n run user item_id level_start t_start t_first t_end status request_id x_upstream error
    (request_id · x_upstream อ่านจาก header X-Request-Id · X-Upstream ที่ NGINX ส่งกลับ ไม่สร้างเอง)
  - หลังจบแต่ละขั้นเขียน summary.json ใหม่ด้วย summarize.py (นิยามเดียวกับ hw_checker)

ใช้บนเครื่องที่เช่า (phase = load):
  echo load > ~/hw/PHASE
  NONCE=... python3 ai/loadgen/loadgen.py --config all --up          # c1 -> c2 -> c3 (สลับแบบด้วย cluster.sh)
  NONCE=... python3 ai/loadgen/loadgen.py --config c2 --up          # ทีละแบบ
  NONCE=... python3 ai/loadgen/loadgen.py --config c3 --resume      # ต่อจากขั้นที่ค้าง (process ตายกลางทาง)
แล้วทำ Failover ด้วย ai/loadgen/failover.py

ค่าตั้ง: HW_ROOT (/root/hw) · HIDDEN_EVAL (~/hidden_eval) · AI_API_KEY (หรือ ai/serve/serve.env / KEY_FILE)
         STUDENT_TAG (hw-6a-6ne9uh) · NONCE
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import hwlib  # noqa: E402
import summarize as S  # noqa: E402

CLUSTER_SH = hwlib.APP_AI / "serve" / "cluster.sh"
RECORD_KEYS = ("tag", "config", "n", "run", "user", "item_id", "level_start",
               "t_start", "t_first", "t_end", "status", "request_id", "x_upstream", "error")


def log(msg: str) -> None:
    print(f"[loadgen {time.strftime('%H:%M:%S', time.gmtime())}Z] {msg}", file=sys.stderr, flush=True)


class RawWriter:
    """เขียน loadgen_raw.jsonl ต่อท้ายทีละบรรทัด (thread-safe · flush ทุกบรรทัดเพื่อให้ไฟล์โตขณะรัน)"""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.lock = threading.Lock()
        # ถ้าบรรทัดสุดท้ายของไฟล์เดิมไม่จบด้วย \n (process ถูก kill กลางบรรทัด) ให้ขึ้นบรรทัดใหม่ก่อน
        if path.exists() and path.stat().st_size > 0:
            with open(path, "rb") as f:
                f.seek(-1, os.SEEK_END)
                need_nl = f.read(1) != b"\n"
        else:
            need_nl = False
        self.f = open(path, "a", encoding="utf-8")
        if need_nl:
            self.f.write("\n")
            self.f.flush()

    def write(self, rec: dict) -> None:
        line = json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n"
        with self.lock:
            self.f.write(line)
            self.f.flush()

    def close(self) -> None:
        self.f.close()


def make_record(tag, config, n, run, user, item_id, level_start_iso, res: hwlib.Result) -> dict:
    iso = S.utc_iso
    return {
        "tag": tag, "config": config, "n": n, "run": run, "user": user, "item_id": item_id,
        "level_start": level_start_iso,
        "t_start": iso(res.t_start),
        "t_first": iso(res.t_first) if res.t_first is not None else None,
        "t_end": iso(res.t_end) if res.t_end is not None else None,
        "status": res.status, "request_id": res.request_id, "x_upstream": res.x_upstream,
        "error": res.error,
    }


def run_users(*, config: str, n: int, run: int, duration_s: float, order: list[str], items: dict,
              target: hwlib.Target, writer: RawWriter, tag: str, abort: threading.Event,
              at_start=None, progress_every: float = 10.0) -> tuple[str, list[dict]]:
    """เปิดผู้ใช้จำลอง n คน (thread ละคน · keep-alive connection ของตัวเอง) ยิงแบบ closed-loop
    จนครบ duration_s นับจาก level_start · คืน (level_start_iso, records)"""
    records: list[dict] = []
    rec_lock = threading.Lock()
    go = threading.Event()
    box: dict = {}
    L = len(order)

    def user(u: int) -> None:
        go.wait()
        t_stop = box["t0"] + duration_s
        conn = target.connect()
        j = 0
        while not abort.is_set() and time.time() < t_stop:
            item_id = order[(u + j) % L]
            j += 1
            res = hwlib.post_item(conn, target, items[item_id])
            rec = make_record(tag, config, n, run, u, item_id, box["iso"], res)
            writer.write(rec)
            with rec_lock:
                records.append(rec)
            if not res.conn_ok:
                conn = target.connect()
        conn.close()

    threads = [threading.Thread(target=user, args=(u,), name=f"user-{u}", daemon=True) for u in range(n)]
    for t in threads:
        t.start()
    time.sleep(0.2)  # ให้ทุก thread รอที่ go ก่อนเริ่มนับเวลา
    t0 = time.time()
    box["t0"], box["iso"] = t0, S.utc_iso(t0)
    if at_start:
        at_start(t0, box["iso"])
    go.set()
    last = time.time()
    while any(t.is_alive() for t in threads):
        try:
            time.sleep(0.5)
        except KeyboardInterrupt:
            abort.set()  # ผู้ใช้หยุดส่งคำขอใหม่ · รอคำขอที่ค้าง (≤ 60 s) ให้จบและถูกเขียนลงไฟล์
            log("Ctrl-C · หยุดส่งคำขอใหม่ รอคำขอที่ค้างจบ")
            continue
        if time.time() - last >= progress_every:
            last = time.time()
            with rec_lock:
                done = len(records)
                errs = sum(1 for r in records if S.is_error(r))
            log(f"  {config} n={n} t+{last - t0:5.1f}s · ส่งแล้ว {done} · error {errs}")
    return box["iso"], records


def cluster_up(config: str) -> None:
    log(f"cluster.sh up-{config} ...")
    p = subprocess.run(["bash", str(CLUSTER_SH), f"up-{config}"], text=True, capture_output=True)
    sys.stderr.write(p.stderr)
    if p.returncode != 0:
        raise SystemExit(f"cluster.sh up-{config} ล้ม (exit {p.returncode})")
    log(f"cluster พร้อม: {p.stdout.strip()}")


def existing_runs(rows: list[dict]) -> dict[tuple[str, int], int]:
    mx: dict[tuple[str, int], int] = {}
    for r in rows:
        k = (r.get("config"), int(r.get("n", 0)))
        mx[k] = max(mx.get(k, 0), int(r.get("run", 0)))
    return mx


def print_upstream_share(st: dict) -> None:
    ups = st.get("upstreams", {})
    g0 = sum(v for k, v in ups.items() if ":81" in k)
    g1 = sum(v for k, v in ups.items() if ":82" in k)
    tot = g0 + g1
    if tot:
        log(f"  สัดส่วนกลุ่ม GPU: GPU0 {g0 * 100 / tot:.1f}% · GPU1 {g1 * 100 / tot:.1f}% (K8 ต้อง ≥ 20% ต่อกลุ่ม)")


def run_config(config: str, a, order, items, target, writer, tag, abort, out_dir: Path) -> dict:
    rows = S.read_raw(S.raw_path(out_dir))
    have = [r for r in rows if r.get("config") == config]
    levels = list(S.LEVELS_A) if not a.levels else [int(x) for x in a.levels.split(",")]
    runs = existing_runs(rows)
    start_idx = 0
    history: list[dict] = []
    if have and not (a.resume or a.rerun):
        raise SystemExit(f"{config} มีข้อมูลใน loadgen_raw.jsonl แล้ว · ใช้ --resume (ต่อขั้นที่ค้าง) หรือ --rerun "
                         f"(เริ่มใหม่เป็น run ถัดไป · hw_checker ใช้ run 1)")
    if a.resume and have:
        cs = S.config_summary(rows, config, warmup_s=a.warmup_s, measure_s=a.measure_s)
        first = [lv for lv in cs["levels"] if lv["run"] == 1]
        nxt = S.next_level_after(first, tuple(levels))
        if nxt is None:
            log(f"{config}: ครบตามกติกาหยุดแล้ว (ขั้นที่รัน {cs['levels_run']}) · ข้าม")
            return cs
        start_idx = levels.index(nxt)
        history = [lv for lv in first if lv["n"] in levels[:start_idx]]
        g = S.group_levels(rows, config)
        for lv in history:  # ขั้นที่ถูกหยุดกลางคัน: ช่วงยิงไม่ครบ 70 s แต่ hw_checker ยังใช้ run 1 นี้
            recs = g[(lv["n"], 1)]
            span = (max(S.ms(r["t_start"]) for r in recs) - S.ms(recs[0]["level_start"])) / 1000
            if span < a.warmup_s + a.measure_s - 5:
                log(f"WARN: {config} n={lv['n']} run 1 ยิงเพียง {span:.0f} s (ถูกหยุดกลางขั้น) · hw_checker ใช้ run 1 นี้ "
                    f"· ระบุใน SERVING.md")
        log(f"{config}: ต่อจากขั้น n={nxt} (รันแล้ว {[lv['n'] for lv in history]})")
    if a.up:
        cluster_up(config)
    fails = 0
    for lv in history:
        fails = 0 if lv["pass"] else fails + 1
    dur = a.warmup_s + a.measure_s
    for n in levels[start_idx:]:
        if abort.is_set():
            break
        run = runs.get((config, n), 0) + 1
        log(f"{config} ขั้น n={n} run={run} · warm-up {a.warmup_s}s + วัด {a.measure_s}s")
        _, recs = run_users(config=config, n=n, run=run, duration_s=dur, order=order, items=items,
                            target=target, writer=writer, tag=tag, abort=abort)
        if abort.is_set():
            log(f"ถูกหยุดกลางขั้น n={n} · บรรทัดที่เขียนแล้วยังอยู่ในไฟล์ (รันใหม่จะเป็น run ถัดไป)")
            break
        st = S.level_stats(recs, warmup_s=a.warmup_s, measure_s=a.measure_s)
        log(f"{config} n={n}: นับ {st['requests']} คำขอ · error {st['errors']} ({st['error_rate_pct']}%) · "
            f"p95 {st['p95_ms']} ms · {st['throughput_rps']:.2f} rps · {'ผ่าน' if st['pass'] else 'ไม่ผ่าน'} SLO")
        if config == "c3":
            print_upstream_share(st)
        S.write_summary(out_dir, warmup_s=a.warmup_s, measure_s=a.measure_s)
        fails = 0 if st["pass"] else fails + 1
        if fails >= 2:
            log(f"{config}: ไม่ผ่าน SLO 2 ขั้นติดกัน -> หยุด")
            break
    s = S.write_summary(out_dir, warmup_s=a.warmup_s, measure_s=a.measure_s)
    log(f"{config}: capacity = {s[config]['capacity']} · ขั้นที่รัน {s[config]['levels_run']}")
    return s[config]


def setup(a) -> tuple:
    tag = hwlib.get_tag()
    nonce = hwlib.resolve_nonce(a.nonce, a.smoke, tag)
    hwlib.warn_if_not_nginx(a.url)
    manifest = a.manifest or (a.hidden / "manifest.csv")
    items = hwlib.load_items(manifest, a.hidden, verify=not a.no_verify)
    order = hwlib.make_order(nonce, list(items))
    target = hwlib.Target(a.url, hwlib.resolve_api_key())
    out_dir = a.out or S.default_serving_dir()
    log(f"tag {tag} · {len(order)} ภาพ · ORDER[0..2] = {order[:3]} · เป้าหมาย {a.url} · ผล {out_dir}")
    return tag, order, items, target, out_dir


def add_common_args(ap: argparse.ArgumentParser) -> None:
    ap.add_argument("--url", default=os.environ.get("NGINX_URL", "http://127.0.0.1:8080"))
    ap.add_argument("--hidden", type=Path, default=hwlib.default_hidden_dir(), help="โฟลเดอร์ hidden_eval/")
    ap.add_argument("--manifest", type=Path, default=None, help="ค่าเริ่ม <hidden>/manifest.csv")
    ap.add_argument("--out", type=Path, default=None, help="results/serving (ค่าเริ่ม $HW_ROOT/results/serving)")
    ap.add_argument("--nonce", default=None)
    ap.add_argument("--smoke", action="store_true", help="ทดสอบโหมดจำลอง: ใช้ nonce ตัวแทนเมื่อไม่มี NONCE")
    ap.add_argument("--no-verify", action="store_true", help="ไม่ตรวจ sha256 กับ manifest (ทดสอบเท่านั้น)")
    ap.add_argument("--up", action="store_true", help="เรียก ai/serve/cluster.sh up-<config> ก่อนยิง")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True, choices=["c1", "c2", "c3", "all"])
    add_common_args(ap)
    ap.add_argument("--resume", action="store_true", help="ต่อจากขั้นที่ยังไม่ได้รัน (ใช้ผล run 1 ที่มีอยู่)")
    ap.add_argument("--rerun", action="store_true", help="รันใหม่ทั้งแบบเป็น run ถัดไป (hw_checker ใช้ run 1)")
    ap.add_argument("--levels", default=None, help=argparse.SUPPRESS)          # ทดสอบเท่านั้น
    ap.add_argument("--warmup-s", type=int, default=S.WARMUP_S, help=argparse.SUPPRESS)
    ap.add_argument("--measure-s", type=int, default=S.MEASURE_S, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.resume and a.rerun:
        ap.error("--resume กับ --rerun ใช้พร้อมกันไม่ได้")
    if a.config == "all" and not a.up:
        ap.error("--config all ต้องใช้ --up (สลับ NGINX/server ระหว่างแบบด้วย cluster.sh)")
    if (a.warmup_s, a.measure_s, a.levels) != (S.WARMUP_S, S.MEASURE_S, None):
        log("WARN: ใช้ช่วงเวลา/ขั้นที่ไม่ตรง protocol · ใช้ทดสอบเท่านั้น ห้ามใช้กับผลที่ส่ง")
    hwlib.check_phase("load")
    tag, order, items, target, out_dir = setup(a)
    writer = RawWriter(out_dir / "loadgen_raw.jsonl")
    abort = threading.Event()
    configs = list(S.CONFIGS) if a.config == "all" else [a.config]
    try:
        for c in configs:
            run_config(c, a, order, items, target, writer, tag, abort, out_dir)
    except KeyboardInterrupt:  # Ctrl-C นอกช่วงยิง (ระหว่าง cluster.sh หรือเขียน summary)
        abort.set()
    finally:
        writer.close()
        s = S.write_summary(out_dir, warmup_s=a.warmup_s, measure_s=a.measure_s)
        S.print_table(s)
    return 130 if abort.is_set() else 0


if __name__ == "__main__":
    sys.exit(main())
