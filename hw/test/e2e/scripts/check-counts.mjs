#!/usr/bin/env node
// ตรวจว่ารหัส TC ตรงกันครบ 4 แหล่ง: TEST-PLAN.md · ชื่อ test ใน tests/*.spec.ts (ผลรันจริง reports/results.json) ·
// ตารางผลใน TEST-REPORT.md · ไฟล์ hw/evidence/gif/TC-*.gif และตรวจเพดานของ GIF (กว้าง 960 · 10 fps · ≤ 20 วินาที · ≤ 3 MB · รวม ≤ 60 MB)
// ใช้: node scripts/check-counts.mjs   (ออกด้วย 0 เมื่อผ่านทุกข้อ)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const E2E = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const TEST = path.resolve(E2E, '..');
const GIFDIR = path.resolve(TEST, '..', 'evidence', 'gif');
let ok = true;
const check = (c, msg) => { console.log(`${c ? 'PASS' : 'FAIL'} ${msg}`); ok &&= !!c; };
const diff = (a, b) => [...a].filter((x) => !b.has(x));
const TC = /TC-[A-Z0-9]+-\d+/;

// 1) แผน: แถวตารางในหัวข้อ 2 ที่คอลัมน์แรกเป็นรหัส TC
const plan = fs.readFileSync(path.join(TEST, 'TEST-PLAN.md'), 'utf8');
const sec2 = plan.split('## 2. Test Case')[1].split('## 3.')[0];
const planIds = new Set([...sec2.matchAll(/^\| (TC-[A-Z0-9]+-\d+) \|/gm)].map((m) => m[1]));

// 2) สคริปต์: ชื่อ test ในผลรันจริง (results.json) · ทุกชื่อต้องขึ้นต้นด้วยรหัส TC
const res = JSON.parse(fs.readFileSync(path.join(E2E, 'reports', 'results.json'), 'utf8'));
const specs = [];
const walk = (s) => { for (const x of s.suites ?? []) walk(x); for (const sp of s.specs ?? []) specs.push(sp); };
walk(res);
const badTitles = specs.filter((s) => !/^TC-[A-Z0-9]+-\d+ /.test(s.title)).map((s) => s.title);
const runIds = specs.map((s) => s.title.split(' ')[0]);
const runSet = new Set(runIds);
const statusOf = Object.fromEntries(specs.map((s) => [s.title.split(' ')[0], s.tests?.[0]?.results?.at(-1)?.status ?? 'none']));

// 3) รายงาน: ตาราง "ผลรายข้อ" ของ TEST-REPORT.md
const repPath = path.join(TEST, 'TEST-REPORT.md');
const rep = fs.existsSync(repPath) ? fs.readFileSync(repPath, 'utf8') : '';
const repSec = rep.split('<!-- results:start -->')[1]?.split('<!-- results:end -->')[0] ?? '';
const repRows = [...repSec.matchAll(/^\| (TC-[A-Z0-9]+-\d+) \|(.*)$/gm)];
const repIds = new Set(repRows.map((m) => m[1]));
// ผลที่ใช้ตัดสิน = คอลัมน์ที่หัวตารางมีคำว่า "ใช้ตัดสิน" (ตารางมีหลายรอบ จึงอ่านเฉพาะคอลัมน์นี้)
const hdr = repSec.split('\n').find((l) => l.startsWith('| รหัส |')) ?? '';
const decCol = hdr.split('|').slice(1, -1).findIndex((c) => c.includes('ใช้ตัดสิน'));
check(decCol >= 0, `ตารางผลรายข้อมีคอลัมน์ "ใช้ตัดสิน" (ลำดับที่ ${decCol + 1})`);
const cellOf = (m) => (`| ${m[1]} |${m[2]}`).split('|').slice(1, -1)[decCol] ?? '';
const repPass = Object.fromEntries(repRows.map((m) => [m[1], /ผ่าน/.test(cellOf(m)) && !/ไม่ผ่าน/.test(cellOf(m)) ? 'passed' : 'failed']));

// 4) GIF
const gifs = fs.existsSync(GIFDIR) ? fs.readdirSync(GIFDIR).filter((f) => /^TC-.*\.gif$/.test(f)) : [];
const gifIds = new Set(gifs.map((f) => f.replace(/\.gif$/, '')));

