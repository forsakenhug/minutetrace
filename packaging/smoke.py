"""Test the extracted app, its bundled model, and source-linked reviewed export."""
import hashlib, io, json, os, platform, shutil, struct, subprocess, sys, tarfile, tempfile, time, urllib.error, urllib.request, wave, zipfile
from pathlib import Path
REF='5eaee0cc9024eb9e9a99469199920c8b7f5cb9ec'
URL=f'https://raw.githubusercontent.com/ggml-org/whisper.cpp/{REF}/samples/jfk.wav'
SHA='59dfb9a4acb36fe2a2affc14bacbee2920ff435cb13cc314a08c13f66ba7860e'
def verify_windows_launchers(folder):
    # Check the actual archive, not its build flags. A console subsystem opens
    # a terminal when launched by Explorer; a GUI subsystem does not.
    for name,expected in [('MinuteTrace.exe',2),('MinuteTrace-CLI.exe',3)]:
        with (folder/name).open('rb') as f:
            if f.read(2)!=b'MZ':raise ValueError(f'{name}: missing DOS header')
            f.seek(0x3c);offset,=struct.unpack('<I',f.read(4));f.seek(offset)
            if f.read(4)!=b'PE\0\0':raise ValueError(f'{name}: invalid PE signature')
            f.seek(offset+24)
            if f.read(2)!=b'\x0b\x02':raise ValueError(f'{name}: not a PE32+ executable')
            f.seek(offset+24+68);subsystem,=struct.unpack('<H',f.read(2))
        if subsystem!=expected:raise ValueError(f'{name}: expected subsystem {expected}, got {subsystem}')
    help_text=subprocess.run([folder/'MinuteTrace-CLI.exe','--help'],check=True,
                             capture_output=True,timeout=30,
                             creationflags=subprocess.CREATE_NO_WINDOW).stdout
    if b'--headless' not in help_text:raise ValueError('Terminal launcher did not write help to stdout.')

