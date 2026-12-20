#!/usr/bin/env python3
"""CoolerCheck · สรุปผล Serving จาก loadgen_raw.jsonl (แทร็ก A · hw-6a-6ne9uh)

คำนวณ summary.json จาก results/serving/loadgen_raw.jsonl (+ failover_timeline.json) เท่านั้น
ตามนิยามของ hw_checker ใน README_hw.md หัวข้อ "การวัด Serving":

  คำขอที่นับของ 1 ขั้น = t_start อยู่ใน [level_start + 10 s, level_start + 70 s)
                         (เริ่มในช่วงวัดแต่จบหลังช่วงวัดยังนับ)
  error               = status != 200 หรือมีช่อง error (timeout · เชื่อมต่อไม่ได้ · ไม่ใช่ 200)
  error_rate_pct      = error ที่นับ ÷ คำขอที่นับ × 100
  latency_ms          = t_end − t_start (จากเวลา ISO ละเอียดมิลลิวินาทีในไฟล์ · คิดเป็นจำนวนเต็ม ms)
  percentile          = nearest-rank บนคำขอที่นับและสำเร็จ: xs เรียงน้อยไปมาก · p(q) = xs[ceil(q·len) − 1]
  throughput_rps      = คำขอที่นับและสำเร็จ ÷ 60
  pass (SLO ข้อ 10)   = p95 ≤ 1000 ms และ error rate < 1 %
  capacity            = N สูงสุดในขั้นที่รันและผ่าน (ใช้ run = 1 เท่านั้น) · ไม่มีขั้นผ่าน = 0
  failover            = error ตาม t_start − t0 ใน [0,30) · [30,40) · [40,90) วินาที ·
                        คำขอที่เริ่มก่อนวินาทีที่ 30 แต่จบหลัง stop_utc (หรือไม่จบ) นับเป็นของ [30,40) ·
                        pass เมื่อ error ของ [40,90) = 0

ใช้:
  python3 ai/loadgen/summarize.py                       # เขียน $HW_ROOT/results/serving/summary.json
  python3 ai/loadgen/summarize.py --dir DIR --check     # คำนวณซ้ำแล้วเทียบกับ summary.json เดิม (K10 · ≤ 1 %)
  python3 ai/loadgen/summarize.py --selftest            # ทดสอบนิยาม percentile (ตัวอย่าง 20 ค่าในโจทย์) และช่วงเวลา

ไฟล์นี้ใช้ standard library อย่างเดียว · loadgen.py และ failover.py import ฟังก์ชันจากไฟล์นี้
เพื่อใช้กติกาหยุดและนิยามเดียวกับที่รายงาน
"""
from __future__ import annotations

import argparse
import datetime as _dt
import gzip
import hashlib
import json
import math
import os
import sys
from fractions import Fraction
from pathlib import Path

TAG_DEFAULT = "hw-6a-6ne9uh"
CONFIGS = ("c1", "c2", "c3")
LEVELS_A = (1, 2, 4, 8, 16, 32, 48, 64, 96, 128, 192, 256)
SLO_P95_MS = 1000           # PROBLEM.md §8
SLO_ERROR_PCT_LT = 1        # error rate < 1 %
WARMUP_S = 10
MEASURE_S = 60
FAILOVER_S = 90
FAILOVER_STOP_S = 30
FAILOVER_WINDOWS = ((0, 30), (30, 40), (40, 90))
TOLERANCE = Fraction(1, 100)  # ค่าใน summary.json ต่างจากที่คำนวณซ้ำได้ไม่เกิน 1 %


def hw_root() -> Path:
    return Path(os.environ.get("HW_ROOT", "/root/hw"))


def default_serving_dir() -> Path:
    return Path(os.environ.get("SERVING_DIR", str(hw_root() / "results" / "serving")))


# ---------------------------------------------------------------- เวลา

