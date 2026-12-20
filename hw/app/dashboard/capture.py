#!/usr/bin/env python3
"""Live Training Dashboard · จับภาพ timelapse ทุก 20 วินาที (ขั้นที่ 4 ของระบบหลักฐาน · รันบนเครื่องเรา)

ทุกรอบ (ตั้งเวลาแบบคงที่ t0 + k × 20 s ไม่สะสมความคลาด):
  1. โหลดข้อมูลล่าสุดของหน้า dashboard (window.__dashRefresh) แล้วอ่าน phase จากเครื่องที่เช่า
  2. ถ้า phase อยู่ใน --phases (train, eval): ฉีดเบลอ แล้วจับหน้า dashboard 1280 × 720 เป็น JPEG quality 70
     ชื่อ <phase>_0001.jpg, <phase>_0002.jpg, … (เลขต่อจากไฟล์ที่มีอยู่) แล้วคัดลอกขึ้นเครื่องที่เช่าทันที
     ด้วย scp ไปที่ ~/evidence/evidence/live/timelapse/frames/ (thread แยก · ลองซ้ำ · ต้องถึงภายใน 60 วินาที)
  3. เปิดหน้า https://cloud.vast.ai/instances/ ใหม่ด้วย storage state ของตัวเอง **ฉีด CSS/JS เบลออีเมล ยอดเงิน
     และ API key ก่อนจับ** แล้วเขียน state/vast.jpg ให้ช่อง 1 ของ dashboard ใช้ในรอบถัดไป
     (ค่าเช่าต่อชั่วโมงแบบ "$0.452/hr" ไม่เบลอ เพราะช่อง 1 ต้องแสดง)

storage state ของ Vast.ai อยู่นอก repository · ห้าม commit · ห้ามคัดลอกขึ้นเครื่องที่เช่า

ติดตั้ง:  pip install -r app/dashboard/requirements.txt && python3 -m playwright install chromium
ใช้:
  python3 app/dashboard/capture.py --storage-state ~/secrets/vast-state.json \\
      --remote root@<host> --ssh-port <port> [--ssh-key ~/.ssh/id_ed25519]
  python3 app/dashboard/capture.py --no-vast --once --phases any      # ทดสอบจับ 1 ภาพ
"""
from __future__ import annotations

import argparse
import json
import queue
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_FRAME_BYTES = 150 * 1024

# เบลออีเมล ยอดเงิน (ยกเว้นราคาต่อชั่วโมง) และ key/token · ทำงานกับทุกหน้า (Vast.ai และ dashboard)
BLUR_CSS = """
.__hwblur { filter: blur(7px) !important; }
input[type=password], [class*="email" i], [class*="balance" i], [class*="credit" i], [class*="billing-amount" i],
[class*="apikey" i], [class*="api-key" i], [class*="api_key" i], [data-testid*="balance" i], [data-testid*="email" i],
[data-testid*="api-key" i] { filter: blur(7px) !important; }
"""

BLUR_JS = r"""
() => {
  const EMAIL = /[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i;
  const MONEY = /(?:\$|USD\s?)\s?-?\d[\d,]*(?:\.\d+)?/gi;
  const PER_HOUR = /^\s*(?:\/|per\s+)\s*(?:h|hr|hour)\b/i;
  const KEY = /(?:\b[A-Fa-f0-9]{32,}\b|\b(?:github_pat|ghp|sk|pk|key|token)[-_][A-Za-z0-9_\-]{8,}|\b[A-Za-z0-9+/_\-]{40,}={0,2})/;
  const BALANCE_WORD = /balance|credit|ยอดเงิน|คงเหลือ/i;
  const blur = (el) => { if (el && !el.closest('[data-noblur]')) { el.classList.add('__hwblur'); n++; } };
  const moneyNotHourly = (s) => {
    for (const m of s.matchAll(MONEY)) {
      if (!PER_HOUR.test(s.slice(m.index + m[0].length))) return true;
    }
    return false;
  };
  let n = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const hits = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode, s = t.nodeValue || '';
    if (!s.trim()) continue;
    const el = t.parentElement;
    if (!el || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) continue;
    if (EMAIL.test(s) || KEY.test(s) || moneyNotHourly(s)) hits.add(el);
    else if (BALANCE_WORD.test(s)) {
      // ป้าย "Balance" -> เบลอกล่องเล็กที่ครอบป้ายกับตัวเลข
      const box = el.parentElement;
      if (box && (box.innerText || '').length < 80 && /\d/.test(box.innerText || '')) hits.add(box);
    }
  }
  hits.forEach(blur);
  for (const inp of document.querySelectorAll('input, textarea')) {
    const v = inp.value || '';
    if (inp.type === 'password' || EMAIL.test(v) || KEY.test(v) || moneyNotHourly(v)) blur(inp);
  }
  return n;
}
"""


