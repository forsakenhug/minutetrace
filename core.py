"""MinuteTrace: bounded, local audio indexing and export. No cloud services."""
from __future__ import annotations
import contextlib, datetime as dt, hashlib, io, json, math, os, re, sqlite3, subprocess, sys, uuid, wave, zipfile
from pathlib import Path
from languages import CODES, EXPORT
from agenda import CUES, draft_agenda

APP=Path(__file__).resolve().parent
ENGINE=APP/'engine'/'whisper'/'Release'/('whisper-cli.exe' if os.name=='nt' else 'whisper-cli')
MODEL=APP/'models'/'ggml-base.bin'
MAX_BYTES=150*1024*1024
MAX_SEC=30*60

class Invalid(ValueError): pass
class Missing(LookupError): pass
def clean(value,limit):
    if not isinstance(value,str) or len(value)>limit or not value.strip(): raise Invalid('Campo vazio ou longo demais.')
    return value.strip()
def validate_wav(path):
    try:
        with wave.open(str(path),'rb') as w:
            ch,sw,rate,n,comp,_=w.getparams()
            if comp!='NONE' or sw!=2 or ch not in (1,2) or not 8000<=rate<=96000:
                raise Invalid('Use WAV PCM de 16 bits, mono ou estéreo (8 a 96 kHz).')
            if not n or n>rate*MAX_SEC: raise Invalid('O áudio precisa ter entre um instante e 30 minutos.')
            w.setpos(n-1)
            if len(w.readframes(1))!=sw*ch: raise Invalid('O WAV está incompleto.')
            return (n*1000+rate-1)//rate
    except (wave.Error,EOFError,ValueError,OSError) as ex:
        if isinstance(ex,Invalid):raise
        raise Invalid('Arquivo inválido. Importe um WAV PCM de 16 bits.') from ex

