# พรอมต์ที่ใช้จริง · CoolerCheck

บันทึกตามลำดับเวลา · คำตอบของ AI อยู่ใน [results/answers/](results/answers/)

## ขั้นเตรียม · ระยะ A (A1–A4) · B1 · B2

**เครื่องมือ:** Claude Code (Opus 5.5) บนเครื่องเรา · 20 ธันวาคม 2569

พรอมต์ของผู้ใช้ในการสนทนาที่ทำให้เกิดงานช่วงนี้ (คัดลอกตามจริง):

```text
เขียนแผนมาให้หน่อยว่าต้องทำอะไรยังไงบ้างแบบละเอียด แต่ยังไม่ต้องเริ่มทำ
```

```text
ทำให้เลยได้ไหมที่ทำได้ฉันจะกลับมาดูอีกที
```

ไม่มีพรอมต์แยกรายขั้น: Claude Code อ่านโจทย์กลางและไฟล์โจทย์แล้วทำ A1–A4 · B1 · B2 ต่อกันในรอบเดียว
คำตอบ: [A1-A4.md](results/answers/A1-A4.md) · [B1-B2.md](results/answers/B1-B2.md)

## B3 · ให้ทีม AI สร้างโค้ด

**เครื่องมือ:** `agent-team` ใน container `multi-account` · บัญชี `yolo1` (Claude) · run `cwn6a-20261220-222722` · 20–21 ธันวาคม 2569

พรอมต์ของผู้ใช้ที่กำหนดทีม (คัดลอกตามจริง):

```text
โดนที่ yolo1 ของฉันมี quota มากกว่า yolo2 ให้เน้นไปที่ yolo1 และไม่ต้องใช้ cyolo1 เพราะฉันไม่มี codex
```

พรอมต์ที่ส่งให้แต่ละบล็อก (คัดลอกจาก `graph.json` ของ run):

