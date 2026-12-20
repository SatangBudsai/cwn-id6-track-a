// POST /api/items/:id/override · ผู้ตรวจทานแก้สถานะ (G8 · FR-07)
// body JSON {status|to_status: 'OK'|'WARN'|'ALERT'|'INVALID', reason}
// 200 {item, override} · 401 · 403 ไม่ใช่ผู้ตรวจทาน · 404 · 409 รายการยังไม่มีผลหรือเป็น ERROR · 422 สถานะ/เหตุผลผิด
// เก็บสถานะเดิม ผู้แก้ และเวลาในตาราง overrides ทุกครั้ง · original_status ไม่เปลี่ยน
import { HttpError, ITEM_COLUMNS, ITEM_JOINS, handle, jsonError, parseId, requireUser, toItemDto, withTransaction } from '@/lib/api';
import { canSeeUnit, isRuleStatus, validateOverride } from '@/lib/rules';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function POST(req: Request, ctx: { params: Promise<{ id: string }> }) {
  return handle(async () => {
    const user = await requireUser(req, 'override');
    if (user instanceof Response) return user;
    const id = parseId((await ctx.params).id);
    if (id === null) return jsonError(404, 'ไม่พบรายการ');

    let body: Record<string, unknown> = {};
    try {
      const ct = req.headers.get('content-type') ?? '';
      if (ct.includes('form')) body = Object.fromEntries((await req.formData()).entries());
      else body = (await req.json()) ?? {};
    } catch {
      return jsonError(422, 'รูปแบบคำขอไม่ถูกต้อง');
    }
    const v = validateOverride(user.role, body.status ?? body.to_status, String(body.reason ?? ''));
    if (!v.ok) return jsonError(v.httpStatus, v.message, { rule: 'G8' });

    const result = await withTransaction(async (c) => {
      const cur = await c.query('SELECT id, unit, status FROM items WHERE id = $1 FOR UPDATE', [id]);
      const row = cur.rows[0];
      if (!row) throw new HttpError(404, 'ไม่พบรายการ');
      if (!canSeeUnit(user, row.unit)) throw new HttpError(403, 'ไม่มีสิทธิ์แก้รายการของหน่วยงานนี้');
      // แก้ได้เฉพาะรายการที่ได้ผลจากกติกาแล้ว (State: OK WARN ALERT INVALID → แก้โดยผู้ตรวจทาน)
      if (!isRuleStatus(row.status)) {
        throw new HttpError(409, `แก้ผลไม่ได้ขณะสถานะเป็น ${row.status}`, { status: row.status });
      }
      const o = await c.query(
        `INSERT INTO overrides (item_id, reviewer_id, from_status, to_status, reason)
         VALUES ($1, $2, $3, $4, $5) RETURNING id, created_at`,
        [id, user.id, row.status, v.toStatus, v.reason],
      );
      await c.query('UPDATE items SET status = $2 WHERE id = $1', [id, v.toStatus]);
      const item = await c.query(`SELECT ${ITEM_COLUMNS} FROM items i ${ITEM_JOINS} WHERE i.id = $1`, [id]);
      return {
        item: toItemDto(item.rows[0]),
        override: {
          id: Number(o.rows[0].id),
          from_status: row.status,
          to_status: v.toStatus,
          reason: v.reason,
          reviewer: user.username,
          created_at: new Date(o.rows[0].created_at).toISOString(),
        },
      };
    });
    return Response.json(result);
  });
}
