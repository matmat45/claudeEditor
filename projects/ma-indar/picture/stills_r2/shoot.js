const { chromium } = require('playwright');
(async () => {
  const ids = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
  const ep = process.env.EP ? JSON.parse(process.env.EP) : null;
  if (ep) await p.addInitScript(e => { window.EP = e; }, ep);
  await p.goto('file://' + process.cwd() + '/stills.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  for (const id of ids) { await (await p.$('#' + id)).screenshot({ path: `out_${id}.png` }); console.log('shot', id); }
  await b.close();
})();