def utc_iso(ts: float | None = None) -> str:
    """เวลา UTC ISO 8601 ละเอียดมิลลิวินาที (ตัดเศษ) เช่น 2026-12-20T08:15:30.123Z"""
    if ts is None:
        d = _dt.datetime.now(_dt.timezone.utc)
    else:
        d = _dt.datetime.fromtimestamp(ts, _dt.timezone.utc)
    return d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"


_EPOCH = _dt.datetime(1970, 1, 1, tzinfo=_dt.timezone.utc)


def ms(s: str | None) -> int | None:
    """ISO 8601 (Z หรือ +00:00) -> มิลลิวินาทีตั้งแต่ epoch แบบจำนวนเต็ม · None -> None"""
    if s is None:
        return None
    t = s.strip()
    if t.endswith("Z"):
        t = t[:-1] + "+00:00"
    d = _dt.datetime.fromisoformat(t)
    if d.tzinfo is None:
        d = d.replace(tzinfo=_dt.timezone.utc)
    delta = d - _EPOCH
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


# ---------------------------------------------------------------- นิยาม

def percentile(xs, q) -> float | int | None:
    """nearest-rank: เรียง xs น้อยไปมาก แล้ว p(q) = xs[ceil(q × len(xs)) − 1] (คิดด้วยเศษส่วนแท้)"""
    if not xs:
        return None
    s = sorted(xs)
    k = math.ceil(Fraction(str(q)) * len(s))
    k = min(max(k, 1), len(s))
    return s[k - 1]


def is_error(r: dict) -> bool:
    return r.get("status") != 200 or r.get("error") not in (None, "")


def latency_ms(r: dict) -> int | None:
    a, b = ms(r.get("t_start")), ms(r.get("t_end"))
    if a is None or b is None:
        return None
    return b - a


def level_stats(records: list[dict], warmup_s: int = WARMUP_S, measure_s: int = MEASURE_S,
                slo_p95_ms: float = SLO_P95_MS, slo_err_pct: float = SLO_ERROR_PCT_LT) -> dict:
    """สถิติของ 1 ขั้น (records = ทุกบรรทัดของ config/n/run เดียวกัน รวม warm-up)"""
    if not records:
        raise ValueError("ขั้นนี้ไม่มีคำขอ")
    ls = ms(records[0]["level_start"])
    lo, hi = ls + warmup_s * 1000, ls + (warmup_s + measure_s) * 1000
    counted = [r for r in records if lo <= ms(r["t_start"]) < hi]
    errors = sum(1 for r in counted if is_error(r))
    ok = [r for r in counted if not is_error(r)]
    lats = [latency_ms(r) for r in ok]
    lats = [x for x in lats if x is not None]
    n_req = len(counted)
    err_pct = (errors * 100 / n_req) if n_req else None
    p95 = percentile(lats, 0.95)
    thr = len(ok) / measure_s
    passed = bool(n_req and p95 is not None and p95 <= slo_p95_ms and err_pct < slo_err_pct)
    ups = {}
    for r in counted:
        for a in str(r.get("x_upstream") or "-").split(","):
            a = a.strip()
            ups[a] = ups.get(a, 0) + 1
    return {
        "n": int(records[0]["n"]),
        "run": int(records[0]["run"]),
        "level_start": records[0]["level_start"],
        "requests": n_req,
        "successes": len(ok),
        "errors": errors,
        "error_rate_pct": None if err_pct is None else round(err_pct, 6),
        "throughput_rps": round(thr, 6),
        "p95_ms": p95,
        "p50_ms": percentile(lats, 0.50),
        "pass": passed,
        "sent_total": len(records),
        "upstreams": dict(sorted(ups.items())),
    }


def group_levels(rows: list[dict], config: str) -> dict[tuple[int, int], list[dict]]:
    g: dict[tuple[int, int], list[dict]] = {}
    for r in rows:
        if r.get("config") == config:
            g.setdefault((int(r["n"]), int(r["run"])), []).append(r)
    return g


