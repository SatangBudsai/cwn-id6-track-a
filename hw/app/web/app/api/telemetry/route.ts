// GET /api/telemetry · ผู้ดูแลระบบเท่านั้น (G12)
// 200 {pending (SQL เดียวกับ P ของ G6), paused, last_seq, urgent_streak, upstreams:[{upstream, state up|down, count}]}
import { handle, requireUser } from '@/lib/api';
import { loadTelemetry } from '@/lib/telemetry';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function GET(req: Request) {
  return handle(async () => {
    const user = await requireUser(req, 'viewTelemetry');
    if (user instanceof Response) return user;
    return Response.json(await loadTelemetry(), { headers: { 'Cache-Control': 'no-store' } });
  });
}
