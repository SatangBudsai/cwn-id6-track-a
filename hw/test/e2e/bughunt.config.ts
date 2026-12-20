import base from './playwright.config';
import { defineConfig } from '@playwright/test';
import path from 'node:path';

// D5: ใช้ชุดทดสอบเดิมทั้งชุด แต่เก็บผลลง test/evidence/bughunt/ (ไม่เขียนทับ reports/ หรือ GIF เดิม)
const OUT = path.resolve(__dirname, '..', 'evidence', 'bughunt');
export default defineConfig({
  ...base,
  outputDir: path.join(OUT, 'artifacts'),
  reporter: [['list'], ['json', { outputFile: path.join(OUT, 'results-bug1.json') }]],
  use: { ...base.use, screenshot: 'on' },
});
