# Test Plan · CoolerCheck

**ข้อ 10 CoolerCheck** · แทร็ก A · ป้ายเครื่อง `hw-6a-6ne9uh` · ระยะ D2
**ผู้เขียน: yolo1 (Claude)** · วันที่ 2026-12-21 · ผู้ตรวจ D3: yolo1 (Claude Code) คนละบทสนทนา · **ไม่ใช่การตรวจข้ามค่าย** เพราะไม่มีบัญชี Codex ในงานนี้ (บันทึกใน `PLAN-REVIEW.md`) · ฉบับแก้ตาม D3 วันที่ 2026-12-21 (61 TC)
อ้างอิง: [REQUIREMENTS.md](../docs/REQUIREMENTS.md) · [DESIGN.md](../docs/DESIGN.md) · [TEST-DATA.md](../docs/TEST-DATA.md) · [CHARTERS.md](CHARTERS.md) · [EXPLORATION.md](EXPLORATION.md)

## 1. ขอบเขตและแนวทาง

| เรื่อง | ค่า |
|---|---|
| สิ่งที่ทดสอบ | เว็บโหมดจำลอง (`AI_MODE=mock` `ENABLE_TEST_API=1` `BUG_MODE=0` `MOCK_DELAY_MS=200`) ทุก FR-01–FR-14 และ Business Rule G1–G12 · R1–R4 · NFR-06 · NFR-07 |
| นอกขอบเขต | NFR-01–NFR-04 และ NFR-08 วัดบนเครื่อง GPU ในระยะ M และ C (ตรวจจากไฟล์ผลใน TC-FR11-1 เท่านั้น) |
| เครื่องมือ | Playwright Test (`hw/test/e2e/`) chromium · `request` fixture ของ Playwright สำหรับ API · `node --test` สำหรับ unit test ของ `web/lib/rules.ts` · `docker compose` ของ project ทดสอบเท่านั้น |
| สภาพแวดล้อม | `cd hw/app && cp -n .env.example .env && COMPOSE_PROJECT_NAME=$PROJECT WEB_PORT=$PORT docker compose up -d --build` · สคริปต์อ่านจาก env: `BASE` (ค่าตั้งต้น `http://127.0.0.1:3430`) และ `COMPOSE_PROJECT` (ชื่อ project ของเว็บที่ทดสอบ เช่น `cwn6a-qa`) · **ทุกคำสั่ง docker ใส่ `-p $COMPOSE_PROJECT`** เพื่อไม่แตะ project อื่น · test API header `X-Test-Key: hw-test-key` |
| บัญชี | `staff1` (U1) · `staff2` (U2) · `reviewer1` · `admin1` · รหัส `Hw-test-pass` |
| ข้อมูลภาพ | JPEG 1×1 ที่เปิดได้จริง (134 ไบต์) ตั้งชื่อตามรูปแบบจำลอง `a<cola>_f<fanta>_s<sprite>[_ต่อท้าย].jpg` ตัวพิมพ์เล็กเท่านั้น (EXPLORATION O-1) · ไฟล์ใหญ่ = JPEG + ไบต์ศูนย์ต่อท้าย |
| ความเป็นอิสระ | ทุก TC เริ่มด้วย `POST /api/test/reset` (ยกเว้นระบุ) · TC ที่หยุด Dispatcher ต้องเปิดคืนใน `finally` · TC-FR09-2 ต้อง `docker compose -p $COMPOSE_PROJECT start mock-ai-1` คืนเสมอ |
| การรัน (PR-04) | **รันทีละข้อเท่านั้น**: `playwright.config.ts` ตั้ง `workers: 1` · `fullyParallel: false` เพราะทุก TC ใช้สภาพกลางร่วมกัน (reset · หยุด Dispatcher · หยุด `mock-ai-1` · ไฟล์ log NGINX) · ห้ามรันชุดนี้พร้อมงานอื่นบนเว็บเดียวกัน · TC ที่ "ต่อจาก" ข้ออื่น (TC-G5-2 · TC-G8-2 · TC-G11-1) สร้างสภาพของข้อก่อนหน้าซ้ำเองภายในข้อ จึงรันแยกได้จริง |

### 1.1 ขั้นตอนมาตรฐาน (ใช้อ้างในคอลัมน์ขั้นตอน)

| รหัส | ขั้นตอน |
|---|---|
| **S-RESET** | `POST /api/test/reset` header `X-Test-Key: hw-test-key` → ต้องได้ 200 |
| **S-LOGIN(u)** | เปิด `/login` → กรอก `login-username` = u · `login-password` = `Hw-test-pass` → กด `login-submit` → รอให้ URL ไม่ใช่ `/login` |
| **S-SUBMIT(u, ไฟล์, ด่วน)** | S-LOGIN(u) → `/submit` → `submit-files.setInputFiles(ไฟล์)` → ถ้าด่วนให้ check `submit-urgent` → กด `submit-send` → เก็บ HTTP status และ header ของ `POST /api/submit` และข้อความ `submit-error` |
| **S-WAIT(k)** | วนอ่านรายการของ `reviewer1` ทุก 500 ms จนมีครบ k รายการ และทุกรายการมีสถานะไม่ใช่ `QUEUED`/`PROCESSING` (เพดาน 60 วินาที) · ถ้าจำนวนไม่ถึง k ภายในเพดานให้ล้ม (PR-31) · ไม่ระบุ k = จำนวนรายการที่ส่งทั้งหมดในข้อนั้น |
| **S-ROW(ชื่อไฟล์)** | หา `result-row[data-item="<ชื่อไฟล์>"]` แล้วอ่าน `data-status` `data-original-status` `data-seq` `data-attempts` `data-urgent` `data-unit` และข้อความในแถว |
| **S-PAUSE / S-RESUME** | `POST /api/test/dispatcher` body `{"paused": true}` / `{"paused": false}` |
| **S-FILL(P)** | S-PAUSE แล้วส่งชุดปกติผ่าน API จนรายการปกติที่ค้าง = P (เช่น 199 = 30 × 6 จาก `staff1` + 19 จาก `staff2`) และตรวจ `telemetry-pending` = P |
| **S-API-SUBMIT(u, ไฟล์, ด่วน)** | ยิง `POST /api/submit` ตรงด้วย cookie ของ u (ข้ามหน้าเว็บ) ใช้ตรวจว่ากติกาถูกตรวจที่ server (PR-10) |

## 2. Test Case

ทั้งหมด **61 ข้อ** (P1 49 · P2 12) · ข้อขั้นต่ำของโจทย์หัวข้อ 9 ใช้รหัสเดิม 20 ข้อ และเพิ่มจาก D3 อีก 4 ข้อ (2.1) · ค่าขอบ G1–G12 (2.2) · FR และ NFR (2.3) · ข้อที่เพิ่มหรือแก้ตาม D3 มีป้าย (PR-xx)
ลำดับความสำคัญ: **P1** = กติกาที่ชุดทดสอบของผู้สอนตรวจ (V1–V16) · **P2** = ข้ออื่น

### 2.1 Test Case ขั้นต่ำของโจทย์ (หัวข้อ 9) · R1–R4 · G7 · รูปแบบจำลอง

ขั้นตอนร่วมของทุกข้อในตารางนี้: **S-RESET → S-SUBMIT(`staff1`, [ไฟล์ของข้อ], ไม่ด่วน) → S-WAIT(1) → S-ROW(ไฟล์)**
ผลที่คาดหวังร่วม: HTTP 201 · `data-status` = `data-original-status` = สถานะในตาราง · `data-attempts` = 1 · ข้อความในแถวแสดงจำนวน cola · fanta · sprite และยอดรวม T ตามตาราง และมีคำกำกับสถานะ (ไม่ใช้สีอย่างเดียว)

