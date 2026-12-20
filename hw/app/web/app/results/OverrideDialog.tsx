'use client';
// กล่องโต้ตอบแก้ผล (G8 · FR-07) → POST /api/items/:id/override {status, reason}
// ตรวจกติกาที่ server · คำขอที่ถูกปฏิเสธแสดงข้อความใน override-error และไม่บันทึกอะไร
import { useEffect, useRef, useState } from 'react';
import type { ItemDto } from '@/lib/api';
import StatusBadge from '../_ui/StatusBadge';
import { statusLabel } from '../_ui/status';

interface Props {
  item: ItemDto;
  statuses: string[];
  reasonMin: number;
  onClose: () => void;
  onSaved: (item: ItemDto, message: string) => void;
}

export default function OverrideDialog({ item, statuses, reasonMin, onClose, onSaved }: Props) {
  const [status, setStatus] = useState(statuses.includes(item.status) ? item.status : statuses[0]);
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const selectRef = useRef<HTMLSelectElement>(null);

  const closeRef = useRef(onClose);
  closeRef.current = onClose;

  // โฟกัสครั้งเดียวตอนเปิด (ตารางรีเฟรชทุกวินาทีต้องไม่แย่งโฟกัส)
  useEffect(() => {
    selectRef.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') closeRef.current();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const chars = Array.from(reason.trim()).length;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await fetch(`/api/items/${item.id}/override`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status, reason }),
      });
      const data = await res.json().catch(() => ({}) as Record<string, unknown>);
      if (res.ok && data.item) {
        onSaved(data.item as ItemDto, `แก้ผล ${item.item_name} จาก ${item.status} เป็น ${status} แล้ว`);
        return;
      }
      if (res.status === 401) {
        window.location.href = '/login';
        return;
      }
      setError(typeof data.error === 'string' ? data.error : `แก้ผลไม่สำเร็จ (HTTP ${res.status})`);
    } catch {
      setError('ติดต่อเซิร์ฟเวอร์ไม่ได้ ลองใหม่อีกครั้ง');
    }
    setBusy(false);
  }

  return (
    <div
      className="modal-backdrop"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="override-title" data-testid="override-dialog" data-item={item.item_name}>
        <h2 id="override-title">แก้ผล</h2>
        <p style={{ margin: '0 0 8px', wordBreak: 'break-all' }}>
          <strong>{item.item_name}</strong> · {item.unit}
        </p>
        <p style={{ margin: '0 0 12px' }}>
          สถานะปัจจุบัน: <StatusBadge status={item.status} />
          {item.original_status && item.original_status !== item.status && (
            <>
              {' '}
              · เดิมจากกติกา <StatusBadge status={item.original_status} small />
            </>
          )}
        </p>
        <form onSubmit={submit} noValidate>
          <div className="field">
            <label htmlFor="override-status">สถานะใหม่</label>
            <select id="override-status" ref={selectRef} value={status} onChange={(e) => setStatus(e.target.value)} data-testid="override-status">
              {statuses.map((s) => (
                <option key={s} value={s}>
                  {s} · {statusLabel(s).th}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="override-reason">เหตุผล</label>
            <textarea
              id="override-reason"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
              data-testid="override-reason"
              placeholder={`อย่างน้อย ${reasonMin} ตัวอักษร`}
            />
            <span className="hint">
              {chars} ตัวอักษร (ต้องมีอย่างน้อย {reasonMin} ตัวอักษร ไม่นับช่องว่างหัวท้าย)
            </span>
          </div>
          {error && (
            <div className="msg msg-error" role="alert" data-testid="override-error">
              ✕ {error}
            </div>
          )}
          <div className="row-actions">
            <button type="submit" className="btn" disabled={busy} data-testid="override-submit">
              {busy ? 'กำลังบันทึก…' : 'บันทึกการแก้ผล'}
            </button>
            <button type="button" className="btn btn-light" onClick={onClose} data-testid="override-cancel">
              ยกเลิก
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
