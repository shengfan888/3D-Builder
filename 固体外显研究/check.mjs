import {chromium} from '../web/node_modules/playwright-core/index.mjs';
import {readFileSync,writeFileSync,mkdtempSync,copyFileSync,unlinkSync,rmdirSync,mkdirSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const home=fileURLToPath(new URL('.',import.meta.url));
const isolated=mkdtempSync(join(tmpdir(),'solid-review-'));
const target=join(isolated,'offline.html');
const logs=join(home,'audit');
mkdirSync(logs,{recursive:true});copyFileSync(join(home,'固体外显特征手册.html'),target);
const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||'C:/Program Files/Google/Chrome/Application/chrome.exe'});
const stats=[];
try{
 for(const width of [1440,390]){
  const height=width===1440?980:844;
  const c=await browser.newContext({viewport:{width,height},offline:true});
  const p=await c.newPage();
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())});
  await p.goto(pathToFileURL(target).href);
  const fit=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await fit();await p.screenshot({path:join(logs,'start-'+width+'.png')});
  const cases=await p.locator('#preset option').count()-1;assert.equal(cases,11);
  for(let i=0;i<cases;i++){
    await p.selectOption('#preset',String(i));await fit();
    assert.equal(await p.locator('#card dd').count(),5);
    assert(await p.locator('#list input:checked').count()>0)
  }
  await p.selectOption('#preset','0');
  const [dl]=await Promise.all([p.waitForEvent('download'),p.locator('#download').click()]);
  const body=readFileSync(await dl.path(),'utf8');
  assert(body.includes('图7')&&body.includes('K03')&&body.includes('P11'));
  writeFileSync(join(logs,'示例检查单.md'),body);
  await p.locator('#clear').click();
  await p.selectOption('#scene','S21');await p.selectOption('#object','O41');await p.selectOption('#object','O43');
  await p.selectOption('#change','C63');await p.selectOption('#usage','3');await fit();
  assert.equal(await p.locator('#active button').count(),2);
  await p.locator('#active button').first().click();assert.equal(await p.locator('#active button').count(),1);
  await p.locator('#edit').click();
  await p.locator('#tab button').nth(1).click();
  await p.locator('#more').click();assert.equal(await p.locator('#list article').count(),25);
  await p.selectOption('#domain',{index:2});assert.ok(await p.locator('#list article').count()>0);
  await p.selectOption('#domain','');await p.fill('#search','不存在条件ABC');
  assert.equal(await p.locator('#list article').count(),0);await p.fill('#search','P11');
  assert.equal(await p.locator('#list article').count(),1);
  await p.locator('#list input').first().check();
  assert((await p.locator('#free').textContent()).includes('观察能否'));
  await p.locator('#tab button').nth(2).click();await p.locator('#library').evaluate(e=>e.scrollIntoView());
  await p.screenshot({path:join(logs,'library-'+width+'.png')});await fit();
  for(const i of [2,3,4]){
   await p.locator('#tab button').nth(i).click();
   await p.locator('#list button').first().click();await fit();
  }
  for(let i=1;i<=11;i++)await p.selectOption('#special',{index:i});
  assert(await p.evaluate(()=>selected.has('P15')&&selected.has('L11')&&selected.has('H11')));
  const all=await p.evaluate(()=>{
    let tested=0;
    for (const id of ['scene','object','change','usage']){
     const el=document.getElementById(id);
     for(const opt of el.options){
      if(!opt.value)continue;
      if(id==='object')objects.clear();
      el.value=opt.value;el.dispatchEvent(new Event('change'));
      if(!suggestions.length||!selected.size||document.querySelector('#sheet').textContent.includes('undefined'))throw Error('empty');
      tested++;
     }
    }return tested
  });
  assert.equal(all,240);assert.deepEqual(errors,[]);
  stats.push({width,height,isolated:true,offline:true,errors,view:browser.version(),cases,entryAndUseSwitches:all,special:11,download:true,addRemove:true,search:true});
  await c.close();
 }
 writeFileSync(join(logs,'browser.json'),JSON.stringify(stats,null,2));console.log(stats);
}finally{await browser.close();unlinkSync(target);rmdirSync(isolated)}
