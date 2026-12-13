import { chromium } from 'playwright-core';
import { createServer } from 'node:http';
import { readFileSync,existsSync } from 'node:fs';
import { resolve,sep } from 'node:path';
const html='<!doctype html><meta charset="utf-8"><style>*{margin:0}canvas{display:block}</style><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script><script type="module" src="/runtime.mjs"></script>';

export async function inBrowser(files, action, exe=process.env.CHROME_PATH){
 const assets=new Map(files.map((file,i)=>['/'+i+'.glb',resolve(file)]));
 const root=resolve('node_modules')+sep;
 const server=createServer((req,res)=>{
  const name=new URL(req.url,'http://127.0.0.1').pathname;
  const path=resolve('.'+name);
  try{
   if(name==='/'){res.setHeader('Content-Type','text/html');res.end(html);return}
   if(assets.has(name)){res.setHeader('Content-Type','model/gltf-binary');res.end(readFileSync(assets.get(name)));return}
   if((name==='/runtime.mjs'||path.startsWith(root))&&/\.m?js$/.test(name)){res.setHeader('Content-Type','text/javascript');res.end(readFileSync(path));return}
   res.writeHead(404);res.end();
  }catch(err){console.error(err);res.writeHead(500);res.end()}
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const origin='http://127.0.0.1:'+server.address().port;
 const executablePath=[exe,'C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(n=>n&&existsSync(n));
 const args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking'];
 let browser;
 try{
  browser=await chromium.launch({executablePath,headless:true,args});
  const page=await browser.newPage({viewport:{width:720,height:480},deviceScaleFactor:1});
  await page.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
  page.on('pageerror',e=>console.error('page error',e));
  page.on('console',m=>{if(['error','warning'].includes(m.type()))console.log(m.type(),m.text())});
  page.setDefaultTimeout(12000);
  await page.goto(origin);await page.waitForFunction(()=>window.ready);
  const env={browser:browser.version(),executablePath,args,...await page.evaluate(()=>window.environment)};
  console.log(env);
  await action(page,env);
 }finally{
  await browser?.close();
  await new Promise(r=>server.close(r));
 }
}
