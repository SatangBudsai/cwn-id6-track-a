async (page) => {
  const B = 'http://127.0.0.1:3471', out = [];
  await page.context().clearCookies(); await page.goto(B+'/login'); await page.getByTestId('login-username').fill('reviewer1'); await page.getByTestId('login-password').fill('Hw-test-pass'); await page.getByTestId('login-submit').click(); await page.waitForURL(/results/);
  const rep = async (tag) => { const rows = await page.getByTestId('report-row').evaluateAll(rs => rs.map(r => Object.entries(r.dataset).map(([k,v])=>k+'='+v).join(' '))); out.push(tag+' date='+await page.getByTestId('report-date').inputValue()+'\n   '+rows.join('\n   ')); };
  await page.goto(B+'/report'); await page.waitForTimeout(1000); await rep('วันนี้');
  const dl = page.waitForEvent('download', {timeout: 5000}).catch(() => null);
  await page.getByTestId('report-export-csv').click();
  const d = await dl;
  if (d) { const p = '/tmp/d12/report1.csv'; await d.saveAs(p); out.push('CSV file '+d.suggestedFilename()+' saved'); } else out.push('no download event');
  await page.screenshot({path:'/workspace/plans/cwn6a/repo/hw/test/evidence/exploration/ch05-report-60.png', fullPage:true});
  await page.getByTestId('report-date').fill('2026-12-20'); await page.waitForTimeout(1200); await rep('เปลี่ยนเป็นเมื่อวาน');
  return out.join('\n');
}
