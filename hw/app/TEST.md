# TEST · CoolerCheck (B12 · รวมระบบและ smoke test)

วันที่ทดสอบ 2026-12-20 23:48–23:59 (+07) · ทดสอบใน container ทีม · docker project `COMPOSE_PROJECT_NAME=cwn6a-b12` · เว็บเปิดพอร์ตสุ่ม `127.0.0.1::3430` (ไม่ชน 3430 ของบล็อกอื่น) · ลบ project ด้วย `docker compose down -v` แล้ว

## 1. สรุป

| เกณฑ์เสร็จ | ผล |
|---|---|
| `npm ci` (web/) | ✅ ผ่าน (added 41 packages, exit 0) |
| `npm run build` (web/, Next.js 15.5) | ✅ ผ่าน (type check ผ่าน, 22 route, exit 0) |
| unit test `node --test web/lib/rules.test.ts` | ✅ 46/46 ผ่าน (BUG_MODE=0) |
| unit test `node --test web/dispatcher/expected.test.ts` (ใหม่ · expected.json ของ B13 เทียบ rules.ts) | ✅ 4/4 ผ่าน |
| `docker compose up -d --build` โหมดจำลอง (5 service) | ✅ ทุก service `healthy` |
| `test/smoke.mjs` V1–V17 | ✅ 17/17 ผ่าน ทั้ง 3 รอบ (รอบ 1 ก่อนแก้: 15/17 · ดูหัวข้อ 3) |
| `smoke.mjs --only V17 --bug` ด้วย `BUG_MODE=1` | ✅ เห็นบั๊ก 3 ข้อครบ |

## 2. วิธีรัน

```bash
cd hw/app && cp .env.example .env
COMPOSE_PROJECT_NAME=cwn6a-b12 WEB_PORT=127.0.0.1: docker compose up -d --build
BASE=http://$(docker compose port web 3430) SMOKE_DOCKER=1 COMPOSE_PROJECT_NAME=cwn6a-b12 node test/smoke.mjs
# BUG_MODE: BUG_MODE=1 docker compose up -d web && BASE=… node test/smoke.mjs --only V17 --bug
cd web && npm ci && npm run build && node --test lib/rules.test.ts dispatcher/expected.test.ts
```

`SMOKE_DOCKER=1` ทำให้ V1 ตรวจ health ของทุก service และ V16 หยุด `mock-ai-1` จริงระหว่างส่งงาน (แล้ว start คืน)

## 3. ผลจริงของ smoke (รอบสุดท้าย · ล็อกเต็มใน `test/smoke-result.log`)

| รหัส | สิ่งที่ตรวจ | ผล |
|---|---|---|
| V1 | `/api/health` 200 `{"status":"ok"}` · 5 service healthy · login 4 บัญชีไปหน้าบ้านถูก · cookie HttpOnly+SameSite=Lax · รหัสผิด/ชื่อผิด 401 ข้อความเดียวกัน · data-testid ของ /login /submit /report /telemetry · build-stamp มี `hw-6a-6ne9uh` + `mock` · `/logo.svg` 200 | PASS |
| V2 | R1 ค่าขอบ T=10, T=20 (6 ไฟล์) | PASS |
| V3 | R2 `a12_f12_s0` → ALERT | PASS |
| V4 | R3 N=1..4 | PASS |
| V5 | R4 T=0,1,2,44,45,46 | PASS |
| V6 | G7 `a0_f0_s0` / `a30_f15_s1` → INVALID · `cooler.jpg` → OK | PASS |
| V7 | G1 0/31 → 422 ไม่มีแถว · 1/29/30 → 201 · G2 5,242,879/5,242,880 → 201 · 5,242,881 → 422 · `note.txt` ปน → 422 ไม่มีแถว | PASS |
| V8 | G3 ด่วน 4/5 → 201 · 6 → 422 | PASS |
| V9 | G4 ลำดับ `ด4 ป1 ด4 ป1 ด2 ป8` · seq 1..20 · ตรง `expected.json` | PASS |
| V10 | G5 fail2 OK/3 · poison ERROR/3 · ปกติ OK/1 · resubmit ERROR ได้ (seq เดิม) · resubmit OK ไม่ได้ | PASS |
| V11 | G6 199/200 รับ · 201 → 429 `Retry-After: 60` · P=200 ส่ง 8 → 60 · 9 → 120 · ด่วน 5 รับ · telemetry pending=200 | PASS |
| V12 | G8 staff/admin 403 · anon 401 · เหตุผล 9 → 422 · 10 (มีช่องว่างหัวท้าย) / 11 → 200 · ERROR → 422 · original_status คงเดิม · last_override มีผู้แก้+เวลา | PASS |
| V13 | G9/G10 U1 OK 3/5 → `60.0` none · U2 INVALID 2 → `NA` none · CSV header+แถวตรง API · /report SSR มี report-row · วันว่างได้ 2 แถว | PASS |
| V14 | G12 staff เห็นเฉพาะหน่วยตัวเอง · อ่านรายการ/ภาพหน่วยอื่น 403/404 · API 401/403 9 กรณี · หน้าไม่มีสิทธิ์ 7 กรณี redirect `/login` | PASS |
| V15 | ชุด 30 รายการจบใน **937 ms** (≤ 60 s · NFR-06) · data-upstream 2 ค่า · telemetry 2 upstream `up` (16/14) · `least_conn` ใน nginx.conf | PASS |
| V16 | nginx.conf `proxy_next_upstream error timeout non_idempotent` · `proxy_connect_timeout 2s` · **หยุด mock-ai-1 จริง** ส่ง 10 → OK ทั้งหมด attempts=1 · telemetry แสดง upstream down | PASS |
| V17 | BUG_MODE=0: ค่าขอบถูก · BUG_MODE=1: `a8_f6_s6`→WARN · `a20_f20_s6`→OK · G4 `ด5 ป1 ด5 ป9` · หน้าเว็บไม่บอก BUG_MODE | PASS ทั้ง 2 โหมด |