<details><summary>B01 · โครง Docker Compose และ Next.js</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B01 (1 ใน 13 บล็อก): โครง Docker Compose และ Next.js
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · สร้าง docker-compose.yml · .env.example (ค่าตาม DESIGN หัวข้อ 7 ส่วนที่ 1) · web/Dockerfile · web/package.json (Next.js App Router + TypeScript + pg ล็อกรุ่นด้วย package-lock.json) · หน้าเปล่าพอร์ต 3430 · /api/health ที่ต่อฐานข้อมูลจริง · healthcheck ทุก service · mount .git แบบอ่านอย่างเดียวตาม DESIGN 6.8 · ห้ามใส่ key หรือรหัสผ่านจริงในไฟล์ใด อ่านจาก environment เท่านั้น · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/docker-compose.yml (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): docker compose config ผ่าน และมี service web db nginx mock-ai-0 mock-ai-1 ครบ
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก docker-compose.yml)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B02 · โลโก้</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B02 (1 ใน 13 บล็อก): โลโก้
รายละเอียดงาน: โลโก้แบนเรียบ 2 สี ไม่มีตัวอักษร: ตู้แช่เครื่องดื่มมีขวด 3 ขวด ห้ามใช้เครื่องหมายการค้าของยี่ห้อจริง · ตอบเป็นโค้ด SVG ล้วน ไม่มี code fence ไม่มีคำอธิบาย
ผลของบล็อกนี้คือเนื้อหาของไฟล์ /workspace/plans/cwn6a/app/web/public/logo.svg — ตอบเป็นเนื้อหาไฟล์ฉบับเต็มในคำตอบ ไม่ต้องเขียนไฟล์เอง (ระบบบันทึกคำตอบที่ชนะลงไฟล์นี้ให้)
เกณฑ์เสร็จ (ต้องตรวจได้): SVG ไฟล์เดียวที่ถูกต้องตาม XML viewBox จัตุรัส 2 สี อ่านออกที่ 32 px ไม่มีตัวอักษรและไม่มีลิงก์ภายนอก
ห้ามแก้หรือลบไฟล์ใด ๆ ใน app/
ตอบเนื้อหาไฟล์ฉบับเต็มเท่านั้น
```

</details>

<details><summary>B03 · Schema PostgreSQL และ seed</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B03 (1 ใน 13 บล็อก): Schema PostgreSQL และ seed
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · สร้าง web/db/schema.sql ตาม ER หัวข้อ 2 (index สำหรับ status+urgent+submitted_at และ unit+submitted_at) · web/db/migrate.ts รันตอนเริ่มเว็บ · seed 4 บัญชีด้วยรหัสผ่านที่ hash แล้ว เฉพาะ AI_MODE=mock · web/lib/db.ts (pool ใน globalThis) · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/web/db/schema.sql (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): รันซ้ำ 2 ครั้งบนฐานข้อมูลเปล่าและฐานข้อมูลเดิมไม่ error และมี 4 บัญชีเมื่อ AI_MODE=mock
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/docker-compose.yml (ผลของ B01: โครง Docker Compose และ Next.js)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก web/db/schema.sql)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B04 · กติกาธุรกิจและ unit test ทุกค่าขอบ</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B04 (1 ใน 13 บล็อก): กติกาธุรกิจและ unit test ทุกค่าขอบ
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · และ /workspace/plans/cwn6a/spec/TEST-DATA.md /workspace/plans/cwn6a/spec/BUGS-SECRET.md · เขียน web/lib/rules.ts เป็นฟังก์ชันบริสุทธิ์: R1–R4 · G7 · ตรวจ G1 G2 G3 · เลือกกลุ่มของ G4 จาก urgent_streak · Retry-After ของ G6 · ความยาวเหตุผล G8 · อัตราปกติ G9 และสีแดง G10 คิดด้วยจำนวนเต็ม · วันตาม Asia/Bangkok · CSV G11 · ตารางสิทธิ์ G12 · web/lib/rules.test.ts ใช้ node:test · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/web/lib/rules.ts (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): unit test ครบทุกแถวของ TEST-DATA.md ผ่านทั้งหมด และ BUG_MODE=1 ทำให้ผิดเฉพาะ 3 จุดใน BUGS-SECRET.md
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/docker-compose.yml (ผลของ B01: โครง Docker Compose และ Next.js)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก web/lib/rules.ts)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B05 · Mock AI และ NGINX โหมดจำลอง</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B05 (1 ใน 13 บล็อก): Mock AI และ NGINX โหมดจำลอง
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · สร้าง nginx/nginx.conf (least_conn · max_fails=1 fail_timeout=10s · proxy_next_upstream error timeout non_idempotent · proxy_connect_timeout 2s · log_format hw · ตรวจ API key) และ mock-ai/ ตาม DESIGN หัวข้อ 5 และ 7 ส่วนที่ 3: poison · fail2 อ่านจาก X-Attempt · MOCK_DELAY_MS · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/nginx/nginx.conf (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): curl ผ่าน nginx ได้ header X-Upstream และ X-Request-Id ล็อกตรงรูปแบบ hw และหยุด mock-ai-1 แล้วคำขอถัดไปยังได้ 200
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/docker-compose.yml (ผลของ B01: โครง Docker Compose และ Next.js)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก nginx/nginx.conf)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B06 · Outbox และ Dispatcher</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B06 (1 ใน 13 บล็อก): Outbox และ Dispatcher
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · ทำ DESIGN หัวข้อ 6 ทั้งหมด: รับชุดใน transaction พร้อม advisory lock · หยิบงานโดยล็อก dispatcher_state · ส่งพร้อมกัน 16 ตัว · ลองซ้ำ 3 ครั้ง timeout 60 วินาที · กู้รายการ PROCESSING ตอนเปิดใหม่ · upstream_stats จาก X-Upstream ที่อาจมีหลายที่อยู่ · pause/resume/reset · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน · ใช้ค่าคาดหวังจากผลของ B13 ใน test ของ Dispatcher ถ้าเห็นว่าค่าใดขัดกับ DESIGN ให้รายงานพร้อมเหตุผล ห้ามแก้ให้ตรงเงียบ ๆ
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/web/dispatcher/index.ts (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): ทดสอบกับฐานข้อมูลและ mock จริง: ลำดับ ด4 ป1 ด4 ป1 ด2 ป8 · fail2 ได้ attempts 3 · poison ได้ ERROR attempts 3 · ส่งพร้อมกันหลายชุดแล้ว P ไม่เกิน 200
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/web/db/schema.sql (ผลของ B03: Schema PostgreSQL และ seed)
- /workspace/plans/cwn6a/app/web/lib/rules.ts (ผลของ B04: กติกาธุรกิจและ unit test ทุกค่าขอบ)
- /workspace/plans/cwn6a/app/nginx/nginx.conf (ผลของ B05: Mock AI และ NGINX โหมดจำลอง)
- {{file:B13}} (ผลของ B13: ค่าคาดหวังของ Dispatcher)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก web/dispatcher/index.ts)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B07 · API ของเว็บ</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B07 (1 ใน 13 บล็อก): API ของเว็บ
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · สร้าง API: auth login/logout · submit (422 · 429 พร้อม Retry-After) · items · resubmit · override · report และ report.csv · telemetry · test/reset และ test/dispatcher (เปิดเมื่อ ENABLE_TEST_API=1 และ X-Test-Key ตรง) · เรียกกติกาจาก web/lib/rules.ts เท่านั้น ไม่เขียนตัวเลขกติกาซ้ำ · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/web/app/api/submit/route.ts (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): ทุกเส้นทางตรวจสิทธิ์ที่ server: ไม่ล็อกอินได้ 401 บทบาทผิดได้ 403 และ staff2 อ่านรายการของ U1 ไม่ได้
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/web/db/schema.sql (ผลของ B03: Schema PostgreSQL และ seed)
- /workspace/plans/cwn6a/app/web/lib/rules.ts (ผลของ B04: กติกาธุรกิจและ unit test ทุกค่าขอบ)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก web/app/api/submit/route.ts)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B08 · หน้าเว็บทุกหน้า</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B08 (1 ใน 13 บล็อก): หน้าเว็บทุกหน้า
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · สร้าง /login /submit /results /report /telemetry และ build-stamp ทุกหน้า · ภาษาไทย · สถานะมีคำกำกับทุกครั้ง · ใช้ได้ที่จอกว้าง 390 px · /results อัปเดตเองทุก 1 วินาที · แสดงจำนวนขวดแยก 3 ยี่ห้อและยอดรวม · หลังแก้ผลแสดงสถานะเดิม ผู้แก้ เวลา เหตุผล · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน · โลโก้อยู่ที่ /logo.svg (บล็อก B12 จะวางไฟล์ให้) ต้องไม่พังถ้ายังไม่มีไฟล์
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/web/app/results/page.tsx (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): data-testid และ data-* ครบทุกตัวใน DESIGN หัวข้อ 7 ส่วนที่ 4 และหน้า /results แสดง 300 แถวได้
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/web/app/api/submit/route.ts (ผลของ B07: API ของเว็บ)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก web/app/results/page.tsx)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B09 · เตรียมข้อมูล เทรน และวัด validation</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B09 (1 ใน 13 บล็อก): เตรียมข้อมูล เทรน และวัด validation
รายละเอียดงาน: อ่าน /workspace/plans/cwn6a/spec/PROBLEM.md หัวข้อ 2 3 6 และ /workspace/plans/cwn6a/spec/README_hw.md หัวข้อ 'รูปแบบของไฟล์ผล' · สร้าง ai/train/prepare_data.py train.py eval_val.py · SEED คิดจาก NONCE · เขียน split.json train-config.json train-log.csv (ทุก optimizer step) val-log.csv (ทุก epoch) model-card.json curves.png DATA-CARD.md · หยุดเองก่อนครบ 55 นาที · YOLO11s imgsz ปรับได้ · บันทึก baseline.pt เมื่อจบ epoch ที่ 3 · ห้ามแตะ Test Set (ลบออกทันทีหลังดาวน์โหลด) · เลือก checkpoint และ conf_threshold จาก validation ด้วย status_agreement · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/ai/train/train.py (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): โหมด --smoke กับข้อมูลชุดเล็กสร้างไฟล์ครบและตรง schema ทุกช่อง ทุกบรรทัดมี tag ที่ถูก
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/docker-compose.yml (ผลของ B01: โครง Docker Compose และ Next.js)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก ai/train/train.py)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B10 · Serving บน 2 GPU</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B10 (1 ใน 13 บล็อก): Serving บน 2 GPU
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · สร้าง ai/serve/server.py (FastAPI micro-batching · MAX_BATCH · รอ 5 ms) · 1–4 process ต่อ GPU พอร์ต 8101–8104 และ 8201–8204 · nginx_c1.conf nginx_c2.conf nginx.conf (c3) · cluster.sh มีคำสั่ง up-c1 up-c2 up-c3 stop-gpu1 down และรอจนพร้อม · ตั้ง CUDA_VISIBLE_DEVICES ต่อกลุ่ม · API key อยู่ในไฟล์แยกที่ include · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/ai/serve/cluster.sh (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): bash -n ผ่าน · nginx -t ผ่านทั้ง 3 ไฟล์ · server ในโหมด fake model ตอบตรง contract
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/docker-compose.yml (ผลของ B01: โครง Docker Compose และ Next.js)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก ai/serve/cluster.sh)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B11 · วัดชุดลับ loadgen failover และ dashboard</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B11 (1 ใน 13 บล็อก): วัดชุดลับ loadgen failover และ dashboard
รายละเอียดงาน: อ่าน /workspace/plans/cwn6a/spec/README_hw.md หัวข้อ 'การวัดคุณภาพบนชุดวัดผลลับ' 'การวัด Serving' และ 'ระบบหลักฐาน' ทั้งหมด · สร้าง ai/eval/eval_hidden.py (ลำดับ ORDER · พร้อมกัน 4 · ไม่ส่งซ้ำ) · ai/loadgen/loadgen.py (c1 c2 c3 ตามกติกาหยุด) · ai/loadgen/failover.py · ai/loadgen/summarize.py · dashboard/ (4 ช่องตามขั้นที่ 4) · dashboard/capture.py จับภาพทุก 20 วินาทีพร้อมเบลออีเมล ยอดเงิน และ key · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/ai/loadgen/loadgen.py (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): รันกับ mock แล้ว summary.json คำนวณซ้ำจาก loadgen_raw.jsonl ได้ตรง และนิยาม percentile ผ่านตัวอย่าง 20 ค่าในโจทย์
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- /workspace/plans/cwn6a/app/ai/train/train.py (ผลของ B09: เตรียมข้อมูล เทรน และวัด validation)
- /workspace/plans/cwn6a/app/ai/serve/cluster.sh (ผลของ B10: Serving บน 2 GPU)
ห้ามแก้หรือลบไฟล์ของบล็อกอื่น เขียนเฉพาะไฟล์ที่ระบุในรายละเอียดงานของบล็อกนี้ (ไฟล์หลัก ai/loadgen/loadgen.py)
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>B13 · ค่าคาดหวังของ Dispatcher</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B13 (1 ใน 13 บล็อก): ค่าคาดหวังของ Dispatcher
รายละเอียดงาน: อ่าน /workspace/plans/cwn6a/spec/REQUIREMENTS.md /workspace/plans/cwn6a/spec/DESIGN.md หัวข้อ 6 และ /workspace/plans/cwn6a/spec/TEST-DATA.md · คำนวณด้วยมือทีละขั้น ห้ามเดา: (1) ลำดับหยิบงานเมื่อค้างด่วน 4 ปกติ 1 ด่วน 4 ปกติ 1 ด่วน 2 ปกติ 8 ตามตัวอย่างใน TEST-DATA (2) ลำดับเมื่อมีด่วนอย่างเดียว 7 รายการ (3) ลำดับเมื่อ urgent_streak=4 ค้างมาจากรอบก่อนแล้วมีปกติเข้ามา 1 (4) attempts และสถานะสุดท้ายของ fail2 และ poison (5) รับหรือปฏิเสธเมื่อ P+n เท่ากับ 199 200 201 พร้อม Retry-After · โครง JSON: {"cases":[{"id","input","expected","reason"}]} · ผู้ตัดสินต้องใส่ JSON ฉบับเต็มที่ถูกในช่อง answer
ผลของบล็อกนี้คือเนื้อหาของไฟล์ /workspace/plans/cwn6a/app/web/dispatcher/expected.json — ตอบเป็นเนื้อหาไฟล์ฉบับเต็มในคำตอบ ไม่ต้องเขียนไฟล์เอง (ระบบบันทึกคำตอบที่ถูกลงไฟล์นี้ให้)
เกณฑ์เสร็จ (ต้องตรวจได้): JSON ล้วน มีครบ 5 กรณี ทุกกรณีมี input expected และ reason ที่อ้างรหัส BR หรือหัวข้อ DESIGN
ห้ามแก้หรือลบไฟล์ใด ๆ ใน app/
ตอบเนื้อหาไฟล์ฉบับเต็มเท่านั้น
```

