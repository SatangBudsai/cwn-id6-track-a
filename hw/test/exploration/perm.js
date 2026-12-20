async (page) => {
  const B = 'http://127.0.0.1:3471', out = [];
  const login = async (u, p='Hw-test-pass') => { await page.context().clearCookies(); await page.goto(B+'/login'); await page.getByTestId('login-username').fill(u); await page.getByTestId('login-password').fill(p); await page.getByTestId('login-submit').click(); await page.waitForTimeout(1200); };
  for (const [u,p] of [['staff1','wrong-pass'],['nobody','Hw-test-pass']]) { await login(u,p); const e = page.getByTestId('login-error'); out.push(`login ${u}/${p} -> ${page.url()} error=[${(await e.count()) ? await e.innerText() : ''}]`); }
  for (const u of ['staff1','staff2','reviewer1','admin1']) {
    await login(u); out.push(`login ${u} -> ${page.url()}`);
    for (const path of ['/submit','/results','/report','/telemetry']) {
      const r = await page.goto(B+path); await page.waitForTimeout(600);
      const rows = await page.getByTestId('result-row').evaluateAll(rs => rs.map(x => x.dataset.unit).join(','));
      const ov = await page.getByTestId('override-open').count();
      out.push(`  ${u} GET ${path} -> ${r.status()} ${new URL(page.url()).pathname} rows=[${rows}] override-open=${ov}`);
    }
  }
  return out.join('\n');
}
