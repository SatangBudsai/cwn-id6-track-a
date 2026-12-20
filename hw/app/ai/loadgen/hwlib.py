"""ของที่ eval_hidden.py · loadgen.py · failover.py ใช้ร่วมกัน (standard library อย่างเดียว)

- NONCE -> ORDER (README_hw.md "ค่าที่ได้จาก nonce")
- โหลดชุดวัดผลลับ: manifest.csv (id, sha256) + hidden_eval/<id>.<jpg|png> · ตรวจ sha256
- อ่าน API key (ไม่พิมพ์ออกจอ): AI_API_KEY -> ai/serve/serve.env -> KEY_FILE ของ NGINX
- ส่ง 1 คำขอ POST /v1/detect ผ่าน NGINX แล้วคืนเวลาส่ง/byte แรก/จบ · status · X-Request-Id · X-Upstream
"""
from __future__ import annotations

import csv
import hashlib
import http.client
import os
import re
import socket
import sys
import time
from pathlib import Path
from urllib.parse import quote, urlsplit

HERE = Path(__file__).resolve().parent
APP_AI = HERE.parent                       # app/ai
TAG_DEFAULT = "hw-6a-6ne9uh"
SMOKE_NONCE = "6ne9uhsmoke0"               # ใช้กับ --smoke เท่านั้น (ทดสอบโหมดจำลอง)
TIMEOUT_S = 60.0
DETECT_PATH = "/v1/detect"


def get_tag() -> str:
    return os.environ.get("STUDENT_TAG", TAG_DEFAULT)


def resolve_nonce(cli: str | None, smoke: bool, tag: str) -> str:
    nonce = cli or os.environ.get("NONCE")
    if not nonce:
        if not smoke:
            raise SystemExit("ต้องมี NONCE (export NONCE=<12 ตัว> หรือ --nonce) · --smoke เท่านั้นที่รันได้โดยไม่มี")
        nonce = SMOKE_NONCE
    if not re.fullmatch(r"[a-z0-9]{12}", nonce):
        raise SystemExit("NONCE ต้องเป็น a-z0-9 ยาว 12 ตัว")
    if nonce[:6] != tag.rsplit("-", 1)[-1]:
        raise SystemExit(f"NONCE 6 ตัวแรก {nonce[:6]!r} ไม่ตรงกับป้ายเครื่อง {tag!r}")
    return nonce


def make_order(nonce: str, ids: list[str]) -> list[str]:
    return sorted(ids, key=lambda i: hashlib.sha256(f"{nonce}:{i}".encode()).hexdigest())


def default_hidden_dir() -> Path:
    return Path(os.environ.get("HIDDEN_EVAL", str(Path.home() / "hidden_eval")))


