// GET /api/items · ทุกรายการที่ผู้ใช้มีสิทธิ์เห็น รายการใหม่อยู่บน ไม่แบ่งหน้า (FR-06)
// สิทธิ์ viewResults: ผู้ส่งงานเห็นเฉพาะหน่วยงานตัวเอง (WHERE unit = …) · ผู้ตรวจทานเห็นทุกหน่วยงาน · อื่น 403 (G12)
// คำตอบ 200 {items: ItemDto[], can_override, can_resubmit}
import { ITEM_COLUMNS, ITEM_JOINS, handle, requireUser, toItemDto, unitFilter } from '@/lib/api';
import { ensureDb } from '@/lib/auth';
import { getPool } from '@/lib/db';
import { can } from '@/lib/rules';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function GET(req: Request) {
  return handle(async () => {
    const user = await requireUser(req, 'viewResults');
    if (user instanceof Response) return user;
    await ensureDb();
    const f = unitFilter(user, 1);
    const r = await getPool().query(
      `SELECT ${ITEM_COLUMNS} FROM items i ${ITEM_JOINS}
        WHERE ${f.sql}
        ORDER BY i.submitted_at DESC, i.id DESC`,
      f.params,
    );
    return Response.json(
      {
        items: r.rows.map(toItemDto),
        can_override: can(user.role, 'override'),
        can_resubmit: can(user.role, 'submit'),
      },
      { headers: { 'Cache-Control': 'no-store' } },
    );
  });
}