ผลอื่นที่วัดจริง:
- BUG_MODE=1 กับ `--only V2,V5,V9` (ชุดปกติ) → FAIL 3/3 ตรงตามบั๊กที่ฝัง (ยืนยันว่าชุดทดสอบจับบั๊กได้)
- `BUG_MODE=1 node --test web/lib/rules.test.ts` → fail 5 เฉพาะ TC-R1-5 · TC-R4-6 · TC-PRI-2 · TC-G4-1 · TC-G4-2 (ตามที่ควร)
- cold start (`down -v` แล้ว `up -d` ใช้ image เดิม) → `/api/health` 200 ใน **14 วินาที** (≤ 600 s)
- NGINX ผ่าน docker network: ไม่มี key → **401** · `Bearer mock-key` → **200** · `logs/nginx_access.log` เป็นรูปแบบ `hw` ลงท้าย `hw-6a-6ne9uh`
- `python3 -m py_compile` ทุกไฟล์ใน ai/ dashboard/ mock-ai/ → ผ่าน
- ล็อก web หลังแก้: ไม่มี `deadlock` / error

### รอบแรก (ก่อนแก้) · 15/17
- **V8 FAIL** และ **V16 FAIL**: `/api/test/reset` ชน Dispatcher เป็น `deadlock detected` (reset TRUNCATE items ก่อน แต่ Dispatcher ล็อก dispatcher_state ก่อน) → reset ตอบ 500 ข้อมูลรอบก่อนค้าง · V16 มี `fetch failed` จาก keep-alive ที่ server ปิด (idle ระหว่าง `docker stop`) → แก้ตามหัวข้อ 4 แล้วผ่าน

## 4. สิ่งที่ B12 แก้เพื่อรวมระบบ

| ไฟล์ | การแก้ |
|---|---|
| `web/instrumentation.ts` (ใหม่) | `register()` ฝั่ง nodejs เรียก `migrate()` แล้ว `startDispatcher()` (เดิมไม่มีใครเรียก → รายการค้าง QUEUED) |
| `web/app/api/test/reset/route.ts` | ล็อก `dispatcher_state FOR UPDATE` ก่อน TRUNCATE ให้ลำดับล็อกเดียวกับ Dispatcher (แก้ deadlock) |
| `web/app/api/health/route.ts` | รอ `ensureDb()` (migration + seed) ก่อนตอบ 200 ตาม DESIGN 7 ส่วนที่ 1 |
| `web/app/page.tsx` | `/` redirect ไป `/login` (หน้าที่มี build-stamp) |
| `web/Dockerfile` | คัดลอก `public/` (logo) และ `db/schema.sql` (migrate อ่านไฟล์นี้ตอนรัน · เดิม standalone ไม่มี) |
| `docker-compose.yml` | ส่ง `VAST_INSTANCE_ID` ให้ web (build-stamp โหมด GPU) |
| `.env.example` | `AI_API_KEY=mock-key` (nginx จำลองตอบ 401 เมื่อ Bearer ว่าง) |
| `web/public/logo.svg` | SVG จาก B02 |
| `web/dispatcher/expected.json` | JSON จาก B13 (ตัดคำนำหน้า/ส่วนผู้ตัดสินออก · 5 cases) |
| `web/dispatcher/expected.test.ts` (ใหม่) | unit test เทียบ expected.json กับ `simulatePicks` / `checkQueueCap` / `retryAfterSeconds` |
| `test/smoke.mjs` (ใหม่) | smoke V1–V17 · Node 22 ไม่มี dependency |

