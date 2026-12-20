// GET /api/report?date=YYYY-MM-DD · รายงานรายวัน (ผู้ตรวจทานเท่านั้น · G12)
// ไม่ส่ง date → วันนี้ตาม Asia/Bangkok · 200 {date, rows: ReportRow[] (U1 U2 เสมอ)} · 401 · 403 · 422 วันที่ผิดรูปแบบ
import { handle, jsonError, requireUser } from '@/lib/api';
import { loadReport, reportDateParam } from '@/lib/report';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function GET(req: Request) {
  return handle(async () => {
    const user = await requireUser(req, 'viewReport');
    if (user instanceof Response) return user;
    const date = reportDateParam(new URL(req.url).searchParams.get('date'));
    if (!date) return jsonError(422, 'วันที่ต้องอยู่ในรูปแบบ YYYY-MM-DD');
    const rows = await loadReport(date);
    return Response.json({ date, rows }, { headers: { 'Cache-Control': 'no-store' } });
  });
}