def cut(path,start,end):
    buf=io.BytesIO()
    with wave.open(str(path),'rb') as src, wave.open(buf,'wb') as dest:
        rate=src.getframerate(); n=src.getnframes()
        first=min(n,max(0,start*rate//1000)); last=min(n,max(0,end*rate//1000))
        dest.setnchannels(src.getnchannels()); dest.setsampwidth(src.getsampwidth());dest.setframerate(rate)
        if last<=first:raise Invalid('Trecho sem duração.')

        src.setpos(first); dest.writeframes(src.readframes(last-first))
    return buf.getvalue()

def segments_from(result,duration):
    """Accept only source-audio segment spans; token offsets use a different contract."""
    invalid='O motor devolveu trechos incompatíveis com o áudio. Nenhuma fala foi salva.'
    rows=result.get('transcription') if isinstance(result,dict) else None
    if not isinstance(rows,list):raise Invalid(invalid)
    items=[]; previous_start=-1
    for row in rows:
        if not isinstance(row,dict) or not isinstance(row.get('text'),str):raise Invalid(invalid)
        offsets=row.get('offsets')
        if not isinstance(offsets,dict):raise Invalid(invalid)
        a,b=offsets.get('from'),offsets.get('to')
        t=row['text'].strip()
        if (type(a) is not int or type(b) is not int or not 0<=a<=b<=duration
                or a<previous_start or (t and a==b)):raise Invalid(invalid)
        # whisper-cli JSON normally contains a second presentation of the same
        # segment times. Never choose one speculatively when they disagree.
        if 'timestamps' in row:
            times=row['timestamps']
            if not isinstance(times,dict):raise Invalid(invalid)
            for key,ms in (('from',a),('to',b)):
                seconds,frac=divmod(ms,1000)
                minutes,seconds=divmod(seconds,60)
                hours,minutes=divmod(minutes,60)
                if times.get(key)!=f'{hours:02}:{minutes:02}:{seconds:02},{frac:03}':raise Invalid(invalid)
        previous_start=a
        if t:items.append((len(items)+1,a,b,t,t))
    return items

def stamp(ms):
    m,s=divmod(ms//1000,60);return f'{m:02d}:{s:02d}.{ms%1000:03d}'
def plain(value):
    value=' '.join(str(value).split()).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
    return re.sub(r'([\\\x60*_{}\[\]()#+.!|~-])',r'\\\1',value)

class Archive:
    def __init__(self,folder):
        self.folder=Path(folder); self.folder.mkdir(exist_ok=True,parents=True); self.db=self.folder/'minutetrace.sqlite3'
        with self.conn() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS meetings(id TEXT PRIMARY KEY,title TEXT NOT NULL,origin TEXT NOT NULL,digest TEXT NOT NULL,
              duration INTEGER NOT NULL,created TEXT NOT NULL, status TEXT NOT NULL,notice TEXT NOT NULL DEFAULT '',lang TEXT NOT NULL DEFAULT 'auto', detected TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS phrases(meeting TEXT NOT NULL REFERENCES meetings ON DELETE CASCADE,
              seq INTEGER NOT NULL,a INTEGER NOT NULL,b INTEGER NOT NULL,raw TEXT NOT NULL,text TEXT NOT NULL, PRIMARY KEY(meeting,seq));
            CREATE TABLE IF NOT EXISTS decisions(id TEXT PRIMARY KEY,meeting TEXT NOT NULL,seq INTEGER NOT NULL,
              text TEXT NOT NULL,quote TEXT NOT NULL,created TEXT NOT NULL, FOREIGN KEY(meeting,seq) REFERENCES phrases(meeting,seq) ON DELETE CASCADE);
            """)
            c.execute("UPDATE meetings SET status='error',notice='O processamento foi interrompido. Tente novamente.' WHERE status='running'")
    @contextlib.contextmanager
    def conn(self):
        c=sqlite3.connect(self.db,timeout=15);c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON')
        try:
            with c:yield c
        finally:c.close()
    def path(self,m):return self.folder/(uuid.UUID(m).hex+'.wav')
    def create(self,path,title,origin,lang="auto"):
        if lang not in ["auto",*CODES]:raise Invalid("Idioma não disponível.")
        d=validate_wav(path); m=uuid.uuid4().hex; title=clean(title,150);origin=clean(origin,250)
        with open(path,'rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
        dest=self.path(m);os.replace(path,dest)
        try:
            with self.conn() as c:c.execute("INSERT INTO meetings VALUES(?,?,?,?,?,?,'running','',?,'')",(m,title,origin,sha,d,dt.datetime.now(dt.timezone.utc).isoformat(),lang))
        except BaseException:
            dest.unlink(missing_ok=True);raise
        return m
    def transcribe(self,m):
        # A crashed previous attempt may have left JSON behind. A new attempt
        # must never publish that output as if the current run had produced it.
        pre=self.folder/(m+'.'+uuid.uuid4().hex+'.asr')
        try:
            if not ENGINE.is_file() or not MODEL.is_file():raise Invalid('Motor ou modelo local ausente. Nenhum áudio foi enviado.')
            with self.conn() as c:lang=c.execute('SELECT lang FROM meetings WHERE id=?',(m,)).fetchone()[0]
            proc=subprocess.run([str(ENGINE),'-ng','-t','4','-l',lang,'-ml','78','-sow','-m',str(MODEL),'-f',str(self.path(m)),'-oj','-of',str(pre)],
                     stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=3600,
                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if proc.returncode:raise Invalid('O motor local não conseguiu interpretar este WAV.')
            data=json.loads(Path(str(pre)+'.json').read_text('utf-8-sig'))
            with self.conn() as c:
                meeting=c.execute('SELECT duration FROM meetings WHERE id=?',(m,)).fetchone()
                if not meeting:return
                rows=segments_from(data,meeting['duration'])
                c.executemany('INSERT INTO phrases VALUES(?,?,?,?,?,?)',[(m,*x) for x in rows])
                c.execute("UPDATE meetings SET status='ready',detected=?,notice=? WHERE id=?",(data.get('result',{}).get('language',lang),'' if rows else 'O motor não identificou fala.',m))
        except Exception as ex:
            with self.conn() as c:c.execute("UPDATE meetings SET status='error',notice=? WHERE id=?",(str(ex) if isinstance(ex,Invalid) else 'Não foi possível concluir a transcrição local.',m))
        finally:Path(str(pre)+'.json').unlink(missing_ok=True)
    def all(self):
        with self.conn() as c:return [dict(x) for x in c.execute('SELECT id,title,duration,status,created FROM meetings ORDER BY created DESC')]
    def detail(self,m):
        with self.conn() as c:
            r=c.execute('SELECT * FROM meetings WHERE id=?',(m,)).fetchone()
            if not r:raise Missing()
            phrases=[dict(x) for x in c.execute('SELECT seq,a,b,raw,text FROM phrases WHERE meeting=? ORDER BY seq',(m,))]
            spoken=r['detected']
            return {**dict(r),'phrases':phrases,'agenda':draft_agenda(phrases,spoken) if r['status']=='ready' else [],'agenda_supported':spoken in CUES,
                    'decisions':[dict(x) for x in c.execute('SELECT id,seq,text,quote FROM decisions WHERE meeting=? ORDER BY created',(m,))]}
    def phrase(self,m,i):
        with self.conn() as c:
            r=c.execute('SELECT * FROM phrases WHERE meeting=? AND seq=?',(m,i)).fetchone()
            if not r:raise Missing()
            return dict(r)
    def edit(self,m,i,text):
        with self.conn() as c:
            if not c.execute('UPDATE phrases SET text=? WHERE meeting=? AND seq=?',(clean(text,3000),m,i)).rowcount:raise Missing()
    def decide(self,m,i,text,checked):
        if checked is not True:raise Invalid('Ouça e confira a fonte antes de confirmar.')
        p=self.phrase(m,i)
        with self.conn() as c:c.execute('INSERT INTO decisions VALUES(?,?,?,?,?,?)',(uuid.uuid4().hex,m,i,clean(text,1200),p['text'],dt.datetime.now(dt.timezone.utc).isoformat()))
    def drop(self,m):
        r=self.detail(m)
        if r['status']=='running':raise Invalid('Aguarde o processamento para apagar.')
        with self.conn() as c:c.execute('DELETE FROM meetings WHERE id=?',(m,))
        self.path(m).unlink(missing_ok=True)
    def retry(self,m):
        with self.conn() as c:
            if not c.execute("UPDATE meetings SET status='running',notice='' WHERE id=? AND status='error'",(m,)).rowcount:raise Invalid('A transcrição não está em estado de falha.')
    @staticmethod
    def _clip_export_name(i):
        return f'fontes/trecho-{i:04d}.wav'

    def _export_detail(self,m,locale):
        if locale not in EXPORT:raise Invalid("Idioma não disponível.")
        r=self.detail(m)
        if r['status']!='ready':raise Invalid('Aguarde a transcrição antes de exportar.')
        return r,EXPORT[locale]

    def _render_minutes(self,r,t,locale,audio=False,agenda=False):
        clips={p['seq']:p for p in r['phrases']}; name=self._clip_export_name
        lines=[f"# {plain(r['title'])}",'',t[0],'',f"{t[12]}: {plain(r['detected'])}",f"ID: {r['id']}",'']
        if not audio:lines += [t[11],'']
        lines += ['## '+t[3],'']
        for d in r['decisions']:
            i=d['seq'];p=clips[i];times=f"#{i} · {stamp(p['a'])} {t[5]} {stamp(p['b'])}"
            source=f"[{times}]({name(i)})" if audio else f"[{times}](#source-{i})"
            lines += [f"- {plain(d['text'])}",f"  - {t[4]}: {source}",f"  - {t[6]}: “{plain(d['quote'])}”",'']
        if not r['decisions']:lines+=[t[7],'']
        if agenda and r['agenda']:
            headings={'pt-BR':('Rascunho da pauta — não confirmado','Assunto mencionado','Possível próximo passo'),'en':('Agenda draft — unconfirmed','Topic mentioned','Possible next step'),'es':('Borrador de agenda — sin confirmar','Tema mencionado','Posible próximo paso')}[locale]
            lines += ['## '+headings[0],'']
            for entry in r['agenda']:
                i=entry['seq']; p=clips[i]
                label=headings[1] if entry['kind']=='topic' else headings[2]
                lines += [f"- **{label}:** {plain(entry['text'])}",f"  - {t[4]}: [#{i} · {stamp(p['a'])}](#source-{i})",'']
        lines+=['## '+t[8],'']
        for p in r['phrases']:
            lines += [f'<a id="source-{p["seq"]}"></a>',f"- #{p['seq']} · {stamp(p['a'])} {t[5]} {stamp(p['b'])}: {plain(p['text'])}"]
        return ('\n'.join(lines)+'\n').encode('utf-8')

    def export_markdown(self,m,locale="pt-BR",*,agenda=False,decisions_only=False):
        r,t=self._export_detail(m,locale)
        if not decisions_only:
            return self._render_minutes(r,t,locale,agenda=agenda)
        labels={
            'pt-BR':('Só decisões confirmadas','Sem transcrição, citações ou áudio. Confira as decisões antes de compartilhar.'),
            'en':('Confirmed decisions only','No transcript, quotations or audio. Review the decisions before sharing.'),
            'es':('Solo decisiones confirmadas','Sin transcripción, citas ni audio. Revisa las decisiones antes de compartir.'),
        }
        title,notice=labels[locale]
        lines=[f"# {plain(r['title'])}",'',notice,'','## '+title,'']
        clips={p['seq']:p for p in r['phrases']}
        for decision in r['decisions']:
            i=decision['seq'];p=clips[i]
            lines += [f"- {plain(decision['text'])}",f"  - {t[4]}: #{i} · {stamp(p['a'])} {t[5]} {stamp(p['b'])}",'']
        if not r['decisions']:lines += [t[7],'']
        return ('\n'.join(lines).rstrip()+'\n').encode('utf-8')

    def export(self,m,locale="pt-BR",audio=False,agenda=False):
        r,t=self._export_detail(m,locale)
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            if audio:
                clips={p['seq']:p for p in r['phrases']}
                for i in dict.fromkeys(d['seq'] for d in r['decisions']):
                    p=clips[i]
                    z.writestr(self._clip_export_name(i),cut(self.path(m),p['a'],p['b']))
            z.writestr(t[9]+'.md',self._render_minutes(r,t,locale,audio,agenda))
        return out.getvalue()
