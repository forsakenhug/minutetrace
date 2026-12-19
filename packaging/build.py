"""Native, repeatable portable build. Never packages the checkout's library, cache or recordings."""
from __future__ import annotations
import hashlib, importlib.metadata, json, os, platform, re, shutil, struct, subprocess, sys, tarfile, tempfile, urllib.request, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'scratch'/'packaging'
OUT=ROOT/'dist'
REF='5eaee0cc9024eb9e9a99469199920c8b7f5cb9ec'
WHISPER='ggml-org/whisper.cpp'
URL='https://github.com/'+WHISPER
ASSETS={
 'source':(f'https://codeload.github.com/{WHISPER}/tar.gz/{REF}','2779bca626cadd18674fdd41ffa73e4fbf2dd90df5977d96fd36c97c1c9b68c9'),
 'windows':(URL+'/releases/download/b5907/whisper-bin-x64.zip','ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b'),
 'model':('https://huggingface.co/ggerganov/whisper.cpp/resolve/5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin?download=true','60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe'),
 'model-license':('https://raw.githubusercontent.com/openai/whisper/v20250625/LICENSE','b5d65a59060e68c4ff940e1eddfa6f94b2d68fdf58ed7f4dd57721c997e35e9d'),
}
SYSTEM=platform.system()
ARCH={'amd64':'x64','x86_64':'x64','aarch64':'arm64','arm64':'arm64'}.get(platform.machine().lower())
def run(*args,**kwargs):
    print('>',args[0],*args[1:],flush=True)
    subprocess.run(tuple(map(str,args)),check=True,**kwargs)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def get(key,filename,local=None):
    url,sha=ASSETS[key];p=WORK/'inputs'/filename;p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_file() and digest(p)==sha:return p
    if local and local.is_file() and digest(local)==sha:return local
    part=p.with_suffix(p.suffix+'.partial')
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url,timeout=90) as res,part.open('wb') as f:shutil.copyfileobj(res,f,1<<20)
            if digest(part)!=sha:raise ValueError('SHA-256 mismatch for '+url)
            part.replace(p);return p
        except (ValueError,OSError):
            part.unlink(missing_ok=True)
            if attempt==2:raise
def engine(build):
    dst=build/'runtime-engine';dst.mkdir()
    src=build/'upstream';src.mkdir()
    with tarfile.open(get('source','whisper-source.tar.gz')) as t:t.extractall(src,filter='data')
    src=src/f'whisper.cpp-{REF}'
    if SYSTEM=='Windows':
        with zipfile.ZipFile(get('windows','whisper-windows-x64.zip',ROOT/'engine'/'release.zip')) as z:
            for item in z.infolist():
                p=Path(item.filename)
                if p.parent.name=='Release' and (p.suffix.lower()=='.dll' or p.name=='whisper-cli.exe'):
                    (dst/p.name).write_bytes(z.read(item))
        exe=dst/'whisper-cli.exe'
    else:
        native=build/'whisper-build'
        opts=['-DCMAKE_BUILD_TYPE=Release','-DBUILD_SHARED_LIBS=OFF','-DWHISPER_BUILD_TESTS=OFF','-DWHISPER_BUILD_SERVER=OFF',
              '-DGGML_NATIVE=OFF','-DGGML_METAL=OFF','-DGGML_OPENMP=OFF']
        if ARCH=='x64':opts += [f'-DGGML_{feature}=OFF' for feature in ('AVX','AVX2','AVX512','BMI2','FMA','F16C')]
        if SYSTEM=='Darwin':opts+=['-DCMAKE_OSX_DEPLOYMENT_TARGET=13.0']
        run('cmake','-S',src,'-B',native,*opts)
        run('cmake','--build',native,'--target','whisper-cli','--parallel','3')
        exe=dst/'whisper-cli'; shutil.copy2(native/'bin'/'whisper-cli',exe)
    if not exe.is_file():raise FileNotFoundError(exe)
    return dst,src
