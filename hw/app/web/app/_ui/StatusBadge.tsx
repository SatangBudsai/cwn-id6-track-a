import { statusLabel } from './status';

/** ป้ายสถานะ: ไอคอน + รหัส + คำไทย (ไม่ใช้สีอย่างเดียว) */
export default function StatusBadge({ status, small }: { status: string | null | undefined; small?: boolean }) {
  const l = statusLabel(status);
  return (
    <span className={`badge tone-${l.tone}${small ? ' badge-sm' : ''}`} title={l.th}>
      <span aria-hidden="true">{l.icon}</span> {status ?? '—'} · {l.th}
    </span>
  );
}