def config_summary(rows: list[dict], config: str, levels_order=LEVELS_A, **kw) -> dict:
    g = group_levels(rows, config)
    levels = [level_stats(recs, **kw) for _, recs in sorted(g.items(), key=lambda kv: (kv[0][1], levels_order.index(kv[0][0]) if kv[0][0] in levels_order else 999))]
    first = {lv["n"]: lv for lv in levels if lv["run"] == 1}
    passed = [n for n, lv in first.items() if lv["pass"]]
    capacity = max(passed) if passed else 0
    # ตรวจกติกาหยุด (C3a): รันจากขั้นแรกตามลำดับ ไม่ข้ามขั้น หยุดเมื่อไม่ผ่าน 2 ขั้นติดกัน หรือครบทุกขั้น
    ran = [n for n in levels_order if n in first]
    expected, fails = [], 0
    for n in levels_order:
        if n not in first:
            break
        expected.append(n)
        fails = 0 if first[n]["pass"] else fails + 1
        if fails >= 2:
            break
    stop_reason = None
    if fails >= 2:
        stop_reason = "2 consecutive levels failed SLO"
    elif expected == list(levels_order):
        stop_reason = "all levels run"
    stop_ok = stop_reason is not None and ran == expected
    return {
        "capacity": capacity,
        "levels": levels,
        "levels_run": ran,
        "stop_rule_ok": stop_ok,
        "stop_reason": stop_reason,
    }


def next_level_after(levels_run_first: list[dict], levels_order=LEVELS_A) -> int | None:
    """จากผลรอบแรกที่รันแล้ว (เรียงตาม levels_order) บอกขั้นถัดไปที่ต้องรัน · None = ครบกติกาหยุดแล้ว"""
    by_n = {lv["n"]: lv for lv in levels_run_first}
    fails = 0
    for n in levels_order:
        if n not in by_n:
            return n
        fails = 0 if by_n[n]["pass"] else fails + 1
        if fails >= 2:
            return None
    return None


def failover_summary(rows: list[dict], timeline: dict | None) -> dict | None:
    recs = [r for r in rows if r.get("config") == "failover"]
    if not recs:
        return None
    runs = sorted({int(r.get("run", 1)) for r in recs})
    # failover_timeline.json บอก run ของตัวเอง (ทำซ้ำ -> timeline เป็นของรอบล่าสุด) · ไม่มี -> รอบแรก
    use = int((timeline or {}).get("run") or runs[0])
    if use not in runs:
        use = runs[0]
    recs = [r for r in recs if int(r.get("run", 1)) == use]
    t0 = ms((timeline or {}).get("t0_utc")) or ms(recs[0]["level_start"])
    stop = ms((timeline or {}).get("stop_utc")) or (t0 + FAILOVER_STOP_S * 1000)
    out = {"n_users": int((timeline or {}).get("n_users") or recs[0]["n"]), "run": use}
    win_err = {w: 0 for w in FAILOVER_WINDOWS}
    win_req = {w: 0 for w in FAILOVER_WINDOWS}
    stop_rel = FAILOVER_STOP_S * 1000
    for r in recs:
        rel = ms(r["t_start"]) - t0
        if rel < 0 or rel >= FAILOVER_S * 1000:
            continue
        end = ms(r.get("t_end"))
        if rel < stop_rel and (end is None or end > stop):
            w = (30, 40)  # เริ่มก่อนวินาทีที่ 30 แต่ยังไม่จบตอนหยุด upstream
        else:
            w = next(w for w in FAILOVER_WINDOWS if w[0] * 1000 <= rel < w[1] * 1000)
        win_req[w] += 1
        if is_error(r):
            win_err[w] += 1
    for (a, b) in FAILOVER_WINDOWS:
        out[f"errors_{a}_{b}"] = win_err[(a, b)]
    for (a, b) in FAILOVER_WINDOWS:
        out[f"requests_{a}_{b}"] = win_req[(a, b)]
    out["pass"] = win_err[(40, 90)] == 0 and win_req[(40, 90)] > 0
    if timeline:
        out["t0_utc"] = timeline.get("t0_utc")
        out["stop_utc"] = timeline.get("stop_utc")
        out["stop_offset_s"] = round((stop - t0) / 1000, 3)
        out["stopped_upstreams"] = timeline.get("stopped_upstreams")
    return out