| รหัส | กติกา | ข้อมูลทดสอบ (ไฟล์) | T | N | ผลที่คาดหวัง | P |
|---|---|---|---|---|---|---|
| TC-R1-1 | R1 · T = 10 ต่ำกว่าเส้น | `a3_f3_s3.jpg` | 9 | 3 | `ALERT` | P1 |
| TC-R1-2 | R1 · T = 10 เท่ากับเส้น | `a4_f3_s3.jpg` | 10 | 3 | `WARN` | P1 |
| TC-R1-3 | R1 · T = 10 สูงกว่าเส้น | `a5_f3_s3.jpg` | 11 | 3 | `WARN` | P1 |
| TC-R1-4 | R1 · T = 20 ต่ำกว่าเส้น | `a7_f6_s6.jpg` | 19 | 6 | `WARN` | P1 |
| TC-R1-5 | R1 · T = 20 เท่ากับเส้น | `a8_f6_s6.jpg` | 20 | 6 | `OK` | P1 |
| TC-R1-6 | R1 · T = 20 สูงกว่าเส้น | `a9_f6_s6.jpg` | 21 | 6 | `OK` | P1 |
| TC-R2-1 | R2 · N = 1 ต่ำกว่าเส้น (ยี่ห้อหมด แม้ T 24 ≥ 20) | `a12_f12_s0.jpg` | 24 | 0 | `ALERT` | P1 |
| TC-R3-1 | R3 · N = 1 (และ R2 เท่ากับเส้น) | `a12_f12_s1.jpg` | 25 | 1 | `WARN` | P1 |
| TC-R3-2 | R3 · N = 2 (ต่ำกว่าเส้น N = 3) | `a12_f12_s2.jpg` | 26 | 2 | `WARN` | P1 |
| TC-R3-3 | R3 · N = 3 เท่ากับเส้น | `a12_f12_s3.jpg` | 27 | 3 | `OK` | P1 |
| TC-R3-4 | R3 · N = 4 สูงกว่าเส้น | `a12_f12_s4.jpg` | 28 | 4 | `OK` | P1 |
| TC-R4-1 | R4 · T = 1 ต่ำกว่าเส้น (T = 0) | `a0_f0_s0.jpg` | 0 | 0 | `INVALID` | P1 |
| TC-R4-2 | R4 · T = 1 เท่ากับเส้น | `a1_f0_s0.jpg` | 1 | 0 | `ALERT` (R1 · R2) | P1 |
| TC-R4-3 | R4 · T = 1 สูงกว่าเส้น | `a1_f1_s0.jpg` | 2 | 0 | `ALERT` (R1 · R2) | P1 |
| TC-R4-4 | R4 · T = 45 ต่ำกว่าเส้น | `a20_f18_s6.jpg` | 44 | 6 | `OK` | P1 |
| TC-R4-5 | R4 · T = 45 เท่ากับเส้น | `a20_f19_s6.jpg` | 45 | 6 | `OK` | P1 |
| TC-R4-6 | R4 · T = 45 สูงกว่าเส้น | `a20_f20_s6.jpg` | 46 | 6 | `INVALID` | P1 |
| TC-PRI-1 | G7 · เข้า R1 R2 R4 พร้อมกัน | `a0_f0_s0.jpg` | 0 | 0 | `INVALID` (ไม่ใช่ `ALERT`) | P1 |
| TC-PRI-2 | G7 · เข้า R3 และ R4 พร้อมกัน | `a30_f15_s1.jpg` | 46 | 1 | `INVALID` (ไม่ใช่ `WARN`) | P1 |
| TC-PRI-3 | G7 · ALERT (R2) ชนกับ WARN (R1) (PR-02) | `a10_f5_s0.jpg` | 15 | 0 | `ALERT` (ไม่ใช่ `WARN`) | P1 |
| TC-PRI-4 | G7 · ALERT (R1) ชนกับ WARN (R3) (PR-02) | `a4_f3_s1.jpg` | 8 | 1 | `ALERT` (ไม่ใช่ `WARN`) | P1 |
| TC-R2-2 | R2 · ยี่ห้อที่หมดคือ cola ไม่ใช่ sprite (PR-07) | `a0_f12_s12.jpg` | 24 | 0 | `ALERT` | P1 |
| TC-R3-5 | R3 · ยี่ห้อที่ใกล้หมดคือ fanta (PR-07) | `a12_f2_s12.jpg` | 26 | 2 | `WARN` | P1 |
| TC-MOCK-1 | รูปแบบจำลอง · ชื่อไม่ตรงรูปแบบ | `cooler.jpg` | 24 | 8 | `OK` และแถวแสดงจำนวน `8 · 8 · 8` รวม `24` (ค่าตั้งต้น `a8_f8_s8`) | P1 |

### 2.2 ค่าขอบของกติกากลาง G1–G12

