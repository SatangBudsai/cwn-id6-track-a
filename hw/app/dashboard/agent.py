#!/usr/bin/env python3
"""Live Training Dashboard · agent บนเครื่องที่เช่า (อ่านอย่างเดียว · standard library อย่างเดียว)

เปิดที่ 127.0.0.1:8765 แล้วให้เครื่องเราเข้าผ่าน SSH tunnel:
    ssh -N -L 8765:127.0.0.1:8765 -p <ssh_port> root@<host>

GET /api/state -> JSON ของ:
  - gpus      : nvidia-smi ของทุก GPU (util % · หน่วยความจำ · กำลังไฟ · อุณหภูมิ) อ่านใหม่ทุก ≤ 2 วินาที
                (เรียก /usr/bin/nvidia-smi ด้วยพาธเต็มแบบเดียวกับ recorder)
  - train/val : $HW_ROOT/results/train/train-log.csv · val-log.csv (ลดจุดเหลือ ≤ 600 จุด เก็บจุดล่าสุดเสมอ)
  - eval      : จำนวนบรรทัดที่ตอบแล้ว ÷ ทั้งหมด · error · คำตอบต่อ upstream ของ
                results/quality/baseline_predictions.jsonl · predictions.jsonl (+ train/val_predictions.jsonl)
  - phase     : $HW_ROOT/PHASE · nonce · tag · sha แบบสั้นของ commit ล่าสุดใน ~/evidence

ใช้:  NONCE=... python3 app/dashboard/agent.py [--hw-root ~/hw] [--evidence ~/evidence] [--port 8765]
      python3 app/dashboard/agent.py --fake-gpu    # ทดสอบบนเครื่องที่ไม่มี GPU
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TAG_DEFAULT = "hw-6a-6ne9uh"
MAX_POINTS = 600
GPU_TTL = 2.0
GIT_TTL = 10.0


def utc_now() -> str:
    t = time.time()
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + f".{int(t * 1000) % 1000:03d}Z"


class Cache:
    def __init__(self):
        self.lock = threading.Lock()
        self.data: dict = {}

    def get(self, key, ttl, fn):
        now = time.time()
        with self.lock:
            hit = self.data.get(key)
            if hit and now - hit[0] < ttl:
                return hit[1]
        val = fn()
        with self.lock:
            self.data[key] = (now, val)
        return val


class FileCache:
    """อ่านไฟล์ใหม่เมื่อขนาดหรือ mtime เปลี่ยนเท่านั้น"""

    def __init__(self):
        self.lock = threading.Lock()
        self.data: dict = {}

    def get(self, path: Path, parse):
        try:
            st = path.stat()
        except OSError:
            return None
        sig = (st.st_size, st.st_mtime_ns)
        with self.lock:
            hit = self.data.get(path)
            if hit and hit[0] == sig:
                return hit[1]
        try:
            val = parse(path)
        except Exception as e:  # noqa: BLE001  ไฟล์กำลังถูกเขียน
            val = {"error": f"{type(e).__name__}: {e}"}
        with self.lock:
            self.data[path] = (sig, val)
        return val


def nvidia_smi(fake: bool) -> dict:
    if fake:
        t = time.time()
        gpus = []
        for i in range(2):
            u = int(50 + 45 * math.sin(t / 17 + i * 1.7))
            gpus.append({"index": i, "name": "NVIDIA GeForce RTX 4090 (fake)", "uuid": f"GPU-fake-{i}",
                         "util": max(0, u), "mem_used": 9000 + i * 2100, "mem_total": 24564,
                         "power": 120.0 + u * 2.5, "temp": 45 + u // 4})
        return {"gpus": gpus, "ts": utc_now(), "source": "fake"}
    exe = "/usr/bin/nvidia-smi" if os.path.exists("/usr/bin/nvidia-smi") else shutil.which("nvidia-smi")
    if not exe:
        return {"gpus": [], "ts": utc_now(), "error": "ไม่พบ nvidia-smi"}
    q = "index,name,uuid,utilization.gpu,memory.used,memory.total,power.draw,temperature.gpu"
    try:
        out = subprocess.run([exe, f"--query-gpu={q}", "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=5).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"gpus": [], "ts": utc_now(), "error": str(e)}

    def num(x):
        try:
            return float(x)
        except ValueError:
            return None
    gpus = []
    for line in out.strip().splitlines():
        p = [s.strip() for s in line.split(",")]
        if len(p) < 8:
            continue
        gpus.append({"index": int(p[0]), "name": p[1], "uuid": p[2], "util": num(p[3]), "mem_used": num(p[4]),
                     "mem_total": num(p[5]), "power": num(p[6]), "temp": num(p[7])})
    return {"gpus": gpus, "ts": utc_now(), "source": exe}


def _f(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def parse_train_log(path: Path) -> dict:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    pts = [{"step": int(float(r["step"])), "epoch": _f(r.get("epoch")), "loss": _f(r.get("train_loss")),
            "lr": _f(r.get("lr")), "ts": r.get("ts_utc"), "gpu_mem_mb": _f(r.get("gpu_mem_mb"))}
           for r in rows if r.get("step") not in (None, "")]
    n = len(pts)
    stride = max(1, math.ceil(n / MAX_POINTS))
    small = pts[::stride]
    if pts and small[-1] is not pts[-1]:
        small.append(pts[-1])
    return {"rows": n, "points": [{"step": p["step"], "loss": p["loss"]} for p in small],
            "last": pts[-1] if pts else None}


def parse_val_log(path: Path) -> dict:
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    pts = [{"epoch": _f(r.get("epoch")), "step": _f(r.get("step")), "val_loss": _f(r.get("val_loss")),
            "val_metric": _f(r.get("val_metric")), "ts": r.get("ts_utc")} for r in rows]
    return {"rows": len(pts), "points": pts, "last": pts[-1] if pts else None}


def parse_predictions(path: Path) -> dict:
    answered = errors = 0
    ups: dict[str, int] = {}
    groups = {"gpu0": 0, "gpu1": 0, "other": 0}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue  # บรรทัดที่กำลังเขียน
            answered += 1
            if r.get("error") or r.get("answer") is None:
                errors += 1
            u = r.get("x_upstream") or "-"
            ups[u] = ups.get(u, 0) + 1
            last = u.split(",")[-1].strip()
            g = "gpu0" if ":81" in last else "gpu1" if ":82" in last else "other"
            groups[g] += 1
    return {"answered": answered, "errors": errors, "upstreams": dict(sorted(ups.items())), "groups": groups}


def count_manifest(path: Path) -> int | None:
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            return sum(1 for _ in csv.DictReader(f))
    except OSError:
        return None


def split_val_count(path: Path) -> int | None:
    try:
        return len(json.loads(path.read_text(encoding="utf-8")).get("val", []))
    except (OSError, ValueError, AttributeError):
        return None


def git_head(repo: Path) -> dict:
    try:
        out = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%h|%cI"], capture_output=True,
                             text=True, timeout=5).stdout.strip()
        sha, when = out.split("|", 1)
        return {"sha": sha, "committed": when}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"sha": None, "committed": None}


class Agent:
    def __init__(self, a):
        self.a = a
        self.hw = Path(a.hw_root).expanduser()
        self.res = self.hw / "results"
        self.cache = Cache()
        self.files = FileCache()

    def state(self) -> dict:
        a, res = self.a, self.res
        try:
            phase = (self.hw / "PHASE").read_text(encoding="utf-8").strip()
        except OSError:
            phase = None
        manifest = None
        for m in (res / "quality" / "manifest.csv", Path(a.manifest).expanduser() if a.manifest else None):
            if m and m.exists():
                manifest = m
                break
        hidden_total = count_manifest(manifest) if manifest else None
        val_total = split_val_count(res / "train" / "split.json")
        evals = {}
        for key, p, total in (("baseline", res / "quality" / "baseline_predictions.jsonl", hidden_total),
                              ("trained", res / "quality" / "predictions.jsonl", hidden_total),
                              ("val", res / "train" / "val_predictions.jsonl", val_total)):
            st = self.files.get(p, parse_predictions)
            evals[key] = {"file": p.name, "total": total, **(st or {"answered": 0, "errors": 0, "upstreams": {},
                                                                     "groups": {}, "missing": True})}
        return {
            "now_utc": utc_now(),
            "tag": a.tag, "nonce": a.nonce, "phase": phase,
            "evidence": self.cache.get("git", GIT_TTL, lambda: git_head(Path(a.evidence).expanduser())),
            "gpu": self.cache.get("gpu", GPU_TTL, lambda: nvidia_smi(a.fake_gpu)),
            "train": self.files.get(res / "train" / "train-log.csv", parse_train_log),
            "val": self.files.get(res / "train" / "val-log.csv", parse_val_log),
            "eval": evals,
        }


def make_handler(agent: Agent):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):  # เงียบ
            pass

        def _send(self, code, body: bytes, ctype="application/json"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/state":
                self._send(200, json.dumps(agent.state(), ensure_ascii=False).encode())
            elif path == "/healthz":
                self._send(200, b'{"ok":true}')
            else:
                self._send(404, b'{"error":"not found"}')
    return H


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1", help="ฟังเฉพาะ localhost (เข้าผ่าน SSH tunnel)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--hw-root", default=os.environ.get("HW_ROOT", "~/hw"))
    ap.add_argument("--evidence", default=os.environ.get("EVIDENCE_REPO", "~/evidence"))
    ap.add_argument("--manifest", default=os.environ.get("HIDDEN_MANIFEST", "~/hidden_eval/manifest.csv"))
    ap.add_argument("--nonce", default=os.environ.get("NONCE", ""))
    ap.add_argument("--tag", default=os.environ.get("STUDENT_TAG", TAG_DEFAULT))
    ap.add_argument("--fake-gpu", action="store_true", help="ค่า GPU ปลอม (ทดสอบเท่านั้น)")
    a = ap.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(Agent(a)))
    print(f"dashboard agent http://{a.host}:{a.port}/api/state · HW_ROOT={a.hw_root}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