## 5. ยังไม่ได้รัน / ข้อจำกัด

- **ยังไม่ได้รัน** Playwright บนเบราว์เซอร์จริง: smoke ตรวจที่ API + HTML ที่ SSR ส่งมา จึงไม่ได้คลิก UI, ไม่ได้ตรวจ `login-error` / `submit-error` / `override-error` ที่แสดงฝั่ง client, ไม่ได้ตรวจ `result-row` attribute ใน DOM (ตรวจค่าเดียวกันผ่าน `/api/items`), ไม่ได้ตรวจจอ 390 px และ 300 แถวใน /results (NFR-07)
- **ยังไม่ได้รัน** ชุด AI บน GPU: เทรน YOLO11s (`ai/train/*`), `eval_val.py`, `eval_hidden.py`, serving 2 GPU (`ai/serve/cluster.sh`), loadgen/failover โปรโตคอลจริง และ Live Training Dashboard — ไม่มี GPU และห้ามเช่าเครื่อง · ตรวจเพียง `py_compile` ผ่าน (B10/B11 ทดสอบโหมด FAKE_MODEL ในบล็อกของตัวเอง)
- **ยังไม่ได้รัน** โหมด GPU ของเว็บ (`AI_MODE` อื่นนอกจาก mock, build-stamp instance id)
- ~~ใน repo จริง `../.git` จะถูก mount~~ **ข้อความเดิมผิด**: แอปอยู่ที่ `<repo>/hw/app` จึงต้องเป็น `../../.git` (`../.git` คือ `<repo>/hw/.git` ซึ่งไม่มี และ Docker จะสร้างโฟลเดอร์ว่างแทน → build-stamp ได้ `nogit`) · แก้ค่าเริ่มต้นแล้ว ดูหัวข้อ 6
- ~~`npm ci` รายงาน 2 vulnerabilities (1 moderate, 1 high) จาก `npm audit` — ยังไม่ได้แก้~~ แก้แล้ว (0 vulnerabilities) ดูหัวข้อ 6
- ข้อสังเกต: `web/db/migrate.ts` seed ด้วยค่า `Hw-test-pass` ตรงในโค้ด (เป็นรหัสทดสอบสาธารณะของสเปก โหมด mock เท่านั้น) ไม่ได้อ่าน `SEED_PASSWORD`

## 6. แก้ไขหลังรวมระบบ (FIX1 · 2026-12-21)

### สิ่งที่แก้

| ไฟล์ | การแก้ | เหตุผล |
|---|---|---|
| `docker-compose.yml` | `${GIT_DIR_HOST:-../.git}` → `${GIT_DIR_HOST:-../../.git}` | แอปอยู่ที่ `<repo>/hw/app` · `.git` อยู่ที่ `../../.git` |
| `.env.example` | `GIT_DIR_HOST=../../.git` พร้อมคำอธิบาย | เหตุผลเดียวกัน (`.env` มีผลเหนือค่าเริ่มใน compose) |
| `web/package.json` · `web/package-lock.json` | เพิ่ม `"overrides": { "postcss": "^8.5.35" }` → postcss ใต้ next เป็น 8.5.35 | `npm audit` เดิม: postcss ≤ 8.5.22 (high · GHSA-qx2v-qp2m-jg93 ฯลฯ) ที่ next 15 ตรึงไว้ 8.4.31 · `npm audit fix` เสนอเพียง `--force` → next 16 (เปลี่ยน major · ห้ามใช้) · override ภายใน major 8 ของ postcss แทน · next ยังเป็น 15.5.31 |
| `.gitignore` (ใหม่) | `.env` `.env.*` (ยกเว้น `.env.example`) `node_modules/` `.next/` `__pycache__/` `*.pyc` `logs/*.log` | กัน `.env` และไฟล์ build/ล็อกหลุดเข้า repo (README_hw: ห้ามมี `.env` ใน repository) |
| `logs/.gitkeep` (ใหม่) | ให้โฟลเดอร์ `logs/` มีใน repo | nginx mount `./logs` · ถ้าไม่มี Docker จะสร้างเป็นของ root |

ไม่ได้แก้โค้ดแอป · ไม่ได้แก้ `test/smoke.mjs` · ไม่ได้เปลี่ยนกติกาธุรกิจ

### ผล `npm audit` (web)

- ก่อน: `2 vulnerabilities (1 moderate, 1 high)` — postcss (high) และ next (moderate · ขึ้นกับ postcss)
- หลัง: `found 0 vulnerabilities` · `npm ls postcss` → `next@15.5.31 └── postcss@8.5.35` · `next build` ใน Docker ผ่าน (`npm ci` + `npm run build` ใน `web/Dockerfile`)

