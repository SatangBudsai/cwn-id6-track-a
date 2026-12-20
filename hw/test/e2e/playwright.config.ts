import { defineConfig } from '@playwright/test';

// ค่าทั้งหมดอ่านจาก env (TEST-PLAN หัวข้อ 1 · PR-21)
//   BASE            URL ของเว็บโหมดจำลอง (ค่าตั้งต้น http://127.0.0.1:3430)
//   COMPOSE_PROJECT ชื่อ docker compose project ของเว็บที่ทดสอบ (ใช้กับ -p ทุกคำสั่ง docker)
//   CHROME_PATH     chromium ที่ติดตั้งในเครื่อง (ค่าตั้งต้น /ms-playwright/chromium-1255/...)
const BASE = (process.env.BASE ?? 'http://127.0.0.1:3430').replace(/\/$/, '');
const CHROME = process.env.CHROME_PATH ?? '/ms-playwright/chromium-1255/chrome-linux64/chrome';

export default defineConfig({
  testDir: './tests',
  // PR-04: ทุก TC ใช้สภาพกลางร่วมกัน (reset · หยุด Dispatcher · หยุด mock-ai-1 · log NGINX) → รันทีละข้อเท่านั้น
  workers: 1,
  fullyParallel: false,
  retries: 0,
  timeout: 360_000,
  expect: { timeout: 10_000 },
  outputDir: './test-results',
  reporter: [['list'], ['json', { outputFile: 'reports/results.json' }]],
  use: {
    baseURL: BASE,
    viewport: { width: 960, height: 600 },
    video: { mode: 'on', size: { width: 960, height: 600 } },
    acceptDownloads: true,
    locale: 'th-TH',
    timezoneId: 'Asia/Bangkok',
    launchOptions: { executablePath: CHROME, args: ['--no-sandbox'] },
  },
});
