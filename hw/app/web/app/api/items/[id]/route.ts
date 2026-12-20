// GET /api/items/:id · รายการเดียวพร้อมประวัติการแก้ผล (US-12)
// 401 ยังไม่ล็อกอิน · 403 ไม่มีสิทธิ์ดูหน่วยงานนั้น (เช่น staff2 ขอรายการของ U1) · 404 ไม่มีรายการ
import { ITEM_COLUMNS, ITEM_JOINS, handle, jsonError, parseId, requireUser, toItemDto } from '@/lib/api';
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
    const pool = getPool();
    const r = await pool.query(`SELECT ${ITEM_COLUMNS} FROM items i ${ITEM_JOINS} WHERE i.id = $1`, [id]);
    const row = r.rows[0];
    if (!row) return jsonError(404, 'ไม่พบรายการ');
    if (!canSeeUnit(user, row.unit)) return jsonError(403, 'ไม่มีสิทธิ์ดูรายการของหน่วยงานนี้');
    const h = await pool.query(
      `SELECT o.id, o.from_status, o.to_status, o.reason, o.created_at, u.username AS reviewer
         FROM overrides o JOIN users u ON u.id = o.reviewer_id
        WHERE o.item_id = $1 ORDER BY o.created_at, o.id`,
      [id],
    );
    return Response.json({
      item: toItemDto(row),
      overrides: h.rows.map((o) => ({
        id: Number(o.id),
        from_status: o.from_status,
        to_status: o.to_status,
        reason: o.reason,
        reviewer: o.reviewer,
        created_at: new Date(o.created_at).toISOString(),
      })),
    });
  });
}
