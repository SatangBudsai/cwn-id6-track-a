# board.md · run cwn6a-fix1
กระดานความรู้กลาง: อ่านก่อนเริ่มงาน เพิ่มข้อค้นพบแบบต่อท้ายเท่านั้น (ระบุผู้เขียนและเวลา)

- [2026-12-21 00:09:46 · FIX1@yolo1] แอปอยู่ที่ <repo>/hw/app ค่าเริ่มต้นของ GIT_DIR_HOST จึงต้องเป็น ../../.git (แก้แล้วทั้ง compose และ .env.example) ทดสอบใน clone แล้ว build-stamp ได้รหัส commit จริง

- [2026-12-21 00:09:46 · FIX1@yolo1] npm audit ของ web เหลือ 0 โดยใช้ overrides postcss ^8.5.35 next ยังเป็น 15.5.31 ห้ามใช้ audit fix --force เพราะจะยกเป็น next 16

- [2026-12-21 00:09:46 · FIX1@yolo1] app/ มี .gitignore แล้ว (.env, node_modules, .next, __pycache__, logs/*.log) และมี logs/.gitkeep

- [2026-12-21 00:09:46 · FIX1@yolo1] V16 ตามสเปก (stop mock-ai-1, รอ 10 วินาที, ส่ง 20) ใน clone ได้ OK 20/20 attempts=1 · smoke 17/17 ผ่าน
