# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: 03-queue.spec.ts >> TC-G4-1 G4 ลำดับ 4 ด่วน : 1 ปกติ เมื่อมีปกติรอ
- Location: tests/03-queue.spec.ts:15:1

# Error details

```
Error: ลำดับการหยิบตาม seq

expect(received).toEqual(expected) // deep equality

Expected: "ดดดดปดดดดปดดปปปปปปปป"
Received: "ดดดดดปดดดดดปปปปปปปปป"
```

# Page snapshot

```yaml
- generic [active] [ref=f4e1]:
  - generic [ref=f4e2]:
    - banner [ref=f4e3]:
      - generic [ref=f4e4]: CoolerCheck
      - navigation "เมนูหลัก" [ref=f4e6]:
        - link "ส่งงาน" [ref=f4e7] [cursor=pointer]:
          - /url: /submit
        - link "ผล" [ref=f4e8] [cursor=pointer]:
          - /url: ""
      - generic [ref=f4e9]:
        - generic [ref=f4e10]: staff1 · ผู้ส่งงาน · U1
        - button "ออกจากระบบ" [ref=f4e11] [cursor=pointer]
    - main [ref=f4e12]:
      - heading "ผลการนับขวด · หน่วยงาน U1" [level=1] [ref=f4e13]
      - generic [ref=f4e14]:
        - generic [ref=f4e15]:
          - text: ทั้งหมด
          - strong [ref=f4e16]: "20"
          - text: รายการ
        - generic [ref=f4e17]:
          - text: ✓ OK · ปกติ
          - strong [ref=f4e18]: "20"
        - generic [ref=f4e19]:
          - text: "ขวดรวม: โคคา-โคล่า"
          - strong [ref=f4e20]: "180"
          - text: · แฟนต้า
          - strong [ref=f4e21]: "140"
          - text: · สไปรท์
          - strong [ref=f4e22]: "100"
          - text: · รวม
          - strong [ref=f4e23]: "420"
        - generic [ref=f4e24]:
          - text: ● อัปเดตอัตโนมัติทุก 1 วินาที
          - generic [ref=f4e25]: · ล่าสุด 21/12/2569 04:05:55
      - table [ref=f4e27]:
        - rowgroup [ref=f4e28]:
          - row [ref=f4e29]:
            - columnheader "รายการ" [ref=f4e30]
            - columnheader "สถานะ" [ref=f4e31]
            - columnheader "โคคา-โคล่า" [ref=f4e32]
            - columnheader "แฟนต้า" [ref=f4e33]
            - columnheader "สไปรท์" [ref=f4e34]
            - columnheader "รวม" [ref=f4e35]
            - columnheader "ลำดับ · ครั้งที่ส่ง" [ref=f4e36]
            - columnheader "upstream · request id" [ref=f4e37]
            - columnheader "จัดการ" [ref=f4e38]
        - rowgroup [ref=f4e39]:
          - row [ref=f4e40]:
            - cell "a9_f7_s5_u10.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3 ด่วน" [ref=f4e41]:
              - generic [ref=f4e42]: a9_f7_s5_u10.jpg
              - generic [ref=f4e43]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3
                - generic [ref=f4e44]: ด่วน
            - cell [ref=f4e45]:
              - generic "ปกติ" [ref=f4e46]:
                - generic [aria-hidden] [ref=f4e47]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e48]
            - cell "7" [ref=f4e49]
            - cell "5" [ref=f4e50]
            - cell [ref=f4e51]:
              - strong [ref=f4e52]: "21"
            - cell "#11 · ส่ง 1/3 ครั้ง" [ref=f4e53]
            - cell "172.19.0.2:8000 · d895222d411010f4d28418a5e6cec32c" [ref=f4e54]
            - cell [ref=f4e56]
          - row [ref=f4e57]:
            - cell "a9_f7_s5_u09.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3 ด่วน" [ref=f4e58]:
              - generic [ref=f4e59]: a9_f7_s5_u09.jpg
              - generic [ref=f4e60]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3
                - generic [ref=f4e61]: ด่วน
            - cell [ref=f4e62]:
              - generic "ปกติ" [ref=f4e63]:
                - generic [aria-hidden] [ref=f4e64]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e65]
            - cell "7" [ref=f4e66]
            - cell "5" [ref=f4e67]
            - cell [ref=f4e68]:
              - strong [ref=f4e69]: "21"
            - cell "#10 · ส่ง 1/3 ครั้ง" [ref=f4e70]
            - cell "172.19.0.2:8000 · ba5aeb4562718a7ccb2927669800c275" [ref=f4e71]
            - cell [ref=f4e73]
          - row [ref=f4e74]:
            - cell "a9_f7_s5_u08.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3 ด่วน" [ref=f4e75]:
              - generic [ref=f4e76]: a9_f7_s5_u08.jpg
              - generic [ref=f4e77]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3
                - generic [ref=f4e78]: ด่วน
            - cell [ref=f4e79]:
              - generic "ปกติ" [ref=f4e80]:
                - generic [aria-hidden] [ref=f4e81]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e82]
            - cell "7" [ref=f4e83]
            - cell "5" [ref=f4e84]
            - cell [ref=f4e85]:
              - strong [ref=f4e86]: "21"
            - cell "#9 · ส่ง 1/3 ครั้ง" [ref=f4e87]
            - cell "172.19.0.3:8000 · 2e7fb717729f9611cedc70db564d2ce4" [ref=f4e88]
            - cell [ref=f4e90]
          - row [ref=f4e91]:
            - cell "a9_f7_s5_u07.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3 ด่วน" [ref=f4e92]:
              - generic [ref=f4e93]: a9_f7_s5_u07.jpg
              - generic [ref=f4e94]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3
                - generic [ref=f4e95]: ด่วน
            - cell [ref=f4e96]:
              - generic "ปกติ" [ref=f4e97]:
                - generic [aria-hidden] [ref=f4e98]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e99]
            - cell "7" [ref=f4e100]
            - cell "5" [ref=f4e101]
            - cell [ref=f4e102]:
              - strong [ref=f4e103]: "21"
            - cell "#8 · ส่ง 1/3 ครั้ง" [ref=f4e104]
            - cell "172.19.0.2:8000 · 0ef990e13ea7920acd9e77e4dda9fecb" [ref=f4e105]
            - cell [ref=f4e107]
          - row [ref=f4e108]:
            - cell "a9_f7_s5_u06.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3 ด่วน" [ref=f4e109]:
              - generic [ref=f4e110]: a9_f7_s5_u06.jpg
              - generic [ref=f4e111]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 3
                - generic [ref=f4e112]: ด่วน
            - cell [ref=f4e113]:
              - generic "ปกติ" [ref=f4e114]:
                - generic [aria-hidden] [ref=f4e115]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e116]
            - cell "7" [ref=f4e117]
            - cell "5" [ref=f4e118]
            - cell [ref=f4e119]:
              - strong [ref=f4e120]: "21"
            - cell "#7 · ส่ง 1/3 ครั้ง" [ref=f4e121]
            - cell "172.19.0.3:8000 · f592c6f761cf1397662b2e4f3f95e2b4" [ref=f4e122]
            - cell [ref=f4e124]
          - row [ref=f4e125]:
            - cell "a9_f7_s5_u05.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2 ด่วน" [ref=f4e126]:
              - generic [ref=f4e127]: a9_f7_s5_u05.jpg
              - generic [ref=f4e128]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2
                - generic [ref=f4e129]: ด่วน
            - cell [ref=f4e130]:
              - generic "ปกติ" [ref=f4e131]:
                - generic [aria-hidden] [ref=f4e132]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e133]
            - cell "7" [ref=f4e134]
            - cell "5" [ref=f4e135]
            - cell [ref=f4e136]:
              - strong [ref=f4e137]: "21"
            - cell "#5 · ส่ง 1/3 ครั้ง" [ref=f4e138]
            - cell "172.19.0.3:8000 · 18d71182be9c4b0303911d2f0d63e6ae" [ref=f4e139]
            - cell [ref=f4e141]
          - row [ref=f4e142]:
            - cell "a9_f7_s5_u04.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2 ด่วน" [ref=f4e143]:
              - generic [ref=f4e144]: a9_f7_s5_u04.jpg
              - generic [ref=f4e145]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2
                - generic [ref=f4e146]: ด่วน
            - cell [ref=f4e147]:
              - generic "ปกติ" [ref=f4e148]:
                - generic [aria-hidden] [ref=f4e149]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e150]
            - cell "7" [ref=f4e151]
            - cell "5" [ref=f4e152]
            - cell [ref=f4e153]:
              - strong [ref=f4e154]: "21"
            - cell "#4 · ส่ง 1/3 ครั้ง" [ref=f4e155]
            - cell "172.19.0.3:8000 · 8145ec130a8afdb6ed4edc7ac8cfd090" [ref=f4e156]
            - cell [ref=f4e158]
          - row [ref=f4e159]:
            - cell "a9_f7_s5_u03.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2 ด่วน" [ref=f4e160]:
              - generic [ref=f4e161]: a9_f7_s5_u03.jpg
              - generic [ref=f4e162]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2
                - generic [ref=f4e163]: ด่วน
            - cell [ref=f4e164]:
              - generic "ปกติ" [ref=f4e165]:
                - generic [aria-hidden] [ref=f4e166]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e167]
            - cell "7" [ref=f4e168]
            - cell "5" [ref=f4e169]
            - cell [ref=f4e170]:
              - strong [ref=f4e171]: "21"
            - cell "#3 · ส่ง 1/3 ครั้ง" [ref=f4e172]
            - cell "172.19.0.2:8000 · 35074832046acbe2082d63d96da2c4b8" [ref=f4e173]
            - cell [ref=f4e175]
          - row [ref=f4e176]:
            - cell "a9_f7_s5_u02.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2 ด่วน" [ref=f4e177]:
              - generic [ref=f4e178]: a9_f7_s5_u02.jpg
              - generic [ref=f4e179]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2
                - generic [ref=f4e180]: ด่วน
            - cell [ref=f4e181]:
              - generic "ปกติ" [ref=f4e182]:
                - generic [aria-hidden] [ref=f4e183]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e184]
            - cell "7" [ref=f4e185]
            - cell "5" [ref=f4e186]
            - cell [ref=f4e187]:
              - strong [ref=f4e188]: "21"
            - cell "#2 · ส่ง 1/3 ครั้ง" [ref=f4e189]
            - cell "172.19.0.2:8000 · 1e2553820c2799bcbe69a558f81596c8" [ref=f4e190]
            - cell [ref=f4e192]
          - row [ref=f4e193]:
            - cell "a9_f7_s5_u01.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2 ด่วน" [ref=f4e194]:
              - generic [ref=f4e195]: a9_f7_s5_u01.jpg
              - generic [ref=f4e196]:
                - text: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 2
                - generic [ref=f4e197]: ด่วน
            - cell [ref=f4e198]:
              - generic "ปกติ" [ref=f4e199]:
                - generic [aria-hidden] [ref=f4e200]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e201]
            - cell "7" [ref=f4e202]
            - cell "5" [ref=f4e203]
            - cell [ref=f4e204]:
              - strong [ref=f4e205]: "21"
            - cell "#1 · ส่ง 1/3 ครั้ง" [ref=f4e206]
            - cell "172.19.0.3:8000 · ab0808154cb3fa5998fdcd934bc5beb5" [ref=f4e207]
            - cell [ref=f4e209]
          - row [ref=f4e210]:
            - cell "a9_f7_s5_n10.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e211]:
              - generic [ref=f4e212]: a9_f7_s5_n10.jpg
              - generic [ref=f4e213]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e214]:
              - generic "ปกติ" [ref=f4e215]:
                - generic [aria-hidden] [ref=f4e216]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e217]
            - cell "7" [ref=f4e218]
            - cell "5" [ref=f4e219]
            - cell [ref=f4e220]:
              - strong [ref=f4e221]: "21"
            - cell "#20 · ส่ง 1/3 ครั้ง" [ref=f4e222]
            - cell "172.19.0.2:8000 · 249966c27fd0fdf1b63aeacfd0e92bfd" [ref=f4e223]
            - cell [ref=f4e225]
          - row [ref=f4e226]:
            - cell "a9_f7_s5_n09.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e227]:
              - generic [ref=f4e228]: a9_f7_s5_n09.jpg
              - generic [ref=f4e229]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e230]:
              - generic "ปกติ" [ref=f4e231]:
                - generic [aria-hidden] [ref=f4e232]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e233]
            - cell "7" [ref=f4e234]
            - cell "5" [ref=f4e235]
            - cell [ref=f4e236]:
              - strong [ref=f4e237]: "21"
            - cell "#19 · ส่ง 1/3 ครั้ง" [ref=f4e238]
            - cell "172.19.0.2:8000 · 19835f0f4654d06148020bc128028d47" [ref=f4e239]
            - cell [ref=f4e241]
          - row [ref=f4e242]:
            - cell "a9_f7_s5_n08.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e243]:
              - generic [ref=f4e244]: a9_f7_s5_n08.jpg
              - generic [ref=f4e245]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e246]:
              - generic "ปกติ" [ref=f4e247]:
                - generic [aria-hidden] [ref=f4e248]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e249]
            - cell "7" [ref=f4e250]
            - cell "5" [ref=f4e251]
            - cell [ref=f4e252]:
              - strong [ref=f4e253]: "21"
            - cell "#18 · ส่ง 1/3 ครั้ง" [ref=f4e254]
            - cell "172.19.0.3:8000 · 594062ecfe11c43bf8823e97d185ce55" [ref=f4e255]
            - cell [ref=f4e257]
          - row [ref=f4e258]:
            - cell "a9_f7_s5_n07.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e259]:
              - generic [ref=f4e260]: a9_f7_s5_n07.jpg
              - generic [ref=f4e261]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e262]:
              - generic "ปกติ" [ref=f4e263]:
                - generic [aria-hidden] [ref=f4e264]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e265]
            - cell "7" [ref=f4e266]
            - cell "5" [ref=f4e267]
            - cell [ref=f4e268]:
              - strong [ref=f4e269]: "21"
            - cell "#17 · ส่ง 1/3 ครั้ง" [ref=f4e270]
            - cell "172.19.0.3:8000 · edfa01f3ea273427e265ef39612221f2" [ref=f4e271]
            - cell [ref=f4e273]
          - row [ref=f4e274]:
            - cell "a9_f7_s5_n06.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e275]:
              - generic [ref=f4e276]: a9_f7_s5_n06.jpg
              - generic [ref=f4e277]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e278]:
              - generic "ปกติ" [ref=f4e279]:
                - generic [aria-hidden] [ref=f4e280]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e281]
            - cell "7" [ref=f4e282]
            - cell "5" [ref=f4e283]
            - cell [ref=f4e284]:
              - strong [ref=f4e285]: "21"
            - cell "#16 · ส่ง 1/3 ครั้ง" [ref=f4e286]
            - cell "172.19.0.2:8000 · e8ec8819d89c4cd45c1a2d3322b61eca" [ref=f4e287]
            - cell [ref=f4e289]
          - row [ref=f4e290]:
            - cell "a9_f7_s5_n05.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e291]:
              - generic [ref=f4e292]: a9_f7_s5_n05.jpg
              - generic [ref=f4e293]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e294]:
              - generic "ปกติ" [ref=f4e295]:
                - generic [aria-hidden] [ref=f4e296]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e297]
            - cell "7" [ref=f4e298]
            - cell "5" [ref=f4e299]
            - cell [ref=f4e300]:
              - strong [ref=f4e301]: "21"
            - cell "#15 · ส่ง 1/3 ครั้ง" [ref=f4e302]
            - cell "172.19.0.2:8000 · c5158eb58a0a4989e5053399885c4b5d" [ref=f4e303]
            - cell [ref=f4e305]
          - row [ref=f4e306]:
            - cell "a9_f7_s5_n04.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e307]:
              - generic [ref=f4e308]: a9_f7_s5_n04.jpg
              - generic [ref=f4e309]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e310]:
              - generic "ปกติ" [ref=f4e311]:
                - generic [aria-hidden] [ref=f4e312]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e313]
            - cell "7" [ref=f4e314]
            - cell "5" [ref=f4e315]
            - cell [ref=f4e316]:
              - strong [ref=f4e317]: "21"
            - cell "#14 · ส่ง 1/3 ครั้ง" [ref=f4e318]
            - cell "172.19.0.3:8000 · b743727ab552c7d275409ef7c8c45a17" [ref=f4e319]
            - cell [ref=f4e321]
          - row [ref=f4e322]:
            - cell "a9_f7_s5_n03.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e323]:
              - generic [ref=f4e324]: a9_f7_s5_n03.jpg
              - generic [ref=f4e325]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e326]:
              - generic "ปกติ" [ref=f4e327]:
                - generic [aria-hidden] [ref=f4e328]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e329]
            - cell "7" [ref=f4e330]
            - cell "5" [ref=f4e331]
            - cell [ref=f4e332]:
              - strong [ref=f4e333]: "21"
            - cell "#13 · ส่ง 1/3 ครั้ง" [ref=f4e334]
            - cell "172.19.0.3:8000 · 17e640227414dbee802b6552de6aa11a" [ref=f4e335]
            - cell [ref=f4e337]
          - row [ref=f4e338]:
            - cell "a9_f7_s5_n02.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e339]:
              - generic [ref=f4e340]: a9_f7_s5_n02.jpg
              - generic [ref=f4e341]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e342]:
              - generic "ปกติ" [ref=f4e343]:
                - generic [aria-hidden] [ref=f4e344]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e345]
            - cell "7" [ref=f4e346]
            - cell "5" [ref=f4e347]
            - cell [ref=f4e348]:
              - strong [ref=f4e349]: "21"
            - cell "#12 · ส่ง 1/3 ครั้ง" [ref=f4e350]
            - cell "172.19.0.2:8000 · 6b26fde2681e9aa0cccf7f0ad1972a50" [ref=f4e351]
            - cell [ref=f4e353]
          - row [ref=f4e354]:
            - cell "a9_f7_s5_n01.jpg U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1" [ref=f4e355]:
              - generic [ref=f4e356]: a9_f7_s5_n01.jpg
              - generic [ref=f4e357]: U1 · ส่งเมื่อ 21/12/2569 04:05:50 · ชุด 1
            - cell [ref=f4e358]:
              - generic "ปกติ" [ref=f4e359]:
                - generic [aria-hidden] [ref=f4e360]: ✓
                - text: OK · ปกติ
            - cell "9" [ref=f4e361]
            - cell "7" [ref=f4e362]
            - cell "5" [ref=f4e363]
            - cell [ref=f4e364]:
              - strong [ref=f4e365]: "21"
            - cell "#6 · ส่ง 1/3 ครั้ง" [ref=f4e366]
            - cell "172.19.0.2:8000 · 3229f0bbe50f6785d10513ec6d2b78e9" [ref=f4e367]
            - cell [ref=f4e369]
    - contentinfo [ref=f4e370]:
      - generic [ref=f4e371]: hw-6a-6ne9uh
      - generic [ref=f4e372]: AI_MODE=mock
      - generic [ref=f4e373]: commit b26a726
      - time [ref=f4e374]: 2026-12-20 21:05:55 UTC
  - alert [ref=f4e375]
  - generic: TC-G4-1 · สรุปผล (ไม่ผ่าน)
  - generic:
    - generic: ✘ ไม่ผ่าน · TC-G4-1 · ตรวจ 7/8 ข้อ
    - generic: "Error: ลำดับการหยิบตาม seq"
    - generic: "✔ ปกติ 10 → HTTP: 201"
    - generic: "✔ ด่วน 5 → HTTP: 201"
    - generic: "✔ ด่วน 5 → HTTP : 201"
    - generic: "✔ แถวที่ data-seq ว่างก่อนเปิด Dispatcher: 20"
    - generic: "✔ data-seq = 1–20 ไม่ซ้ำ: [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20]"
    - generic: "✘ ลำดับการหยิบตาม seq: ดดดดดปดดดดดปปปปปปปปป (คาด ดดดดปดดดดปดดปปปปปปปป)"
    - generic: "✔ ด่วนทุกรายการ seq < seq ของ n03: ด่วนสูงสุด 11 · n03 13"
    - generic: "✔ ในกลุ่มเดียวกันเรียงตามลำดับที่ส่ง: u:true n:true"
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
      |                               ^ Error: ลำดับการหยิบตาม seq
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