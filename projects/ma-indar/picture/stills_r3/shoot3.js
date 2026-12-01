const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto('file://' + process.cwd() + '/stills_r3.html'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  for (const id of process.argv.slice(2)) { await (await p.$('#' + id)).screenshot({ path: `r3_${id}.png` }); console.log('shot', id); }
  await b.close();
})();