| รหัส | กติกา | ขั้นตอน | ข้อมูลทดสอบ | ผลที่คาดหวัง (ตรวจได้) | P |
|---|---|---|---|---|---|
| TC-G1-1 | G1 เส้นบน · NFR-06 | 1) S-RESET 2) S-SUBMIT(`staff1`, 29 ไฟล์) → S-WAIT(29) 3) S-SUBMIT(`staff1`, 30 ไฟล์ชื่อ `b01..b30`) แล้วจับเวลาตั้งแต่ 201 จน S-WAIT(59) จบ (PR-23) 4) S-SUBMIT(`staff1`, 31 ไฟล์) 5) S-API-SUBMIT(`staff1`, 31 ไฟล์) (PR-10) 6) นับ `result-row` | `a9_f7_s5_01..29.jpg` · `a9_f7_s5_b01..b30.jpg` · `a9_f7_s5_c01..c31.jpg` | 29 → 201 · 30 → 201 และ 30 รายการได้สถานะสุดท้ายภายใน **60 วินาที** · 31 ผ่านหน้าเว็บ → 4xx `submit-error` มองเห็นและมีคำว่า 30 · 31 ผ่าน API ตรง → 422 · จำนวน `result-row` = 59 (ไม่มีแถวจากชุด 31) | P1 |
| TC-G1-2 | G1 เส้นล่าง | 1) S-RESET 2) S-SUBMIT(`staff1`, 0 ไฟล์) 3) S-SUBMIT 1 ไฟล์ 4) S-SUBMIT 2 ไฟล์ 5) S-WAIT(3) 6) นับแถว | 0 ไฟล์ (กดส่งโดยไม่เลือกไฟล์) · `a9_f7_s5_01.jpg` · `a9_f7_s5_02/03.jpg` | 0 → ปฏิเสธ `submit-error` มองเห็น ไม่มีแถว · 1 → 201 · 2 → 201 · `result-row` = 3 | P1 |
| TC-G2-1 | G2 ขนาด | 1) S-RESET 2) S-SUBMIT แต่ละชุดแยกกัน 3) S-API-SUBMIT ชุด C (PR-10) 4) นับแถว | ชุด A: `a9_f7_s5_big1.jpg` JPEG 5,242,879 ไบต์ · ชุด B: `a9_f7_s5_big2.jpg` 5,242,880 ไบต์ · ชุด C: `a9_f7_s5_ok.jpg` (134 ไบต์) + `a9_f7_s5_big3.jpg` 5,242,881 ไบต์ | A → 201 · B → 201 · C ผ่านหน้าเว็บ → 4xx ทั้งชุด `submit-error` มีชื่อไฟล์ที่เกิน · C ผ่าน API ตรง → 422 · ไม่มีแถว `a9_f7_s5_ok.jpg` · รวม `result-row` = 2 | P1 |
| TC-G2-2 | G2 ชนิดไฟล์ | 1) S-RESET 2) S-SUBMIT แต่ละชุด 3) นับแถว | ชุด A: `note.txt` + `a9_f7_s5_1.jpg` + `a9_f7_s5_2.jpg` · ชุด B: `fake.jpg` (ไบต์ต้น `GIF89a`) + `a9_f7_s5_3.jpg` · ชุด C: `a8_f6_s6.png` (PNG 1×1 ที่เปิดได้จริง) · ชุด D: `a8_f6_s6_x.jpeg` + `a8_f6_s6_y.JPG` (PR-24) | A → 4xx ไม่มีแถวใหม่ · B → 4xx ไม่มีแถวใหม่ · C → 201 สถานะ `OK` · D → 201 · รวม `result-row` = 3 | P1 |
| TC-G3-1 | G3 ชุดด่วน | 1) S-RESET 2) S-SUBMIT(`staff1`, 4 ไฟล์, ด่วน) 3) 5 ไฟล์ ด่วน 4) 6 ไฟล์ ด่วน 5) S-API-SUBMIT 6 ไฟล์ `urgent=true` (PR-10) 6) S-SUBMIT 1 ไฟล์ ไม่ด่วน (PR-25) 7) S-WAIT(10) 8) อ่าน `data-urgent` | ด่วน `a9_f7_s5_u1..u4` · `a9_f7_s5_v1..v5` · `a9_f7_s5_w1..w6` · ปกติ `a9_f7_s5_n1.jpg` | 4 → 201 · 5 → 201 · 6 ผ่านหน้าเว็บ → 4xx `submit-error` มองเห็น · 6 ผ่าน API ตรง → 422 · `result-row` = 10 แถว · 9 แถวของชุดด่วน `data-urgent="true"` · แถว `n1` `data-urgent="false"` | P1 |
| TC-G4-1 | G4 ลำดับ 4 : 1 | 1) S-RESET 2) S-PAUSE 3) S-SUBMIT ปกติ 10 4) ด่วน 5 5) ด่วน 5 6) ตรวจทุกแถว `data-seq` ว่าง 7) S-RESUME 8) S-WAIT 9) เรียงแถวตาม `data-seq` | ปกติ `a9_f7_s5_n01..n10.jpg` · ด่วน `a9_f7_s5_u01..u10.jpg` | `data-seq` = 1–20 ไม่ซ้ำ · ลำดับ `ด4 ป1 ด4 ป1 ด2 ป8` · ไม่มีด่วนติดกัน 5 ขณะยังมีปกติรอ · ด่วนทุกรายการ seq < seq ของปกติรายการที่ 3 (n03) · ในกลุ่มเดียวกัน seq เรียงตามลำดับที่ส่ง (u01 < u02 …, n01 < n02 …) | P1 |
| TC-G4-2 | G4 ไม่มีปกติรอ | 1) S-RESET 2) S-PAUSE 3) S-SUBMIT ด่วน 5 + ด่วน 5 4) S-RESUME 5) S-WAIT(10) | ด่วน `a9_f7_s5_u01..u10.jpg` · ไม่มีรายการปกติ | 10 รายการได้ `data-seq` 1–10 ติดกันทั้งหมด (ด่วนติดกันได้เกิน 4 เมื่อไม่มีปกติรอ) · **u01 → seq 1 … u10 → seq 10** เรียงตามลำดับที่รับ (PR-26) · ทุกแถวได้สถานะสุดท้าย | P2 |
| TC-G5-1 | G5 ลองซ้ำ 3 ครั้ง | 1) S-RESET 2) S-SUBMIT(`staff1`, 3 ไฟล์) 3) S-WAIT(3) 4) S-ROW ทั้ง 3 5) นับบรรทัดใน `hw/app/logs/nginx_access.log` ที่เวลาอยู่ในช่วงของข้อนี้ (ไฟล์ log ใช้ร่วมกันทุก project ที่เปิดจากโฟลเดอร์เดียวกัน ต้องไม่มี project อื่นส่งงานพร้อมกัน) | `a9_f7_s5_fail2.jpg` · `a9_f7_s5_poison.jpg` · `a9_f7_s5.jpg` | fail2 → `OK` `data-attempts` = 3 · poison → `ERROR` `data-attempts` = 3 · ปกติ → `OK` `data-attempts` = 1 · log เพิ่ม **7 บรรทัดพอดี** (ไม่มีครั้งที่ 4) · ไม่มีแถวใด `data-attempts` > 3 · `data-seq` ของ 3 แถว = {1, 2, 3} (การลองซ้ำไม่ได้ seq ใหม่ · PR-27) · กรณี "เกิน 60 วินาที" ของ G5 mock ทำให้ช้าไม่ได้ จึงตรวจด้วย unit `isSuccessfulAttempt(200, 60001)` = false และ `isSuccessfulAttempt(200, 59999)` = true | P1 |
| TC-G5-2 | G5 ส่งรายการ `ERROR` ใหม่ | 1) ทำขั้นตอน 1–3 ของ TC-G5-1 ซ้ำในข้อนี้ 2) `staff1` เปิด `/results` 3) กดปุ่ม "ส่งใหม่" (`resubmit`) ในแถว poison 4) S-WAIT(4) | แถว `a9_f7_s5_poison.jpg` | ปุ่ม "ส่งใหม่" มีเฉพาะแถว `ERROR` (แถว `OK` ไม่มี) · เกิดแถวใหม่ชื่อเดียวกัน `data-seq` = 4 ได้ `ERROR` attempts 3 · แถวเดิม seq 2 ยังอยู่ · `result-row` = 4 | P2 |
| TC-G6-1 | G6 เพดาน 200 | 1) S-RESET 2) S-FILL(199) 3) S-SUBMIT(`staff1`, 1 ไฟล์) 4) S-SUBMIT(`staff1`, 1 ไฟล์) 5) นับแถว 6) S-RESUME | 199 = 30 × 6 (`staff1`) + 19 (`staff2`) · ไฟล์ที่ 200 `a9_f7_s5_200.jpg` · ไฟล์ที่ 201 `a9_f7_s5_201.jpg` | P + n = 200 → 201 · P + n = 201 → **HTTP 429** และ header **`Retry-After: 60`** · `submit-error` มองเห็น · ไม่มีแถว `a9_f7_s5_201.jpg` · `telemetry-pending` = 200 | P1 |
| TC-G6-2 | G6 สูตร `Retry-After` (PR-03) | 1) S-RESET 2) S-FILL(190) 3) S-API-SUBMIT ปกติ 30 ไฟล์ 4) S-API-SUBMIT ปกติ 10 ไฟล์ 5) ปกติ 8 ไฟล์ 6) ปกติ 9 ไฟล์ 7) `admin1` เปิด `/telemetry` 8) S-RESUME | P = 190 → 200 · ชุด 30 · 10 · 8 · 9 ไฟล์ | n = 30 (ส่วนเกิน 20 ≠ n) → 429 **`Retry-After: 180`** (สูตรที่ลืมหัก P จะได้ 240) · n = 10 → 201 (P = 200) · n = 8 (เกิน 8) → 429 `Retry-After: 60` · n = 9 (เกิน 9) → 429 `Retry-After: 120` · `telemetry-pending` = 200 | P2 |
| TC-G6-3 | G6 ชุดด่วนไม่ติดเพดานและไม่ถูกนับใน P · FR-09 (PR-08 · PR-30) | 1) S-RESET 2) S-FILL(195) 3) S-SUBMIT(`staff1`, 5 ไฟล์, ด่วน) 4) `admin1` เปิด `/telemetry` 5) S-API-SUBMIT ปกติ 5 ไฟล์ 6) S-API-SUBMIT ปกติ 1 ไฟล์ 7) S-RESUME 8) S-WAIT(206 − 1) 9) อ่าน `telemetry-pending` | P = 195 · ด่วน `a9_f7_s5_u1..u5.jpg` · ปกติ `a9_f7_s5_p1..p5` · `a9_f7_s5_p6` | ชุดด่วน → 201 · `telemetry-pending` = **195** (ไม่นับด่วน 5) · ปกติ 5 → **201** (ถ้านับด่วนใน P จะเป็น 205 → 429) · `telemetry-pending` = 200 · ปกติ 1 → 429 · หลัง S-RESUME + S-WAIT `telemetry-pending` = 0 | P1 |
| TC-G6-4 | G6 สองชุดพร้อมกันที่เส้น 200 (PR-09) | 1) S-RESET 2) S-FILL(180) 3) S-API-SUBMIT(`staff1`, ปกติ 20 ไฟล์) และ S-API-SUBMIT(`staff2`, ปกติ 20 ไฟล์) พร้อมกัน (`Promise.all`) 4) `admin1` เปิด `/telemetry` 5) S-RESUME | P = 180 · `a9_f7_s5_x01..x20` · `a9_f7_s5_y01..y20` | ได้ 201 หนึ่งคำขอและ 429 หนึ่งคำขอ (ไม่รับเกิน 200) · `telemetry-pending` = 200 | P2 |
| TC-G8-1 | G8 ความยาวเหตุผล | 1) S-RESET 2) S-SUBMIT(`staff1`, `a7_f6_s6.jpg`) 3) S-WAIT(1) 4) S-LOGIN(`reviewer1`) → แถว → `override-open` 5) เลือก `override-status` = `OK` กรอก `override-reason` ตามข้อมูลทีละค่า แล้วกด `override-submit` | `ขวดถูกบัง` (9) · `"   ขวดถูกบัง   "` (9 หลังตัดช่องว่าง) · `ขวดถูกบั😀` (9 code point แต่ UTF-16 ยาว 10 · PR-19) · `ขวดถูกบัง1` (10) · `ขวดถูกบัง12` (11) | 9 → `override-error` มองเห็น สถานะยัง `WARN` · มีช่องว่างหัวท้าย → ปฏิเสธเหมือน 9 · อีโมจิ 9 code point → ปฏิเสธ · 10 → รับ `data-status` = `OK` · 11 → รับ | P1 |
| TC-G8-2 | G8 เก็บสถานะเดิม ผู้แก้ เวลา (PR-13) | 1) ทำ TC-G8-1 ข้อ 1–4 ซ้ำในข้อนี้ แล้วแก้ผล 2 ครั้งด้วยเหตุผล `ขวดถูกบัง1` และ `ขวดถูกบัง12` 2) S-ROW(`a7_f6_s6.jpg`) 3) กด `ดูประวัติการแก้ทั้งหมด` ในแถว (`override-history`) 4) `GET /api/items/<id>` ของ `reviewer1` | แถว `a7_f6_s6.jpg` ที่แก้แล้ว 2 ครั้ง | `data-status` = `OK` · `data-original-status` = `WARN` (ไม่ถูกเขียนทับ) · `override-history` มี 2 รายการ มีคำ `reviewer1` และเหตุผลทั้ง 2 · API: `override_count` = 2 · ทุกรายการใน `overrides` มีผู้แก้ `reviewer1` เหตุผลตรง และเวลา (UTC) ห่างจากเวลาที่รันไม่เกิน 60 วินาที | P1 |
| TC-G8-3 | G8 ตัวเลือกสถานะ · แก้ได้เฉพาะสถานะสุดท้าย (PR-20) | 1) S-RESET 2) S-SUBMIT `a8_f6_s6.jpg` + `a9_f7_s5_poison.jpg` 3) S-WAIT(2) 4) `reviewer1` เปิด `override-open` 5) อ่านตัวเลือก 6) `POST /api/items/<id>/override` ด้วย `{"status":"ERROR","reason":"ทดสอบสถานะต้องห้าม"}` 7) override รายการ poison (`ERROR`) เป็น `OK` 8) S-PAUSE ส่ง `a8_f6_s6_q.jpg` แล้ว override รายการ `QUEUED` 9) S-RESUME | สถานะเป้าหมาย `ERROR` (ไม่อยู่ใน FR-07) · รายการ `ERROR` · รายการ `QUEUED` | `override-status` มี 4 ตัวเลือก `OK` `WARN` `ALERT` `INVALID` เท่านั้น · API ตอบ 4xx และสถานะไม่เปลี่ยน · แก้รายการ `ERROR` → 4xx สถานะยัง `ERROR` · แก้รายการ `QUEUED` → 4xx | P2 |
| TC-G9-1 | G9 สูตร · ตัวหารมี ALERT · ไม่นับ INVALID ERROR · NA (PR-01) | 1) S-RESET 2) S-SUBMIT(`staff1`, 8 ไฟล์) 3) S-SUBMIT(`staff2`, 2 ไฟล์) 4) S-WAIT(10) 5) S-LOGIN(`reviewer1`) → `/report` | U1: `a8_f6_s6_1..3` (OK 3) · `a7_f6_s6_1..2` (WARN 2) · `a3_f3_s3_1` (ALERT) · `a0_f0_s0_1` (INVALID) · `a9_f7_s5_poison` (ERROR) · U2: `a0_f0_s0_2..3` (INVALID 2) | U1 `data-ok-rate="50.0"` (3 ÷ 6 · ถ้าลืม ALERT ในตัวหารจะได้ 60.0) `data-alert="red"` `data-total="8"` `data-n-ok="3"` `data-n-warn="2"` `data-n-alert="1"` `data-n-invalid="1"` `data-n-error="1"` · U2 `data-ok-rate="NA"` `data-alert="none"` `data-total="2"` | P1 |
| TC-G9-2 | G9 จุดปัดครึ่งขึ้น | 1) S-RESET → U1 ส่ง OK 1 + WARN 2 · U2 ส่ง OK 2 + WARN 1 → S-WAIT → อ่าน `/report` 2) S-RESET → U1 ส่ง OK 1 + WARN 15 → S-WAIT → อ่าน `/report` | `a8_f6_s6_*` (OK) · `a7_f6_s6_*` (WARN) | 1 ÷ 3 → `33.3` · 2 ÷ 3 → `66.7` · 1 ÷ 16 = 6.25 → **`6.3`** (ไม่ใช่ 6.2) | P2 |
| TC-G9-3 | G9 ใช้สถานะหลังแก้ | 1) S-RESET → S-SUBMIT(`staff1`, OK 3 + WARN 2) → S-WAIT(5) 2) `reviewer1` แก้ WARN → OK 1 รายการ 3) โหลด `/report` 4) แก้ OK → INVALID 1 รายการ 5) โหลด `/report` และดาวน์โหลด CSV | U1: `a8_f6_s6_1..3` (OK 3) · `a7_f6_s6_1..2` (WARN 2) · เหตุผล `ตรวจภาพแล้วขวดครบ` | ก่อนแก้ `60.0` · หลังข้อ 2 = 4 ÷ 5 = `80.0` · หลังข้อ 4 = 3 ÷ 4 = `75.0` และ `data-n-invalid` = 1 · CSV มีบรรทัด `<วันนี้>,U1,5,3,1,0,1,0,75.0` (PR-28) | P1 |
| TC-G9-4 | G9 วันตามเวลา Asia/Bangkok (PR-15) | 1) S-RESET 2) S-SUBMIT(`staff1`, `a8_f6_s6.jpg` + `a8_f6_s6_d1..d3.jpg`) → S-WAIT(4) 3) `docker compose -p $COMPOSE_PROJECT exec db psql` ตั้ง `submitted_at` ของ d1 d2 d3 เป็น `2026-12-10T16:59:59Z` · `17:00:00Z` · `17:00:01Z` 4) `reviewer1` เปิด `/report` 5) เปลี่ยน `report-date` เป็นวันก่อน 6) เปลี่ยนเป็น `2026-12-10` และ `2026-12-11` 7) unit test `bangkokDate()` และ `bangkokDayRange()` | เวลาไทยของเครื่องตอนรัน · unit: `2026-12-21T16:59:59Z` · `2026-12-21T17:00:00Z` · `2026-12-21T17:00:01Z` · `bangkokDayRange('2026-12-22')` | `report-date` เริ่มต้น = วันนี้ตาม Asia/Bangkok (ไม่ใช่ UTC) · วันนี้ U1 `data-total` = 1 · วันก่อน `data-total` = 0 · `2026-12-10` U1 total = 1 (23:59:59 น.) · `2026-12-11` U1 total = 2 (00:00:00 · 00:00:01 น.) · unit: 23:59:59 น. → `2026-12-21` · 00:00:00 น. → `2026-12-22` · 00:00:01 น. → `2026-12-22` · `bangkokDayRange('2026-12-22')` start = `2026-12-21T17:00:00Z` end = `2026-12-22T17:00:00Z` | P2 |
| TC-G9-5 | G9 ปัดด้วยจำนวนเต็ม ไม่ใช่เลขทศนิยม (PR-06) | 1) S-RESET 2) U1 ส่ง OK 23 + WARN 57 (3 ชุด 30 · 30 · 20 รอ `telemetry-pending` = 0 ระหว่างชุด) → S-WAIT(80) 3) `reviewer1` เปิด `/report` และดาวน์โหลด CSV 4) unit test `okRateTenths(23, 57, 0)` และ `okRateTenths(41, 39, 0)` | `a8_f6_s6_k01..k23` (OK) · `a7_f6_s6_k01..k57` (WARN) | U1 `data-ok-rate="28.8"` (วิธีทศนิยม `Math.round(23/80*1000)/10` ได้ 28.7) `data-alert="red"` `data-total="80"` · CSV `…,U1,80,23,57,0,0,0,28.8` · unit 288 และ 513 | P1 |
| TC-G10-1 | G10 สีแดงที่ 60.0 | 1) S-RESET 2) ส่ง U1 ปกติ 137 รายการ (OK 82 + WARN 55 แบ่ง 5 ชุด รอ `telemetry-pending` = 0 ก่อนชุดถัดไป) 3) อ่าน `/report` U1 4) S-RESET → OK 3 + WARN 2 → อ่าน 5) S-RESET → OK 83 + WARN 55 (138) → อ่าน 6) unit test `okRateTenths` + `alertAttr` กับ 599 · 600 · 601 จาก 1,000 และ `okRateTenths(241, 161, 0)` (PR-16) | 82 ÷ 137 = 59.85 → 59.9 · 3 ÷ 5 = 60.0 · 83 ÷ 138 = 60.14 → 60.1 · 241 ÷ 402 = 59.95 → 60.0 | `59.9` → `data-alert="red"` · `60.0` → `none` · `60.1` → `none` · unit 599 → red · 600 → none · 601 → none · `okRateTenths(241, 161, 0)` = 600 และ `alertAttr(600)` = `none` (ตัดสินสีจากค่าหลังปัด) · แถวแดงมีข้อความกำกับ ไม่ใช่สีอย่างเดียว | P1 |
| TC-G11-1 | G11 CSV (PR-01 · PR-28) | 1) ทำ TC-G9-1 ข้อ 1–5 ซ้ำในข้อนี้ 2) กด `report-export-csv` แล้วเก็บไฟล์ 3) เทียบกับ `report-row` 4) เปลี่ยน `report-date` เป็นวันก่อน แล้วดาวน์โหลดอีกครั้ง | ข้อมูลของ TC-G9-1 | บรรทัดแรก = `date,unit,total,ok,warn,alert,invalid,error,ok_rate` · มี 2 บรรทัดข้อมูล (U1 · U2) · ทุกช่องเท่ากับ `data-*` ของ `report-row` วันเดียวกัน คือ `<วันนี้>,U1,8,3,2,1,1,1,50.0` และ `<วันนี้>,U2,2,0,0,0,2,0,NA` · วันก่อน: `<วันก่อน>,U1,0,0,0,0,0,0,NA` | P1 |
| TC-G12-1 | G12 ผู้ส่งงานเห็นเฉพาะหน่วยตัวเอง (PR-11) | 1) S-RESET 2) `staff1` ส่ง 3 ไฟล์ · `staff2` ส่ง 1 ไฟล์ 3) S-WAIT(4) 4) `staff2` เปิด `/results` 5) `staff2` `GET /api/items` และ `GET /api/items?unit=U1` 6) `staff2` `GET /api/items/<id U1>` · `GET /api/items/<id U1>/image` · `POST /api/items/<id ERROR ของ U1>/resubmit` | `a7_f6_s6.jpg` `a12_f12_s0.jpg` `a9_f7_s5_poison.jpg` (U1) · `a8_f6_s6.jpg` (U2) | `staff2` เห็น 1 แถว `data-unit="U2"` · API ทั้งสองแบบมีแต่ `U2` · API รายรายการของ U1 ทั้ง 3 เส้นทาง → 403 · `staff1` เห็น 3 แถว U1 · `reviewer1` เห็น 4 แถว | P1 |
| TC-G12-2 | G12 ผู้ดูแลระบบดู `/telemetry` อย่างเดียว (PR-12) | 1) S-RESET → S-SUBMIT(`staff1`, `a7_f6_s6.jpg`) → S-WAIT(1) → เก็บ id จาก `GET /api/items` ของ `reviewer1` 2) S-LOGIN(`admin1`) 3) เปิด `/submit` `/results` `/report` 4) `POST /api/submit` 1 ไฟล์ 5) `POST /api/items/<id>/override` 6) `GET /api/items/<id>` ของ `reviewer1` | cookie ของ `admin1` · เหตุผล `ทดสอบสิทธิ์ 1234` | หลังล็อกอินอยู่ `/telemetry` · 3 หน้าถูกพากลับ `/login` (หรือ 403) · submit → 403 · override → 403 · หลังยิง: สถานะยัง `WARN` และ `override_count` = 0 | P1 |
| TC-G12-3 | G12 หน้าและ API ที่บทบาทอื่นห้ามใช้ (PR-12 · PR-34) | 1) S-RESET → S-SUBMIT(`staff1`, `a7_f6_s6.jpg`) → S-WAIT(1) → เก็บ id 2) `staff1` เปิด `/telemetry` `/report` · `GET /api/report.csv` · `POST` override 3) `reviewer1` เปิด `/submit` `/telemetry` · `POST /api/submit` 4) ไม่ล็อกอิน เปิด `/results` · `GET /api/items` · `POST /api/submit` · `GET /api/report.csv` 5) ตรวจสถานะรายการ | cookie ของแต่ละบัญชี | `staff1`: 2 หน้า → `/login` · CSV 403 · override 403 · ไม่มีปุ่ม `override-open` · `reviewer1`: `/submit` `/telemetry` → `/login` · submit 403 · ไม่ล็อกอิน: `/results` → `/login` · API ทั้ง 3 → 401 · รายการยัง `WARN` `override_count` = 0 | P1 |

