// CoolerCheck · ข้อมูล build-stamp (B08) · อ่านฝั่ง server เท่านั้น
// STUDENT_TAG · AI_MODE · รหัส commit แบบสั้น (จาก GIT_DIR ที่ mount แบบอ่านอย่างเดียว หรือ env) · instance id (โหมด GPU)
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

export interface BuildInfo {
  tag: string;
  aiMode: string;
  commit: string;
  instanceId: string | null;
}

let cachedCommit: string | null = null;

function readText(p: string): string | null {
  try {
    return readFileSync(p, 'utf8').trim();
  } catch {
    return null;
  }
}

/** รหัส commit แบบสั้น 7 ตัว · HEAD แบบ ref หรือ detached · รองรับ packed-refs และไฟล์ .git ที่ชี้ gitdir */
function commitFromGitDir(gitDir: string): string | null {
  let dir = gitDir;
  const asFile = readText(dir);
  if (asFile && asFile.startsWith('gitdir:')) dir = asFile.slice(7).trim();
  const head = readText(join(dir, 'HEAD'));
  if (!head) return null;
  if (/^[0-9a-f]{40,64}$/i.test(head)) return head.slice(0, 7);
  const m = /^ref:\s*(.+)$/.exec(head);
  if (!m) return null;
  const ref = m[1].trim();
  const loose = readText(join(dir, ref));
  if (loose && /^[0-9a-f]{40,64}$/i.test(loose)) return loose.slice(0, 7);
  const packed = readText(join(dir, 'packed-refs'));
  if (packed) {
    for (const line of packed.split('\n')) {
      const [sha, name] = line.trim().split(/\s+/);
      if (name === ref && sha && /^[0-9a-f]{40,64}$/i.test(sha)) return sha.slice(0, 7);
    }
  }
  return null;
}

function commitShort(): string {
  if (cachedCommit) return cachedCommit;
  const env = process.env.GIT_COMMIT || process.env.COMMIT_SHA || process.env.SOURCE_COMMIT || '';
  let c: string | null = /^[0-9a-f]{7,64}$/i.test(env.trim()) ? env.trim().slice(0, 7) : null;
  if (!c) c = commitFromGitDir(process.env.GIT_DIR || '/repo/.git');
  // ไม่ cache ค่าว่าง เผื่อ mount มาทีหลัง
  if (c) cachedCommit = c;
  return c ?? 'nogit';
}

export function buildInfo(): BuildInfo {
  const aiMode = process.env.AI_MODE || 'mock';
  const inst = process.env.VAST_INSTANCE_ID || process.env.INSTANCE_ID || '';
  return {
    tag: process.env.STUDENT_TAG || 'hw-6a-6ne9uh',
    aiMode,
    commit: commitShort(),
    instanceId: aiMode === 'mock' ? null : inst || 'unknown',
  };
}
