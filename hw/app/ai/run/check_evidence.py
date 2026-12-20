#!/usr/bin/env python3
"""CoolerCheck · ตรวจหลักฐาน K1 K2 K3 K4 K5 K7 K8 K9 K10 K11 K15 จากไฟล์ผลจริง (แทร็ก A · hw-6a-6ne9uh)

ทำซ้ำเงื่อนไขของ hw_checker ตาม README_hw.md "สิ่งที่ hw_checker ตรวจ" เท่าที่ตรวจได้โดยไม่มีเฉลยลับ:
  K1  recorder_sha256 ใน heartbeat (ช่อง static) = ของผู้สอน · hash chain (prev_hash = sha256 ของบรรทัดก่อน) · seq ต่อเนื่อง
  K2  nonce ใน label ของเครื่อง · seed = สูตร · ช่อง tag ทุกบรรทัดของทุกล็อก (รวม heartbeat) · STUDENT_TAG
  K3  (ประมาณ) ระยะห่างของ push ≤ 15 นาที จาก last_push_ok_utc ใน heartbeat + เวลา commit ของ cwn-recorder (ของจริงใช้เวลาฝั่ง GitHub)
  K4  GPU uuid 2 ค่าคงที่ · train: มัธยฐาน util ≥ 30% อย่างน้อย 1 ใบ · eval/load: ทั้ง 2 ใบมีหน่วยความจำ ≥ 500 MB และ util > 0
  K5  ts_utc ทุกบรรทัดของ train-log.csv อยู่ในช่วง train · ช่วง train ≤ 60 นาที · sha256 ของ weights อยู่ใน heartbeat ก่อน teardown
  K7  request_id ของ predictions/baseline/loadgen พบใน nginx_access.log 1:1 · x_upstream = $upstream_addr · |เวลาจบ − $msec| ≤ 2 s
  K8  $upstream_addr ทุกบรรทัดเป็น 127.0.0.1 พอร์ตตามตาราง · eval และ c3 แต่ละกลุ่ม GPU ≥ 20%
  K9  predictions ครบตาม manifest · schema · answer คำนวณซ้ำจาก raw ได้ · conf ไม่คงที่ · (เทียบเฉลยลับได้เมื่อมี --hidden-truth)
  K10 คำนวณ summary.json ซ้ำจาก loadgen_raw.jsonl ด้วยโค้ดชุดนี้เอง (ไม่ import summarize.py) · ต่างไม่เกิน 1 % · ค่าจำนวนเท่ากันพอดี
  K11 failover_timeline.json · nginx_error.log (upstream 82xx ภายใน 10 s ±1) · heartbeat GPU 1 หน่วยความจำลดภายใน 15 s
  K15 sha256 ของทุกภาพ timelapse อยู่ใน heartbeat · ห่างกัน 20 ± 5 s · อยู่ในช่วง train/eval · ขนาดไฟล์ · train.mp4/eval.mp4

ใช้ (บนเครื่องที่เช่าก่อนลบเครื่อง หรือบนเครื่องเราหลังดึงผลกลับ):
  python3 check_evidence.py --results ~/hw/results --evidence ~/evidence [--nonce N] [--tag T]
      [--frames-dir app/dashboard/frames]   # ภาพต้นฉบับที่ capture.py เก็บไว้ (เวลาไฟล์ = เวลาจับ) ใช้วัดระยะห่าง 20 s
      [--hidden-truth truth.csv]            # id,cola,fanta,sprite (มีเฉพาะตอนซ้อม · ของจริงอยู่กับผู้สอน)
      [--only K7,K8] [--json out.json]
exit 0 = ไม่มี FAIL · 1 = มี FAIL · standard library อย่างเดียว
รูปแบบ heartbeat ของ recorder.py 1.0-rc1 (ยืนยันจากการซ้อมรอบ 2 กับตัวจริง): ts_utc (ISO ms Z) · seq · nonce · tag ·
instance_id · phase · reason (start/interval/phase-change/exit) · gpus[] {index uuid model util_pct mem_used_mb …} ·
files {"results/<path>"|"live/<path>": {sha256, bytes}} เฉพาะไฟล์ใหม่/เปลี่ยน · last_push · last_push_ok_utc · prev_hash ·
static {recorder_sha256 …} เฉพาะบรรทัดแรก/ทุก 60 บรรทัด/phase-change/exit
"""
from __future__ import annotations

import argparse
import calendar
import csv
import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import random
import re
import statistics
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

TAG_DEFAULT = "hw-6a-6ne9uh"
CLASSES = ("coca-cola", "fanta", "sprite")
KEYS = ("cola", "fanta", "sprite")
ALLOWED_PORTS = {8101, 8102, 8103, 8104, 8201, 8202, 8203, 8204}
LEVELS_A = (1, 2, 4, 8, 16, 32, 48, 64, 96, 128, 192, 256)
HEX64 = re.compile(r"\b[0-9a-f]{64}\b")
HEX32 = re.compile(r"^[0-9a-f]{32}$")
ISO_MS = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$")
PHASES = ("setup", "train", "eval", "serve", "load", "failover", "teardown")
RECORDER_SHA256 = "954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a"  # recorder.py 1.0-rc1 ของผู้สอน


# ======================================================================== time

def parse_t(v) -> float | None:
    """ISO 8601 (Z/+00:00 · ms หรือ µs) หรือ epoch -> epoch seconds (float)"""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v) / (1000.0 if v > 1e11 else 1.0)
    s = str(v).strip()
    if not s:
        return None
    if re.fullmatch(r"\d+(\.\d+)?", s):
        return parse_t(float(s))
    s = s.replace("Z", "+00:00")
    if " " in s and "T" not in s:
        s = s.replace(" ", "T", 1)
    try:
        d = _dt.datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    return d.timestamp()


def iso(t: float | None) -> str:
    if t is None:
        return "-"
    return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def ms_int(s) -> int | None:
    """ISO -> จำนวนเต็มมิลลิวินาที (แบบเดียวกับ hw_checker ที่คิดจากเวลาละเอียด ms)"""
    t = parse_t(s)
    return None if t is None else int(round(t * 1000))


# ======================================================================== heartbeat

def _num(v) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(\.\d+)?", str(v))
    return float(m.group(0)) if m else None


def _first(d: dict, keys, conv=lambda x: x):
    for k in keys:
        if k in d and d[k] is not None:
            return conv(d[k])
    return None