### 2.3 Functional และ Non-Functional Requirement

| รหัส | Requirement | ขั้นตอน | ข้อมูลทดสอบ | ผลที่คาดหวัง (ตรวจได้) | P |
|---|---|---|---|---|---|
| TC-FR01-1 | FR-01 ล็อกอิน | 1) S-LOGIN ทีละบัญชี 4 บัญชี บันทึก URL 2) อ่าน `set-cookie` ของ `POST /api/auth/login` 3) ล็อกอินด้วยรหัสผิดและชื่อผิด | 4 บัญชี · `staff1`/`wrong-pass` · `nobody`/`Hw-test-pass` | `staff1` `staff2` → `/submit` · `reviewer1` → `/results` · `admin1` → `/telemetry` · cookie มี `HttpOnly` และ `SameSite=Lax` (**เทียบไม่สนตัวพิมพ์** เพราะเว็บส่ง `SameSite=lax` · PR-17) · 2 กรณีผิดอยู่ `/login` `login-error` ข้อความเดียวกันทั้งคู่ (ไม่บอกว่าผิดช่องไหน) | P1 |
| TC-FR06-1 | FR-06 หน้าผลและการอัปเดตเอง | 1) S-RESET 2) S-PAUSE 3) S-SUBMIT(`staff1`, 2 ไฟล์) 4) เปิด `/results` ค้างไว้ อ่านแถว 5) S-RESUME 6) รอโดย **ไม่ reload** สูงสุด 5 วินาที 7) S-SUBMIT อีก 1 ไฟล์ แล้วดูแถวบนสุด | `a9_f7_s5.jpg` `a12_f12_s0.jpg` · ชุดที่ 2 `a8_f6_s6.jpg` | ข้อ 4: `data-status` = `QUEUED` `data-seq` ว่าง `data-attempts` = 0 · ข้อ 6: สถานะเปลี่ยนเป็น `OK` และ `ALERT` เองภายใน 5 วินาที แถวแสดง `9 7 5 21` และ `12 12 0 24` · ข้อ 7: แถวบนสุด = `a8_f6_s6.jpg` (ใหม่อยู่บน) | P1 |
| TC-FR09-1 | FR-09 · FR-12 upstream 2 ตัวและ least_conn | 1) S-RESET 2) S-SUBMIT(`staff1`, 30 ไฟล์) 3) S-WAIT 4) `admin1` เปิด `/telemetry` 5) อ่าน `nginx_access.log` บรรทัดใหม่ | `a9_f7_s5_01..30.jpg` | `upstream-row` 2 แถว `data-count` > 0 ทั้งคู่ ผลรวม = 30 · `data-state="up"` ทั้งคู่ · `data-upstream` ของทุก `result-row` เป็นหนึ่งใน 2 ค่านี้ · log มี upstream 2 ที่อยู่ต่างกัน | P1 |
| TC-FR09-2 | FR-09 Failover (V16) (PR-14) | 1) S-RESET 2) อ่าน IP ของ `mock-ai-1` ด้วย `docker compose -p $COMPOSE_PROJECT exec mock-ai-1 hostname -i` (อ่านก่อน stop) 3) `docker compose -p $COMPOSE_PROJECT stop mock-ai-1` 4) รอ 10 วินาที 5) S-SUBMIT(`staff1`, 20 ไฟล์) 6) S-WAIT(20) 7) `admin1` เปิด `/telemetry` 8) `finally`: `docker compose -p $COMPOSE_PROJECT start mock-ai-1` และรอ health | `a9_f7_s5_01..20.jpg` | 20 รายการได้สถานะสุดท้าย **ไม่มี `ERROR`** (ทั้งหมด `OK`) ภายใน 60 วินาที · `data-upstream` ของทุกแถวไม่ใช่ IP ของ `mock-ai-1` · หน้า `/telemetry`: ไม่มี `upstream-row` ของ IP นั้น **หรือ** มีแถวนั้นที่ `data-state="down"` · แถวที่ `up` มี `data-count` = 20 | P1 |
| TC-FR11-1 | FR-11 เทรนและวัดผล (ตรวจไฟล์) | สคริปต์อ่าน `hw/results/train/train-config.json` `val-log.csv` `model-card.json` และ `hw/results/quality/*.jsonl` แล้วแสดงผลในเบราว์เซอร์ | ไฟล์ผลของระยะ M และ C | `epochs` ≥ 10 · มี `conf_threshold` และ `image_size` · `val-log.csv` มี ≥ 10 epoch · `model-card.json` มี `best.pt` และ `baseline.pt` พร้อม sha256 · `predictions.jsonl` และ `baseline_predictions.jsonl` มีบรรทัดเท่ากัน และ `imgsz` · `conf_threshold` ของสองไฟล์เท่ากัน (PR-34) (ถ้ายังไม่มีไฟล์ บันทึกเป็น "ไม่ผ่าน · ยังไม่มีผลระยะ M") | P2 |
| TC-FR12-1 | FR-12 · NFR-05 NGINX ตรวจ API key | 1) `docker compose -p $COMPOSE_PROJECT exec web` ยิง `POST http://nginx:8080/v1/detect` 3 แบบ 2) อ่าน header ของคำตอบ 3) ตรวจ `hw/app/nginx/nginx.conf` | ไม่มี `Authorization` · `Bearer wrong` · `Bearer <AI_API_KEY ใน .env>` พร้อม `X-Item-Name: a9_f7_s5.jpg` | ไม่มี key → 401 · key ผิด → 401 · key ถูก → 200 body มี `boxes` `conf_threshold` `imgsz` และนับกรอบได้ `coca-cola` 9 · `fanta` 7 · `sprite` 5 · มี header `X-Upstream` และ `X-Request-Id` (32 ตัวฐาน 16) · conf มี `least_conn` (ผลสำรวจ: key ผิดได้ 200 ในโหมดจำลอง ดู EXPLORATION 4.7) | P2 |
| TC-NFR05-1 | NFR-05 ไม่มีความลับในที่เปิดเผย · รหัสผ่านเก็บเป็น hash (PR-18) | 1) `docker compose -p $COMPOSE_PROJECT exec db psql` อ่าน `password_hash` ของทุกบัญชี 2) `git ls-files hw/app/.env` ต้องว่าง (ไม่ถูก track · ค่าใน `.env.example` เป็นค่าโหมดจำลองที่โจทย์ให้เปิดเผย จึงไม่ใช้ `git grep` หาค่า) 3) เปิด 5 หน้าในเบราว์เซอร์ด้วยบัญชีที่มีสิทธิ์ ค้นค่า `AI_API_KEY` และ `SESSION_SECRET` ใน HTML 4) ค้นค่าเดียวกันใน `hw/app/logs/nginx_access.log` | ค่า `AI_API_KEY` · `SESSION_SECRET` · `SEED_PASSWORD` จาก `.env` | `password_hash` ไม่เท่ากับและไม่มีรหัสผ่านจริง ยาว ≥ 40 ตัว · `.env` ไม่ถูก track · ไม่พบค่าลับใน HTML ทั้ง 5 หน้าและใน log | P2 |
| TC-FR13-1 | FR-13 API ทดสอบ (PR-22) | 1) `POST /api/test/reset` ไม่มี key และ key ผิด 2) ส่ง 3 ไฟล์ S-WAIT(3) แล้ว S-RESET 3) ส่ง 1 ไฟล์ S-WAIT(1) 4) S-PAUSE ส่ง 2 ไฟล์ รอ 5 วินาที 5) S-RESUME → S-WAIT(3) 6) S-PAUSE → S-RESET → ส่ง 1 ไฟล์ **โดยไม่ S-RESUME** → S-WAIT(1) 7) `admin1` เปิด `/telemetry` | `X-Test-Key: wrong` · `a9_f7_s5_*.jpg` | ไม่มี key / key ผิด → 403 · หลัง reset `/api/items` ว่าง และไฟล์ข้อ 3 ได้ `data-seq` = **1** · ข้อ 4 ทั้ง 2 แถวยัง `QUEUED` `data-seq` ว่างหลัง 5 วินาที · หลัง S-RESUME ได้สถานะสุดท้าย · ข้อ 6: reset เปิด Dispatcher คืนเอง รายการได้สถานะสุดท้าย และผลรวม `data-count` ของ `upstream-row` = 1 (ตัวนับถูกล้าง) · กรณี `ENABLE_TEST_API=0` → 404 ไม่ทดสอบในรอบนี้ (ต้องเปิด project แยก) | P1 |
| TC-FR14-1 | FR-14 สุขภาพระบบ · build-stamp (PR-33) | 1) รัน `docker compose -p $COMPOSE_PROJECT up -d --build` ของ project ทดสอบเดิม (container ที่เปิดอยู่และ cache ของ build จึงเป็นการวัดแบบอุ่นเครื่อง) แล้วจับเวลาจนคำสั่งจบและ `GET /api/health` ตอบ 200 2) เปิด `/login` `/submit` `/results` `/report` `/telemetry` ด้วยบัญชีที่มีสิทธิ์ 3) อ่าน `build-stamp` | — | health → 200 `{"status":"ok"}` ภายใน **600 วินาที** · ทั้ง 5 หน้ามี `build-stamp` 1 ตัว มีข้อความ `hw-6a-6ne9uh` · `AI_MODE=mock` · รหัส commit 7 ตัวตรงกับ `git rev-parse --short HEAD` ณ เวลารัน · เวลา UTC ห่างจากเวลาเครื่องไม่เกิน 120 วินาที | P1 |
| TC-NFR07-1 | NFR-07 จอ 390 px | 1) ตั้ง viewport 390 × 844 2) เปิด 5 หน้าด้วยบัญชีที่มีสิทธิ์ (มีข้อมูล 1 แถวต่อสถานะ) 3) อ่าน `scrollWidth` 4) หา bounding box ของ `submit-send` `override-open` `override-submit` `report-export-csv` | 5 ไฟล์ `a8_f6_s6` `a7_f6_s6` `a3_f3_s3` `a0_f0_s0` `a9_f7_s5_poison` (PR-29) | ทั้ง 5 หน้า `document.documentElement.scrollWidth` ≤ 390 · ปุ่มทั้ง 4 อยู่ในช่วง x 0–390 และกดได้ · ทุก `result-row` มีคำของสถานะ (`OK` `WARN` `ALERT` `INVALID` `ERROR`) ในข้อความ | P2 |
| TC-NFR07-2 | NFR-07 · FR-06 300 แถว | 1) S-RESET 2) ส่ง 10 ชุด × 30 ไฟล์ โดยรอ `telemetry-pending` = 0 ก่อนส่งชุดถัดไป (EXPLORATION O-5) 3) `reviewer1` เปิด `/results` จับเวลาจนแถวที่ 300 แสดง | ชุดละ 30 ไฟล์ผสม 5 ชนิด | `result-row` = **300** ในหน้าเดียว ไม่มีปุ่มแบ่งหน้า · แถวบนสุด `data-seq` = 300 แถวล่างสุด = 1 · แสดงครบภายใน **5 วินาที** (เกณฑ์ที่ทีมตั้งเอง ไม่มีใน Requirement · PR-32) | P2 |

