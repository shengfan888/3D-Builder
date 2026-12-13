import {chromium} from '../web/node_modules/playwright-core/index.mjs';
import {readFileSync,writeFileSync,mkdtempSync,copyFileSync,unlinkSync,rmdirSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const home=fileURLToPath(new URL('.',import.meta.url));
const isolated=mkdtempSync(join(tmpdir(),'lab-report-'));
const target=join(isolated,'offline.html');
copyFileSync(join(home,'../实验结果.html'),target);
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const stats=[];
try{
 for(const width of [1440,390]){
  const height=width===1440?960:844;
  const c=await browser.newContext({viewport:{width,height},offline:true});
  const page=await c.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await page.goto(pathToFileURL(target).href);
  await page.screenshot({path:join(home,'review-'+width+'.png')});
  const noOverflow=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const panels=await page.locator('#controls button').all();
  assert.equal(panels.length,6);
  for(const button of panels){
   await button.click();
   await page.evaluate(()=>Promise.all([...document.images].map(x=>x.decode())));
   assert.equal(await button.getAttribute('aria-pressed'),'true');await noOverflow();
  }
  const links=await page.locator('[data-file]').all();
  for(const a of links){
   await a.click();
   assert.equal(await page.locator('#dataset').inputValue(),await a.getAttribute('data-file'));
  }
  const files=await page.locator('#dataset option').evaluateAll(opts=>opts.map(o=>o.value));
  assert.equal(files.length,30);
  for(const path of files){
   await page.selectOption('#dataset',path);
   const raw=await page.locator('#csv').getAttribute('href');
   assert.deepEqual(Buffer.from(raw.split(',')[1],'base64'),readFileSync(join(home,'..',path)));
   assert.ok(await page.locator('#grid tbody tr').count());await noOverflow();
  }
  await page.selectOption('#dataset',files[0]);
  await page.fill('#filter','NoResultExpected');
  assert(await page.locator('#empty').isVisible());
  await page.fill('#filter','applied');
  assert.equal(await page.locator('#grid tbody tr').count(),1);
  await page.fill('#filter','');
  const [download]=await Promise.all([page.waitForEvent('download'),page.locator('#csv').click()]);
  assert.deepEqual(readFileSync(await download.path()),readFileSync(join(home,'..',files[0])));
  await page.locator('#records').evaluate(e=>e.scrollIntoView());
  await page.screenshot({path:join(home,'records-'+width+'.png')});
  assert.deepEqual(errors,[]);
  stats.push({width,height,browser:browser.version(),isolated:true,offline:true,errors,panels:panels.length,links:links.length,csvByteMatches:files.length,searchAndDownload:true});
  await c.close();
 }
 writeFileSync(join(home,'check-browser.json'),JSON.stringify(stats,null,2));console.log(stats);
}finally{
 await browser.close();
 unlinkSync(target);rmdirSync(isolated);
}
