import { readFileSync } from 'node:fs';
import path from 'node:path';
import { randomBytes, scryptSync } from 'node:crypto';
import { getPool } from '../lib/db';

// รูปแบบ hash: scrypt$<saltHex>$<hashHex>
export function hashPassword(pw: string): string {
  const salt = randomBytes(16);
  const h = scryptSync(pw, salt, 64);
  return `scrypt$${salt.toString('hex')}$${h.toString('hex')}`;
}

const SEED_USERS: Array<[string, string, string | null]> = [
  ['staff1', 'submitter', 'U1'],
  ['staff2', 'submitter', 'U2'],
  ['reviewer1', 'reviewer', null],
  ['admin1', 'admin', null],
];

function schemaSql(): string {
  const candidates = [
    path.join(process.cwd(), 'db', 'schema.sql'),
    path.join(process.cwd(), 'web', 'db', 'schema.sql'),
    path.join(__dirname, 'schema.sql'),
  ];
  for (const c of candidates) {
    try { return readFileSync(c, 'utf8'); } catch { /* ลองที่ถัดไป */ }
  }
  throw new Error('schema.sql not found');
}

let done: Promise<void> | null = null;

/** รันซ้ำได้ · ปลอดภัยเมื่อหลาย process เริ่มพร้อมกัน (advisory lock) · รอ DB พร้อมสูงสุด ~120 วินาที */
export function migrate(): Promise<void> {
  if (!done) done = run().catch((e) => { done = null; throw e; });
  return done;
}

async function run(): Promise<void> {
  const pool = getPool();
  let lastErr: unknown;
  for (let i = 0; i < 60; i++) {
    try { await pool.query('SELECT 1'); lastErr = null; break; }
    catch (e) { lastErr = e; await new Promise((r) => setTimeout(r, 2000)); }
  }
  if (lastErr) throw lastErr;

  const client = await pool.connect();
  try {
    await client.query('SELECT pg_advisory_lock(70430)');
    try {
      await client.query(schemaSql());
      if ((process.env.AI_MODE ?? 'mock') === 'mock') {
        for (const [u, role, unit] of SEED_USERS) {
          const ex = await client.query('SELECT 1 FROM users WHERE username=$1', [u]);
          if (ex.rowCount) continue;
          await client.query(
            'INSERT INTO users (username,password_hash,role,unit) VALUES ($1,$2,$3,$4) ON CONFLICT (username) DO NOTHING',
            [u, hashPassword('Hw-test-pass'), role, unit],
          );
        }
      }
    } finally {
      await client.query('SELECT pg_advisory_unlock(70430)');
    }
  } finally {
    client.release();
  }
}

// รันตรง ๆ: npx tsx db/migrate.ts
if (require.main === module) {
  migrate().then(() => getPool().end()).then(() => console.log('migrate ok'), (e) => { console.error(e); process.exit(1); });
}