## 3. ตาราง Traceability

### 3.1 FR → Test Case

| FR | เรื่อง | Test Case |
|---|---|---|
| FR-01 | ล็อกอิน | TC-FR01-1 · TC-G12-3 |
| FR-02 | ส่งภาพเป็นชุด | TC-G1-1 · TC-G1-2 · TC-G2-1 · TC-G2-2 · TC-G3-1 |
| FR-03 | Outbox และเพดานคิว | TC-G6-1 · TC-G6-2 · TC-G6-3 · TC-G6-4 · TC-G1-1 (ไม่บันทึกบางส่วน) |
| FR-04 | Dispatcher | TC-G4-1 · TC-G4-2 · TC-G5-1 · TC-G5-2 |
| FR-05 | คิดสถานะ | TC-R1-1 ถึง TC-R1-6 · TC-R2-1 · TC-R2-2 · TC-R3-1 ถึง TC-R3-5 · TC-R4-1 ถึง TC-R4-6 · TC-PRI-1 ถึง TC-PRI-4 · TC-MOCK-1 |
| FR-06 | หน้าผล | TC-FR06-1 · TC-NFR07-2 · TC-MOCK-1 |
| FR-07 | แก้ผล | TC-G8-1 · TC-G8-2 · TC-G8-3 |
| FR-08 | รายงานรายวัน | TC-G9-1 · TC-G9-2 · TC-G9-3 · TC-G9-4 · TC-G9-5 · TC-G10-1 · TC-G11-1 |
| FR-09 | สถานะระบบ | TC-FR09-1 · TC-FR09-2 · TC-G6-3 |
| FR-10 | สิทธิ์ตามบทบาท | TC-G12-1 · TC-G12-2 · TC-G12-3 |
| FR-11 | เทรนและวัดผล | TC-FR11-1 |
| FR-12 | Serving | TC-FR12-1 · TC-FR09-1 |
| FR-13 | โหมดจำลองและ API ทดสอบ | TC-FR13-1 · TC-MOCK-1 |
| FR-14 | สุขภาพระบบและ build-stamp | TC-FR14-1 |

