async (page) => {
  const B = 'http://127.0.0.1:3471', out = [];
  await page.context().clearCookies(); await page.goto(B+'/login'); await page.getByTestId('login-username').fill('reviewer1'); await page.getByTestId('login-password').fill('Hw-test-pass'); await page.getByTestId('login-submit').click(); await page.waitForURL(/results/); await page.waitForTimeout(1000);
  const row = page.locator('[data-testid=result-row][data-item="a7_f6_s6.jpg"]');
  out.push('before: status='+await row.getAttribute('data-status')+' original='+await row.getAttribute('data-original-status'));
  await row.getByTestId('override-open').click();
  const opts = await page.getByTestId('override-status').locator('option').allInnerTexts();
  out.push('options='+JSON.stringify(opts));
  for (const reason of ['ขวดถูกบัง', '   ขวดถูกบัง   ', 'ขวดถูกบัง1', 'ขวดถูกบัง12']) {
    await page.getByTestId('override-status').selectOption('OK');
    await page.getByTestId('override-reason').fill(reason);
    const rp = page.waitForResponse(r => r.request().method() !== 'GET' && r.url().includes('/api/'), {timeout: 5000}).catch(() => null);
    await page.getByTestId('override-submit').click();
    const resp = await rp; await page.waitForTimeout(800);
    const e = page.getByTestId('override-error');
    const err = (await e.count()) && (await e.isVisible()) ? await e.innerText() : '';
    out.push(`reason=[${reason}] -> ${resp ? resp.request().method()+' '+resp.url()+' '+resp.status() : 'no request (client-side)'} override-error=[${err}] status=${await row.getAttribute('data-status')} original=${await row.getAttribute('data-original-status')}`);
    if (!err) { if (await page.getByTestId('override-open').count()) { await row.getByTestId('override-open').click(); } }
  }
  await page.keyboard.press('Escape');
  await page.waitForTimeout(500);
  out.push('row text: '+(await row.innerText()).replace(/\s+/g,' '));
  await page.screenshot({path:'/workspace/plans/cwn6a/repo/hw/test/evidence/exploration/ch04-override.png', fullPage:true});
  return out.join('\n');
}
