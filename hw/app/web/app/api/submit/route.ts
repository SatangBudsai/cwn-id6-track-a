// POST /api/submit · ผู้ส่งงานส่งภาพเป็นชุด (FR-02 · FR-03 · DESIGN 6.1 · 6.2)
// คำขอ: multipart/form-data · ไฟล์ใน field `files` (หลายไฟล์) · `urgent` = true/1/on/yes เมื่อเป็นชุดด่วน
// คำตอบ:
//   201 {batch_id, unit, urgent, item_count, items:[{id,item_name}]}
//   401 ยังไม่ล็อกอิน · 403 ไม่ใช่ผู้ส่งงาน (G12)
//   422 {error, rule:'G1'|'G2'|'G3'} ผิดกติกา ไม่บันทึกแถวใด
//   429 {error, rule:'G6', retry_after, minutes, pending, n} + header Retry-After (วินาที)
// หน่วยงานของรายการ = หน่วยงานของผู้ส่ง (ไม่รับค่าจาก client)
import { handle, requireUser } from '@/lib/api';
import { enqueueBatch, validateOrThrow, type IncomingFile } from '@/lib/intake';
import { mimeOf } from '@/lib/rules';

export const dynamic = 'force-dynamic';
export const runtime = 'nodejs';

const TRUE_VALUES = new Set(['true', '1', 'on', 'yes']);

function baseName(name: string): string {
  return (name.split(/[\\/]/).pop() ?? '').trim() || 'unnamed';
}

export async function POST(req: Request) {
  return handle(async () => {
    const user = await requireUser(req, 'submit');
    if (user instanceof Response) return user;

    // อ่านทั้งชุดก่อน · body อ่านไม่ได้ถือว่าไม่มีไฟล์ (G1 ตอบ 422)
    let form: FormData | null = null;
    try {
      form = await req.formData();
    } catch {
      form = null;
    }

    const files: IncomingFile[] = [];
    let urgent = false;
    if (form) {
      urgent = TRUE_VALUES.has(String(form.get('urgent') ?? '').trim().toLowerCase());
      for (const [, v] of form.entries()) {
        if (typeof v === 'string') continue;
        const name = baseName(v.name);
        // ขนาดนับจากไบต์จริงที่ได้รับ ไม่เชื่อค่าที่เบราว์เซอร์บอก (DESIGN 6.7)
        const bytes = Buffer.from(await v.arrayBuffer());
        files.push({ name, mime: mimeOf(name) ?? 'application/octet-stream', bytes });
      }
    }

    // G1 → G2 → G3 ในหน่วยความจำ ก่อนเปิด transaction
    validateOrThrow(files, urgent);

    // G6 + INSERT ใน transaction เดียว
    const batch = await enqueueBatch(user.id, user.unit as string, urgent, files);
    return Response.json(batch, { status: 201 });
  });
}
