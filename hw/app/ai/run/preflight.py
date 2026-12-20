#!/usr/bin/env python3
"""ตรวจเครื่องที่เช่าก่อนเริ่มช่วง train (เรียกจาก session.sh preflight) · exit 0 = ไม่มี FAIL

  1 torch.cuda.is_available() และเห็น 2 GPU รุ่นเดียวกัน VRAM ≥ 24 GB   (FAKE_MODEL=1: ข้าม)
  2 /usr/bin/nvidia-smi (พาธเต็มแบบ recorder) อ่านได้ 2 GPU
  3 ดิสก์ว่างของ $HOME ≥ --min-free-gb
  4 nginx (≥ 1.18) · ffmpeg · git · curl · timeout · flock
  5 recorder.py ทำงาน (sha256 · --nonce · --watch · --phase-file) · heartbeat ล่าสุดไม่เก่ากว่า 150 s · push ล่าสุดสำเร็จ
  6 NONCE / STUDENT_TAG / evidence/live/TAG / log_format ของ nginx*.conf / app/.env.example ตรงกัน
  7 ทุกไฟล์ใน hidden_eval ตรง manifest.csv (sha256) · 200 รายการ · อยู่นอก results
  8 อื่น ๆ: เวลาเครื่องเป็น UTC (nginx error_log) · python modules · AI_API_KEY · ROBOFLOW_API_KEY · dashboard agent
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
APP = AI.parent
sys.path.insert(0, str(HERE))
import check_evidence as CE  # noqa: E402

RECORDER_SHA256 = "954d3c36115e00a9f0d90f5f1024283e3d6addc6126e3ac0ead50517545d4f3a"  # recorder 1.0-rc1 (README_hw)
FAKE = os.environ.get("FAKE_MODEL") == "1"

rows: list[tuple[str, str, str]] = []


def res(level: str, what: str, msg: str) -> None:
    rows.append((level, what, msg))
    print(f"  [{level:4}] {what}: {msg}", flush=True)


def run(cmd: list[str], timeout: float = 20) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, str(e)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def check_gpu() -> None:
    if FAKE:
        res("SKIP", "torch.cuda", "FAKE_MODEL=1 (ซ้อมโดยไม่มี GPU)")
    else:
        rc, out = run([sys.executable, "-c", "import torch;print(torch.cuda.is_available(), torch.cuda.device_count(), "
                       "torch.__version__, torch.version.cuda)"], 120)
        parts = out.split()
        ok = rc == 0 and parts[:2] == ["True", "2"]
        res("PASS" if ok else "FAIL", "torch.cuda", f"{out[-200:]} (ต้องได้ True 2)")
    smi = Path("/usr/bin/nvidia-smi")
    if not smi.exists():
        res("FAIL", "nvidia-smi", "ไม่มี /usr/bin/nvidia-smi (recorder เรียกด้วยพาธเต็ม)")
        return
    rc, out = run([str(smi), "--query-gpu=index,uuid,name,memory.total", "--format=csv,noheader,nounits"])
    gpus = [[x.strip() for x in l.split(",")] for l in out.splitlines() if l.count(",") >= 3]
    names = {g[2] for g in gpus}
    mem_ok = all(float(g[3]) >= 23000 for g in gpus) if gpus else False
    ok = rc == 0 and len(gpus) == 2 and len(names) == 1 and mem_ok
    res("PASS" if ok else "FAIL", "/usr/bin/nvidia-smi",
        f"{len(gpus)} GPU {sorted(names)} · VRAM {[g[3] for g in gpus]} MiB · uuid {[g[1][:12] for g in gpus]}"
        + ("" if ok else " (ต้อง 2 ใบรุ่นเดียวกัน ≥ 24 GB)") + (" · stub ของการซ้อม" if FAKE else ""))
    rc, out = run([str(smi), "--query-compute-apps=pid,used_memory", "--format=csv,noheader"])
    if out.strip() and not FAKE:
        res("WARN", "GPU ว่าง", f"มี process ใช้ GPU อยู่: {out[:200]}")


def check_disk(min_gb: float) -> None:
    free = shutil.disk_usage(Path.home()).free / 2**30
    res("PASS" if free >= min_gb else "FAIL", "ดิสก์ว่าง", f"{free:.1f} GB ที่ {Path.home()} (ต้อง ≥ {min_gb:g})")


def check_bins() -> None:
    for b in ("nginx", "ffmpeg", "git", "curl", "timeout", "flock"):
        p = shutil.which(b)
        if not p:
            res("FAIL", b, "ไม่พบ (รัน session.sh install)")
            continue
        if b == "nginx":
            _, out = run([p, "-v"])
            m = re.search(r"nginx/(\d+)\.(\d+)", out)
            ok = bool(m) and (int(m.group(1)), int(m.group(2))) >= (1, 18)
            res("PASS" if ok else "FAIL", "nginx", f"{out} (ต้อง ≥ 1.18)")
        elif b == "ffmpeg":
            _, out = run([p, "-hide_banner", "-encoders"])
            res("PASS" if "libx264" in out else "FAIL", "ffmpeg", f"{p} · libx264 {'มี' if 'libx264' in out else 'ไม่มี'}")
        else:
            res("PASS", b, p)


def recorder_procs() -> list[tuple[int, list[str]]]:
    out = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            argv = (d / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        argv = [x.decode(errors="replace") for x in argv if x]
        if any(Path(x).name == "recorder.py" for x in argv[:3]):
            out.append((int(d.name), argv))
    return out


def argval(argv: list[str], key: str) -> str | None:
    for i, x in enumerate(argv):
        if x == key and i + 1 < len(argv):
            return argv[i + 1]
        if x.startswith(key + "="):
            return x.split("=", 1)[1]
    return None


def check_recorder(nonce: str, hw_root: Path, phase_file: Path, evidence: Path) -> None:
    procs = recorder_procs()
    if not procs:
        res("FAIL", "recorder", "ไม่มี process recorder.py (ต้องเปิดก่อนเริ่มงานแรกบนเครื่อง)")
    for pid, argv in procs[:1]:
        script = next(x for x in argv if Path(x).name == "recorder.py")
        cwd = Path(os.readlink(f"/proc/{pid}/cwd"))
        sp = (cwd / script) if not os.path.isabs(script) else Path(script)
        got = sha256(sp) if sp.exists() else None
        if got == RECORDER_SHA256:
            res("PASS", "recorder sha256", f"{got[:16]}… = ของผู้สอน (1.0-rc1)")
        else:
            res("FAIL", "recorder sha256", f"{got} ≠ {RECORDER_SHA256[:16]}… (ห้ามแก้ recorder.py)")
        checks = {"--nonce": nonce, "--watch": str(hw_root / "results"), "--phase-file": str(phase_file),
                  "--repo": str(evidence)}
        for k, v in checks.items():
            got = argval(argv, k)
            gp = str(Path(got).expanduser().resolve()) if got and k != "--nonce" else got
            vp = str(Path(v).resolve()) if k != "--nonce" else v
            res("PASS" if gp == vp else "FAIL", f"recorder {k}", f"{got if k != '--nonce' else (got or '')[:6] + '…'} "
                f"{'=' if gp == vp else '≠'} {v if k != '--nonce' else v[:6] + '…'}")
        res("INFO", "recorder pid", f"{pid} · {' '.join(a if not a.startswith('github_pat') else '***' for a in argv)[:160]}")
    live = evidence / "evidence" / "live"
    beats = CE.read_heartbeat(live / "heartbeat.jsonl")
    if not beats:
        res("FAIL", "heartbeat", f"ไม่มี {live / 'heartbeat.jsonl'}")
    else:
        b = beats[-1]
        age = time.time() - b.t
        res("PASS" if age <= 150 else "FAIL", "heartbeat ล่าสุด", f"บรรทัด {b.line_no} · {age:.0f} s ก่อน · phase {b.phase} · "
            f"{len(b.gpus)} GPU (ต้อง ≤ 150 s)")
        hb_n = {x.raw.get("nonce") for x in beats if x.raw.get("nonce")}
        if hb_n:
            res("PASS" if hb_n == {nonce} else "FAIL", "heartbeat nonce", "ตรง NONCE" if hb_n == {nonce} else f"{len(hb_n)} ค่าไม่ตรง")
        tag = os.environ.get("STUDENT_TAG", "")
        hb_t = {x.raw.get("tag") for x in beats}
        if tag:
            res("PASS" if hb_t == {tag} else "FAIL", "heartbeat tag", f"{sorted(map(str, hb_t))} " + ("= STUDENT_TAG" if hb_t == {tag}
                else f"≠ {tag} (recorder --examinee ต้องเป็น 6a)"))
        st = [x.raw["static"] for x in beats if isinstance(x.raw.get("static"), dict)]
        if st:
            rs = st[-1].get("recorder_sha256")
            res("PASS" if rs == RECORDER_SHA256 else ("WARN" if FAKE else "FAIL"), "heartbeat recorder_sha256",
                f"{str(rs)[:16]}… " + ("= ของผู้สอน" if rs == RECORDER_SHA256 else "≠ ของผู้สอน (K1)"))
            sp = st[-1].get("nvidia_smi_path")
            res("PASS" if sp == "/usr/bin/nvidia-smi" else "WARN", "heartbeat nvidia_smi_path", str(sp))
        inst = b.raw.get("instance_id")
        res("PASS" if inst else "WARN", "heartbeat instance_id",
            f"{inst} ({next((x.raw.get('instance_id_source') for x in reversed(beats) if x.raw.get('instance_id_source')), '?')})"
            if inst else "ว่าง · recorder หา CONTAINER_ID ไม่เจอ (เปิด recorder ใหม่พร้อม --instance-id <id ของ Vast.ai>)")
        lp, lpt = b.raw.get("last_push"), CE.parse_t(b.raw.get("last_push_ok_utc"))
        if lp is not None:
            age = time.time() - lpt if lpt else None
            ok = lp == "ok" and age is not None and age <= float(os.environ.get("PUSH_MAX_AGE_S", "900"))
            lv = "PASS" if ok else ("WARN" if lp == "none" else "FAIL")  # none = บรรทัดก่อน push แรกเสร็จ (ผลขึ้นบรรทัดถัดไป ≤ 60 s)
            res(lv, "heartbeat last_push",
                f"{lp} · สำเร็จล่าสุด {CE.iso(lpt)}" + (f" ({age / 60:.1f} นาทีก่อน)" if age is not None else "")
                + ("" if ok else " (บรรทัดนี้เขียนก่อน push แรกเสร็จ · ผลขึ้นบรรทัดถัดไป ≤ 60 s · ดูข้อ push ล่าสุดด้านล่าง)" if lp == "none"
                   else " (recorder push ทุก 10 นาที · ล้มลองใหม่ทุก 60 s · ตรวจ token / ~/recorder.log)"))
    # push: HEAD ของ remote เทียบ commit ในเครื่อง
    rc, _ = run(["git", "-C", str(evidence), "fetch", "-q", "origin", "evidence-live"], 60)
    if rc != 0:
        res("FAIL", "push", "git fetch origin evidence-live ไม่ได้ (token / เครือข่าย)")
        return
    _, local = run(["git", "-C", str(evidence), "rev-parse", "HEAD"])
    _, remote = run(["git", "-C", str(evidence), "rev-parse", "FETCH_HEAD"])
    _, rts = run(["git", "-C", str(evidence), "log", "-1", "--format=%ct", "FETCH_HEAD"])
    _, lts = run(["git", "-C", str(evidence), "log", "-1", "--format=%ct", "HEAD"])
    r_age = time.time() - int(rts or 0)
    push_age_limit = float(os.environ.get("PUSH_MAX_AGE_S", "900"))
    if local == remote:
        ok = r_age <= push_age_limit
        res("PASS" if ok else "FAIL", "push ล่าสุด", f"remote = local {remote[:10]} · commit {r_age / 60:.1f} นาทีก่อน (ต้อง ≤ {push_age_limit / 60:.0f})")
    else:
        rc, _ = run(["git", "-C", str(evidence), "merge-base", "--is-ancestor", remote, local])
        l_age = time.time() - int(lts or 0)
        ok = rc == 0 and r_age <= push_age_limit
        res("PASS" if ok else "FAIL", "push ล่าสุด", f"local นำ remote ({remote[:10]} → {local[:10]}) · push สำเร็จล่าสุด {r_age / 60:.1f} นาทีก่อน · "
            f"commit ที่ยังไม่ push {l_age / 60:.1f} นาทีก่อน" + ("" if ok else " (ตรวจ ~/recorder.log)"))
    rl = Path(os.environ.get("RECORDER_LOG", str(Path.home() / "recorder.log")))
    if rl.exists():
        tail = rl.read_text(errors="replace").splitlines()[-3:]
        res("INFO", "recorder.log", " | ".join(t[:100] for t in tail))


def check_ids(nonce: str, tag: str, evidence: Path) -> None:
    ok = bool(re.fullmatch(r"[a-z0-9]{12}", nonce or ""))
    res("PASS" if ok else "FAIL", "NONCE", f"{(nonce or '')[:6]}… ยาว {len(nonce or '')}")
    ok = re.fullmatch(r"hw-\d+[ab]-[a-z0-9]{6}", tag or "") is not None and tag.endswith("-" + (nonce or "")[:6])
    res("PASS" if ok else "FAIL", "STUDENT_TAG", f"{tag} {'ลงท้ายด้วย' if ok else 'ไม่ตรงกับ'} nonce6")
    seed = int(hashlib.sha256((nonce or "").encode()).hexdigest()[:8], 16)
    res("INFO", "SEED", f"{seed}")
    t = evidence / "evidence" / "live" / "TAG"
    v = t.read_text().strip() if t.exists() else None
    res("PASS" if v == tag else "FAIL", "evidence/live/TAG", f"{v}")
    for f in ("nginx.conf", "nginx_c1.conf", "nginx_c2.conf"):
        m = re.search(r"log_format\s+hw\s+'([^']*)'", (AI / "serve" / f).read_text(encoding="utf-8"))
        last = m.group(1).split("|")[-1] if m else None
        res("PASS" if last == tag else "FAIL", f"ai/serve/{f} log_format", f"ช่องสุดท้าย {last}")
    envx = APP / ".env.example"
    if envx.exists():
        m = re.search(r"^STUDENT_TAG=(\S+)", envx.read_text(encoding="utf-8"), re.M)
        res("PASS" if m and m.group(1) == tag else "FAIL", "app/.env.example", f"STUDENT_TAG={m.group(1) if m else None}")
    for k in ("ai/train/common.py", "ai/loadgen/hwlib.py", "ai/loadgen/summarize.py"):
        m = re.search(r'TAG_DEFAULT\s*=\s*"([^"]+)"', (APP / k).read_text(encoding="utf-8"))
        if m and m.group(1) != tag:
            res("WARN", k, f"TAG_DEFAULT {m.group(1)} ≠ {tag} (ใช้ STUDENT_TAG จาก env แทน)")


def check_hidden(hidden: Path, hw_root: Path) -> None:
    man = hidden / "manifest.csv"
    if not man.exists():
        res("FAIL", "hidden_eval", f"ไม่มี {man}")
        return
    try:
        hidden.resolve().relative_to((hw_root / "results").resolve())
        res("FAIL", "hidden_eval", "อยู่ใต้ results/ (ห้าม commit ภาพชุดลับ)")
    except ValueError:
        res("PASS", "hidden_eval ที่อยู่", f"{hidden} (นอก results)")
    with open(man, newline="", encoding="utf-8-sig") as f:
        rows = [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]
    bad, missing = [], []
    for r in rows:
        hits = [p for ext in (".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG") if (p := hidden / f"{r['id']}{ext}").exists()]
        if not hits:
            missing.append(r["id"])
        elif sha256(hits[0]) != r.get("sha256", "").lower():
            bad.append(r["id"])
    n = len(rows)
    want = None if FAKE else 200
    extra = [p.name for p in hidden.iterdir() if p.is_file() and p.name != "manifest.csv"
             and p.stem not in {r["id"] for r in rows}]
    ok = not bad and not missing and (want is None or n == want) and len({r["id"] for r in rows}) == n
    res("PASS" if ok else "FAIL", "hidden_eval sha256",
        f"{n} รายการ{' (ซ้อม)' if want is None else ' (ต้อง 200)'} · sha256 ไม่ตรง {len(bad)} {bad[:3]} · ไม่มีไฟล์ {len(missing)} {missing[:3]}")
    if extra:
        res("WARN", "hidden_eval", f"มีไฟล์ที่ไม่อยู่ใน manifest {len(extra)}: {extra[:3]}")


def check_misc(hw_root: Path, work: Path) -> None:
    rc, out = run(["date", "+%Z %z"])
    res("PASS" if out.endswith("+0000") else "FAIL", "เวลาเครื่อง", f"{out} (nginx error_log ใช้เวลาท้องถิ่น · ต้อง UTC สำหรับ K11)")
    import importlib.util
    need = ["fastapi", "uvicorn"] + ([] if FAKE else ["ultralytics", "cv2", "torch"])
    miss = [m for m in need if importlib.util.find_spec(m) is None]
    res("PASS" if not miss else "FAIL", "python modules", f"ขาด {miss}" if miss else ", ".join(need))
    if not FAKE:
        y = work / "yolo11s.pt"
        res("PASS" if y.exists() else "FAIL", "yolo11s.pt", f"{y} {'มีแล้ว' if y.exists() else 'ยังไม่โหลด (session.sh install)'}")
    key = os.environ.get("AI_API_KEY", "")
    kf = Path(os.environ.get("KEY_FILE", "/etc/nginx/api_key.conf"))
    if key:
        ok = re.fullmatch(r"[A-Za-z0-9._~+/=-]{16,}", key) is not None
        res("PASS" if ok else "FAIL", "AI_API_KEY", f"ตั้งแล้ว ยาว {len(key)}" + ("" if ok else " (ต้อง ≥ 16 ตัว A-Z a-z 0-9 . _ ~ + / = -)"))
        if kf.exists():
            m = re.search(r'"Bearer ([^"]+)"', kf.read_text())
            same = bool(m) and m.group(1) == key
            res("PASS" if same else "FAIL", "KEY_FILE", f"{kf} {'ตรงกับ' if same else 'ไม่ตรงกับ'} AI_API_KEY"
                + ("" if same else " (ลบไฟล์แล้วให้ cluster.sh สร้างใหม่)"))
    elif kf.exists():
        res("PASS", "AI_API_KEY", f"ใช้ {kf}")
    else:
        res("FAIL", "AI_API_KEY", "ไม่ได้ตั้ง (ต้องใช้ตั้งแต่ช่วง eval · ค่าเดียวกับ .env ของเว็บบนเครื่องเรา)")
    data_ready = (hw_root / "results" / "train" / "split.json").exists()
    if not FAKE and not data_ready:
        res("PASS" if os.environ.get("ROBOFLOW_API_KEY") else "FAIL", "ROBOFLOW_API_KEY",
            "ตั้งแล้ว" if os.environ.get("ROBOFLOW_API_KEY") else "ไม่ได้ตั้ง (ขั้น data ต้องใช้)")
    try:
        with urllib.request.urlopen("http://127.0.0.1:8765/api/state", timeout=5) as r:
            st = json.loads(r.read())
        res("PASS", "dashboard agent", f"127.0.0.1:8765 · phase {st.get('phase')} · {len(st.get('gpus', {}).get('gpus', []) if isinstance(st.get('gpus'), dict) else st.get('gpus') or [])} GPU")
    except Exception as e:  # noqa: BLE001
        res("WARN", "dashboard agent", f"127.0.0.1:8765 ไม่ตอบ ({e}) · timelapse ต้องใช้")
    for p in (hw_root / "results").rglob("*"):
        if p.is_file() and p.suffix in (".log",) and p.parent.name not in ("serving",):
            res("WARN", "results", f"มีไฟล์ล็อกที่ไม่ใช่ผลใน results: {p}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-free-gb", type=float, default=20)
    a = ap.parse_args()
    hw_root = Path(os.environ.get("HW_ROOT", str(Path.home() / "hw")))
    phase_file = Path(os.environ.get("PHASE_FILE", str(hw_root / "PHASE")))
    evidence = Path(os.environ.get("EVIDENCE_REPO", str(Path.home() / "evidence")))
    hidden = Path(os.environ.get("HIDDEN_EVAL", str(Path.home() / "hidden_eval")))
    work = Path(os.environ.get("CC_WORK", str(Path.home() / "cc-work")))
    nonce = os.environ.get("NONCE", "")
    tag = os.environ.get("STUDENT_TAG", "hw-6a-6ne9uh")
    print(f"preflight · {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} · FAKE_MODEL={int(FAKE)} · HW_ROOT={hw_root}")
    print("1-2 GPU"); check_gpu()
    print("3 ดิสก์"); check_disk(a.min_free_gb)
    print("4 โปรแกรม"); check_bins()
    print("5 recorder"); check_recorder(nonce, hw_root, phase_file, evidence)
    print("6 nonce / tag"); check_ids(nonce, tag, evidence)
    print("7 hidden_eval"); check_hidden(hidden, hw_root)
    print("8 อื่น ๆ"); check_misc(hw_root, work)
    n = {lv: sum(1 for r in rows if r[0] == lv) for lv in ("PASS", "FAIL", "WARN", "SKIP", "INFO")}
    print(f"preflight: PASS {n['PASS']} · FAIL {n['FAIL']} · WARN {n['WARN']} · SKIP {n['SKIP']}")
    for lv, what, msg in rows:
        if lv == "FAIL":
            print(f"  FAIL {what}: {msg}")
    return 1 if n["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
