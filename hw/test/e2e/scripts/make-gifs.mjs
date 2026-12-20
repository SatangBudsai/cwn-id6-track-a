#!/usr/bin/env node
// แปลงวิดีโอของแต่ละ TC (Playwright video.webm) เป็น hw/evidence/gif/<TC>.gif ด้วย ffmpeg-static
// กติกา: 10 fps · กว้าง 960 px · ≤ 3 MB · ยาว ≤ 20 วินาที · รวมทุกไฟล์ ≤ 60 MB
// ย่อเวลาได้เฉพาะ "ช่วงรอ" ที่สคริปต์ทดสอบบันทึกไว้ (runs/<TC>.json → waits) ช่วงที่มีการกดหรือผลบนจอเล่นความเร็วจริง
// ใช้: node scripts/make-gifs.mjs [TC-…] [TC-…]
import ffmpeg from 'ffmpeg-static';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const E2E = path.resolve(HERE, '..');
const RUNS = path.join(E2E, 'runs');
const OUT = path.resolve(E2E, '..', '..', 'evidence', 'gif');
const TMP = path.join(E2E, 'test-results', '_frames');
const FPS = 10, WIDTH = 960, MAX_FRAMES = 200, MAX_BYTES = 3 * 1024 * 1024;
const WAIT_KEEP = 1.0; // ช่วงรอแต่ละช่วงย่อเหลือไม่เกิน 1 วินาที (ถ้ายังยาวเกินจะลดเหลือ 0.5 และ 0.3)

fs.mkdirSync(OUT, { recursive: true });
const only = process.argv.slice(2);
const metas = fs.readdirSync(RUNS).filter((f) => f.endsWith('.json')).map((f) => JSON.parse(fs.readFileSync(path.join(RUNS, f), 'utf8')))
  .filter((m) => !only.length || only.includes(m.tc));

function findVideo(m) {
  const cand = [m.outputDir && path.join(m.outputDir, 'video.webm'), m.video].filter(Boolean);
  for (const c of cand) if (fs.existsSync(c)) return c;
  return null;
}

/** เลือกเฟรม (index ที่ 10 fps) : ช่วงปกติเก็บทุกเฟรม · ช่วงรอสุ่มเก็บแบบห่างเท่ากันให้เหลือ keep วินาที */
function pickFrames(total, waits, keep) {
  const inWait = (t) => waits.findIndex(([a, b]) => t >= a && t < b);
  const picked = [];
  const waitBuckets = new Map();
  for (let i = 0; i < total; i++) {
    const t = i / FPS, w = inWait(t);
    if (w < 0) { picked.push(i); continue; }
    if (!waitBuckets.has(w)) waitBuckets.set(w, []);
    waitBuckets.get(w).push(i);
  }
  for (const [, idxs] of waitBuckets) {
    const k = Math.max(1, Math.min(idxs.length, Math.round(keep * FPS)));
    for (let j = 0; j < k; j++) picked.push(idxs[Math.floor((j * idxs.length) / k)]);
  }
  return [...new Set(picked)].sort((a, b) => a - b);
}