### ทดสอบในโครงจริง (repo ชั่วคราว → clone)

1. สร้าง git repo ชั่วคราว คัดลอกแอปไป `hw/app` (ไม่เอา `node_modules` `.next` `logs/*.log` `__pycache__`) แล้ว commit
2. `git clone` ไปอีกโฟลเดอร์ · ใน `hw/app` ของ clone รันเพียง:
   ```bash
   cp .env.example .env
   COMPOSE_PROJECT_NAME=cwn6a-fix WEB_PORT=3461 docker compose up -d --build   # จบใน 93 วินาที (รวม build)
   ```
3. ผลจริง:
   - `GET /api/health` → `200 {"status":"ok"}`
   - build-stamp: `data-tag="hw-6a-6ne9uh" data-ai-mode="mock" data-commit="6e4b4f8"` · `git rev-parse --short HEAD` ของ clone = `6e4b4f8` ✓ ตรงกัน
   - `git status --porcelain --ignored` ของ clone: มีเพียง `!! hw/app/.env` `!! hw/app/logs/nginx_access.log` `!! hw/app/logs/nginx_error.log` (ถูก ignore) · ไม่มีโฟลเดอร์ `.git` แปลกปลอม (`find . -name .git` นอกจาก `./.git` ไม่พบ) · ไม่มีไฟล์ untracked
   - `hw/app/logs/nginx_access.log` ถูกเขียนจริง (157 บรรทัดหลังทดสอบ)

### smoke V1–V17 กับ clone (`BASE=http://127.0.0.1:3461 COMPOSE_PROJECT_NAME=cwn6a-fix SMOKE_DOCKER=1 node test/smoke.mjs`)

```
PASS V1 health · seed 4 บัญชี · login-error · build-stamp (661 ms)
PASS V2 R1 สต็อกรวม (716 ms)
PASS V3 R2 ยี่ห้อหมด (0 ms)
PASS V4 R3 ยี่ห้อใกล้หมด (0 ms)
PASS V5 R4 ภาพใช้ไม่ได้ (0 ms)
PASS V6 G7 ลำดับสถานะ (0 ms)
PASS V7 G1 ขนาดชุด · G2 ขนาด/ชนิดไฟล์ (621 ms)
PASS V8 G3 ชุดด่วน ≤ 5 (312 ms)
PASS V9 G4 ลำดับ 4:1 ตาม data-seq (1629 ms)
PASS V10 G5 ลองซ้ำ ≤ 3 · ERROR · ส่งใหม่ (4674 ms)
PASS V11 G6 เพดาน 200 · 429 Retry-After (867 ms)
PASS V12 G8 แก้ผล · สิทธิ์ · เหตุผล ≥ 10 (1488 ms)
PASS V13 G9 อัตราปกติ · G10 สีแดง · G11 CSV (1085 ms)
PASS V14 G12 สิทธิ์ หน้า/API/SQL (561 ms)
PASS V15 least_conn 2 upstream · upstream_stats (1019 ms)
PASS V16 failover proxy_next_upstream · connect 2s (14559 ms)
PASS V17 BUG_MODE =0 (ค่าขอบถูกต้อง) (1296 ms)
SUMMARY 17/17 pass · BASE=http://127.0.0.1:3461
FAILED: -
```

### V16 ตามสเปกตรง ๆ (README_hw: stop mock-ai-1 → รอ 10 วินาที → ส่ง 20 รายการ)

สคริปต์แยก (ใช้ helper เดียวกับ smoke · ไม่ได้แก้ smoke): `docker compose -p cwn6a-fix stop mock-ai-1` → `sleep 10s` → `POST /api/submit` 20 ไฟล์ (staff1) → รอสถานะสุดท้าย

```
submit 201 {"batch_id":1,"unit":"U1","urgent":false,"item_count":20,...}
final in 2515 ms timeout= false n= 20
status counts {"OK":20} attempts 1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1
upstreams 172.19.0.2:8000
telemetry [{"upstream":"172.19.0.2:8000","state":"up","count":20,...},{"upstream":"172.19.0.4:8000","state":"down","count":0,...}]
V16-SPEC PASS
```

ครบ 20 รายการ สถานะสุดท้าย OK ทั้งหมด ไม่มี `ERROR` · attempts = 1 ทุกรายการ (nginx failover ไปตัวที่เหลือ ไม่ต้องพึ่ง Dispatcher retry) · telemetry แสดง upstream ที่หยุดเป็น `down`

### เก็บกวาด

`docker compose -p cwn6a-fix down -v` (container · network · volume) และลบ image `cwn6a-fix-*` · ลบ repo ชั่วคราว · ลบ `web/node_modules` `web/.next` `__pycache__` ใน app

