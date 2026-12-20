// GET /api/report.csv?date=YYYY-MM-DD · CSV ตาม G11 (date,unit,total,ok,warn,alert,invalid,error,ok_rate)
// ตัวเลขมาจาก loadReport เดียวกับ /report · ผู้ตรวจทานเท่านั้น · 401 · 403 · 422
import { handle, jsonError, requireUser } from '@/lib/api';
import { loadReport, reportDateParam } from '@/lib/report';
import { toCsv } from '@/lib/rules';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function GET(req: Request) {
  return handle(async () => {
    const user = await requireUser(req, 'viewReport');
    if (user instanceof Response) return user;
    const date = reportDateParam(new URL(req.url).searchParams.get('date'));
    if (!date) return jsonError(422, 'วันที่ต้องอยู่ในรูปแบบ YYYY-MM-DD');
    const csv = toCsv(await loadReport(date));
    return new Response(csv, {
      headers: {
        'Content-Type': 'text/csv; charset=utf-8',
        'Content-Disposition': `attachment; filename="report-${date}.csv"`,
        'Cache-Control': 'no-store',
      },
    });
  });
}
