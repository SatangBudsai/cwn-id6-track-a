#!/usr/bin/env python3
"""ตรวจ TEST-PLAN.md: รหัส TC ไม่ซ้ำ · จำนวน 40–70 (ขยายจาก 55 หลังเพิ่ม TC ตาม D3) · มี TC ขั้นต่ำของโจทย์ 20 ข้อ ·
ทุก FR และ BR ใน REQUIREMENTS.md ถูกอ้างในตาราง Traceability · TC ที่อ้างใน Traceability มีอยู่จริง ·
ทุก TC มีขั้นตอน ข้อมูลทดสอบ และผลที่คาดหวังไม่ว่าง · Exit Criteria มีตัวเลข ≥ 3 ข้อ

ใช้: python3 hw/test/tools/check_plan.py  (ออกด้วย 0 เมื่อผ่านทุกข้อ)
"""
import re
import sys
from pathlib import Path

HW = Path(__file__).resolve().parents[2]
plan = (HW / "test" / "TEST-PLAN.md").read_text(encoding="utf-8")
reqs = (HW / "docs" / "REQUIREMENTS.md").read_text(encoding="utf-8")

ok = True
def check(cond, msg):
    global ok
    print(("PASS " if cond else "FAIL ") + msg)
    ok &= bool(cond)

# ---- นิยาม TC: แถวตารางที่คอลัมน์แรกเป็น TC-... (เฉพาะส่วนที่ 2)
sec2 = plan.split("## 2. Test Case", 1)[1].split("## 3.", 1)[0]
rows = [r for r in sec2.splitlines() if re.match(r"^\| TC-[A-Z0-9]+-\d+ \|", r)]
ids = [re.match(r"^\| (TC-[A-Z0-9]+-\d+) \|", r).group(1) for r in rows]
dups = sorted({i for i in ids if ids.count(i) > 1})
check(not dups, f"รหัส TC ไม่ซ้ำ (ซ้ำ: {dups})")
check(40 <= len(ids) <= 70, f"จำนวน TC = {len(ids)} อยู่ในช่วง 40–70")

required = ([f"TC-R1-{i}" for i in range(1, 7)] + ["TC-R2-1"] + [f"TC-R3-{i}" for i in range(1, 5)]
            + [f"TC-R4-{i}" for i in range(1, 7)] + ["TC-PRI-1", "TC-PRI-2", "TC-MOCK-1"])
missing = [r for r in required if r not in ids]
check(len(required) == 20 and not missing, f"TC ขั้นต่ำของโจทย์หัวข้อ 9 ครบ {len(required) - len(missing)}/20 (ขาด: {missing})")

# ---- ทุกแถวมีขั้นตอน ข้อมูล ผลที่คาด
# ตาราง 2.1 ใช้ขั้นตอนร่วม (ประกาศเหนือตาราง) → คอลัมน์: รหัส|กติกา|ไฟล์|T|N|ผล|P
# ตาราง 2.2 / 2.3 → คอลัมน์: รหัส|กติกา|ขั้นตอน|ข้อมูล|ผลที่คาด|P
empty = []
for r in rows:
    cells = [c.strip() for c in r.strip().strip("|").split("|")]
    tc = cells[0]
    if len(cells) == 7:   # ตาราง 2.1
        data, expected = cells[2], cells[5]
        steps = "ขั้นตอนร่วม" if "ขั้นตอนร่วมของทุกข้อในตารางนี้" in sec2 else ""
    elif len(cells) == 6:
        steps, data, expected = cells[2], cells[3], cells[4]
    else:
        empty.append(f"{tc}(คอลัมน์ {len(cells)})"); continue
    if not steps or not data or not expected or data == "—" and "health" not in expected:
        empty.append(tc)
check(not empty, f"ทุก TC มี ขั้นตอน · ข้อมูลทดสอบ · ผลที่คาดหวัง (ไม่ครบ: {empty})")

