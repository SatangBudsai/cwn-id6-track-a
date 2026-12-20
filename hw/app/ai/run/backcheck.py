#!/usr/bin/env python3
"""อัด vast_backcheck.mp4 (README ขั้นที่ 7 ลำดับ 4 · ภายใน 60 นาทีหลังลบเครื่อง · รันบนเครื่องเรา)

วิดีโอต่อเนื่อง 1 ไฟล์ 1280 × 720 ≤ 60 วินาที:
  1. หน้า Billing ของ Vast.ai (เลื่อนไปที่แถวที่มีป้ายเครื่อง/instance id ถ้าหาเจอ · ไฮไลต์กรอบ)
  2. หน้า Instances ที่ว่าง
  มุมขวาบนมีนาฬิกา UTC (วินาที) + nonce + ป้ายเครื่องตลอดวิดีโอ
เบลอ: อีเมล · กล่องยอดเงินคงเหลือ (Balance/Credit) · key/token · ช่อง password (ใช้ CSS และ regex ชุดเดียวกับ
dashboard/capture.py) แต่ **ไม่เบลอยอดของรายการ instance** เพราะต้องเห็น (เวลาเริ่ม เวลาจบ ยอด) · ใช้ --blur-all-money
ถ้าต้องการเบลอจำนวนเงินทุกจุด · หน้าแต่ละหน้าถูกปิดด้วยแผ่นทึบจนกว่าจะเบลอเสร็จ จึงไม่มีเฟรมที่ยังไม่เบลอ

ใช้:  python hw/app/ai/run/backcheck.py --storage-state ~/secrets/vast-state.json --nonce $NONCE --tag hw-6a-6ne9uh \
          --instance-id $VAST_ID --out <evidence-live>/evidence/live/vast_backcheck.mp4
ต้องมี: pip install playwright && python -m playwright install chromium · ffmpeg ใน PATH
หลังอัดให้เปิดดูด้วยตา 1 ครั้งก่อน push (หน้า Vast.ai เปลี่ยนได้)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "dashboard"))
from capture import BLUR_CSS, BLUR_JS  # noqa: E402  (ชุดเดียวกับ timelapse)

# แผ่นปิด + นาฬิกา UTC ที่ใส่ตั้งแต่ document start ของทุกหน้า (data-noblur = ไม่ถูกเบลอ)
INIT_JS = r"""
(() => {
  const NONCE = %(nonce)r, TAG = %(tag)r;
  const mk = () => {
    if (!document.body || document.getElementById('__bc_clock')) return;
    const st = document.createElement('style'); st.id = '__hwblur_css'; st.textContent = %(css)r;
    document.head.appendChild(st);
    const cover = document.createElement('div'); cover.id = '__bc_cover'; cover.setAttribute('data-noblur', '1');
    cover.style.cssText = 'position:fixed;inset:0;background:#f4f4f2;z-index:2147483646;display:flex;align-items:center;justify-content:center;font:20px sans-serif;color:#555';
    cover.textContent = 'loading · blurring private fields…';
    document.body.appendChild(cover);
    const c = document.createElement('div'); c.id = '__bc_clock'; c.setAttribute('data-noblur', '1');
    c.style.cssText = 'position:fixed;top:6px;right:6px;z-index:2147483647;background:rgba(0,0,0,.78);color:#fff;font:600 15px monospace;padding:6px 10px;border-radius:6px;pointer-events:none';
    document.body.appendChild(c);
    const tick = () => { c.textContent = new Date().toISOString().slice(0, 19).replace('T', ' ') + ' UTC · nonce ' + NONCE + ' · ' + TAG; };
    tick(); setInterval(tick, 250);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mk); else mk();
})();
"""

# BLUR_JS ของ capture.py เบลอเงินทุกจำนวน (ยกเว้น /hr) · หน้า Billing ต้องเห็นยอดของ instance จึงตัดกฎนั้นออก
BLUR_JS_KEEP_AMOUNTS = BLUR_JS.replace("if (EMAIL.test(s) || KEY.test(s) || moneyNotHourly(s)) hits.add(el);",
                                       "if (EMAIL.test(s) || KEY.test(s)) hits.add(el);") \
                              .replace("EMAIL.test(v) || KEY.test(v) || moneyNotHourly(v)", "EMAIL.test(v) || KEY.test(v)")


def log(msg: str) -> None:
    print(f"[backcheck {time.strftime('%H:%M:%S', time.gmtime())}Z] {msg}", flush=True)


def show(page, url: str, a, find: list[str], blur_js: str, hold_s: float) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:  # noqa: BLE001 SPA ที่ไม่ idle
        pass
    page.wait_for_timeout(a.settle_ms)
    n = page.evaluate(blur_js)
    found = None
    for text in find:
        if not text:
            continue
        loc = page.get_by_text(text, exact=False)
        if loc.count():
            found = text
            loc.first.scroll_into_view_if_needed()
            loc.first.evaluate("(el) => { const r = el.closest('tr, [role=row], li, div') || el; r.style.outline = '3px solid #eb6834'; }")
            break
    n += page.evaluate(blur_js)
    page.wait_for_timeout(200)
    page.evaluate("() => { const c = document.getElementById('__bc_cover'); if (c) c.remove(); }")
    log(f"{url}: เบลอ {n} จุด · {'พบ ' + repr(found) if found else 'ไม่พบ ' + repr([x for x in find if x])}")
    t_end = time.time() + hold_s
    while time.time() < t_end:  # เนื้อหาโหลดเพิ่มทีหลัง → เบลอซ้ำ
        page.evaluate(blur_js)
        page.wait_for_timeout(700)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--storage-state", required=True)
    ap.add_argument("--nonce", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--instance-id", default="")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--billing-url", default="https://cloud.vast.ai/billing/")
    ap.add_argument("--instances-url", default="https://cloud.vast.ai/instances/")
    ap.add_argument("--billing-s", type=float, default=22)
    ap.add_argument("--instances-s", type=float, default=12)
    ap.add_argument("--settle-ms", type=int, default=3000)
    ap.add_argument("--blur-all-money", action="store_true", help="เบลอเงินทุกจำนวน (รวมยอดของ instance)")
    ap.add_argument("--headed", action="store_true")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        raise SystemExit("ต้องมี ffmpeg ใน PATH")
    from playwright.sync_api import sync_playwright

    blur_billing = BLUR_JS if a.blur_all_money else BLUR_JS_KEEP_AMOUNTS
    tmp = Path(tempfile.mkdtemp(prefix="backcheck-"))
    t0 = time.time()
    with sync_playwright() as p:
        br = p.chromium.launch(headless=not a.headed)
        ctx = br.new_context(storage_state=a.storage_state, viewport={"width": 1280, "height": 720},
                             record_video_dir=str(tmp), record_video_size={"width": 1280, "height": 720})
        ctx.add_init_script(INIT_JS % {"nonce": a.nonce, "tag": a.tag, "css": BLUR_CSS})
        page = ctx.new_page()
        show(page, a.billing_url, a, [a.tag, a.instance_id], blur_billing, a.billing_s)
        show(page, a.instances_url, a, [], BLUR_JS, a.instances_s)
        video = Path(page.video.path())
        ctx.close()
        br.close()
    log(f"อัดแล้ว {time.time() - t0:.0f} s → {video.name}")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-t", "60",
                    "-vf", "scale=1280:720", "-c:v", "libx264", "-crf", "28", "-preset", "slow", "-pix_fmt", "yuv420p",
                    "-an", str(a.out)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    mb = a.out.stat().st_size / 1e6
    log(f"{a.out} · {mb:.2f} MB (เพดาน 10 MB · ≤ 60 s) · เปิดดูด้วยตาก่อน push")
    return 0 if mb <= 10 else 1


if __name__ == "__main__":
    sys.exit(main())
