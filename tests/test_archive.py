import hashlib, io, json, shutil, sys, tempfile, unittest, uuid, wave, zipfile
from pathlib import Path
from unittest.mock import patch
APP=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(APP))
from core import Archive,Invalid,Missing,segments_from,cut,validate_wav
from languages import CODES

def wav(p,seconds=2,rate=8000):
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,rate,0,'NONE','not compressed'))
        w.writeframes(bytes([12,0,20,0])*(seconds*rate//2))

class LocalFlow(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.a=Archive(self.root)
    def imported(self,lang='auto'):
        p=self.root/'input.wav';wav(p);return self.a.create(p,'Budget','PRIVATE-original.wav',lang)
    def ready(self):
        m=self.imported()
        with self.a.conn() as c:
            c.execute("UPDATE meetings SET status='ready',detected='pt' WHERE id=?",(m,))
            c.execute('INSERT INTO phrases VALUES(?,1,250,1250,?,?)',(m,'Pontes','Pontes'))
        return m
    def test_validated_bounds_and_pcm(self):
        p=self.root/'x.wav';wav(p);self.assertEqual(validate_wav(p),2000)
        with wave.open(io.BytesIO(cut(p,250,1250))) as w:self.assertEqual(w.getnframes(),8000)
        with wave.open(io.BytesIO(cut(p,1750,90000))) as w:self.assertEqual(w.getnframes(),2000)
        with self.assertRaises(Invalid):cut(p,3000,4000)
    def test_truncated_rejected(self):
        p=self.root/'x.wav';wav(p);p.write_bytes(p.read_bytes()[:-1])
        with self.assertRaises(Invalid):validate_wav(p)
    def test_reject_language_and_impossible_source_timeline(self):
        self.assertEqual(len(set(CODES)),99)
        with self.assertRaises(Invalid):self.imported('not-a-language')
        with self.assertRaises(Invalid):
            segments_from({'transcription':[{'text':'ok','offsets':{'from':-100,'to':9000}},{'text':'expired','offsets':{'from':6000,'to':6500}}]},2000)
    def test_correction_does_not_overwrite_original_and_verified_snapshot(self):
        m=self.ready();self.a.edit(m,1,'Pontos')
        with self.assertRaises(Invalid):self.a.decide(m,1,'Decisão',False)
        self.a.decide(m,1,'Decisão',True);self.a.edit(m,1,'Pontos novos')
        d=self.a.detail(m);self.assertEqual(d['phrases'][0]['raw'],'Pontes');self.assertEqual(d['decisions'][0]['quote'],'Pontos')
    def test_export_default_minimal_optional_source(self):
        m=self.ready();self.a.decide(m,1,'Aprovar',True)
        for code,title,marker in [('pt-BR','Ata','Decisões confirmadas'),('en','Minutes','Confirmed decisions'),('es','Acta','Decisiones confirmadas')]:
            with zipfile.ZipFile(io.BytesIO(self.a.export(m,code))) as z:
                self.assertEqual(z.namelist(),[title+'.md']);body=z.read(title+'.md').decode()
                self.assertIn(marker,body);self.assertIn('Aprovar',body);self.assertIn('#source-1',body);self.assertNotIn('PRIVATE-original',body);self.assertNotIn(self.a.detail(m)['digest'],body);self.assertIn('\n\n',body)
        with zipfile.ZipFile(io.BytesIO(self.a.export(m,'en',True))) as z:
            self.assertIn('fontes/trecho-0001.wav',z.namelist())
            with wave.open(io.BytesIO(z.read('fontes/trecho-0001.wav'))) as w:self.assertEqual(w.getnframes(),8000)
    def test_direct_markdown_matches_the_text_only_zip(self):
        m=self.ready()
        self.a.decide(m,1,'Keep the audio local',True)
        for code in ('pt-BR','en','es'):
            with zipfile.ZipFile(io.BytesIO(self.a.export(m,code,agenda=True))) as z:
                self.assertEqual(self.a.export_markdown(m,code,agenda=True),z.read(z.namelist()[0]))

    def test_decisions_only_does_not_include_quotes_transcript_or_draft(self):
        m=self.ready()
        self.a.edit(m,1,'Vamos revisar a pauta PRIVATETRANSCRIPT.')
        self.a.decide(m,1,'Keep the audio local',True)
        content=self.a.export_markdown(m,'en',agenda=True,decisions_only=True).decode('utf-8')
        self.assertIn('Keep the audio local',content)
        self.assertIn('Source: #1',content)
        self.assertNotIn('PRIVATETRANSCRIPT',content)
        self.assertNotIn('Agenda draft',content)
        self.assertNotIn('PRIVATE-original',content)
        self.assertNotIn(m,content)
        self.assertNotIn('fontes/',content)

    def test_direct_markdown_still_requires_a_ready_meeting_and_valid_locale(self):
        with self.assertRaises(Invalid):
            self.a.export_markdown(self.imported())
        with self.assertRaises(Invalid):
            self.a.export_markdown(self.ready(),'unknown')

    def test_deletion_and_interrupt(self):
        m=self.imported();self.assertTrue(self.a.path(m).exists())
        with self.assertRaises(Invalid):self.a.drop(m)
        second=Archive(self.root);self.assertEqual(second.detail(m)['status'],'error');second.retry(m)
        self.assertEqual(second.detail(m)['status'],'running')
        with second.conn() as c:c.execute("UPDATE meetings SET status='error' WHERE id=?",(m,))
        second.drop(m);self.assertFalse(second.path(m).exists());self.assertEqual(second.all(),[])
    def test_whisper_invocation_never_translates_and_uses_user_language(self):
        m=self.imported('es');f=self.root/'exists';f.touch();called=[]
        from types import SimpleNamespace
        def mock(args,**kwargs):
            called.append(args)
            Path(str(args[args.index('-of')+1])+'.json').write_text(json.dumps({'result':{'language':'es'},'transcription':[{'text':'hola','offsets':{'from':0,'to':1600}}]}))
            return SimpleNamespace(returncode=0)
        with patch('core.ENGINE',f),patch('core.MODEL',f),patch('core.subprocess.run',mock):self.a.transcribe(m)
        self.assertEqual(called[0][called[0].index('-l')+1],'es');self.assertNotIn('--translate',called[0]);self.assertEqual(self.a.detail(m)['detected'],'es')
