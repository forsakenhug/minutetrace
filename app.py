"""MinuteTrace entry point. Loopback only; bearer capability, same-origin modifications."""
import argparse, contextlib, hmac, json, os, re, secrets, socket, sys, tempfile, threading, uuid, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer
from urllib.parse import urlsplit,parse_qs
from languages import CODES, EXPORT
from core import APP,MAX_BYTES,Archive,Invalid,Missing,cut

FILES={'/logo.svg':('logo.svg','image/svg+xml'),'/i18n.js':('i18n.js','text/javascript; charset=utf-8'),'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
def local_lock(folder):
    folder.mkdir(parents=True,exist_ok=True);f=(folder/'.session.lock').open('a+b')
    if os.name=='nt':
        import msvcrt
        if not f.tell():f.write(b'0');f.flush()
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return f
class LoopbackServer(ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer.server_bind calls socket.getfqdn() even on 127.0.0.1.
        # A local-only app has no reason to wait on resolver/mDNS timeouts.
        if self.server_address[0]!='127.0.0.1':
            raise ValueError('MinuteTrace binds only to the IPv4 loopback address.')
        TCPServer.server_bind(self)
        self.server_name,self.server_port=self.server_address[:2]

class Handler(BaseHTTPRequestHandler):
    server_version='MinuteTrace';sys_version=''
    def setup(self):super().setup();self.connection.settimeout(20)
    def log_message(self,*args):pass
    def reply(self,code,body=b'',typ='application/json; charset=utf-8',filename=None):
        if not isinstance(body,bytes):body=json.dumps(body,ensure_ascii=False).encode('utf8')
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(body)))
        for k,v in {'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','X-Content-Type-Options':'nosniff','Permissions-Policy':'microphone=(), camera=(), geolocation=()','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; media-src blob:; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}.items():self.send_header(k,v)
        if filename:self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        self.end_headers()
        if body:self.wfile.write(body)
    def lengths(self,limit):
        s=self.headers.get('Content-Length',''); n=int(s) if s.isdecimal() and len(s)<13 else -1
        if n<0 or n>limit:raise Invalid('Tamanho do arquivo ou da mensagem fora do limite.')
        return n
    def payload(self):
        raw=self.rfile.read(self.lengths(65536));d=json.loads(raw)
        if not isinstance(d,dict):raise Invalid('Formato de dados inválido.')
        return d
    def start_asr(self,m):
        srv=self.server
        def worker():
            try:srv.arc.transcribe(m)
            finally:srv.busy.release()
        threading.Thread(target=worker,daemon=True).start()
    def route(self):
        srv=self.server;origin='http://'+srv.addr
        if self.headers.get('Host')!=srv.addr:return self.reply(403,{'error':'Origem inválida.'})
        url=urlsplit(self.path);path=url.path; q=parse_qs(url.query); method=self.command;arc=srv.arc
        if method=='GET' and path in FILES:
            name,mime=FILES[path];return self.reply(200,(APP/'web'/name).read_bytes(),mime)
        if not hmac.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+srv.token).encode()):return self.reply(403,{'error':'Sessão não autorizada. Reabra o aplicativo pelo atalho.'})
        if method not in ('GET',) and self.headers.get('Origin')!=origin:return self.reply(403,{'error':'Origem não permitida.'})
        if path=='/api/shutdown' and method=='POST':
            if not srv.busy.acquire(blocking=False):return self.reply(409,{'error':'Existe uma transcrição em andamento.'})
            self.reply(200,{'ok':True})
            threading.Thread(target=srv.shutdown,daemon=True).start()
            return
        if path=='/api/languages' and method=='GET':return self.reply(200,{'speech':CODES,'export':list(EXPORT)})
        if path=='/api/meetings' and method=='GET':return self.reply(200,arc.all())
        if path=='/api/meetings' and method=='POST':
            if self.headers.get('X-Authorized-Audio')!='yes':raise Invalid('Confirme a autorização antes de importar.')
            n=self.lengths(MAX_BYTES)
            if not n:raise Invalid('Arquivo vazio.')
            if not srv.busy.acquire(blocking=False):return self.reply(409,{'error':'Existe uma transcrição em andamento.'})
            try:
                with tempfile.NamedTemporaryFile(dir=arc.folder,prefix='entrada-',suffix='.part',delete=False) as f:
                    temp=Path(f.name)
                    try:
                        while n:
                            chunk=self.rfile.read(min(n,1<<20))
                            if not chunk:raise Invalid('Envio interrompido.')
                            f.write(chunk);n-=len(chunk)
                    except BaseException:f.close();temp.unlink(missing_ok=True);raise
                try:m=arc.create(temp,q.get('title',[''])[0],q.get('file',[''])[0],q.get('lang',['auto'])[0])
                finally:temp.unlink(missing_ok=True)
                self.start_asr(m)
            except BaseException:srv.busy.release();raise
            return self.reply(202,{'id':m})
        match=re.fullmatch(r'/api/meetings/([0-9a-f]{32})(?:/(export|retry|decisions|phrases/([1-9][0-9]{0,5})(/clip)?))?',path)
        if not match:return self.reply(404,{'error':'Não encontrado.'})
        m,action,index,clip=match.groups()
        if not action and method=='GET':return self.reply(200,arc.detail(m))
        if not action and method=='DELETE':arc.drop(m);return self.reply(200,{'ok':True})
        if action=='export' and method=='GET':
            locale=q.get('locale',['pt-BR'])[0]
            mode=q.get('format',['zip'])[0]
            audio=q.get('audio',['0'])[0]=='1'
            agenda=q.get('agenda',['0'])[0]=='1'
            if mode=='zip':
                return self.reply(200,arc.export(m,locale,audio,agenda),'application/zip','MinuteTrace-ata.zip')
            if mode in ('markdown','decisions') and not audio and not (mode=='decisions' and agenda):
                only=mode=='decisions'
                filename='MinuteTrace-decisoes.md' if only else 'MinuteTrace-ata.md'
                return self.reply(200,arc.export_markdown(m,locale,agenda=agenda,decisions_only=only),'text/markdown; charset=utf-8',filename)
            raise Invalid('Formato ou opções de exportação indisponíveis.')
        if action=='retry' and method=='POST':
            if not srv.busy.acquire(blocking=False):return self.reply(409,{'error':'Existe uma transcrição em andamento.'})
            try:arc.retry(m);self.start_asr(m)
            except BaseException:srv.busy.release();raise
            return self.reply(202,{'ok':True})
        if action=='decisions' and method=='POST':
            p=self.payload();arc.decide(m,int(p['seq']),p['text'],p['checked']);return self.reply(201,{'ok':True})
        if index:
            i=int(index)
            if clip and method=='GET':
                p=arc.phrase(m,i);return self.reply(200,cut(arc.path(m),p['a'],p['b']),'audio/wav')
            if not clip and method=='POST':p=self.payload();arc.edit(m,i,p['text']);return self.reply(200,{'ok':True})
        return self.reply(405,{'error':'Operação indisponível.'})
    def handle_route(self):
        try:self.route()
        except (BrokenPipeError,ConnectionResetError,socket.timeout):pass
        except Missing:self.reply(404,{'error':'Reunião ou trecho não encontrado.'})
        except (Invalid,KeyError,ValueError,TypeError) as ex:self.reply(400,{'error':str(ex) if isinstance(ex,Invalid) else 'Não foi possível ler a solicitação.'})
        except Exception:self.reply(500,{'error':'Falha local. Nenhum dado foi enviado.'})
    do_GET=do_POST=do_DELETE=handle_route

