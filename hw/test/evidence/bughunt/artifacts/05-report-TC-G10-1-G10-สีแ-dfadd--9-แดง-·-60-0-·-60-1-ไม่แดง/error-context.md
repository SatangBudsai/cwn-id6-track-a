# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: 05-report.spec.ts >> TC-G10-1 G10 สีแดงต่ำกว่า 60.0: 59.9 แดง · 60.0 · 60.1 ไม่แดง
- Location: tests/05-report.spec.ts:139:1

# Error details

```
Error: 82 ÷ 137 → rate · alert

expect(received).toEqual(expected) // deep equality

- Expected  - 1
+ Received  + 1

  Array [
-   "59.9",
+   "0.0",
    "red",
  ]
```

```
Error: 3 ÷ 5 → rate · alert

expect(received).toEqual(expected) // deep equality

- Expected  - 2
+ Received  + 2

  Array [
-   "60.0",
-   "none",
+   "0.0",
+   "red",
  ]
```

```
Error: 83 ÷ 138 → rate · alert

expect(received).toEqual(expected) // deep equality

- Expected  - 2
+ Received  + 2

  Array [
-   "60.1",
-   "none",
+   "0.0",
+   "red",
  ]
```

# Page snapshot

```yaml
- generic [active] [ref=f5e1]:
  - generic [ref=f5e2]:
    - banner [ref=f5e3]:
      - generic [ref=f5e4]: CoolerCheck
      - navigation "เมนูหลัก" [ref=f5e6]:
        - link "ผล" [ref=f5e7] [cursor=pointer]:
          - /url: /results
        - link "รายงานรายวัน" [ref=f5e8] [cursor=pointer]:
          - /url: ""
      - generic [ref=f5e9]:
        - generic [ref=f5e10]: reviewer1 · ผู้ตรวจทาน · ทุกหน่วยงาน
        - button "ออกจากระบบ" [ref=f5e11] [cursor=pointer]
    - main [ref=f5e12]:
      - heading "รายงานรายวัน" [level=1] [ref=f5e13]
      - generic [ref=f5e14]:
        - generic [ref=f5e15]: วันที่ (เวลาไทย)
        - textbox "วันที่ (เวลาไทย)" [ref=f5e16]: 2026-12-21
        - link "⬇ ดาวน์โหลด CSV" [ref=f5e17] [cursor=pointer]:
          - /url: /api/report.csv?date=2026-12-21
        - generic [ref=f5e18]: แสดงวันที่ 2026-12-21
      - table [ref=f5e20]:
        - rowgroup [ref=f5e21]:
          - row [ref=f5e22]:
            - columnheader "หน่วยงาน" [ref=f5e23]
            - columnheader "รวม" [ref=f5e24]
            - columnheader "OK ปกติ" [ref=f5e25]
            - columnheader "WARN เตือน" [ref=f5e26]
            - columnheader "ALERT เร่งด่วน" [ref=f5e27]
            - columnheader "INVALID ใช้ไม่ได้" [ref=f5e28]
            - columnheader "ERROR ไม่สำเร็จ" [ref=f5e29]
            - columnheader "อัตราปกติ" [ref=f5e30]
        - rowgroup [ref=f5e31]:
          - row [ref=f5e32]:
            - cell [ref=f5e33]:
              - strong [ref=f5e34]: U1
            - cell "138" [ref=f5e35]
            - cell "0" [ref=f5e36]
            - cell "138" [ref=f5e37]
            - cell "0" [ref=f5e38]
            - cell "0" [ref=f5e39]
            - cell "0" [ref=f5e40]
            - cell "▲ 0.0% · ต่ำกว่าเกณฑ์ 60.0%" [ref=f5e41]
          - row [ref=f5e43]:
            - cell [ref=f5e44]:
              - strong [ref=f5e45]: U2
            - cell "0" [ref=f5e46]
            - cell "0" [ref=f5e47]
            - cell "0" [ref=f5e48]
            - cell "0" [ref=f5e49]
            - cell "0" [ref=f5e50]
            - cell "0" [ref=f5e51]
            - cell "NA · ยังไม่มีข้อมูล" [ref=f5e52]
      - paragraph [ref=f5e54]: รวม = OK + WARN + ALERT + INVALID + ERROR (ไม่นับรายการที่ยังรอคิวหรือกำลังประมวลผล) · อัตราปกติ = OK ÷ (OK + WARN + ALERT) × 100 ใช้สถานะหลังแก้ผล
    - contentinfo [ref=f5e55]:
      - generic [ref=f5e56]: hw-6a-6ne9uh
      - generic [ref=f5e57]: AI_MODE=mock
      - generic [ref=f5e58]: commit b26a726
      - time [ref=f5e59]: 2026-12-20 21:08:09 UTC
  - alert [ref=f5e60]
  - generic: TC-G10-1 · สรุปผล (ไม่ผ่าน)
  - generic:
    - generic: ✘ ไม่ผ่าน · TC-G10-1 · ตรวจ 4/7 ข้อ
    - generic: "Error: 82 ÷ 137 → rate · alert | Error: 3 ÷ 5 → rate · alert | Error: 83 ÷ 138 → rate · alert"
    - generic: "✘ 82 ÷ 137 → rate · alert: [\"0.0\",\"red\"] (คาด [\"59.9\",\"red\"])"
    - generic: "✔ แถวแดงมีข้อความกำกับ: U1 137 0 137 0 0 0 ▲ 0.0% · ต่ำกว่าเกณฑ์ 60.0%"
    - generic: "✘ 3 ÷ 5 → rate · alert: [\"0.0\",\"red\"] (คาด [\"60.0\",\"none\"])"
    - generic: "✘ 83 ÷ 138 → rate · alert: [\"0.0\",\"red\"] (คาด [\"60.1\",\"none\"])"
    - generic: "✔ unit alertAttr(599 · 600 · 601): [\"red\",\"none\",\"none\"]"
    - generic: "✔ unit okRateTenths(599,401,0) · (600,400,0) · (601,399,0): [599,600,601]"
    - generic: "✔ unit okRateTenths(241,161,0) → alertAttr: [600,\"none\"]"
```

