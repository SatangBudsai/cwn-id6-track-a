// GET /api/items/:id/image · ไฟล์ภาพต้นฉบับ (ตรวจสิทธิ์หน่วยงานเหมือน /api/items/:id)
import { handle, jsonError, parseId, requireUser } from '@/lib/api';
import { ensureDb } from '@/lib/auth';
import { getPool } from '@/lib/db';
import { canSeeUnit } from '@/lib/rules';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function GET(req: Request, ctx: { params: Promise<{ id: string }> }) {
  return handle(async () => {
    const user = await requireUser(req, 'viewResults');
    if (user instanceof Response) return user;
    const id = parseId((await ctx.params).id);
    if (id === null) return jsonError(404, 'ไม่พบรายการ');
    await ensureDb();
    const r = await getPool().query('SELECT unit, image, mime FROM items WHERE id = $1', [id]);
    const row = r.rows[0];
    if (!row) return jsonError(404, 'ไม่พบรายการ');
    if (!canSeeUnit(user, row.unit)) return jsonError(403, 'ไม่มีสิทธิ์ดูรายการของหน่วยงานนี้');
    if (!row.image) return jsonError(404, 'ไม่มีภาพ');
    return new Response(new Uint8Array(row.image as Buffer), {
      headers: {
        'Content-Type': row.mime === 'image/png' ? 'image/png' : 'image/jpeg',
        'Cache-Control': 'private, max-age=3600',
        'X-Content-Type-Options': 'nosniff',
      },
    });
  });
}
