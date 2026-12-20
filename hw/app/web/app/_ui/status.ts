// คำกำกับสถานะ (NFR-07: ไม่ใช้สีอย่างเดียว) · ใช้ได้ทั้ง server และ client
export interface StatusLabel {
  th: string;
  icon: string;
  tone: 'ok' | 'warn' | 'alert' | 'invalid' | 'error' | 'pending';
}

export const STATUS_LABEL: Record<string, StatusLabel> = {
  OK: { th: 'ปกติ', icon: '✓', tone: 'ok' },
  WARN: { th: 'เตือน', icon: '!', tone: 'warn' },
  ALERT: { th: 'เร่งด่วน ต้องเติม', icon: '▲', tone: 'alert' },
  INVALID: { th: 'ภาพใช้ไม่ได้', icon: '✕', tone: 'invalid' },
  ERROR: { th: 'ประมวลผลไม่สำเร็จ', icon: '⚠', tone: 'error' },
  QUEUED: { th: 'รอคิว', icon: '…', tone: 'pending' },
  PROCESSING: { th: 'กำลังประมวลผล', icon: '⟳', tone: 'pending' },
};

export function statusLabel(s: string | null | undefined): StatusLabel {
  return (s && STATUS_LABEL[s]) || { th: s || '—', icon: '·', tone: 'pending' };
}

export const ROLE_TH: Record<string, string> = {
  submitter: 'ผู้ส่งงาน',
  reviewer: 'ผู้ตรวจทาน',
  admin: 'ผู้ดูแลระบบ',
};

/** เวลาแสดงผลแบบ Asia/Bangkok */
export function fmtBangkok(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return new Intl.DateTimeFormat('th-TH', {
    timeZone: 'Asia/Bangkok',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).format(d);
}
