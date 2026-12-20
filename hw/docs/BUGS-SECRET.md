# Bugs ของ `BUG_MODE=1` · CoolerCheck

**ข้อ 10 CoolerCheck** · แทร็ก A · เลขผู้สอบ 6 · ป้ายเครื่อง `hw-6a-6ne9uh` · [ไฟล์โจทย์](https://github.com/Tuchsanai/Teaching_CWN2026/blob/main/05_Final_Homework/problems/10_coolercheck.md) · [โจทย์กลาง](https://github.com/Tuchsanai/Teaching_CWN2026/blob/main/05_Final_Homework/README.md)

> เอกสารเฉลยของระยะ D5 ผู้ล่าบั๊กเปิดไฟล์นี้หลังสรุปผลใน `test/BUG-HUNT.md` แล้วเท่านั้น

| รหัส | กติกา | `BUG_MODE=0` | `BUG_MODE=1` | ค่าขอบที่ผิด | ผลที่ถูก | ผลที่ผิด | Test Case ที่ควรจับได้ |
|---|---|---|---|---|---|---|---|
| BUG-01 | R1 | T ≥ 20 → `OK` | T > 20 → `OK` | T = 20 (`a8_f6_s6.jpg`) | `OK` | `WARN` | TC-R1-5 |
| BUG-02 | R4 | T > 45 → `INVALID` | T > 46 → `INVALID` | T = 46 (`a20_f20_s6.jpg`) | `INVALID` | `OK` | TC-R4-6 |
| BUG-03 | G4 | ด่วนติดกันไม่เกิน 4 เมื่อมีปกติรอ | ด่วนติดกันไม่เกิน 5 | ด่วนติดกัน 5 ขณะมีปกติรอ | รายการที่ 5 เป็นปกติ | รายการที่ 5 เป็นด่วน | TC-G4-1 |

แผนการทำใน `web/lib/rules.ts` (ไฟล์เดียวที่รู้จัก `BUG_MODE`):

```ts
const BUG = process.env.BUG_MODE === '1' ? 1 : 0;
export const STOCK_OK_MIN = 20 + BUG;        // R1: T >= 20 เป็น OK
export const COUNT_MAX = 45 + BUG;           // R4: T > 45 เป็น INVALID
export const URGENT_STREAK_MAX = 4 + BUG;    // G4: ด่วนติดกันสูงสุดเมื่อมีปกติรอ
```

- ทั้ง 3 ข้ออยู่ในกลุ่ม R1–R4 และ G3–G6 และผิดเฉพาะที่ค่าขอบ รายการทั่วไปยังได้ผลถูก
- หน้าเว็บ ล็อก และ API ไม่บอกว่าเปิด `BUG_MODE` อยู่
