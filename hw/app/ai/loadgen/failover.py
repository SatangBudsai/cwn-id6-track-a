#!/usr/bin/env python3
"""CoolerCheck · ทดสอบ Failover ของแบบที่ 3 (แทร็ก A · hw-6a-6ne9uh)

ตาม README_hw.md "การวัด Serving" ตาราง Failover (ทำหลังวัดความจุ c3):
  - ผู้ใช้ N_f = max(1, ⌊ความจุของ c3 × 0.5⌋) (คำนวณจาก loadgen_raw.jsonl ด้วย summarize.py)
  - ยิง 90 วินาที ไม่มี warm-up · วินาทีที่ 0 = เวลาเริ่มยิง (t0_utc = level_start ของบรรทัด config=failover)
  - วินาทีที่ 30 เรียก `ai/serve/cluster.sh stop-gpu1` หยุดทุก process ของกลุ่ม GPU 1 (82xx)
    และไม่เปิดกลับจนครบ 90 วินาที (รอคำขอที่ค้างจบ แล้วจึง `cluster.sh start-gpu1`)
  - ทุกคำขอเขียนต่อท้าย loadgen_raw.jsonl (config = "failover") · เขียน failover_timeline.json
    (tag · t0_utc · stop_utc · restart_utc · stopped_upstreams · n_users) แล้วเขียน summary.json ใหม่
  - ตรวจ nginx_error.log ว่ามีบรรทัดเชื่อมต่อ upstream 82xx ไม่ได้ภายใน 10 วินาทีหลัง stop_utc (K11)

ใช้บนเครื่องที่เช่า:
  echo failover > ~/hw/PHASE
  NONCE=... python3 ai/loadgen/failover.py            # (เพิ่ม --up ถ้า NGINX ยังไม่ได้เปิดแบบที่ 3)
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import hwlib  # noqa: E402
import loadgen as LG  # noqa: E402
import summarize as S  # noqa: E402

log = LG.log


def run_cmd(cmd: str | None, default: list[str]) -> tuple[int, str]:
    argv = shlex.split(cmd) if cmd else default
    p = subprocess.run(argv, text=True, capture_output=True)
    sys.stderr.write(p.stderr)
    return p.returncode, p.stdout


def last_json(text: str) -> dict:
    for line in reversed(text.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                pass
    return {}


def write_timeline(path: Path, tl: dict) -> None:
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(tl, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def check_error_log(out_dir: Path, stop_iso: str, ports=("82",)) -> list[str]:
    """บรรทัดใน nginx_error.log ที่บอกว่าต่อ upstream กลุ่ม GPU 1 ไม่ได้ ภายใน [stop − 1 s, stop + 10 s + 1 s]"""
    p = out_dir / "nginx_error.log"
    if not p.exists():
        return []
    stop = S.ms(stop_iso) / 1000
    hits = []
    pat = re.compile(r"^(\d{4})/(\d\d)/(\d\d) (\d\d):(\d\d):(\d\d) ")
    import calendar
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = pat.match(line)
        if not m or "upstream" not in line:
            continue
        if not any(f"127.0.0.1:{pp}" in line for pp in ports):
            continue
        # error_log ของ NGINX ใช้เวลาท้องถิ่นของเครื่อง · เครื่องที่เช่าตั้ง UTC (ตรวจด้วย date)
        t = calendar.timegm(tuple(int(x) for x in m.groups()) + (0, 0, 0))
        if stop - 1 <= t <= stop + 11:
            hits.append(line)
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    LG.add_common_args(ap)
    ap.add_argument("--n-users", type=int, default=None, help="ทับ N_f (ทดสอบเท่านั้น · ปกติคำนวณจากความจุ c3)")
    ap.add_argument("--rerun", action="store_true", help="มีผล failover อยู่แล้วแต่ต้องทำใหม่ (บันทึกเป็น run ถัดไป)")
    ap.add_argument("--stop-cmd", default=None, help="คำสั่งหยุดกลุ่ม GPU 1 (ค่าเริ่ม: cluster.sh stop-gpu1)")
    ap.add_argument("--start-cmd", default=None, help="คำสั่งเปิดกลุ่ม GPU 1 กลับ (ค่าเริ่ม: cluster.sh start-gpu1)")
    ap.add_argument("--no-restart", action="store_true", help="ไม่เปิดกลุ่ม GPU 1 กลับหลังจบ")
    ap.add_argument("--duration-s", type=int, default=S.FAILOVER_S, help=argparse.SUPPRESS)
    ap.add_argument("--stop-at-s", type=float, default=S.FAILOVER_STOP_S, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if (a.duration_s, a.stop_at_s) != (S.FAILOVER_S, S.FAILOVER_STOP_S):
        log("WARN: ช่วงเวลาไม่ตรง protocol · ใช้ทดสอบเท่านั้น")
    hwlib.check_phase("failover")
    tag, order, items, target, out_dir = LG.setup(a)

    rows = S.read_raw(S.raw_path(out_dir))
    prev = [r for r in rows if r.get("config") == "failover"]
    if prev and not a.rerun:
        raise SystemExit("มีผล failover ใน loadgen_raw.jsonl แล้ว · ใช้ --rerun ถ้าต้องทำใหม่ (hw_checker ใช้ run แรก)")
    run = max((int(r.get("run", 0)) for r in prev), default=0) + 1
    w_s, m_s = S.protocol_windows(out_dir)
    cap = S.config_summary(rows, "c3", warmup_s=w_s, measure_s=m_s)["capacity"]
    n_f = max(1, int(cap * 0.5))
    if a.n_users:
        log(f"WARN: ใช้ --n-users {a.n_users} แทน N_f = {n_f} (ความจุ c3 = {cap})")
        n_f = a.n_users
    elif not any(r.get("config") == "c3" for r in rows):
        log("WARN: ยังไม่มีผล c3 ใน loadgen_raw.jsonl -> ความจุ 0 · N_f = 1")
    log(f"Failover: ความจุ c3 = {cap} -> N_f = {n_f} · ยิง {a.duration_s}s · หยุดกลุ่ม GPU 1 ที่วินาทีที่ {a.stop_at_s}")

    if a.up:
        LG.cluster_up("c3")

    tl_path = out_dir / "failover_timeline.json"
    tl = {"tag": tag, "t0_utc": None, "stop_utc": None, "restart_utc": None, "stopped_upstreams": [],
          "n_users": n_f, "run": run, "config": "c3", "duration_s": a.duration_s}
    stop_err: list[str] = []

    def do_stop() -> None:
        t_call = time.time()
        rc, out = run_cmd(a.stop_cmd, ["bash", str(LG.CLUSTER_SH), "stop-gpu1"])
        j = last_json(out)
        tl["stop_utc"] = j.get("stop_utc") or S.utc_iso(t_call)
        tl["stopped_upstreams"] = j.get("stopped_upstreams") or []
        if rc != 0:
            stop_err.append(f"คำสั่งหยุดล้ม exit {rc}")
        write_timeline(tl_path, tl)
        off = S.ms(tl["stop_utc"]) / 1000 - t0_box["t0"]
        log(f"หยุดกลุ่ม GPU 1 แล้ว: {tl['stop_utc']} (วินาทีที่ {off:.2f}) · {tl['stopped_upstreams']}")

    t0_box: dict = {}

    def at_start(t0: float, iso: str) -> None:
        t0_box["t0"] = t0
        tl["t0_utc"] = iso
        write_timeline(tl_path, tl)
        threading.Timer(max(0.0, t0 + a.stop_at_s - time.time()), do_stop).start()

    writer = LG.RawWriter(out_dir / "loadgen_raw.jsonl")
    abort = threading.Event()
    try:
        _, recs = LG.run_users(config="failover", n=n_f, run=run, duration_s=a.duration_s, order=order,
                               items=items, target=target, writer=writer, tag=tag, abort=abort,
                               at_start=at_start, progress_every=5.0)
    finally:
        writer.close()
    while tl["stop_utc"] is None and not stop_err:  # คำสั่งหยุดยังไม่จบ (ไม่ควรเกิด)
        time.sleep(0.2)

    if not a.no_restart:
        rc, out = run_cmd(a.start_cmd, ["bash", str(LG.CLUSTER_SH), "start-gpu1"])
        j = last_json(out)
        tl["restart_utc"] = j.get("restart_utc") or S.utc_iso()
        if rc != 0:
            log(f"WARN: คำสั่งเปิดกลุ่ม GPU 1 กลับล้ม exit {rc}")
    write_timeline(tl_path, tl)
    s = S.write_summary(out_dir)
    f = s["failover"]
    log(f"failover: error [0,30)={f['errors_0_30']} [30,40)={f['errors_30_40']} [40,90)={f['errors_40_90']} · "
        f"{'ผ่าน' if f['pass'] else 'ไม่ผ่าน'} (error ของ [40,90) ต้องเป็น 0)")
    if tl["stop_utc"]:
        off = (S.ms(tl["stop_utc"]) - S.ms(tl["t0_utc"])) / 1000
        if abs(off - S.FAILOVER_STOP_S) > 2 and a.stop_at_s == S.FAILOVER_STOP_S:
            log(f"WARN: เวลาหยุด = วินาทีที่ {off:.2f} (ต้องอยู่ใน 30 ± 2)")
        hits = check_error_log(out_dir, tl["stop_utc"])
        if hits:
            log(f"nginx_error.log มี {len(hits)} บรรทัดของ upstream 82xx ภายใน 10 s หลังหยุด เช่น: {hits[0][:160]}")
        else:
            log("WARN: ไม่พบบรรทัด upstream 82xx ใน nginx_error.log ภายใน 10 s หลังหยุด (K11) · ตรวจ path ของ error_log")
    for e in stop_err:
        log(f"WARN: {e}")
    log(f"เขียน {tl_path} และ {out_dir / 'summary.json'}")
    return 0 if f["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