def licenses(build,src):
    d=build/'THIRD-PARTY';d.mkdir()
    shutil.copyfile(src/'LICENSE',d/'Whisper-cpp.txt')
    shutil.copyfile(get('model-license','OpenAI-Whisper.txt'),d/'OpenAI-Whisper.txt')
    pyi=importlib.metadata.distribution('pyinstaller')
    pylicense=[pyi.locate_file(p) for p in pyi.files if p.name in ('COPYING.txt','LICENSE.txt','COPYING') and 'dist-info' in str(p)]
    for i,file in enumerate(pylicense):shutil.copyfile(file,d/f'PyInstaller-{i+1}.txt')
    for p in (Path(sys.base_prefix)/'LICENSE.txt',Path(sys.base_prefix)/'LICENSE', Path(sys.base_prefix)/'lib'/f'python{sys.version_info.major}.{sys.version_info.minor}'/'LICENSE.txt'):
        if p.is_file():shutil.copyfile(p,d/'CPython.txt');break
    else:
        version=platform.python_version()
        with urllib.request.urlopen(f'https://raw.githubusercontent.com/python/cpython/v{version}/LICENSE',timeout=30) as res:
            (d/'CPython.txt').write_bytes(res.read())
    if SYSTEM=='Windows':
        # Upstream archive includes SDL2.dll; preserve its zlib notice.
        dest=d/'SDL2.txt'
        with urllib.request.urlopen('https://raw.githubusercontent.com/libsdl-org/SDL/release-2.32.10/LICENSE.txt',timeout=30) as res:
            dest.write_bytes(res.read())
    return d
def instructions(build):
    p=build/'START-HERE.txt'
    p.write_text("""MinuteTrace • local meeting notebook / caderno local de reuniões
Windows: extract the entire ZIP and open MinuteTrace.exe. No terminal is needed.
For command-line automation, use MinuteTrace-CLI.exe --headless. Keep its local URL private.
Windows: extraia todo o ZIP e abra MinuteTrace.exe. Não é necessário um terminal.
Para automação, use MinuteTrace-CLI.exe --headless no terminal. Não compartilhe a URL local.
macOS: extraia o ZIP e abra MinuteTrace.app. O pacote não tem notarização da Apple.
Linux: extraia com tar -xzf e execute ./MinuteTrace/MinuteTrace. X11/Wayland e navegador são necessários para o uso interativo.
O primeiro uso já inclui o motor e o modelo, sem download adicional.
Só importe áudio com autorização. Nenhum microfone, conta ou serviço remoto.
Para parar o processo com segurança, use Fechar aplicativo no caderno.
Em caso de alerta do sistema, não desative proteções; confira origem e o SHA-256 no GitHub.
Release and checks: https://github.com/forsakenhug/minutetrace/releases
""",encoding='utf8')
    return p
def mac_icon(path):
    # The Windows ICO contains our brand in PNG frames. Reuse the same artwork
    # in standard Apple ICNS chunks, without graphics dependencies.
    ico=(ROOT/'packaging'/'assets'/'MinuteTrace.ico').read_bytes()
    types={16:b'icp4',32:b'icp5',64:b'icp6',128:b'ic07',256:b'ic08'}
    count=struct.unpack_from('<H',ico,4)[0]; chunks=[]
    for (w,h,_,_,_,_,length,offset) in struct.iter_unpack('<BBBBHHII',ico[6:6+count*16]):
        if w!=h or (w or 256) not in types:continue
        data=ico[offset:offset+length]
        if not data.startswith(b'\x89PNG\r\n\x1a\n'):raise ValueError('Expected PNG icon frames')
        chunks.append(types[w or 256]+struct.pack('>I',len(data)+8)+data)
    if not chunks:raise ValueError('No ICNS icon frames available')
    frames=b''.join(chunks)
    path.write_bytes(b'icns'+struct.pack('>I',len(frames)+8)+frames)
    return path