/** อ่านหัว GIF: กว้าง สูง จำนวนเฟรม และผลรวม delay (หน่วย 1/100 วินาที) */
function gifInfo(file) {
  const b = fs.readFileSync(file);
  const w = b.readUInt16LE(6), h = b.readUInt16LE(8);
  let p = 13; if (b[10] & 0x80) p += 3 * (1 << ((b[10] & 7) + 1));
  let frames = 0, delay = 0, delays = new Set();
  const skipSub = () => { while (b[p] !== 0) p += b[p] + 1; p++; };
  while (p < b.length) {
    const t = b[p++];
    if (t === 0x21) { const label = b[p++]; if (label === 0xf9) { const d = b.readUInt16LE(p + 2); delay += d; delays.add(d); } skipSub(); }
    else if (t === 0x2c) { frames++; const flags = b[p + 8]; p += 9; if (flags & 0x80) p += 3 * (1 << ((flags & 7) + 1)); p++; skipSub(); }
    else if (t === 0x3b) break; else break;
  }
  return { w, h, frames, sec: delay / 100, delays: [...delays], bytes: b.length };
}

console.log(`แผน ${planIds.size} · สคริปต์ (ผลรัน) ${runIds.length} · รายงาน ${repIds.size} · GIF ${gifIds.size}`);
check(planIds.size > 0, `แผนมี TC ${planIds.size} ข้อ`);
check(!badTitles.length, `ชื่อ test ทุกข้อขึ้นต้นด้วยรหัส TC (ไม่ตรง: ${badTitles.join(', ')})`);
check(runIds.length === runSet.size, `รหัส TC ในสคริปต์ไม่ซ้ำ (${runIds.length} ชื่อ · ${runSet.size} รหัส)`);
check(!diff(planIds, runSet).length && !diff(runSet, planIds).length, `แผน = สคริปต์ (แผนมีแต่สคริปต์ไม่มี: ${diff(planIds, runSet)} · สคริปต์มีแต่แผนไม่มี: ${diff(runSet, planIds)})`);
check(!diff(planIds, repIds).length && !diff(repIds, planIds).length, `แผน = รายงาน (ขาดในรายงาน: ${diff(planIds, repIds)} · เกิน: ${diff(repIds, planIds)})`);
check(!diff(planIds, gifIds).length && !diff(gifIds, planIds).length, `แผน = GIF (ขาด GIF: ${diff(planIds, gifIds)} · GIF เกิน: ${diff(gifIds, planIds)})`);
const mism = [...repIds].filter((id) => statusOf[id] && repPass[id] !== statusOf[id]);
check(!mism.length, `ผลผ่าน/ไม่ผ่านในรายงานตรงกับ results.json (ไม่ตรง: ${mism})`);
const nRunPass = Object.values(statusOf).filter((s) => s === 'passed').length;
const nRepPass = Object.values(repPass).filter((s) => s === 'passed').length;
check(nRunPass === nRepPass, `จำนวนผ่าน: results.json ${nRunPass} · รายงาน ${nRepPass}`);
let total = 0; const badGif = [];
for (const f of gifs) {
  const i = gifInfo(path.join(GIFDIR, f)); total += i.bytes;
  const fps = i.frames / Math.max(i.sec, 0.01);
  if (i.w !== 960 || i.sec > 20 || i.bytes > 3 * 1024 * 1024 || Math.abs(fps - 10) > 0.6 || i.frames < 10) badGif.push(`${f}(w${i.w} ${i.sec}s ${i.frames}f ${(i.bytes / 1048576).toFixed(2)}MB)`);
}
check(!badGif.length, `GIF ทุกไฟล์ กว้าง 960 · 10 fps · ≤ 20 วินาที · ≤ 3 MB · ≥ 1 วินาที (ไม่ผ่าน: ${badGif.join(' ')})`);
check(total <= 60 * 1024 * 1024, `GIF ของ TC รวม ${(total / 1048576).toFixed(2)} MB ≤ 60 MB`);
console.log(ok ? '\nสรุป: ผ่านทุกข้อ' : '\nสรุป: มีข้อที่ไม่ผ่าน');
process.exit(ok ? 0 : 1);