# Test source

```ts
  131 |       if (items.length > k) throw new Error(`S-WAIT(${k}): มี ${items.length} รายการ เกินที่คาด`);
  132 |       await sleep(500);
  133 |     }
  134 |     throw new Error(`S-WAIT(${k}): ครบ ${timeoutMs / 1000} วินาทีแล้วยังไม่ครบ (มี ${items.length} · ค้าง ${items.filter((i) => !FINAL.has(i.status)).length})`);
  135 |   }
  136 |   async waitPendingZero(timeoutMs = 60_000) {
  137 |     const t0 = Date.now();
  138 |     while (Date.now() - t0 < timeoutMs) {
  139 |       const t = await this.telemetry();
  140 |       if (t.pending === 0) return;
  141 |       await sleep(400);
  142 |     }
  143 |     throw new Error('telemetry pending ไม่เป็น 0 ภายในเวลา');
  144 |   }
  145 |   /** S-FILL(P): หยุด Dispatcher แล้วส่งชุดปกติผ่าน API จนค้าง = P */
  146 |   async fill(P: number, prefix = 'a9_f7_s5_fill') {
  147 |     await this.pause();
  148 |     let n = 0, b = 0;
  149 |     while (n < P) {
  150 |       const k = Math.min(30, P - n);
  151 |       const files: F[] = [];
  152 |       for (let i = 0; i < k; i++) files.push({ name: `${prefix}${b}_${String(i).padStart(2, '0')}.jpg`, mimeType: 'image/jpeg', buffer: JPG });
  153 |       const user = b % 2 === 0 ? 'staff1' : 'staff2';
  154 |       const r = await this.submit(user, files);
  155 |       if (r.status !== 201) throw new Error(`S-FILL: ชุดที่ ${b + 1} ได้ ${r.status} ${JSON.stringify(r.data)}`);
  156 |       n += k; b++;
  157 |     }
  158 |     const t = await this.telemetry();
  159 |     expect(t.pending, `S-FILL(${P}) telemetry pending`).toBe(P);
  160 |   }
  161 |   /** ส่งรายการจำนวนมากโดยรอ pending = 0 ก่อนส่งชุดถัดไป (EXPLORATION O-5) */
  162 |   async bulk(user: string, files: F[]) {
  163 |     for (let i = 0; i < files.length; i += 30) {
  164 |       await this.waitPendingZero();
  165 |       const r = await this.submit(user, files.slice(i, i + 30));
  166 |       if (r.status !== 201) throw new Error(`bulk ชุดที่ ${i / 30 + 1} ได้ ${r.status} ${JSON.stringify(r.data)}`);
  167 |     }
  168 |   }
  169 | }
  170 | 
  171 | /* ------------------------------------- UI ------------------------------------- */
  172 | type Check = { name: string; actual: string; expected: string; ok: boolean };
  173 | const fmt = (v: unknown) => (typeof v === 'string' ? v : JSON.stringify(v));
  174 | 
  175 | async function paint(page: Page, tc: string, caption: string, checks: Check[], final?: { status: string; error?: string }) {
  176 |   await page.evaluate(({ tc, caption, checks, final }) => {
  177 |     const doc = document;
  178 |     if (!doc.body) return;
  179 |     let cap = doc.getElementById('cc-e2e-cap');
  180 |     if (!cap) {
  181 |       cap = doc.createElement('div'); cap.id = 'cc-e2e-cap';
  182 |       cap.setAttribute('style', 'position:fixed;left:0;right:0;top:0;z-index:2147483647;pointer-events:none;background:#1f2937;color:#fff;font:600 14px/1.35 sans-serif;padding:5px 10px;opacity:.93');
  183 |       doc.body.appendChild(cap);
  184 |     }
  185 |     cap.textContent = `${tc} · ${caption}`;
  186 |     let box = doc.getElementById('cc-e2e-checks');
  187 |     if (!box) {
  188 |       box = doc.createElement('div'); box.id = 'cc-e2e-checks';
  189 |       doc.body.appendChild(box);
  190 |     }
  191 |     const big = !!final;
  192 |     box.setAttribute('style', `position:fixed;right:6px;bottom:6px;z-index:2147483647;pointer-events:none;background:rgba(255,255,255,.96);color:#111;border:3px solid ${final ? (final.status === 'passed' ? '#15803d' : '#b91c1c') : '#374151'};border-radius:6px;padding:6px 8px;font:${big ? 13 : 12}px/1.3 sans-serif;max-width:${big ? 74 : 52}%;max-height:${big ? 84 : 46}%;overflow:hidden`);
  193 |     const list = big ? checks : checks.slice(-7);
  194 |     const esc = (s: string) => s.replace(/[&<>]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c] as string));
  195 |     let html = '';
  196 |     if (final) {
  197 |       const pass = final.status === 'passed';
  198 |       const nOk = checks.filter((c) => c.ok).length;
  199 |       html += `<div style="font-weight:700;font-size:16px;color:${pass ? '#15803d' : '#b91c1c'}">${pass ? '✔ ผ่าน' : '✘ ไม่ผ่าน'} · ${esc(tc)} · ตรวจ ${nOk}/${checks.length} ข้อ</div>`;
  200 |       if (final.error) html += `<div style="color:#b91c1c;white-space:pre-wrap">${esc(final.error.slice(0, 260))}</div>`;
  201 |     } else if (list.length) html += '<div style="font-weight:700">ผลตรวจล่าสุด</div>';
  202 |     for (const c of list) {
  203 |       html += `<div style="color:${c.ok ? '#14532d' : '#b91c1c'}">${c.ok ? '✔' : '✘'} ${esc(c.name)}: <b>${esc(c.actual)}</b>${c.ok ? '' : ` (คาด ${esc(c.expected)})`}</div>`;
  204 |     }
  205 |     box.innerHTML = html;
  206 |     box.style.display = html ? 'block' : 'none';
  207 |   }, { tc, caption, checks, final }).catch(() => undefined);
  208 | }
  209 | 
  210 | export class UI {
  211 |   caption = 'เริ่ม';
  212 |   checks: Check[] = [];
  213 |   waits: [number, number][] = [];
  214 |   constructor(public page: Page, public api: Api, public tc: string, public t0: number) {
  215 |     page.on('load', () => { void paint(page, tc, this.caption, this.checks); });
  216 |   }
  217 |   rel() { return (Date.now() - this.t0) / 1000; }
  218 |   async say(text: string) { this.caption = text; await paint(this.page, this.tc, this.caption, this.checks); }
  219 |   async hold(ms = 900) { await this.page.waitForTimeout(ms); }
  220 | 
  221 |   /** ช่วงรอที่ไม่มีอะไรเปลี่ยนบนจอ → GIF เร่งเฉพาะช่วงนี้ */
  222 |   async waitPhase<T>(label: string, fn: () => Promise<T>): Promise<T> {
  223 |     await this.say(`⏳ ${label}`);
  224 |     const a = this.rel();
  225 |     try { return await fn(); } finally { this.waits.push([a, this.rel()]); }
  226 |   }
  227 | 
  228 |   check(name: string, actual: unknown, expected: unknown) {
  229 |     const ok = JSON.stringify(actual) === JSON.stringify(expected);
  230 |     this.checks.push({ name, actual: fmt(actual), expected: fmt(expected), ok });
> 231 |     expect.soft(actual, name).toEqual(expected);
      |                               ^ Error: 83 ÷ 138 → rate · alert
  232 |     void paint(this.page, this.tc, this.caption, this.checks);
  233 |     return ok;
  234 |   }
  235 |   ok(name: string, cond: boolean, actual: unknown, expected: string) {
  236 |     this.checks.push({ name, actual: fmt(actual), expected, ok: !!cond });
  237 |     expect.soft(cond, `${name}: ได้ ${fmt(actual)} คาด ${expected}`).toBe(true);
  238 |     void paint(this.page, this.tc, this.caption, this.checks);
  239 |     return !!cond;
  240 |   }
  241 | 
  242 |   async focus(loc: Locator) {
  243 |     await loc.first().scrollIntoViewIfNeeded().catch(() => undefined);
  244 |     await loc.first().evaluate((el: HTMLElement) => { el.style.outline = '4px solid #f59e0b'; el.style.outlineOffset = '-2px'; }).catch(() => undefined);
  245 |   }
  246 | 
  247 |   /** S-LOGIN(u) ผ่านหน้าเว็บ */
  248 |   async login(user: string, password = PASS) {
  249 |     await this.page.context().clearCookies();
  250 |     await this.page.goto('/login');
  251 |     await this.say(`ล็อกอิน ${user}`);
  252 |     await this.page.getByTestId('login-username').fill(user);
  253 |     await this.page.getByTestId('login-password').fill(password);
  254 |     await this.page.getByTestId('login-submit').click();
  255 |     if (password === PASS) await this.page.waitForURL((u) => !u.pathname.startsWith('/login'));
  256 |   }
  257 | 
  258 |   /** S-SUBMIT ผ่านหน้า /submit (ต้องล็อกอินเป็นผู้ส่งงานแล้ว) */
  259 |   async submit(files: F[], urgent = false, label = '') {
  260 |     const page = this.page;
  261 |     if (!page.url().includes('/submit')) await page.goto('/submit');
  262 |     await this.say(`ส่ง ${files.length} ไฟล์${urgent ? ' (ด่วน)' : ''} ${label}`);
  263 |     await page.getByTestId('submit-files').setInputFiles(files);
  264 |     const box = page.getByTestId('submit-urgent');
  265 |     if (urgent) await box.check(); else await box.uncheck();
  266 |     const rp = page.waitForResponse((r) => r.url().includes('/api/submit') && r.request().method() === 'POST');
  267 |     await page.getByTestId('submit-send').click();
  268 |     const r = await rp;
  269 |     const status = r.status();
  270 |     const headers = r.headers();
  271 |     let error = '';
  272 |     if (status !== 201) {
  273 |       await expect(page.getByTestId('submit-error')).toBeVisible();
  274 |       error = (await page.getByTestId('submit-error').innerText()).trim();
  275 |     } else {
  276 |       await expect(page.getByTestId('submit-ok')).toBeVisible();
  277 |     }
  278 |     return { status, headers, error };
  279 |   }
  280 | 
  281 |   row(name: string) { return this.page.locator(`[data-testid="result-row"][data-item="${name}"]`); }
  282 |   rows() { return this.page.getByTestId('result-row'); }
  283 |   async attrs(loc: Locator) {
  284 |     return loc.first().evaluate((el: HTMLElement) => ({ ...el.dataset, text: el.innerText.replace(/\s+/g, ' ') }));
  285 |   }
  286 |   /** เปิด /results แล้วรอให้มีแถวครบ k */
  287 |   async results(k?: number, settled = true) {
  288 |     if (!this.page.url().endsWith('/results')) await this.page.goto('/results');
  289 |     if (k !== undefined) await expect(this.rows()).toHaveCount(k, { timeout: 15_000 });
  290 |     // หน้า /results อัปเดตเองทุก 1 วินาที → รอให้หน้าตามทัน API (ไม่มีแถว QUEUED/PROCESSING) ก่อนอ่านค่า
  291 |     if (settled) await expect(this.page.locator('[data-testid="result-row"][data-status="QUEUED"], [data-testid="result-row"][data-status="PROCESSING"]')).toHaveCount(0, { timeout: 15_000 });
  292 |     await this.page.waitForTimeout(400);
  293 |   }
  294 |   async reportRows() {
  295 |     return this.page.getByTestId('report-row').evaluateAll((rs) => rs.map((r) => ({ ...(r as HTMLElement).dataset, text: (r as HTMLElement).innerText.replace(/\s+/g, ' ') })));
  296 |   }
  297 |   async reportRow(unit: string): Promise<Record<string, string>> {
  298 |     const rows = await this.reportRows();
  299 |     return (rows.find((r) => r.unit === unit) ?? {}) as Record<string, string>;
  300 |   }
  301 | }
  302 | 
  303 | /* ---------------------------------- fixtures ---------------------------------- */
  304 | export const test = base.extend<{ api: Api; ui: UI }>({
  305 |   api: async ({}, use) => {
  306 |     const api = new Api();
  307 |     const h = await api.req(null, 'GET', '/api/health');
  308 |     if (h.status !== 200) throw new Error(`Suspension: /api/health → ${h.status}`);
  309 |     await use(api);
  310 |     await api.resume().catch(() => undefined); // ความเสี่ยงหัวข้อ 5: Dispatcher ค้างหยุด
  311 |   },
  312 |   ui: async ({ page, api }, use, testInfo: TestInfo) => {
  313 |     const t0 = Date.now();
  314 |     const tc = testInfo.title.split(' ')[0];
  315 |     await page.goto('/login');
  316 |     const ui = new UI(page, api, tc, t0);
  317 |     await ui.say(testInfo.title.slice(tc.length + 1));
  318 |     await use(ui);
  319 |     // ตารางผลตรวจสุดท้ายบนหน้าเว็บ (เห็นใน GIF ทั้งข้อที่ผ่านและไม่ผ่าน)
  320 |     const status = testInfo.errors.length || (testInfo.status && testInfo.status !== 'passed') ? 'failed' : 'passed';
  321 |     const error = testInfo.errors.map((e) => (e.message ?? '').replace(/\u001b\[[0-9;]*m/g, '').split('\n')[0]).filter(Boolean).join(' | ');
  322 |     await paint(page, tc, status === 'passed' ? 'สรุปผล' : 'สรุปผล (ไม่ผ่าน)', ui.checks, { status, error });
  323 |     await page.waitForTimeout(2500);
  324 |     fs.mkdirSync(RUNS_DIR, { recursive: true });
  325 |     const video = page.video() ? await page.video()!.path() : null;
  326 |     fs.writeFileSync(path.join(RUNS_DIR, `${tc}.json`), JSON.stringify({
  327 |       tc, title: testInfo.title, status, error, t0, outputDir: testInfo.outputDir, end: (Date.now() - t0) / 1000, waits: ui.waits, video,
  328 |       checks: ui.checks, finishedAt: new Date().toISOString(),
  329 |     }, null, 1));
  330 |   },
  331 | });
```