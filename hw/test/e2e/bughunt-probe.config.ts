import base from './playwright.config';
import { defineConfig } from '@playwright/test';
import path from 'node:path';
// D5 (เสริม): รันข้อที่ใช้รูป T=20 เป็น "OK" ซ้ำ โดยเปลี่ยนเป็นรูป T=21 เพื่อแยกบั๊ก R1 ออกจากกติกา G8–G11
const OUT = path.resolve(__dirname, '..', 'evidence', 'bughunt');
export default defineConfig({
  ...base,
  testDir: './probe-tests',
  outputDir: path.join(OUT, 'artifacts-probe'),
  reporter: [['list'], ['json', { outputFile: path.join(OUT, 'results-probe-t21.json') }]],
  use: { ...base.use, screenshot: 'on' },
});
