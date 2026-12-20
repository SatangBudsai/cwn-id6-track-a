import { getPool } from '@/lib/db';
import { ensureDb } from '@/lib/auth';

export const dynamic = 'force-dynamic';

// 200 {"status":"ok"} เมื่อ migration + seed เสร็จ และต่อฐานข้อมูลได้จริง · มิฉะนั้น 503
export async function GET() {
  try {
    await ensureDb();
    await getPool().query('SELECT 1');
    return Response.json({ status: 'ok' });
  } catch {
    return Response.json({ status: 'error' }, { status: 503 });
  }
}