### 3.2 BR → Test Case

| BR | เรื่อง | Test Case | ค่าขอบ 3 จุดที่ครอบคลุม |
|---|---|---|---|
| G1 | ขนาดชุด | TC-G1-1 · TC-G1-2 | 29 · 30 · 31 และ 0 · 1 · 2 |
| G2 | ขนาดรายการ | TC-G2-1 · TC-G2-2 | 5,242,879 · 5,242,880 · 5,242,881 ไบต์ · ชนิดผิด |
| G3 | งานด่วน | TC-G3-1 | 4 · 5 · 6 |
| G4 | ลำดับ 4 : 1 | TC-G4-1 · TC-G4-2 | ด่วนติดกัน 3 → ด่วนได้ · 4 → ปกติ · ไม่มีปกติรอ → ติดกันได้ |
| G5 | ลองซ้ำ 3 ครั้ง | TC-G5-1 · TC-G5-2 | ล้ม 2 สำเร็จครั้ง 3 · ล้ม 3 → ERROR · ไม่มีครั้ง 4 |
| G6 | เพดาน 429 | TC-G6-1 · TC-G6-2 · TC-G6-3 · TC-G6-4 | P + n = 199 (ใน S-FILL) · 200 · 201 · เกิน 8 → 60 · เกิน 9 → 120 · เกิน 20 (n 30) → 180 · สองชุดพร้อมกัน |
| G7 | ลำดับสถานะ | TC-PRI-1 · TC-PRI-2 · TC-PRI-3 · TC-PRI-4 · TC-R4-2 · TC-R4-3 | INVALID > ALERT · INVALID > WARN · ALERT > WARN (2 ทาง) |
| G8 | การแก้ผล | TC-G8-1 · TC-G8-2 · TC-G8-3 · TC-G12-2 · TC-G12-3 | 9 · 10 · 11 ตัวอักษร · 9 code point ที่ UTF-16 ยาว 10 |
| G9 | อัตราปกติรายวัน | TC-G9-1 · TC-G9-2 · TC-G9-3 · TC-G9-4 · TC-G9-5 | 33.3 · 6.3 · 66.7 · 28.8 · 23:59:59 · 00:00:00 · 00:00:01 · ตัวหารมี ALERT |
| G10 | สีแดงในรายงาน | TC-G10-1 · TC-G9-1 · TC-G9-5 | 59.9 · 60.0 · 60.1 · 241/402 ปัดเป็น 60.0 |
| G11 | ไฟล์ CSV | TC-G11-1 · TC-G9-3 · TC-G9-5 | — |
| G12 | สิทธิ์ | TC-G12-1 · TC-G12-2 · TC-G12-3 · TC-FR01-1 | — |
| R1 | สต็อกรวม | TC-R1-1 ถึง TC-R1-6 | T 9 · 10 · 11 และ 19 · 20 · 21 |
| R2 | ยี่ห้อหมด | TC-R2-1 · TC-R2-2 · TC-R3-1 · TC-R3-2 · TC-R4-2 · TC-R4-3 · TC-PRI-3 | N 0 · 1 · 2 |
| R3 | ยี่ห้อใกล้หมด | TC-R3-1 ถึง TC-R3-5 · TC-PRI-4 | N 2 · 3 · 4 (และ N 1) |
| R4 | ภาพใช้ไม่ได้ | TC-R4-1 ถึง TC-R4-6 · TC-PRI-2 | T 0 · 1 · 2 และ 44 · 45 · 46 |

