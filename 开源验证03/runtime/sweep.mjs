import {readFileSync,writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const rows=[];
let original;
for (const mode of ['base','pack','scaled','edge']) {
    const child=spawnSync(process.execPath,['run.mjs',mode],{encoding:'utf8',timeout:120000});
    if(child.status!==0) throw Error(child.error?.message||child.stdout+child.stderr);
    const d=JSON.parse(readFileSync(mode==='base'?'results.json':'results-'+mode+'.json'));
    const signatures=[
        ...d.tests.map(t=>[t.case,t.blocked,t.calls,t.identity,t.hotspots,t.isolation,t.exact,t.steps.map(s=>[s.id,s.slot])]),
        ...d.cross.map(t=>[t.engine,t.file,t.native,t.mapped,t.rejected,t.wrongVersion,t.pairedGuard,t.alteredTable])
    ].map(s=>JSON.stringify(s));
    if(!original) original=signatures;
    const changed=signatures.filter((s,i)=>s!==original[i]);
    const row={mode,browser:d.browser,dpr:d.platform.dpr,canvasCSS:d.tests[0].canvasCSS,asset:d.tests[2].asset,
        runtime:d.tests.length,cross:d.cross.length,changed};
    console.log(row);
    rows.push(row);
}
writeFileSync('sweep.json',JSON.stringify(rows,null,2)+'\n');
assert(rows.every(r=>!r.changed.length));
