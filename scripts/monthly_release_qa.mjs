import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const site=path.join(root,'site');
const out=path.join(root,'build/monthly-qa');
fs.mkdirSync(out,{recursive:true});
const meta=JSON.parse(fs.readFileSync(path.join(root,'data/release.json')));
const sources=JSON.parse(fs.readFileSync(path.join(root,'data/sources.json')));
const server=http.createServer((req,res)=>{
  const url=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
  const file=path.resolve(site,'.'+(url.endsWith('/')?url+'index.html':url));
  if(!file.startsWith(site+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile()){
    res.writeHead(404);res.end();return;
  }
  const mime={'.html':'text/html','.css':'text/css','.js':'application/javascript','.pdf':'application/pdf','.png':'image/png','.svg':'image/svg+xml','.json':'application/json','.ico':'image/x-icon'};
  res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream');
  res.end(fs.readFileSync(file));
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
try {
  browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
  const page=await browser.newPage();
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  const base=`http://127.0.0.1:${server.address().port}`;
  for(const width of [1440,768,390]){
    await page.setViewportSize({width,height:1000});
    for(const route of ['', 'bibliography.html','cite.html','releases.html','updates.html','release-notes.html']){
      assert.equal((await page.goto(base+'/'+route)).status(),200);
      assert.equal(await page.locator('.draft-notice').count(),0);
      assert.equal(await page.locator('a[href*="index.html"]').count(),0);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`${route} overflows at ${width}`);
      assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'),new URL(route,meta.canonical_url).href);
      await page.screenshot({path:path.join(out,`${route.replace('.html','')||'article'}-${width}.png`)});
    }
  }
  await page.setViewportSize({width:1440,height:1000});
  await page.goto(base+'/');
  assert.ok((await page.locator('.release-detail').innerText()).includes(meta.version));
  await page.locator('.citations a').first().hover();
  await page.getByRole('tooltip').waitFor({state:'visible'});
  assert.ok((await page.getByRole('tooltip').innerText()).includes('Limitations'));
  await page.keyboard.press('Escape');
  await page.goto(base+'/bibliography.html');
  assert.equal(await page.locator('.source-row').count(),sources.length);
  await page.locator('#topic').selectOption('mathematics');
  assert.ok(await page.locator('.source-row:visible').count()>20);
  await page.locator('button[type="reset"]').click();
  await page.locator('#search').fill('baimehomework2026');
  assert.equal(await page.locator('#baimehomework2026 .status').innerText(),'Currently unverified');
  await page.goto(base+'/releases.html');
  await page.getByRole('link',{name:'October 2026 web edition'}).click();
  assert.ok((await page.locator('.release-detail').innerText()).includes('2026.10.15'));
  await page.goto(base+'/preview/november/');
  await page.waitForURL(base+'/');
  assert.ok((await page.locator('.release-detail').innerText()).includes(meta.version));
  const names=JSON.parse(fs.readFileSync(path.join(site,'downloads/download-files.json'))).files;
  for(const key of ['bibliography.bib','bibliography.ris','bibliography.csl.json','sources.json',`does-ai-help-${meta.release}.pdf`]){
    const response=await page.request.get(base+'/downloads/'+names[key]);
    assert.ok(response.ok());assert.ok((await response.body()).length>0);
  }
  assert.deepEqual(errors,[]);
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({result:'passed',version:meta.version,viewports:[1440,768,390],records:sources.length},null,2)+'\n');
  console.log('Monthly release browser checks passed.');
} finally {
  await browser?.close();
  await new Promise(resolve=>server.close(resolve));
}