def default_data_dir():
    # An existing source checkout keeps its library where it was.
    if not getattr(sys,'frozen',False):return APP/'dados'
    home=Path.home()
    if sys.platform=='win32':return Path(os.environ.get('LOCALAPPDATA') or home/'AppData'/'Local')/'MinuteTrace'
    if sys.platform=='darwin':return home/'Library'/'Application Support'/'MinuteTrace'
    xdg=Path(os.environ.get('XDG_DATA_HOME') or home/'.local'/'share')
    return (xdg if xdg.is_absolute() else home/'.local'/'share')/'minutetrace'

def report_startup_problem(message):
    if sys.stderr:print(message,file=sys.stderr)
    if getattr(sys,'frozen',False) and sys.platform=='win32':
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,message,'MinuteTrace',0x30)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--headless',action='store_true');parser.add_argument('--data-dir',type=Path,default=default_data_dir());parser.add_argument('--ready-file',type=Path,help='Write the private loopback URL in headless mode for local automation.')
    args=parser.parse_args()
    if args.ready_file and not args.headless:parser.error('--ready-file requires --headless')
    try:lock=local_lock(args.data_dir)
    except OSError:
        report_startup_problem('MinuteTrace could not open the local library. If it is already running, return to its browser tab.')
        return 2
    with lock,LoopbackServer(('127.0.0.1',0),Handler) as srv:
        srv.arc=Archive(args.data_dir);srv.busy=threading.BoundedSemaphore(1);srv.token=secrets.token_urlsafe(32)
        srv.addr='127.0.0.1:'+str(srv.server_port);url='http://'+srv.addr+'/#'+srv.token
        if args.ready_file:
            with os.fdopen(os.open(args.ready_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w',encoding='utf8') as ready:ready.write(url+'\n')
        if sys.stdout:print(url,flush=True)
        if not args.headless:webbrowser.open(url,new=1)
        try:srv.serve_forever()
        except KeyboardInterrupt:pass
    return 0
if __name__=='__main__':sys.exit(main())
