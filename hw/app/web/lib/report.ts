// CoolerCheck · รายงานรายวัน (G9 · G10 · G11) · หน้า /report, /api/report และ /api/report.csv เรียกฟังก์ชันเดียวกัน
import { getPool } from '@/lib/db';
import { ensureDb } from '@/lib/auth';
import { bangkokDate, bangkokDayRange, buildReport, isFinalStatus, isValidDateString, type ReportRow, type StatusCounts } from '@/lib/rules';

/** ค่า ?date= · ว่าง → วันนี้ตาม Asia/Bangkok · รูปแบบผิด → null */
export function reportDateParam(raw: string | null | undefined, nowMs = Date.now()): string | null {
  if (raw === null || raw === undefined || raw === '') return bangkokDate(nowMs);
  return isValidDateString(raw) ? raw : null;
}

/** แถว U1 U2 ของวัน `date` · วันของรายการ = วันที่ส่ง (submitted_at) ตาม Asia/Bangkok · ใช้สถานะหลังแก้ผล */
export async function loadReport(date: string): Promise<ReportRow[]> {
  await ensureDb();
  const { start, end } = bangkokDayRange(date);
  const r = await getPool().query(
    `SELECT unit, status, count(*)::int AS n FROM items
      WHERE submitted_at >= $1 AND submitted_at < $2
      GROUP BY unit, status`,
    [start, end],
  );
  const byUnit: Record<string, Partial<StatusCounts>> = {};
  for (const { unit, status, n } of r.rows) {
    if (!isFinalStatus(status)) continue; // QUEUED / PROCESSING ไม่นับ
    const c = (byUnit[unit] ??= {});
    const k = status.toLowerCase() as keyof StatusCounts;
    c[k] = (c[k] ?? 0) + n;
  }
  return buildReport(date, byUnit);
}