</details>

<details><summary>B12 · รวมระบบและ smoke test</summary>

```text
เป้าหมายรวมของโปรเจกต์: สร้างระบบ CoolerCheck (แทร็ก A นับขวด 3 ยี่ห้อ) ป้ายเครื่อง hw-6a-6ne9uh: เว็บ Next.js พอร์ต 3430 + PostgreSQL Outbox + Dispatcher + โหมดจำลอง (nginx · mock-ai-0 · mock-ai-1) เปิดด้วย docker compose 3 คำสั่ง และชุด AI: เทรน YOLO11s · FastAPI micro-batching บน 2 GPU · วัดผล · loadgen · failover · Live Training Dashboard ตามสเปกใน /workspace/plans/cwn6a/spec/ ทุกข้อ
คุณรับผิดชอบบล็อก B12 (1 ใน 13 บล็อก): รวมระบบและ smoke test
รายละเอียดงาน: อ่านก่อนเริ่ม: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/REQUIREMENTS.md · แก้จุดที่แต่ละบล็อกต่อกันไม่ลงตัว · เขียน test/smoke.mjs ที่ไล่ V1–V17 ตาม DESIGN หัวข้อ 7 ส่วนที่ 5 · รันสิ่งที่รันได้ใน container แล้วบันทึกผลจริงใน TEST.md ข้อที่ยังไม่ได้รันให้เขียนว่ายังไม่ได้รัน · สภาพแวดล้อม: docker ใน container นี้ใช้ทดสอบได้ ให้ตั้ง COMPOSE_PROJECT_NAME=cwn6a-<รหัสบล็อก> ไม่เปิดพอร์ตชนบล็อกอื่น (ทดสอบผ่าน docker network หรือพอร์ตสุ่ม) และ down -v เฉพาะ project ของตัวเองเมื่อทดสอบเสร็จ ห้ามแตะ container อื่น · ห้ามรัน git commit/push · ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน · คัดลอก SVG จากผลของ B02 ไปที่ web/public/logo.svg และ JSON จากผลของ B13 ไปที่ web/dispatcher/expected.json (ตัด code fence ถ้ามี)
ไฟล์ผลที่ต้องเขียน: /workspace/plans/cwn6a/app/TEST.md (โฟลเดอร์ทำงานร่วมของทีม = /workspace/plans/cwn6a/app)
เกณฑ์เสร็จ (ต้องตรวจได้): npm ci และ npm run build ผ่าน · unit test ผ่านทั้งหมด · สคริปต์ smoke ตรวจ V1–V17 มีครบ และ TEST.md บันทึกผลจริงรวมข้อที่ไม่ผ่าน
ไฟล์ของบล็อกก่อนหน้าที่ต้องอ่านก่อนเริ่ม (อ่านเองจากไฟล์ ไม่ต้องให้ใครส่งเนื้อหามา):
- {{file:B02}} (ผลของ B02: โลโก้)
- /workspace/plans/cwn6a/app/web/dispatcher/index.ts (ผลของ B06: Outbox และ Dispatcher)
- /workspace/plans/cwn6a/app/web/app/results/page.tsx (ผลของ B08: หน้าเว็บทุกหน้า)
- /workspace/plans/cwn6a/app/ai/loadgen/loadgen.py (ผลของ B11: วัดชุดลับ loadgen failover และ dashboard)
บล็อกนี้เป็นบล็อกรวมระบบ/ทดสอบสุดท้าย (รันคนเดียว) แก้ไฟล์ของบล็อกอื่นได้เท่าที่จำเป็นเพื่อรวมและทดสอบ
ห้ามทำงานนอกโฟลเดอร์ app/ ของแผนนี้
เมื่อเสร็จ ตอบสั้น ๆ 1–2 บรรทัดว่าเขียนไฟล์อะไร (path) และผ่านเกณฑ์เสร็จหรือไม่
```

