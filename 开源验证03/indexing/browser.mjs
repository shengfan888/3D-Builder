import {chromium} from '../../web/node_modules/playwright-core/index.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const I=fileURLToPath(new URL('.',import.meta.url));
const n=JSON.parse(readFileSync(join(I,'stats.json'))).total;
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe'});
let log=[];
try{
 for(const width of [1360,390]){
  const page=await browser.newPage({viewport:{width,height:930},acceptDownloads:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  await page.route('**/*',r=>r.request().url().startsWith('file:')?r.continue():r.abort());
  await page.goto(pathToFileURL(join(I,'../开源策略手册.html')).href);
  assert.equal(await page.locator('summary').count(),n);
  const ok=async()=>await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
  assert(await ok());
  await page.screenshot({path:join(I,'intro'+width+'.png')});
  await page.locator('#angle').click();await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())));
  assert.equal(await page.locator('#position').innerText(),'斜视 28°');
  await page.locator('#branch').selectOption('handoff');assert.equal(await page.locator('summary').count(),22);
  await page.locator('#level').selectOption('实跑');assert.equal(await page.locator('summary').count(),15);
  await page.locator('#query').fill('G16 回退');assert.equal(await page.locator('summary').count(),1);
  await page.locator('summary').first().click();
  await page.locator('#strategies').evaluate(e=>e.scrollIntoView());
  await page.screenshot({path:join(I,'search'+width+'.png')});
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#save').click()]);
  const csv=readFileSync(await download.path(),'utf8');assert(csv.includes('G16')&&csv.split('\r\n').length===2);
  await page.locator('#clear').click();
  await page.evaluate(()=>document.querySelectorAll('details').forEach(d=>d.open=true));
  assert(await ok());assert(!errors.length);
  log.push({browser:browser.version(),width,entries:n,filter:true,download:true,offline:true,noOverflow:true,errors});
  await page.close();
 }
 console.log(log);writeFileSync(join(I,'browser.json'),JSON.stringify(log,null,2));
}finally{await browser.close()}
