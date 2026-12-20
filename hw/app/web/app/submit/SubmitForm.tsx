'use client';
// ฟอร์มส่งชุด → POST /api/submit (multipart: files[] + urgent)
// 201 แสดงผลสำเร็จ · 4xx แสดงเหตุผลใน submit-error (ทั้งชุดไม่ถูกบันทึก)
import Link from 'next/link';
import { useRef, useState } from 'react';

interface Props {
  batchMin: number;
  batchMax: number;
  urgentMax: number;
  maxMb: number;
}

interface Done {
  batchId: number | null;
  count: number;
  urgent: boolean;
}

export default function SubmitForm({ batchMin, batchMax, urgentMax, maxMb }: Props) {
  const fileRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<Done | null>(null);
  const [busy, setBusy] = useState(false);
  const [picked, setPicked] = useState(0);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const input = fileRef.current;
    const urgent = (form.elements.namedItem('urgent') as HTMLInputElement | null)?.checked ?? false;
    const fd = new FormData();
    for (const f of Array.from(input?.files ?? [])) fd.append('files', f, f.name);
    fd.append('urgent', urgent ? 'true' : 'false');

    setBusy(true);
    setError(null);
    setDone(null);
    try {
      const res = await fetch('/api/submit', { method: 'POST', body: fd });
      const data = await res.json().catch(() => ({}) as Record<string, unknown>);
      if (res.status === 201) {
        const items = Array.isArray(data.items) ? data.items.length : Number(data.item_count ?? 0);
        setDone({ batchId: typeof data.batch_id === 'number' ? data.batch_id : null, count: items, urgent });
        form.reset();
        setPicked(0);
      } else if (res.status === 401) {
        window.location.href = '/login';
        return;
      } else if (res.status === 429) {
        const sec = Number(res.headers.get('Retry-After') ?? data.retry_after ?? 0);
        const min = Number(data.minutes ?? Math.ceil(sec / 60));
        setError(
          `${typeof data.error === 'string' ? data.error : 'คิวงานปกติเต็ม'} · ลองใหม่ในอีก ${min} นาที (Retry-After ${sec} วินาที) · ไม่มีภาพใดในชุดนี้ถูกบันทึก`,
        );
      } else {
        const rule = typeof data.rule === 'string' ? `[${data.rule}] ` : '';
        const msg = typeof data.error === 'string' ? data.error : `ส่งไม่สำเร็จ (HTTP ${res.status})`;
        setError(`${rule}${msg} · ไม่มีภาพใดในชุดนี้ถูกบันทึก`);
      }
    } catch {
      setError('ติดต่อเซิร์ฟเวอร์ไม่ได้ ไม่มีภาพใดถูกบันทึก ลองใหม่อีกครั้ง');
    }
    setBusy(false);
  }

  return (
    <form method="post" action="/api/submit" encType="multipart/form-data" onSubmit={onSubmit} noValidate>
      <div className="field">
        <label htmlFor="submit-files">ภาพจากกล้องในตู้แช่</label>
        <input
          ref={fileRef}
          id="submit-files"
          name="files"
          type="file"
          multiple
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          data-testid="submit-files"
          onChange={(e) => setPicked(e.currentTarget.files?.length ?? 0)}
        />
        <span className="hint">
          ชุดละ {batchMin}–{batchMax} ภาพ · JPG หรือ PNG ไม่เกิน {maxMb} MB ต่อภาพ · เลือกแล้ว {picked} ภาพ
        </span>
      </div>
      <label className="check">
        <input type="checkbox" name="urgent" data-testid="submit-urgent" />
        <span>
          <strong>ด่วน</strong> · ทั้งชุดเป็นงานด่วน (ไม่เกิน {urgentMax} ภาพ)
        </span>
      </label>
      {error && (
        <div className="msg msg-error" role="alert" data-testid="submit-error">
          ✕ {error}
        </div>
      )}
      {done && (
        <div className="msg msg-ok" role="status" data-testid="submit-ok" data-batch-id={done.batchId ?? ''} data-count={done.count}>
          ✓ รับชุด{done.urgent ? 'ด่วน' : ''}แล้ว {done.count} ภาพ{done.batchId !== null ? ` (ชุดที่ ${done.batchId})` : ''} ·{' '}
          <Link href="/results">ดูผล</Link>
        </div>
      )}
      <div className="row-actions">
        <button type="submit" className="btn" disabled={busy} data-testid="submit-send">
          {busy ? 'กำลังส่ง…' : 'ส่งชุดนี้'}
        </button>
        <Link href="/results">ไปหน้าผล →</Link>
      </div>
    </form>
  );
}
