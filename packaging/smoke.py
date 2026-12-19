"""Test the extracted app, its bundled model, and source-linked reviewed export."""
import hashlib, io, json, os, platform, shutil, subprocess, sys, tarfile, tempfile, time, urllib.error, urllib.request, wave, zipfile
from pathlib import Path
REF='5eaee0cc9024eb9e9a99469199920c8b7f5cb9ec'
URL=f'https://raw.githubusercontent.com/ggml-org/whisper.cpp/{REF}/samples/jfk.wav'
SHA='59dfb9a4acb36fe2a2affc14bacbee2920ff435cb13cc314a08c13f66ba7860e'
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
        else:
            with tarfile.open(artifact) as t:t.extractall(out,filter='data')
            entry=out/'MinuteTrace'/'MinuteTrace'
        assert entry.is_file(),str(entry)
        with urllib.request.urlopen(URL,timeout=45) as source:wav=source.read()
        assert hashlib.sha256(wav).hexdigest()==SHA
        with logfile.open('wb') as log:
            proc=subprocess.Popen([entry,'--headless','--data-dir',library,'--ready-file',loaded],cwd=root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
            try:
                for tick in range(450 if system=='Darwin' else 100):
                    if loaded.is_file() and loaded.stat().st_size>20:break
                    if proc.poll() is not None:raise RuntimeError(f'Native entrypoint exited early, status {proc.returncode}.')
                    if system=='Darwin' and tick in (100,300):
                        print(f'Native startup still pending for pid {proc.pid}; has library={library.exists()}',flush=True)
                        sample=root/f'sample-{tick}'
                        subprocess.run(['sample',str(proc.pid),'1','10','-file',str(sample)],capture_output=True,check=False,timeout=10)
                        if sample.is_file():
                            print('Process sample:',sample.read_text(errors='replace').split('Binary Images:')[0][:5500],flush=True)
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
                try:request('/api/meetings?title=Public+speech&file=jfk.wav&lang=en',wav)
                except urllib.error.HTTPError as e:assert e.code==400
                else:raise AssertionError('Import accepted without authorization flag.')
                meeting=json.loads(request('/api/meetings?title=Public+speech&file=jfk.wav&lang=en',wav,{'X-Authorized-Audio':'yes','Content-Type':'audio/wav'}))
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
                request('/api/shutdown',b'');assert proc.wait(10)==0
                print('PACKAGE OK',artifact.name,'| packaged asr, bounded clip, localized export')
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)
                if logfile.stat().st_size:sys.stderr.write(logfile.read_text(errors='replace').split('/#')[0]+'\n')
if __name__=='__main__':
    for package in sys.argv[1:]:main(Path(package).resolve())
