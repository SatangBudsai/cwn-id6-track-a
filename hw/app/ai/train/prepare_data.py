#!/usr/bin/env python3
"""B09 · M1 (phase `setup`): download soda-bottles v4, drop the Test Set, build train/val, write split.json + DATA-CARD.md.

Real run (rented GPU box):
    export NONCE=<12 chars> ROBOFLOW_API_KEY=...        # key is read from env only, never logged
    python3 ai/train/prepare_data.py --work ~/cc-work --out ../results/train
Already-downloaded export (folder with train/ valid/ [test/] data.yaml):
    python3 ai/train/prepare_data.py --src /path/to/export
Smoke (synthetic tiny dataset, no network):
    python3 ai/train/prepare_data.py --smoke --work /tmp/cc-smoke --out /tmp/cc-smoke/results

Test Set policy (PROBLEM §2): test/ is never used. From a zip it is never extracted; from --src it is
deleted right away. Only the sha256 of test images is computed (in memory) so split.json can be checked
for byte-identical duplicates (K6); such duplicates are dropped from train/val and reported.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C  # noqa: E402

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
RF_WORKSPACE, RF_PROJECT, RF_VERSION, RF_FORMAT = "roboflow-100", "soda-bottles", 4, "yolov8"
SPLITS = {"train": "train", "val": "valid"}  # our name → folder name in the export


# ---------------------------------------------------------------- download
def download_roboflow(raw_dir: Path) -> tuple[Path, set[str]]:
    key = os.environ.get("ROBOFLOW_API_KEY")
    if not key:
        raise SystemExit("ROBOFLOW_API_KEY not set (or use --src / --smoke)")
    api = f"https://api.roboflow.com/{RF_WORKSPACE}/{RF_PROJECT}/{RF_VERSION}/{RF_FORMAT}?api_key={key}"
    print(f"[prepare] requesting export {RF_WORKSPACE}/{RF_PROJECT}/{RF_VERSION} ({RF_FORMAT}) …", flush=True)
    with urllib.request.urlopen(api, timeout=120) as r:
        meta = json.load(r)
    link = meta.get("export", {}).get("link")
    if not link:
        raise SystemExit("Roboflow did not return an export link (check key / dataset access)")
    raw_dir.mkdir(parents=True, exist_ok=True)
    zpath = raw_dir / "soda-bottles.zip"
    print("[prepare] downloading zip (~635 MB) …", flush=True)
    with urllib.request.urlopen(link, timeout=600) as r, open(zpath, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 22)
    return extract_without_test(zpath, raw_dir / "export")


def extract_without_test(zpath: Path, dest: Path) -> tuple[Path, set[str]]:
    """Extract everything except test/; hash test images in memory only; delete the zip."""
    if dest.exists():
        shutil.rmtree(dest)
    test_hashes: set[str] = set()
    with zipfile.ZipFile(zpath) as z:
        for info in z.infolist():
            parts = Path(info.filename).parts
            if parts and parts[0] == "test":
                if Path(info.filename).suffix.lower() in IMG_EXT:
                    test_hashes.add(hashlib.sha256(z.read(info)).hexdigest())
                continue
            z.extract(info, dest)
    zpath.unlink()
    print(f"[prepare] extracted (test/ skipped, {len(test_hashes)} test image hashes kept in memory), zip removed")
    return dest, test_hashes


def drop_test_dir(src: Path) -> set[str]:
    test = src / "test"
    hashes: set[str] = set()
    if test.exists():
        for p in (test / "images").glob("*") if (test / "images").exists() else test.rglob("*"):
            if p.suffix.lower() in IMG_EXT:
                hashes.add(C.sha256_file(p))
        shutil.rmtree(test)
        print(f"[prepare] deleted {test} ({len(hashes)} images hashed for overlap check only)")
    return hashes


# ---------------------------------------------------------------- smoke data
def make_smoke(src: Path, seed: int, n_train: int = 24, n_val: int = 16, n_test: int = 4) -> None:
    """Synthetic 'fridge' images: coloured bottles (red=coca-cola, orange=fanta, green=sprite) on shelves."""
    import random
    from PIL import Image, ImageDraw

    rng = random.Random(seed)
    colours = [(200, 20, 30), (250, 140, 10), (30, 170, 60)]
    if src.exists():
        shutil.rmtree(src)
    W, H = 640, 360
    for split, n in (("train", n_train), ("valid", n_val), ("test", n_test)):
        (src / split / "images").mkdir(parents=True)
        (src / split / "labels").mkdir(parents=True)
        for i in range(n):
            im = Image.new("RGB", (W, H), (rng.randint(150, 190),) * 3)
            dr = ImageDraw.Draw(im)
            lines = []
            full = split == "train" and rng.random() < 0.7
            for shelf in range(3):
                y1 = 20 + shelf * 115
                dr.rectangle([0, y1 + 95, W, y1 + 100], fill=(90, 90, 90))
                slots = rng.randint(6, 10) if full else rng.randint(0, 5)
                for s in range(slots):
                    c = rng.randrange(3)
                    x1 = 10 + s * 62 + rng.randint(0, 6)
                    bw, bh = 40, rng.randint(70, 90)
                    by1 = y1 + 95 - bh
                    dr.rounded_rectangle([x1, by1, x1 + bw, y1 + 95], radius=8, fill=colours[c])
                    dr.rectangle([x1 + 12, by1 - 10, x1 + 28, by1], fill=(240, 240, 240))
                    cx, cy = (x1 + bw / 2) / W, (by1 - 10 + (y1 + 95)) / 2 / H
                    lines.append(f"{c} {cx:.6f} {cy:.6f} {bw / W:.6f} {(bh + 10) / H:.6f}")
            stem = f"smk_{split}_{i:03d}_jpg.rf.{hashlib.md5(f'{seed}{split}{i}'.encode()).hexdigest()[:8]}"
            im.save(src / split / "images" / f"{stem}.jpg", quality=90)
            (src / split / "labels" / f"{stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))
    (src / "data.yaml").write_text(
        "train: ../train/images\nval: ../valid/images\ntest: ../test/images\n\nnc: 3\n"
        "names: ['coca-cola', 'fanta', 'sprite']\n")


# ---------------------------------------------------------------- build dataset
def load_names(data_yaml: Path) -> list[str]:
    import yaml
    d = yaml.safe_load(data_yaml.read_text())
    names = d["names"]
    if isinstance(names, dict):
        names = [names[k] for k in sorted(names, key=int)]
    return [str(n).strip() for n in names]


def label_to_canonical(line: str, remap: dict[int, int]) -> str | None:
    p = line.split()
    if len(p) < 5:
        return None
    cls = remap.get(int(float(p[0])))
    if cls is None:
        return None
    v = [float(x) for x in p[1:]]
    if len(v) > 4:  # polygon → bbox
        xs, ys = v[0::2], v[1::2]
        x1, x2, y1, y2 = min(xs), max(xs), min(ys), max(ys)
        v = [(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1]
    return f"{cls} " + " ".join(f"{x:.6f}" for x in v)


def build(src: Path, ds: Path, forbidden: dict[str, str]) -> dict:
    """Copy train/valid into ds/{train,val} with canonical class ids. Returns stats per split."""
    names = load_names(src / "data.yaml")
    remap, unknown = {}, []
    for i, n in enumerate(names):
        if n in C.RAW_NAMES:
            remap[i] = C.RAW_NAMES.index(n)
        else:
            unknown.append(n)
    missing = [n for n in C.RAW_NAMES if n not in names]
    if missing:
        raise SystemExit(f"data.yaml names {names} lack {missing}")
    if ds.exists():
        shutil.rmtree(ds)
    stats: dict = {"source_names": names, "remap": remap, "ignored_names": unknown}
    seen_ids: set[str] = set()
    for split, folder in SPLITS.items():
        (ds / split / "images").mkdir(parents=True)
        (ds / split / "labels").mkdir(parents=True)
        items, dropped = [], []
        boxes = Counter()
        img_with = Counter()
        status = Counter()
        sizes = Counter()
        dropped_labels = 0
        for img in sorted((src / folder / "images").iterdir()):
            if img.suffix.lower() not in IMG_EXT:
                continue
            sha = C.sha256_file(img)
            if sha in forbidden:
                dropped.append({"file": img.name, "reason": forbidden[sha]})
                continue
            iid = img.stem
            if iid in seen_ids:
                raise SystemExit(f"duplicate id {iid}")
            seen_ids.add(iid)
            lab = src / folder / "labels" / f"{img.stem}.txt"
            out_lines = []
            if lab.exists():
                for ln in lab.read_text().splitlines():
                    if not ln.strip():
                        continue
                    o = label_to_canonical(ln, remap)
                    if o is None:
                        dropped_labels += 1
                    else:
                        out_lines.append(o)
            counts = Counter(int(l.split()[0]) for l in out_lines)
            truth = {C.ANSWER_KEYS[i]: counts.get(i, 0) for i in range(3)}
            for k, v in truth.items():
                boxes[k] += v
                img_with[k] += v > 0
            status[C.status_of(truth)] += 1
            shutil.copy2(img, ds / split / "images" / img.name)
            (ds / split / "labels" / f"{img.stem}.txt").write_text("\n".join(out_lines) + ("\n" if out_lines else ""))
            try:
                from PIL import Image
                with Image.open(img) as im:
                    sizes[f"{im.width}x{im.height}"] += 1
            except Exception:  # noqa: BLE001
                sizes["unreadable"] += 1
            items.append({"id": iid, "sha256": sha, "file": img.name, "truth": truth})
        stats[split] = {"items": items, "boxes": dict(boxes), "images_with": dict(img_with),
                        "status": dict(status), "sizes": dict(sizes), "dropped": dropped,
                        "dropped_labels": dropped_labels}
    return stats


def write_data_yaml(ds: Path, out: Path) -> Path:
    body = ("# CoolerCheck · soda-bottles v4 (Roboflow 100, CC BY 4.0) · class ids remapped by NAME (PROBLEM §2)\n"
            "# answer keys: 0 coca-cola → cola · 1 fanta → fanta · 2 sprite → sprite · Test Set removed (not used)\n"
            f"path: {ds}\ntrain: train/images\nval: val/images\n\nnc: 3\n"
            "names:\n  0: coca-cola\n  1: fanta\n  2: sprite\n")
    (ds / "data.yaml").write_text(body)
    out.mkdir(parents=True, exist_ok=True)
    (out / "data.yaml").write_text(body.replace(f"path: {ds}", "path: <data-dir>/dataset"))
    return ds / "data.yaml"


def write_data_card(out: Path, stats: dict, tag: str, seed: int, smoke: bool, n_test_hashed: int,
                    source: str, exclude_manifest: str | None) -> None:
    def row(split):
        s = stats[split]
        n = len(s["items"])
        b = s["boxes"]
        tot = sum(b.get(k, 0) for k in C.ANSWER_KEYS)
        return n, b, tot

    lines = [f"# DATA-CARD · CoolerCheck · `{tag}`", ""]
    if smoke:
        lines += ["> **SMOKE** — synthetic images generated by `prepare_data.py --smoke`; not the real dataset.", ""]
    lines += [
        "| เรื่อง | ค่า |", "|---|---|",
        f"| Dataset | `soda-bottles` v4 · Roboflow 100 · CC BY 4.0 · source: {source} |",
        f"| seed (`SEED` จาก NONCE) | `{seed}` |",
        "| ชุดที่ใช้ | Training Set ทั้งหมด → `train` · Validation Set ทั้งหมด → `val` (เลือก checkpoint และ `conf_threshold`) |",
        f"| Test Set | **ไม่ใช้** · ลบทันทีหลังดาวน์โหลด (zip: ไม่แตกไฟล์ test/ เลย) · คำนวณเฉพาะ sha256 ของภาพ {n_test_hashed} ภาพในหน่วยความจำเพื่อตรวจภาพซ้ำ (K6) |",
        f"| ชุดวัดผลลับที่ใช้กันซ้ำ | {('`' + exclude_manifest + '`') if exclude_manifest else 'ยังไม่ได้ให้ (--exclude-manifest)'} |",
        f"| ชื่อคลาสใน data.yaml ต้นฉบับ | `{stats['source_names']}` → จับคู่ด้วยชื่อ: coca-cola→0 (`cola`) · fanta→1 · sprite→2 |",
        "", "## จำนวนภาพและกรอบแยกตามคลาส", "",
        "| split | ภาพ | ที่ไฟล์โจทย์กำหนด | กรอบ cola | กรอบ fanta | กรอบ sprite | กรอบรวม | เฉลี่ยขวด/ภาพ | ภาพที่มี cola | มี fanta | มี sprite |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for split in ("train", "val"):
        n, b, tot = row(split)
        iw = stats[split]["images_with"]
        avg = f"{tot / n:.1f}" if n else "—"
        exp = C.EXPECTED_COUNTS[split]
        flag = "" if n == exp or smoke else " ⚠️"
        lines.append(f"| {split} | {n}{flag} | {exp} | {b.get('cola', 0)} | {b.get('fanta', 0)} | {b.get('sprite', 0)} | "
                     f"{tot} | {avg} | {iw.get('cola', 0)} | {iw.get('fanta', 0)} | {iw.get('sprite', 0)} |")
    lines += ["", "## การกระจายสถานะจากเฉลย (R1–R4 + G7)", "",
              "| split | OK | WARN | ALERT | INVALID |", "|---|---|---|---|---|"]
    for split in ("train", "val"):
        s = stats[split]["status"]
        n = len(stats[split]["items"]) or 1
        lines.append(f"| {split} | " + " | ".join(f"{s.get(k, 0)} ({s.get(k, 0) * 100 / n:.1f}%)"
                                                for k in ("OK", "WARN", "ALERT", "INVALID")) + " |")
    lines += ["", "ภาพ train ส่วนใหญ่เป็นตู้เต็ม ส่วน val มีตู้ที่ของเหลือน้อยมากกว่า (distribution shift) "
              "จึงเลือก checkpoint และ `conf_threshold` ด้วย `status_agreement` บน val ไม่ใช่ mAP", "",
              "## ขนาดภาพ", ""]
    for split in ("train", "val"):
        lines.append(f"- {split}: " + ", ".join(f"{k} × {v}" for k, v in sorted(stats[split]["sizes"].items())))
    lines += ["", "## รายการที่ตัดออก", ""]
    for split in ("train", "val"):
        d = stats[split]["dropped"]
        lines.append(f"- {split}: {len(d)} ภาพที่ sha256 ตรงกับ Test Set/ชุดวัดผลลับ"
                     + (": " + ", ".join(f"`{x['file']}` ({x['reason']})" for x in d[:20]) if d else "")
                     + f" · label ที่ไม่ใช่ 3 คลาส {stats[split]['dropped_labels']} บรรทัด")
    if stats["ignored_names"]:
        lines.append(f"- ชื่อคลาสที่ไม่ใช้: `{stats['ignored_names']}`")
    lines += ["", "รายการและ sha256 ของทุกภาพอยู่ใน `split.json` · ตัวเลขทั้งหมดสร้างโดย `ai/train/prepare_data.py`", ""]
    (out / "DATA-CARD.md").write_text("\n".join(lines), encoding="utf-8")


def load_forbidden(test_hashes: set[str], manifest: str | None) -> dict[str, str]:
    forb = {h: "test-set" for h in test_hashes}
    if manifest:
        with open(manifest, newline="") as f:
            for r in csv.DictReader(f):
                if r.get("sha256"):
                    forb[r["sha256"].strip().lower()] = "hidden-eval"
    return forb


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--work", type=Path, default=C.DEFAULT_WORK, help="data/work dir (not committed)")
    ap.add_argument("--out", type=Path, default=C.DEFAULT_OUT, help="results/train dir")
    ap.add_argument("--src", type=Path, help="existing extracted export (train/ valid/ [test/] data.yaml)")
    ap.add_argument("--exclude-manifest", help="hidden_eval/manifest.csv (id,sha256) to keep out of split.json")
    ap.add_argument("--nonce")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--allow-count-mismatch", action="store_true")
    a = ap.parse_args(argv)

    tag = C.get_tag()
    nonce, nsrc = C.resolve_nonce(a.nonce, a.smoke, tag)
    seed = C.seed_from_nonce(nonce)
    C.seed_everything(seed)
    work = a.work.expanduser().resolve()
    out = a.out.expanduser().resolve()

    if a.smoke:
        src = work / "raw" / "export"
        make_smoke(src, seed)
        source = "synthetic (smoke)"
        test_hashes = drop_test_dir(src)
    elif a.src:
        src = a.src.expanduser().resolve()
        source = f"local export {src.name}"
        test_hashes = drop_test_dir(src)
    else:
        src, test_hashes = download_roboflow(work / "raw")
        source = f"Roboflow API {RF_WORKSPACE}/{RF_PROJECT}/{RF_VERSION} ({RF_FORMAT})"
    assert not (src / "test").exists(), "test/ must not exist after prepare"

    forbidden = load_forbidden(test_hashes, a.exclude_manifest)
    ds = work / "dataset"
    stats = build(src, ds, forbidden)
    data_yaml = write_data_yaml(ds, out)

    counts = {s: len(stats[s]["items"]) for s in ("train", "val")}
    if not a.smoke and counts != C.EXPECTED_COUNTS:
        msg = f"split counts {counts} != expected {C.EXPECTED_COUNTS}"
        if not a.allow_count_mismatch:
            raise SystemExit(msg + " (use --allow-count-mismatch to continue)")
        print("[prepare] WARNING " + msg)

    split = {s: [{"id": it["id"], "sha256": it["sha256"]} for it in stats[s]["items"]] for s in ("train", "val")}
    C.write_json(out / "split.json", split)
    # truth per val id → used by eval_val.py (work dir, not part of the submission)
    C.write_json(ds / "val_truth.json", {it["id"]: {"file": it["file"], "truth": it["truth"]} for it in stats["val"]["items"]})
    write_data_card(out, stats, tag, seed, a.smoke, len(test_hashes), source, a.exclude_manifest)
    print(f"[prepare] tag={tag} seed={seed} (nonce {nsrc}) train={counts['train']} val={counts['val']} → {out}")
    return {"data_yaml": str(data_yaml), "dataset": str(ds), "counts": counts, "seed": seed}


if __name__ == "__main__":
    main()
