#!/usr/bin/env node
// สร้างตาราง "ผลรายข้อ" ของ TEST-REPORT.md จากผลรันจริง (ไม่พิมพ์ผลเอง)
//   reports/run1.json · reports/run2.json (JSON reporter ของ Playwright) · reports/gif-report.json · TEST-PLAN.md (P1/P2)
// ใช้: node scripts/report-table.mjs > reports/table.md
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const E2E = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TEST = path.resolve(E2E, '..');
const load = (f) => JSON.parse(fs.readFileSync(path.join(E2E, 'reports', f), 'utf8'));
function flatten(res) {
  const out = {};
  const walk = (s) => { for (const x of s.suites ?? []) walk(x); for (const sp of s.specs ?? []) {
    const r = sp.tests?.[0]?.results?.at(-1) ?? {};
    out[sp.title.split(' ')[0]] = { title: sp.title, status: r.status, ms: r.duration, file: sp.file, errors: (r.errors ?? []).map((e) => (e.message ?? '').replace(/\u001b\[[0-9;]*m/g, '').split('\n')[0]) };
  } };
  walk(res); return out;
}
const r1 = flatten(load('run1.json')), r2 = flatten(load('run2.json')), r3 = flatten(load('run3.json'));
const gif = Object.fromEntries(load('gif-report.json').map((g) => [g.tc, g]));
const plan = fs.readFileSync(path.join(TEST, 'TEST-PLAN.md'), 'utf8').split('## 2. Test Case')[1].split('## 3.')[0];
const pri = {}, order = [];
for (const m of plan.matchAll(/^\| (TC-[A-Z0-9]+-\d+) \|.*\| (P[12]) \|$/gm)) { pri[m[1]] = m[2]; order.push(m[1]); }
const th = (s) => (s === 'passed' ? '✅ ผ่าน' : s ? '❌ ไม่ผ่าน' : '—');
const lines = ['| รหัส | P | ชื่อ test ในสคริปต์ | รอบที่ 1 | รอบที่ 2 | รอบที่ 3 หลังแก้ (ใช้ตัดสิน) | เวลารอบ 3 (วินาที) | GIF | ความยาว GIF · ขนาด |', '|---|---|---|---|---|---|---|---|---|'];
for (const id of order) {
  const a = r1[id], b = r2[id], c = r3[id], g = gif[id];
  const title = (c ?? b ?? a)?.title.slice(id.length + 1).replace(/\|/g, '/') ?? '—';
  const gl = g ? `[${id}.gif](../evidence/gif/${id}.gif)` : '—';
  const gs = g ? `${g.gifSec} วิ · ${g.sizeKB} KB${g.mode && g.mode !== 'จริง' ? ` · ${g.mode}` : ''}` : '—';
  lines.push(`| ${id} | ${pri[id]} | ${title} | ${th(a?.status)} | ${th(b?.status)} | ${th(c?.status)} | ${c ? (c.ms / 1000).toFixed(1) : '—'} | ${gl} | ${gs} |`);
}
console.log(lines.join('\n'));
const sum = (r) => ({ total: order.length, pass: order.filter((i) => r[i]?.status === 'passed').length, p1: order.filter((i) => pri[i] === 'P1').length, p1pass: order.filter((i) => pri[i] === 'P1' && r[i]?.status === 'passed').length });
console.error(JSON.stringify({ run1: sum(r1), run2: sum(r2), run3: sum(r3), diff12: order.filter((i) => r1[i]?.status !== r2[i]?.status), diff23: order.filter((i) => r2[i]?.status !== r3[i]?.status), fails3: order.filter((i) => r3[i]?.status !== 'passed').map((i) => [i, r3[i]?.errors]), total3s: (Object.values(r3).reduce((a, x) => a + x.ms, 0) / 1000) }, null, 1));
