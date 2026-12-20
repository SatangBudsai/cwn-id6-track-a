#!/usr/bin/env python3
"""Live Training Dashboard · server บนเครื่องเรา (standard library อย่างเดียว)

  GET /            -> index.html (1280 × 720 · 4 ช่อง)
  GET /api/state   -> ส่งต่อจาก agent บนเครื่องที่เช่า (ผ่าน SSH tunnel · ค่าเริ่ม http://127.0.0.1:8765)
                      + ข้อมูลภาพ Vast.ai ล่าสุด (state/vast.json ที่ capture.py เขียน)
  GET /vast.jpg    -> ภาพหน้า Instances ของ Vast.ai ล่าสุด (เบลออีเมล ยอดเงิน key แล้วโดย capture.py)

ใช้:  python3 app/dashboard/server.py [--port 8770] [--agent http://127.0.0.1:8765] [--state-dir app/dashboard/state]
แล้วเปิด http://127.0.0.1:8770/ (capture.py เปิดหน้านี้เองเพื่อจับภาพ)
"""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent


def make_handler(a):
    state_dir = Path(a.state_dir)

    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body: bytes, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif path == "/api/state":
                try:
                    with urllib.request.urlopen(a.agent.rstrip("/") + "/api/state", timeout=4) as r:
                        st = json.loads(r.read())
                except (urllib.error.URLError, OSError, ValueError) as e:
                    st = {"agent_error": f"agent ไม่ตอบ ({a.agent}): {e}"}
                try:
                    st["vast"] = json.loads((state_dir / "vast.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    st["vast"] = None
                self._send(200, json.dumps(st, ensure_ascii=False).encode(), "application/json")
            elif path == "/vast.jpg":
                p = state_dir / "vast.jpg"
                if p.exists():
                    self._send(200, p.read_bytes(), "image/jpeg")
                else:
                    self._send(404, b"no capture yet", "text/plain")
            else:
                self._send(404, b"not found", "text/plain")
    return H


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8770)
    ap.add_argument("--agent", default="http://127.0.0.1:8765", help="agent บนเครื่องที่เช่า ผ่าน SSH tunnel")
    ap.add_argument("--state-dir", default=str(HERE / "state"))
    a = ap.parse_args()
    Path(a.state_dir).mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(a))
    print(f"dashboard http://{a.host}:{a.port}/ · agent {a.agent}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
