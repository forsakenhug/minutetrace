// Run from the checkout with engine/model ready and three short, non-private speech files from one source:
// node tests/audio-import.mjs input.wav input.mp3 input.m4a
// Windows fixture encoder: powershell -File tests/encode-import-fixtures.ps1 -SourceWav input.wav -OutputDir existing-empty-folder
// PLAYWRIGHT_MODULE points to an installed Playwright entrypoint; BROWSER_CHANNEL defaults to msedge.
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import {mkdtemp,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve,join} from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const files=process.argv.slice(2).map(x=>resolve(x));
assert.equal(files.length,3,'Pass WAV, MP3, M4A fixtures from the same short speech recording, in that order.');
const {chromium}=await import(process.env.PLAYWRIGHT_MODULE?pathToFileURL(resolve(process.env.PLAYWRIGHT_MODULE)).href:'playwright');
const store=await mkdtemp(join(process.env.MINUTE_TRACE_TEST_TMP||tmpdir(),'minutetrace-audio-import-'));
const server=spawn(process.env.PYTHON||'python',['-X','utf8','app.py','--headless','--data-dir',store],{windowsHide:true});
let browser;
try{
 const url=String((await once(server.stdout,'data'))[0]).trim(),origin=new URL(url).origin;
 browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL||'msedge',headless:true,args:['--mute-audio']});
 const errors=[],external=[],durations=[];
 for(const [index,file] of files.entries()){
  const lang=['en','pt-BR','es'][index],page=await browser.newPage({locale:lang});let sends=0;
  page.on('request',r=>{if(![origin,'null'].includes(new URL(r.url()).origin))external.push(new URL(r.url()).origin);
   if(r.method()==='POST'&&new URL(r.url()).pathname==='/api/meetings')sends++});
  page.on('pageerror',e=>errors.push(String(e)));
  await page.goto(url);await page.waitForFunction(()=>document.querySelector('#speech').options.length>10);
  assert.equal(await page.evaluate(()=>t('O motor devolveu trechos incompatíveis com o áudio. Nenhuma fala foi salva.')), ["The engine returned segments that don't match the audio. No transcript was saved.",'O motor devolveu trechos incompatíveis com o áudio. Nenhuma fala foi salva.','El motor devolvió segmentos que no coinciden con el audio. No se guardó la transcripción.'][index]);
  assert.match(await page.locator('.hint').allTextContents().then(x=>x.join(' ')),/24 MiB/);
  if(index===0){
   const input=page.locator('#audioFile');
   await input.setInputFiles({name:'broken.m4a',mimeType:'audio/mp4',buffer:Buffer.from('not audio')});
   await page.fill('#meetingTitle','Invalid fixture');
   await page.click('#importButton');assert.equal(await page.locator('#consent').evaluate(e=>e.validity.valueMissing),true);
   assert.equal(sends,0);await page.check('#consent');await page.click('#importButton');
   await page.waitForFunction(()=>document.querySelector('#alert').textContent.includes("couldn't read"));assert.equal(sends,0);
   // Test boundaries without allocating a 30-minute AudioBuffer.
   const bounds=await page.evaluate(async()=>{
    checkDuration(1800);let durationError='',sizeError='',channelError='';
    try{checkDuration(1800.01)}catch(e){durationError=e.message}
    try{await localImport({name:'large.mp3',size:24*1024*1024+1})}catch(e){sizeError=e.message}
    try{pcm16Mono({length:1,sampleRate:16000,numberOfChannels:3})}catch(e){channelError=e.message}
    return [durationError,sizeError,channelError];
   });
   assert.match(bounds[0],/30 minutes/);assert.match(bounds[1],/24 MiB/);assert.match(bounds[2],/mono or stereo/);
  }
  await page.locator('#audioFile').setInputFiles(file);await page.fill('#meetingTitle','Format test '+index);
  await page.selectOption('#speech','en');await page.check('#consent');
  const response=page.waitForResponse(r=>r.request().method()==='POST'&&new URL(r.url()).pathname==='/api/meetings');
  await page.click('#importButton');const r=await response;assert.equal(r.status(),202);
  await page.locator('.phrase').first().waitFor({timeout:100000});assert.equal(sends,1);
  const details=await page.evaluate(async()=>await json('/api/meetings/'+current.id));const {id}=details;
  assert.equal(details.status,'ready');assert.ok(details.phrases.length>0);assert.ok(details.phrases.every(p=>p.b>p.a&&p.a>=0&&p.b<=details.duration));
  await page.locator('.phrase').first().click();await page.waitForFunction(()=>document.querySelector('#player').duration>0);
  const clip=await page.locator('#player').evaluate(x=>x.duration);
  assert.ok(Math.abs(clip-(details.phrases[0].b-details.phrases[0].a)/1000)<0.03);
  const stored=await readFile(join(store,id+'.wav'));
  if(index===0){assert.deepEqual(stored,await readFile(file))}else{
   assert.match(details.origin,/PCM WAV/);assert.equal(stored.readUInt16LE(22),1);
   assert.equal(stored.readUInt32LE(24),16000);assert.equal(stored.readUInt16LE(34),16);
   assert.ok(Math.abs(details.duration-durations[0])<300,'Normalized fixture duration drift >300 ms');
  }
  durations.push(details.duration);console.log(['WAV','MP3','M4A'][index],details.duration+' ms;',details.phrases.length+' phrases;',clip+'s first clip');await page.close();
 }
 assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
}finally{if(browser)await browser.close();server.kill()}
