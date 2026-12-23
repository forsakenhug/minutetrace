// Optional browser smoke: set PLAYWRIGHT_MODULE and MINUTE_TRACE_TEST_TMP, then run
// node tests/markdown-export.mjs from the repository root. Uses synthetic local data.
import assert from 'node:assert/strict';
import {execFileSync,spawn} from 'node:child_process';
import {mkdtemp,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
const py=process.env.PYTHON||'python';
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE?pathToFileURL(resolve(process.env.PLAYWRIGHT_MODULE)).href:'playwright');
const root=await mkdtemp(join(process.env.MINUTE_TRACE_TEST_TMP||tmpdir(),'minutetrace-export-'));
const seed='import sys,wave\nfrom pathlib import Path\nfrom core import Archive\np=Path(sys.argv[1]); a=Archive(p); w=p/"fixture.wav"\nwith wave.open(str(w),"wb") as f:\n f.setparams((1,2,8000,0,"NONE","not compressed")); f.writeframes(bytes(16000))\nm=a.create(w,"Synthetic meeting","privatefixturename.wav","pt")\nwith a.conn() as c:\n c.execute("UPDATE meetings SET status=\x27ready\x27, detected=\x27pt\x27 WHERE id=?",(m,)); c.execute("INSERT INTO phrases VALUES(?,1,0,800,?,?)",(m,"Vamos revisar a pauta PRIVATEFIXTUREQUOTE.","Vamos revisar a pauta PRIVATEFIXTUREQUOTE."))\n';
execFileSync(py,['-X','utf8','-c',seed,root]);
const ready=join(root,'ready.txt'), server=spawn(py,['-X','utf8','app.py','--headless','--data-dir',root,'--ready-file',ready],{windowsHide:true,stdio:'ignore'});
let browser;
try {
 let url;
 for(let i=0;i<60&&!url;i++){
   if(server.exitCode!==null)throw Error('Local server exited before launch');
   url=await readFile(ready,'utf8').then(x=>x.trim(),e=>{if(e.code!=='ENOENT')throw e;});
   if(!url)await new Promise(r=>setTimeout(r,100));
 }
 assert.ok(url,'local server ready');
 const origin=new URL(url).origin;
 browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'msedge',headless:true,args:['--mute-audio']});
 const page=await browser.newPage({locale:'en',acceptDownloads:true});
 const errors=[], external=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('request',r=>{const x=new URL(r.url()).origin;if(x!==origin&&x!=='null')external.push(x);});
 await page.goto(url);
 await page.getByRole('button',{name:'Synthetic meeting'}).click();
 await page.locator('.phrase').first().click();
 await page.waitForFunction(()=>document.querySelector('#player').ended);
 await page.locator('#decisionText').fill('Approve the synthetic task');
 await page.locator('#confirm').check();
 await page.locator('#addDecision').click();
 await page.getByText('Approve the synthetic task',{exact:true}).waitFor();
 await page.locator('#locale').selectOption('pt-BR');
 await page.locator('#outlang').selectOption('en');
 await page.locator('#includeAudio').check();
 await page.locator('#includeAgenda').check();
 async function save(label,file){
   const pending=page.waitForEvent('download');
   await page.getByRole('button',{name:label,exact:true}).click();
   const d=await pending;
   assert.ok(d.suggestedFilename().endsWith(file));
   const path=join(root,'result'+file);
   await d.saveAs(path);
   return path;
 }
 const decisions=await readFile(await save('Baixar só decisões (.md)','-decisions.md'),'utf8');
 assert.match(decisions,/Confirmed decisions only/);
 assert.match(decisions,/Approve the synthetic task/);
 assert.match(decisions,/Source: #1/);
 assert.doesNotMatch(decisions,/PRIVATEFIXTUREQUOTE|Agenda draft|privatefixturename|\.wav|ID:/);
 const full=await readFile(await save('Baixar ata (.md)','.md'),'utf8');
 assert.match(full,/PRIVATEFIXTUREQUOTE/);
 assert.match(full,/Agenda draft/);
 assert.match(full,/Audio not included/);
 assert.doesNotMatch(full,/privatefixturename|fontes\/trecho/);
 const zip=await save('Exportar ZIP','.zip');
 execFileSync(py,['-c','import sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); assert z.namelist()==["fontes/trecho-0001.wav","Minutes.md"]; assert z.read("fontes/trecho-0001.wav").startswith(b"RIFF")',zip]);
 assert.deepEqual(errors,[]);
 assert.deepEqual(external,[]);
 console.log('Three real local downloads verified: decisions only, full Markdown and ZIP with explicitly requested audio.');
}finally{
 if(browser)await browser.close();
 if(server.exitCode===null)server.kill();
}
