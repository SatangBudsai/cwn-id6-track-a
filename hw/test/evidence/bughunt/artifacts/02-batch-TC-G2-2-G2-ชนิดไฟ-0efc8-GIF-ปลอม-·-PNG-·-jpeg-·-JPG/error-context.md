# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: 02-batch.spec.ts >> TC-G2-2 G2 ชนิดไฟล์ txt · GIF ปลอม · PNG · .jpeg · .JPG
- Location: tests/02-batch.spec.ts:65:1

# Error details

```
Error: สถานะ a8_f6_s6.png

expect(received).toEqual(expected) // deep equality

Expected: "OK"
Received: "WARN"
```

# Page snapshot

```yaml
- generic [active] [ref=f3e1]:
  - generic [ref=f3e2]:
    - banner [ref=f3e3]:
      - generic [ref=f3e4]: CoolerCheck
      - navigation "เมนูหลัก" [ref=f3e6]:
        - link "ส่งงาน" [ref=f3e7] [cursor=pointer]:
          - /url: /submit
        - link "ผล" [ref=f3e8] [cursor=pointer]:
          - /url: ""
      - generic [ref=f3e9]:
        - generic [ref=f3e10]: staff1 · ผู้ส่งงาน · U1
        - button "ออกจากระบบ" [ref=f3e11] [cursor=pointer]
    - main [ref=f3e12]:
      - heading "ผลการนับขวด · หน่วยงาน U1" [level=1] [ref=f3e13]
      - generic [ref=f3e14]:
        - generic [ref=f3e15]:
          - text: ทั้งหมด
          - strong [ref=f3e16]: "3"
          - text: รายการ
        - generic [ref=f3e17]:
          - text: "! WARN · เตือน"
          - strong [ref=f3e18]: "3"
        - generic [ref=f3e19]:
          - text: "ขวดรวม: โคคา-โคล่า"
          - strong [ref=f3e20]: "24"
          - text: · แฟนต้า
          - strong [ref=f3e21]: "18"
          - text: · สไปรท์
          - strong [ref=f3e22]: "18"
          - text: · รวม
          - strong [ref=f3e23]: "60"
        - generic [ref=f3e24]:
          - text: ● อัปเดตอัตโนมัติทุก 1 วินาที
          - generic [ref=f3e25]: · ล่าสุด 21/12/2569 04:05:41
      - table [ref=f3e27]:
        - rowgroup [ref=f3e28]:
          - row [ref=f3e29]:
            - columnheader "รายการ" [ref=f3e30]
            - columnheader "สถานะ" [ref=f3e31]
            - columnheader "โคคา-โคล่า" [ref=f3e32]
            - columnheader "แฟนต้า" [ref=f3e33]
            - columnheader "สไปรท์" [ref=f3e34]
            - columnheader "รวม" [ref=f3e35]
            - columnheader "ลำดับ · ครั้งที่ส่ง" [ref=f3e36]
            - columnheader "upstream · request id" [ref=f3e37]
            - columnheader "จัดการ" [ref=f3e38]
        - rowgroup [ref=f3e39]:
          - row [ref=f3e40]:
            - cell "a8_f6_s6_y.JPG U1 · ส่งเมื่อ 21/12/2569 04:05:38 · ชุด 2" [ref=f3e41]:
              - generic [ref=f3e42]: a8_f6_s6_y.JPG
              - generic [ref=f3e43]: U1 · ส่งเมื่อ 21/12/2569 04:05:38 · ชุด 2
            - cell [ref=f3e44]:
              - generic "เตือน" [ref=f3e45]:
                - generic [aria-hidden] [ref=f3e46]: "!"
                - text: WARN · เตือน
            - cell "8" [ref=f3e47]
            - cell "6" [ref=f3e48]
            - cell "6" [ref=f3e49]
            - cell [ref=f3e50]:
              - strong [ref=f3e51]: "20"
            - cell "#3 · ส่ง 1/3 ครั้ง" [ref=f3e52]
            - cell "172.19.0.2:8000 · fc979bda3834a3205887f421a3e0b59a" [ref=f3e53]
            - cell [ref=f3e55]
          - row [ref=f3e56]:
            - cell "a8_f6_s6_x.jpeg U1 · ส่งเมื่อ 21/12/2569 04:05:38 · ชุด 2" [ref=f3e57]:
              - generic [ref=f3e58]: a8_f6_s6_x.jpeg
              - generic [ref=f3e59]: U1 · ส่งเมื่อ 21/12/2569 04:05:38 · ชุด 2
            - cell [ref=f3e60]:
              - generic "เตือน" [ref=f3e61]:
                - generic [aria-hidden] [ref=f3e62]: "!"
                - text: WARN · เตือน
            - cell "8" [ref=f3e63]
            - cell "6" [ref=f3e64]
            - cell "6" [ref=f3e65]
            - cell [ref=f3e66]:
              - strong [ref=f3e67]: "20"
            - cell "#2 · ส่ง 1/3 ครั้ง" [ref=f3e68]
            - cell "172.19.0.2:8000 · 13faa7f144d08af13d7fb1e5b5937c46" [ref=f3e69]
            - cell [ref=f3e71]
          - row [ref=f3e72]:
            - cell "a8_f6_s6.png U1 · ส่งเมื่อ 21/12/2569 04:05:37 · ชุด 1" [ref=f3e73]:
              - generic [ref=f3e74]: a8_f6_s6.png
              - generic [ref=f3e75]: U1 · ส่งเมื่อ 21/12/2569 04:05:37 · ชุด 1
            - cell [ref=f3e76]:
              - generic "เตือน" [ref=f3e77]:
                - generic [aria-hidden] [ref=f3e78]: "!"
                - text: WARN · เตือน
            - cell "8" [ref=f3e79]
            - cell "6" [ref=f3e80]
            - cell "6" [ref=f3e81]
            - cell [ref=f3e82]:
              - strong [ref=f3e83]: "20"
            - cell "#1 · ส่ง 1/3 ครั้ง" [ref=f3e84]
            - cell "172.19.0.3:8000 · 0768181e052584917c26b37594b920c1" [ref=f3e85]
            - cell [ref=f3e87]
    - contentinfo [ref=f3e88]:
      - generic [ref=f3e89]: hw-6a-6ne9uh
      - generic [ref=f3e90]: AI_MODE=mock
      - generic [ref=f3e91]: commit b26a726
      - time [ref=f3e92]: 2026-12-20 21:05:41 UTC
  - generic: TC-G2-2 · สรุปผล (ไม่ผ่าน)
  - generic:
    - generic: ✘ ไม่ผ่าน · TC-G2-2 · ตรวจ 6/7 ข้อ
    - generic: "Error: สถานะ a8_f6_s6.png"
    - generic: "✔ A note.txt + jpg 2 → 4xx: 422 ✕ [G2] ไฟล์ note.txt ไม่ใช่ JPG หรือ PNG"
    - generic: "✔ B fake.jpg (GIF89a) → 4xx: 422 ✕ [G2] ไฟล์ fake.jpg เป็น GIF ไม่ใช่ JPG"
    - generic: "✔ C a8_f6_s6.png → HTTP: 201"
    - generic: "✔ D .jpeg + .JPG → HTTP: 201"
    - generic: "✔ จำนวน result-row: 3"
    - generic: "✘ สถานะ a8_f6_s6.png: WARN (คาด OK)"
    - generic: "✔ แถวของชุด A/B (a9_f7_s5_1 · _3): 0"
  - alert [ref=f3e93]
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
      |                               ^ Error: สถานะ a8_f6_s6.png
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