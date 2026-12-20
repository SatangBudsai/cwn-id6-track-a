// ข้อมูลภาพทดสอบ (TEST-PLAN หัวข้อ 1 "ข้อมูลภาพ")
export const JPG = Buffer.from(
  '/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA=',
  'base64',
);
// PNG 1×1 ที่เปิดได้จริง (PR-24)
export const PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==',
  'base64',
);
export const GIF = Buffer.from('R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==', 'base64');

export type F = { name: string; mimeType: string; buffer: Buffer };

export function jpg(name: string, size?: number): F {
  let buffer = JPG;
  if (size !== undefined) { buffer = Buffer.alloc(size); JPG.copy(buffer); }
  return { name, mimeType: 'image/jpeg', buffer };
}
export const png = (name: string): F => ({ name, mimeType: 'image/png', buffer: PNG });
export const raw = (name: string, mimeType: string, buffer: Buffer): F => ({ name, mimeType, buffer });

/** ชื่อไฟล์ prefix + เลข 2 หลัก เช่น many('a9_f7_s5_', 1, 30) → a9_f7_s5_01.jpg … */
export function many(prefix: string, from: number, to: number, pad = 2): F[] {
  const out: F[] = [];
  for (let i = from; i <= to; i++) out.push(jpg(`${prefix}${String(i).padStart(pad, '0')}.jpg`));
  return out;
}
