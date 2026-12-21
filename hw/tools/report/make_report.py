#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CoolerCheck · สร้างรายงานจากไฟล์ผลดิบ (แทร็ก A · hw-6a-6ne9uh)

อ่านไฟล์ผลจริงใน hw/results/ แล้วสร้าง
  hw/results/train/COMPARE.md      Baseline เทียบโมเดลที่เทรน (validation) · loss/metric · Overfitting · ชุดลับที่ตอบผิด
  hw/results/serving/SERVING.md    ความจุ 3 แบบ · อัตราส่วน · p95 · throughput · error · ค่าที่ตั้งจริง · Failover · คอขวด
  hw/DELIVERY.md                   หน้าสรุปผู้บริหาร + US→Req→TC→ผล + สิ่งที่ยังไม่ผ่าน + ต้นทุน + หลักฐาน
  hw/evidence/charts/*.png         กราฟทั้งหมด (ชุดสีเดียว · ตาบอดสีแยกได้ · พื้นทึบ)

หลักการ
  * ตัวเลขทุกตัวในเอกสารและกราฟคำนวณจากไฟล์ผลที่อ่านตอนรัน ไม่มีตัวเลขพิมพ์มือ
    (ค่าคงที่เดียวที่มีในสคริปต์คือเกณฑ์จากโจทย์: 80.0 · 5.0 · 60 นาที · ≥10 epoch · SLO สำรอง)
  * ถ้าไฟล์ผลที่ต้องใช้ยังไม่มี สคริปต์หยุดทันที (exit 2) พร้อมรายชื่อไฟล์ที่ขาด และไม่เขียนอะไรเลย
  * ไม่แก้ไฟล์ใดใน hw/results ที่เครื่องเช่าสร้าง · เขียนเฉพาะ COMPARE.md · SERVING.md · DELIVERY.md · charts
  * ชุดลับ: ไม่รู้เฉลย จึงไม่เดาว่าข้อไหนผิด · รายการ id ที่ตอบผิดมาจากไฟล์ JSON ที่คนตรวจด้วยตาเติมเอง

ใช้:
  python3 hw/tools/report/make_report.py                 # ใช้ hw/ ที่สคริปต์อยู่
  python3 hw/tools/report/make_report.py --hw /path/hw   # ชี้ hw/ อื่น (เช่นโฟลเดอร์ทดสอบใน /tmp)
  python3 hw/tools/report/make_report.py --check         # ตรวจว่าไฟล์ครบหรือไม่ แล้วจบ (ไม่เขียนอะไร)
ต้องมี: python3 · matplotlib · numpy  (pip install -r hw/tools/report/requirements.txt)
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import gzip
import json
import math
import re
import sys
from collections import Counter, OrderedDict
from fractions import Fraction
from pathlib import Path

# ---------------------------------------------------------------- ค่าคงที่จากโจทย์ (ไม่ใช่ผลวัด)
TAG_FALLBACK = "hw-6a-6ne9uh"
CONFIGS = ("c1", "c2", "c3")
CONFIG_NAME = {"c1": "แบบที่ 1 (c1) · 1 process · ทีละรูป",
               "c2": "แบบที่ 2 (c2) · 1 process · micro-batching",
               "c3": "แบบที่ 3 (c3) · 2 GPU · least_conn"}
CONFIG_SHORT = {"c1": "c1 ทีละรูป", "c2": "c2 micro-batch", "c3": "c3 สอง GPU"}
STATUSES = ("OK", "WARN", "ALERT", "INVALID")
ANSWER_KEYS = ("cola", "fanta", "sprite")
CLASS_TH = {"cola": "โค้ก (cola)", "fanta": "แฟนต้า (fanta)", "sprite": "สไปรท์ (sprite)"}
VAL_EXPECT_M = 486                  # PROBLEM §2 Validation Set
HIDDEN_EXPECT_M = 200               # PROBLEM §2 ชุดวัดผลลับ
TARGET_STATUS_AGREEMENT = Fraction(800, 10)   # PROBLEM §7 ≥ 80.0 (ชุดลับ)
TARGET_DELTA = Fraction(50, 10)               # PROBLEM §7 ≥ 5.0 เหนือ Baseline
TRAIN_MAX_SECONDS = 3600                      # PROBLEM §3 ≤ 60 นาที
MIN_EPOCHS = 10                               # PROBLEM §3 ≥ 10 epoch
SLO_P95_MS_FALLBACK = 1000                    # PROBLEM §8 (ใช้เมื่อ summary.json ไม่มีช่อง slo)
SLO_ERR_PCT_FALLBACK = 1
HIDDEN_IDS_MIN, HIDDEN_IDS_MAX = 3, 10        # README_hw M4b
BASELINE_EPOCH = 3

# ชุดสีเดียวทั้งชุด (ตรวจด้วย validate_palette.js: ผ่านทุกข้อ · ตาบอดสีแยกได้ · มีป้ายตัวเลขทุกจุดเสริม)
C_BLUE = "#2a78d6"
C_ORANGE = "#eb6834"
C_AQUA = "#199e70"
C_VIOLET = "#6250d6"
C_RED = "#e34948"
C_GRAY = "#6b6a66"
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK2 = "#52514e"
GRID = "#e3e2dd"
MODEL_COLOR = {"truth": C_GRAY, "baseline": C_ORANGE, "trained": C_BLUE}
MODEL_LABEL = {"truth": "เฉลย (truth)", "baseline": "Baseline (จบ epoch 3)", "trained": "โมเดลที่เทรน (best.pt)"}
CONFIG_COLOR = {"c1": C_VIOLET, "c2": C_AQUA, "c3": C_BLUE}
CONFIG_MARK = {"c1": "o", "c2": "s", "c3": "^"}
WIN_COLOR = [C_GRAY, C_GRAY, C_BLUE]   # ช่วง [40,90) คือช่วงตัดสิน
PRIORITY_ORDER = {"Must": 0, "Should": 1, "Could": 2}

PASS, FAIL, PEND = "PASS", "FAIL", "PEND"
ICON = {PASS: "✅", FAIL: "❌", PEND: "⏳"}
WORD = {PASS: "ผ่าน", FAIL: "ไม่ผ่าน", PEND: "รอยืนยัน"}


# ================================================================= ตัวช่วยทั่วไป
class Missing(Exception):
    pass


def ms(s):
    """ISO 8601 → มิลลิวินาทีตั้งแต่ epoch (จำนวนเต็ม) · None → None"""
    if s is None:
        return None
    t = str(s).strip()
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    d = _dt.datetime.fromisoformat(t)
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    delta = d - _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8-sig")


def read_json(p: Path):
    return json.loads(read_text(p))


def open_text(p: Path):
    if p.suffix == ".gz":
        return gzip.open(p, "rt", encoding="utf-8")
    return open(p, "r", encoding="utf-8-sig")


def read_jsonl(p: Path, contains: str | None = None) -> list[dict]:
    rows = []
    with open_text(p) as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            if contains is not None and contains not in line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"[make_report] WARN {p.name}:{i} ไม่ใช่ JSON (ข้าม)", file=sys.stderr)
    return rows


def read_csv(p: Path) -> list[dict]:
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def tenths_round(num, den) -> int | None:
    """num ÷ den × 100 ปัดครึ่งขึ้นเหลือทศนิยม 1 ตำแหน่ง คืนเป็นจำนวนเต็มหน่วย 0.1 (ไม่ใช้ float)"""
    if den == 0:
        return None
    q = Fraction(num) * 100 / Fraction(den)
    return math.floor(q * 10 + Fraction(1, 2))


def fmt_tenths(t) -> str:
    if t is None:
        return "NA"
    sign = "-" if t < 0 else ""
    t = abs(t)
    return f"{sign}{t // 10}.{t % 10}"


def fmt_signed_tenths(t) -> str:
    if t is None:
        return "NA"
    return ("+" if t > 0 else "") + fmt_tenths(t)


def frac_dp(x: Fraction, dp: int) -> str:
    """ปัดครึ่งขึ้นเป็นทศนิยม dp ตำแหน่ง (x ≥ 0)"""
    k = 10 ** dp
    v = math.floor(Fraction(x) * k + Fraction(1, 2))
    return f"{v // k}.{str(v % k).zfill(dp)}" if dp else str(v)


def num(x, dp=None):
    """จัดรูปเลขจากไฟล์ผล: จำนวนเต็มมีจุลภาค · ทศนิยมตาม dp (ปัดครึ่งขึ้น)"""
    if x is None:
        return "—"
    if isinstance(x, bool):
        return str(x)
    if dp is None:
        return f"{x:,}"
    return frac_dp(Fraction(str(x)), dp)


def cell(x) -> str:
    s = str(x).replace("\n", " ").replace("|", "\\|")
    return s.strip()


def md_table(headers, rows, align=None) -> str:
    out = ["| " + " | ".join(cell(h) for h in headers) + " |"]
    al = align or ["---"] * len(headers)
    out.append("| " + " | ".join(al) + " |")
    for r in rows:
        out.append("| " + " | ".join(cell(c) for c in r) + " |")
    return "\n".join(out)


def split_row(line: str) -> list[str]:
    """แยกเซลล์ของแถวตาราง markdown (เคารพ \\| และ backtick)"""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells, cur, tick, i = [], [], False, 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur.append("|")
            i += 2
            continue
        if ch == "`":
            tick = not tick
        if ch == "|" and not tick:
            cells.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
        i += 1
    cells.append("".join(cur).strip())
    return cells


def parse_tables(text: str) -> list[tuple[list[str], list[list[str]], int]]:
    """คืน [(หัวตาราง, แถว, เลขบรรทัดเริ่ม)] ของทุกตาราง markdown ในข้อความ"""
    lines = text.splitlines()
    out, i = [], 0
    sep = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
    while i < len(lines) - 1:
        if lines[i].lstrip().startswith("|") and sep.match(lines[i + 1]):
            header = split_row(lines[i])
            j, rows = i + 2, []
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                if not sep.match(lines[j]):
                    rows.append(split_row(lines[j]))
                j += 1
            out.append((header, rows, i + 1))
            i = j
        else:
            i += 1
    return out


def col(header: list[str], *keys) -> int | None:
    for k in keys:
        for i, h in enumerate(header):
            if k in h:
                return i
    return None


def strip_md(s: str) -> str:
    """ตัด backtick และ ** ออก (ไม่ตัด _ เพราะอยู่ในชื่อไฟล์ เช่น baseline_predictions.jsonl)"""
    return s.replace("`", "").replace("**", "").strip()


def short(s: str, n=230) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def rel(from_dir: Path, target: Path) -> str:
    import os
    return os.path.relpath(target, from_dir).replace("\\", "/")


# ================================================================= ตรวจไฟล์ที่ต้องมี
def required_files(hw: Path) -> list[tuple[Path, str]]:
    r = hw / "results"
    req = [
        (r / "train" / "val_predictions.jsonl", "ผลทำนายบน validation (Baseline + โมเดลที่เทรน) พร้อมเฉลย"),
        (r / "train" / "train-config.json", "ค่าที่ใช้เทรน"),
        (r / "train" / "train-log.csv", "ล็อก train_loss ต่อ step"),
        (r / "train" / "val-log.csv", "ล็อก val_loss / val_metric ต่อ epoch"),
        (r / "train" / "model-card.json", "ข้อมูลโมเดล (train_seconds · best_epoch)"),
        (r / "quality" / "manifest.csv", "รายการชุดวัดผลลับ"),
        (r / "quality" / "predictions.jsonl", "ผลโมเดลที่เทรนบนชุดลับ"),
        (r / "quality" / "baseline_predictions.jsonl", "ผล Baseline บนชุดลับ"),
        (r / "serving" / "summary.json", "สรุปผล Serving"),
        (r / "serving" / "failover_timeline.json", "เวลา Failover"),
        (r / "serving" / "nginx.conf", "ค่า NGINX ของแบบที่ 3 (ค่าที่ตั้งจริง)"),
        (r / "serving" / "nginx_c1.conf", "ค่า NGINX ของแบบที่ 1"),
        (r / "serving" / "nginx_c2.conf", "ค่า NGINX ของแบบที่ 2"),
        (r / "cost.md", "ต้นทุน"),
        (hw / "docs" / "REQUIREMENTS.md", "User Story → Requirement"),
        (hw / "test" / "TEST-PLAN.md", "Traceability และ Exit Criteria"),
        (hw / "test" / "TEST-REPORT.md", "ผลรัน Test Case"),
    ]
    raw = r / "serving" / "loadgen_raw.jsonl"
    if not raw.exists() and (r / "serving" / "loadgen_raw.jsonl.gz").exists():
        raw = r / "serving" / "loadgen_raw.jsonl.gz"
    req.append((raw, "ข้อมูลดิบของ loadgen (ใช้วาดเส้นเวลา Failover)"))
    return req


def check_inputs(hw: Path) -> list[tuple[Path, str]]:
    return [(p, why) for p, why in required_files(hw) if not p.exists()]


# ================================================================= กติกาสถานะ + ตัวชี้วัด (คำนวณเองจาก PROBLEM §5–§6)
def status_of(ans):
    if ans is None:
        return None
    c = [int(ans[k]) for k in ANSWER_KEYS]
    t, n = sum(c), min(c)
    hits = ["OK" if t >= 20 else ("WARN" if t >= 10 else "ALERT")]
    if n == 0:
        hits.append("ALERT")
    if n in (1, 2):
        hits.append("WARN")
    if t == 0 or t > 45:
        hits.append("INVALID")
    pr = {"OK": 0, "WARN": 1, "ALERT": 2, "INVALID": 3}
    return max(hits, key=pr.__getitem__)


def metrics(pairs):
    """pairs = [(answer|None, truth)] → ตัวชี้วัด PROBLEM §6 เป็นหน่วย 0.1 (จำนวนเต็ม)"""
    m = len(pairs)
    agree = 0
    err = {k: 0 for k in ANSWER_KEYS}
    tot = {k: 0 for k in ANSWER_KEYS}
    et = tt = 0
    for ans, truth in pairs:
        a = ans if ans is not None else {k: 0 for k in ANSWER_KEYS}
        if ans is not None and status_of(ans) == status_of(truth):
            agree += 1
        for k in ANSWER_KEYS:
            err[k] += abs(int(a[k]) - int(truth[k]))
            tot[k] += int(truth[k])
        et += abs(sum(int(a[k]) for k in ANSWER_KEYS) - sum(int(truth[k]) for k in ANSWER_KEYS))
        tt += sum(int(truth[k]) for k in ANSWER_KEYS)
    out = {"M": m, "agree": agree, "status_agreement": tenths_round(agree, m)}
    for k in ANSWER_KEYS:
        out[f"wape_{k}"] = tenths_round(err[k], tot[k])
        out[f"err_{k}"], out[f"tot_{k}"] = err[k], tot[k]
    out["wape_total"] = tenths_round(et, tt)
    out["err_total"], out["tot_total"] = et, tt
    return out


def answer_from_raw(raw: dict):
    thr = raw.get("conf_threshold")
    out = {k: 0 for k in ANSWER_KEYS}
    cls_map = {"coca-cola": "cola", "cola": "cola", "fanta": "fanta", "sprite": "sprite"}
    for b in raw.get("boxes") or []:
        k = cls_map.get(b.get("cls"))
        if k and thr is not None and b.get("conf") is not None and b["conf"] >= thr:
            out[k] += 1
    return out


# ================================================================= โหลดข้อมูล: train
def load_train(hw: Path) -> dict:
    d = hw / "results" / "train"
    cfg = read_json(d / "train-config.json")
    card = read_json(d / "model-card.json")
    tlog = read_csv(d / "train-log.csv")
    vlog = read_csv(d / "val-log.csv")
    preds = read_jsonl(d / "val_predictions.jsonl")
    by_model: dict[str, dict[str, dict]] = {"baseline": {}, "trained": {}}
    dup = Counter()
    for r in preds:
        m = r.get("model")
        if m not in by_model:
            continue
        if r["id"] in by_model[m]:
            dup[m] += 1
        by_model[m][r["id"]] = r
    ids_b, ids_t = set(by_model["baseline"]), set(by_model["trained"])
    common = sorted(ids_b & ids_t)
    checks = OrderedDict()
    checks["M"] = len(common)
    checks["lines_baseline"] = len(by_model["baseline"])
    checks["lines_trained"] = len(by_model["trained"])
    checks["duplicates"] = sum(dup.values())
    checks["only_one_side"] = len(ids_b ^ ids_t)
    # answer = นับกรอบ conf ≥ conf_threshold จาก raw
    mism = Counter()
    nulls = Counter()
    thr_set, imgsz_set = set(), {"baseline": set(), "trained": set()}
    for m in ("baseline", "trained"):
        for r in by_model[m].values():
            raw = r.get("raw") or {}
            if "conf_threshold" in raw:
                thr_set.add(raw["conf_threshold"])
            if "imgsz" in raw:
                imgsz_set[m].add(raw["imgsz"])
            if r.get("answer") is None:
                nulls[m] += 1
                continue
            if answer_from_raw(raw) != {k: int(r["answer"][k]) for k in ANSWER_KEYS}:
                mism[m] += 1
    checks["answer_mismatch_baseline"] = mism["baseline"]
    checks["answer_mismatch_trained"] = mism["trained"]
    checks["null_baseline"] = nulls["baseline"]
    checks["null_trained"] = nulls["trained"]
    checks["conf_thresholds"] = sorted(thr_set)
    checks["imgsz_baseline"] = sorted(imgsz_set["baseline"])
    checks["imgsz_trained"] = sorted(imgsz_set["trained"])
    # เฉลยต้องตรงกันทั้งสองโมเดล
    truth_diff = 0
    for i in common:
        a, b = by_model["baseline"][i].get("truth"), by_model["trained"][i].get("truth")
        if a != b:
            truth_diff += 1
    checks["truth_differs"] = truth_diff
    no_truth = [i for i in common if by_model["trained"][i].get("truth") is None]
    if no_truth:
        raise Missing(f"val_predictions.jsonl มี {len(no_truth)} id ที่ไม่มีช่อง truth")
    res = {}
    for m in ("baseline", "trained"):
        pairs = [(by_model[m][i].get("answer"), by_model[m][i]["truth"]) for i in common]
        res[m] = metrics(pairs)
    # การกระจายสถานะ
    dist = {"truth": Counter(), "baseline": Counter(), "trained": Counter()}
    for i in common:
        dist["truth"][status_of(by_model["trained"][i]["truth"])] += 1
        for m in ("baseline", "trained"):
            dist[m][status_of(by_model[m][i].get("answer")) or "null"] += 1
    # ต่อ epoch
    ep_train: dict[int, list[float]] = {}
    step_pts = []
    for r in tlog:
        try:
            ep = int(float(r["epoch"]))
            loss = float(r["train_loss"])
        except (KeyError, ValueError):
            continue
        ep_train.setdefault(ep, []).append(loss)
    for ep, ls in ep_train.items():
        for k, v in enumerate(ls):
            step_pts.append((ep - 1 + (k + 1) / len(ls), v))
    step_pts.sort()
    epochs = {}
    for r in vlog:
        try:
            ep = int(float(r["epoch"]))
        except (KeyError, ValueError):
            continue
        row = {"val_loss": None, "val_metric": None}
        for key in row:
            try:
                row[key] = float(r[key])
            except (KeyError, ValueError, TypeError):
                pass
        epochs[ep] = row
    for ep, ls in ep_train.items():
        epochs.setdefault(ep, {"val_loss": None, "val_metric": None})
        epochs[ep]["train_loss"] = sum(ls) / len(ls)
        epochs[ep]["train_steps"] = len(ls)
    ts = [r.get("ts_utc") for r in tlog if r.get("ts_utc")]
    return {"cfg": cfg, "card": card, "preds": by_model, "ids": common, "checks": checks, "metrics": res,
            "dist": dist, "epochs": dict(sorted(epochs.items())), "step_pts": step_pts,
            "n_steps": len(tlog), "tag": cfg.get("tag") or card.get("tag") or TAG_FALLBACK}


# ================================================================= โหลดข้อมูล: quality (ชุดลับ)
def load_hidden(hw: Path) -> dict:
    q = hw / "results" / "quality"
    manifest = read_csv(q / "manifest.csv")
    mids = [r["id"] for r in manifest]
    out = {"manifest_ids": mids, "per": {}}
    for m, fn in (("baseline", "baseline_predictions.jsonl"), ("trained", "predictions.jsonl")):
        rows = read_jsonl(q / fn)
        by = {}
        dup = 0
        for r in rows:
            if r["id"] in by:
                dup += 1
            by[r["id"]] = r
        err = [r for r in by.values() if r.get("answer") is None or r.get("error")]
        dist = Counter(status_of(r.get("answer")) or "null" for r in by.values())
        out["per"][m] = {"rows": by, "lines": len(rows), "dup": dup, "errors": len(err), "dist": dist,
                         "missing": sorted(set(mids) - set(by)), "extra": sorted(set(by) - set(mids))}
    sc = q / "teacher-score.json"
    out["teacher"] = read_json(sc) if sc.exists() else None
    return out


def load_hidden_wrong(hw: Path, hidden: dict) -> dict:
    p = hw / "results" / "train" / "hidden-wrong-ids.json"
    if not p.exists():
        return {"state": "missing", "path": p, "items": []}
    try:
        data = read_json(p)
    except json.JSONDecodeError as e:
        return {"state": "invalid", "path": p, "items": [], "problems": [f"อ่าน JSON ไม่ได้: {e}"]}
    items = data.get("items") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return {"state": "invalid", "path": p, "items": [], "problems": ["ต้องเป็นรายการ `items`"]}
    clean, problems, seen = [], [], set()
    mset = set(hidden["manifest_ids"])
    for it in items:
        if not isinstance(it, dict) or not str(it.get("id", "")).strip():
            problems.append("มีรายการที่ไม่มี `id`")
            continue
        i = str(it["id"]).strip()
        cause = str(it.get("cause", "")).strip()
        if i in seen:
            problems.append(f"id ซ้ำ: {i}")
            continue
        seen.add(i)
        if i not in mset:
            problems.append(f"id `{i}` ไม่อยู่ใน manifest.csv")
        if not cause:
            problems.append(f"id `{i}` ยังไม่มีสาเหตุ (`cause`)")
        if i.startswith("<") or "ตัวอย่าง" in i:
            problems.append(f"id `{i}` ยังเป็นค่าตัวอย่างจากแม่แบบ")
        clean.append({"id": i, "cause": cause})
    if not (HIDDEN_IDS_MIN <= len(clean) <= HIDDEN_IDS_MAX):
        problems.append(f"จำนวน id = {len(clean)} ต้องอยู่ระหว่าง {HIDDEN_IDS_MIN}–{HIDDEN_IDS_MAX}")
    meta = data if isinstance(data, dict) else {}
    return {"state": "ok" if not problems else "invalid", "path": p, "items": clean, "problems": problems,
            "reviewer": meta.get("reviewed_by"), "reviewed_at": meta.get("reviewed_at")}


# ================================================================= โหลดข้อมูล: serving
def parse_nginx_conf(p: Path) -> dict:
    t = read_text(p)
    servers = re.findall(r"^\s*server\s+(127\.0\.0\.1:(\d+))([^;]*);", t, flags=re.M)
    gpu0 = [s for s in servers if s[1].startswith("81")]
    gpu1 = [s for s in servers if s[1].startswith("82")]
    mf = sorted({m for s in servers for m in re.findall(r"max_fails=(\d+)", s[2])})
    ft = sorted({m for s in servers for m in re.findall(r"fail_timeout=(\S+)", s[2])})
    return {"file": p.name, "upstreams": [s[0] for s in servers], "gpu0": len(gpu0), "gpu1": len(gpu1),
            "max_fails": mf, "fail_timeout": ft, "least_conn": bool(re.search(r"^\s*least_conn\s*;", t, flags=re.M))}


def load_serving(hw: Path) -> dict:
    d = hw / "results" / "serving"
    s = read_json(d / "summary.json")
    tl = read_json(d / "failover_timeline.json")
    conf = {"c1": parse_nginx_conf(d / "nginx_c1.conf"), "c2": parse_nginx_conf(d / "nginx_c2.conf"),
            "c3": parse_nginx_conf(d / "nginx.conf")}
    sc = d / "serving-config.json"
    sconf = read_json(sc) if sc.exists() else {}
    slo = s.get("slo") or {}
    p95_max = slo.get("p95_latency_ms_max", slo.get("p95_ms", SLO_P95_MS_FALLBACK))
    err_lt = slo.get("error_rate_pct_lt", slo.get("error_rate_pct", SLO_ERR_PCT_FALLBACK))
    cfgs = {}
    for c in CONFIGS:
        blk = s.get(c)
        if not isinstance(blk, dict) or "capacity" not in blk:
            raise Missing(f"summary.json ไม่มีข้อมูลของ {c} (ต้องมี capacity และ levels)")
        lv = [x for x in blk.get("levels", []) if int(x.get("run", 1)) == 1]
        lv.sort(key=lambda x: int(x["n"]))
        cfgs[c] = {"capacity": int(blk["capacity"]), "levels": lv, "all_levels": blk.get("levels", []),
                   "stop_rule_ok": blk.get("stop_rule_ok")}
    fo = s.get("failover")
    if not isinstance(fo, dict):
        raise Missing("summary.json ไม่มีข้อมูล failover")
    return {"summary": s, "tl": tl, "conf": conf, "sconf": sconf, "cfg": cfgs, "fo": fo,
            "slo": {"p95": p95_max, "err": err_lt}, "dir": d}


FO_WINDOWS = (("0_30", range(0, 6)), ("30_40", range(6, 8)), ("40_90", range(8, 18)))  # bucket 5 วินาที ของแต่ละช่วง


def load_failover_timeline(hw: Path, sv: dict):
    """เส้นเวลาจาก loadgen_raw: [(วินาที, จำนวนคำขอ, จำนวน error)] ต่อ bucket 5 วินาที

    ใช้กติกาเดียวกับ summarize.py / hw_checker: นับตาม t_start − t0 (ms จำนวนเต็ม) · คำขอที่เริ่มก่อนวินาทีที่ 30
    แต่จบหลัง stop_utc (หรือไม่จบ) เป็นของช่วง [30, 40) → วางในช่อง 30–35 · ผลรวมของแต่ละช่วงจึงเท่าตารางใน summary.json"""
    d = sv["dir"]
    p = d / "loadgen_raw.jsonl"
    if not p.exists():
        p = d / "loadgen_raw.jsonl.gz"
    rows = read_jsonl(p, contains='"failover"')
    rows = [r for r in rows if r.get("config") == "failover"]
    if not rows:
        return None
    runs = sorted({int(r.get("run", 1)) for r in rows})
    use = int(sv["tl"].get("run") or sv["fo"].get("run") or runs[0])
    if use not in runs:
        use = runs[0]
    rows = [r for r in rows if int(r.get("run", 1)) == use]
    t0 = ms(sv["tl"].get("t0_utc")) or ms(rows[0]["level_start"])
    stop = ms(sv["tl"].get("stop_utc"))
    stop_eff = stop if stop is not None else t0 + 30000
    buckets: dict[int, list[int]] = {}
    moved = [0, 0]
    for r in rows:
        rel = ms(r["t_start"]) - t0
        if rel < 0 or rel >= 90000:
            continue
        e = 1 if (r.get("status") != 200 or r.get("error") not in (None, "")) else 0
        end = ms(r.get("t_end"))
        if rel < 30000 and (end is None or end > stop_eff):
            b = 6  # ค้างอยู่ตอนหยุด upstream → ช่วง [30, 40)
            moved[0] += 1
            moved[1] += e
        else:
            b = rel // 5000
        cur = buckets.setdefault(b, [0, 0])
        cur[0] += 1
        cur[1] += e
    series = [(b * 5, *buckets.get(b, [0, 0])) for b in range(18)]
    windows = {k: (sum(series[i][1] for i in rg), sum(series[i][2] for i in rg)) for k, rg in FO_WINDOWS}
    fo = sv["fo"]
    diff = [f"{k}: เส้นเวลา {w[0]} คำขอ/{w[1]} error · summary.json {fo.get('requests_' + k)}/{fo.get('errors_' + k)}"
            for k, w in windows.items()
            if w[1] != fo.get("errors_" + k) or (fo.get("requests_" + k) is not None and w[0] != fo.get("requests_" + k))]
    if diff:
        print("WARN: เส้นเวลา Failover จาก loadgen_raw ไม่ตรง summary.json → " + " · ".join(diff), file=sys.stderr)
    return {"series": series, "stop_s": None if stop is None else (stop - t0) / 1000, "run": use,
            "windows": windows, "moved": tuple(moved), "diff": diff}


# ================================================================= โหลดข้อมูล: เอกสาร (Req · TEST-PLAN · TEST-REPORT)
TC_RE = re.compile(r"TC-[A-Z]+\d*-\d+")


def expand_tcs(text: str, known: list[str]) -> list[str]:
    """ดึงรหัส TC จากข้อความ · รองรับ 'TC-R1-1 ถึง TC-R1-6' (ขยายตามรหัสที่รู้จัก)"""
    out: list[str] = []
    t = strip_md(text)
    pos = 0
    pat = re.compile(r"(TC-[A-Z]+\d*-)(\d+)(?:\s*ถึง\s*(?:TC-[A-Z]+\d*-)?(\d+))?")
    for m in pat.finditer(t):
        pre, a, b = m.group(1), int(m.group(2)), m.group(3)
        if b:
            for n in range(a, int(b) + 1):
                out.append(f"{pre}{n}")
        else:
            out.append(f"{pre}{a}")
        pos = m.end()
    seen, res = set(), []
    for x in out:
        if x not in seen and (not known or x in known):
            seen.add(x)
            res.append(x)
    return res


def load_docs(hw: Path) -> dict:
    req_t = read_text(hw / "docs" / "REQUIREMENTS.md")
    plan_t = read_text(hw / "test" / "TEST-PLAN.md")
    rep_t = read_text(hw / "test" / "TEST-REPORT.md")
    stories = []
    for header, rows, _ in parse_tables(req_t):
        if header and header[0].strip() == "User Story" and col(header, "Requirement") is not None:
            ci = {k: col(header, k) for k in ("User Story", "ลำดับ", "บทบาท", "ต้องการ", "Requirement")}
            for r in rows:
                if len(r) < 5 or not re.match(r"US-\d+", r[0]):
                    continue
                reqs = re.findall(r"\b(?:FR|NFR)-\d+|\b[GR]\d+\b", r[ci["Requirement"]])
                stories.append({"id": r[0], "prio": strip_md(r[ci["ลำดับ"]]), "role": r[ci["บทบาท"]],
                                "want": r[ci["ต้องการ"]], "reqs": reqs})
    if not stories:
        raise Missing("อ่านตาราง User Story → Requirement จาก REQUIREMENTS.md ไม่ได้ (หัวตารางต้องขึ้นต้นด้วย `User Story`)")
    # ผลรันต่อ TC
    results: dict[str, dict] = {}
    for header, rows, _ in parse_tables(rep_t):
        if header and header[0].strip() == "รหัส" and col(header, "ใช้ตัดสิน") is not None:
            ci = col(header, "ใช้ตัดสิน")
            pi = col(header, "P")
            ni = col(header, "ชื่อ test")
            for r in rows:
                if len(r) <= ci or not TC_RE.fullmatch(strip_md(r[0])):
                    continue
                v = r[ci]
                st = PASS if "✅" in v else (FAIL if ("❌" in v or "ไม่ผ่าน" in v) else PEND)
                results[strip_md(r[0])] = {"p": r[pi] if pi is not None else "", "name": r[ni] if ni is not None else "",
                                          "status": st}
    if not results:
        raise Missing("อ่านผลรายข้อจาก TEST-REPORT.md ไม่ได้ (หัวตารางต้องขึ้นต้น `รหัส` และมีคอลัมน์ `ใช้ตัดสิน`)")
    known = list(results)
    # Traceability FR/BR/NFR → TC
    trace: dict[str, list[str]] = {}
    for header, rows, _ in parse_tables(plan_t):
        if not header or header[0].strip() not in ("FR", "BR", "NFR"):
            continue
        ti = col(header, "Test Case")
        if ti is None:
            continue
        for r in rows:
            key = strip_md(r[0])
            if re.fullmatch(r"(?:FR|NFR)-\d+|[GR]\d+", key):
                trace[key] = expand_tcs(r[ti], known)
    # Exit criteria
    exit_plan = {}
    for header, rows, _ in parse_tables(plan_t):
        if header and header[0].strip() == "#" and col(header, "เงื่อนไข") is not None and col(header, "ตัวเลข") is not None:
            for r in rows:
                if re.fullmatch(r"E\d+", strip_md(r[0])):
                    exit_plan[strip_md(r[0])] = {"cond": r[col(header, "เงื่อนไข")], "target": r[col(header, "ตัวเลข")]}
    exit_rep = {}
    for header, rows, _ in parse_tables(rep_t):
        if header and header[0].strip() == "#" and col(header, "ผลจริง") is not None:
            for r in rows:
                if re.fullmatch(r"E\d+", strip_md(r[0])):
                    v = r[-1]
                    st = PASS if "✅" in v else (FAIL if ("❌" in v or "ไม่ผ่าน" in v) else PEND)
                    exit_rep[strip_md(r[0])] = {"actual": r[col(header, "ผลจริง")], "status": st,
                                               "target": r[col(header, "เกณฑ์")] if col(header, "เกณฑ์") is not None else ""}
    if not exit_plan or not exit_rep:
        raise Missing("อ่าน Exit Criteria จาก TEST-PLAN.md (หัวตาราง `# | เงื่อนไข | ตัวเลข`) "
                      "หรือ TEST-REPORT.md (`# | เงื่อนไข | เกณฑ์ | ผลจริง | ผล`) ไม่ได้")
    # ข้อที่ไม่ผ่าน
    failures = []
    for header, rows, _ in parse_tables(rep_t):
        if header and header[0].strip() == "TC" and col(header, "สิ่งที่คาด") is not None:
            for r in rows:
                if len(r) >= 5 and TC_RE.fullmatch(strip_md(r[0])):
                    failures.append({"tc": strip_md(r[0]), "p": r[1], "expected": r[col(header, "สิ่งที่คาด")],
                                     "actual": r[col(header, "สิ่งที่ได้")], "cls": r[col(header, "จัดเป็น")],
                                     "next": r[col(header, "สิ่งที่ต้องทำต่อ")] if col(header, "สิ่งที่ต้องทำต่อ") is not None else ""})
    m = re.search(r"commit\s+`?([0-9a-f]{7,40})`?", rep_t)
    return {"stories": stories, "results": results, "trace": trace, "exit_plan": exit_plan, "exit_rep": exit_rep,
            "failures": failures, "report_commit": m.group(1) if m else None}


def load_cost(hw: Path) -> dict:
    t = read_text(hw / "results" / "cost.md")
    total, header_cell = None, None
    for header, rows, _ in parse_tables(t):
        ci = col(header, "ยอดรวม")
        if ci is None:
            continue
        vals, labelled = [], None
        for r in rows:
            if len(r) <= ci:
                continue
            mm = re.search(r"-?\d[\d,]*\.?\d*", r[ci].replace("$", ""))
            if not mm:
                continue
            v = Fraction(mm.group(0).replace(",", ""))
            if "รวม" in r[0]:
                labelled = (v, mm.group(0))
            else:
                vals.append((v, mm.group(0)))
        if labelled:
            total = labelled[1]
        elif vals:
            s = sum(v for v, _ in vals)
            dp = max((len(x.split(".")[1]) if "." in x else 0) for _, x in vals)
            total = frac_dp(s, max(2, min(4, dp)))
        header_cell = (header, rows)
        break
    if total is None:
        mm = re.search(r"ยอดรวม[^0-9\n]*([0-9][0-9,]*\.?[0-9]*)", t)
        total = mm.group(1) if mm else None
    return {"total": total, "text": t, "table": header_cell}


# ================================================================= กราฟ
_PLT = None


def plt_setup():
    global _PLT
    if _PLT is not None:
        return _PLT
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    have = {f.name for f in fm.fontManager.ttflist}
    pref = ["Noto Sans Thai", "Noto Sans Thai UI", "Sarabun", "Garuda", "Loma", "Laksaman", "Waree", "Umpush", "Kinnari", "Leelawadee UI", "Leelawadee", "Tahoma"]  # Linux · Windows
    fam = [f for f in pref if f in have]
    if not fam:
        raise Missing("ไม่พบฟอนต์ไทยในเครื่อง (ติดตั้ง fonts-noto หรือ fonts-thai-tlwg เช่น `apt install fonts-thai-tlwg`)")
    plt.rcParams.update({
        "font.family": fam + ["DejaVu Sans"], "font.size": 11, "axes.unicode_minus": False,
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "savefig.edgecolor": "none", "text.color": INK, "axes.labelcolor": INK2, "axes.edgecolor": "#bdbcb6",
        "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 12.5, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
        "legend.frameon": False, "lines.linewidth": 2.0, "lines.markersize": 7,
    })
    _PLT = (plt, fam[0])
    return _PLT


def save_fig(fig, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight", pad_inches=0.25)
    _PLT[0].close(fig)


def clean_ax(ax, grid_axis="y"):
    ax.grid(False)
    ax.grid(True, axis=grid_axis)


def chart_loss(tr: dict, out: Path):
    plt, _ = plt_setup()
    ep = tr["epochs"]
    fig, ax = plt.subplots(figsize=(9.2, 4.9))
    clean_ax(ax)
    xs = [x for x, _ in tr["step_pts"]]
    ys = [y for _, y in tr["step_pts"]]
    if len(xs) > 1:
        ax.plot(xs, ys, color=C_BLUE, alpha=0.22, linewidth=1.0, label="train_loss ทุก step")
    te = [(e, v["train_loss"]) for e, v in ep.items() if v.get("train_loss") is not None]
    ve = [(e, v["val_loss"]) for e, v in ep.items() if v.get("val_loss") is not None]
    if te:
        ax.plot([e for e, _ in te], [v for _, v in te], color=C_BLUE, marker="o", label="train_loss เฉลี่ยต่อ epoch")
    if ve:
        ax.plot([e for e, _ in ve], [v for _, v in ve], color=C_ORANGE, marker="s", label="val_loss ต่อ epoch")
    best = min(ve, key=lambda t: t[1]) if ve else None
    if best:
        ax.plot([best[0]], [best[1]], marker="*", markersize=17, color=C_ORANGE, markeredgecolor=INK,
                markeredgewidth=0.9, linestyle="none", zorder=5)
        ax.annotate(f"val_loss ต่ำสุด\nepoch {best[0]} = {best[1]:.3f}", (best[0], best[1]),
                    textcoords="offset points", xytext=(14, 30), fontsize=10, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK2, lw=0.9))
    if BASELINE_EPOCH in ep:
        ax.axvline(BASELINE_EPOCH, color=INK2, linestyle=(0, (4, 3)), linewidth=1.1)
        ax.text(BASELINE_EPOCH + 0.1, 0.97, "baseline.pt\n(จบ epoch 3)", transform=ax.get_xaxis_transform(),
                va="top", fontsize=9.5, color=INK2)
    for series, color, dy in ((te, C_BLUE, -18), (ve, C_ORANGE, 10)):
        if series:
            e, v = series[-1]
            ax.annotate(f"{v:.3f}", (e, v), textcoords="offset points", xytext=(8, dy), fontsize=10, color=INK,
                        fontweight="bold")
    ax.set_xlabel("epoch (จุดบนเส้น = ค่าเมื่อจบ epoch นั้น)")
    ax.set_ylabel("loss")
    ax.set_title("Loss ระหว่างเทรน · train เทียบ validation · ยิ่งต่ำยิ่งดี")
    ax.set_xlim(0, max(ep) + 1.1)
    ax.set_xticks(range(0, max(ep) + 1, 1 if max(ep) <= 12 else 2))
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.78) if BASELINE_EPOCH in ep else (1.0, 1.0), fontsize=10)
    save_fig(fig, out)


def chart_metric(tr: dict, out: Path):
    plt, _ = plt_setup()
    ep = tr["epochs"]
    pts = [(e, v["val_metric"]) for e, v in ep.items() if v.get("val_metric") is not None]
    fig, ax = plt.subplots(figsize=(9.2, 4.5))
    clean_ax(ax)
    ax.plot([e for e, _ in pts], [v for _, v in pts], color=C_BLUE, marker="o", label="val_metric (mAP50 บน validation)")
    bt = tr["card"].get("best_epoch")
    for e, v in pts:
        if e == BASELINE_EPOCH:
            ax.plot([e], [v], marker="s", markersize=11, color=C_ORANGE, markeredgecolor=INK, linestyle="none", zorder=5,
                    label="Baseline: จบ epoch 3")
            ax.annotate(f"{v:.3f}", (e, v), textcoords="offset points", xytext=(0, -20), ha="center", fontsize=10,
                        fontweight="bold")
        if bt is not None and e == int(bt):
            ax.plot([e], [v], marker="*", markersize=17, color=C_BLUE, markeredgecolor=INK, markeredgewidth=0.9,
                    linestyle="none", zorder=6, label=f"checkpoint ที่เลือก (best_epoch = {e})")
            ax.annotate(f"{v:.3f}", (e, v), textcoords="offset points", xytext=(0, 14), ha="center", fontsize=10,
                        fontweight="bold")
    if pts:
        e, v = pts[-1]
        ax.annotate(f"{v:.3f}", (e, v), textcoords="offset points", xytext=(6, 6), fontsize=10)
    ax.set_xlabel("epoch (รอบการเทรน)")
    ax.set_ylabel("mAP50")
    ax.set_title("ตัวชี้วัด mAP50 บน validation ต่อ epoch · ยิ่งสูงยิ่งดี")
    ax.legend(loc="lower right", fontsize=10)
    ax.set_xlim(min(e for e, _ in pts) - 0.5, max(e for e, _ in pts) + 0.9)
    save_fig(fig, out)


def bar_labels(ax, bars, fmt, dy=4, size=10.5, color=INK):
    for b in bars:
        h = b.get_height()
        ax.annotate(fmt(h), (b.get_x() + b.get_width() / 2, h), textcoords="offset points", xytext=(0, dy),
                    ha="center", va="bottom", fontsize=size, fontweight="bold", color=color)


def chart_val_compare(tr: dict, out: Path):
    plt, _ = plt_setup()
    mt = tr["metrics"]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.0), gridspec_kw={"width_ratios": [0.8, 1.5, 1.7]})
    fig.subplots_adjust(wspace=0.28)
    # (ก) status_agreement
    ax = axes[0]
    clean_ax(ax)
    vals = [mt["baseline"]["status_agreement"] / 10, mt["trained"]["status_agreement"] / 10]
    bars = ax.bar([0, 1], vals, width=0.62, color=[C_ORANGE, C_BLUE], edgecolor=SURFACE, linewidth=2)
    bar_labels(ax, bars, lambda h: f"{h:.1f}")
    ax.set_xticks([0, 1], ["Baseline\n(epoch 3)", "โมเดลที่เทรน\n(best.pt)"])
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("status_agreement (%)")
    ax.set_title("ก. สถานะตรงเฉลย · ยิ่งสูงยิ่งดี")
    # (ข) WAPE
    ax = axes[1]
    clean_ax(ax)
    keys = ["cola", "fanta", "sprite", "total"]
    labels = ["โค้ก", "แฟนต้า", "สไปรท์", "รวม 3 ยี่ห้อ"]
    w = 0.38
    xs = list(range(len(keys)))
    top = 0
    for j, m in enumerate(("baseline", "trained")):
        v = [mt[m][f"wape_{k}"] / 10 for k in keys]
        top = max(top, max(v))
        bars = ax.bar([x + (j - 0.5) * w for x in xs], v, width=w * 0.94, color=MODEL_COLOR[m], edgecolor=SURFACE,
                      linewidth=2, label=MODEL_LABEL[m])
        bar_labels(ax, bars, lambda h: f"{h:.1f}", size=9.5)
    ax.set_xticks(xs, labels)
    ax.set_ylim(0, top * 1.2 if top else 1)
    ax.set_ylabel("WAPE (%)")
    ax.set_title("ข. คลาดเคลื่อนของจำนวนขวด · ยิ่งต่ำยิ่งดี")
    # (ค) การกระจายสถานะ
    ax = axes[2]
    clean_ax(ax)
    w = 0.27
    xs = list(range(len(STATUSES)))
    top = 0
    for j, m in enumerate(("truth", "baseline", "trained")):
        v = [tr["dist"][m].get(s, 0) for s in STATUSES]
        top = max(top, max(v))
        bars = ax.bar([x + (j - 1) * w for x in xs], v, width=w * 0.94, color=MODEL_COLOR[m], edgecolor=SURFACE,
                      linewidth=2, label=MODEL_LABEL[m])
        bar_labels(ax, bars, lambda h: f"{int(h)}", size=8.8, dy=3)
    ax.set_xticks(xs, STATUSES)
    ax.set_ylim(0, top * 1.2 if top else 1)
    ax.set_ylabel("จำนวนภาพ (ภาพ)")
    ax.set_title("ค. จำนวนภาพในแต่ละสถานะ (R1–R4 · G7)")
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(color=MODEL_COLOR[m], label=MODEL_LABEL[m]) for m in ("truth", "baseline", "trained")],
               loc="lower center", ncol=3, fontsize=11, bbox_to_anchor=(0.5, -0.06))
    fig.suptitle(f"Baseline เทียบโมเดลที่เทรน บน validation {mt['trained']['M']} ภาพ", x=0.01, ha="left",
                 fontsize=14, fontweight="bold", y=1.02)
    save_fig(fig, out)


def chart_capacity(sv: dict, ratios: dict, out: Path):
    plt, _ = plt_setup()
    fig, ax = plt.subplots(figsize=(7.4, 4.9))
    clean_ax(ax)
    caps = [sv["cfg"][c]["capacity"] for c in CONFIGS]
    bars = ax.bar(range(3), caps, width=0.6, color=[CONFIG_COLOR[c] for c in CONFIGS], edgecolor=SURFACE, linewidth=2)
    bar_labels(ax, bars, lambda h: f"{int(h)}", size=13)
    ax.set_xticks(range(3), ["แบบที่ 1 (c1)\n1 process · ทีละรูป", "แบบที่ 2 (c2)\n1 process · micro-batch",
                             "แบบที่ 3 (c3)\n2 GPU · least_conn"], fontsize=10)
    ax.set_ylabel("ความจุ = ผู้ใช้พร้อมกันสูงสุดที่ผ่าน SLO (คน)")
    top = max(caps) if caps else 1
    ax.set_ylim(0, max(top * 1.28, 1))
    ax.set_title("ความจุของ 3 แบบ", pad=26)
    txt = f"c2 ÷ c1 = {ratios['c2_c1']}     c3 ÷ c2 = {ratios['c3_c2']}"
    ax.text(0.0, 1.015, txt, transform=ax.transAxes, va="bottom", fontsize=10.5, color=INK2)
    save_fig(fig, out)


def chart_levels(sv: dict, out: Path):
    plt, _ = plt_setup()
    from matplotlib.lines import Line2D
    fig, axes = plt.subplots(1, 3, figsize=(15.4, 4.9))
    spec = [("p95_ms", "p95 ของ latency (ms) · แกนลอการิทึม", "ก. p95 latency"),
            ("throughput_rps", "throughput (คำขอต่อวินาที)", "ข. throughput"),
            ("error_rate_pct", "error rate (%)", "ค. error rate")]
    allns = sorted({int(lv["n"]) for c in CONFIGS for lv in sv["cfg"][c]["levels"]})
    for ax, (key, yl, title) in zip(axes, spec):
        clean_ax(ax, "both")
        for c in CONFIGS:
            lv = [x for x in sv["cfg"][c]["levels"] if x.get(key) is not None]
            if not lv:
                continue
            x = [int(v["n"]) for v in lv]
            y = [float(v[key]) for v in lv]
            ax.plot(x, y, color=CONFIG_COLOR[c], marker=CONFIG_MARK[c], linewidth=2, label=CONFIG_SHORT[c],
                    zorder=3)
            fails = [(a, b) for a, b, v in zip(x, y, lv) if not v.get("pass")]
            if fails:
                ax.plot([a for a, _ in fails], [b for _, b in fails], linestyle="none", marker=CONFIG_MARK[c],
                        markersize=7, markerfacecolor=SURFACE, markeredgecolor=CONFIG_COLOR[c], markeredgewidth=2.0,
                        zorder=4)
        ax.set_xscale("log", base=2)
        ax.set_xticks(allns, [str(n) for n in allns], fontsize=8.5, rotation=60)
        ax.minorticks_off()
        ax.set_xlabel("ผู้ใช้พร้อมกัน N (คน · แกนลอการิทึม)")
        ax.set_ylabel(yl)
        ax.set_title(title)
        if key == "p95_ms":
            ax.set_yscale("log")
            from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter
            ax.yaxis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
            ax.yaxis.set_minor_formatter(NullFormatter())
            ax.axhline(sv["slo"]["p95"], color=C_RED, linestyle=(0, (5, 3)), linewidth=1.4)
            ax.text(allns[0], sv["slo"]["p95"], f" SLO {sv['slo']['p95']:,} ms", color=INK, fontsize=9.5, va="bottom")
        if key == "error_rate_pct":
            ax.axhline(sv["slo"]["err"], color=C_RED, linestyle=(0, (5, 3)), linewidth=1.4)
            ax.text(allns[0], sv["slo"]["err"], f" SLO {sv['slo']['err']}%", color=INK, fontsize=9.5, va="bottom")
            top = max([float(v["error_rate_pct"]) for c in CONFIGS for v in sv["cfg"][c]["levels"] if v.get("error_rate_pct") is not None]
                      + [float(sv["slo"]["err"])])
            ax.set_ylim(-0.06 * top, top * 1.12)
        if key == "throughput_rps":
            ax.set_ylim(bottom=0)
    h = [Line2D([0], [0], color=CONFIG_COLOR[c], marker=CONFIG_MARK[c], linewidth=2, label=CONFIG_SHORT[c]) for c in CONFIGS]
    h.append(Line2D([0], [0], color=INK2, marker="o", markerfacecolor=SURFACE, markeredgewidth=2, linestyle="none",
                    label="วงกลวง = ขั้นที่ไม่ผ่าน SLO"))
    h.append(Line2D([0], [0], color=C_RED, linestyle=(0, (5, 3)), label="เส้น SLO"))
    fig.suptitle("ผลแต่ละขั้นของผู้ใช้พร้อมกัน (รอบที่ 1 ของแต่ละขั้น)", x=0.01, ha="left", fontsize=14,
                 fontweight="bold")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.legend(handles=h, loc="lower center", ncol=5, fontsize=10.5, bbox_to_anchor=(0.5, 0.0))
    save_fig(fig, out)


def chart_failover(sv: dict, tl: dict | None, out: Path):
    plt, _ = plt_setup()
    fo = sv["fo"]
    fig = plt.figure(figsize=(14.5, 5.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.0, 1.7], height_ratios=[1, 1], hspace=0.18, wspace=0.18)
    ax = fig.add_subplot(gs[:, 0])
    clean_ax(ax)
    labels = ["0–30 วินาที\nก่อนหยุด GPU 1", "30–40 วินาที\nช่วงเปลี่ยนผ่าน", "40–90 วินาที\nช่วงตัดสิน"]
    vals = [int(fo.get("errors_0_30", 0)), int(fo.get("errors_30_40", 0)), int(fo.get("errors_40_90", 0))]
    bars = ax.bar(range(3), vals, width=0.6, color=WIN_COLOR, edgecolor=SURFACE, linewidth=2)
    bar_labels(ax, bars, lambda h: f"{int(h)}", size=13)
    ax.set_xticks(range(3), labels, fontsize=9.5)
    ax.set_ylim(0, max(max(vals) * 1.25, 1) if vals else 1)
    ax.set_ylabel("จำนวน error (คำขอ)")
    verdict = "ผ่าน" if fo.get("pass") else "ไม่ผ่าน"
    ax.set_title(f"error ต่อช่วง · ผล Failover: {verdict}")
    if tl:
        s = tl["series"]
        xs = [t for t, _, _ in s]
        ax1 = fig.add_subplot(gs[0, 1])
        ax2 = fig.add_subplot(gs[1, 1], sharex=ax1)
        for a in (ax1, ax2):
            clean_ax(a)
        ax1.bar([t + 2.5 for t in xs], [r for _, r, _ in s], width=4.4, color=C_BLUE, edgecolor=SURFACE, linewidth=1)
        ax2.bar([t + 2.5 for t in xs], [e for _, _, e in s], width=4.4, color=C_ORANGE, edgecolor=SURFACE, linewidth=1)
        for a in (ax1, ax2):
            if tl["stop_s"] is not None:
                a.axvline(tl["stop_s"], color=INK, linestyle=(0, (4, 3)), linewidth=1.3)
            a.axvspan(30, 40, color="#bdbcb6", alpha=0.25, linewidth=0)
        ax1.text((tl["stop_s"] or 30) + 1.0, 1.04, "เส้นประ = หยุด process กลุ่ม GPU 1", transform=ax1.get_xaxis_transform(),
                 va="bottom", fontsize=9.5, color=INK2)
        ax1.set_ylabel("คำขอ / 5 วินาที")
        ax2.set_ylabel("error / 5 วินาที")
        ax1.tick_params(labelbottom=False)
        ax2.set_xlabel("เวลาตั้งแต่เริ่มยิง (วินาที) · แถบเทา = ช่วง 30–40")
        ax2.set_xlim(0, 90)
        ymax = max([e for _, _, e in s] + [1]) * 1.35
        ax2.set_ylim(0, ymax)
        for (k, rg), (a0, a1) in zip(FO_WINDOWS, ((0, 30), (30, 40), (40, 90))):
            ax2.text((a0 + a1) / 2, ymax * 0.97, f"รวม {tl['windows'][k][1]}", ha="center", va="top", fontsize=9.5,
                     color=INK2)
        ax1.set_title("เส้นเวลาจากข้อมูลดิบ (นับตามเวลาเริ่มคำขอ · ที่ค้างตอนหยุดนับในช่อง 30–35)", pad=30)
    fig.suptitle(f"Failover · หยุด GPU 1 ที่วินาทีที่ 30 · ผู้ใช้ {fo.get('n_users', '?')} คน", x=0.01, ha="left",
                 fontsize=14, fontweight="bold", y=1.02)
    save_fig(fig, out)


def chart_delivery(tr: dict, sv: dict, tc_counts: dict, out: Path):
    plt, _ = plt_setup()
    mt = tr["metrics"]
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.2))
    # คุณภาพ
    ax = axes[0, 0]
    clean_ax(ax)
    vals = [mt["baseline"]["status_agreement"] / 10, mt["trained"]["status_agreement"] / 10]
    bars = ax.bar([0, 1], vals, width=0.55, color=[C_ORANGE, C_BLUE], edgecolor=SURFACE, linewidth=2)
    bar_labels(ax, bars, lambda h: f"{h:.1f}", size=14)
    ax.set_xticks([0, 1], ["Baseline (epoch 3)", "โมเดลที่เทรน"])
    ax.set_ylim(0, 112)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("status_agreement บน validation (%)")
    ax.set_title("1. คุณภาพโมเดล · สถานะตรงเฉลย")
    # ความจุ
    ax = axes[0, 1]
    clean_ax(ax)
    caps = [sv["cfg"][c]["capacity"] for c in CONFIGS]
    bars = ax.bar(range(3), caps, width=0.55, color=[CONFIG_COLOR[c] for c in CONFIGS], edgecolor=SURFACE, linewidth=2)
    bar_labels(ax, bars, lambda h: f"{int(h)}", size=14)
    ax.set_xticks(range(3), ["c1 ทีละรูป", "c2 micro-batch", "c3 สอง GPU"])
    ax.set_ylim(0, max(max(caps) * 1.25, 1))
    ax.set_ylabel("ผู้ใช้พร้อมกัน (คน)")
    ax.set_title("2. ความจุที่ผ่าน SLO")
    # Test case
    ax = axes[1, 0]
    clean_ax(ax, "x")
    cats = [("P1", tc_counts["P1"]), ("P2", tc_counts["P2"])]
    ypos = [1, 0]
    for y, (name, (ok, bad, pend)) in zip(ypos, cats):
        ax.barh(y, ok, height=0.5, color=C_BLUE, edgecolor=SURFACE, linewidth=2, label="ผ่าน" if y == 1 else None)
        ax.barh(y, bad, left=ok, height=0.5, color=C_ORANGE, edgecolor=SURFACE, linewidth=2,
                label="ไม่ผ่าน" if y == 1 else None)
        ax.barh(y, pend, left=ok + bad, height=0.5, color=C_GRAY, edgecolor=SURFACE, linewidth=2,
                label="ไม่มีผลรัน" if y == 1 else None)
        tot = ok + bad + pend
        ax.text(tot + 0.8, y, f"ผ่าน {ok} จาก {tot}", va="center", fontsize=12, fontweight="bold")
    ax.set_yticks(ypos, [f"ระดับ {n}" for n, _ in cats])
    mx = max(sum(v) for _, v in cats) if cats else 1
    ax.set_xlim(0, mx * 1.3)
    ax.set_xlabel("จำนวน Test Case (ข้อ)")
    ax.set_title("3. Test Case ของเว็บ (โหมดจำลอง)")
    ax.legend(loc="lower right", fontsize=10)
    # Failover
    ax = axes[1, 1]
    clean_ax(ax)
    fo = sv["fo"]
    vals = [int(fo.get("errors_0_30", 0)), int(fo.get("errors_30_40", 0)), int(fo.get("errors_40_90", 0))]
    bars = ax.bar(range(3), vals, width=0.55, color=WIN_COLOR, edgecolor=SURFACE, linewidth=2)
    bar_labels(ax, bars, lambda h: f"{int(h)}", size=14)
    ax.set_xticks(range(3), ["0–30 วินาที", "30–40 วินาที", "40–90 วินาที\n(ช่วงตัดสิน)"])
    ax.set_ylim(0, max(max(vals) * 1.25, 1))
    ax.set_ylabel("error (คำขอ)")
    ax.set_xlabel("ช่วงเวลา · หยุด GPU 1 ที่วินาทีที่ 30")
    ax.set_title("4. Failover · error ต่อช่วง")
    fig.suptitle("CoolerCheck · ภาพสรุปการส่งมอบ", x=0.01, ha="left", fontsize=16, fontweight="bold")
    fig.tight_layout()
    save_fig(fig, out)


# ================================================================= ตรรกะวิเคราะห์
def ratio_str(a: int, b: int) -> str:
    if b == 0:
        return "NA (หารด้วย 0)"
    return frac_dp(Fraction(a, b), 2)


def serving_ratios(sv: dict) -> dict:
    cp = {c: sv["cfg"][c]["capacity"] for c in CONFIGS}
    return {"c2_c1": ratio_str(cp["c2"], cp["c1"]), "c3_c2": ratio_str(cp["c3"], cp["c2"]), "cap": cp}


def level_at(sv, c, n):
    for lv in sv["cfg"][c]["levels"]:
        if int(lv["n"]) == n:
            return lv
    return None


def next_level(sv, c, n):
    ls = sv["cfg"][c]["levels"]
    for i, lv in enumerate(ls):
        if int(lv["n"]) == n and i + 1 < len(ls):
            return ls[i + 1]
    return None


def fail_reason(lv, sv) -> str:
    parts = []
    if lv.get("p95_ms") is not None and lv["p95_ms"] > sv["slo"]["p95"]:
        parts.append(f"p95 = {num(lv['p95_ms'])} ms เกิน {sv['slo']['p95']:,} ms")
    if lv.get("error_rate_pct") is not None and Fraction(str(lv["error_rate_pct"])) >= Fraction(str(sv["slo"]["err"])):
        parts.append(f"error = {num(lv['error_rate_pct'], 2)}% ไม่ต่ำกว่า {sv['slo']['err']}%")
    return " และ ".join(parts) or "ไม่ผ่านเกณฑ์"


def bottleneck_lines(sv: dict) -> list[str]:
    """ข้อสังเกตคอขวดที่ได้จากตัวเลขใน summary.json เท่านั้น (≥ 2 ค่าต่อข้อ)"""
    out = []
    for c in CONFIGS:
        cap = sv["cfg"][c]["capacity"]
        lv_cap = level_at(sv, c, cap) if cap else None
        first_fail = next((lv for lv in sv["cfg"][c]["levels"] if not lv.get("pass")), None)
        if first_fail is None:
            out.append(f"**{c}**: ทุกขั้นที่รันผ่าน SLO จนถึง N = {cap} (ขั้นสุดท้ายของโปรโตคอล) "
                       f"· ที่ขั้นนั้น p95 = {num(lv_cap['p95_ms'])} ms · throughput = {num(lv_cap['throughput_rps'], 2)} rps "
                       f"จึงยังไม่เห็นคอขวดภายในช่วง N ที่ทดสอบ")
            continue
        s = f"**{c}**: ความจุ {cap} คน · ขั้นแรกที่ไม่ผ่านคือ N = {first_fail['n']} ({fail_reason(first_fail, sv)})"
        if lv_cap:
            s += (f" · ที่ขั้นความจุ (N = {lv_cap['n']}) p95 = {num(lv_cap['p95_ms'])} ms · "
                  f"throughput = {num(lv_cap['throughput_rps'], 2)} rps")
        s += f" · ที่ขั้นที่ไม่ผ่าน throughput = {num(first_fail['throughput_rps'], 2)} rps"
        if lv_cap and lv_cap.get("throughput_rps"):
            a, b = Fraction(str(lv_cap["throughput_rps"])), Fraction(str(first_fail["throughput_rps"]))
            chg = (b - a) / a * 100 if a else 0
            n1, n2 = int(lv_cap["n"]), int(first_fail["n"])
            s += (f" (ผู้ใช้เพิ่ม {frac_dp(Fraction(n2, n1), 2)} เท่า แต่ throughput เปลี่ยน "
                  f"{'+' if chg > 0 else ''}{frac_dp(abs(chg), 1) if chg >= 0 else '-' + frac_dp(abs(chg), 1)}%)")
            tput_flat = abs(chg) < 15 and n2 > n1
        else:
            tput_flat = False
        only_latency = (first_fail.get("error_rate_pct") is not None and
                        Fraction(str(first_fail["error_rate_pct"])) < Fraction(str(sv["slo"]["err"])))
        if tput_flat and only_latency:
            s += " → throughput ไม่โตตามจำนวนผู้ใช้ แต่ latency โตขึ้นโดยคำขอยังสำเร็จ: ลักษณะของการรอคิวที่จุดให้บริการ (ยังไม่ระบุว่าเป็น GPU หรือ CPU)"
        elif not only_latency:
            s += " → ขั้นที่ไม่ผ่านมีคำขอล้มเหลวด้วย ไม่ใช่แค่ช้า"
        out.append(s)
    cp = {c: sv["cfg"][c]["capacity"] for c in CONFIGS}
    for a, b in (("c1", "c2"), ("c2", "c3")):
        la, lb = level_at(sv, a, cp[a]), level_at(sv, b, cp[b])
        if cp[a] and cp[b] and la and lb:
            out.append(f"**{a} → {b}**: ความจุ {cp[a]} → {cp[b]} คน (×{ratio_str(cp[b], cp[a])}) · "
                       f"throughput ที่ขั้นความจุ {num(la['throughput_rps'], 2)} → {num(lb['throughput_rps'], 2)} rps")
    out.append("หมายเหตุ: ข้อสังเกตข้างต้นมาจาก `summary.json` อย่างเดียว · การยืนยันว่าเป็น GPU, CPU, NGINX หรือการ batch ต้องดู "
               "`heartbeat.jsonl` (หน่วยความจำและ util ของ GPU) ซึ่งอยู่บน branch `evidence-live` และไม่ได้อ่านในรอบนี้")
    return out


def overfit_analysis(tr: dict) -> dict:
    ep = tr["epochs"]
    both = {e: v for e, v in ep.items() if v.get("train_loss") is not None and v.get("val_loss") is not None}
    if len(both) < 2:
        return {"ok": False}
    e_best = min(both, key=lambda e: both[e]["val_loss"])
    e_last = max(both)
    cited = sorted({e for e in (BASELINE_EPOCH, e_best, e_last) if e in both})
    tb, vb = both[e_best]["train_loss"], both[e_best]["val_loss"]
    tl_, vl = both[e_last]["train_loss"], both[e_last]["val_loss"]
    rise = (vl - vb) / vb if vb else 0
    drop = (tb - tl_) / tb if tb else 0
    after = [e for e in both if e > e_best]
    if e_last > e_best and rise > 0.05 and tl_ < tb:
        verdict = "overfit"
    elif e_last > e_best and rise > 0.02:
        verdict = "weak"
    else:
        verdict = "none"
    gap0 = both[min(both)]["val_loss"] - both[min(both)]["train_loss"]
    gap1 = vl - tl_
    return {"ok": True, "both": both, "e_best": e_best, "e_last": e_last, "cited": cited, "rise": rise, "drop": drop,
            "verdict": verdict, "after": after, "tb": tb, "vb": vb, "tl": tl_, "vl": vl, "gap0": gap0, "gap1": gap1,
            "first": min(both)}


# ================================================================= COMPARE.md
def write_compare(hw: Path, tr: dict, hidden: dict, wrong: dict, charts: dict, charts_rel: str) -> Path:
    d = hw / "results" / "train"
    mt = tr["metrics"]
    b, t = mt["baseline"], mt["trained"]
    cfg, card, ck = tr["cfg"], tr["card"], tr["checks"]
    thr = ck["conf_thresholds"]
    L = []
    A = L.append
    A("# เปรียบเทียบ Baseline กับโมเดลที่เทรน · CoolerCheck")
    A("")
    A(f"ข้อ 10 · แทร็ก A · ป้ายเครื่อง `{tr['tag']}` · เอกสารนี้สร้างอัตโนมัติด้วย "
      "[`hw/tools/report/make_report.py`](../../tools/report/make_report.py) จากไฟล์ผลดิบ · **ห้ามแก้ตัวเลขด้วยมือ** "
      "(รันสคริปต์ใหม่แทน)")
    A("")
    delta = t["status_agreement"] - b["status_agreement"]
    A("## 1. สรุป")
    A("")
    A(f"- **status_agreement บน validation** (ตัวชี้วัดหลัก): Baseline **{fmt_tenths(b['status_agreement'])}** → "
      f"โมเดลที่เทรน **{fmt_tenths(t['status_agreement'])}** (ส่วนต่าง **{fmt_signed_tenths(delta)}** จุดร้อยละ)")
    A(f"- **wape_total**: Baseline {fmt_tenths(b['wape_total'])}% → โมเดลที่เทรน {fmt_tenths(t['wape_total'])}% "
      f"(ส่วนต่าง {fmt_signed_tenths(t['wape_total'] - b['wape_total'])} · ยิ่งต่ำยิ่งดี)")
    A(f"- เกณฑ์ของโจทย์วัดบน **ชุดลับ** (โมเดลที่เทรน − Baseline ≥ {frac_dp(TARGET_DELTA, 1)} และโมเดลที่เทรน ≥ "
      f"{frac_dp(TARGET_STATUS_AGREEMENT, 1)}) · ตัวเลขข้างบนเป็นผลบน validation เท่านั้น ใช้เป็นตัวแทน ไม่ใช่ผลตัดสิน "
      "(ชุดเทรนส่วนมากเป็นตู้เต็ม ส่วน validation มีตู้ที่ของเหลือน้อยมาก การกระจายต่างกัน)")
    A("")
    A("## 2. ตารางบน validation")
    A("")
    A(f"คำนวณใหม่จาก `val_predictions.jsonl` ตามสูตร PROBLEM §6 · M = **{num(t['M'])}** ภาพ · ปัดครึ่งขึ้นทศนิยม 1 ตำแหน่ง · "
      "บรรทัดที่ `answer` เป็น `null` นับเป็นสถานะไม่ตรงและใช้จำนวน 0")
    A("")
    rows = []
    def r(name, key, direction):
        bv, tv = b[key], t[key]
        d_ = tv - bv
        if d_ == 0:
            word = "เท่าเดิม"
        else:
            better = d_ > 0 if direction == "สูง" else d_ < 0
            word = "ดีขึ้น" if better else "แย่ลง"
        rows.append([name, f"ยิ่ง{direction}ยิ่งดี", fmt_tenths(bv), fmt_tenths(tv), f"{fmt_signed_tenths(d_)} ({word})"])
    r("`status_agreement` (%)", "status_agreement", "สูง")
    r("`wape_cola` (%)", "wape_cola", "ต่ำ")
    r("`wape_fanta` (%)", "wape_fanta", "ต่ำ")
    r("`wape_sprite` (%)", "wape_sprite", "ต่ำ")
    r("`wape_total` (%)", "wape_total", "ต่ำ")
    A(md_table(["ตัวชี้วัด", "ทิศทาง", "Baseline (จบ epoch 3)", "โมเดลที่เทรน (best.pt)", "ส่วนต่าง (เทรน − Baseline)"], rows,
               ["---", "---", "---:", "---:", "---:"]))
    A("")
    A(f"จำนวนภาพที่สถานะตรงเฉลย: Baseline {num(b['agree'])} จาก {num(b['M'])} · โมเดลที่เทรน {num(t['agree'])} จาก {num(t['M'])}")
    A("")
    A("![ภาพเปรียบเทียบ Baseline กับโมเดลที่เทรนบน validation: status_agreement, WAPE และจำนวนภาพในแต่ละสถานะ]"
      f"({charts_rel}/{charts['val_compare']})")
    A("")
    A("**ค่าที่ใช้เทรนและวัด** (จาก `train-config.json` · `model-card.json` · `val_predictions.jsonl`)")
    A("")
    ep_cfg = cfg.get("epochs")
    secs = card.get("train_seconds")
    kv = [
        ["โมเดลตั้งต้น", cfg.get("base_model", "—")],
        ["จำนวน epoch", num(ep_cfg) if ep_cfg is not None else "—"],
        ["batch size", cfg.get("batch_size", "—")],
        ["learning rate", cfg.get("learning_rate", "—")],
        ["`imgsz` (เทรน)", cfg.get("image_size", "—")],
        ["`imgsz` ที่ใช้วัด (Baseline · โมเดลที่เทรน)",
         f"{', '.join(map(str, ck['imgsz_baseline'])) or '—'} · {', '.join(map(str, ck['imgsz_trained'])) or '—'}"],
        ["`conf_threshold` ที่ใช้ (ใน train-config · ใน raw ทุกบรรทัด)",
         f"{cfg.get('conf_threshold', '—')} · {', '.join(map(str, thr)) or '—'}"],
        ["checkpoint ที่เลือก (เลือกจาก validation)", cfg.get("selected_checkpoint", "—")],
        ["`best_epoch`", card.get("best_epoch", "—")],
        ["seed", cfg.get("seed", "—")],
        ["เวลาเทรน", (f"{num(secs)} วินาที ({frac_dp(Fraction(str(secs)) / 60, 1)} นาที)" if secs is not None else "—")],
        ["จำนวน optimizer step ในล็อก", num(tr["n_steps"])],
    ]
    A(md_table(["รายการ", "ค่า"], kv))
    A("")
    A("**ตรวจความสอดคล้องของไฟล์** (นับจากไฟล์จริง)")
    A("")
    cr = []
    def chk(name, ok, detail):
        cr.append([name, ICON[PASS] if ok else ICON[FAIL], detail])
    chk(f"ครบ {VAL_EXPECT_M} ภาพ ทั้ง 2 โมเดล", ck["M"] == VAL_EXPECT_M and ck["only_one_side"] == 0,
        f"id ที่มีทั้งสองโมเดล {num(ck['M'])} · บรรทัด Baseline {num(ck['lines_baseline'])} · โมเดลที่เทรน {num(ck['lines_trained'])}")
    chk("ไม่มี id ซ้ำ", ck["duplicates"] == 0, f"ซ้ำ {ck['duplicates']} บรรทัด")
    chk("`answer` = นับกรอบ `conf` ≥ `conf_threshold` จาก `raw`",
        ck["answer_mismatch_baseline"] + ck["answer_mismatch_trained"] == 0,
        f"ไม่ตรง: Baseline {ck['answer_mismatch_baseline']} · โมเดลที่เทรน {ck['answer_mismatch_trained']} บรรทัด")
    chk("ใช้ `conf_threshold` ค่าเดียวทั้งไฟล์", len(thr) == 1, f"พบ {len(thr)} ค่า: {', '.join(map(str, thr)) or '—'}")
    chk("`imgsz` เท่ากันทั้ง 2 โมเดล", ck["imgsz_baseline"] == ck["imgsz_trained"] and len(ck["imgsz_trained"]) == 1,
        f"{ck['imgsz_baseline']} · {ck['imgsz_trained']}")
    chk("เฉลย (`truth`) ตรงกันทั้ง 2 โมเดล", ck["truth_differs"] == 0, f"ต่างกัน {ck['truth_differs']} ภาพ")
    chk("`answer` เป็น `null`", True, f"Baseline {ck['null_baseline']} · โมเดลที่เทรน {ck['null_trained']} บรรทัด (นับเป็นผิด)")
    A(md_table(["รายการตรวจ", "ผล", "รายละเอียด"], cr))
    A("")

    # ---- กราฟ loss / metric
    A("## 3. กราฟ loss และ metric")
    A("")
    A(f"![train_loss และ val_loss ต่อ epoch พร้อมเส้นแสดงจุดที่ได้ baseline.pt]({charts_rel}/{charts['loss']})")
    A("")
    A(f"![ตัวชี้วัด val_metric (mAP50) บน validation ต่อ epoch]({charts_rel}/{charts['metric']})")
    A("")
    A("`train_loss` เฉลี่ยต่อ epoch จาก `train-log.csv` · `val_loss` และ `val_metric` จาก `val-log.csv` · "
      "เส้นประ = จุดที่บันทึก `baseline.pt` (จบ epoch 3) · ดาว = จุดที่ val_loss ต่ำสุด / checkpoint ที่เลือก")
    A("")

    # ---- Overfitting
    A("## 4. Overfitting")
    A("")
    oa = overfit_analysis(tr)
    if not oa["ok"]:
        A("ไม่มีข้อมูล epoch ที่มีทั้ง `train_loss` และ `val_loss` อย่างน้อย 2 epoch จึงสรุปไม่ได้")
    else:
        both = oa["both"]
        A("**ค่าจากล็อก** (`train_loss` = ค่าเฉลี่ยของทุก step ใน epoch นั้น · `val_loss` และ `val_metric` ต่อ epoch)")
        A("")
        cited = oa["cited"]
        show = sorted(set(cited) | ({e for e in both if (e - min(both)) % 5 == 0} if len(both) > 14 else set(both)))
        rows = []
        for e in show:
            v = both[e]
            tag = []
            if e == BASELINE_EPOCH:
                tag.append("baseline.pt")
            if e == oa["e_best"]:
                tag.append("val_loss ต่ำสุด")
            if e == oa["e_last"]:
                tag.append("epoch สุดท้าย")
            if str(card.get("best_epoch")) == str(e):
                tag.append("checkpoint ที่เลือก")
            rows.append([e, f"{v['train_loss']:.4f}", f"{v['val_loss']:.4f}",
                         f"{v['val_loss'] - v['train_loss']:+.4f}",
                         f"{v['val_metric']:.4f}" if v.get("val_metric") is not None else "—", " · ".join(tag) or ""])
        A(md_table(["epoch", "train_loss", "val_loss", "val_loss − train_loss", "val_metric (mAP50)", "หมายเหตุ"], rows,
                   ["---:", "---:", "---:", "---:", "---:", "---"]))
        A("")
        eb, el = oa["e_best"], oa["e_last"]
        if oa["verdict"] == "overfit":
            head = "**ข้อสรุป: มีสัญญาณ Overfitting**"
            body = (f"หลัง epoch {eb} (val_loss ต่ำสุด {oa['vb']:.4f}) `train_loss` ยังลดจาก {oa['tb']:.4f} เป็น {oa['tl']:.4f} "
                    f"ที่ epoch {el} (ลด {frac_dp(Fraction(str(oa['drop'])) * 100, 1)}%) แต่ `val_loss` กลับสูงขึ้นเป็น {oa['vl']:.4f} "
                    f"(เพิ่ม {frac_dp(Fraction(str(oa['rise'])) * 100, 1)}%) · ช่องว่าง val_loss − train_loss เปลี่ยนจาก "
                    f"{oa['gap0']:+.4f} (epoch {oa['first']}) เป็น {oa['gap1']:+.4f} (epoch {el})")
        elif oa["verdict"] == "weak":
            head = "**ข้อสรุป: มีสัญญาณอ่อน ๆ ของ Overfitting**"
            body = (f"`val_loss` ต่ำสุดที่ epoch {eb} ({oa['vb']:.4f}) แล้วขึ้นเล็กน้อยเป็น {oa['vl']:.4f} ที่ epoch {el} "
                    f"(เพิ่ม {frac_dp(Fraction(str(oa['rise'])) * 100, 1)}%) ขณะที่ `train_loss` {oa['tb']:.4f} → {oa['tl']:.4f}")
        else:
            head = "**ข้อสรุป: ยังไม่พบสัญญาณ Overfitting ที่ชัดเจน**"
            if eb == el:
                body = (f"`val_loss` ต่ำสุดที่ epoch สุดท้าย ({el}) = {oa['vl']:.4f} และ `train_loss` ที่ epoch เดียวกัน = {oa['tl']:.4f} · "
                        "val_loss ยังไม่กลับขึ้น")
            else:
                body = (f"`val_loss` ต่ำสุดที่ epoch {eb} ({oa['vb']:.4f}) และที่ epoch {el} เป็น {oa['vl']:.4f} "
                        f"(เปลี่ยน {frac_dp(abs(Fraction(str(oa['rise']))) * 100, 1)}%{'' if oa['rise'] >= 0 else ' ลดลง'}) "
                        f"ขณะที่ `train_loss` {oa['tb']:.4f} → {oa['tl']:.4f}")
        A(f"{head} · {body}")
        A("")
        A("ข้อควรระวังในการอ่าน: `train_loss` วัดระหว่างเทรนด้วย augmentation ส่วน `val_loss` วัดหลังจบ epoch ไม่มี augmentation "
          "และ validation มีตู้ที่ของเหลือน้อยมากกว่าชุดเทรน จึงเทียบระดับค่าโดยตรงไม่ได้ ดูแนวโน้มของแต่ละเส้นเป็นหลัก")
        A("")
        A("**สิ่งที่ควรทำต่อ**")
        A("")
        sug = []
        if oa["verdict"] in ("overfit", "weak"):
            sug.append(f"หยุดเทรนก่อนหรือใช้ early stopping ที่ราว epoch {eb} และใช้ checkpoint ตาม val_loss/val_metric (ระบบเลือกจาก validation อยู่แล้ว)")
            sug.append("เพิ่ม augmentation (สี · ความสว่าง · การลบหรือบังขวดบางส่วน) หรือเพิ่ม weight decay เพื่อลดการจำภาพเทรน")
        else:
            sug.append(f"เพิ่มจำนวน epoch หรือ `imgsz` แล้วดูว่า val_loss และ status_agreement ดีขึ้นอีกหรือไม่ เพราะ val_loss ยังไม่กลับขึ้นภายใน {el} epoch")
        sug.append("เพิ่มภาพตู้ที่ของเหลือน้อยเข้าชุดเทรน (หรือสุ่มลบขวดจากภาพตู้เต็ม) เพราะชุดเทรนส่วนมากเป็นตู้เต็ม "
                   "ขณะที่สถานะ WARN/ALERT ต้องการความแม่นเมื่อมีขวดน้อย (PROBLEM §2)")
        for s_ in sug:
            A(f"- {s_}")
    A("")

    # ---- ชุดลับ
    A("## 5. ชุดวัดผลลับ · รายการที่โมเดลที่เทรนตอบผิด")
    A("")
    hp = hidden["per"]
    A("สคริปต์ไม่มีเฉลยของชุดลับ จึง **ไม่เดา** ว่าข้อไหนผิด · รายการด้านล่างมาจากไฟล์ "
      "`hw/results/train/hidden-wrong-ids.json` ที่คนตรวจด้วยตาจากภาพจริงแล้วเติมเอง "
      f"(แม่แบบ: [`hw/tools/report/hidden-wrong-ids.template.json`](../../tools/report/hidden-wrong-ids.template.json) · "
      f"ต้องมี {HIDDEN_IDS_MIN}–{HIDDEN_IDS_MAX} id)")
    A("")
    hrows = []
    for m, nm in (("baseline", "Baseline"), ("trained", "โมเดลที่เทรน")):
        h = hp[m]
        hrows.append([nm, num(h["lines"]), num(h["errors"]),
                      " · ".join(f"{s} {h['dist'].get(s, 0)}" for s in STATUSES + ("null",) if h["dist"].get(s, 0)) or "—"])
    A("**ข้อเท็จจริงจากไฟล์ผลชุดลับ** (ไม่ใช่การตรวจถูกผิด)")
    A("")
    A(md_table(["โมเดล", "บรรทัดใน predictions", "ตอบไม่สำเร็จ (`answer` เป็น null หรือมี `error`)", "สถานะที่โมเดลทำนาย (จำนวนภาพ)"],
               hrows, ["---", "---:", "---:", "---"]))
    A("")
    A(f"จำนวนรายการใน `manifest.csv` = {num(len(hidden['manifest_ids']))} (โจทย์กำหนด {HIDDEN_EXPECT_M}) · "
      f"id ที่ขาดจาก predictions: Baseline {len(hp['baseline']['missing'])} · โมเดลที่เทรน {len(hp['trained']['missing'])}")
    A("")
    if wrong["state"] == "missing":
        A("> ⏳ **ยังไม่มีข้อมูล** · ไม่พบ `hw/results/train/hidden-wrong-ids.json` · ต้องให้คนเปิดภาพชุดลับเทียบกับผลของโมเดลด้วยตา "
          f"แล้วสร้างไฟล์ตามแม่แบบ ({HIDDEN_IDS_MIN}–{HIDDEN_IDS_MAX} id พร้อมสาเหตุ) จากนั้นรัน `make_report.py` อีกครั้ง")
    else:
        if wrong["state"] == "invalid":
            A("> ⚠ **ไฟล์ยังไม่ครบเกณฑ์** (ตรวจแล้วพบ)")
            for p_ in wrong["problems"]:
                A(f"> - {p_}")
            A("")
        if wrong["items"]:
            rows = []
            tr_rows = hidden["per"]["trained"]["rows"]
            for it in wrong["items"]:
                pr = tr_rows.get(it["id"])
                ans = pr.get("answer") if pr else None
                a_txt = (f"{ans['cola']} · {ans['fanta']} · {ans['sprite']}" if ans else "null") if pr else "ไม่พบใน predictions"
                st = (status_of(ans) or "null") if pr else "—"
                rows.append([f"`{it['id']}`", a_txt, st, it["cause"] or "—"])
            A(f"ตรวจโดย: {wrong.get('reviewer') or '—'} · เมื่อ: {wrong.get('reviewed_at') or '—'} · จำนวน {len(wrong['items'])} id")
            A("")
            A(md_table(["id", "คำตอบของโมเดล (cola · fanta · sprite)", "สถานะที่ทำนาย", "สาเหตุที่ผิด (ผู้ตรวจเขียน)"], rows))
        A("")
    A("")
    A("## 6. ไฟล์ที่ใช้")
    A("")
    A("`results/train/val_predictions.jsonl` · `train-log.csv` · `val-log.csv` · `train-config.json` · `model-card.json` · "
      "`results/quality/manifest.csv` · `predictions.jsonl` · `baseline_predictions.jsonl` · `hidden-wrong-ids.json` (คนเติม) · "
      "สร้างซ้ำ: `python3 hw/tools/report/make_report.py`")
    p = d / "COMPARE.md"
    p.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8")
    return p


# ================================================================= SERVING.md
def write_serving(hw: Path, sv: dict, tr_tag: str, charts: dict, charts_rel: str, tl: dict | None) -> Path:
    d = hw / "results" / "serving"
    ratios = serving_ratios(sv)
    cp = ratios["cap"]
    fo = sv["fo"]
    slo = sv["slo"]
    L = []
    A = L.append
    A("# ผล Serving · CoolerCheck")
    A("")
    A(f"ข้อ 10 · แทร็ก A · ป้ายเครื่อง `{tr_tag}` · เอกสารนี้สร้างอัตโนมัติด้วย "
      "[`hw/tools/report/make_report.py`](../../tools/report/make_report.py) จาก `summary.json` "
      "(และ `loadgen_raw.jsonl` สำหรับเส้นเวลา Failover) · **ห้ามแก้ตัวเลขด้วยมือ**")
    A("")
    A(f"**SLO ของข้อนี้:** p95 ของ `latency_ms` ไม่เกิน **{slo['p95']:,} ms** และ error rate ต่ำกว่า **{slo['err']}%** · "
      "ความจุ = ค่า N สูงสุดในขั้นที่รันและผ่าน SLO (นับรอบที่ 1) · วัดผ่าน NGINX `127.0.0.1:8080` · "
      "ผู้ใช้ closed-loop · think time 0 วินาที · warm-up 10 วินาที + วัด 60 วินาทีต่อขั้น")
    A("")
    A("## 1. ความจุของ 3 แบบ")
    A("")
    rows = []
    for c in CONFIGS:
        lv = level_at(sv, c, cp[c]) if cp[c] else None
        rows.append([CONFIG_NAME[c], f"**{cp[c]}**",
                     num(lv["p95_ms"]) if lv else "—",
                     num(lv["throughput_rps"], 2) if lv else "—",
                     (num(lv["error_rate_pct"], 2) + "%") if lv else "—"])
    A(md_table(["แบบ", "ความจุ (ผู้ใช้พร้อมกัน)", "p95 ที่ขั้นความจุ (ms)", "throughput ที่ขั้นความจุ (rps)", "error rate ที่ขั้นความจุ"],
               rows, ["---", "---:", "---:", "---:", "---:"]))
    A("")
    A(md_table(["อัตราส่วน", "ค่า", "ที่มา"],
               [["c2 ÷ c1", f"**{ratios['c2_c1']}**", f"{cp['c2']} ÷ {cp['c1']}"],
                ["c3 ÷ c2", f"**{ratios['c3_c2']}**", f"{cp['c3']} ÷ {cp['c2']}"]],
               ["---", "---:", "---"]))
    A("")
    A(f"![ความจุของ 3 แบบเป็นแท่ง พร้อมอัตราส่วน c2 ต่อ c1 และ c3 ต่อ c2]({charts_rel}/{charts['capacity']})")
    A("")
    A("## 2. ผลรายขั้น")
    A("")
    A(f"![p95 latency, throughput และ error rate ของแต่ละขั้นผู้ใช้พร้อมกัน แยก 3 แบบ]({charts_rel}/{charts['levels']})")
    A("")
    for c in CONFIGS:
        A(f"### {CONFIG_NAME[c]}")
        A("")
        rows = []
        for lv in sv["cfg"][c]["levels"]:
            rows.append([lv["n"], num(lv.get("requests")), num(lv.get("error_rate_pct"), 2) + "%" if lv.get("error_rate_pct") is not None else "—",
                         num(lv.get("p95_ms")), num(lv.get("throughput_rps"), 2),
                         "✅ ผ่าน" if lv.get("pass") else "❌ ไม่ผ่าน"])
        if not rows:
            A("ไม่มีขั้นที่รัน")
        else:
            A(md_table(["N (ผู้ใช้)", "คำขอที่นับ", "error rate", "p95 (ms)", "throughput (rps)", "SLO"], rows,
                       ["---:", "---:", "---:", "---:", "---:", "---"]))
        extra = len(sv["cfg"][c]["all_levels"]) - len(sv["cfg"][c]["levels"])
        if extra:
            A("")
            A(f"มีขั้นที่รันซ้ำ (รอบ ≥ 2) อีก {extra} รายการใน `summary.json` · ตารางนี้ใช้รอบที่ 1 ตามนิยามของ `hw_checker`")
        A("")
    A("## 3. ค่าที่ตั้งจริง")
    A("")
    sc = sv["sconf"]
    rows = []
    for c in CONFIGS:
        cf = sv["conf"][c]
        procs = f"{cf['gpu0']} (GPU 0)" + (f" + {cf['gpu1']} (GPU 1)" if cf["gpu1"] else "")
        mb = (sc.get(c) or {}).get("max_batch") if isinstance(sc.get(c), dict) else None
        if mb is None and c == "c1":
            mb_txt = "1 (นิยามของแบบ c1: ทีละรูป)"
        elif mb is None:
            mb_txt = "⚠ ไม่มีบันทึกในไฟล์ผล"
        else:
            mb_txt = str(mb)
        bw = (sc.get(c) or {}).get("batch_wait_ms") if isinstance(sc.get(c), dict) else None
        rows.append([c, procs, f"{len(cf['upstreams'])}", mb_txt, f"{bw} ms" if bw is not None else "—",
                     "ไม่ใช้ (แทร็ก B)", ", ".join(cf["max_fails"]) or "—", ", ".join(cf["fail_timeout"]) or "—",
                     "`least_conn`" if cf["least_conn"] else "ไม่ใช่ least_conn", f"`{cf['file']}`"])
    A(md_table(["แบบ", "จำนวน process", "upstream ใน NGINX", "`MAX_BATCH`", "รอ batch", "`max-num-seqs`", "`max_fails`", "`fail_timeout`",
                "การกระจายงาน", "ไฟล์ที่อ่าน"], rows))
    A("")
    A("จำนวน process · `max_fails` · `fail_timeout` อ่านจากสำเนา NGINX ที่ระบบบันทึกไว้ใน `results/serving/` "
      "(ไม่ใช่ค่าที่พิมพ์ในเอกสาร) · `MAX_BATCH` อ่านจาก `results/serving/serving-config.json` ถ้ามี "
      "(รูปแบบ `{\"c2\": {\"max_batch\": …, \"batch_wait_ms\": …}, …}` · เป็นผลของ `cluster.sh up-*`)")
    if any("⚠" in r_[3] for r_ in rows):
        A("")
        A("> ⚠ ไม่พบ `MAX_BATCH` ของ c2/c3 ในไฟล์ผล · ไม่เดาค่า · ให้เก็บผลของ `cluster.sh up-c2` / `up-c3` ลง `serving-config.json` แล้วรันสคริปต์ใหม่")
    A("")
    A("## 4. Failover (แบบที่ 3)")
    A("")
    A(f"ผู้ใช้ {fo.get('n_users', '—')} คน · 90 วินาที · หยุด process ของกลุ่ม GPU 1 ที่วินาทีที่ 30 "
      f"(จริง {num(fo['stop_offset_s'], 1) if fo.get('stop_offset_s') is not None else '—'} วินาที)")
    A("")
    rows = []
    for a, b_, lab in ((0, 30, "ก่อนหยุด"), (30, 40, "ช่วงเปลี่ยนผ่าน"), (40, 90, "หลังเปลี่ยนผ่าน (ใช้ตัดสิน)")):
        rq = fo.get(f"requests_{a}_{b_}")
        er = fo.get(f"errors_{a}_{b_}")
        rows.append([f"[{a}, {b_}) วินาที", lab, num(rq) if rq is not None else "—", num(er)])
    A(md_table(["ช่วง", "ความหมาย", "คำขอ", "error"], rows, ["---", "---", "---:", "---:"]))
    A("")
    A(f"**ผล Failover: {'✅ ผ่าน' if fo.get('pass') else '❌ ไม่ผ่าน'}** (ผ่านเมื่อ error ของช่วง [40, 90) = 0 · ได้ {num(fo.get('errors_40_90'))})")
    A("")
    if sv["tl"].get("stopped_upstreams"):
        A(f"upstream ที่หยุด: {', '.join('`' + u + '`' for u in sv['tl']['stopped_upstreams'])} · "
          f"เวลาหยุด `{sv['tl'].get('stop_utc', '—')}` · เปิดกลับ `{sv['tl'].get('restart_utc', '—')}`")
        A("")
    A(f"![จำนวน error ต่อช่วง Failover และเส้นเวลาของคำขอกับ error]({charts_rel}/{charts['failover']})")
    A("")
    A("ตารางใช้จำนวนจาก `summary.json` (คำขอที่เริ่มก่อนวินาทีที่ 30 แต่ยังไม่จบตอนหยุด upstream นับเป็นช่วง [30, 40))")
    if tl:
        w = tl["windows"]
        A("")
        A(f"เส้นเวลาในภาพคำนวณใหม่จาก `loadgen_raw.jsonl` (รอบที่ {tl['run']}) ด้วยกติกาเดียวกัน · คำขอที่ค้างตอนหยุด "
          f"{tl['moved'][0]} รายการ (error {tl['moved'][1]}) อยู่ในช่อง 30–35 วินาที · error รวมต่อช่วงในเส้นเวลา "
          f"{w['0_30'][1]} · {w['30_40'][1]} · {w['40_90'][1]} " + ("= ตาราง" if not tl["diff"] else "**≠ ตาราง**"))
        for d_ in tl["diff"]:
            A(f"> ⚠ ไม่ตรง {d_}")
    A("")
    A("## 5. คอขวด")
    A("")
    for s_ in bottleneck_lines(sv):
        A(f"- {s_}")
    A("")
    p = d / "SERVING.md"
    p.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8")
    return p


# ================================================================= DELIVERY.md
def compress_tcs(tcs: list[str]) -> str:
    """TC-R1-1, TC-R1-2, TC-R1-3 → TC-R1-1…3"""
    groups: list[list] = []
    for t in tcs:
        m = re.fullmatch(r"(TC-[A-Z]+\d*-)(\d+)", t)
        pre, n = m.group(1), int(m.group(2))
        if groups and groups[-1][0] == pre and groups[-1][2] == n - 1:
            groups[-1][2] = n
        else:
            groups.append([pre, n, n])
    out = []
    for pre, a, b in groups:
        out.append(f"{pre}{a}" if a == b else f"{pre}{a}–{b}")
    return " · ".join(out)


def nfr_eval(code, sv, tr, hidden, docs, card, cfg):
    """ประเมิน NFR ที่วัดจากไฟล์ผล (ไม่มี TC) → (สถานะ, ข้อความ)"""
    slo = sv["slo"]
    cap = sv["cfg"]["c3"]["capacity"]
    lv = level_at(sv, "c3", cap) if cap else None
    if code == "NFR-01":
        if not lv:
            return FAIL, "c3 ไม่มีขั้นที่ผ่าน SLO (ความจุ 0)"
        ok = lv["p95_ms"] is not None and lv["p95_ms"] <= slo["p95"]
        return (PASS if ok else FAIL), f"c3 p95 = {num(lv['p95_ms'])} ms ที่ N = {lv['n']} (เกณฑ์ ≤ {slo['p95']:,})"
    if code == "NFR-02":
        if not lv:
            return FAIL, "c3 ไม่มีขั้นที่ผ่าน SLO"
        ok = Fraction(str(lv["error_rate_pct"])) < Fraction(str(slo["err"]))
        return (PASS if ok else FAIL), f"c3 error = {num(lv['error_rate_pct'], 2)}% ที่ N = {lv['n']} (เกณฑ์ < {slo['err']}%)"
    if code == "NFR-04":
        ok = bool(sv["fo"].get("pass"))
        return (PASS if ok else FAIL), f"error ช่วง [40,90) = {num(sv['fo'].get('errors_40_90'))}"
    if code == "NFR-03":
        b, t = tr["metrics"]["baseline"]["status_agreement"], tr["metrics"]["trained"]["status_agreement"]
        tch = hidden.get("teacher")
        if tch and tch.get("trained_status_agreement") is not None and tch.get("baseline_status_agreement") is not None:
            tv = Fraction(str(tch["trained_status_agreement"]))
            bv = Fraction(str(tch["baseline_status_agreement"]))
            ok = tv >= TARGET_STATUS_AGREEMENT and tv - bv >= TARGET_DELTA
            return (PASS if ok else FAIL), (f"ชุดลับ (ผู้สอนแจ้ง): เทรน {frac_dp(tv, 1)} · Baseline {frac_dp(bv, 1)} "
                                           f"(เกณฑ์ ≥ {frac_dp(TARGET_STATUS_AGREEMENT, 1)} และเหนือ Baseline ≥ {frac_dp(TARGET_DELTA, 1)})")
        d_ = Fraction(t - b, 10)
        txt = (f"validation: เทรน {fmt_tenths(t)} · Baseline {fmt_tenths(b)} · ส่วนต่าง {fmt_signed_tenths(t - b)} "
               f"(เกณฑ์ชุดลับ ≥ {frac_dp(TARGET_STATUS_AGREEMENT, 1)} และเหนือ Baseline ≥ {frac_dp(TARGET_DELTA, 1)} · ผู้สอนยังไม่แจ้ง)")
        if d_ < TARGET_DELTA or Fraction(t, 10) < TARGET_STATUS_AGREEMENT:
            return FAIL, txt + " · บน validation ยังไม่ถึงเกณฑ์"
        return PEND, txt
    if code == "NFR-08":
        secs = card.get("train_seconds")
        ep = cfg.get("epochs")
        if secs is None or ep is None:
            return PEND, "ไม่มี train_seconds หรือ epochs ในไฟล์ผล"
        ok = Fraction(str(secs)) <= TRAIN_MAX_SECONDS and int(ep) >= MIN_EPOCHS
        return (PASS if ok else FAIL), f"เทรน {frac_dp(Fraction(str(secs)) / 60, 1)} นาที · {ep} epoch (เกณฑ์ ≤ 60 นาที · ≥ {MIN_EPOCHS} epoch)"
    return None


def story_rows(docs, sv, tr, hidden):
    res = docs["results"]
    out = []
    for s in docs["stories"]:
        tcs: list[str] = []
        evid: list[str] = []
        stat = []
        for rq in s["reqs"]:
            for tc in docs["trace"].get(rq, []):
                if tc not in tcs:
                    tcs.append(tc)
            ne = nfr_eval(rq, sv, tr, hidden, docs, tr["card"], tr["cfg"]) if rq.startswith("NFR") else None
            if ne:
                stat.append(ne[0])
                evid.append(f"{rq}: {ne[1]}")
            elif rq.startswith("NFR") and not docs["trace"].get(rq):
                pass
        tstat = [res[t]["status"] for t in tcs if t in res]
        n_ok = sum(1 for x in tstat if x == PASS)
        n_bad = sum(1 for x in tstat if x == FAIL)
        stat += tstat
        if not stat:
            final = PEND
        elif FAIL in stat:
            final = FAIL
        elif PEND in stat:
            final = PEND
        else:
            final = PASS
        out.append({**s, "tcs": tcs, "n_ok": n_ok, "n_bad": n_bad, "n_tc": len(tcs), "evid": evid, "final": final,
                    "bad_tcs": [t for t in tcs if res.get(t, {}).get("status") == FAIL]})
    return out


def write_delivery(hw: Path, tr, sv, hidden, wrong, docs, cost, charts, charts_rel, tl) -> tuple[Path, dict]:
    res = docs["results"]
    mt = tr["metrics"]
    b, t = mt["baseline"], mt["trained"]
    ratios = serving_ratios(sv)
    cp = ratios["cap"]
    card, cfg = tr["card"], tr["cfg"]
    fo = sv["fo"]
    slo = sv["slo"]
    stories = story_rows(docs, sv, tr, hidden)
    # ---- ตัวนับ TC
    cnt = {"P1": [0, 0, 0], "P2": [0, 0, 0]}
    for code, r in res.items():
        k = "P1" if "P1" in r["p"] else "P2"
        cnt[k][0 if r["status"] == PASS else (1 if r["status"] == FAIL else 2)] += 1
    n_tc = len(res)
    n_pass = sum(v[0] for v in cnt.values())
    # ---- ตัวขวางการส่งมอบ
    blockers: list[str] = []
    pending: list[str] = []
    for k, v in docs["exit_rep"].items():
        if v["status"] == FAIL:
            plan = docs["exit_plan"].get(k, {}).get("cond", "")
            blockers.append(f"Exit Criteria {k} ไม่ผ่าน · {short(strip_md(plan), 90)} · ผลจริง: {short(strip_md(v['actual']), 120)}")
        elif v["status"] == PEND:
            pending.append(f"Exit Criteria {k} ยังไม่มีผลตัดสิน")
    for s in stories:
        if s["prio"] == "Must" and s["final"] == FAIL:
            blockers.append(f"{s['id']} (Must) ไม่ผ่าน · " + (", ".join(s["bad_tcs"]) or "; ".join(s["evid"])))
        if s["prio"] == "Must" and s["final"] == PEND:
            pending.append(f"{s['id']} (Must) ยังรอยืนยัน · " + ("; ".join(e for e in s["evid"]) or "ไม่มี Test Case"))
    for c in CONFIGS:
        if cp[c] == 0:
            blockers.append(f"{c} ไม่มีขั้นที่ผ่าน SLO (ความจุ 0)")
    if not fo.get("pass"):
        blockers.append(f"Failover ไม่ผ่าน · error ช่วง [40,90) = {num(fo.get('errors_40_90'))}")
    qs, qt = nfr_eval("NFR-03", sv, tr, hidden, docs, card, cfg)
    if qs == FAIL:
        blockers.append("คุณภาพโมเดลไม่ถึงเกณฑ์ · " + qt)
    elif qs == PEND:
        pending.append("คุณภาพบนชุดลับ · ผู้สอนยังไม่แจ้งผล (บน validation ถึงเกณฑ์แล้ว)")
    ns, nt = nfr_eval("NFR-08", sv, tr, hidden, docs, card, cfg)
    if ns == FAIL:
        blockers.append("เวลาเทรนหรือจำนวน epoch ไม่ถึงเกณฑ์ · " + nt)
    if wrong["state"] != "ok":
        pending.append("รายการชุดลับที่ตอบผิด (3–10 id) ยังไม่มีหรือไม่ครบ · ต้องให้คนตรวจด้วยตา (ไฟล์ `hidden-wrong-ids.json`)")
    sc = sv["sconf"]
    if not all(isinstance(sc.get(c), dict) and sc[c].get("max_batch") is not None for c in ("c2", "c3")):
        pending.append("ค่า `MAX_BATCH` ของ c2/c3 ไม่มีในไฟล์ผล (`serving-config.json`) · SERVING.md ยังเขียนค่าที่ตั้งจริงไม่ครบ")
    if cost["total"] is None:
        pending.append("อ่านยอดรวมจาก `results/cost.md` ไม่ได้")
    chk = tr["checks"]
    if chk["M"] != VAL_EXPECT_M or chk["answer_mismatch_baseline"] + chk["answer_mismatch_trained"]:
        blockers.append("ไฟล์ val_predictions.jsonl ไม่ครบหรือ `answer` ไม่ตรง `raw` (ดู COMPARE.md ข้อ 2)")
    verdict_ok = not blockers
    L = []
    A = L.append
    A("# DELIVERY · CoolerCheck")
    A("")
    A(f"ข้อ 10 · แทร็ก A · ป้ายเครื่อง `{tr['tag']}` · สร้างอัตโนมัติด้วย "
      "[`tools/report/make_report.py`](tools/report/make_report.py) จากไฟล์ผลดิบ · ห้ามแก้ตัวเลขด้วยมือ")
    A("")
    A("## สรุป 1 นาทีสำหรับผู้บริหาร")
    A("")
    if verdict_ok:
        A("### ✅ ส่งมอบได้")
        A("")
        A("ทุกเงื่อนไขที่วัดได้ผ่านครบ" + (f" · ยังรอยืนยัน {len(pending)} เรื่อง (ดูด้านล่าง ไม่ใช่ตัวขวาง)" if pending else ""))
    else:
        A(f"### ❌ ส่งมอบยังไม่ได้ · ติด {len(blockers)} เรื่อง")
        A("")
        for x in blockers:
            A(f"- {x}")
    if verdict_ok and pending:
        A("")
        for x in pending:
            A(f"- ⏳ {x}")
    A("")
    A("**เกณฑ์ตัดสิน:** ส่งมอบได้เมื่อ Exit Criteria ของ TEST-PLAN ผ่านครบ · User Story ระดับ Must ผ่านทุกเรื่อง · "
      "ทั้ง 3 แบบของ Serving มีขั้นที่ผ่าน SLO · Failover ผ่าน · คุณภาพโมเดลถึงเกณฑ์ · เวลาเทรนและจำนวน epoch ถึงเกณฑ์")
    A("")
    # การ์ด
    def card_(title, big, sub):
        return (title, big, sub)
    cards = [
        card_("คุณภาพโมเดล (validation)", f"**{fmt_tenths(t['status_agreement'])}%**",
              f"Baseline {fmt_tenths(b['status_agreement'])}% · ส่วนต่าง {fmt_signed_tenths(t['status_agreement'] - b['status_agreement'])}"),
        card_("ความจุสูงสุด (c3 สอง GPU)", f"**{cp['c3']} คน**", f"c1 {cp['c1']} · c2 {cp['c2']} · c3 ÷ c2 = {ratios['c3_c2']}"),
        card_("p95 ที่ขั้นความจุของ c3", (f"**{num(level_at(sv, 'c3', cp['c3'])['p95_ms'])} ms**" if cp["c3"] else "**—**"),
              f"SLO ไม่เกิน {slo['p95']:,} ms"),
        card_("error ที่ขั้นความจุของ c3", (f"**{num(level_at(sv, 'c3', cp['c3'])['error_rate_pct'], 2)}%**" if cp["c3"] else "**—**"),
              f"SLO ต่ำกว่า {slo['err']}%"),
        card_("Failover (วินาทีที่ 40–90)", f"**{num(fo.get('errors_40_90'))} error**",
              ("✅ ผ่าน" if fo.get("pass") else "❌ ไม่ผ่าน") + f" · ผู้ใช้ {fo.get('n_users', '—')} คน"),
        card_("Test Case ของเว็บ", f"**{n_pass} จาก {n_tc} ผ่าน**",
              f"P1 {cnt['P1'][0]}/{sum(cnt['P1'])} · P2 {cnt['P2'][0]}/{sum(cnt['P2'])}"),
        card_("ต้นทุนทั้งหมด", f"**{cost['total'] if cost['total'] is not None else '—'} USD**", "จาก `results/cost.md`"),
        card_("เวลาเทรน", (f"**{frac_dp(Fraction(str(card['train_seconds'])) / 60, 1)} นาที**" if card.get("train_seconds") is not None else "**—**"),
              f"{cfg.get('epochs', '—')} epoch · เกณฑ์ไม่เกิน 60 นาที"),
    ]
    # เขียนเป็นตารางแยก 2 ชุด (4 การ์ดต่อชุด) ให้หัวตารางคือชื่อการ์ด
    for i in range(0, len(cards), 4):
        chunk = cards[i:i + 4]
        A(md_table([c[0] for c in chunk], [[c[1] for c in chunk], [c[2] for c in chunk]], ["---:"] * len(chunk)))
        A("")
    A(f"![ภาพสรุปการส่งมอบ: คุณภาพโมเดล ความจุ Test Case และ Failover]({charts_rel}/{charts['delivery']})")
    A("")
    # ---- ตาราง US
    A("## User Story → Requirement → Test Case → ผล")
    A("")
    A(f"จาก [REQUIREMENTS.md](docs/REQUIREMENTS.md) (ตาราง User Story → Requirement) · Test Case จากตาราง Traceability ใน "
      f"[TEST-PLAN.md](test/TEST-PLAN.md) · ผลรายข้อจากรอบที่ใช้ตัดสินใน [TEST-REPORT.md](test/TEST-REPORT.md) "
      "· Requirement แบบ NFR ที่ไม่มี Test Case วัดจากไฟล์ผล (แสดงใต้ตาราง)")
    A("")
    rows = []
    for s in sorted(stories, key=lambda x: (PRIORITY_ORDER.get(x["prio"], 9), x["id"])):
        tcs_txt = compress_tcs(s["tcs"]) if s["tcs"] else "—"
        if s["n_tc"]:
            res_txt = f"{ICON[s['final']]} {s['n_ok']}/{s['n_tc']} ข้อผ่าน"
            if s["bad_tcs"]:
                res_txt += f" · ไม่ผ่าน: {', '.join(s['bad_tcs'])}"
        else:
            res_txt = f"{ICON[s['final']]} ไม่มี Test Case"
        if s["evid"]:
            res_txt += "<br>" + "<br>".join(f"{e}" for e in s["evid"])
        rows.append([s["id"], s["prio"], short(strip_md(s["want"]), 90), " · ".join(s["reqs"]), tcs_txt, res_txt])
    A(md_table(["User Story", "ลำดับ", "ต้องการ", "Requirement", "Test Case", "ผล"], rows))
    A("")
    must = [s for s in stories if s["prio"] == "Must"]
    A(f"Must ทั้งหมด {len(must)} เรื่อง · ผ่าน {sum(1 for s in must if s['final'] == PASS)} · ไม่ผ่าน "
      f"{sum(1 for s in must if s['final'] == FAIL)} · รอยืนยัน {sum(1 for s in must if s['final'] == PEND)}")
    A("")
    # ---- Serving
    A("## ผล Serving")
    A("")
    rows = []
    for c in CONFIGS:
        lv = level_at(sv, c, cp[c]) if cp[c] else None
        rows.append([CONFIG_NAME[c], cp[c], num(lv["p95_ms"]) if lv else "—", num(lv["throughput_rps"], 2) if lv else "—",
                     (num(lv["error_rate_pct"], 2) + "%") if lv else "—", "✅" if cp[c] else "❌"])
    A(md_table(["แบบ", "ความจุ (คน)", "p95 ที่ความจุ (ms)", "throughput (rps)", "error", "มีขั้นผ่าน SLO"], rows,
               ["---", "---:", "---:", "---:", "---:", "---"]))
    A("")
    A(f"อัตราส่วน c2 ÷ c1 = **{ratios['c2_c1']}** · c3 ÷ c2 = **{ratios['c3_c2']}** · Failover: "
      f"error [0,30) = {num(fo.get('errors_0_30'))} · [30,40) = {num(fo.get('errors_30_40'))} · [40,90) = {num(fo.get('errors_40_90'))} "
      f"→ {'✅ ผ่าน' if fo.get('pass') else '❌ ไม่ผ่าน'} · รายละเอียดและคอขวด: [SERVING.md](results/serving/SERVING.md)")
    A("")
    # ---- ที่ยังไม่ผ่าน
    A("## สิ่งที่ยังไม่ผ่านตามจริง")
    A("")
    items = []
    for f in docs["failures"]:
        items.append([f"Test Case `{f['tc']}` ({strip_md(f['p'])})", short(strip_md(f["expected"]), 170),
                      short(strip_md(f["actual"]), 200), short(strip_md(f["cls"]), 40), short(strip_md(f["next"]), 160)])
    for c in CONFIGS:
        if cp[c] == 0:
            items.append([f"Serving {c}", f"มีขั้นที่ผ่าน SLO", "ความจุ 0", "—", "—"])
    if not fo.get("pass"):
        items.append(["Failover", "error ช่วง [40,90) = 0", f"error = {num(fo.get('errors_40_90'))}", "—", "—"])
    if qs != PASS:
        items.append(["คุณภาพโมเดล (NFR-03)", f"ชุดลับ ≥ {frac_dp(TARGET_STATUS_AGREEMENT, 1)} และเหนือ Baseline ≥ {frac_dp(TARGET_DELTA, 1)}",
                      qt, "รอผู้สอนแจ้งผลชุดลับ" if qs == PEND else "—", "—"])
    for k, v in docs["exit_rep"].items():
        if v["status"] != PASS:
            items.append([f"Exit Criteria {k}", short(strip_md(docs['exit_plan'].get(k, {}).get('cond', '')), 140),
                          short(strip_md(v["actual"]), 200), "—", "—"])
    if items:
        A(md_table(["รายการ", "สิ่งที่คาด", "สิ่งที่ได้", "จัดเป็น", "ทำต่อ"], items))
    else:
        A("ไม่มีรายการที่ไม่ผ่าน")
    A("")
    if pending:
        A("**ยังรอยืนยัน / ยังไม่มีข้อมูล**")
        A("")
        for x in pending:
            A(f"- ⏳ {x}")
        A("")
    # ---- ต้นทุน
    A("## ต้นทุน")
    A("")
    A(f"**ยอดรวม {cost['total'] if cost['total'] is not None else 'อ่านไม่ได้'} USD** (จาก [results/cost.md](results/cost.md))")
    A("")
    if cost["table"]:
        header, rows_ = cost["table"]
        A(md_table(header, rows_))
        A("")
    # ---- Exit Criteria
    A("## เทียบ Exit Criteria: TEST-PLAN กับ TEST-REPORT และ summary.json")
    A("")
    rows = []
    for k in sorted(docs["exit_plan"], key=lambda x: int(x[1:])):
        pl = docs["exit_plan"][k]
        rp = docs["exit_rep"].get(k)
        rows.append([k, short(strip_md(pl["cond"]), 120), short(strip_md(pl["target"]), 100),
                     short(strip_md(rp["actual"]), 170) if rp else "ไม่มีใน TEST-REPORT",
                     f"{ICON[rp['status']]} {WORD[rp['status']]}" if rp else "⏳ ไม่มีผล"])
    A("**ฝั่งเว็บ (TEST-PLAN หัวข้อ 4 เทียบ TEST-REPORT หัวข้อ 4)**")
    A("")
    A(md_table(["#", "เงื่อนไข (TEST-PLAN)", "เกณฑ์ (TEST-PLAN)", "ผลจริง (TEST-REPORT)", "ผล"], rows))
    A("")
    A("**ฝั่ง GPU (REQUIREMENTS NFR เทียบ `summary.json` และไฟล์ผลเทรน)** · TEST-PLAN ระบุว่าส่วนนี้วัดในระยะ M และ C")
    A("")
    rows = []
    for code, nm in (("NFR-01", "ความเร็ว p95"), ("NFR-02", "error rate"), ("NFR-03", "คุณภาพโมเดล"), ("NFR-04", "Failover"),
                     ("NFR-08", "เวลาเทรนและ epoch")):
        s_, txt = nfr_eval(code, sv, tr, hidden, docs, card, cfg)
        rows.append([code, nm, txt, f"{ICON[s_]} {WORD[s_]}"])
    A(md_table(["รหัส", "เรื่อง", "ผลจริงจากไฟล์ผล", "ผล"], rows))
    A("")
    # ---- หลักฐาน
    A("## ลิงก์หลักฐาน")
    A("")
    links = [
        ("เปรียบเทียบ Baseline กับโมเดลที่เทรน", "results/train/COMPARE.md"),
        ("ผล Serving และคอขวด", "results/serving/SERVING.md"),
        (f"ผลรัน Test Case ของเว็บ ({n_tc} ข้อ)", "test/TEST-REPORT.md"),
        ("Test Plan และ Traceability", "test/TEST-PLAN.md"),
        ("User Story", "docs/USER-STORIES.md"),
        ("Requirement", "docs/REQUIREMENTS.md"),
        ("Design", "docs/DESIGN.md"),
        ("GIF ของแต่ละ Test Case", "evidence/gif"),
        ("GIF ฉาก GPU: e2e", "evidence/gif/gpu-e2e.gif"),
        ("GIF ฉาก GPU: โหลด", "evidence/gif/gpu-load.gif"),
        ("GIF ฉาก GPU: Failover", "evidence/gif/gpu-failover.gif"),
        ("ล็อก NGINX (access)", "results/serving/nginx_access.log"),
        ("ล็อก NGINX (error)", "results/serving/nginx_error.log"),
        ("ข้อมูลดิบของ loadgen", "results/serving/loadgen_raw.jsonl"),
        ("สรุป Serving (summary.json)", "results/serving/summary.json"),
        ("เส้นเวลา Failover", "results/serving/failover_timeline.json"),
        ("ผลชุดลับของโมเดลที่เทรน", "results/quality/predictions.jsonl"),
        ("ผลชุดลับของ Baseline", "results/quality/baseline_predictions.jsonl"),
        ("ผล validation", "results/train/val_predictions.jsonl"),
        ("ล็อกเทรน", "results/train/train-log.csv"),
        ("ต้นทุน", "results/cost.md"),
        ("แผนงานและ Gantt", "plan/PLAN.md"),
        ("กราฟทั้งหมด", "evidence/charts"),
    ]
    rows = []
    for name, rp in links:
        pp = hw / rp
        alt = hw / (rp + ".gz")
        if pp.exists():
            rows.append([name, f"[{rp}]({rp})"])
        elif alt.exists():
            rows.append([name, f"[{rp}.gz]({rp}.gz)"])
        else:
            rows.append([name, f"`{rp}` · ยังไม่มีไฟล์"])
    A(md_table(["หลักฐาน", "ไฟล์"], rows))
    A("")
    p = hw / "DELIVERY.md"
    p.write_text("\n".join(L).rstrip() + "\n", encoding="utf-8")
    return p, {"verdict_ok": verdict_ok, "blockers": blockers, "pending": pending, "tc_counts": cnt}


# ================================================================= main
def tc_counts_from(docs) -> dict:
    cnt = {"P1": [0, 0, 0], "P2": [0, 0, 0]}
    for r in docs["results"].values():
        k = "P1" if "P1" in r["p"] else "P2"
        cnt[k][0 if r["status"] == PASS else (1 if r["status"] == FAIL else 2)] += 1
    return {k: tuple(v) for k, v in cnt.items()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hw", type=Path, default=Path(__file__).resolve().parents[2], help="โฟลเดอร์ hw/ (ค่าเริ่ม: hw/ ที่สคริปต์อยู่)")
    ap.add_argument("--charts-dir", type=Path, default=None, help="ที่เขียนกราฟ (ค่าเริ่ม <hw>/evidence/charts)")
    ap.add_argument("--check", action="store_true", help="ตรวจว่าไฟล์ผลครบหรือไม่ แล้วจบ (ไม่เขียนอะไร)")
    a = ap.parse_args()
    hw = a.hw.resolve()
    missing = check_inputs(hw)
    if missing:
        print("หยุด: ไฟล์ผลที่ต้องใช้ยังไม่มี ขาด %d ไฟล์:" % len(missing), file=sys.stderr)
        for p, why in missing:
            try:
                shown = p.relative_to(hw.parent)
            except ValueError:
                shown = p
            print(f"  - {shown}   ({why})", file=sys.stderr)
        print("ยังไม่เขียนเอกสารหรือกราฟใด ๆ", file=sys.stderr)
        return 2
    if a.check:
        print("ไฟล์ผลครบ")
        return 0
    try:
        plt_setup()
        tr = load_train(hw)
        hidden = load_hidden(hw)
        wrong = load_hidden_wrong(hw, hidden)
        sv = load_serving(hw)
        docs = load_docs(hw)
        cost = load_cost(hw)
        tl = load_failover_timeline(hw, sv)
    except Missing as e:
        print(f"หยุด: {e}", file=sys.stderr)
        return 2
    cdir = (a.charts_dir or (hw / "evidence" / "charts")).resolve()
    charts = {"loss": "train_loss.png", "metric": "train_metric.png", "val_compare": "val_compare.png",
              "capacity": "serving_capacity.png", "levels": "serving_levels.png", "failover": "serving_failover.png",
              "delivery": "delivery_summary.png"}
    chart_loss(tr, cdir / charts["loss"])
    chart_metric(tr, cdir / charts["metric"])
    chart_val_compare(tr, cdir / charts["val_compare"])
    ratios = serving_ratios(sv)
    chart_capacity(sv, ratios, cdir / charts["capacity"])
    chart_levels(sv, cdir / charts["levels"])
    chart_failover(sv, tl, cdir / charts["failover"])
    chart_delivery(tr, sv, tc_counts_from(docs), cdir / charts["delivery"])
    p1 = write_compare(hw, tr, hidden, wrong, charts, rel(hw / "results" / "train", cdir))
    p2 = write_serving(hw, sv, tr["tag"], charts, rel(hw / "results" / "serving", cdir), tl)
    p3, info = write_delivery(hw, tr, sv, hidden, wrong, docs, cost, charts, rel(hw, cdir), tl)
    for p in (p1, p2, p3):
        print("เขียน", p)
    print("กราฟที่", cdir, "·", ", ".join(charts.values()))
    print("ข้อสรุปส่งมอบ:", "ส่งมอบได้" if info["verdict_ok"] else f"ส่งมอบยังไม่ได้ ({len(info['blockers'])} เรื่อง)")
    for w in info["pending"]:
        print("  รอยืนยัน:", w)
    if wrong["state"] != "ok":
        print("คำเตือน: ยังไม่มีรายการ id ชุดลับที่ตอบผิดครบเกณฑ์ (hidden-wrong-ids.json)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
