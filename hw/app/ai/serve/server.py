#!/usr/bin/env python3
"""CoolerCheck · YOLO11s serving · FastAPI + micro-batching (แทร็ก A · hw-6a-6ne9uh)

API contract (DESIGN.md หัวข้อ 5):
  POST /v1/detect   body = ไบต์ของภาพ JPG/PNG ต้นฉบับ (ไม่ base64)
      -> 200 {"boxes": [{"cls": "coca-cola", "conf": 0.9134, "xyxy": [x1, y1, x2, y2]}],
              "conf_threshold": <float>, "imgsz": <int>}
      boxes = ทุกกรอบที่ conf >= 0.10 · conf ทศนิยม 4 ตำแหน่ง · xyxy เป็นพิกเซลของภาพต้นฉบับ
      ภาพเสียหรือไม่ใช่ JPG/PNG -> 400 · โมเดลล้ม -> 500 · ยังโหลดโมเดลไม่เสร็จ -> 503
  GET  /healthz     -> 200 เมื่อโหลดโมเดลและ warm-up เสร็จ (503 ระหว่างโหลด)
  GET  /stats       -> ตัวนับคำขอ/batch (ใช้เขียน SERVING.md)

ตัวแปรสภาพแวดล้อม:
  PORT (8101)  HOST (127.0.0.1)  MAX_BATCH (32)  BATCH_WAIT_MS (5)
  MODEL_PATH (<hw>/results/train/weights/best.pt)  TRAIN_CONFIG (train-config.json ที่มี conf_threshold และ imgsz)
  CONF_THRESHOLD / IMGSZ (ทับค่าจาก TRAIN_CONFIG)  DEVICE (0 = GPU ตัวแรกที่ CUDA_VISIBLE_DEVICES ให้เห็น)
  HALF (1 = FP16 บน GPU)
  FAKE_MODEL=1  ใช้โมเดลปลอมไม่ต้องมี torch/ultralytics (ทดสอบ contract · nginx · cluster.sh)
                จำนวนกรอบอ่านจาก X-Item-Name แบบ a<cola>_f<fanta>_s<sprite> เหมือน mock ไม่ตรงรูปแบบใช้ hash ของภาพ
  FAKE_INFER_MS (8) + FAKE_PER_IMAGE_MS (2) ต่อ 1 batch = เวลาจำลองของ GPU

micro-batching: คำขอเข้า asyncio.Queue · ตัวรวม batch หยิบคำขอแรกแล้วรอคำขอถัดไปได้ไม่เกิน
BATCH_WAIT_MS หรือจนครบ MAX_BATCH · ส่ง batch เข้า thread เดียวที่คุม GPU (ทีละ batch)
ระหว่าง GPU ทำงาน คำขอใหม่สะสมในคิวจึงได้ batch ใหญ่ขึ้นเองเมื่อโหลดสูง · MAX_BATCH=1 = ทีละรูป (แบบ c1)
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import struct
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import unquote

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

# ---------------------------------------------------------------- ค่าตั้ง


def _env_int(name: str, default: int) -> int:
    v = os.environ.get(name, "").strip()
    return int(v) if v else default


def _env_float(name: str, default: float) -> float:
    v = os.environ.get(name, "").strip()
    return float(v) if v else default


HERE = Path(__file__).resolve().parent
PORT = _env_int("PORT", 8101)
HOST = os.environ.get("HOST", "127.0.0.1")
MAX_BATCH = max(1, _env_int("MAX_BATCH", 32))
BATCH_WAIT_S = max(0.0, _env_float("BATCH_WAIT_MS", 5.0)) / 1000.0
FAKE = os.environ.get("FAKE_MODEL", "0").strip().lower() in ("1", "true", "yes")
FAKE_INFER_S = _env_float("FAKE_INFER_MS", 8.0) / 1000.0
FAKE_PER_IMAGE_S = _env_float("FAKE_PER_IMAGE_MS", 2.0) / 1000.0
DEVICE = os.environ.get("DEVICE", "0")
HALF = os.environ.get("HALF", "1").strip().lower() in ("1", "true", "yes")
MODEL_PATH = os.environ.get("MODEL_PATH", str(HERE.parent.parent.parent / "results" / "train" / "weights" / "best.pt"))
TRAIN_CONFIG = os.environ.get("TRAIN_CONFIG", "")
INSTANCE = os.environ.get("INSTANCE_ID", f"{HOST}:{PORT}")

MIN_CONF = 0.10  # contract: ส่งทุกกรอบที่ conf >= 0.10
CLASSES = ("coca-cola", "fanta", "sprite")


def _find_key(obj, key):
    """หา key ใน dict ซ้อนกัน (train-config.json อาจจัดโครงต่างกัน)"""
    if isinstance(obj, dict):
        if key in obj and not isinstance(obj[key], (dict, list)):
            return obj[key]
        for v in obj.values():
            r = _find_key(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_key(v, key)
            if r is not None:
                return r
    return None


def _load_train_config() -> tuple[float, int]:
    conf, imgsz = 0.25, 960
    paths = [TRAIN_CONFIG] if TRAIN_CONFIG else [
        str(HERE / "train-config.json"),
        str(HERE.parent.parent.parent / "results" / "train" / "train-config.json"),
    ]
    for p in paths:
        if p and os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                cfg = json.load(f)
            c = _find_key(cfg, "conf_threshold")
            s = _find_key(cfg, "imgsz")
            if c is not None:
                conf = float(c)
            if s is not None:
                imgsz = int(s)
            break
    if os.environ.get("CONF_THRESHOLD", "").strip():
        conf = float(os.environ["CONF_THRESHOLD"])
    if os.environ.get("IMGSZ", "").strip():
        imgsz = int(os.environ["IMGSZ"])
    return conf, imgsz


CONF_THRESHOLD, IMGSZ = _load_train_config()


def normalize_cls(name: str) -> str | None:
    """ยึดชื่อคลาส (PROBLEM.md) · คืน None เมื่อไม่ใช่ 3 ยี่ห้อ"""
    n = str(name).strip().lower().replace("_", "-").replace(" ", "-")
    if n in CLASSES:
        return n
    if "coca" in n or "coke" in n or n in ("cola", "coca-cola"):
        return "coca-cola"
    if "fanta" in n:
        return "fanta"
    if "sprite" in n:
        return "sprite"
    return None


# ---------------------------------------------------------------- ภาพ


class BadImage(ValueError):
    pass


def image_size(data: bytes) -> tuple[int, int]:
    """อ่าน (กว้าง, สูง) จาก header ของ PNG/JPEG โดยไม่ decode · ไม่ใช่ 2 ชนิดนี้ -> BadImage"""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24 and data[12:16] == b"IHDR":
        w, h = struct.unpack(">II", data[16:24])
        if w > 0 and h > 0:
            return w, h
        raise BadImage("PNG มีขนาด 0")
    if data[:2] == b"\xff\xd8":
        i, n = 2, len(data)
        while i + 4 <= n:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker == 0xFF:
                i += 1
                continue
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            if marker == 0xD9:
                break
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                if i + 9 > n:
                    break
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                if w > 0 and h > 0:
                    return w, h
                break
            i += 2 + seg_len
        raise BadImage("JPEG ไม่มี SOF ที่อ่านได้")
    raise BadImage("ไม่ใช่ JPG หรือ PNG")


# ---------------------------------------------------------------- โมเดล


class FakeModel:
    """โมเดลปลอม: ผลคงที่ต่อภาพ · ใช้ทดสอบ contract/nginx/cluster โดยไม่มี GPU"""

    name_re = re.compile(r"a(\d+)_f(\d+)_s(\d+)", re.IGNORECASE)

    def prepare(self, data: bytes, item_name: str):
        w, h = image_size(data)
        m = self.name_re.search(item_name or "")
        if m:
            counts = [min(int(x), 200) for x in m.groups()]
        else:
            d = hashlib.sha256(data).digest()
            counts = [3 + d[0] % 10, 3 + d[1] % 10, 3 + d[2] % 10]
        return (w, h, counts)

    def warmup(self):
        pass

    def infer(self, batch):
        time.sleep(FAKE_INFER_S + FAKE_PER_IMAGE_S * len(batch))
        out = []
        for w, h, counts in batch:
            # กรอบที่นับได้ conf 0.9xxx + กรอบละ 1 ต่อคลาสที่ conf 0.1234 (ต่ำกว่า threshold ปกติ)
            specs = []
            for ci, c in enumerate(counts):
                specs += [(CLASSES[ci], 0.9 + ((k * 37 + ci * 11) % 97) / 1000.0) for k in range(c)]
                if CONF_THRESHOLD > 0.1234:
                    specs.append((CLASSES[ci], 0.1234))
            cols = 16
            rows = max(1, -(-len(specs) // cols))
            bw, bh = w / cols, h / rows
            boxes = []
            for k, (cls, conf) in enumerate(specs):
                x1, y1 = (k % cols) * bw, (k // cols) * bh
                boxes.append({"cls": cls, "conf": round(conf, 4),
                              "xyxy": [int(x1), int(y1), int(min(w, x1 + bw * 0.8)), int(min(h, y1 + bh * 0.9))]})
            out.append(boxes)
        return out


class YoloModel:
    def __init__(self):
        from ultralytics import YOLO  # noqa: import ช้า โหลดเฉพาะโหมดจริง
        import cv2
        import numpy as np

        self.cv2, self.np = cv2, np
        self.model = YOLO(MODEL_PATH)
        self.names = {int(k): normalize_cls(v) for k, v in self.model.names.items()}
        self.half = HALF and DEVICE != "cpu"

    def prepare(self, data: bytes, item_name: str):
        image_size(data)  # ปฏิเสธชนิดอื่นก่อน decode
        img = self.cv2.imdecode(self.np.frombuffer(data, dtype=self.np.uint8), self.cv2.IMREAD_COLOR)
        if img is None:
            raise BadImage("decode ภาพไม่ได้")
        return img

    def warmup(self):
        dummy = self.np.zeros((1080, 1920, 3), dtype=self.np.uint8)
        for n in sorted({1, min(MAX_BATCH, 8), MAX_BATCH}):
            self.infer([dummy] * n)

    def infer(self, batch):
        results = self.model.predict(batch, imgsz=IMGSZ, conf=MIN_CONF, device=DEVICE,
                                     half=self.half, verbose=False, batch=len(batch))
        out = []
        for img, r in zip(batch, results):
            h, w = img.shape[:2]
            boxes = []
            b = r.boxes
            if b is not None and len(b):
                xyxy = b.xyxy.cpu().numpy()
                confs = b.conf.cpu().numpy()
                clss = b.cls.cpu().numpy().astype(int)
                for (x1, y1, x2, y2), cf, ci in zip(xyxy, confs, clss):
                    name = self.names.get(int(ci))
                    if name is None or float(cf) < MIN_CONF:
                        continue
                    boxes.append({"cls": name, "conf": round(float(cf), 4),
                                  "xyxy": [int(round(max(0.0, min(float(w), x1)))), int(round(max(0.0, min(float(h), y1)))),
                                           int(round(max(0.0, min(float(w), x2)))), int(round(max(0.0, min(float(h), y2))))]})
            boxes.sort(key=lambda x: -x["conf"])
            out.append(boxes)
        return out


# ---------------------------------------------------------------- micro-batching


class Batcher:
    def __init__(self, model):
        self.model = model
        self.queue: asyncio.Queue = asyncio.Queue()
        self.gpu = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gpu")  # ทีละ batch
        self.task: asyncio.Task | None = None
        self.stats = Counter()
        self.hist = Counter()
        self.lock = threading.Lock()

    def start(self):
        self.task = asyncio.get_running_loop().create_task(self._run())

    async def submit(self, item):
        fut = asyncio.get_running_loop().create_future()
        await self.queue.put((item, fut))
        return await fut

    async def _collect(self):
        batch = [await self.queue.get()]
        if MAX_BATCH > 1:
            loop = asyncio.get_running_loop()
            deadline = loop.time() + BATCH_WAIT_S
            while len(batch) < MAX_BATCH:
                if not self.queue.empty():
                    batch.append(self.queue.get_nowait())
                    continue
                remaining = deadline - loop.time()
                if remaining <= 0:
                    break
                try:
                    batch.append(await asyncio.wait_for(self.queue.get(), remaining))
                except asyncio.TimeoutError:
                    break
        return batch

    async def _run(self):
        loop = asyncio.get_running_loop()
        while True:
            batch = await self._collect()
            live = [(it, f) for it, f in batch if not f.cancelled()]
            if not live:
                continue
            t0 = time.perf_counter()
            try:
                results = await loop.run_in_executor(self.gpu, self.model.infer, [it for it, _ in live])
            except Exception as e:  # noqa: BLE001 ให้ทุกคำขอใน batch ได้ 500
                for _, f in live:
                    if not f.done():
                        f.set_exception(e)
                self.stats["batch_errors"] += 1
                continue
            dt = time.perf_counter() - t0
            self.stats["batches"] += 1
            self.stats["images"] += len(live)
            self.stats["infer_ms_total"] += int(dt * 1000)
            self.hist[len(live)] += 1
            for (_, f), r in zip(live, results):
                if not f.done():
                    f.set_result((r, len(live)))


STATE: dict = {"ready": False, "error": None, "batcher": None}


async def _load():
    loop = asyncio.get_running_loop()
    try:
        model = FakeModel() if FAKE else await loop.run_in_executor(None, YoloModel)
        await loop.run_in_executor(None, model.warmup)
        b = Batcher(model)
        b.start()
        STATE["batcher"] = b
        STATE["ready"] = True
    except Exception as e:  # noqa: BLE001
        STATE["error"] = f"{type(e).__name__}: {e}"
        raise


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await _load()
    yield


app = FastAPI(title="CoolerCheck YOLO11s serving", lifespan=lifespan, docs_url=None, redoc_url=None)


@app.get("/healthz")
async def healthz():
    body = {"status": "ok" if STATE["ready"] else "loading", "instance": INSTANCE,
            "gpu": os.environ.get("CUDA_VISIBLE_DEVICES", ""), "fake_model": FAKE,
            "max_batch": MAX_BATCH, "batch_wait_ms": BATCH_WAIT_S * 1000,
            "conf_threshold": CONF_THRESHOLD, "imgsz": IMGSZ}
    if STATE["error"]:
        body["error"] = STATE["error"]
    return JSONResponse(body, status_code=200 if STATE["ready"] else 503)


@app.get("/stats")
async def stats():
    b: Batcher | None = STATE["batcher"]
    if b is None:
        return JSONResponse({"ready": False}, status_code=503)
    s = dict(b.stats)
    s["avg_batch"] = round(s.get("images", 0) / s["batches"], 3) if s.get("batches") else 0
    s["batch_hist"] = {str(k): v for k, v in sorted(b.hist.items())}
    s["queue"] = b.queue.qsize()
    return s


@app.post("/v1/detect")
async def detect(request: Request):
    b: Batcher | None = STATE["batcher"]
    if not STATE["ready"] or b is None:
        return JSONResponse({"error": "model loading"}, status_code=503)
    data = await request.body()
    if not data:
        return JSONResponse({"error": "empty body"}, status_code=400)
    item_name = unquote(request.headers.get("x-item-name", ""))
    try:
        item = b.model.prepare(data, item_name) if FAKE else \
            await asyncio.get_running_loop().run_in_executor(None, b.model.prepare, data, item_name)
    except BadImage as e:
        return JSONResponse({"error": f"bad image: {e}"}, status_code=400)
    try:
        boxes, bs = await b.submit(item)
    except Exception as e:  # noqa: BLE001
        return JSONResponse({"error": f"inference failed: {type(e).__name__}"}, status_code=500)
    return JSONResponse({"boxes": boxes, "conf_threshold": CONF_THRESHOLD, "imgsz": IMGSZ},
                        headers={"X-Batch-Size": str(bs), "X-Instance": INSTANCE})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT, log_level=os.environ.get("LOG_LEVEL", "warning"),
                access_log=False, timeout_keep_alive=75)
