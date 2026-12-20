# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: 04-override.spec.ts >> TC-G8-3 G8 ตัวเลือกสถานะ 4 ค่า · ห้ามแก้เป็น ERROR · ห้ามแก้รายการ ERROR และ QUEUED
- Location: tests/04-override.spec.ts:79:1

# Error details

```
Error: สถานะ a8_f6_s6 ยัง

expect(received).toEqual(expected) // deep equality

Expected: "OK"
Received: "WARN"
```

# Page snapshot

```yaml
- generic [active] [ref=f5e1]:
  - generic [ref=f5e2]:
    - banner [ref=f5e3]:
      - generic [ref=f5e4]: CoolerCheck
      - navigation "เมนูหลัก" [ref=f5e6]:
        - link "ผล" [ref=f5e7] [cursor=pointer]:
          - /url: ""
        - link "รายงานรายวัน" [ref=f5e8] [cursor=pointer]:
          - /url: /report
      - generic [ref=f5e9]:
        - generic [ref=f5e10]: reviewer1 · ผู้ตรวจทาน · ทุกหน่วยงาน
        - button "ออกจากระบบ" [ref=f5e11] [cursor=pointer]
    - main [ref=f5e12]:
      - heading "ผลการนับขวด · ทุกหน่วยงาน" [level=1] [ref=f5e13]
      - generic [ref=f5e14]:
        - generic [ref=f5e15]:
          - text: ทั้งหมด
          - strong [ref=f5e16]: "3"
          - text: รายการ
        - generic [ref=f5e17]:
          - text: "! WARN · เตือน"
          - strong [ref=f5e18]: "2"
        - generic [ref=f5e19]:
          - text: ⚠ ERROR · ประมวลผลไม่สำเร็จ
          - strong [ref=f5e20]: "1"
        - generic [ref=f5e21]:
          - text: "ขวดรวม: โคคา-โคล่า"
          - strong [ref=f5e22]: "16"
          - text: · แฟนต้า
          - strong [ref=f5e23]: "12"
          - text: · สไปรท์
          - strong [ref=f5e24]: "12"
          - text: · รวม
          - strong [ref=f5e25]: "40"
        - generic [ref=f5e26]:
          - text: ● อัปเดตอัตโนมัติทุก 1 วินาที
          - generic [ref=f5e27]: · ล่าสุด 21/12/2569 04:07:03
      - table [ref=f5e29]:
        - rowgroup [ref=f5e30]:
          - row [ref=f5e31]:
            - columnheader "รายการ" [ref=f5e32]
            - columnheader "สถานะ" [ref=f5e33]
            - columnheader "โคคา-โคล่า" [ref=f5e34]
            - columnheader "แฟนต้า" [ref=f5e35]
            - columnheader "สไปรท์" [ref=f5e36]
            - columnheader "รวม" [ref=f5e37]
            - columnheader "ลำดับ · ครั้งที่ส่ง" [ref=f5e38]
            - columnheader "upstream · request id" [ref=f5e39]
            - columnheader "จัดการ" [ref=f5e40]
        - rowgroup [ref=f5e41]:
          - row [ref=f5e42]:
            - cell "a8_f6_s6_q.jpg U1 · ส่งเมื่อ 21/12/2569 04:07:01 · ชุด 2" [ref=f5e43]:
              - generic [ref=f5e44]: a8_f6_s6_q.jpg
              - generic [ref=f5e45]: U1 · ส่งเมื่อ 21/12/2569 04:07:01 · ชุด 2
            - cell [ref=f5e46]:
              - generic "เตือน" [ref=f5e47]:
                - generic [aria-hidden] [ref=f5e48]: "!"
                - text: WARN · เตือน
            - cell "8" [ref=f5e49]
            - cell "6" [ref=f5e50]
            - cell "6" [ref=f5e51]
            - cell [ref=f5e52]:
              - strong [ref=f5e53]: "20"
            - cell "#3 · ส่ง 1/3 ครั้ง" [ref=f5e54]
            - cell "172.19.0.3:8000 · d6e44d20a4277ddaccda162d817ee1ea" [ref=f5e55]
            - cell [ref=f5e57]:
              - button "แก้ผล" [ref=f5e59] [cursor=pointer]
          - row [ref=f5e60]:
            - cell "a9_f7_s5_poison.jpg U1 · ส่งเมื่อ 21/12/2569 04:06:58 · ชุด 1" [ref=f5e61]:
              - generic [ref=f5e62]: a9_f7_s5_poison.jpg
              - generic [ref=f5e63]: U1 · ส่งเมื่อ 21/12/2569 04:06:58 · ชุด 1
            - 'cell "ERROR · ประมวลผลไม่สำเร็จ สาเหตุ: ส่งครบ 3 ครั้งไม่สำเร็จ · ครั้งล่าสุด: HTTP 500" [ref=f5e64]':
              - generic "ประมวลผลไม่สำเร็จ" [ref=f5e65]:
                - generic [aria-hidden] [ref=f5e66]: ⚠
                - text: ERROR · ประมวลผลไม่สำเร็จ
              - generic [ref=f5e67]: "สาเหตุ: ส่งครบ 3 ครั้งไม่สำเร็จ · ครั้งล่าสุด: HTTP 500"
            - cell "—" [ref=f5e68]
            - cell "—" [ref=f5e69]
            - cell "—" [ref=f5e70]
            - cell [ref=f5e71]:
              - strong [ref=f5e72]: —
            - cell "#2 · ส่ง 3/3 ครั้ง" [ref=f5e73]
            - cell "172.19.0.2:8000 · 137f175119a903c978cef007709efe8a" [ref=f5e74]
            - cell [ref=f5e76]:
              - button "แก้ผล" [ref=f5e78] [cursor=pointer]
          - row [ref=f5e79]:
            - cell "a8_f6_s6.jpg U1 · ส่งเมื่อ 21/12/2569 04:06:58 · ชุด 1" [ref=f5e80]:
              - generic [ref=f5e81]: a8_f6_s6.jpg
              - generic [ref=f5e82]: U1 · ส่งเมื่อ 21/12/2569 04:06:58 · ชุด 1
            - cell [ref=f5e83]:
              - generic "เตือน" [ref=f5e84]:
                - generic [aria-hidden] [ref=f5e85]: "!"
                - text: WARN · เตือน
            - cell "8" [ref=f5e86]
            - cell "6" [ref=f5e87]
            - cell "6" [ref=f5e88]
            - cell [ref=f5e89]:
              - strong [ref=f5e90]: "20"
            - cell "#1 · ส่ง 1/3 ครั้ง" [ref=f5e91]
            - cell "172.19.0.2:8000 · e3181e4ee1b6cc340995cb8c469f051d" [ref=f5e92]
            - cell [ref=f5e94]:
              - button "แก้ผล" [ref=f5e96] [cursor=pointer]
    - contentinfo [ref=f5e97]:
      - generic [ref=f5e98]: hw-6a-6ne9uh
      - generic [ref=f5e99]: AI_MODE=mock
      - generic [ref=f5e100]: commit b26a726
      - time [ref=f5e101]: 2026-12-20 21:07:04 UTC
  - alert [ref=f5e102]
  - generic: TC-G8-3 · สรุปผล (ไม่ผ่าน)
  - generic:
    - generic: ✘ ไม่ผ่าน · TC-G8-3 · ตรวจ 6/7 ข้อ
    - generic: "Error: สถานะ a8_f6_s6 ยัง"
    - generic: "✔ ส่ง 2 ไฟล์ → HTTP: 201"
    - generic: "✔ ตัวเลือก override-status: [\"OK\",\"WARN\",\"ALERT\",\"INVALID\"]"
    - generic: "✔ override เป็น ERROR → 4xx: 422"
    - generic: "✘ สถานะ a8_f6_s6 ยัง: WARN (คาด OK)"
    - generic: "✔ แก้รายการ ERROR → 4xx: 409"
    - generic: "✔ สถานะ poison ยัง: ERROR"
    - generic: "✔ แก้รายการ QUEUED → 4xx: 409"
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
      |                               ^ Error: สถานะ a8_f6_s6 ยัง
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