# ---- FR/BR ใน REQUIREMENTS ถูกอ้างใน Traceability
fr_all = sorted(set(re.findall(r"\*\*(FR-\d{2})\*\*", reqs)))
br_all = sorted(set(re.findall(r"\*\*(G\d{1,2}|R\d)\*\*", reqs)), key=lambda x: (x[0], int(x[1:])))
trace = plan.split("## 3. ตาราง Traceability", 1)[1].split("## 4.", 1)[0]
trace_rows = {}
for line in trace.splitlines():
    m = re.match(r"^\| (FR-\d{2}|G\d{1,2}|R\d) \|", line)
    if m:
        trace_rows[m.group(1)] = line
fr_missing = [f for f in fr_all if f not in trace_rows or "TC-" not in trace_rows[f]]
br_missing = [b for b in br_all if b not in trace_rows or "TC-" not in trace_rows[b]]
check(len(fr_all) == 14 and not fr_missing, f"FR ใน REQUIREMENTS {len(fr_all)} ข้อ มี TC ใน Traceability ครบ (ขาด: {fr_missing})")
check(len(br_all) == 16 and not br_missing, f"BR ใน REQUIREMENTS {len(br_all)} ข้อ มี TC ใน Traceability ครบ (ขาด: {br_missing})")

# ---- TC ที่อ้างใน Traceability ต้องมีอยู่จริง (ขยาย "TC-R1-1 ถึง TC-R1-6")
refs = set(re.findall(r"TC-[A-Z0-9]+-\d+", trace))
for a, b in re.findall(r"(TC-[A-Z0-9]+-\d+) ถึง (TC-[A-Z0-9]+-\d+)", trace):
    pa, na = a.rsplit("-", 1); pb, nb = b.rsplit("-", 1)
    refs |= {f"{pa}-{i}" for i in range(int(na), int(nb) + 1)}
ghost = sorted(refs - set(ids))
check(not ghost, f"TC ที่อ้างใน Traceability มีอยู่จริงทั้งหมด {len(refs)} รหัส (ไม่มีจริง: {ghost})")
unused = sorted(set(ids) - refs)
check(not unused, f"ทุก TC ถูกอ้างจาก FR/BR/NFR อย่างน้อย 1 แถว (ไม่ถูกอ้าง: {unused})")

# ---- Exit Criteria ตัวเลข
exit_sec = plan.split("### Exit Criteria", 1)[1].split("###", 1)[0]
exit_rows = [l for l in exit_sec.splitlines() if re.match(r"^\| E\d+ \|", l)]
numeric = [l for l in exit_rows if re.search(r"\*\*[^*]*\d[^*]*\*\*", l)]
check(len(numeric) >= 3, f"Exit Criteria ที่เป็นตัวเลข = {len(numeric)} ข้อ (≥ 3)")

# ---- ตัวเลขใน Exit Criteria ตรงกับจำนวนจริง
p1 = sum(1 for r in rows if r.rstrip().endswith("| P1 |"))
m = re.search(r"\((\d+) จาก (\d+) ข้อ\)", exit_sec)
check(m and int(m.group(1)) == p1 == int(m.group(2)), f"E1 อ้างจำนวน P1 = {m.group(2) if m else '?'} ตรงกับที่นับได้ {p1}")
m = re.search(r"≥ (\d+) จาก (\d+) ข้อ", exit_sec)
check(m and int(m.group(2)) == len(ids), f"E2 อ้างจำนวน TC ทั้งหมด {m.group(2) if m else '?'} ตรงกับ {len(ids)}")
m = re.search(r"ทั้งหมด \*\*(\d+) ข้อ\*\*", sec2)
check(m and int(m.group(1)) == len(ids), f"หัวข้อ 2 ระบุจำนวน {m.group(1) if m else '?'} ข้อ ตรงกับที่นับได้ {len(ids)}")
m = re.search(r"≥ (\d+) จาก", exit_sec)
check(m and int(m.group(1)) * 100 >= 95 * len(ids), f"E2 เกณฑ์ {m.group(1) if m else '?'}/{len(ids)} ≥ 95%")
check("yolo1 (Claude)" in plan, "ระบุผู้เขียน yolo1 (Claude)")

print(f"\nสรุป: TC {len(ids)} ข้อ · P1 {p1} · FR {len(fr_all)} · BR {len(br_all)} → {'ผ่านทุกข้อ' if ok else 'มีข้อไม่ผ่าน'}")
sys.exit(0 if ok else 1)
