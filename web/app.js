'use strict';
const $=id=>document.getElementById(id), catalog=window.MINUTE_TRACE_I18N;
const languages=Object.keys(catalog), names={'pt-BR':'Português (Brasil)',en:'English',es:'Español'};
let locale=localStorage.getItem('mt:locale');if(!languages.includes(locale))locale=languages.find(x=>navigator.language.split('-')[0]===x.split('-')[0])||'en';
const t=s=>catalog[locale]?.[s]??s;
const cap=location.hash.slice(1);if(cap){sessionStorage.setItem('mt:session',cap);history.replaceState(null,'',location.pathname)}
const token=sessionStorage.getItem('mt:session')||'';
let current=null,active=null,clipURL='',heard=false,rows=[],speech=[],outputs=[],timer,alertTimer,revision=0,openVersion=0;
const originals=[], walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
while(walker.nextNode()){const n=walker.currentNode,k=n.nodeValue.trim();if(k)originals.push([n,n.nodeValue,k]);}
const placeholders=[...document.querySelectorAll('[placeholder]')].map(e=>[e,e.placeholder]);
const langName=(code)=>{try{return new Intl.DisplayNames([locale],{type:'language'}).of(code==='jw'?'jv':code==='tl'?'fil':code)||code}catch{return code}};
const msTime=n=>String(Math.floor(n/60000)).padStart(2,'0')+':'+String(Math.floor(n/1000)%60).padStart(2,'0');
function opt(select,value,text){const el=document.createElement('option');el.value=value;el.textContent=text;select.append(el)}
function alertText(msg){$('alert').textContent=t(msg);clearTimeout(alertTimer);alertTimer=setTimeout(()=>{$('alert').textContent=''},6500)}
function elt(tag,cls,text){const el=document.createElement(tag);if(cls)el.className=cls;if(text!==undefined)el.textContent=text;return el}
function speakButtons(){const ss=$('speech'),old=ss.value||'auto';ss.replaceChildren();opt(ss,'auto',t('Detectar automaticamente'));const comparison=new Intl.Collator(locale);[...speech].sort((a,b)=>comparison.compare(langName(a),langName(b))).forEach(c=>opt(ss,c,langName(c)+' ('+c+')'));ss.value=old;const ol=$('outlang'),prior=ol.value;ol.replaceChildren();outputs.forEach(c=>opt(ol,c,names[c]||langName(c)));ol.value=outputs.includes(prior)?prior:locale}
function translateStatic(){
  document.documentElement.lang=locale;document.title=t('MinuteTrace | Caderno de reuniões');
  originals.forEach(([node,full,key])=>{node.nodeValue=full.replace(key,t(key))});
  placeholders.forEach(([el,text])=>{el.placeholder=t(text)});
  if(!$('locale').options.length)languages.forEach(c=>opt($('locale'),c,names[c]||langName(c)));$('locale').value=locale;
  speakButtons();showBooks();if(current)render(false);
}
$('locale').onchange=()=>{locale=$('locale').value;localStorage.setItem('mt:locale',locale);translateStatic();if(outputs.includes(locale))$('outlang').value=locale};
async function req(path,options={}){
 let resp;try{resp=await fetch(path,{cache:'no-store',...options,headers:{Authorization:'Bearer '+token,...options.headers}})}catch{throw Error(t('Sem conexão com o aplicativo local.'))}
 if(!resp.ok){const d=await resp.json().catch(()=>({}));throw Error(t(d.error||'Não foi possível ler a solicitação.'))}return resp;
}
const json=async(path,op)=> (await req(path,op)).json();
function action(fn){return async(...args)=>{try{await fn(...args)}catch(e){alertText(e.message||String(e))}}}
const api=()=>'/api/meetings/'+current.id;
const post=data=>({method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
const player=$('player'), rateSelect=$('playbackRate'), replayButton=$('replayClip');
rateSelect.value='1';
function applyPlaybackRate(){const rate=Number(rateSelect.value);player.defaultPlaybackRate=rate;player.playbackRate=rate}
rateSelect.onchange=applyPlaybackRate;
async function playClip(){try{await player.play()}catch{/* Native controls remain available. */}}
replayButton.onclick=async()=>{if(!clipURL||!active||replayButton.disabled)return;player.currentTime=0;await playClip()};
function resetClip(){revision++;active=null;heard=false;replayButton.disabled=true;player.pause();player.removeAttribute('src');player.load();if(clipURL)URL.revokeObjectURL(clipURL);clipURL='';$('editor').hidden=true;$('confirm').checked=false;$('decisionText').value=''}
function showBooks(){let list=$('library');list.replaceChildren();if(!rows.length){list.append(elt('small','hint',t('Não há reuniões neste caderno.')));return}for(const row of rows){const b=elt('button','book',row.title);b.setAttribute('aria-current',String(current?.id===row.id));b.onclick=action(()=>openMeeting(row.id));list.append(b)}}
async function library(){rows=await json('/api/meetings');showBooks()}
function home(){openVersion++;clearTimeout(timer);current=null;resetClip();$('meeting').hidden=true;$('home').hidden=false;showBooks();$('meetingTitle').focus()}
$('new').onclick=home;
// Native decoders vary by platform. Never send the compressed input to a fallback service.
const importLimit={seconds:30*60, compressed:24*1024*1024, wav:150*1024*1024, sampleRate:16000};
const unreadable=()=>Error(t('Este navegador não conseguiu ler o áudio. Tente um WAV PCM de 16 bits.'));
function checkDuration(seconds){
 if(!Number.isFinite(seconds)||seconds<=0)throw unreadable();
 if(seconds>importLimit.seconds)throw Error(t('O áudio deve durar no máximo 30 minutos.'));
}
function metadataDuration(file){
 return new Promise((resolve,reject)=>{
  const el=document.createElement('audio'),url=URL.createObjectURL(file);
  const done=(ok,v)=>{clearTimeout(timer);el.onloadedmetadata=null;el.onerror=null;
   el.removeAttribute('src');el.load();URL.revokeObjectURL(url);(ok?resolve:reject)(v)};
  const timer=setTimeout(()=>done(false,unreadable()),15000);
  el.onloadedmetadata=()=>done(true,el.duration);el.onerror=()=>done(false,unreadable());
  el.preload='metadata';el.src=url;
 });
}
function pcm16Mono(decoded){
 const n=decoded.length,rate=decoded.sampleRate,channels=decoded.numberOfChannels;
 if(rate!==importLimit.sampleRate||n<1||!Number.isSafeInteger(n))throw unreadable();
 checkDuration(n/rate);
 if(channels!==1&&channels!==2)throw Error(t('Apenas áudio mono ou estéreo pode ser importado.'));
 const buffer=new ArrayBuffer(44+n*2),data=new DataView(buffer);
 const tag=(offset,s)=>{for(let i=0;i<s.length;i++)data.setUint8(offset+i,s.charCodeAt(i))};
 tag(0,'RIFF');data.setUint32(4,36+n*2,true);tag(8,'WAVE');tag(12,'fmt ');data.setUint32(16,16,true);
 data.setUint16(20,1,true);data.setUint16(22,1,true);data.setUint32(24,rate,true);data.setUint32(28,rate*2,true);
 data.setUint16(32,2,true);data.setUint16(34,16,true);tag(36,'data');data.setUint32(40,n*2,true);
 const left=decoded.getChannelData(0),right=channels===2?decoded.getChannelData(1):null;
 for(let i=0;i<n;i++){
  const sample=Math.max(-1,Math.min(1,right?(left[i]+right[i])*0.5:left[i]));
  data.setInt16(44+i*2,Math.round(sample*(sample<0?32768:32767)),true);
 }
 return new Blob([buffer],{type:'audio/wav'});
}
async function localImport(file){
 const ext=file.name.split('.').pop().toLowerCase();
 if(!file.size)throw Error(t('Arquivo vazio.'));
 if(ext==='wav'){if(file.size>importLimit.wav)throw Error(t('Tamanho do arquivo ou da mensagem fora do limite.'));
  return {body:file,source:file.name};}
 if(!['mp3','m4a'].includes(ext))throw Error(t('Escolha um arquivo WAV, MP3 ou M4A.'));
 if(file.size>importLimit.compressed)throw Error(t('O limite para MP3 e M4A é de 24 MiB.'));
 const seconds=await metadataDuration(file);checkDuration(seconds);
 let decoded;
 try{const context=new OfflineAudioContext(1,1,importLimit.sampleRate);
  decoded=await context.decodeAudioData(await file.arrayBuffer())}catch{throw unreadable()}
 checkDuration(decoded.duration);
 // Permit ordinary encoder delay/padding, but never silently file a materially shortened recording.
 if(Math.abs(decoded.duration-seconds)>Math.max(0.5,seconds*0.001))throw Error(t('A duração decodificada não confere. Importe uma cópia WAV para preservar os tempos.'));
 return {body:pcm16Mono(decoded),source:file.name.slice(0,220)+' → PCM WAV (16 kHz, mono)'};
}
$('audioFile').onchange=()=>{const f=$('audioFile').files[0];if(f&&!$('meetingTitle').value)$('meetingTitle').value=f.name.replace(/\.(wav|mp3|m4a)$/i,'').slice(0,150)};
let importInFlight=false;
$('importer').onsubmit=action(async(e)=>{
 e.preventDefault();if(importInFlight)return;
 const file=$('audioFile').files[0],title=$('meetingTitle').value.trim(),lang=$('speech').value||'auto';
 if(!file)throw Error(t('Selecione um áudio.'));
 if(!$('consent').checked)throw Error(t('Confirme a autorização antes de importar.'));
 importInFlight=true;
 const controls=['audioFile','meetingTitle','speech','consent','importButton'].map($);
 controls.forEach(x=>x.disabled=true);
 try{
  $('importButton').textContent=t(/\.wav$/i.test(file.name)?'Importando.':'Preparando uma cópia local…');
  const {body,source}=await localImport(file);
  $('importButton').textContent=t('Importando.');
  const params=new URLSearchParams({title,file:source,lang});
  const d=await json('/api/meetings?'+params,{method:'POST',headers:{'Content-Type':'audio/wav','X-Authorized-Audio':'yes'},body});
  $('importer').reset();await library();await openMeeting(d.id);
 }finally{importInFlight=false;controls.forEach(x=>x.disabled=false);$('importButton').textContent=t('Transcrever neste computador')}
});
async function openMeeting(id){
 const version=++openVersion;clearTimeout(timer);const result=await json('/api/meetings/'+id);if(version!==openVersion)return;
 const different=current?.id!==id;if(different){resetClip();$('search').value='';$('includeAudio').checked=false;$('includeAgenda').checked=false;$('agenda').open=false;$('outlang').value=locale}
 current=result;$('home').hidden=true;$('meeting').hidden=false;showBooks();render(true);
 if(current.status==='running')timer=setTimeout(action(async()=>{await openMeeting(id);if(current?.status!=='running')await library()}),750)
}
function render(){
 const r=current;if(!r)return;$('title').textContent=r.title;$('info').textContent=r.origin+' · '+msTime(r.duration)+(r.detected?' · '+t('Idioma detectado')+': '+langName(r.detected):'');
 $('retry').hidden=r.status!=='error';$('remove').disabled=r.status==='running';$('review').hidden=r.status!=='ready';
 $('state').textContent=r.status==='running'?t('Transcrevendo neste computador…'):r.notice?t(r.notice):t('Transcrição concluída. Confira as falas antes de registrar decisões.');
 $('count').textContent=r.phrases.length+' '+t('trechos');showPhrases();showDecisions();showAgenda();
 if(active)$('source').textContent=t('Fonte')+' #'+active.seq+' · '+msTime(active.a)+' — '+msTime(active.b);
}
function showPhrases(){
 const box=$('phrases');box.replaceChildren();if(!current)return;
 const norm=v=>v.normalize('NFD').replace(/\p{M}/gu,'').toLocaleLowerCase(locale);
 const words=norm($('search').value.trim());const filtered=current.phrases.filter(p=>norm(p.text).includes(words));
 if(!filtered.length)box.append(elt('small','hint',t('Sem resultados para esta busca.')));
 filtered.forEach(p=>{const b=elt('button','phrase');b.dataset.seq=p.seq;b.setAttribute('aria-current',String(active?.seq===p.seq));
 b.append(elt('span','clock','▶ '+msTime(p.a)),elt('span','phraseText',p.text));b.onclick=action(()=>selectClip(p));box.append(b)})
}
$('search').oninput=showPhrases;
async function selectClip(p){
 resetClip();const rev=revision;active=p;showPhrases();$('editor').hidden=false;
 $('source').textContent=t('Fonte')+' #'+p.seq+' · '+msTime(p.a)+' — '+msTime(p.b);$('correction').value=p.text;$('raw').textContent=p.raw;
 const blob=await(await req(api()+'/phrases/'+p.seq+'/clip')).blob();if(revision!==rev)return;
 clipURL=URL.createObjectURL(blob);player.src=clipURL;applyPlaybackRate();$('editor').scrollIntoView({block:'nearest'});await playClip();
}
player.onloadedmetadata=()=>{if(active&&clipURL&&player.currentSrc===clipURL){applyPlaybackRate();replayButton.disabled=false}};
player.onended=()=>{if(active&&clipURL&&player.currentSrc===clipURL&&player.ended)heard=true};
player.onerror=()=>{if(clipURL&&active&&player.currentSrc===clipURL){replayButton.disabled=true;alertText('Falha ao abrir o áudio.')}};
function showDecisions(){const box=$('decisions');box.replaceChildren();if(!current)return;if(!current.decisions.length)box.append(elt('p','hint',t('Nenhuma decisão confirmada.')));
 current.decisions.forEach(d=>{const article=elt('article');article.append(elt('p','',d.text));const b=elt('button','ghost',t('Fonte')+' #'+d.seq);b.onclick=action(()=>selectClip(current.phrases.find(p=>p.seq===d.seq)));article.append(b);box.append(article)})}
function showAgenda(){
 const box=$('agendaItems'), include=$('includeAgenda');
 box.replaceChildren();
 const bySeq=new Map(current.phrases.map(p=>[p.seq,p]));
 const items=current.agenda.filter(item=>bySeq.has(item.seq));
 include.disabled=!items.length;
 if(include.disabled) include.checked=false;
 if(!items.length){box.append(elt('p','hint',t(current.agenda_supported?'Nenhuma sugestão clara. Revise a transcrição.':'Sugestões disponíveis para falas em português, inglês e espanhol.')));return;}
 for(const item of items){
   const p=bySeq.get(item.seq), article=elt('article','agendaItem');
   const label=t(item.kind==='topic'?'Assunto mencionado':'Possível próximo passo');
   const source=elt('button','ghost',t('Fonte')+' #'+p.seq+' · '+msTime(p.a));
   source.type='button';
   source.onclick=action(()=>selectClip(p));
   article.append(elt('span','eyebrow',label),elt('p','',item.text),source);
   box.append(article);
 }
}
$('saveText').onclick=action(async()=>{if(!active)return;const id=current.id,p=active,value=$('correction').value;await json(api()+'/phrases/'+p.seq,post({text:value}));p.text=value.trim();if(current?.id===id){$('confirm').checked=false;await openMeeting(id);if(current?.id===id)alertText('Correção salva.')}});
$('addDecision').onclick=action(async()=>{if(!active)throw Error(t('Selecione um trecho.'));
 if($('correction').value.trim()!==active.text)throw Error(t('Salve ou descarte sua correção antes de confirmar uma decisão.'));
 if(!$('confirm').checked)throw Error(t('Confira o áudio e marque a confirmação.'));
 if(!heard)throw Error(t('Ouça o trecho até o fim antes de confirmar.'));
 const id=current.id;await json(api()+'/decisions',post({seq:active.seq,text:$('decisionText').value,checked:true}));await openMeeting(id);
 $('decisionText').value='';$('confirm').checked=false;alertText('Decisão adicionada.')});
function exportMeeting(format){
 return action(async()=>{
  const id=current?.id;if(!id)return;
  const q=new URLSearchParams({locale:$('outlang').value,format,
   audio:format==='zip'&&$('includeAudio').checked?'1':'0',
   agenda:format!=='decisions'&&$('includeAgenda').checked?'1':'0'});
  const blob=await(await req('/api/meetings/'+id+'/export?'+q)).blob();
  if(current?.id!==id)return;
  const suffix=format==='zip'?'.zip':format==='decisions'?'-decisions.md':'.md';
  const url=URL.createObjectURL(blob),link=document.createElement('a');
  link.href=url;link.download='MinuteTrace-'+id.slice(0,8)+suffix;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),10000);
  alertText('Ata exportada.');
 });
}
$('export').onclick=exportMeeting('zip');
$('exportMarkdown').onclick=exportMeeting('markdown');
$('exportDecisions').onclick=exportMeeting('decisions');
$('remove').onclick=action(async()=>{if(!confirm(t('Apagar definitivamente esta reunião e seu áudio local?')))return;await json(api(),{method:'DELETE'});home();await library();alertText('Reunião apagada.')});
$('retry').onclick=action(async()=>{await json(api()+'/retry',{method:'POST'});await openMeeting(current.id)});
$('quitLocal').onclick=action(async()=>{
 if(!confirm(t('Fechar o aplicativo local?')))return;
 await json('/api/shutdown',{method:'POST'});
 $('home').hidden=true;$('meeting').hidden=true;$('new').disabled=true;$('quitLocal').disabled=true;
 $('library').replaceChildren();resetClip();document.querySelector('main').append(elt('p','lead',t('Aplicativo local encerrado. Você pode fechar esta aba.')));
});
translateStatic();action(async()=>{const result=await json('/api/languages');speech=result.speech;outputs=result.export;speakButtons();await library()})();