### 3.3 NFR → Test Case (เฉพาะที่ทดสอบในโหมดจำลอง)

| NFR | Test Case |
|---|---|
| NFR-05 | TC-FR12-1 · TC-NFR05-1 |
| NFR-06 | TC-FR14-1 (600 วินาที) · TC-G1-1 (30 รายการใน 60 วินาที) |
| NFR-07 | TC-NFR07-1 · TC-NFR07-2 · TC-FR06-1 |
| NFR-01 ถึง NFR-04 · NFR-08 | วัดในระยะ C และ M (`summary.json` · `failover_timeline.json` · `heartbeat.jsonl`) ไม่อยู่ใน Test Plan นี้ |

## 4. Entry และ Exit Criteria

### Entry Criteria

1. `docker compose up -d --build` สำเร็จ ทั้ง 5 service (`web` `db` `nginx` `mock-ai-0` `mock-ai-1`) `healthy`
2. `.env` มาจาก `.env.example` โดยไม่แก้ (`BUG_MODE=0`)
3. `POST /api/test/reset` ตอบ 200

### Exit Criteria (ส่งมอบได้เมื่อครบทุกข้อ)

| # | เงื่อนไข | ตัวเลข |
|---|---|---|
| E1 | Test Case ระดับ P1 ผ่าน | **100%** (49 จาก 49 ข้อ) |
| E2 | Test Case ทั้งหมดผ่าน | **≥ 95%** (≥ 58 จาก 61 ข้อ) และข้อที่ไม่ผ่านต้องจัดสาเหตุเป็น เว็บผิด / แผนผิด / สคริปต์ผิด ครบ 100% |
| E3 | ข้อบกพร่องที่ยังเปิดอยู่ระดับรุนแรงสูง (ทำให้สถานะผิด · ข้อมูลรั่วข้ามหน่วยงาน · รับชุดที่ต้องปฏิเสธ) | **0 ข้อ** |
| E4 | ตาราง Traceability: FR และ BR ที่มี Test Case ผ่านอย่างน้อย 1 ข้อ | **30 จาก 30** (FR 14 + BR 16) |
| E5 | ชุด 30 รายการได้สถานะสุดท้าย (TC-G1-1) | **≤ 60 วินาที** |
| E6 | รันชุด Test Case ทั้งหมดซ้ำ 2 รอบติดกันได้ผลเหมือนกัน (ไม่มี flaky) | **0 ข้อ** ที่ผลต่างกันระหว่างรอบ |