# ---------------------------------------------------------------- ไฟล์

def raw_path(d: Path) -> Path:
    p = d / "loadgen_raw.jsonl"
    if not p.exists() and (d / "loadgen_raw.jsonl.gz").exists():
        return d / "loadgen_raw.jsonl.gz"
    return p


def read_raw(path: Path) -> list[dict]:
    if not path.exists():
        return []
    opener = gzip.open if path.suffix == ".gz" else open
    rows = []
    with opener(path, "rt", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # บรรทัดสุดท้ายที่เขียนไม่จบ (process ถูกหยุดกลางคัน) -> ข้าม แต่แจ้ง
                print(f"[summarize] WARN: {path.name}:{i} ไม่ใช่ JSON (ข้าม)", file=sys.stderr)
    return rows


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def protocol_windows(d: Path) -> tuple[int, int]:
    """ช่วง warm-up/วัดที่ summary.json เดิมใช้ (ปกติ = 10/60 ตาม protocol · ต่างเฉพาะตอนทดสอบ)"""
    try:
        p = json.loads((d / "summary.json").read_text(encoding="utf-8")).get("protocol", {})
        return int(p.get("warmup_s", WARMUP_S)), int(p.get("measure_s", MEASURE_S))
    except (OSError, ValueError):
        return WARMUP_S, MEASURE_S


def build_summary(d: Path, tag: str | None = None, warmup_s: int | None = None, measure_s: int | None = None) -> dict:
    if warmup_s is None or measure_s is None:
        warmup_s, measure_s = protocol_windows(d)
    rp = raw_path(d)
    rows = read_raw(rp)
    tl_path = d / "failover_timeline.json"
    timeline = json.loads(tl_path.read_text(encoding="utf-8")) if tl_path.exists() else None
    tags = sorted({r.get("tag") for r in rows if r.get("tag")})
    out = {
        "tag": tag or (tags[0] if len(tags) == 1 else TAG_DEFAULT),
        "slo": {"p95_latency_ms_max": SLO_P95_MS, "error_rate_pct_lt": SLO_ERROR_PCT_LT},
        "protocol": {"levels": list(LEVELS_A), "warmup_s": warmup_s, "measure_s": measure_s,
                     "percentile": "nearest-rank xs[ceil(q*len)-1] on counted successes",
                     "capacity_uses_run": 1},
    }
    for c in CONFIGS:
        out[c] = config_summary(rows, c, warmup_s=warmup_s, measure_s=measure_s)
    out["failover"] = failover_summary(rows, timeline)
    out["source"] = {"file": rp.name, "lines": len(rows),
                     "sha256": sha256_file(rp) if rp.exists() else None, "tags": tags}
    out["generated_utc"] = utc_iso()
    if warmup_s != WARMUP_S or measure_s != MEASURE_S:
        out["protocol"]["WARNING"] = "ช่วงเวลาไม่ตรง protocol (ใช้ทดสอบเท่านั้น)"
    return out


def write_summary(d: Path, **kw) -> dict:
    s = build_summary(d, **kw)
    p = d / "summary.json"
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(p)
    return s


# ---------------------------------------------------------------- ตรวจ (K10)

EXACT_KEYS = {"capacity", "requests", "errors", "pass", "n", "run", "n_users",
              "errors_0_30", "errors_30_40", "errors_40_90"}
NUM_KEYS = {"error_rate_pct", "throughput_rps", "p95_ms"}


def _close(reported, recomputed) -> bool:
    if reported is None or recomputed is None:
        return reported is None and recomputed is None
    a, b = Fraction(str(reported)), Fraction(str(recomputed))
    if b == 0:
        return a == 0
    return abs(a - b) <= TOLERANCE * abs(b)


def compare(reported: dict, recomputed: dict) -> list[str]:
    bad = []
    for c in CONFIGS:
        r, x = reported.get(c) or {}, recomputed.get(c) or {}
        if r.get("capacity") != x.get("capacity"):
            bad.append(f"{c}.capacity: รายงาน {r.get('capacity')} · คำนวณซ้ำ {x.get('capacity')}")
        rl = {(lv["n"], lv["run"]): lv for lv in r.get("levels", [])}
        for lv in x.get("levels", []):
            key = (lv["n"], lv["run"])
            got = rl.get(key)
            if got is None:
                bad.append(f"{c} n={key[0]} run={key[1]}: ไม่มีใน summary.json")
                continue
            for k in ("requests", "pass") + (("errors",) if "errors" in got else ()):
                if got.get(k) != lv.get(k):
                    bad.append(f"{c} n={key[0]} run={key[1]} {k}: รายงาน {got.get(k)} · คำนวณซ้ำ {lv.get(k)}")
            for k in NUM_KEYS:
                if not _close(got.get(k), lv.get(k)):
                    bad.append(f"{c} n={key[0]} run={key[1]} {k}: รายงาน {got.get(k)} · คำนวณซ้ำ {lv.get(k)}")
        if len(rl) != len(x.get("levels", [])):
            bad.append(f"{c}: จำนวนขั้นใน summary.json {len(rl)} · ในข้อมูลดิบ {len(x.get('levels', []))}")
    rf, xf = reported.get("failover"), recomputed.get("failover")
    if (rf is None) != (xf is None):
        bad.append(f"failover: รายงาน {'มี' if rf else 'ไม่มี'} · ข้อมูลดิบ {'มี' if xf else 'ไม่มี'}")
    elif xf:
        for k in ("n_users", "errors_0_30", "errors_30_40", "errors_40_90", "pass"):
            if rf.get(k) != xf.get(k):
                bad.append(f"failover.{k}: รายงาน {rf.get(k)} · คำนวณซ้ำ {xf.get(k)}")
    return bad


def print_table(s: dict) -> None:
    for c in CONFIGS:
        cs = s[c]
        print(f"{c}: capacity={cs['capacity']} levels={cs['levels_run']} stop_rule_ok={cs['stop_rule_ok']} ({cs['stop_reason']})")
        for lv in cs["levels"]:
            print(f"   n={lv['n']:>3} run={lv['run']} req={lv['requests']:>6} err={lv['errors']:>4} "
                  f"err%={lv['error_rate_pct']} p95={lv['p95_ms']} rps={lv['throughput_rps']} pass={lv['pass']}")
    f = s.get("failover")
    if f:
        print(f"failover: n_users={f['n_users']} errors 0-30={f['errors_0_30']} 30-40={f['errors_30_40']} "
              f"40-90={f['errors_40_90']} pass={f['pass']}")


# ---------------------------------------------------------------- selftest

def selftest() -> None:
    # ตัวอย่างในโจทย์: 20 ค่า -> p95 = ค่าลำดับที่ ceil(0.95 × 20) = 19 · p5 = ค่าลำดับที่ ceil(0.05 × 20) = 1
    xs = [v * 10 for v in range(20, 0, -1)]          # 200, 190, …, 10 (ไม่เรียง)
    assert percentile(xs, 0.95) == 190, percentile(xs, 0.95)   # ลำดับที่ 19 ของ 10..200
    assert percentile(xs, 0.05) == 10, percentile(xs, 0.05)    # ลำดับที่ 1
    assert percentile([5], 0.95) == 5 and percentile([], 0.95) is None
    assert percentile(list(range(1, 101)), 0.95) == 95 and percentile(list(range(1, 61)), 0.05) == 3
    for n in range(1, 5001):  # ไม่มีความคลาดเคลื่อนของเลขทศนิยม
        assert math.ceil(Fraction(95, 100) * n) == math.ceil(0.95 * n)
    # ช่วงที่นับ [ls+10, ls+70) · คำขอที่เริ่มก่อน 70 แต่จบหลังยังนับ
    base = 1_800_000_000.0
    ls = utc_iso(base)

    def rec(t, lat, status=200, err=None, n=1, run=1, cfg="c1"):
        return {"tag": TAG_DEFAULT, "config": cfg, "n": n, "run": run, "user": 0, "item_id": "x",
                "level_start": ls, "t_start": utc_iso(base + t), "t_first": utc_iso(base + t + lat / 1000),
                "t_end": None if status == 0 else utc_iso(base + t + lat / 1000), "status": status,
                "request_id": None, "x_upstream": None, "error": err}
    rows = [rec(5, 100), rec(9.999, 100), rec(10.0, 300), rec(69.999, 5000), rec(70.0, 1),
            rec(20, 0, status=0, err="timeout")] + [rec(30 + i, 200) for i in range(17)]
    st = level_stats(rows)
    assert st["requests"] == 20 and st["errors"] == 1 and st["successes"] == 19, st
    assert st["error_rate_pct"] == 5.0 and not st["pass"]
    assert st["p95_ms"] == 5000  # 19 ค่า: ceil(0.95×19)=19 -> ค่ามากสุด
    assert abs(st["throughput_rps"] - 19 / 60) < 1e-6
    # กติกาหยุด
    lv = lambda n, p: {"n": n, "pass": p}  # noqa: E731
    assert next_level_after([lv(1, True), lv(2, False)]) == 4
    assert next_level_after([lv(1, True), lv(2, False), lv(4, False)]) is None
    assert next_level_after([lv(1, False), lv(2, True), lv(4, False), lv(8, True)]) == 16
    assert next_level_after([lv(n, True) for n in LEVELS_A]) is None
    # failover windows
    fo = [dict(rec(t, lat, status=s, err=e, cfg="failover", n=4), level_start=ls) for t, lat, s, e in
          [(1, 100, 200, None), (29.5, 2000, 502, "http 502"), (29.9, 50, 200, None), (35, 0, 0, "timeout"),
           (45, 100, 200, None), (89.9, 100, 200, None), (90.0, 100, 502, "http 502")]]
    tl = {"t0_utc": ls, "stop_utc": utc_iso(base + 30.0), "n_users": 4}
    f = failover_summary(fo, tl)
    assert (f["errors_0_30"], f["errors_30_40"], f["errors_40_90"]) == (0, 2, 0), f
    assert (f["requests_0_30"], f["requests_30_40"], f["requests_40_90"]) == (2, 2, 2), f
    assert f["pass"]
    print("selftest OK · percentile ตัวอย่าง 20 ค่า: p95 = ลำดับที่ 19 · p5 = ลำดับที่ 1 · ช่วงนับ [10,70) · failover windows")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=None, help="โฟลเดอร์ results/serving (ค่าเริ่ม $HW_ROOT/results/serving)")
    ap.add_argument("--check", action="store_true", help="คำนวณซ้ำแล้วเทียบกับ summary.json ที่มีอยู่ ไม่เขียนทับ")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--warmup-s", type=int, default=WARMUP_S, help=argparse.SUPPRESS)
    ap.add_argument("--measure-s", type=int, default=MEASURE_S, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return 0
    d = a.dir or default_serving_dir()
    if a.check:
        p = d / "summary.json"
        if not p.exists():
            print(f"ไม่พบ {p}", file=sys.stderr)
            return 2
        reported = json.loads(p.read_text(encoding="utf-8"))
        x = build_summary(d)
        print_table(x)
        bad = compare(reported, x)
        for c in CONFIGS:
            if x[c]["levels"] and not x[c]["stop_rule_ok"]:
                bad.append(f"{c}: รันไม่ครบตามกติกาหยุด (ขั้นที่รัน {x[c]['levels_run']})")
        if bad:
            print("CHECK FAIL:\n  " + "\n  ".join(bad))
            return 1
        print(f"CHECK OK · summary.json ตรงกับที่คำนวณซ้ำจาก {x['source']['file']} ({x['source']['lines']} บรรทัด)")
        return 0
    custom = (a.warmup_s, a.measure_s) != (WARMUP_S, MEASURE_S)
    s = write_summary(d, warmup_s=a.warmup_s if custom else None, measure_s=a.measure_s if custom else None)
    print_table(s)
    print(f"เขียน {d / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
