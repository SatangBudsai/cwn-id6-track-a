# Design · CoolerCheck

**ข้อ 10 CoolerCheck** · แทร็ก A · เลขผู้สอบ 6 · ป้ายเครื่อง `hw-6a-6ne9uh` · [ไฟล์โจทย์](https://github.com/Tuchsanai/Teaching_CWN2026/blob/main/05_Final_Homework/problems/10_coolercheck.md) · [โจทย์กลาง](https://github.com/Tuchsanai/Teaching_CWN2026/blob/main/05_Final_Homework/README.md)

| หัวข้อ | เนื้อหา |
|---|---|
| 1–4 | Mermaid 4 ภาพ: Architecture · ER · Sequence · State |
| 5 | API contract ระหว่าง Dispatcher กับ NGINX |
| 6 | Outbox และ Dispatcher (G3 · G4 · G5 · G6) |
| 7 | ข้อกำหนดของเว็บเพื่อการตรวจ ครบ 5 ส่วน |

## 1. Architecture

```mermaid
flowchart LR
    subgraph LOCAL["เครื่องเรา (docker compose)"]
        B["เบราว์เซอร์"]
        W["เว็บ Next.js<br/>พอร์ต 3430<br/>กติกา R1-R4 G1-G12"]
        D["Dispatcher<br/>4 ต่อ 1 และลองซ้ำ 3 ครั้ง"]
        P[("PostgreSQL<br/>Outbox")]
    end
    subgraph RENT["เครื่องที่เช่า 1 โหนด 2 GPU"]
        N["NGINX 8080<br/>API key และ least_conn"]
        G0["GPU 0<br/>FastAPI 8101-8104<br/>YOLO11s"]
        G1["GPU 1<br/>FastAPI 8201-8204<br/>YOLO11s"]
    end
    subgraph MOCK["โหมดจำลอง (แทนเครื่องที่เช่า)"]
        MN["nginx"]
        M0["mock-ai-0"]
        M1["mock-ai-1"]
    end
    B -->|"ภาพเป็นชุด"| W
    W <--> P
    D <--> P
    D -->|"AI_MODE=gpu<br/>HTTP และ API key"| N
    N --> G0
    N --> G1
    D -->|"AI_MODE=mock"| MN
    MN --> M0
    MN --> M1
```

- เครื่องที่เช่าเรียกกลับมาหาเครื่องเราไม่ได้ Dispatcher จึงเป็นฝ่ายเรียก NGINX เสมอ · ไม่มีโบรกเกอร์ข้อความ คิวงานอยู่ใน PostgreSQL
- กติกาคิดที่เว็บ ฝั่ง AI ส่งกลับเฉพาะผลของโมเดล · โหมดจำลองกับโหมด GPU ต่างกันแค่ `AI_BASE_URL` `AI_API_KEY` และ `AI_MODE` ใน `.env`

## 2. ER

```mermaid
erDiagram
    users ||--o{ batches : "ส่ง"
    batches ||--|{ items : "มี"
    items ||--o{ overrides : "ถูกแก้"
    users ||--o{ overrides : "แก้"
    users {
        int id PK
        text username UK
        text password_hash
        text role "submitter reviewer admin"
        text unit "U1 U2 หรือ null"
    }
    batches {
        bigint id PK
        int submitted_by FK
        text unit
        boolean urgent
        int item_count
        timestamptz created_at
    }
    items {
        bigint id PK
        bigint batch_id FK
        text item_name
        text unit
        boolean urgent
        bytea image
        text mime
        text status
        text original_status
        int seq
        int attempts
        text upstream
        text request_id
        jsonb raw
        jsonb answer
        text error
        timestamptz submitted_at
        timestamptz picked_at
        timestamptz finished_at
    }
    overrides {
        bigint id PK
        bigint item_id FK
        int reviewer_id FK
        text from_status
        text to_status
        text reason
        timestamptz created_at
    }
    dispatcher_state {
        int id PK "มีแถวเดียว"
        boolean paused
        int last_seq
        int urgent_streak
    }
    upstream_stats {
        text upstream PK
        int answer_count
        timestamptz last_ok_at
        timestamptz last_fail_at
    }
```

`original_status` คือสถานะแรกที่ระบบให้ ไม่เปลี่ยนแม้แก้หลายครั้ง · `status` คือสถานะปัจจุบันที่รายงานใช้

## 3. Sequence

```mermaid
sequenceDiagram
    actor U as พนักงานขาย
    participant W as เว็บ
    participant P as PostgreSQL
    participant D as Dispatcher
    participant N as NGINX
    participant G as GPU 0 / GPU 1
    U->>W: POST /api/submit (ภาพ 1-30 ไฟล์, ด่วน)
    W->>W: ตรวจ G1 G2 G3
    W->>P: ล็อก แล้วนับ P (G6)
    alt ผิดกติกา
        W-->>U: 422 หรือ 429 พร้อม Retry-After (ไม่บันทึก)
    else ผ่าน
        W->>P: INSERT items เป็น QUEUED
        W-->>U: 201 รับแล้ว
    end
    loop จนคิวว่าง
        D->>P: หยิบตาม G4 ได้ seq เป็น PROCESSING
        loop ไม่เกิน 3 ครั้ง (G5)
            D->>N: POST /v1/detect + API key + X-Attempt
            N->>G: least_conn
            G-->>N: boxes
            N-->>D: 200 + X-Upstream + X-Request-Id
        end
        D->>D: นับกรอบเป็น answer แล้วคิด R1-R4 G7
        D->>P: บันทึกผลและสถานะ
    end
    U->>W: เปิด /results
    W->>P: SELECT เฉพาะหน่วยงานที่มีสิทธิ์ (G12)
    W-->>U: จำนวนขวดและสถานะ
```

## 4. State

```mermaid
stateDiagram-v2
    [*] --> QUEUED: รับชุด (G1 G2 G3 G6 ผ่าน)
    QUEUED --> PROCESSING: Dispatcher หยิบ (G4) ได้ seq
    PROCESSING --> PROCESSING: ไม่สำเร็จ ครั้งที่ 1 หรือ 2 (G5)
    PROCESSING --> ERROR: ไม่สำเร็จครั้งที่ 3 (G5)
    PROCESSING --> INVALID: R4
    PROCESSING --> ALERT: R1 ต่ำกว่า 10 หรือ R2
    PROCESSING --> WARN: R1 ช่วง 10-19 หรือ R3
    PROCESSING --> OK: ไม่เข้าเงื่อนไขอื่น
    state "แก้โดยผู้ตรวจทาน (G8)" as OVERRIDDEN
    OK --> OVERRIDDEN
    WARN --> OVERRIDDEN
    ALERT --> OVERRIDDEN
    INVALID --> OVERRIDDEN
    OVERRIDDEN --> [*]
    ERROR --> [*]: ส่งใหม่เป็นรายการใหม่ได้
```

## 5. API contract · Dispatcher ↔ NGINX

### 5.1 คำขอ

`POST {AI_BASE_URL}/v1/detect`

| ส่วน | ค่า |
|---|---|
| `Authorization` | `Bearer <AI_API_KEY>` (NGINX ตรวจ · ไม่ตรงตอบ 401) |
| `Content-Type` | `image/jpeg` หรือ `image/png` |
| `X-Item-Name` | ชื่อไฟล์ที่เข้ารหัสแบบ percent-encoding (mock ใช้อ่านจำนวน · โหมด GPU ไม่ใช้) |
| `X-Attempt` | `1` `2` หรือ `3` |
| body | ไบต์ของไฟล์ภาพต้นฉบับ ไม่ย่อ ไม่แปลงเป็น base64 |

### 5.2 คำตอบ

```json
{"boxes": [{"cls": "coca-cola", "conf": 0.9134, "xyxy": [412, 130, 498, 402]}],
 "conf_threshold": 0.25, "imgsz": 960}
```

- `boxes` มีทุกกรอบที่ `conf` ≥ 0.10 (ทศนิยม 4 ตำแหน่ง) · `cls` เป็น `coca-cola` `fanta` หรือ `sprite` · `xyxy` เป็นพิกเซลของภาพต้นฉบับ
- `conf_threshold` และ `imgsz` ในตัวอย่างเป็นค่าสมมติ ค่าจริงเลือกจาก validation แล้วบันทึกใน `train-config.json`
- ผู้เรียกนับ `answer` = จำนวนกรอบที่ `conf` ≥ `conf_threshold` ต่อคลาส → `{"cola": 9, "fanta": 7, "sprite": 5}`
- header `X-Request-Id` (32 ตัวอักษรฐาน 16) และ `X-Upstream` มาจาก NGINX ผู้เรียกบันทึกตามที่ได้รับ

| HTTP | ความหมาย | Dispatcher ทำอะไร |
|---|---|---|
| 200 | สำเร็จ | บันทึกผล |
| 401 | API key ผิด | นับเป็นไม่สำเร็จ (G5) |
| 500 · 502 · 503 · 504 | upstream ล้มเหลว | นับเป็นไม่สำเร็จ (G5) |
| เกิน 60 วินาที หรือเชื่อมต่อไม่ได้ | — | นับเป็นไม่สำเร็จ (G5) |

`GET {AI_BASE_URL}/healthz` ตอบ 200 เมื่อ NGINX ทำงาน (ไม่ต้องใช้ key ไม่แตะโมเดล)

### NGINX บนเครื่องที่เช่า

```nginx
upstream ai {
    least_conn;
    server 127.0.0.1:8101 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8102 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8103 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8104 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8201 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8202 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8203 max_fails=1 fail_timeout=10s;
    server 127.0.0.1:8204 max_fails=1 fail_timeout=10s;
}
log_format hw '$request_id|$msec|$upstream_addr|$upstream_response_time|$request_time|$status|$request_method|$uri|hw-6a-6ne9uh';
server {
    listen 8080;
    access_log /root/hw/results/serving/nginx_access.log hw;
    error_log  /root/hw/results/serving/nginx_error.log warn;
    client_max_body_size 32m;
    add_header X-Request-Id $request_id always;
    add_header X-Upstream   $upstream_addr always;
    include /etc/nginx/api_key.conf;                 # ตั้ง $key_ok · ไม่ commit
    location /v1/ {
        if ($key_ok = 0) { return 401; }
        proxy_pass http://ai;
        proxy_set_header X-Request-Id $request_id;
        proxy_connect_timeout 2s;
        proxy_read_timeout 60s;
        proxy_next_upstream error timeout non_idempotent;
    }
}
```

โหมดจำลองใช้ค่าเดียวกัน เปลี่ยนแค่ที่อยู่ upstream เป็น `mock-ai-0` `mock-ai-1` และที่เก็บล็อกเป็น `hw/app/logs/`

## 6. การออกแบบ Outbox และ Dispatcher (G3 · G4 · G5 · G6)

ตาราง `items` คือ Outbox: 1 แถวต่อ 1 รายการ · Dispatcher ทำงานใน process เดียวกับเว็บ มีตัวส่งพร้อมกัน `DISPATCH_CONCURRENCY` = 16 ตัว · แถวเดียวของตาราง `dispatcher_state` เก็บ `paused` · `last_seq` · `urgent_streak`

### 6.1 G3 · ชุดงานด่วน (พร้อม G1 · G2)

1. `POST /api/submit` อ่านทั้งชุด แล้วตรวจ G1 → G2 → G3 ในหน่วยความจำ **ก่อน** เปิด transaction
2. ชุดด่วน (`urgent = true`) ที่มีมากกว่า 5 รายการ ตอบ 422 พร้อมข้อความ ไม่บันทึกแถวใด
3. ผ่านแล้วบันทึก `batches` 1 แถวและ `items` n แถวใน transaction เดียว ค่า `urgent` ของทุกแถวเท่ากับของชุด · ล้มระหว่างทาง rollback ทั้งชุด

### 6.2 G6 · เพดาน 200 รายการและ HTTP 429

```sql
BEGIN;
SELECT pg_advisory_xact_lock(3430);                       -- ให้การรับชุดเกิดทีละชุด
SELECT count(*) AS p FROM items
 WHERE urgent = false AND status IN ('QUEUED','PROCESSING');
-- ชุดปกติ: p + n <= 200 → INSERT · เกิน → ROLLBACK แล้วตอบ 429
COMMIT;
```

- ถ้าไม่ล็อก 2 ชุดที่ส่งพร้อมกันจะเห็นค่า P เดียวกันและรับเกิน 200 ได้
- `Retry-After = max(60, ceil((p + n - 200) / 8) * 60)` · body มีจำนวนนาทีให้หน้าเว็บแสดงใน `submit-error`
- ชุดด่วนข้ามการเทียบนี้ และไม่ถูกนับใน P

### 6.3 G4 · ลำดับ 4 : 1 และ `data-seq`

การหยิบ 1 ครั้งเป็น 1 transaction สั้น ๆ ที่ไม่รวมการเรียก AI

```sql
BEGIN;
SELECT paused, last_seq, urgent_streak FROM dispatcher_state WHERE id = 1 FOR UPDATE;
-- เลือกกลุ่ม: ไม่มีด่วนรอ → ปกติ · ไม่มีปกติรอ → ด่วน · มีทั้งคู่ → urgent_streak < 4 ? ด่วน : ปกติ
SELECT id FROM items WHERE status = 'QUEUED' AND urgent = $1
 ORDER BY submitted_at, id LIMIT 1 FOR UPDATE SKIP LOCKED;
UPDATE items SET status = 'PROCESSING', seq = $2, picked_at = now() WHERE id = $3;
UPDATE dispatcher_state SET last_seq = $2, urgent_streak = $4 WHERE id = 1;
COMMIT;
```

- `FOR UPDATE` บน `dispatcher_state` ทำให้ตัวส่ง 16 ตัวหยิบทีละตัว เลข `seq` จึงเรียงตรงกับลำดับหยิบจริง
- หยิบด่วน → `urgent_streak + 1` · หยิบปกติ → `0`
- ตัวอย่าง V9 (ปกติ 10 · ด่วน 10): ด่วน 4 → ปกติ 1 → ด่วน 4 → ปกติ 1 → ด่วน 2 → ปกติ 8 ด่วนทุกรายการจึงถูกหยิบก่อนปกติรายการที่ 3
- `paused = true` → ไม่หยิบรายการใหม่ รายการที่กำลังส่งอยู่ทำจนจบ

### 6.4 G5 · ส่งรวมไม่เกิน 3 ครั้ง

| เหตุการณ์ | สิ่งที่ทำ |
|---|---|
| เริ่มส่งแต่ละครั้ง | `attempts = attempts + 1` บันทึกก่อนส่ง แล้วแนบ header `X-Attempt` |
| HTTP 200 และแปลงคำตอบได้ | บันทึกผล → คิดสถานะ R1–R4 และ G7 |
| HTTP ไม่ใช่ 200 · เกิน 60 วินาที · เชื่อมต่อไม่ได้ · JSON ไม่ตรง schema | ยังไม่ครบ 3 ครั้ง → รอ 300 ms แล้วส่งใหม่โดยตัวส่งเดิม (ไม่กลับเข้าคิว `seq` จึงไม่เปลี่ยน) · ครบ 3 ครั้ง → `ERROR` |
| process ของเว็บถูกปิดกลางคัน | ตอนเปิดใหม่ รายการ `PROCESSING` ที่ `attempts` < 3 ถูกส่งต่อ · ครบ 3 แล้ว → `ERROR` |

ผู้ส่งงานส่งรายการ `ERROR` ใหม่ได้ด้วยปุ่ม "ส่งใหม่" ซึ่งสร้างรายการใหม่ (นับ G6 ตามปกติ) และเก็บรายการเดิมไว้

### 6.5 สถานะของ upstream ในหน้า `/telemetry`

- `X-Upstream` อาจมีหลายที่อยู่เมื่อ NGINX ย้ายคำขอ เช่น `172.20.0.6:8000, 172.20.0.5:8000` → ตัวสุดท้ายคือตัวที่ตอบ (ใช้เป็น `data-upstream` และเพิ่ม `data-count`) · ตัวก่อนหน้านับเป็นล้มเหลว
- `down` เมื่อคำขอล่าสุดที่ส่งไป upstream นั้นล้มเหลว หรือไม่มีคำตอบจาก upstream นั้นใน 30 วินาทีล่าสุดขณะที่ upstream อื่นมี · นอกนั้น `up`
- `telemetry-pending` ใช้ SQL เดียวกับ P ของ G6

### 6.6 โหมด `BUG_MODE=1`

ค่าคงที่ของกติกาทั้งหมดอยู่ใน `lib/rules.ts` ไฟล์เดียว `BUG_MODE=1` เปลี่ยนค่าคงที่ 3 ตัวของ R1 · R4 · G4 ไม่แตะโค้ดส่วนอื่น

### 6.7 การตรวจชนิดไฟล์ (G2)

รับเมื่อนามสกุลเป็น `.jpg` `.jpeg` หรือ `.png` (ไม่สนตัวพิมพ์) และไบต์ต้นไฟล์ไม่ใช่ลายเซ็นของชนิดอื่นที่รู้จัก (GIF · WebP · BMP · PDF · ZIP) · ขนาดเทียบจากจำนวนไบต์จริงที่ได้รับ ไม่เชื่อค่าที่เบราว์เซอร์บอก

### 6.8 รหัส commit ใน `build-stamp`

`docker-compose.yml` mount โฟลเดอร์ `.git` ของ repository แบบอ่านอย่างเดียว เว็บอ่าน commit ปัจจุบันจากที่นั่นตอนเริ่ม จึงไม่ต้องแก้ไฟล์หรือส่งค่าเพิ่มตอน build · อ่านไม่ได้แสดง `unknown`

## 7. ข้อกำหนดของเว็บเพื่อการตรวจ

### ส่วนที่ 1 · การเปิดระบบ

```bash
cd hw/app
cp .env.example .env
docker compose up -d --build
```

- `GET http://127.0.0.1:3430/api/health` ตอบ 200 พร้อม `{"status":"ok"}` ภายใน **600 วินาที** โดยไม่ต้องแก้ไฟล์ใด · ตอบ 200 เมื่อ migration และ seed เสร็จ และต่อฐานข้อมูลได้เท่านั้น
- `.env.example` เป็นโหมดจำลอง: `AI_MODE=mock` · `ENABLE_TEST_API=1` · `TEST_KEY=hw-test-key` · `BUG_MODE=0` · `MOCK_DELAY_MS=200` · `STUDENT_TAG=hw-6a-6ne9uh`
- ชื่อ service ใน `docker-compose.yml`: `web` · `db` · `nginx` · `mock-ai-0` · `mock-ai-1`
- NGINX ของโหมดจำลองใช้ `least_conn` + Failover และเขียนล็อกรูปแบบ `hw` ที่ `hw/app/logs/nginx_access.log` (mount ออกมานอก container)
- ชุดขนาด 30 รายการได้สถานะสุดท้ายครบภายใน 60 วินาที

### ส่วนที่ 2 · บัญชีทดสอบ

รหัสผ่านของทุกบัญชีคือ `Hw-test-pass` และ seed เฉพาะเมื่อ `AI_MODE=mock` · โหมด GPU อ่านรหัสผ่านจาก `.env` ที่ไม่ commit

| ชื่อผู้ใช้ | บทบาท | หน่วยงาน | หลังล็อกอินไปหน้า |
|---|---|---|---|
| `staff1` | ผู้ส่งงาน | `U1` | `/submit` |
| `staff2` | ผู้ส่งงาน | `U2` | `/submit` |
| `reviewer1` | ผู้ตรวจทาน | ทุกหน่วยงาน | `/results` |
| `admin1` | ผู้ดูแลระบบ | — | `/telemetry` |

### ส่วนที่ 3 · ตัวประมวลผลจำลองและ API สำหรับทดสอบ

- `mock-ai-0` และ `mock-ai-1` ใช้ API contract เดียวกับฝั่ง GPU (หัวข้อ 5) · ใช้เวลา `MOCK_DELAY_MS` มิลลิวินาทีต่อรายการ
- รูปแบบจำลอง: ชื่อไฟล์ `a<cola>_f<fanta>_s<sprite>` มีข้อความต่อท้ายได้ เช่น `a9_f7_s5_a.jpg` · ชื่ออื่น = `a8_f8_s8` · ชื่อไฟล์ส่งผ่าน header `X-Item-Name`
- มีคำว่า `poison` → HTTP 500 ทุกครั้ง · มีคำว่า `fail2` → HTTP 500 เมื่อ header `X-Attempt` เป็น 1 หรือ 2 แล้วตอบปกติเมื่อเป็น 3
- `X-Attempt` มาจาก Dispatcher จึงไม่ต้องเก็บสถานะใน mock และได้ผลเดียวกันไม่ว่า `least_conn` จะส่งแต่ละครั้งไป mock ตัวใด
- API ทดสอบเปิดเมื่อ `ENABLE_TEST_API=1` และต้องมี header `X-Test-Key: hw-test-key` · ปิดอยู่ตอบ 404 · key ผิดตอบ 403

| API | ผล |
|---|---|
| `POST /api/test/reset` | ล้างรายการ ผล และรายงานทั้งหมด คงบัญชีผู้ใช้ · ตั้ง Dispatcher เป็นทำงาน · ตั้งเลข `data-seq` กลับเป็น 0 · ล้างตัวนับของ upstream |
| `POST /api/test/dispatcher` body `{"paused": true}` หรือ `{"paused": false}` | หยุดหรือเปิด Dispatcher |

### ส่วนที่ 4 · หน้าเว็บและ data-testid

| หน้า | เส้นทาง | `data-testid` |
|---|---|---|
| เข้าสู่ระบบ | `/login` | `login-username` · `login-password` · `login-submit` · `login-error` |
| ส่งงาน | `/submit` | `submit-files` (input type=file เลือกหลายไฟล์) · `submit-urgent` (checkbox) · `submit-send` · `submit-error` |
| ผล | `/results` | `result-row` (1 แถวต่อ 1 รายการ) · ในแถวมี `override-open` เฉพาะผู้ตรวจทาน |
| แก้ผล | กล่องโต้ตอบ | `override-status` (select) · `override-reason` · `override-submit` · `override-error` |
| รายงานรายวัน | `/report` | `report-date` (input type=date) · `report-row` (1 แถวต่อ 1 หน่วยงาน) · `report-export-csv` |
| สถานะระบบ | `/telemetry` | `telemetry-pending` · `upstream-row` (1 แถวต่อ 1 upstream) |
| ทุกหน้า | — | `build-stamp` แสดง `STUDENT_TAG` · `AI_MODE` · รหัส commit แบบสั้น · เวลา UTC ของเซิร์ฟเวอร์ (โหมด GPU เพิ่ม instance id) |

| องค์ประกอบ | แอตทริบิวต์ |
|---|---|
| `result-row` | `data-item` (ชื่อไฟล์) · `data-unit` · `data-urgent` (`true`/`false`) · `data-status` · `data-original-status` · `data-seq` (ว่างเมื่อยังไม่ถูกหยิบ) · `data-attempts` (0–3) · `data-upstream` · `data-request-id` |
| `report-row` | `data-unit` · `data-ok-rate` (เช่น `90.0` หรือ `NA`) · `data-alert` (`red`/`none`) · `data-total` · `data-n-ok` · `data-n-warn` · `data-n-alert` · `data-n-invalid` · `data-n-error` |
| `upstream-row` | `data-upstream` (ค่าเดียวกับ `X-Upstream`) · `data-state` (`up`/`down`) · `data-count` (จำนวนคำตอบที่ได้ตั้งแต่ reset) |

- `/results` แสดงทุกรายการที่ผู้ใช้มีสิทธิ์เห็นในหน้าเดียว ไม่แบ่งหน้า (อย่างน้อย 300 แถว) รายการใหม่อยู่บน และปรับข้อมูลเองทุก 1 วินาที
- `/report` เปิดมาเป็นวันนี้ตามเวลา Asia/Bangkok · `data-total` = `OK` + `WARN` + `ALERT` + `INVALID` + `ERROR` (ไม่นับรายการที่ยังไม่ได้สถานะสุดท้าย) · มี 2 แถวเสมอ (`U1` `U2`) แม้วันนั้นไม่มีรายการ
- คำขอที่ถูกปฏิเสธแสดงข้อความใน `submit-error` หรือ `override-error` และไม่บันทึกรายการใดในชุดนั้น
- ผู้ใช้ที่ไม่มีสิทธิ์เข้าหน้าใด ถูกพากลับ `/login` · API ตอบ 401 (ยังไม่ล็อกอิน) หรือ 403 (ไม่มีสิทธิ์)

### ส่วนที่ 5 · สิ่งที่ชุดทดสอบของผู้สอนตรวจ (V1–V17) และส่วนของ design ที่รองรับ

| รหัส | กติกา | คะแนน | สิ่งที่รองรับ |
|---|---|---|---|
| V1 | — | 1 | healthcheck ของทุก service · seed 4 บัญชี · รหัสผิดแสดง `login-error` |
| V2–V5 | R1 · R2 · R3 · R4 | ข้อละ 2 | `lib/rules.ts` เป็นฟังก์ชันบริสุทธิ์ มี unit test ทุกค่าขอบใน TEST-DATA.md |
| V6 | G7 | 1 | `worst()` เลือกสถานะจากลำดับเดียวที่ประกาศไว้จุดเดียว |
| V7 | G1 · G2 | 1 | ตรวจทั้งชุดก่อนเปิด transaction (หัวข้อ 6.1) |
| V8 | G3 | 1 | หัวข้อ 6.1 |
| V9 | G4 | 1 | หัวข้อ 6.3 |
| V10 | G5 | 1 | หัวข้อ 6.4 |
| V11 | G6 | 1 | หัวข้อ 6.2 |
| V12 | G8 | 1 | ตาราง `overrides` · ตรวจสิทธิ์ที่ API ไม่ใช่แค่ซ่อนปุ่ม |
| V13 | G9 · G10 · G11 | 2 | คำนวณด้วยจำนวนเต็ม · หน้าเว็บและ CSV เรียกฟังก์ชันเดียวกัน |
| V14 | G12 | 1 | ตรวจสิทธิ์ใน SQL (`WHERE unit = …`) และใน API ทุกเส้นทาง |
| V15 | — | 1 | `least_conn` 2 upstream · `upstream_stats` |
| V16 | — | 1 | `proxy_next_upstream error timeout non_idempotent` · `proxy_connect_timeout 2s` |
| V17 | — | 1 | `BUG_MODE=1` ตาม BUGS-SECRET.md |
