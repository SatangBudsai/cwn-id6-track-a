// CoolerCheck · รับชุดเข้า Outbox (B07) · ใช้ทั้ง POST /api/submit และปุ่ม "ส่งใหม่"
// DESIGN 6.1 + 6.2: ตรวจ G1 G2 G3 ก่อนเปิด transaction แล้วล็อก นับ P (G6) และ INSERT ใน transaction เดียว
import { checkQueueCap, validateBatch, type UploadFile } from '@/lib/rules';
import { HttpError, PENDING_SQL, SUBMIT_LOCK_KEY, withTransaction } from '@/lib/api';

export interface IncomingFile {
  name: string;
  mime: string;
  bytes: Buffer;
}

export interface AcceptedBatch {
  batch_id: number;
  unit: string;
  urgent: boolean;
  item_count: number;
  items: { id: number; item_name: string }[];
}

/** ไบต์ต้นไฟล์ที่ใช้ตรวจลายเซ็น (rules.foreignSignature ต้องการ ≥ 12 ไบต์) */
const HEAD_BYTES = 16;

export function toUploadFile(f: IncomingFile): UploadFile {
  return { name: f.name, size: f.bytes.length, head: new Uint8Array(f.bytes.subarray(0, HEAD_BYTES)) };
}

/** G1 → G2 → G3 ในหน่วยความจำ · ผิด → HttpError 422 (ยังไม่แตะฐานข้อมูล) */
export function validateOrThrow(files: IncomingFile[], urgent: boolean): void {
  const v = validateBatch(files.map(toUploadFile), urgent);
  if (!v.ok) throw new HttpError(v.httpStatus, v.message, { rule: v.rule });
}

/**
 * บันทึกชุด (batches 1 แถว + items n แถว สถานะ QUEUED) · เกิน G6 → HttpError 429 + Retry-After
 * ต้องเรียก validateOrThrow ก่อน
 */
export async function enqueueBatch(userId: number, unit: string, urgent: boolean, files: IncomingFile[]): Promise<AcceptedBatch> {
  const n = files.length;
  return withTransaction(async (c) => {
    await c.query('SELECT pg_advisory_xact_lock($1)', [SUBMIT_LOCK_KEY]);
    const p: number = (await c.query(PENDING_SQL)).rows[0].p;
    const cap = checkQueueCap(p, n, urgent);
    if (!cap.ok) {
      throw new HttpError(
        cap.httpStatus,
        cap.message,
        { rule: 'G6', retry_after: cap.retryAfter, minutes: cap.minutes, pending: p, n },
        { 'Retry-After': String(cap.retryAfter) },
      );
    }
    const b = await c.query(
      // clock_timestamp() หลังได้ล็อก → เวลารับเรียงตามลำดับที่ชุดถูกรับจริง
      'INSERT INTO batches (submitted_by, unit, urgent, item_count, created_at) VALUES ($1, $2, $3, $4, clock_timestamp()) RETURNING id',
      [userId, unit, urgent, n],
    );
    const batchId = Number(b.rows[0].id);
    const items: { id: number; item_name: string }[] = [];
    // แทรกตามลำดับไฟล์ · submitted_at เท่ากันทั้งชุด ลำดับภายในชุดใช้ id (DESIGN 6.3 ORDER BY submitted_at, id)
    for (const f of files) {
      const r = await c.query(
        `INSERT INTO items (batch_id, item_name, unit, urgent, image, mime, status, attempts, submitted_at)
         SELECT $1, $2, $3, $4, $5, $6, 'QUEUED', 0, b.created_at FROM batches b WHERE b.id = $1 RETURNING id`,
        [batchId, f.name, unit, urgent, f.bytes, f.mime],
      );
      items.push({ id: Number(r.rows[0].id), item_name: f.name });
    }
    return { batch_id: batchId, unit, urgent, item_count: n, items };
  });
}