</details>

<details><summary>FIX1 · แก้ไขหลังรวมระบบ (run cwn6a-fix1)</summary>

```text
คุณดูแลการแก้ไขหลังรวมระบบของแอปที่ /workspace/plans/cwn6a/app (สเปก: /workspace/plans/cwn6a/spec/DESIGN.md และ /workspace/plans/cwn6a/spec/README_hw.md หัวข้อ "ข้อกำหนดของเว็บเพื่อการตรวจ")
ในการส่งงานจริง แอปนี้จะอยู่ที่ <repo>/hw/app ดังนั้น .git ของ repository อยู่ที่ ../../.git ไม่ใช่ ../.git
1) แก้ค่าเริ่มต้นของ GIT_DIR_HOST ทั้งใน docker-compose.yml และ .env.example ให้ถูก และแก้ข้อความใน TEST.md ที่บอกว่า ../.git ถูกต้อง
2) ทำให้ npm audit ของ web ไม่มีช่องโหว่ระดับ high ถ้าทำได้โดยไม่เปลี่ยน major version ของ next (ห้าม --force) ถ้าทำไม่ได้ให้บันทึกเหตุผลใน TEST.md
3) ทดสอบในโครงจริง: สร้าง git repo ชั่วคราวใน /workspace/plans/_tmp_a คัดลอกแอปไปที่ hw/app (ไม่เอา node_modules .next logs/*.log) commit แล้ว git clone ไปอีกโฟลเดอร์ จากนั้นใน hw/app ของตัว clone รันแค่ cp .env.example .env และ docker compose up -d --build (COMPOSE_PROJECT_NAME=cwn6a-fix · ตั้ง WEB_PORT ให้ไม่ชนพอร์ตอื่น) ต้องได้ /api/health 200 และ build-stamp แสดง hw-6a-6ne9uh กับรหัส commit ของ clone ตรงกับ git rev-parse --short HEAD และ git status ใน clone ต้องไม่มีโฟลเดอร์ .git แปลกปลอมเพิ่ม
4) รัน test/smoke.mjs V1-V17 ครบกับ clone นั้น และทดสอบ V16 ตามสเปกตรง ๆ: docker compose stop mock-ai-1 รอ 10 วินาที ส่ง 20 รายการ ต้องจบโดยไม่มี ERROR ครบ 20
5) ถ้าเจอบั๊กในแอปให้แก้ที่ /workspace/plans/cwn6a/app แล้วทดสอบซ้ำ ห้ามแก้ test ให้ผ่านโดยไม่แก้สาเหตุ ห้ามเปลี่ยนกติกาธุรกิจ
6) เสร็จแล้ว docker compose -p cwn6a-fix down -v ลบ /workspace/plans/_tmp_a และลบ web/node_modules web/.next และ __pycache__ ใน /workspace/plans/cwn6a/app · เพิ่มหัวข้อ "แก้ไขหลังรวมระบบ" ใน TEST.md พร้อมผลจริง
ห้ามแตะ container อื่น ห้าม git push ห้ามเช่าเครื่องหรือเรียกบริการที่เสียเงิน ต้องจบก่อนนาทีที่ 35 และตอบเป็นผลสุดท้าย ไม่ใช่สถานะรอผล
```

</details>

ผล: [plan/REPORT.md](plan/REPORT.md) · [app/TEST.md](app/TEST.md)
