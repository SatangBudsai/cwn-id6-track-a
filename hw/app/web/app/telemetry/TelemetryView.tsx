'use client';
// telemetry-pending = P ของ G6 (รายการปกติที่ QUEUED + PROCESSING) · upstream-row 1 แถวต่อ 1 upstream
import { useEffect, useState } from 'react';
import type { Telemetry } from '@/lib/telemetry';
import { fmtBangkok } from '../_ui/status';

const POLL_MS = 1000;

export default function TelemetryView({ initial }: { initial: Telemetry }) {
  const [t, setT] = useState<Telemetry>(initial);
  const [online, setOnline] = useState(true);

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function tick() {
      const t0 = Date.now();
      try {
        const res = await fetch('/api/telemetry', { cache: 'no-store' });
        if (res.status === 401 || res.status === 403) {
          window.location.href = '/login';
          return;
        }
        if (res.ok) {
          setT(await res.json());
          setOnline(true);
        } else setOnline(false);
      } catch {
        setOnline(false);
      }
      if (!stopped) timer = setTimeout(tick, Math.max(0, POLL_MS - (Date.now() - t0)));
    }
    timer = setTimeout(tick, POLL_MS);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, []);

  const up = t.upstreams.filter((u) => u.state === 'up').length;

  return (
    <>
      <div className="summary">
        <div className="card" style={{ margin: 0, minWidth: 200 }}>
          <div className="label">รายการปกติที่ค้าง (รอคิว + กำลังประมวลผล)</div>
          <div className="big-number" data-testid="telemetry-pending" data-pending={t.pending}>
            {t.pending}
          </div>
        </div>
        <div className="card" style={{ margin: 0, minWidth: 200 }} data-testid="dispatcher-state" data-paused={t.paused ? 'true' : 'false'}>
          <div className="label">Dispatcher</div>
          <div>
            {t.paused ? (
              <span className="badge tone-warn">❚❚ หยุดชั่วคราว</span>
            ) : (
              <span className="badge tone-ok">▶ ทำงาน</span>
            )}
          </div>
          <div className="meta">
            seq ล่าสุด {t.last_seq} · ด่วนติดกัน {t.urgent_streak}
          </div>
        </div>
        <div className="card" style={{ margin: 0, minWidth: 200 }}>
          <div className="label">Upstream</div>
          <div>
            ทำงาน {up} / {t.upstreams.length}
          </div>
          <div className="meta" aria-live="polite">
            {online ? '● อัปเดตทุก 1 วินาที' : '○ ขาดการเชื่อมต่อ กำลังลองใหม่'} · {fmtBangkok(t.server_time)}
          </div>
        </div>
      </div>

      <h2>Upstream</h2>
      <div className="table-wrap">
        <table className="data stack">
          <thead>
            <tr>
              <th>upstream</th>
              <th>สถานะ</th>
              <th className="num">คำตอบตั้งแต่ reset</th>
              <th>ตอบสำเร็จล่าสุด</th>
              <th>ล้มเหลวล่าสุด</th>
            </tr>
          </thead>
          <tbody>
            {t.upstreams.map((u) => (
              <tr key={u.upstream} data-testid="upstream-row" data-upstream={u.upstream} data-state={u.state} data-count={u.count}>
                <td data-label="upstream" style={{ wordBreak: 'break-all' }}>
                  <strong>{u.upstream}</strong>
                </td>
                <td data-label="สถานะ">
                  {u.state === 'up' ? <span className="badge tone-ok">✓ up · ทำงาน</span> : <span className="badge tone-alert">✕ down · ไม่ตอบ</span>}
                </td>
                <td data-label="คำตอบตั้งแต่ reset" className="num">
                  {u.count}
                </td>
                <td data-label="ตอบสำเร็จล่าสุด">{fmtBangkok(u.last_ok_at)}</td>
                <td data-label="ล้มเหลวล่าสุด">{fmtBangkok(u.last_fail_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {t.upstreams.length === 0 && (
          <p className="msg msg-info" style={{ margin: 12 }}>
            ยังไม่มีคำตอบจาก upstream ใดตั้งแต่ reset
          </p>
        )}
      </div>
    </>
  );
}