def log(msg: str) -> None:
    print(f"[capture {time.strftime('%H:%M:%S', time.gmtime())}Z] {msg}", file=sys.stderr, flush=True)


def utc_iso(t: float | None = None) -> str:
    t = time.time() if t is None else t
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + f".{int(t * 1000) % 1000:03d}Z"


def apply_blur(page) -> int:
    page.evaluate("""(css) => { if (!document.getElementById('__hwblur_css')) {
        const st = document.createElement('style'); st.id = '__hwblur_css'; st.textContent = css;
        document.head.appendChild(st); } }""", BLUR_CSS)
    n = page.evaluate(BLUR_JS)
    page.wait_for_timeout(150)  # ให้ filter มีผลก่อนจับ
    return int(n or 0)


def next_index(frames: Path, phase: str) -> int:
    mx = 0
    for p in frames.glob(f"{phase}_*.jpg"):
        m = re.fullmatch(rf"{re.escape(phase)}_(\d+)\.jpg", p.name)
        if m:
            mx = max(mx, int(m.group(1)))
    return mx + 1


class Uploader(threading.Thread):
    """คัดลอกภาพขึ้นเครื่องที่เช่าด้วย scp ทันทีที่จับ (ลองใหม่ได้จนถึง 45 วินาทีหลังจับ)"""

    def __init__(self, a):
        super().__init__(daemon=True)
        self.a = a
        self.q: queue.Queue = queue.Queue()
        self.ok = self.fail = 0

    def ssh_opts(self, scp: bool) -> list[str]:
        o = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "StrictHostKeyChecking=accept-new"]
        if self.a.ssh_port:
            o += ["-P" if scp else "-p", str(self.a.ssh_port)]
        if self.a.ssh_key:
            o += ["-i", str(Path(self.a.ssh_key).expanduser())]
        return o

    def mkdir_remote(self) -> None:
        cmd = ["ssh", *self.ssh_opts(False), self.a.remote, f"mkdir -p {self.a.remote_dir}"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            log(f"WARN: ssh mkdir ล้ม: {r.stderr.strip()[:200]}")

    def run(self) -> None:
        while True:
            path, t_cap = self.q.get()
            done = False
            while not done and time.time() - t_cap < 45:
                cmd = ["scp", "-q", *self.ssh_opts(True), str(path), f"{self.a.remote}:{self.a.remote_dir}/"]
                try:
                    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                    done = r.returncode == 0
                    if not done:
                        log(f"scp ล้ม ({path.name}): {r.stderr.strip()[:160]} · ลองใหม่")
                except subprocess.TimeoutExpired:
                    log(f"scp timeout ({path.name}) · ลองใหม่")
                if not done:
                    time.sleep(2)
            if done:
                self.ok += 1
                lag = time.time() - t_cap
                if lag > 30:
                    log(f"WARN: {path.name} ถึงเครื่องที่เช่าช้า {lag:.0f} s (ต้องไม่เกิน 60 s)")
            else:
                self.fail += 1
                log(f"ERROR: คัดลอก {path.name} ไม่สำเร็จภายใน 45 s (ภาพนี้จะไม่อยู่ในโซ่)")


def capture_vast(vpage, a, state_dir: Path) -> None:
    t = time.time()
    try:
        vpage.goto(a.vast_url, wait_until="domcontentloaded", timeout=25000)
        try:
            vpage.wait_for_load_state("networkidle", timeout=8000)
        except Exception:  # noqa: BLE001  หน้า SPA ที่ไม่ idle
            pass
        vpage.wait_for_timeout(a.vast_settle_ms)
        n = apply_blur(vpage)
        tmp = state_dir / "vast.tmp.jpg"
        kw = {"path": str(tmp), "type": "jpeg", "quality": 80}
        if a.vast_clip:
            x, y, w, h = (int(v) for v in a.vast_clip.split(","))
            kw["clip"] = {"x": x, "y": y, "width": w, "height": h}
        vpage.screenshot(**kw)
        tmp.replace(state_dir / "vast.jpg")
        meta = {"ts": utc_iso(t), "url": a.vast_url, "blurred": n}
        (state_dir / "vast.json.tmp").write_text(json.dumps(meta), encoding="utf-8")
        (state_dir / "vast.json.tmp").replace(state_dir / "vast.json")
        if n == 0 and not a.allow_no_blur:
            log("WARN: หน้า Vast.ai ไม่มีจุดที่ถูกเบลอเลย · ตรวจภาพ state/vast.jpg ด้วยตาว่าไม่มีอีเมล/ยอดเงิน/key")
    except Exception as e:  # noqa: BLE001  ใช้ภาพเดิมต่อ
        log(f"WARN: จับหน้า Vast.ai ไม่สำเร็จ: {type(e).__name__}: {str(e)[:160]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dash-url", default="http://127.0.0.1:8770/")
    ap.add_argument("--vast-url", default="https://cloud.vast.ai/instances/")
    ap.add_argument("--storage-state", default=None, help="storage state ของ Playwright ที่ล็อกอิน Vast.ai แล้ว (นอก repo)")
    ap.add_argument("--no-vast", action="store_true", help="ไม่จับหน้า Vast.ai (ทดสอบ)")
    ap.add_argument("--vast-clip", default=None, help="x,y,w,h ส่วนของหน้า Vast.ai ที่จะแสดงในช่อง 1")
    ap.add_argument("--vast-settle-ms", type=int, default=2500)
    ap.add_argument("--allow-no-blur", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--state-dir", type=Path, default=HERE / "state")
    ap.add_argument("--frames-dir", type=Path, default=HERE / "frames")
    ap.add_argument("--interval", type=float, default=20.0)
    ap.add_argument("--phases", default="train,eval", help="จับเฉพาะ phase เหล่านี้ (any = ทุก phase)")
    ap.add_argument("--quality", type=int, default=70)
    ap.add_argument("--remote", default=None, help="root@<host> ของเครื่องที่เช่า (ไม่ใส่ = ไม่คัดลอก)")
    ap.add_argument("--ssh-port", type=int, default=None)
    ap.add_argument("--ssh-key", default=None)
    ap.add_argument("--remote-dir", default="~/evidence/evidence/live/timelapse/frames")
    ap.add_argument("--once", action="store_true", help="จับ 1 รอบแล้วจบ")
    ap.add_argument("--max-frames", type=int, default=0)
    a = ap.parse_args()
    if not a.no_vast and not a.storage_state and a.vast_url.startswith("https://cloud.vast.ai"):
        ap.error("ต้องมี --storage-state (หรือ --no-vast)")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("ต้องติดตั้ง playwright: pip install -r app/dashboard/requirements.txt && python3 -m playwright install chromium")

    a.state_dir.mkdir(parents=True, exist_ok=True)
    a.frames_dir.mkdir(parents=True, exist_ok=True)
    phases = None if a.phases == "any" else set(p.strip() for p in a.phases.split(",") if p.strip())
    up = None
    if a.remote:
        up = Uploader(a)
        up.mkdir_remote()
        up.start()

    shots = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        dctx = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        dpage = dctx.new_page()
        dpage.goto(a.dash_url, wait_until="load")
        vpage = None
        if not a.no_vast:
            vctx = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1,
                                       storage_state=str(Path(a.storage_state).expanduser()) if a.storage_state else None)
            vpage = vctx.new_page()
            capture_vast(vpage, a, a.state_dir)
        t0 = time.time()
        k = 0
        log(f"เริ่ม · ทุก {a.interval:.0f} s · phase {sorted(phases) if phases else 'any'} · frames -> {a.frames_dir}")
        while True:
            try:
                phase = dpage.evaluate("window.__dashRefresh ? window.__dashRefresh() : null")
            except Exception as e:  # noqa: BLE001
                log(f"WARN: dashboard ไม่ตอบ ({type(e).__name__}) · โหลดหน้าใหม่")
                dpage.goto(a.dash_url, wait_until="load")
                phase = dpage.evaluate("window.__dashRefresh()")
            if phases is None or phase in phases:
                name = phase if phase in ("train", "eval") else (phase or "frame")
                idx = next_index(a.frames_dir, name)
                path = a.frames_dir / f"{name}_{idx:04d}.jpg"
                apply_blur(dpage)
                t_cap = time.time()
                dpage.screenshot(path=str(path), type="jpeg", quality=a.quality,
                                 clip={"x": 0, "y": 0, "width": 1280, "height": 720})
                size = path.stat().st_size
                shots += 1
                log(f"{path.name} · {size / 1024:.0f} KB · phase {phase}" + (" · WARN เกิน 150 KB" if size > MAX_FRAME_BYTES else ""))
                if up:
                    up.q.put((path, t_cap))
            if vpage is not None:
                capture_vast(vpage, a, a.state_dir)  # สำหรับรอบถัดไป
            if a.once or (a.max_frames and shots >= a.max_frames):
                break
            k += 1
            nxt = t0 + k * a.interval
            while nxt < time.time():  # ช้ากว่ากำหนด -> ข้ามไปช่องเวลาถัดไป (ไม่จับถี่เกิน)
                k += 1
                nxt = t0 + k * a.interval
            time.sleep(max(0.0, nxt - time.time()))
        browser.close()
    if up:
        deadline = time.time() + 60
        while not up.q.empty() and time.time() < deadline:
            time.sleep(0.5)
        time.sleep(1)
        log(f"คัดลอกสำเร็จ {up.ok} · ล้ม {up.fail}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
