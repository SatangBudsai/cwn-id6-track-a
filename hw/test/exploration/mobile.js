async (page) => {
  const B = 'http://127.0.0.1:3471', out = [], E = '/workspace/plans/cwn6a/repo/hw/test/evidence/exploration/';
  await page.setViewportSize({width: 390, height: 844});
  const ov = async () => page.evaluate(() => ({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}));
  const login = async (u) => { await page.context().clearCookies(); await page.goto(B+'/login'); await page.getByTestId('login-username').fill(u); await page.getByTestId('login-password').fill('Hw-test-pass'); await page.getByTestId('login-submit').click(); await page.waitForURL(x => !x.pathname.startsWith('/login')); };
  await page.goto(B+'/login'); out.push('/login '+JSON.stringify(await ov())); await page.screenshot({path:E+'ch06-390-login.png'});
  await login('staff1'); out.push('/submit '+JSON.stringify(await ov())); await page.screenshot({path:E+'ch06-390-submit.png'});
  const btn = await page.getByTestId('submit-send').boundingBox(); out.push('submit-send box '+JSON.stringify(btn));
  await login('reviewer1');
  const t0 = Date.now(); await page.goto(B+'/results'); await page.getByTestId('result-row').nth(299).waitFor({timeout: 15000}).catch(()=>{}); const t1 = Date.now();
  const n = await page.getByTestId('result-row').count();
  out.push(`/results rows=${n} load_ms=${t1-t0} `+JSON.stringify(await ov()));
  const pag = await page.locator('text=/หน้าถัดไป|ถัดไป|next|page/i').count(); out.push('pagination-like elements='+pag);
  const seqTop = await page.getByTestId('result-row').evaluateAll(rs => rs.slice(0,3).map(r => r.dataset.seq+':'+r.dataset.item).concat(['...'], rs.slice(-2).map(r => r.dataset.seq+':'+r.dataset.item)));
  out.push('order '+JSON.stringify(seqTop));
  const first = page.getByTestId('result-row').first(); const fb = await first.boundingBox(); out.push('first row box '+JSON.stringify(fb));
  const ob = await first.getByTestId('override-open').boundingBox(); out.push('override-open box '+JSON.stringify(ob));
  const labels = await page.getByTestId('result-row').evaluateAll(rs => { const m = {}; rs.forEach(r => { const s = r.dataset.status; const txt = r.innerText; const hasWord = txt.includes(s); m[s] = (m[s]||0) + (hasWord?1:0); }); return m; });
  out.push('rows whose text contains status word '+JSON.stringify(labels));
  await page.screenshot({path:E+'ch06-390-results.png'});
  // ความหน่วงของการอัปเดตเอง: วัดเวลาคลิกเปิดกล่องแก้ผล
  const c0 = Date.now(); await first.getByTestId('override-open').click(); await page.getByTestId('override-reason').waitFor(); out.push('open override dialog ms='+(Date.now()-c0));
  const dlg = await page.getByTestId('override-submit').boundingBox(); out.push('override-submit box '+JSON.stringify(dlg)); await page.screenshot({path:E+'ch06-390-override.png'}); await page.keyboard.press('Escape');
  await page.goto(B+'/report'); await page.waitForTimeout(800); out.push('/report '+JSON.stringify(await ov())); await page.screenshot({path:E+'ch06-390-report.png'});
  await login('admin1'); await page.waitForTimeout(800); out.push('/telemetry '+JSON.stringify(await ov())); await page.screenshot({path:E+'ch06-390-telemetry.png'});
  out.push('build-stamp '+(await page.getByTestId('build-stamp').innerText()).replace(/\s+/g,' '));
  return out.join('\n');
}