def main(artifact):
    if not artifact.name.endswith(('.zip','.tar.gz')):raise ValueError(artifact)
    with tempfile.TemporaryDirectory(prefix='smoke-',dir=artifact.parent.parent/'scratch'/'packaging') as temp:
        root=Path(temp);out=root/'extracted';out.mkdir();loaded=root/'ready';library=root/'library';logfile=root/'log'
        system=platform.system()
        if system=='Darwin':
            subprocess.run(['ditto','-x','-k',str(artifact),str(out)],check=True)
            app=out/'MinuteTrace.app'
            subprocess.run(['codesign','--verify','--deep','--strict','--verbose=2',str(app)],check=True)
            entry=app/'Contents'/'MacOS'/'MinuteTrace'
        elif system=='Windows':
            with zipfile.ZipFile(artifact) as z:z.extractall(out)
            entry=out/'MinuteTrace'/'MinuteTrace.exe'
            verify_windows_launchers(entry.parent)
        else:
            with tarfile.open(artifact) as t:t.extractall(out,filter='data')
            entry=out/'MinuteTrace'/'MinuteTrace'
        assert entry.is_file(),str(entry)
        with urllib.request.urlopen(URL,timeout=45) as source:wav=source.read()
        assert hashlib.sha256(wav).hexdigest()==SHA
        with logfile.open('wb') as log:
            proc=subprocess.Popen([entry,'--headless','--data-dir',library,'--ready-file',loaded],cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            try:
                for _ in range(450 if system=='Darwin' else 100):
                    if loaded.is_file() and loaded.stat().st_size>20:break
                    if proc.poll() is not None:raise RuntimeError(f'Native entrypoint exited early, status {proc.returncode}.')
                    time.sleep(.2)
                else:raise TimeoutError('Native app did not become ready before deadline.')
                url=loaded.read_text().strip()
                base,token=url.split('/#')
                def request(path, data=None, headers=None):
                    h={'Authorization':'Bearer '+token,'Origin':base}
                    if headers:h.update(headers)
                    req=urllib.request.Request(base+path,data=data,headers=h)
                    with urllib.request.urlopen(req,timeout=30) as rsp:return rsp.read()
                assert b'MinuteTrace' in request('/')
                assert b'confirmada' in request('/i18n.js')
                assert len(json.loads(request('/api/languages'))['speech'])==99
                upload='/api/meetings?title=Public+speech&file=jfk.wav&lang=en'
                # Reject before reading a body. Sending a WAV here races the early response
                # against a socket reset on macOS when the body is intentionally not drained.
                try:request(upload,b'')
                except urllib.error.HTTPError as e:
                    with e:assert e.code==400 and json.load(e)['error']=='Confirme a autorização antes de importar.'
                else:raise AssertionError('Import accepted without authorization flag.')
                assert json.loads(request('/api/meetings'))==[]
                meeting=json.loads(request(upload,wav,{'X-Authorized-Audio':'yes','Content-Type':'audio/wav'}))
                path='/api/meetings/'+meeting['id']
                for i in range(120):
                    report=json.loads(request(path))
                    if report['status']!='running':break
                    time.sleep(.5)
                print('ASR: ', report['status'],report.get('detected'),report['notice'],flush=True)
                assert report['status']=='ready' and report['detected']=='en'
                phrase=next(row for row in report['phrases'] if 'country' in row['text'].lower())
                clip=request(f"{path}/phrases/{phrase['seq']}/clip")
                with wave.open(io.BytesIO(clip)) as sf:
                    length=sf.getnframes()/sf.getframerate();assert abs(length-(phrase['b']-phrase['a'])/1000)<.02
                request(path+'/decisions',json.dumps({'seq':phrase['seq'],'text':'Reviewed public-speech sample.','checked':True}).encode(),{'Content-Type':'application/json'})
                with zipfile.ZipFile(io.BytesIO(request(path+'/export?locale=en'))) as z:
                    assert z.namelist()==['Minutes.md'];ms=z.read('Minutes.md');assert b'Confirmed decisions' in ms and b'Reviewed public' in ms and b'#source-' in ms
                with zipfile.ZipFile(io.BytesIO(request(path+'/export?locale=es&audio=1'))) as z:
                    assert z.read(next(n for n in z.namelist() if n.endswith('.wav')))==clip
                edit_path=f"{path}/phrases/{phrase['seq']}"
                request(edit_path,json.dumps({'text':'We need to review the public speech.'}).encode(),{'Content-Type':'application/json'})
                suggestion=next(row for row in json.loads(request(path))['agenda'] if row['seq']==phrase['seq'])
                assert suggestion=={'kind':'action','seq':phrase['seq'],'text':'We need to review the public speech.'}
                assert request(edit_path+'/clip')==clip
                with zipfile.ZipFile(io.BytesIO(request(path+'/export?locale=en'))) as z:
                    assert b'Agenda draft' not in z.read('Minutes.md')
                with zipfile.ZipFile(io.BytesIO(request(path+'/export?locale=en&agenda=1'))) as z:
                    draft=z.read('Minutes.md')
                    assert z.namelist()==['Minutes.md'] and b'Agenda draft' in draft and b'We need to review the public speech' in draft
                markdown=request(path+'/export?locale=en&format=markdown&agenda=1')
                assert markdown==draft
                decisions=request(path+'/export?locale=en&format=decisions')
                assert b'Confirmed decisions only' in decisions and b'Reviewed public' in decisions
                assert b'Agenda draft' not in decisions and b'Reviewed quote' not in decisions
                assert b'#source-' not in decisions and b'We need to review the public speech' not in decisions
                assert b'.wav' not in decisions and meeting['id'].encode() not in decisions
                request('/api/shutdown',b'');assert proc.wait(10)==0
                print('PACKAGE OK',artifact.name,'| packaged asr, bounded clip, localized export')
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)
                if logfile.stat().st_size:sys.stderr.write(logfile.read_text(errors='replace').split('/#')[0]+'\n')
if __name__=='__main__':
    for package in sys.argv[1:]:main(Path(package).resolve())
