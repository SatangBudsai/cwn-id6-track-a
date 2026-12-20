#!/usr/bin/env python3
"""ตัวแทน capture.py ตอนซ้อม (ไม่มีเบราว์เซอร์ใน container): ทุก 20 วินาทีแบบเวลาคงที่ t0 + k × 20 s
ถ้า PHASE เป็น train/eval จะวาดภาพ 1280×720 (นาฬิกา UTC · phase · loss ล่าสุด · ความคืบหน้า eval) เป็น JPEG q70
แล้วเขียนแบบ temp + rename ลง <live>/timelapse/frames/<phase>_NNNN.jpg (เวลาไฟล์ = เวลาจับ)
"""
import argparse
import csv
import datetime as dt
import os
import time
from pathlib import Path

from PIL import Image, ImageDraw


def last_row(p: Path):
    try:
        with open(p, newline="") as f:
            rows = list(csv.DictReader(f))
        return rows[-1] if rows else None
    except OSError:
        return None


def lines(p: Path) -> int:
    try:
        return sum(1 for _ in open(p))
    except OSError:
        return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--hw-root", type=Path, required=True)
    ap.add_argument("--live", type=Path, required=True)
    ap.add_argument("--interval", type=float, default=20.0)
    a = ap.parse_args()
    frames = a.live / "timelapse" / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    k = 0
    while True:
        k += 1
        time.sleep(max(0.0, t0 + k * a.interval - time.time()))
        try:
            ph = (a.hw_root / "PHASE").read_text().strip()
        except OSError:
            continue
        if ph not in ("train", "eval"):
            continue
        n = len(list(frames.glob(f"{ph}_*.jpg"))) + 1
        im = Image.new("RGB", (1280, 720), (18, 20, 24))
        d = ImageDraw.Draw(im)
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        d.text((20, 15), f"CoolerCheck rehearsal dashboard · {now} · phase {ph} · nonce {os.environ.get('NONCE', '')}", fill=(230, 230, 230))
        tr = last_row(a.hw_root / "results" / "train" / "train-log.csv")
        if tr:
            d.text((20, 380), f"step {tr['step']} epoch {tr['epoch']} train_loss {tr['train_loss']}", fill=(120, 180, 255))
        q = a.hw_root / "results" / "quality"
        d.text((660, 380), f"eval baseline {lines(q / 'baseline_predictions.jsonl')} · trained {lines(q / 'predictions.jsonl')}", fill=(255, 170, 90))
        tmp = frames / f".{ph}_{n:04d}.tmp.jpg"
        im.save(tmp, "JPEG", quality=70)
        os.replace(tmp, frames / f"{ph}_{n:04d}.jpg")


if __name__ == "__main__":
    raise SystemExit(main())
