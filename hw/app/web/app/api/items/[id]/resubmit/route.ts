// POST /api/items/:id/resubmit · ปุ่ม "ส่งใหม่" ของรายการ ERROR (G5 · DESIGN 6.4)
// สร้างรายการใหม่ (ชุดใหม่ 1 รายการ ภาพ ชื่อ และค่าด่วนเดิม) นับ G6 ตามปกติ · รายการเดิมเก็บไว้
// 201 ชุดใหม่ · 401 · 403 ไม่ใช่ผู้ส่งงานหรือคนละหน่วยงาน · 404 · 409 รายการไม่ใช่ ERROR · 429 + Retry-After
import { handle, jsonError, parseId, requireUser } from '@/lib/api';
import { ensureDb } from '@/lib/auth';
import { getPool } from '@/lib/db';
import { enqueueBatch, validateOrThrow, type IncomingFile } from '@/lib/intake';
import { canSeeUnit } from '@/lib/rules';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

export async function POST(req: Request, ctx: { params: Promise<{ id: string }> }) {
  return handle(async () => {
    const user = await requireUser(req, 'submit');
    if (user instanceof Response) return user;
    const id = parseId((await ctx.params).id);
    if (id === null) return jsonError(404, 'ไม่พบรายการ');
    await ensureDb();
    const r = await getPool().query('SELECT id, item_name, unit, urgent, image, mime, status FROM items WHERE id = $1', [id]);
    const row = r.rows[0];
    if (!row) return jsonError(404, 'ไม่พบรายการ');
    if (row.unit !== user.unit || !canSeeUnit(user, row.unit)) {
      return jsonError(403, 'ส่งใหม่ได้เฉพาะรายการของหน่วยงานตัวเอง');
    }
    if (row.status !== 'ERROR') return jsonError(409, 'ส่งใหม่ได้เฉพาะรายการที่สถานะ ERROR', { status: row.status });
    if (!row.image) return jsonError(409, 'รายการเดิมไม่มีภาพ');

    const files: IncomingFile[] = [{ name: row.item_name, mime: row.mime, bytes: row.image as Buffer }];
    validateOrThrow(files, !!row.urgent);
    const batch = await enqueueBatch(user.id, user.unit as string, !!row.urgent, files);
    return Response.json({ ...batch, resubmitted_from: Number(row.id) }, { status: 201 });
  });
}
