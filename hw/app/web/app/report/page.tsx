// /report · รายงานรายวันแยกหน่วยงาน (FR-08 · G9 G10 G11) · ผู้ตรวจทานเท่านั้น
// เปิดมาเป็นวันนี้ตาม Asia/Bangkok · ข้อมูลจาก loadReport() ตัวเดียวกับ /api/report และ /api/report.csv
import Shell from '../_ui/Shell';
import { requirePage } from '../_ui/guard';
import { loadReport, reportDateParam } from '@/lib/report';
import { bangkokDate, formatRate, RED_BELOW_TENTHS } from '@/lib/rules';
import ReportView from './ReportView';

export const dynamic = 'force-dynamic';
export const metadata = { title: 'รายงานรายวัน · CoolerCheck' };

export default async function ReportPage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const user = await requirePage('/report');
  const sp = await searchParams;
  const raw = typeof sp.date === 'string' ? sp.date : null;
  const date = reportDateParam(raw) ?? bangkokDate(Date.now());
  const rows = await loadReport(date);
  return (
    <Shell user={user} active="/report" title="รายงานรายวัน">
      <ReportView initialDate={date} initialRows={rows} redBelow={formatRate(RED_BELOW_TENTHS)} />
    </Shell>
  );
}
