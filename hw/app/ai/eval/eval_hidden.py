#!/usr/bin/env python3
"""CoolerCheck · วัดคุณภาพบนชุดวัดผลลับ (ขั้น C2 · แทร็ก A · hw-6a-6ne9uh)

ตาม README_hw.md "การวัดคุณภาพบนชุดวัดผลลับ":
  - ส่งทุกรายการของ manifest.csv ไปที่ http://127.0.0.1:8080/v1/detect (NGINX แบบที่ 3 · ห้ามเรียก upstream ตรง)
  - ลำดับ ORDER = sorted(ids, key=sha256(f"{NONCE}:{id}")) · 1 คำขอต่อ 1 รายการ · ส่งพร้อมกัน 4 คำขอ
    (worker 4 ตัวหยิบรายการถัดไปตามลำดับ ORDER)
  - ไม่สำเร็จ (HTTP ไม่ใช่ 200 · เกิน 60 s · คำตอบแปลงไม่ได้) -> error + answer = null · ห้ามตัดทิ้ง ห้ามส่งซ้ำ
  - 1 บรรทัดต่อ 1 id ตาม schema ของ predictions.jsonl: tag id model request_id x_upstream t_send t_recv
    status raw answer error · answer = จำนวนกรอบที่ conf ≥ raw.conf_threshold ของแต่ละคลาส
    (ฟังก์ชันเดียวกับ ai/train/common.py จึงคำนวณซ้ำจาก raw ได้ตรง)
  - เขียนบรรทัดทันทีที่ได้คำตอบ (ไฟล์โตขณะรัน · dashboard ช่อง 4 อ่านความคืบหน้าจากไฟล์นี้)

ใช้บนเครื่องที่เช่า (phase = eval) · 2 รอบด้วย conf_threshold และ imgsz เดียวกัน:
  echo eval > ~/hw/PHASE
  MODEL_PATH=~/hw/results/train/weights/baseline.pt bash ai/serve/cluster.sh up-c3
  NONCE=... python3 ai/eval/eval_hidden.py --model baseline     # -> results/quality/baseline_predictions.jsonl
  MODEL_PATH=~/hw/results/train/weights/best.pt bash ai/serve/cluster.sh up-c3
  NONCE=... python3 ai/eval/eval_hidden.py --model trained      # -> results/quality/predictions.jsonl
  (หรือใส่ --up ให้สคริปต์เรียก cluster.sh up-c3 เอง · --model-path ค่าเริ่ม
   $HW_ROOT/results/train/weights/{baseline,best}.pt ตาม --model · ที่ train.py/eval_val.py เขียนไว้)
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "loadgen"))
sys.path.insert(0, str(HERE.parent / "train"))

import hwlib  # noqa: E402
import summarize as S  # noqa: E402
from common import answer_from_boxes  # noqa: E402  (ai/train/common.py · B09)

CONCURRENCY = 4
CLASSES = ("coca-cola", "fanta", "sprite")
OUT_NAME = {"baseline": "baseline_predictions.jsonl", "trained": "predictions.jsonl"}
WEIGHTS_NAME = {"baseline": "baseline.pt", "trained": "best.pt"}  # ใน $HW_ROOT/results/train/weights/


def log(msg: str) -> None:
    print(f"[eval {time.strftime('%H:%M:%S', time.gmtime())}Z] {msg}", file=sys.stderr, flush=True)


def parse_raw(body: bytes) -> tuple[dict | None, str | None]:
    """ตรวจคำตอบของ /v1/detect ตาม schema ของ raw แทร็ก A · คืน (raw, error)"""
    try:
        raw = json.loads(body)
    except (ValueError, UnicodeDecodeError) as e:
        return None, f"bad response: not JSON ({e})"[:200]
    if not isinstance(raw, dict) or not isinstance(raw.get("boxes"), list):
        return None, "bad response: missing boxes"
    try:
        thr = float(raw["conf_threshold"])
        imgsz = int(raw["imgsz"])
    except (KeyError, TypeError, ValueError):
        return None, "bad response: missing conf_threshold/imgsz"
    if not (0.10 <= thr <= 0.90):
        return None, f"bad response: conf_threshold {thr} not in 0.10–0.90"
    for b in raw["boxes"]:
        if not isinstance(b, dict) or b.get("cls") not in CLASSES:
            return None, f"bad response: box cls {b.get('cls') if isinstance(b, dict) else b!r}"
        c = b.get("conf")
        if not isinstance(c, (int, float)) or not (0.10 <= c <= 1.0) or round(c, 4) != c:
            return None, f"bad response: box conf {c!r}"
        xy = b.get("xyxy")
        if not (isinstance(xy, list) and len(xy) == 4 and all(isinstance(v, (int, float)) for v in xy)):
            return None, "bad response: box xyxy"
    return {"boxes": raw["boxes"], "conf_threshold": thr, "imgsz": imgsz}, None


def cluster_up(model_path: Path) -> None:
    env = dict(os.environ, MODEL_PATH=str(model_path))
    log(f"cluster.sh up-c3 · MODEL_PATH={model_path}")
    p = subprocess.run(["bash", str(hwlib.APP_AI / "serve" / "cluster.sh"), "up-c3"], env=env, text=True,
                       capture_output=True)
    sys.stderr.write(p.stderr)
    if p.returncode != 0:
        raise SystemExit(f"cluster.sh up-c3 ล้ม (exit {p.returncode})")
    log(f"cluster พร้อม: {p.stdout.strip()}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, choices=["baseline", "trained"])
    ap.add_argument("--url", default=os.environ.get("NGINX_URL", "http://127.0.0.1:8080"))
    ap.add_argument("--hidden", type=Path, default=hwlib.default_hidden_dir())
    ap.add_argument("--manifest", type=Path, default=None, help="ค่าเริ่ม <hidden>/manifest.csv")
    ap.add_argument("--out-dir", type=Path, default=None, help="results/quality (ค่าเริ่ม $HW_ROOT/results/quality)")
    ap.add_argument("--nonce", default=None)
    ap.add_argument("--smoke", action="store_true", help="ทดสอบโหมดจำลอง (nonce ตัวแทน)")
    ap.add_argument("--no-verify", action="store_true", help="ไม่ตรวจ sha256 (ทดสอบเท่านั้น)")
    ap.add_argument("--overwrite", action="store_true",
                    help="เขียนทับไฟล์เดิม (= ส่งทุกรายการใหม่ · ใช้เมื่อรอบเดิมไม่ได้ใช้จริงเท่านั้น)")
    ap.add_argument("--model-path", type=Path, default=None,
                    help="ใช้กับ --up: weights ที่ให้ cluster.sh โหลด (ค่าเริ่ม $HW_ROOT/results/train/weights/{baseline|best}.pt)")
    ap.add_argument("--up", action="store_true", help="เรียก cluster.sh up-c3 (MODEL_PATH=--model-path) ก่อนวัด")
    ap.add_argument("--expect-conf", type=float, default=None,
                    help="conf_threshold ที่ต้องได้ทุกบรรทัด (ค่าเริ่ม: จาก results/train/train-config.json ถ้ามี)")
    a = ap.parse_args()

    hwlib.check_phase("eval")
    tag = hwlib.get_tag()
    nonce = hwlib.resolve_nonce(a.nonce, a.smoke, tag)
    hwlib.warn_if_not_nginx(a.url)
    manifest = a.manifest or (a.hidden / "manifest.csv")
    items = hwlib.load_items(manifest, a.hidden, verify=not a.no_verify)
    order = hwlib.make_order(nonce, list(items))
    target = hwlib.Target(a.url, hwlib.resolve_api_key())
    out_dir = a.out_dir or (S.hw_root() / "results" / "quality")
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / OUT_NAME[a.model]
    if out.exists() and out.stat().st_size > 0 and not a.overwrite:
        raise SystemExit(f"{out} มีอยู่แล้ว · ไม่ส่งซ้ำ (ใช้ --overwrite เฉพาะเมื่อรอบเดิมใช้ไม่ได้ทั้งรอบ)")
    # commit เฉพาะ manifest.csv ลง results/quality/ (ไม่ commit ภาพ)
    if not (out_dir / "manifest.csv").exists():
        shutil.copyfile(manifest, out_dir / "manifest.csv")

    expect = a.expect_conf
    if expect is None:
        cfgp = S.hw_root() / "results" / "train" / "train-config.json"
        if cfgp.exists():
            try:
                expect = float(json.loads(cfgp.read_text(encoding="utf-8")).get("conf_threshold"))
            except (TypeError, ValueError):
                expect = None
    if a.up:
        # ค่าเริ่ม = ไฟล์ release ที่ train.py/eval_val.py เขียน (cluster.sh ตรวจว่ามีไฟล์จริง)
        cluster_up(a.model_path or (S.hw_root() / "results" / "train" / "weights" / WEIGHTS_NAME[a.model]))

    log(f"{a.model}: {len(order)} รายการ · ORDER[0..2] = {order[:3]} · พร้อมกัน {CONCURRENCY} · -> {out}")
    lock = threading.Lock()
    nxt = {"i": 0}
    stats = Counter()
    ups = Counter()
    seen_cfg = Counter()
    f = open(out, "w", encoding="utf-8")

    def worker() -> None:
        conn = target.connect()
        while True:
            with lock:
                i = nxt["i"]
                if i >= len(order):
                    break
                nxt["i"] = i + 1
            item = items[order[i]]
            res = hwlib.post_item(conn, target, item)          # ครั้งเดียว ไม่ส่งซ้ำ
            raw, answer, err = {}, None, res.error
            if err is None:
                parsed, perr = parse_raw(res.body)
                if perr:
                    err = perr
                else:
                    raw = parsed
                    answer = answer_from_boxes(raw["boxes"], raw["conf_threshold"])
            rec = {"tag": tag, "id": item.id, "model": a.model, "request_id": res.request_id,
                   "x_upstream": res.x_upstream, "t_send": S.utc_iso(res.t_start),
                   "t_recv": S.utc_iso(res.t_end if res.t_end is not None else time.time()),
                   "status": res.status, "raw": raw, "answer": answer, "error": err}
            with lock:
                f.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
                f.flush()
                stats["done"] += 1
                stats["errors"] += err is not None
                ups[res.x_upstream or "-"] += 1
                if raw:
                    seen_cfg[(raw["conf_threshold"], raw["imgsz"])] += 1
                if stats["done"] % 20 == 0:
                    log(f"  {stats['done']}/{len(order)} · error {stats['errors']}")
            if not res.conn_ok:
                conn = target.connect()
        conn.close()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(CONCURRENCY)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    f.close()

    # ตรวจผล
    lines = [json.loads(x) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()]
    ids = [x["id"] for x in lines]
    assert sorted(ids) == sorted(items), "จำนวนบรรทัดไม่ครบหรือซ้ำ"
    g0 = sum(v for k, v in ups.items() if ":81" in k)
    g1 = sum(v for k, v in ups.items() if ":82" in k)
    log(f"เสร็จ {len(lines)} บรรทัด · error {stats['errors']} · GPU0 {g0} · GPU1 {g1} · upstream {dict(ups)}")
    if len(seen_cfg) > 1:
        log(f"WARN: conf_threshold/imgsz ไม่คงที่ {dict(seen_cfg)}")
    if expect is not None and seen_cfg and any(abs(c - expect) > 1e-9 for c, _ in seen_cfg):
        log(f"WARN: conf_threshold จาก server {list(seen_cfg)} ≠ train-config.json {expect}")
    other = out_dir / OUT_NAME["baseline" if a.model == "trained" else "trained"]
    if other.exists() and seen_cfg:
        o = {(x["raw"]["conf_threshold"], x["raw"]["imgsz"]) for x in
             (json.loads(s) for s in other.read_text(encoding="utf-8").splitlines() if s.strip()) if x.get("raw")}
        if o and o != set(seen_cfg):
            log(f"WARN: conf_threshold/imgsz ต่างจาก {other.name}: {o} vs {set(seen_cfg)} (ต้องเหมือนกันทั้ง 2 รอบ)")
    tot = g0 + g1
    if tot and min(g0, g1) * 100 / tot < 20:
        log("WARN: กลุ่ม GPU หนึ่งได้คำขอน้อยกว่า 20% (K8)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
