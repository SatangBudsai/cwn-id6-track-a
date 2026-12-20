#!/usr/bin/env python3
"""ตัวช่วยของ session.sh (standard library · ไม่ import torch) · แต่ละคำสั่งคืน exit 0 = ใช่/สำเร็จ · 1 = ไม่ใช่/ล้ม

  install-ok · fetch-models --dir · data-done · train-done · val-done · pred-done · eval-done · eval-report
  load-done · failover-done · failover-pass · hb-wait · push-wait · last-ts · cluster-conf · c1-pack · timelapse
  results-complete · weights-in-hb · status
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
AI = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(AI / "loadgen"))

import check_evidence as CE  # noqa: E402

VERBOSE = False


def say(msg: str) -> None:
    print(f"[sessionlib] {msg}", flush=True)


def vsay(msg: str) -> None:
    if VERBOSE:
        say(msg)


def jl(path: Path) -> list[dict] | None:
    """อ่าน jsonl · บรรทัดเสีย → None (ถือว่ายังไม่ครบ)"""
    if not path.exists():
        return None
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            return None
    return out


def manifest_ids(p: Path) -> list[str]:
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [r["id"].strip() for r in csv.DictReader(f)]


def rjson(p: Path):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- install

def cmd_install_ok(a) -> int:
    import importlib.util
    fake = os.environ.get("FAKE_MODEL") == "1"
    need = ["fastapi", "uvicorn"] + ([] if fake else ["ultralytics", "torch", "cv2"])
    miss = [m for m in need if importlib.util.find_spec(m) is None]
    bins = [b for b in ("nginx", "ffmpeg", "git", "curl", "flock", "timeout") if shutil.which(b) is None]
    vsay(f"python modules ขาด {miss or '-'} · โปรแกรมขาด {bins or '-'}")
    return 0 if not miss and not bins else 1


def cmd_fetch_models(a) -> int:
    """โหลด yolo11s.pt (ตั้งต้น) · yolo11n.pt (AMP check ของ Ultralytics) · Arial.ttf ไว้ก่อนช่วง train"""
    os.chdir(a.dir)
    from ultralytics import YOLO
    from ultralytics.utils.checks import check_font
    for name in ("yolo11s.pt", "yolo11n.pt"):
        m = YOLO(name)
        src = Path(getattr(m, "ckpt_path", None) or name)
        if src.exists() and src.resolve() != (Path(a.dir) / name).resolve():
            shutil.copy2(src, Path(a.dir) / name)
        p = Path(a.dir) / name
        say(f"{name}: {p} · {p.stat().st_size} B · sha256 {hashlib.sha256(p.read_bytes()).hexdigest()[:16]}…")
    try:
        say(f"Arial.ttf: {check_font('Arial.ttf')}")
    except Exception as e:  # noqa: BLE001 (ใช้เฉพาะตอนวาดภาพ · plots=False)
        say(f"WARN Arial.ttf: {e}")
    return 0


# ---------------------------------------------------------------- train side

def cmd_data_done(a) -> int:
    out, work = Path(a.out), Path(a.work)
    need = [out / "split.json", out / "DATA-CARD.md", out / "data.yaml", work / "dataset" / "data.yaml",
            work / "dataset" / "val_truth.json"]
    miss = [str(p) for p in need if not p.exists()]
    if miss:
        vsay(f"data: ขาด {miss}")
        return 1
    sp, vt = rjson(out / "split.json"), rjson(work / "dataset" / "val_truth.json")
    if not sp or not vt or len(sp.get("val", [])) != len(vt) or not sp.get("train"):
        vsay("data: split.json / val_truth.json ไม่สอดคล้อง")
        return 1
    vsay(f"data: train {len(sp['train'])} · val {len(sp['val'])} ภาพ")
    return 0


def cmd_train_done(a) -> int:
    out = Path(a.out)
    cfg = rjson(out / "train-config.json") or {}
    w = out / "weights"
    ok = ("train_seconds" in cfg and (out / "model-card.json").exists() and (w / "best.pt").exists()
          and (w / "baseline.pt").exists() and not list(w.glob(".*.tmp-*")))
    tl = CE.read_csv(out / "train-log.csv")
    vl = CE.read_csv(out / "val-log.csv")
    ok = ok and bool(tl) and bool(vl)
    if VERBOSE:
        say(f"train: {'ครบ' if ok else 'ไม่ครบ'} · epochs {cfg.get('epochs')} · steps {len(tl)} · train_seconds {cfg.get('train_seconds')} "
            f"· stop {cfg.get('stop_reason')} · val epochs {len(vl)}")
        if ok and len(vl) < 10:
            say(f"WARN: เทรนได้ {len(vl)} epoch < 10 ตามโจทย์ (งบเวลาหมดก่อน)")
    return 0 if ok else 1


def cmd_val_done(a) -> int:
    out = Path(a.out)
    sp = rjson(out / "split.json") or {}
    rows = jl(out / "val_predictions.jsonl")
    cfg = rjson(out / "train-config.json") or {}
    n = len(sp.get("val", []))
    ok = rows is not None and n > 0 and len(rows) == 2 * n and (out / "val-metrics.json").exists() \
        and cfg.get("conf_threshold") is not None
    if ok:
        ids = {m: sorted(r["id"] for r in rows if r.get("model") == m) for m in ("baseline", "trained")}
        ok = ids["baseline"] == ids["trained"] == sorted(x["id"] for x in sp["val"])
    if VERBOSE:
        vm = rjson(out / "val-metrics.json") or {}
        say(f"validation: {'ครบ' if ok else 'ไม่ครบ'} · {len(rows or [])}/{2 * n} บรรทัด · conf_threshold {cfg.get('conf_threshold')} "
            f"· status_agreement trained {vm.get('trained', {}).get('status_agreement')} · baseline {vm.get('baseline', {}).get('status_agreement')}")
    return 0 if ok else 1


def pred_done(f: Path, man: Path) -> bool:
    rows = jl(f)
    if rows is None or not man.exists():
        return False
    ids = [r.get("id") for r in rows]
    want = manifest_ids(man)
    return len(ids) == len(want) and set(ids) == set(want) and len(set(ids)) == len(ids)


def cmd_pred_done(a) -> int:
    return 0 if pred_done(Path(a.file), Path(a.manifest)) else 1


def cmd_eval_done(a) -> int:
    res, man = Path(a.results), Path(a.manifest)
    a.out = str(res / "train")
    v = cmd_val_done(a) == 0
    b = pred_done(res / "quality" / "baseline_predictions.jsonl", man)
    t = pred_done(res / "quality" / "predictions.jsonl", man)
    vsay(f"eval: validation {v} · baseline_predictions {b} · predictions {t}")
    return 0 if v and b and t else 1


def cmd_eval_report(a) -> int:
    res = Path(a.results)
    vm = rjson(res / "train" / "val-metrics.json") or {}
    say(f"validation (M3): status_agreement trained {vm.get('trained', {}).get('status_agreement')} · baseline "
        f"{vm.get('baseline', {}).get('status_agreement')} · conf_threshold {vm.get('conf_threshold')} · epoch {vm.get('selected_epoch')}")
    acc = CE.read_access_log(res / "serving" / "nginx_access.log")
    rids = {e["rid"] for e in acc}
    for name in ("baseline_predictions.jsonl", "predictions.jsonl"):
        rows = jl(res / "quality" / name) or []
        err = sum(1 for r in rows if r.get("error"))
        g = [0, 0]
        for r in rows:
            ups = CE.split_up(r.get("x_upstream"))
            gi = CE.group_of(ups[-1]) if ups else None
            if gi is not None:
                g[gi] += 1
        thr = {(r["raw"]["conf_threshold"], r["raw"]["imgsz"]) for r in rows if r.get("raw")}
        miss = sum(1 for r in rows if r.get("request_id") and r["request_id"] not in rids)
        say(f"{name}: {len(rows)} บรรทัด · error {err} · GPU0 {g[0]} · GPU1 {g[1]} · (conf, imgsz) {thr} · request_id ไม่พบใน access log {miss}")
    return 0


# ---------------------------------------------------------------- serving side

def _summ():
    import summarize as S  # ai/loadgen/summarize.py
    return S


def cmd_load_done(a) -> int:
    S = _summ()
    d = Path(a.serving)
    rows = S.read_raw(S.raw_path(d))
    if not rows or not (d / "summary.json").exists():
        vsay("load: ยังไม่มี loadgen_raw.jsonl / summary.json")
        return 1
    w, m = S.protocol_windows(d)
    ok = True
    for c in S.CONFIGS:
        cs = S.config_summary(rows, c, warmup_s=w, measure_s=m)
        ok = ok and bool(cs["levels"]) and cs["stop_rule_ok"]
        vsay(f"load {c}: capacity {cs['capacity']} · ขั้น {cs['levels_run']} · กติกาหยุด {cs['stop_rule_ok']} ({cs['stop_reason']})")
    return 0 if ok else 1


def cmd_failover_done(a) -> int:
    S = _summ()
    d = Path(a.serving)
    tl = rjson(d / "failover_timeline.json") or {}
    rows = [r for r in S.read_raw(S.raw_path(d)) if r.get("config") == "failover"]
    return 0 if rows and tl.get("t0_utc") and tl.get("stop_utc") else 1


def cmd_failover_pass(a) -> int:
    s = rjson(Path(a.serving) / "summary.json") or {}
    f = s.get("failover") or {}
    say(f"failover: n_users {f.get('n_users')} · error [0,30) {f.get('errors_0_30')} · [30,40) {f.get('errors_30_40')} "
        f"· [40,90) {f.get('errors_40_90')} · pass {f.get('pass')}")
    return 0 if f.get("pass") else 1


def cmd_cluster_conf(a) -> int:
    """server ที่เปิดอยู่ใช้ conf_threshold/imgsz ตรง train-config.json หรือไม่ (ไม่มี server = ตรง)"""
    cfg = rjson(Path(a.train_config)) or {}
    want_c = cfg.get("conf_threshold")
    want_s = (cfg.get("inference") or {}).get("imgsz") or cfg.get("image_size")
    run_dir = Path(os.environ.get("RUN_DIR", "/tmp/hw-serve"))
    bad = []
    for pf in sorted(run_dir.glob("server_*.pid")):
        port = pf.stem.split("_")[1]
        try:
            pid = int(pf.read_text().strip())
            os.kill(pid, 0)
        except (OSError, ValueError):
            continue
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=3) as r:
                h = json.loads(r.read())
        except Exception:  # noqa: BLE001 กำลังโหลด → ให้ cluster.sh จัดการ
            continue
        if want_c is not None and (abs(float(h.get("conf_threshold", -1)) - float(want_c)) > 1e-9 or
                                   (want_s and int(h.get("imgsz", -1)) != int(want_s))):
            bad.append(f":{port} conf {h.get('conf_threshold')} imgsz {h.get('imgsz')}")
    if bad:
        say(f"server ค่าไม่ตรง train-config (conf {want_c} imgsz {want_s}): {bad}")
        return 1
    return 0


def cmd_c1_pack(a) -> int:
    nonce = os.environ["NONCE"]
    hidden = Path(a.hidden)
    ids = manifest_ids(hidden / "manifest.csv")
    order = sorted(ids, key=lambda i: hashlib.sha256(f"{nonce}:{i}".encode()).hexdigest())[:10]
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    lines = ["rank\tid\tfile\tsha256"]
    for k, i in enumerate(order, 1):
        src = next(p for ext in (".jpg", ".jpeg", ".png", ".JPG", ".PNG") if (p := hidden / f"{i}{ext}").exists())
        shutil.copy2(src, dest / src.name)
        lines.append(f"{k}\t{i}\t{src.name}\t{hashlib.sha256(src.read_bytes()).hexdigest()}")
    (dest / "ORDER10.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    say(f"C1: 10 รายการแรกของ ORDER → {dest} ({', '.join(order[:3])}, …)")
    return 0


# ---------------------------------------------------------------- heartbeat

def cmd_hb_wait(a) -> int:
    hb = Path(a.hb)
    deadline = time.time() + a.timeout
    while True:
        for b in reversed(CE.read_heartbeat(hb)):
            if b.t < a.after:
                break
            if b.phase == a.phase:
                say(f"heartbeat บรรทัด {b.line_no} phase={b.phase} @ {CE.iso(b.t)}")
                return 0
        if time.time() >= deadline:
            return 1
        time.sleep(2)


def cmd_push_wait(a) -> int:
    """รอ heartbeat ที่บอกว่า push สำเร็จหลังเวลา AFTER (recorder.py: last_push="ok" · last_push_ok_utc)
    ผล push ของรอบหนึ่งจะปรากฏในบรรทัดถัดไป (ช่วง teardown ทุก 5 s) · recorder push ทันทีเมื่อเข้า teardown"""
    deadline = time.time() + a.timeout
    while True:
        beats = CE.read_heartbeat(Path(a.hb))
        for b in reversed(beats):
            t = CE.parse_t(b.raw.get("last_push_ok_utc"))
            if b.raw.get("last_push") == "ok" and t and t >= a.after:
                say(f"push สำเร็จ {CE.iso(t)} (heartbeat บรรทัด {b.line_no} · phase {b.phase})")
                return 0
        if time.time() >= deadline:
            b = beats[-1] if beats else None
            say(f"ยังไม่เห็น push สำเร็จหลัง {CE.iso(a.after)} · last_push ล่าสุด = "
                f"{(b.raw.get('last_push') if b else None)!r} @ {CE.iso(CE.parse_t(b.raw.get('last_push_ok_utc')) if b else None)}")
            return 1
        time.sleep(2)


def cmd_last_ts(a) -> int:
    p = Path(a.file)
    t = 0.0
    if p.suffix == ".csv":
        rows = CE.read_csv(p)
        if rows:
            t = CE.parse_t(rows[-1].get("ts_utc")) or 0.0
    else:
        for r in jl(p) or []:
            t = max(t, CE.parse_t(r.get("t_recv") or r.get("t_end")) or 0.0)
    print(int(t) + 1 if t else int(time.time()))
    return 0


def cmd_weights_in_hb(a) -> int:
    res = Path(a.results)
    w = res / "train" / "weights"
    card = rjson(res / "train" / "model-card.json") or {}
    files = {f["name"]: f["sha256"] for f in card.get("files", [])}
    want = {}
    for n in ("best.pt", "baseline.pt"):
        p = w / n
        if not p.exists():
            say(f"ไม่มี {p}")
            return 1
        sha = CE.sha256_file(p)
        if files.get(n) != sha:
            say(f"{n}: sha256 ใน model-card.json ({str(files.get(n))[:12]}) ≠ ไฟล์ ({sha[:12]})")
            return 1
        want[n] = sha
    deadline = time.time() + a.wait
    while True:
        beats = CE.read_heartbeat(Path(a.hb))
        found = {n: next((b for b in beats if s in b.hashes), None) for n, s in want.items()}
        if all(found.values()):
            for n, b in found.items():
                say(f"{n} sha256 {want[n][:16]}… อยู่ใน heartbeat บรรทัด {b.line_no} ({CE.iso(b.t)} · phase {b.phase})")
            return 0
        if time.time() >= deadline:
            say(f"ยังไม่พบใน heartbeat: {[n for n, b in found.items() if not b]}")
            return 1
        time.sleep(5)


# ---------------------------------------------------------------- pack

def _ffmpeg(frames_glob_or_pattern: list[str], out: Path, crf: int, width: int) -> None:
    tmp = out.with_name(f".{out.stem}.tmp.mp4")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "1", *frames_glob_or_pattern,
           "-vf", f"scale={width}:-2", "-c:v", "libx264", "-crf", str(crf), "-preset", "slow", "-pix_fmt", "yuv420p",
           "-f", "mp4", str(tmp)]
    subprocess.run(cmd, check=True)
    os.replace(tmp, out)


def cmd_timelapse(a) -> int:
    live = Path(a.live)
    tdir = live / "timelapse"
    fdir = tdir / "frames"
    rc = 0
    for ph in ("train", "eval"):
        fs = sorted(fdir.glob(f"{ph}_[0-9][0-9][0-9][0-9].jpg")) if fdir.exists() else []
        out = tdir / f"{ph}.mp4"
        if not fs:
            say(f"WARN: ไม่มีภาพ {ph}_*.jpg ใน {fdir} · ไม่มี {ph}.mp4 (M2c) · ตรวจ capture.py บนเครื่องเรา")
            continue
        if out.exists() and out.stat().st_mtime >= max(f.stat().st_mtime for f in fs):
            say(f"{ph}.mp4 ใหม่กว่าภาพทุกภาพแล้ว → ข้าม ({out.stat().st_size / 1e6:.2f} MB)")
            continue
        nums = [int(f.stem.split("_")[1]) for f in fs]
        if nums == list(range(1, len(fs) + 1)):
            src = ["-i", str(fdir / f"{ph}_%04d.jpg")]  # คำสั่งตาม README ขั้นที่ 4 ข้อ 5
        else:
            say(f"WARN: เลขภาพ {ph} ไม่ต่อเนื่อง → ใช้ -pattern_type glob")
            src = ["-pattern_type", "glob", "-i", str(fdir / f"{ph}_*.jpg")]
        if len(fs) > 180:
            say(f"WARN: {ph} มี {len(fs)} ภาพ > 180 (วิดีโอยาวเกิน 3 นาที)")
        try:
            for crf, width in ((28, 1280), (32, 1280), (32, 960)):
                _ffmpeg(src, out, crf, width)
                if out.stat().st_size <= 10 * 1024 * 1024:
                    break
                say(f"{ph}.mp4 {out.stat().st_size / 1e6:.1f} MB > 10 MB → ลองใหม่ crf/ความกว้างอื่น")
            say(f"{ph}.mp4: {len(fs)} ภาพ · {out.stat().st_size / 1e6:.2f} MB · crf {crf} · กว้าง {width}")
        except (subprocess.CalledProcessError, OSError) as e:
            say(f"ffmpeg ล้ม ({ph}): {e}")
            rc = 1
    return rc


REQUIRED = {
    "train": ["DATA-CARD.md", "split.json", "data.yaml", "train-config.json", "train-log.csv", "val-log.csv",
              "curves.png", "model-card.json", "val_predictions.jsonl", "weights/best.pt", "weights/baseline.pt"],
    "quality": ["manifest.csv", "baseline_predictions.jsonl", "predictions.jsonl"],
    "serving": ["loadgen_raw.jsonl", "nginx_access.log", "nginx_error.log", "nginx.conf", "nginx_c1.conf",
                "nginx_c2.conf", "failover_timeline.json", "summary.json"],
}


def cmd_results_complete(a) -> int:
    res = Path(a.results)
    miss = [f"{d}/{n}" for d, ns in REQUIRED.items() for n in ns if not (res / d / n).exists()]
    for m in miss:
        say(f"ขาด results/{m}")
    key = os.environ.get("AI_API_KEY", "")
    leak = []
    if len(key) >= 8:
        for p in res.rglob("*"):
            if p.is_file() and p.suffix not in (".pt", ".png", ".jpg") and p.stat().st_size < 200 * 1024 * 1024:
                try:
                    if key.encode() in p.read_bytes():
                        leak.append(str(p))
                except OSError:
                    pass
    for p in leak:
        say(f"พบ AI_API_KEY ใน {p} (ห้าม commit)")
    big = [f"{p} {p.stat().st_size / 1e6:.0f} MB" for p in (res / "serving").glob("*") if p.is_file() and p.stat().st_size > 50e6]
    for b in big:
        say(f"WARN: {b} > 50 MB → บีบอัด .gz บนเครื่องเราก่อน commit (sha256 ใน heartbeat เป็นของไฟล์ก่อนบีบอัด)")
    if not miss and not leak:
        say(f"ไฟล์ผลครบ {sum(len(v) for v in REQUIRED.values())} ไฟล์ · ไม่พบ API key ในไฟล์ผล")
    return 0 if not miss and not leak else 1


def cmd_status(a) -> int:
    global VERBOSE
    VERBOSE = True
    res = Path(a.results)
    ns = argparse.Namespace
    st = {
        "install": cmd_install_ok(ns()) == 0,
        "data": cmd_data_done(ns(out=str(res / "train"), work=a.work)) == 0,
        "train": cmd_train_done(ns(out=str(res / "train"))) == 0,
        "eval": Path(a.manifest).exists() and cmd_eval_done(ns(results=str(res), manifest=a.manifest)) == 0,
        "load": cmd_load_done(ns(serving=str(res / "serving"))) == 0,
        "failover": cmd_failover_done(ns(serving=str(res / "serving"))) == 0,
    }
    say("สถานะ: " + " · ".join(f"{k} {'✓' if v else '·'}" for k, v in st.items()))
    beats = CE.read_heartbeat(Path(a.hb))
    if beats:
        b = beats[-1]
        say(f"heartbeat ล่าสุด บรรทัด {b.line_no} @ {CE.iso(b.t)} ({time.time() - b.t:.0f} s ก่อน) · phase {b.phase}")
        po = CE.parse_t(b.raw.get("last_push_ok_utc"))
        say(f"push ล่าสุด: {b.raw.get('last_push')} · สำเร็จล่าสุด {CE.iso(po)}"
            + (f" ({time.time() - po:.0f} s ก่อน)" if po else ""))
    return 0


def main() -> int:
    global VERBOSE
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *args):
        p = sub.add_parser(name)
        p.add_argument("--verbose", action="store_true")
        for x in args:
            if isinstance(x, tuple):
                p.add_argument(x[0], **x[1])
            else:
                p.add_argument(x, required=True)
        p.set_defaults(fn=fn)

    add("install-ok", cmd_install_ok)
    add("fetch-models", cmd_fetch_models, "--dir")
    add("data-done", cmd_data_done, "--out", "--work")
    add("train-done", cmd_train_done, "--out")
    add("val-done", cmd_val_done, "--out")
    add("pred-done", cmd_pred_done, "--file", "--manifest")
    add("eval-done", cmd_eval_done, "--results", "--manifest")
    add("eval-report", cmd_eval_report, "--results")
    add("load-done", cmd_load_done, "--serving")
    add("failover-done", cmd_failover_done, "--serving")
    add("failover-pass", cmd_failover_pass, "--serving")
    add("cluster-conf", cmd_cluster_conf, "--train-config", ("--model", {"default": None}))
    add("c1-pack", cmd_c1_pack, "--hidden", "--dest")
    add("hb-wait", cmd_hb_wait, "--hb", "--phase", ("--after", {"type": float, "required": True}),
        ("--timeout", {"type": float, "default": 90}))
    add("push-wait", cmd_push_wait, "--hb", ("--after", {"type": float, "required": True}),
        ("--timeout", {"type": float, "default": 120}))
    add("last-ts", cmd_last_ts, "--file")
    add("weights-in-hb", cmd_weights_in_hb, "--results", "--hb", ("--wait", {"type": float, "default": 240}))
    add("timelapse", cmd_timelapse, "--live")
    add("results-complete", cmd_results_complete, "--results")
    add("status", cmd_status, "--results", "--work", "--manifest", "--hb")
    a = ap.parse_args()
    VERBOSE = a.verbose
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
