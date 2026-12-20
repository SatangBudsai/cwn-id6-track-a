import base from './playwright.config';
import { defineConfig } from '@playwright/test';
import path from 'node:path';

// D5: รันข้อที่จับบั๊กซ้ำหลังเปิดกลับเป็น BUG_MODE=0
const OUT = path.resolve(__dirname, '..', 'evidence', 'bughunt');
export default defineConfig({
  ...base,
  outputDir: path.join(OUT, 'artifacts-bug0'),
  reporter: [['list'], ['json', { outputFile: path.join(OUT, 'results-bug0.json') }]],
  use: { ...base.use, screenshot: 'on' },
});