def build():
    if SYSTEM not in ('Windows','Darwin','Linux') or not ARCH or (SYSTEM=='Windows' and ARCH!='x64'):
        raise SystemExit('Unsupported builder CPU/OS.')
    version=os.environ.get('PACKAGE_VERSION','preview')
    if not re.fullmatch(r'[a-zA-Z0-9_.-]{1,40}',version):raise ValueError('Invalid PACKAGE_VERSION')
    WORK.mkdir(parents=True,exist_ok=True);OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='native-',dir=WORK) as temp:
        scratch=Path(temp)
        distrib=scratch/'frozen'
        native,src=engine(scratch)
        model=get('model','ggml-base.bin',ROOT/'models'/'ggml-base.bin')
        mac=SYSTEM=='Darwin'
        executable=native/('whisper-cli.exe' if SYSTEM=='Windows' else 'whisper-cli')
        env={**os.environ,'PYINSTALLER_CONFIG_DIR':str(scratch/'pyi-cache')}
        pyi=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--distpath',distrib,'--workpath',scratch/'work']
        resources=[(str(ROOT/'web'),'web'),(str(model),'models'),(str(licenses(scratch,src)),'THIRD-PARTY')]
        native_entry=(str(executable),'engine/whisper/Release')
        if SYSTEM=='Windows':
            env['MINUTETRACE_WINDOWS_INPUTS']=json.dumps(
                {'engine':str(native),'model':str(model),'licenses':resources[2][0]})
            run(*pyi,ROOT/'packaging'/'windows.spec',env=env)
        elif mac:
            # Use the normal bootloader inside the .app to work both from Finder
            # and in runners without a GUI event loop; keep PyInstaller's native
            # signing and layout instead of modifying a built application bundle.
            mappings=[item for src,dst in resources for item in ('--add-data',src+':'+dst)]
            run(sys.executable,'-m','PyInstaller.utils.cliutils.makespec','--onedir','--console','--name','MinuteTrace',
                '--specpath',scratch,'--paths',ROOT,'--add-binary',':'.join(native_entry),*mappings,ROOT/'app.py',env=env)
            spec=scratch/'MinuteTrace.spec'
            icon=mac_icon(scratch/'MinuteTrace.icns')
            short=version.removeprefix('v') if re.fullmatch(r'v?\d+\.\d+\.\d+',version) else '0.0.0'
            with spec.open('a',encoding='utf8') as f:
                f.write(f"\nmac_bundle = BUNDLE(coll, name='MinuteTrace.app', icon={str(icon)!r}, version={short!r}, bundle_identifier='com.forsakenhug.minutetrace', info_plist={{'LSMinimumSystemVersion':'13.0'}})\n")
            run(*pyi,spec,env=env)
        else:
            mappings=[item for src,dst in resources for item in ('--add-data',src+':'+dst)]
            run(*pyi,'--onedir','--name','MinuteTrace','--specpath',scratch,'--paths',ROOT,
                '--add-binary',':'.join(native_entry),*mappings,ROOT/'app.py',env=env)
        start=instructions(scratch)
        stem=f'MinuteTrace-{version}-{ {"Windows":"windows","Darwin":"macos","Linux":"linux"}[SYSTEM]}-{ARCH}'
        if mac:
            app=distrib/'MinuteTrace.app'
            if not (app/'Contents'/'MacOS'/'MinuteTrace').is_file():raise FileNotFoundError(app)
            # ditto keeps the relative symlinks inside the signed .app and macOS metadata.
            path=OUT/(stem+'.zip');run('ditto','-c','-k','--sequesterRsrc','--keepParent',app,path)
        else:
            shutil.copy2(start,distrib/'MinuteTrace'/'START-HERE.txt')
            kind='zip' if SYSTEM=='Windows' else 'gztar'
            path=Path(shutil.make_archive(str(OUT/stem),kind,root_dir=distrib,base_dir='MinuteTrace'))
        (OUT/(path.name+'.sha256')).write_text(f'{digest(path)}  {path.name}\n',encoding='ascii')
        print('PACKAGE',path)
if __name__=='__main__':build()