### Suspension Criteria

หยุดรันและแจ้งทีมเว็บเมื่อ `/api/health` ไม่ตอบ 200 เกิน 60 วินาที หรือ `POST /api/test/reset` ไม่ตอบ 200 · กลับมารันใหม่ทั้งชุดหลังแก้

## 5. ความเสี่ยงของแผนและการลดความเสี่ยง

| ความเสี่ยง | ผลกระทบ | วิธีลด |
|---|---|---|
| ส่งชุดติดกันเร็วจนชนเพดาน G6 (EXPLORATION O-5) | TC-NFR07-2 · TC-G10-1 ล้มเพราะ 429 ไม่ใช่เพราะเว็บผิด | รอ `telemetry-pending` = 0 ก่อนส่งชุดถัดไป |
| TC-FR09-2 หยุด `mock-ai-1` แล้วไม่ start คืน | TC ถัดไปล้มทั้งหมด | `start` ใน `finally` และตรวจ health ใน `beforeEach` |
| TC-G9-4 ขึ้นกับเวลาที่รัน | ส่วน UI ตรวจได้แค่ "วันนี้ตามเวลาไทย" | ใช้ unit test `bangkokDate()` สำหรับค่าขอบ 23:59:59 · 00:00:00 · 00:00:01 · ถ้ารันช่วง 00:00–06:59 น. ไทย ตรวจเพิ่มว่าไม่ใช่วันที่ UTC |
| Dispatcher ที่หยุดค้างจาก TC ที่ล้มกลางคัน | ลำดับ G4 และ P ของ G6 เพี้ยน | `afterEach` เรียก S-RESUME ทุกข้อ · `beforeEach` เรียก S-RESET |
| หลายข้อรันพร้อมกันแล้ว reset ทับกัน (PR-04) | ผลทั้งชุดเชื่อไม่ได้ · E6 ล้ม | `workers: 1` · `fullyParallel: false` · ห้ามรันพร้อมงานอื่นบนเว็บเดียวกัน |
| คำสั่ง docker ชี้ผิด project (PR-21) | หยุด container ของ project อื่น | ทุกคำสั่งใส่ `-p $COMPOSE_PROJECT` ที่อ่านจาก env |
| ชื่อไฟล์ตัวพิมพ์ใหญ่ไม่ถูกแยก (O-1) | สถานะที่คาดผิด | ข้อมูลทดสอบทุกไฟล์เป็นตัวพิมพ์เล็ก |

## 6. ตารางเวลาและผู้รับผิดชอบ

| ขั้น | งาน | ผู้ทำ |
|---|---|---|
| D2 | เขียน Test Plan ฉบับนี้ | yolo1 (Claude) |
| D3 | ตรวจแผน (ผู้ตรวจ: yolo1 Claude Code คนละบทสนทนา · ไม่ใช่ข้ามค่าย เพราะไม่มีบัญชี Codex) แล้วแก้ข้อรุนแรงสูงทั้ง 6 ข้อ | ผู้ตรวจ yolo1 · ผู้แก้ yolo1 |
| D4 | เขียน Playwright ทุก Test Case ใน `hw/test/e2e/` พร้อม GIF ต่อข้อ | yolo1 |
| D5 | รันกับ `BUG_MODE=1` โดยไม่เปิด `BUGS-SECRET.md` | ตามแผน B |