def _walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk(v, f"{path}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, obj


class Beat:
    __slots__ = ("t", "phase", "gpus", "hashes", "files", "raw", "line_no")

    def __init__(self, raw: dict, line_no: int):
        self.raw, self.line_no = raw, line_no
        self.t = _first(raw, ("ts_utc", "ts", "time_utc", "utc", "time", "timestamp", "t"), parse_t)
        ph = _first(raw, ("phase",))
        self.phase = str(ph).strip() if ph is not None else None
        gl = raw.get("gpus") or raw.get("gpu") or []
        if isinstance(gl, dict):
            gl = list(gl.values())
        self.gpus = []
        for i, g in enumerate(gl if isinstance(gl, list) else []):
            if not isinstance(g, dict):
                continue
            self.gpus.append({
                "index": int(_first(g, ("index", "idx", "id"), _num) or i),
                "uuid": _first(g, ("uuid", "gpu_uuid")),
                "util": _first(g, ("util", "util_pct", "utilization", "utilization_gpu", "utilization.gpu", "gpu_util"), _num),
                "mem": _first(g, ("mem_used_mb", "memory_used_mb", "mem_used", "memory_used", "memory.used", "mem_mb", "mem"), _num),
            })
        self.hashes = set()
        self.files: dict[str, str] = {}  # path ใน heartbeat ("results/…" · "live/…") -> sha256
        fl = raw.get("files")
        if isinstance(fl, dict):  # recorder.py จริง: {path: {sha256, bytes}} · ไม่นับ static (sha256 ของ recorder/nvidia-smi)
            for path, v in fl.items():
                h = v.get("sha256") if isinstance(v, dict) else v
                if isinstance(h, str) and HEX64.fullmatch(h.lower()):
                    self.files[path] = h.lower()
                    self.hashes.add(h.lower())
        else:  # รูปแบบอื่น: sha256 ที่ไหนก็ได้ในบรรทัด
            for p, v in _walk(raw):
                if isinstance(v, str) and p.split("/")[-1] != "prev_hash":
                    self.hashes.update(HEX64.findall(v.lower()))
            for k in _walk_keys(raw):  # dict ที่ใช้ sha256 เป็น key
                self.hashes.add(k)

    def gpu(self, idx: int):
        for g in self.gpus:
            if g["index"] == idx:
                return g
        return self.gpus[idx] if idx < len(self.gpus) else None


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and HEX64.fullmatch(k.lower()):
                yield k.lower()
            yield from _walk_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk_keys(v)


def read_heartbeat(path: Path) -> list[Beat]:
    beats = []
    if not path or not Path(path).exists():
        return beats
    with open(path, encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(d, dict):
                b = Beat(d, i)
                if b.t is not None:
                    beats.append(b)
    beats.sort(key=lambda b: b.t)
    return beats


def phase_segments(beats: list[Beat]) -> dict[str, list[dict]]:
    """phase -> ช่วงต่อเนื่อง [{first, last, prev, next, n}] (prev/next = เวลา heartbeat ของ phase อื่นที่ติดกัน)"""
    segs: dict[str, list[dict]] = {}
    i = 0
    while i < len(beats):
        ph = beats[i].phase
        j = i
        while j + 1 < len(beats) and beats[j + 1].phase == ph:
            j += 1
        segs.setdefault(ph, []).append({
            "first": beats[i].t, "last": beats[j].t, "n": j - i + 1,
            "prev": beats[i - 1].t if i > 0 else None, "next": beats[j + 1].t if j + 1 < len(beats) else None})
        i = j + 1
    return segs


def phase_span(segs, ph) -> tuple[float, float] | None:
    s = segs.get(ph)
    if not s:
        return None
    return s[0]["first"], s[-1]["last"]


def find_live(evidence: Path | None) -> Path | None:
    if evidence is None:
        return None
    for c in (evidence / "evidence" / "live", evidence / "live", evidence):
        if (c / "heartbeat.jsonl").exists() or (c / "TAG").exists():
            return c
    return evidence / "evidence" / "live"


# ======================================================================== small io

def read_jsonl(path: Path) -> tuple[list[dict], int]:
    rows, bad = [], 0
    if not path.exists():
        return rows, bad
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                bad += 1
    return rows, bad


def pick(d: Path, name: str) -> Path:
    p = d / name
    return p if p.exists() or not (d / (name + ".gz")).exists() else d / (name + ".gz")


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_access_log(path: Path) -> list[dict]:
    out = []
    if not path.exists():
        return out
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as f:
        for n, line in enumerate(f, 1):
            p = line.rstrip("\n").split("|")
            if len(p) < 9:
                continue
            out.append({"rid": p[0], "msec": _num(p[1]), "up": p[2], "urt": p[3], "rt": p[4],
                        "status": p[5], "method": p[6], "uri": p[7], "tag": p[-1].strip(), "n": n})
    return out


def split_up(s) -> list[str]:
    """$upstream_addr ของ NGINX: หลายที่อยู่คั่นด้วย ', ' (ลองซ้ำ) หรือ ' : ' (internal redirect)"""
    if s is None:
        return []
    return [x for x in re.split(r"\s*,\s*|\s+:\s+", str(s).strip()) if x]


def group_of(addr: str) -> int | None:
    m = re.fullmatch(r"127\.0\.0\.1:(\d+)", addr or "")
    if not m:
        return None
    p = int(m.group(1))
    return 0 if 8101 <= p <= 8104 else (1 if 8201 <= p <= 8204 else None)


# ======================================================================== rules (PROBLEM §5 §6)

_PRIO = {"INVALID": 3, "ALERT": 2, "WARN": 1, "OK": 0}


def status_of(a: dict | None) -> str | None:
    if a is None:
        return None
    c = [int(a[k]) for k in KEYS]
    t, n = sum(c), min(c)
    hits = ["OK" if t >= 20 else ("WARN" if t >= 10 else "ALERT")]
    if n == 0:
        hits.append("ALERT")
    if n in (1, 2):
        hits.append("WARN")
    if t == 0 or t > 45:
        hits.append("INVALID")
    return max(hits, key=_PRIO.__getitem__)


def round1(num, den):
    if den == 0:
        return None
    q = Fraction(num) * 100 / Fraction(den)
    return float(Fraction(math.floor(q * 10 + Fraction(1, 2)), 10))


def agreement(pairs) -> float | None:
    ok = sum(1 for a, t in pairs if a is not None and status_of(a) == status_of(t))
    return round1(ok, len(pairs))


def answer_from_raw(raw: dict) -> dict:
    thr = raw["conf_threshold"]
    out = {k: 0 for k in KEYS}
    m = dict(zip(CLASSES, KEYS))
    for b in raw.get("boxes", []):
        if b["conf"] >= thr and b["cls"] in m:
            out[m[b["cls"]]] += 1
    return out


# ======================================================================== report

class Report:
    def __init__(self):
        self.rows: list[tuple[str, str, str]] = []

    def add(self, k: str, level: str, msg: str):
        self.rows.append((k, level, msg))

    def ok(self, k, msg):
        self.add(k, "PASS", msg)

    def fail(self, k, msg):
        self.add(k, "FAIL", msg)

    def warn(self, k, msg):
        self.add(k, "WARN", msg)

    def info(self, k, msg):
        self.add(k, "INFO", msg)

    def check(self, k, cond: bool, msg_ok: str, msg_fail: str):
        (self.ok if cond else self.fail)(k, msg_ok if cond else msg_fail)

    def verdict(self, k) -> str:
        lv = {r[1] for r in self.rows if r[0] == k}
        if "FAIL" in lv:
            return "FAIL"
        if "PASS" in lv:
            return "PASS"
        return "N/A"


class Ctx:
    def __init__(self, a):
        self.a = a
        self.res = a.results
        self.train = a.results / "train"
        self.qual = a.results / "quality"
        self.serv = a.results / "serving"
        self.live = find_live(a.evidence)
        self.beats = read_heartbeat(self.live / "heartbeat.jsonl") if self.live else []
        self.segs = phase_segments(self.beats)
        tag_file = self.live / "TAG" if self.live else None
        self.tag = a.tag or os.environ.get("STUDENT_TAG") or (
            tag_file.read_text().strip() if tag_file and tag_file.exists() else TAG_DEFAULT)
        self.nonce = a.nonce or os.environ.get("NONCE")
        self.access = read_access_log(pick(self.serv, "nginx_access.log"))
        self.by_rid: dict[str, list[dict]] = {}
        for e in self.access:
            self.by_rid.setdefault(e["rid"], []).append(e)
        self.preds = {}
        for name in ("baseline_predictions.jsonl", "predictions.jsonl"):
            self.preds[name] = read_jsonl(self.qual / name)[0]
        self.val_preds = read_jsonl(self.train / "val_predictions.jsonl")[0]
        self.raw, self.raw_bad = read_jsonl(pick(self.serv, "loadgen_raw.jsonl"))
        self.summary = json.loads((self.serv / "summary.json").read_text()) if (self.serv / "summary.json").exists() else None
        tl = self.serv / "failover_timeline.json"
        self.timeline = json.loads(tl.read_text()) if tl.exists() else None
        cfg = self.train / "train-config.json"
        self.cfg = json.loads(cfg.read_text()) if cfg.exists() else {}
        man = self.qual / "manifest.csv"
        if not man.exists() and a.manifest:
            man = a.manifest
        self.manifest = [r["id"] for r in read_csv(man)] if man.exists() else []


# ------------------------------------------------------------------------ K2

def k2(c: Ctx, R: Report):
    K = "K2"
    if not c.nonce:
        R.fail(K, "ไม่มี NONCE (--nonce หรือ env NONCE)")
        return
    n6 = c.nonce[:6]
    R.check(K, c.tag.endswith("-" + n6), f"ป้ายเครื่อง {c.tag} ลงท้ายด้วย nonce6 {n6}",
            f"ป้ายเครื่อง {c.tag} ไม่ลงท้ายด้วย nonce6 {n6}")
    labels = set()
    for b in c.beats:
        for p, v in _walk(b.raw):
            if "label" in p.lower() and isinstance(v, str):
                labels.add(v)
    vs = c.live / "vast_instance_start.json" if c.live else None
    if vs and vs.exists():
        try:
            lab = json.loads(vs.read_text()).get("label")
            if lab:
                labels.add(str(lab))
        except ValueError:
            pass
    if labels:
        bad = [x for x in labels if n6 not in x]
        R.check(K, not bad, f"label ของเครื่องมี nonce6: {sorted(labels)}", f"label ที่ไม่มี nonce6: {bad}")
    else:
        R.warn(K, "ไม่พบ label ของเครื่องใน heartbeat / vast_instance_start.json (ตรวจหลัง recorder เริ่ม)")
    hb_nonces = {str(b.raw.get("nonce")) for b in c.beats if b.raw.get("nonce") is not None}
    if hb_nonces:
        R.check(K, hb_nonces == {c.nonce}, "nonce ใน heartbeat ตรงทุกบรรทัด", f"nonce ใน heartbeat: {hb_nonces}")
    if c.beats:  # recorder.py: tag = hw-<examinee>-<nonce[:6]> จาก --examinee · --nonce
        bad = sum(1 for b in c.beats if b.raw.get("tag") != c.tag)
        R.check(K, bad == 0, f"heartbeat: tag {c.tag} ถูก {len(c.beats)} บรรทัด",
                f"heartbeat: tag ผิด {bad}/{len(c.beats)} บรรทัด เช่น {next((b.raw.get('tag') for b in c.beats if b.raw.get('tag') != c.tag), None)} "
                "(ตรวจ --examinee ของ recorder)")
        nulls = sum(1 for b in c.beats if not b.raw.get("instance_id"))
        if nulls:
            R.warn(K, f"heartbeat: instance_id ว่าง {nulls}/{len(c.beats)} บรรทัด (recorder หา CONTAINER_ID ไม่เจอ · K12/K13 ใช้ค่านี้)")
    seed = int(hashlib.sha256(c.nonce.encode()).hexdigest()[:8], 16)
    if c.cfg:
        R.check(K, c.cfg.get("seed") == seed, f"seed {seed} = สูตร sha256(NONCE)[:8]",
                f"seed ใน train-config.json = {c.cfg.get('seed')} ≠ {seed}")
    else:
        R.fail(K, "ไม่มี train-config.json")
    checks = []
    for fname in ("train-log.csv", "val-log.csv"):
        rows = read_csv(c.train / fname)
        checks.append((f"train/{fname}", [r.get("tag") for r in rows]))
    for name, rows in c.preds.items():
        checks.append((f"quality/{name}", [r.get("tag") for r in rows]))
    checks.append(("train/val_predictions.jsonl", [r.get("tag") for r in c.val_preds]))
    checks.append(("serving/loadgen_raw.jsonl", [r.get("tag") for r in c.raw]))
    checks.append(("serving/nginx_access.log", [e["tag"] for e in c.access]))
    for fname, d in (("train/train-config.json", c.cfg), ("serving/failover_timeline.json", c.timeline),
                     ("serving/summary.json", c.summary)):
        if d:
            checks.append((fname, [d.get("tag")]))
    mc = c.train / "model-card.json"
    if mc.exists():
        checks.append(("train/model-card.json", [json.loads(mc.read_text()).get("tag")]))
    for fname, tags in checks:
        if not tags:
            R.fail(K, f"{fname}: ไม่มีบรรทัด (ไม่มีไฟล์หรือว่าง)")
            continue
        bad = sum(1 for t in tags if t != c.tag)
        R.check(K, bad == 0, f"{fname}: tag ถูก {len(tags)} บรรทัด", f"{fname}: tag ผิด {bad}/{len(tags)} บรรทัด")
    if c.live and (c.live / "TAG").exists():
        t = (c.live / "TAG").read_text().strip()
        R.check(K, t == c.tag, "evidence/live/TAG ตรง", f"evidence/live/TAG = {t}")
    envx = c.a.app / ".env.example"
    if envx.exists():
        m = re.search(r"^STUDENT_TAG=(\S+)", envx.read_text(encoding="utf-8"), re.M)
        R.check(K, bool(m) and m.group(1) == c.tag, "app/.env.example STUDENT_TAG ตรง",
                f"app/.env.example STUDENT_TAG = {m.group(1) if m else None}")


# ------------------------------------------------------------------------ K1 · K3

def hb_lines(c: "Ctx") -> list[bytes]:
    p = c.live / "heartbeat.jsonl" if c.live else None
    return p.read_bytes().splitlines() if p and p.exists() else []


def k1(c: Ctx, R: Report):
    K = "K1"
    lines = hb_lines(c)
    if not lines:
        R.fail(K, "ไม่มี heartbeat.jsonl")
        return
    broken, seqbad, bad_json = [], [], 0
    prev = None
    recs = []
    for i, ln in enumerate(lines, 1):
        try:
            d = json.loads(ln)
        except ValueError:
            bad_json += 1
            prev = hashlib.sha256(ln).hexdigest()
            continue
        recs.append(d)
        want = prev if prev is not None else "0" * 64
        if d.get("prev_hash") != want:
            broken.append(i)
        if d.get("seq") is not None and d.get("seq") != i - 1:
            seqbad.append(i)
        prev = hashlib.sha256(ln).hexdigest()
    R.check(K, not broken and not bad_json, f"hash chain ต่อเนื่อง {len(lines)} บรรทัด (prev_hash = sha256 ของบรรทัดก่อน)",
            f"โซ่ขาดที่บรรทัด {broken[:5]} · JSON เสีย {bad_json}")
    if seqbad:
        R.warn(K, f"seq ไม่ต่อเนื่องที่บรรทัด {seqbad[:5]}")
    st = [d["static"] for d in recs if isinstance(d.get("static"), dict)]
    shas = {s.get("recorder_sha256") for s in st}
    R.check(K, bool(st) and shas == {RECORDER_SHA256},
            f"static.recorder_sha256 = ของผู้สอน ({RECORDER_SHA256[:12]}…) ใน {len(st)} บรรทัด",
            f"static.recorder_sha256 = {sorted(str(x)[:12] for x in shas) or 'ไม่มี'} ≠ {RECORDER_SHA256[:12]}…")
    smi = {s.get("nvidia_smi_path") for s in st}
    if smi and smi != {"/usr/bin/nvidia-smi"}:
        R.warn(K, f"nvidia_smi_path ใน heartbeat = {sorted(map(str, smi))}")
    if recs and recs[-1].get("reason") != "exit":
        R.warn(K, f"บรรทัดสุดท้าย reason = {recs[-1].get('reason')} (ยังไม่ได้ปิด recorder ด้วย SIGTERM หรือ clone ก่อน final push)")


def recorder_commits(c: Ctx) -> list[float]:
    """เวลา commit ของ cwn-recorder บน branch ที่ checkout (recorder commit แล้ว push ทันที → ขอบล่างของเวลา push)"""
    if not c.a.evidence or not (c.a.evidence / ".git").exists():
        return []
    try:
        out = subprocess.run(["git", "-C", str(c.a.evidence), "log", "--format=%ct %cn", "HEAD"],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return sorted(float(x.split()[0]) for x in out.splitlines() if x.endswith(" cwn-recorder"))


def k3(c: Ctx, R: Report):
    K = "K3"
    if not c.beats:
        R.fail(K, "ไม่มี heartbeat.jsonl")
        return
    oks = sorted({t for t in (parse_t(b.raw.get("last_push_ok_utc")) for b in c.beats if b.raw.get("last_push") == "ok") if t})
    com = recorder_commits(c)
    pts = sorted(set(oks) | ({com[-1]} if com else set()))  # push สุดท้าย (หลังบรรทัด exit) ไม่อยู่ใน heartbeat → ใช้ commit ล่าสุด
    fails = [b for b in c.beats if str(b.raw.get("last_push", "")).startswith(("push-", "commit-failed"))]
    if fails:
        R.warn(K, f"push ล้ม {len(fails)} บรรทัด เช่น {fails[0].raw.get('last_push')[:80]} @ {iso(fails[0].t)}")
    if not pts:
        R.fail(K, "ไม่พบ push สำเร็จ (last_push_ok_utc ใน heartbeat / commit ของ cwn-recorder)")
        return
    first, last = c.beats[0].t, c.beats[-1].t
    seq = [first] + [t for t in pts if t >= first]
    gaps = [(b - a) / 60 for a, b in zip(seq, seq[1:])]
    big = [(iso(a), round(g, 1)) for a, g in zip(seq, gaps) if g > 15]
    R.check(K, not big, f"push {len(pts)} ครั้ง ({iso(pts[0])} → {iso(pts[-1])}) · ห่างสูงสุด {max(gaps, default=0):.1f} นาที (≤ 15 · ประมาณจากฝั่งเครื่อง)",
            f"ช่วงห่างของ push > 15 นาที: {big[:3]}")
    if c.beats[-1].raw.get("reason") != "exit":  # recorder ยังทำงาน: push สุดท้ายเกิดตอน SIGTERM (บรรทัด exit)
        R.warn(K, f"บรรทัดสุดท้ายยังไม่ใช่ exit · push สำเร็จล่าสุด {iso(pts[-1])} · heartbeat ล่าสุด {iso(last)} "
               "→ ปิด recorder ด้วย kill (SIGTERM) รอ final_push=ok แล้วตรวจจาก clone ของ remote อีกครั้ง")
    else:
        R.check(K, pts[-1] >= last - 1, f"push สุดท้าย {iso(pts[-1])} ไม่ก่อน heartbeat สุดท้าย (exit) {iso(last)}",
                f"push สุดท้าย {iso(pts[-1])} ก่อน heartbeat สุดท้าย {iso(last)} (บรรทัด exit ยังไม่ขึ้น remote)")
    if not com:
        R.info(K, "ไม่ได้อ่าน git log (--evidence ไม่ใช่ git clone) · ใช้ last_push_ok_utc อย่างเดียว")


# ------------------------------------------------------------------------ K4

def k4(c: Ctx, R: Report):
    K = "K4"
    if not c.beats:
        R.fail(K, "ไม่มี heartbeat.jsonl")
        return
    sets = [tuple(sorted(g["uuid"] for g in b.gpus if g["uuid"])) for b in c.beats]
    allu = sorted({u for s in sets for u in s})
    stable = all(s == sets[0] for s in sets)
    R.check(K, len(allu) == 2 and stable, f"GPU uuid 2 ค่าคงที่ตลอด {len(c.beats)} บรรทัด",
            f"uuid ที่พบ {allu} · คงที่ทุกบรรทัด={stable}")
    tr = [b for b in c.beats if b.phase == "train"]
    if not tr:
        R.fail(K, "ไม่มี heartbeat ช่วง train")
    else:
        med = {}
        for i in (0, 1):
            vals = [b.gpu(i)["util"] for b in tr if b.gpu(i) and b.gpu(i)["util"] is not None]
            med[i] = statistics.median(vals) if vals else None
        best = max((v for v in med.values() if v is not None), default=None)
        R.check(K, best is not None and best >= 30, f"train: มัธยฐาน util GPU0 {med[0]} · GPU1 {med[1]} (≥ 30 อย่างน้อย 1 ใบ · {len(tr)} บรรทัด)",
                f"train: มัธยฐาน util GPU0 {med[0]} · GPU1 {med[1]} < 30 จาก {len(tr)} บรรทัด "
                f"(recorder เขียนทุก 60 s ช่วง train · บรรทัดแรกตอนเปลี่ยน phase และบรรทัดปิดหลัง train-log บรรทัดสุดท้ายมัก util 0)")
    for ph in ("eval", "load"):
        bs = [b for b in c.beats if b.phase == ph]
        if not bs:
            R.fail(K, f"ไม่มี heartbeat ช่วง {ph}")
            continue
        for i in (0, 1):
            mems = [b.gpu(i)["mem"] for b in bs if b.gpu(i) and b.gpu(i)["mem"] is not None]
            utils = [b.gpu(i)["util"] for b in bs if b.gpu(i) and b.gpu(i)["util"] is not None]
            okm = bool(mems) and max(mems) >= 500
            oku = any(u > 0 for u in utils)
            frac = sum(1 for m in mems if m >= 500) / len(mems) if mems else 0
            R.check(K, okm and oku, f"{ph} GPU{i}: mem สูงสุด {max(mems):.0f} MB (≥ 500 ใน {frac:.0%} ของ {len(mems)} บรรทัด) · util > 0 {sum(1 for u in utils if u > 0)} บรรทัด",
                    f"{ph} GPU{i}: mem สูงสุด {max(mems) if mems else None} · util>0 {sum(1 for u in utils if u > 0)} บรรทัด")
            if okm and frac < 1:
                R.warn(K, f"{ph} GPU{i}: มี {len(mems) - round(frac * len(mems))} บรรทัดที่ mem < 500 MB (ถ้าผู้ตรวจตีความว่าต้องทุกบรรทัด)")


# ------------------------------------------------------------------------ K5

def weight_files(c: Ctx) -> dict[str, str]:
    out = {}
    wd = c.a.release_dir or (c.train / "weights")
    for n in ("best.pt", "baseline.pt"):
        p = wd / n
        if p.exists():
            out[n] = sha256_file(p)
    mc = c.train / "model-card.json"
    if mc.exists():
        for f in json.loads(mc.read_text()).get("files", []):
            if f.get("name") in ("best.pt", "baseline.pt"):
                if f["name"] in out and out[f["name"]] != f.get("sha256"):
                    out[f["name"] + " (model-card ไม่ตรงไฟล์)"] = f.get("sha256")
                out.setdefault(f["name"], f.get("sha256"))
    return out


def k5(c: Ctx, R: Report):
    K = "K5"
    span = phase_span(c.segs, "train")
    if not span:
        R.fail(K, "ไม่มีช่วง train ใน heartbeat")
        return
    n_seg = len(c.segs["train"])
    dur = (span[1] - span[0]) / 60
    R.check(K, dur <= 60, f"ช่วง train {iso(span[0])} → {iso(span[1])} = {dur:.1f} นาที ({n_seg} ช่วง)",
            f"ช่วง train {dur:.1f} นาที > 60")
    rows = read_csv(c.train / "train-log.csv")
    if not rows:
        R.fail(K, "train-log.csv ไม่มีบรรทัด")
    else:
        ts = [parse_t(r.get("ts_utc")) for r in rows]
        badfmt = sum(1 for r in rows if not ISO_MS.match(str(r.get("ts_utc", ""))))
        out = [t for t in ts if t is None or not any(s["first"] <= t <= s["last"] for s in c.segs["train"])]
        lenient = [t for t in ts if t is None or not any((s["prev"] or s["first"]) <= t <= (s["next"] or s["last"])
                                                         for s in c.segs["train"])]
        R.check(K, not out, f"train-log.csv {len(rows)} บรรทัดอยู่ใน [heartbeat แรก, สุดท้าย] ของช่วง train "
                f"({iso(min(ts))} → {iso(max(ts))})",
                f"train-log.csv {len(out)} บรรทัดอยู่นอก [heartbeat แรก, สุดท้าย] ของช่วง train "
                f"(นอกช่วงแบบผ่อน {len(lenient)}) · บรรทัดแรก {iso(min(t for t in ts if t))}")
        if badfmt:
            R.warn(K, f"ts_utc ไม่ใช่รูปแบบ ISO ms {badfmt} บรรทัด")
    w = weight_files(c)
    if not w:
        R.fail(K, "ไม่พบ weights (results/train/weights/*.pt หรือ model-card.json files)")
    td = phase_span(c.segs, "teardown")
    for name, sha in w.items():
        hits = [b for b in c.beats if sha in b.hashes]
        before = [b for b in hits if td is None or b.t < td[0]]
        if "ไม่ตรง" in name:
            R.fail(K, f"{name}: sha256 ใน model-card.json ≠ ไฟล์")
            continue
        R.check(K, bool(before), f"{name} sha256 {sha[:12]}… อยู่ใน heartbeat บรรทัด {before[0].line_no} "
                f"({iso(before[0].t)} · phase {before[0].phase})" if before else "",
                f"{name} sha256 {sha[:12]}… ไม่อยู่ใน heartbeat" + (" ก่อน teardown" if hits else ""))
    if td is None:
        R.warn(K, "ยังไม่มีช่วง teardown ใน heartbeat (ตรวจซ้ำหลัง pack)")


# ------------------------------------------------------------------------ K7 · K8

def caller_records(c: Ctx):
    for name, rows in c.preds.items():
        for r in rows:
            yield f"quality/{name}", r, r.get("t_recv")
    for r in c.raw:
        yield "serving/loadgen_raw.jsonl", r, r.get("t_end")


def k7(c: Ctx, R: Report):
    K = "K7"
    if not c.access:
        R.fail(K, "ไม่มี nginx_access.log หรืออ่านไม่ได้")
        return
    stats: dict[str, dict] = {}
    seen: dict[str, str] = {}
    for src, r, t_end in caller_records(c):
        s = stats.setdefault(src, {"n": 0, "null": 0, "missing": 0, "dup": 0, "up": 0, "time": 0, "maxdt": 0.0, "ex": []})
        s["n"] += 1
        rid = r.get("request_id")
        if not rid:
            s["null"] += 1
            continue
        if rid in seen:
            s["dup"] += 1
        seen[rid] = src
        ent = c.by_rid.get(rid)
        if not ent:
            s["missing"] += 1
            if len(s["ex"]) < 3:
                s["ex"].append(rid)
            continue
        if len(ent) != 1:
            s["dup"] += 1
        e = ent[0]
        if split_up(r.get("x_upstream")) != split_up(e["up"]):
            s["up"] += 1
        te = parse_t(t_end)
        if te is not None and e["msec"] is not None:
            dt = abs(te - e["msec"])
            s["maxdt"] = max(s["maxdt"], dt)
            if dt > 2.0:
                s["time"] += 1
    if not stats:
        R.fail(K, "ไม่มีไฟล์ predictions / loadgen_raw")
    for src, s in stats.items():
        good = s["missing"] == 0 and s["dup"] == 0 and s["up"] == 0 and s["time"] == 0
        R.check(K, good, f"{src}: {s['n'] - s['null']} request_id พบใน log 1:1 · x_upstream ตรง · |Δt| สูงสุด {s['maxdt']:.3f} s",
                f"{src}: ไม่พบ {s['missing']} {s['ex']} · ซ้ำ {s['dup']} · x_upstream ไม่ตรง {s['up']} · Δt > 2 s {s['time']}")
        if s["null"]:
            R.warn(K, f"{src}: {s['null']} คำขอไม่มี request_id (ไม่ได้ header กลับ · error)")


def k8(c: Ctx, R: Report):
    K = "K8"
    if not c.access:
        R.fail(K, "ไม่มี nginx_access.log")
        return
    bad = []
    for e in c.access:
        for a in split_up(e["up"]):
            if a == "-":
                continue
            m = re.fullmatch(r"127\.0\.0\.1:(\d+)", a)
            if not m or int(m.group(1)) not in ALLOWED_PORTS:
                bad.append((e["n"], a))
    R.check(K, not bad, f"$upstream_addr ทุกบรรทัด ({len(c.access)}) เป็น 127.0.0.1 พอร์ต 81xx/82xx หรือ '-'",
            f"upstream นอกตาราง {len(bad)} บรรทัด เช่น {bad[:3]}")

    def share(recs, label):
        g = [0, 0]
        for r in recs:
            ups = split_up(r.get("x_upstream"))
            gi = group_of(ups[-1]) if ups else None
            if gi is not None:
                g[gi] += 1
        tot = sum(g)
        if not tot:
            R.fail(K, f"{label}: ไม่มีคำขอที่มี x_upstream")
            return
        p0, p1 = g[0] * 100 / tot, g[1] * 100 / tot
        R.check(K, min(p0, p1) >= 20, f"{label}: GPU0 {g[0]} ({p0:.1f}%) · GPU1 {g[1]} ({p1:.1f}%)",
                f"{label}: GPU0 {p0:.1f}% · GPU1 {p1:.1f}% (< 20%)")

    for name, rows in c.preds.items():
        share(rows, f"eval {name}")
    share([r for r in c.raw if r.get("config") == "c3"], "load c3")


# ------------------------------------------------------------------------ K9

def k9(c: Ctx, R: Report):
    K = "K9"
    man = c.manifest
    if not man:
        R.fail(K, "ไม่มี results/quality/manifest.csv")
        return
    cfg_thr = c.cfg.get("conf_threshold")
    thr_seen, imgsz_seen = set(), set()
    for name, rows in c.preds.items():
        want_model = "baseline" if name.startswith("baseline") else "trained"
        ids = [r.get("id") for r in rows]
        R.check(K, len(ids) == len(set(ids)) and set(ids) == set(man),
                f"{name}: {len(ids)} บรรทัด ครบ {len(man)} id ไม่ซ้ำ",
                f"{name}: {len(ids)} บรรทัด · ไม่ซ้ำ {len(set(ids))} · ขาด {len(set(man) - set(ids))} · เกิน {len(set(ids) - set(man))}")
        schema, mism, confs, errs = [], 0, set(), 0
        for r in rows:
            e = []
            if r.get("tag") != c.tag:
                e.append("tag")
            if r.get("model") != want_model:
                e.append("model")
            if not isinstance(r.get("status"), int):
                e.append("status")
            for k in ("t_send", "t_recv"):
                if not ISO_MS.match(str(r.get(k))):
                    e.append(k)
            if r.get("error") is None:
                if not HEX32.match(str(r.get("request_id"))):
                    e.append("request_id")
                if not isinstance(r.get("x_upstream"), str):
                    e.append("x_upstream")
                raw = r.get("raw")
                if not (isinstance(raw, dict) and isinstance(raw.get("boxes"), list) and "conf_threshold" in raw and "imgsz" in raw):
                    e.append("raw")
                else:
                    thr_seen.add(raw["conf_threshold"])
                    imgsz_seen.add(raw["imgsz"])
                    for b in raw["boxes"]:
                        if b.get("cls") not in CLASSES or not isinstance(b.get("conf"), (int, float)) or b["conf"] < 0.10 \
                                or round(b["conf"], 4) != b["conf"] or not (isinstance(b.get("xyxy"), list) and len(b["xyxy"]) == 4):
                            e.append("box")
                            break
                        confs.add(b["conf"])
                    ans = r.get("answer")
                    if not (isinstance(ans, dict) and set(ans) == set(KEYS) and all(isinstance(ans[k], int) and 0 <= ans[k] <= 999 for k in KEYS)):
                        e.append("answer")
                    elif "box" not in e and answer_from_raw(raw) != ans:
                        mism += 1
            else:
                errs += 1
                if r.get("answer") is not None:
                    e.append("answer≠null เมื่อ error")
            if e:
                schema.append((r.get("id"), e))
        R.check(K, not schema, f"{name}: schema ถูกทุกบรรทัด (error {errs} บรรทัด)", f"{name}: schema ผิด {len(schema)} บรรทัด เช่น {schema[:3]}")
        R.check(K, mism == 0, f"{name}: answer คำนวณซ้ำจาก raw ตรงทุกบรรทัด", f"{name}: answer ไม่ตรง raw {mism} บรรทัด")
        R.check(K, len(confs) > 1, f"{name}: conf ไม่คงที่ ({len(confs)} ค่า)", f"{name}: conf คงที่ ({confs})")
    R.check(K, len(thr_seen) == 1 and len(imgsz_seen) == 1,
            f"conf_threshold {thr_seen} · imgsz {imgsz_seen} เดียวกันทั้ง 2 ไฟล์",
            f"conf_threshold {thr_seen} · imgsz {imgsz_seen} ไม่เป็นค่าเดียว")
    if cfg_thr is not None and thr_seen:
        R.check(K, thr_seen == {cfg_thr}, f"ตรงกับ train-config.json conf_threshold {cfg_thr}",
                f"train-config.json conf_threshold {cfg_thr} ≠ ที่ server ตอบ {thr_seen}")
    # validation (M4a): คำนวณซ้ำจาก val_predictions.jsonl
    if c.val_preds:
        by = {"baseline": [], "trained": []}
        mm = 0
        for r in c.val_preds:
            if r.get("model") in by:
                by[r["model"]].append((r.get("answer"), r.get("truth")))
                if r.get("raw") and r.get("answer") is not None and answer_from_raw(r["raw"]) != r["answer"]:
                    mm += 1
        vb, vt = agreement(by["baseline"]), agreement(by["trained"])
        R.check(K, mm == 0, f"val_predictions: answer ตรง raw · status_agreement val trained {vt} · baseline {vb} "
                f"({len(by['trained'])} ภาพ)", f"val_predictions: answer ไม่ตรง raw {mm} บรรทัด")
        vm = c.train / "val-metrics.json"
        if vm.exists():
            j = json.loads(vm.read_text())
            R.check(K, j["trained"]["status_agreement"] == vt and j["baseline"]["status_agreement"] == vb,
                    "val-metrics.json ตรงกับที่คำนวณซ้ำ", f"val-metrics.json {j['trained']['status_agreement']}/{j['baseline']['status_agreement']} ≠ {vt}/{vb}")
        cmp_md = c.train / "COMPARE.md"
        if cmp_md.exists():
            txt = cmp_md.read_text(encoding="utf-8")
            R.check(K, f"{vt}" in txt and f"{vb}" in txt, "COMPARE.md มีค่า status_agreement val ที่คำนวณซ้ำ",
                    f"COMPARE.md ไม่มีตัวเลข {vt} / {vb}")
        else:
            R.info(K, "ยังไม่มี COMPARE.md (เขียนบนเครื่องเราหลังดึงผล)")
    else:
        R.fail(K, "ไม่มี train/val_predictions.jsonl")
    # เฉลยลับ (มีเฉพาะตอนซ้อม)
    if c.a.hidden_truth and c.a.hidden_truth.exists():
        truth = {r["id"]: {k: int(r[k]) for k in KEYS} for r in read_csv(c.a.hidden_truth)}
        sa = {}
        for name, rows in c.preds.items():
            sa[name] = agreement([(r.get("answer"), truth[r["id"]]) for r in rows if r.get("id") in truth])
        b, t = sa.get("baseline_predictions.jsonl"), sa.get("predictions.jsonl")
        d = None if b is None or t is None else round(t - b, 1)
        R.info(K, f"เฉลยลับ (ซ้อม): status_agreement trained {t} · baseline {b} · ต่าง {d} (เกณฑ์ ≥ 5.0 · เป้า ≥ 80.0)")
    else:
        R.info(K, "คะแนนบนเฉลยลับ trained เทียบ baseline: ตรวจไม่ได้ (เฉลยอยู่กับผู้สอน)")


# ------------------------------------------------------------------------ K10

def pctl(xs, q):
    if not xs:
        return None
    s = sorted(xs)
    k = min(max(math.ceil(Fraction(str(q)) * len(s)), 1), len(s))
    return s[k - 1]


def is_err(r):
    return r.get("status") != 200 or r.get("error") not in (None, "")


def recompute(rows, W, M, slo_ms=1000):
    out = {}
    for cfg in ("c1", "c2", "c3"):
        g = {}
        for r in rows:
            if r.get("config") == cfg:
                g.setdefault((int(r["n"]), int(r["run"])), []).append(r)
        levels = {}
        for (n, run), recs in g.items():
            ls = ms_int(recs[0]["level_start"])
            lo, hi = ls + W * 1000, ls + (W + M) * 1000
            cnt = [r for r in recs if lo <= ms_int(r["t_start"]) < hi]
            errs = sum(1 for r in cnt if is_err(r))
            okr = [r for r in cnt if not is_err(r)]
            lat = [ms_int(r["t_end"]) - ms_int(r["t_start"]) for r in okr if r.get("t_end")]
            er = errs * 100 / len(cnt) if cnt else None
            p95 = pctl(lat, 0.95)
            levels[(n, run)] = {"n": n, "run": run, "requests": len(cnt), "errors": errs, "error_rate_pct": er,
                                "throughput_rps": len(okr) / M, "p95_ms": p95,
                                "pass": bool(cnt and p95 is not None and p95 <= slo_ms and er < 1)}
        first = {n: lv for (n, run), lv in levels.items() if run == 1}
        cap = max([n for n, lv in first.items() if lv["pass"]], default=0)
        exp, fails = [], 0
        for n in LEVELS_A:
            if n not in first:
                break
            exp.append(n)
            fails = 0 if first[n]["pass"] else fails + 1
            if fails >= 2:
                break
        ran = [n for n in LEVELS_A if n in first]
        stop_ok = ran == exp and (fails >= 2 or exp == list(LEVELS_A))
        out[cfg] = {"capacity": cap, "levels": levels, "stop_ok": stop_ok, "ran": ran}
    return out


def recompute_failover(rows, tl):
    recs = [r for r in rows if r.get("config") == "failover"]
    if not recs:
        return None
    run = int((tl or {}).get("run") or min(int(r.get("run", 1)) for r in recs))
    recs = [r for r in recs if int(r.get("run", 1)) == run] or recs
    t0 = ms_int((tl or {}).get("t0_utc")) or ms_int(recs[0]["level_start"])
    stop = ms_int((tl or {}).get("stop_utc")) or t0 + 30000
    e = {"0_30": 0, "30_40": 0, "40_90": 0}
    for r in recs:
        rel = ms_int(r["t_start"]) - t0
        if rel < 0 or rel >= 90000:
            continue
        end = ms_int(r.get("t_end"))
        if rel < 30000 and (end is None or end > stop):
            w = "30_40"
        else:
            w = "0_30" if rel < 30000 else ("30_40" if rel < 40000 else "40_90")
        e[w] += is_err(r)
    return {"n_users": int((tl or {}).get("n_users") or recs[0]["n"]), "errors_0_30": e["0_30"],
            "errors_30_40": e["30_40"], "errors_40_90": e["40_90"], "pass": e["40_90"] == 0}


def close(a, b):
    if a is None or b is None:
        return a is None and b is None
    if b == 0:
        return a == 0
    return abs(Fraction(str(a)) - Fraction(str(b))) <= Fraction(1, 100) * abs(Fraction(str(b)))


def k10(c: Ctx, R: Report):
    K = "K10"
    if not c.raw:
        R.fail(K, "ไม่มี loadgen_raw.jsonl")
        return
    if not c.summary:
        R.fail(K, "ไม่มี summary.json")
        return
    if c.raw_bad:
        R.warn(K, f"loadgen_raw.jsonl มี {c.raw_bad} บรรทัดที่ไม่ใช่ JSON")
    proto = c.summary.get("protocol", {})
    W, M = int(proto.get("warmup_s", 10)), int(proto.get("measure_s", 60))
    if (W, M) != (10, 60):
        R.warn(K, f"summary.json ใช้ warm-up {W} s + วัด {M} s (ไม่ใช่ protocol 10 + 60 · ใช้ได้เฉพาะตอนซ้อม)")
    x = recompute(c.raw, W, M)
    for cfg in ("c1", "c2", "c3"):
        rep = c.summary.get(cfg) or {}
        xc = x[cfg]
        if not xc["levels"]:
            R.fail(K, f"{cfg}: ไม่มีข้อมูลใน loadgen_raw.jsonl")
            continue
        bad = []
        if rep.get("capacity") != xc["capacity"]:
            bad.append(f"capacity {rep.get('capacity')} ≠ {xc['capacity']}")
        rl = {(lv["n"], lv["run"]): lv for lv in rep.get("levels", [])}
        for key, lv in xc["levels"].items():
            g = rl.get(key)
            if g is None:
                bad.append(f"n={key[0]} run={key[1]} ไม่มีใน summary")
                continue
            for k in ("requests", "errors", "pass"):
                if g.get(k) != lv[k]:
                    bad.append(f"n={key[0]} {k} {g.get(k)} ≠ {lv[k]}")
            for k in ("error_rate_pct", "throughput_rps", "p95_ms"):
                if not close(g.get(k), lv[k]):
                    bad.append(f"n={key[0]} {k} {g.get(k)} ≠ {lv[k]}")
        if len(rl) != len(xc["levels"]):
            bad.append(f"จำนวนขั้น {len(rl)} ≠ {len(xc['levels'])}")
        R.check(K, not bad, f"{cfg}: capacity {xc['capacity']} · {len(xc['levels'])} ขั้น {xc['ran']} ตรงกับ summary.json",
                f"{cfg}: " + "; ".join(bad[:6]))
        R.check(K, xc["stop_ok"], f"{cfg}: รันตามลำดับจนถึงกติกาหยุด", f"{cfg}: ขั้นที่รัน {xc['ran']} ไม่ครบกติกาหยุด (C3a)")
    xf = recompute_failover(c.raw, c.timeline)
    rf = c.summary.get("failover")
    if xf is None:
        R.fail(K, "ไม่มีคำขอ config=failover")
    elif not rf:
        R.fail(K, "summary.json ไม่มี failover")
    else:
        bad = [f"{k} {rf.get(k)} ≠ {xf[k]}" for k in xf if rf.get(k) != xf[k]]
        R.check(K, not bad, f"failover: n_users {xf['n_users']} · error [0,30) {xf['errors_0_30']} · [30,40) {xf['errors_30_40']} "
                f"· [40,90) {xf['errors_40_90']} ตรงกับ summary.json", "failover: " + "; ".join(bad))
        R.info(K, f"C4c: error ช่วง [40,90) = {xf['errors_40_90']} → {'ผ่าน' if xf['pass'] else 'ไม่ผ่าน'}")


# ------------------------------------------------------------------------ K11

def k11(c: Ctx, R: Report):
    K = "K11"
    tl = c.timeline
    if not tl:
        R.fail(K, "ไม่มี failover_timeline.json")
        return
    miss = [k for k in ("tag", "t0_utc", "stop_utc", "restart_utc", "stopped_upstreams", "n_users") if tl.get(k) in (None, "", [])]
    R.check(K, not miss, "failover_timeline.json มีช่องครบ", f"failover_timeline.json ขาด {miss}")
    t0, stop, rst = parse_t(tl.get("t0_utc")), parse_t(tl.get("stop_utc")), parse_t(tl.get("restart_utc"))
    if t0 is None or stop is None:
        return
    off = stop - t0
    R.check(K, 28 <= off <= 32, f"หยุดกลุ่ม GPU 1 ที่วินาทีที่ {off:.2f} (30 ± 2)", f"หยุดที่วินาทีที่ {off:.2f} (ต้อง 30 ± 2)")
    if rst is not None:
        R.check(K, rst >= t0 + 90, f"เปิดกลับหลังครบ 90 s (วินาทีที่ {rst - t0:.1f})", f"เปิดกลับที่วินาทีที่ {rst - t0:.1f} < 90")
    ups = tl.get("stopped_upstreams") or []
    R.check(K, bool(ups) and all(group_of(u) == 1 for u in ups), f"stopped_upstreams {ups} เป็นกลุ่ม GPU 1",
            f"stopped_upstreams {ups} ไม่ใช่กลุ่ม GPU 1 ทั้งหมด")
    cap = recompute(c.raw, *(lambda p: (int(p.get("warmup_s", 10)), int(p.get("measure_s", 60))))((c.summary or {}).get("protocol", {})))["c3"]["capacity"] if c.raw else 0
    nf = max(1, int(cap * 0.5))
    R.check(K, tl.get("n_users") == nf, f"n_users {nf} = max(1, ⌊ความจุ c3 {cap} × 0.5⌋)", f"n_users {tl.get('n_users')} ≠ {nf}")
    p = pick(c.serv, "nginx_error.log")
    hits = []
    if p.exists():
        opener = gzip.open if p.suffix == ".gz" else open
        pat = re.compile(r"^(\d{4})/(\d\d)/(\d\d) (\d\d):(\d\d):(\d\d) ")
        with opener(p, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                m = pat.match(line)
                if not m or "upstream" not in line or not re.search(r"127\.0\.0\.1:82\d\d", line):
                    continue
                t = calendar.timegm(tuple(int(x) for x in m.groups()) + (0, 0, 0)) - c.a.error_log_utc_offset_s
                if stop - 1 <= t <= stop + 11:
                    hits.append(line.strip())
    R.check(K, bool(hits), f"nginx_error.log มี {len(hits)} บรรทัดของ upstream 82xx ภายใน 10 s หลังหยุด: {hits[0][:110] if hits else ''}",
            "nginx_error.log ไม่มีบรรทัดของ upstream 82xx ภายใน [stop − 1, stop + 11] s")
    before = [b for b in c.beats if b.t <= stop and b.gpu(1) and b.gpu(1)["mem"] is not None]
    after = [b for b in c.beats if stop < b.t <= stop + 15 and b.gpu(1) and b.gpu(1)["mem"] is not None]
    if not before or not after:
        R.fail(K, f"heartbeat ไม่พอเทียบหน่วยความจำ GPU 1 (ก่อนหยุด {len(before)} · 15 s หลังหยุด {len(after)} บรรทัด)")
    else:
        m0 = before[-1].gpu(1)["mem"]
        m1 = min(b.gpu(1)["mem"] for b in after)
        R.check(K, m1 < m0, f"heartbeat: GPU 1 mem {m0:.0f} → {m1:.0f} MB ภายใน 15 s หลังหยุด",
                f"heartbeat: GPU 1 mem ไม่ลด ({m0} → {m1}) ภายใน 15 s")


# ------------------------------------------------------------------------ K15

def k15(c: Ctx, R: Report):
    K = "K15"
    if not c.live:
        R.fail(K, "ไม่พบ evidence/live")
        return
    fdir = c.live / "timelapse" / "frames"
    frames = sorted(fdir.glob("*_[0-9][0-9][0-9][0-9].jpg")) if fdir.exists() else []
    if not frames:
        R.fail(K, f"ไม่มีภาพใน {fdir}")
    allh = set()
    first_seen: dict[str, float] = {}
    for b in c.beats:
        for h in b.hashes:
            first_seen.setdefault(h, b.t)
            allh.add(h)
    tdir = c.a.frames_dir
    total = 0
    for ph in ("train", "eval"):
        fs = [f for f in frames if f.name.startswith(ph + "_")]
        if not fs:
            R.fail(K, f"ไม่มีภาพช่วง {ph}")
            continue
        nums = [int(f.stem.split("_")[1]) for f in fs]
        R.check(K, nums == list(range(1, len(fs) + 1)), f"{ph}: {len(fs)} ภาพ เลขต่อเนื่อง 1–{len(fs)}",
                f"{ph}: เลขภาพไม่ต่อเนื่อง (ขาด {sorted(set(range(1, max(nums) + 1)) - set(nums))[:10]})")
        R.check(K, len(fs) <= 180, f"{ph}: ≤ 180 ภาพ", f"{ph}: {len(fs)} ภาพ > 180")
        miss, late, times = [], [], []
        for f in fs:
            sha = sha256_file(f)
            total += f.stat().st_size
            src = (tdir / f.name) if tdir and (tdir / f.name).exists() else f
            t = src.stat().st_mtime
            times.append(t)
            if sha not in allh:
                miss.append(f.name)
            elif first_seen[sha] - t > 60 + c.a.hb_slack_s:
                late.append(f.name)
        R.check(K, not miss, f"{ph}: sha256 ของทุกภาพอยู่ใน heartbeat", f"{ph}: ภาพที่ sha256 ไม่อยู่ใน heartbeat {len(miss)}: {miss[:5]}")
        if late:
            R.warn(K, f"{ph}: {len(late)} ภาพปรากฏใน heartbeat ช้ากว่าเวลาไฟล์ > 60 s + {c.a.hb_slack_s} s (heartbeat ทุก 60 s ในช่วง train ทำให้วัดละเอียดไม่ได้): {late[:3]}")
        d = [b - a for a, b in zip(times, times[1:])]
        badd = [(fs[i + 1].name, round(x, 1)) for i, x in enumerate(d) if not (15 <= x <= 25)]
        R.check(K, not badd, f"{ph}: ระยะห่าง {min(d):.1f}–{max(d):.1f} s (20 ± 5) จากเวลาไฟล์ "
                f"{'ของ --frames-dir' if tdir else 'ใน evidence/live'}" if d else f"{ph}: ภาพเดียว",
                f"{ph}: ระยะห่างนอก 20 ± 5 s {len(badd)} จุด เช่น {badd[:4]}")
        segs = c.segs.get(ph, [])
        outside = [fs[i].name for i, t in enumerate(times)
                   if not any((s["prev"] or s["first"]) <= t <= (s["next"] or s["last"] + 60) for s in segs)]
        R.check(K, not outside, f"{ph}: ทุกภาพอยู่ในช่วง {ph} ของ heartbeat", f"{ph}: ภาพนอกช่วง {ph} {len(outside)}: {outside[:4]}")
        big = [f.name for f in fs if f.stat().st_size > 150 * 1024]
        if big:
            R.warn(K, f"{ph}: ภาพเกิน 150 KB {len(big)} ภาพ (หักคะแนนรูปแบบ)")
        mp4 = c.live / "timelapse" / f"{ph}.mp4"
        if mp4.exists():
            sz = mp4.stat().st_size
            R.check(K, sz <= 10 * 1024 * 1024, f"{ph}.mp4 {sz / 1e6:.2f} MB (≤ 10 MB)", f"{ph}.mp4 {sz / 1e6:.2f} MB > 10 MB")
        else:
            R.fail(K, f"ไม่มี timelapse/{ph}.mp4 (รัน session.sh pack)")
        if fs:  # 3 ภาพให้เปิดดูเทียบ loss/util (ผู้ตรวจสุ่ม 3 ภาพ)
            rnd = random.Random(0)
            for f in sorted(rnd.sample(fs, min(3, len(fs)))):
                t = (tdir / f.name).stat().st_mtime if tdir and (tdir / f.name).exists() else f.stat().st_mtime
                hb = min(c.beats, key=lambda b: abs(b.t - t)) if c.beats else None
                util = [g["util"] for g in hb.gpus] if hb else None
                R.info(K, f"สุ่มดู {f.name} @ {iso(t)} · heartbeat ใกล้สุด {iso(hb.t) if hb else '-'} util {util}")
    if total:
        R.check(K, total <= 30 * 1024 * 1024, f"ภาพรวม {total / 1e6:.1f} MB (≤ 30 MB)", f"ภาพรวม {total / 1e6:.1f} MB > 30 MB")


CHECKS = {"K1": k1, "K2": k2, "K3": k3, "K4": k4, "K5": k5, "K7": k7, "K8": k8, "K9": k9, "K10": k10, "K11": k11, "K15": k15}


def main(argv=None) -> int:
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results", type=Path, default=Path(os.environ.get("HW_ROOT", str(Path.home() / "hw"))) / "results")
    ap.add_argument("--evidence", type=Path, default=Path(os.environ.get("EVIDENCE_REPO", str(Path.home() / "evidence"))),
                    help="clone ของ branch evidence-live (หรือโฟลเดอร์ evidence/live)")
    ap.add_argument("--app", type=Path, default=here.parents[1], help="โฟลเดอร์ hw/app (ตรวจ .env.example)")
    ap.add_argument("--nonce", default=None)
    ap.add_argument("--tag", default=None)
    ap.add_argument("--manifest", type=Path, default=None, help="ใช้เมื่อ results/quality/manifest.csv ยังไม่มี")
    ap.add_argument("--release-dir", type=Path, default=None, help="โฟลเดอร์ best.pt/baseline.pt (ค่าเริ่ม results/train/weights)")
    ap.add_argument("--frames-dir", type=Path, default=None, help="ภาพต้นฉบับที่ capture.py เก็บ (ใช้เวลาไฟล์วัดระยะห่าง)")
    ap.add_argument("--hidden-truth", type=Path, default=None, help="id,cola,fanta,sprite (ตอนซ้อมเท่านั้น)")
    ap.add_argument("--hb-slack-s", type=float, default=65.0, help="ความคลาดของรอบ heartbeat ที่ยอมให้ (K15)")
    ap.add_argument("--error-log-utc-offset-s", type=int, default=0, help="nginx error_log เป็นเวลาท้องถิ่น · เครื่องที่เช่าตั้ง UTC = 0")
    ap.add_argument("--only", default=None, help="เช่น K7,K8")
    ap.add_argument("--json", type=Path, default=None)
    a = ap.parse_args(argv)
    a.results = a.results.expanduser().resolve()
    a.evidence = a.evidence.expanduser().resolve() if a.evidence else None
    c = Ctx(a)
    R = Report()
    keys = [k.strip().upper() for k in a.only.split(",")] if a.only else list(CHECKS)
    print(f"check_evidence · results {a.results} · evidence {c.live} · tag {c.tag} · heartbeat {len(c.beats)} บรรทัด"
          + (f" ({iso(c.beats[0].t)} → {iso(c.beats[-1].t)})" if c.beats else ""))
    if c.beats:
        print("ช่วงใน heartbeat: " + " · ".join(f"{ph} {iso(s['first'])[11:19]}–{iso(s['last'])[11:19]}"
                                              for ph in PHASES for s in c.segs.get(ph, [])))
    for k in keys:
        try:
            CHECKS[k](c, R)
        except Exception as e:  # noqa: BLE001 ตรวจข้ออื่นต่อ
            R.fail(k, f"ตรวจไม่สำเร็จ: {type(e).__name__}: {e}")
    for k in keys:
        print(f"\n{k}: {R.verdict(k)}")
        for kk, lv, msg in R.rows:
            if kk == k:
                print(f"  [{lv}] {msg}")
    verdicts = {k: R.verdict(k) for k in keys}
    print("\nสรุป: " + " · ".join(f"{k} {v}" for k, v in verdicts.items()))
    if a.json:
        a.json.write_text(json.dumps({"verdicts": verdicts, "rows": R.rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if "FAIL" in verdicts.values() else 0


if __name__ == "__main__":
    sys.exit(main())