const report = [];
for (const m of metas.sort((a, b) => a.tc.localeCompare(b.tc))) {
  const video = findVideo(m);
  if (!video) { report.push({ tc: m.tc, error: 'ไม่พบวิดีโอ' }); console.log(`✘ ${m.tc}: ไม่พบวิดีโอ`); continue; }
  const dir = path.join(TMP, m.tc);
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  // 1) แตกเฟรม 10 fps กว้าง 960
  // mpdecimate ตัดเฟรมที่ต่างกันแค่สัญญาณรบกวนของวิดีโอ แล้ว fps=10 เติมเฟรมเดิมกลับ → เวลาไม่เปลี่ยน แต่ GIF เล็กลง
  execFileSync(ffmpeg, ['-v', 'error', '-i', video, '-vf', `fps=${FPS},scale=${WIDTH}:-2:flags=lanczos,mpdecimate=hi=64*30:lo=64*12:frac=0.5,fps=${FPS}`, '-fps_mode', 'cfr', path.join(dir, 'f%05d.png')]);
  const frames = fs.readdirSync(dir).filter((f) => f.startsWith('f')).sort();
  const total = frames.length;
  const waitSec = m.waits.reduce((s, [a, b]) => s + (b - a), 0);
  let mode = 'จริง', picked = pickFrames(total, m.waits, WAIT_KEEP);
  for (const keep of [0.5, 0.3]) if (picked.length > MAX_FRAMES) { picked = pickFrames(total, m.waits, keep); mode = `ช่วงรอเหลือ ${keep} วินาที`; }
  if (picked.length <= MAX_FRAMES && m.waits.length) mode = picked.length < total ? 'เร่งเฉพาะช่วงรอ' : 'จริง';
  let uniform = 1;
  if (picked.length > MAX_FRAMES) { // ช่วงที่ไม่ใช่ช่วงรอยาวเกิน 20 วินาที → ต้องเร่งทั้งคลิป (บันทึกไว้ในรายงาน)
    uniform = picked.length / MAX_FRAMES;
    picked = Array.from({ length: MAX_FRAMES }, (_, j) => picked[Math.floor(j * uniform)]);
    mode = `เร่งทั้งคลิป ×${uniform.toFixed(2)} (ช่วงที่ไม่ใช่ช่วงรอยาวเกิน 20 วินาที)`;
  }
  // 2) เขียนรายการเฟรมที่เลือกเป็นลำดับใหม่
  const seqDir = path.join(dir, 'seq'); fs.mkdirSync(seqDir);
  picked.forEach((i, j) => fs.linkSync(path.join(dir, frames[i]), path.join(seqDir, `s${String(j).padStart(5, '0')}.png`)));
  // 3) palette + GIF · ถ้าเกิน 3 MB ลดจำนวนสี
  const gif = path.join(OUT, `${m.tc}.gif`);
  let colors = 0, size = 0;
  for (const c of [64, 48, 32]) {
    execFileSync(ffmpeg, ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(seqDir, 's%05d.png'), '-vf',
      `split[a][b];[a]palettegen=max_colors=${c}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`,
      '-r', String(FPS), '-loop', '0', gif]);
    size = fs.statSync(gif).size; colors = c;
    if (size <= MAX_BYTES) break;
  }
  const dur = picked.length / FPS;
  const r = { tc: m.tc, status: m.status, srcSec: +(total / FPS).toFixed(1), waitSec: +waitSec.toFixed(1), gifSec: +dur.toFixed(1), frames: picked.length, sizeKB: Math.round(size / 1024), colors, mode, uniform: +uniform.toFixed(2) };
  report.push(r);
  console.log(`${size <= MAX_BYTES && dur <= 20 ? '✔' : '✘'} ${m.tc}: วิดีโอ ${r.srcSec}s (รอ ${r.waitSec}s) → GIF ${r.gifSec}s ${r.frames} เฟรม ${r.sizeKB} KB สี ${colors} · ${mode}`);
  fs.rmSync(dir, { recursive: true, force: true });
}
const all = fs.readdirSync(OUT).filter((f) => /^TC-.*\.gif$/.test(f)).reduce((s, f) => s + fs.statSync(path.join(OUT, f)).size, 0);
console.log(`รวม GIF ของ TC ทั้งหมด ${(all / 1024 / 1024).toFixed(2)} MB (เพดาน 60 MB)`);
const repPath = path.join(E2E, 'reports', 'gif-report.json');
fs.mkdirSync(path.dirname(repPath), { recursive: true });
let prev = {}; try { prev = Object.fromEntries(JSON.parse(fs.readFileSync(repPath, 'utf8')).map((r) => [r.tc, r])); } catch { /* ใหม่ */ }
for (const r of report) prev[r.tc] = r;
fs.writeFileSync(repPath, JSON.stringify(Object.values(prev).sort((a, b) => a.tc.localeCompare(b.tc)), null, 1));
