"""Mock AI (DESIGN หัวข้อ 5 และ 7 ส่วนที่ 3) · stdlib อย่างเดียว"""
import json, os, re, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote

DELAY = int(os.environ.get("MOCK_DELAY_MS", "200")) / 1000.0
PORT = int(os.environ.get("PORT", "8000"))
INSTANCE = os.environ.get("INSTANCE_ID", "mock-ai")
PAT = re.compile(r"a(\d+)_f(\d+)_s(\d+)")
CLASSES = ("coca-cola", "fanta", "sprite")


def counts(name):
    m = PAT.match(name)
    return tuple(int(x) for x in m.groups()) if m else (8, 8, 8)


def build(name):
    boxes = []
    for cls, n in zip(CLASSES, counts(name)):
        for i in range(n):
            x = 10 + i * 40
            boxes.append({"cls": cls, "conf": round(0.9 - (i % 5) * 0.01, 4),
                          "xyxy": [x, 20 + 120 * CLASSES.index(cls), x + 30, 130 + 120 * CLASSES.index(cls)]})
    return {"boxes": boxes, "conf_threshold": 0.25, "imgsz": 960}


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def send(self, code, obj, ctype="application/json"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Mock-Instance", INSTANCE)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/healthz":
            return self.send(200, {"ok": True, "instance": INSTANCE})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        while n > 0:  # อ่าน body ทิ้ง
            n -= len(self.rfile.read(min(n, 65536)) or b"\0" * n)
        if self.path.split("?")[0] != "/v1/detect":
            return self.send(404, {"error": "not found"})
        name = unquote(self.headers.get("X-Item-Name", ""))
        low = name.lower()
        try:
            attempt = int(self.headers.get("X-Attempt", "1"))
        except ValueError:
            attempt = 1
        time.sleep(DELAY)
        if "poison" in low or ("fail2" in low and attempt in (1, 2)):
            return self.send(500, {"error": "mock failure"})
        self.send(200, build(name))


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
