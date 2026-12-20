import { Pool } from 'pg';

const g = globalThis as unknown as { __pgPool?: Pool };

export function getPool(): Pool {
  if (!g.__pgPool) {
    g.__pgPool = new Pool({ connectionString: process.env.DATABASE_URL, max: 10 });
  }
  return g.__pgPool;
}