def read_manifest(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    if not rows or "id" not in rows[0]:
        raise SystemExit(f"{path}: ต้องมีคอลัมน์ id (และ sha256)")
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        raise SystemExit(f"{path}: มี id ซ้ำ")
    return rows


def find_file(hidden: Path, item_id: str) -> Path:
    for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"):
        p = hidden / f"{item_id}{ext}"
        if p.exists():
            return p
    hits = sorted(hidden.glob(f"{item_id}.*"))
    if hits:
        return hits[0]
    raise SystemExit(f"ไม่พบไฟล์ของ id {item_id} ใน {hidden}")


def content_type(p: Path) -> str:
    return "image/png" if p.suffix.lower() == ".png" else "image/jpeg"


class Item:
    __slots__ = ("id", "path", "data", "ctype")

    def __init__(self, item_id: str, path: Path, data: bytes):
        self.id, self.path, self.data, self.ctype = item_id, path, data, content_type(path)


def load_items(manifest: Path, hidden: Path, verify: bool = True) -> dict[str, Item]:
    """อ่านทุกภาพเข้าหน่วยความจำ (200 ภาพ) · verify = ตรวจ sha256 กับ manifest (ไม่ตรง -> หยุด)"""
    rows = read_manifest(manifest)
    out: dict[str, Item] = {}
    bad = []
    for r in rows:
        p = find_file(hidden, r["id"])
        data = p.read_bytes()
        if verify and r.get("sha256") and hashlib.sha256(data).hexdigest() != r["sha256"].lower():
            bad.append(r["id"])
        out[r["id"]] = Item(r["id"], p, data)
    if bad:
        raise SystemExit(f"sha256 ไม่ตรง manifest {len(bad)} ไฟล์ เช่น {bad[:3]} (ใช้ --no-verify เฉพาะตอนทดสอบ)")
    return out


# ---------------------------------------------------------------- API key

def _read_env_file(p: Path, key: str) -> str | None:
    if not p.exists():
        return None
    for line in p.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\s*(?:export\s+)?{key}\s*=\s*(.*)$", line)
        if m:
            v = m.group(1).strip().strip("'\"")
            return v or None
    return None


def resolve_api_key() -> str:
    k = os.environ.get("AI_API_KEY", "").strip()
    if k:
        return k
    k = _read_env_file(APP_AI / "serve" / "serve.env", "AI_API_KEY")
    if k:
        return k
    kf = Path(os.environ.get("KEY_FILE", "/etc/nginx/api_key.conf"))
    try:
        m = re.search(r'"Bearer ([^"]+)"', kf.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    except OSError:
        pass
    raise SystemExit("ไม่พบ API key: ตั้ง AI_API_KEY หรือ ai/serve/serve.env หรือให้อ่าน KEY_FILE ได้")


# ---------------------------------------------------------------- HTTP

class Target:
    def __init__(self, url: str, key: str):
        u = urlsplit(url)
        if u.scheme != "http":
            raise SystemExit("ใช้ได้เฉพาะ http://127.0.0.1:8080 (ผ่าน NGINX)")
        self.host, self.port = u.hostname or "127.0.0.1", u.port or 80
        self.path = (u.path.rstrip("/") or "") + DETECT_PATH if not u.path.endswith(DETECT_PATH) else u.path
        self.auth = f"Bearer {key}"

    def connect(self, timeout: float = TIMEOUT_S) -> http.client.HTTPConnection:
        return http.client.HTTPConnection(self.host, self.port, timeout=timeout)


def warn_if_not_nginx(url: str) -> None:
    u = urlsplit(url)
    if u.port in range(8101, 8105) or u.port in range(8201, 8205):
        raise SystemExit("ห้ามยิง upstream ตรง ต้องยิงผ่าน NGINX (พอร์ต 8080)")
    if (u.hostname, u.port) != ("127.0.0.1", 8080):
        print(f"[WARN] เป้าหมาย {url} ไม่ใช่ http://127.0.0.1:8080 (ใช้ได้เฉพาะตอนทดสอบ)", file=sys.stderr)


class Result:
    __slots__ = ("t_start", "t_first", "t_end", "status", "request_id", "x_upstream", "error", "body", "conn_ok")

    def __init__(self):
        self.t_first = self.t_end = None
        self.status = 0
        self.request_id = self.x_upstream = self.error = None
        self.body = b""
        self.conn_ok = False


def post_item(conn: http.client.HTTPConnection, target: Target, item: Item, timeout: float = TIMEOUT_S) -> Result:
    """ส่ง 1 คำขอบน connection ที่ให้ (keep-alive) · ไม่ส่งซ้ำ · conn_ok=False -> ผู้เรียกต้องเปิด connection ใหม่

    เวลาเป็น time.time() (UTC epoch): t_start ก่อนส่ง · t_first เมื่อได้ status line + header (byte แรกของคำตอบ)
    · t_end เมื่ออ่าน body ครบ · timeout รวม 60 วินาที (ไม่จบใน 60 s = error "timeout" แม้ได้ 200)
    """
    r = Result()
    headers = {"Authorization": target.auth, "Content-Type": item.ctype,
               "X-Item-Name": quote(item.path.name), "Content-Length": str(len(item.data))}
    r.t_start = time.time()
    deadline = r.t_start + timeout
    try:
        conn.timeout = timeout
        if conn.sock is not None:
            conn.sock.settimeout(timeout)
        conn.request("POST", target.path, body=item.data, headers=headers)
        if conn.sock is not None:
            conn.sock.settimeout(max(0.05, deadline - time.time()))
        resp = conn.getresponse()
        r.t_first = time.time()
        r.status = resp.status
        r.request_id = resp.getheader("X-Request-Id")
        r.x_upstream = resp.getheader("X-Upstream") or None
        if conn.sock is not None:
            conn.sock.settimeout(max(0.05, deadline - time.time()))
        r.body = resp.read()
        r.t_end = time.time()
        r.conn_ok = not resp.will_close
        if r.t_end - r.t_start > timeout:
            r.error = f"timeout (>{timeout:.0f}s)"
        elif r.status != 200:
            snippet = r.body[:120].decode("utf-8", "replace").replace("\n", " ")
            r.error = f"http {r.status}: {snippet}"
    except (socket.timeout, TimeoutError):
        r.error = f"timeout (>{timeout:.0f}s)"
        r.t_end = None
        if r.t_first is None:
            r.status = 0
            r.request_id = r.x_upstream = None
    except (OSError, http.client.HTTPException) as e:
        r.error = f"connection: {type(e).__name__}: {e}"[:200]
        if r.t_first is None:
            r.status = 0
            r.request_id = r.x_upstream = None
        r.t_end = None
    if not r.conn_ok:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass
    return r


def read_phase() -> str | None:
    p = Path(os.environ.get("PHASE_FILE", str(Path(os.environ.get("HW_ROOT", "/root/hw")) / "PHASE")))
    try:
        return p.read_text(encoding="utf-8").strip()
    except OSError:
        return None


def check_phase(expected: str) -> None:
    ph = read_phase()
    if ph is None:
        print(f"[WARN] อ่านไฟล์ PHASE ไม่ได้ (ควร echo {expected} > ~/hw/PHASE ก่อนเริ่ม)", file=sys.stderr)
    elif ph != expected:
        print(f"[WARN] phase ปัจจุบัน = {ph!r} แต่งานนี้ควรอยู่ในช่วง {expected!r}", file=sys.stderr)
