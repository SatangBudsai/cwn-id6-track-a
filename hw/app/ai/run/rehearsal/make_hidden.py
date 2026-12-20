#!/usr/bin/env python3
"""ชุดวัดผลลับสังเคราะห์สำหรับการซ้อม: ภาพ 1920×1080 JPG ชื่อ id สุ่ม 8 ตัว + manifest.csv (id,sha256) + truth.csv

truth.csv (id,cola,fanta,sprite) ใช้ตอนซ้อมเท่านั้น และเก็บไว้นอก hidden_eval/ (ของจริงไม่มีเฉลย)
"""
import argparse
import csv
import hashlib
import random
from pathlib import Path

from PIL import Image, ImageDraw


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--truth", type=Path, required=True)
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    rows, truth = [], []
    colours = [(200, 20, 30), (250, 140, 10), (30, 170, 60)]
    for _ in range(a.n):
        iid = "".join(rng.choice("0123456789abcdef") for _ in range(8))
        im = Image.new("RGB", (1920, 1080), (rng.randint(140, 190),) * 3)
        dr = ImageDraw.Draw(im)
        cnt = [0, 0, 0]
        for shelf in range(3):
            y = 60 + shelf * 340
            dr.rectangle([0, y + 300, 1920, y + 312], fill=(80, 80, 80))
            for s in range(rng.randint(0, 9)):
                c = rng.randrange(3)
                cnt[c] += 1
                x = 40 + s * 200
                dr.rounded_rectangle([x, y + 60, x + 110, y + 300], radius=20, fill=colours[c])
        p = a.out / f"{iid}.jpg"
        im.save(p, quality=85)
        rows.append({"id": iid, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        truth.append({"id": iid, "cola": cnt[0], "fanta": cnt[1], "sprite": cnt[2]})
    with open(a.out / "manifest.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "sha256"])
        w.writeheader()
        w.writerows(rows)
    with open(a.truth, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "cola", "fanta", "sprite"])
        w.writeheader()
        w.writerows(truth)
    print(f"hidden_eval สังเคราะห์ {a.n} ภาพ → {a.out} · truth → {a.truth}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
