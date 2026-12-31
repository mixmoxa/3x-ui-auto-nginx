"""Offline loopback integration with authenticated official binaries, never host services."""
import base64
import copy
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import gzip
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import signal
import socket
import socketserver
import ssl
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import uuid
from urllib.parse import parse_qs, parse_qsl, quote, urlencode, urljoin, urlsplit

from artifact_cache import fetch_archive, prepare
from fresh.diagnostics import wait_awg_client
from test_personal_xhttp import ACME, ROOT, FIXTURE, cover_rate_snippets, render, seed, SHARED, MAIN, function as installer_function
from release_contract import selection, verify, validate_layout

MIHOMO_VERSION = 'v1.19.32'
MIHOMO_SHA256 = 'ba3ce607747a07f948fc35780e108a4a7c7f552a38b9bd4d115f313ebcb89c20'


def port(allocated, udp=False):
    for _ in range(100):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM if udp else socket.SOCK_STREAM) as sock:
            sock.bind(('127.0.0.1', 0))
            number = sock.getsockname()[1]
        if number not in allocated:
            allocated.add(number)
            return number
    raise RuntimeError('Could not allocate a distinct fixture port')


def download(url, target):
    subprocess.run(['curl','-fLsS','--retry','3','--connect-timeout','15','--max-time','180',
                    url,'-o',str(target)], check=True, timeout=600)


def prepare_panel(archive, sidecar, release):
    version, digest = release['version'], release['sha256']
    offline = (Path(os.environ['UPSTREAM_CANDIDATE']).parent if release['candidate']
               else os.environ.get('INTEGRATION_ARTIFACTS'))
    if offline:
        for target in (archive, sidecar):
            shutil.copyfile(Path(offline)/target.name, target)
        verify(archive, sidecar, digest)
    else:
        url = f'https://github.com/MHSanaei/3x-ui/releases/download/{version}/x-ui-linux-amd64.tar.gz'
        prepare(digest, download, lambda archive, sidecar: verify(archive, sidecar, digest),
                (archive, url), (sidecar, url+'.sha256'))


def stop(process):
    if getattr(process, '_integration_stopped', False):
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    # Also reap any descendant left after the parent exited.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    process.wait(timeout=5)
    process._integration_stopped = True


class RealIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.geteuid() == 0:
            raise RuntimeError('Real integration requires non-root')
        cls.temp = tempfile.TemporaryDirectory(prefix='real-tools-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.tools = Path(cls.temp.name)
        cls.release = selection()
        version, digest = cls.release['version'], cls.release['sha256']
        archive, sidecar, mihomo = [cls.tools/n for n in ('x-ui.tar.gz','x-ui.sha256','mihomo.gz')]
        prepare_panel(archive, sidecar, cls.release)
        fetch_archive(mihomo, f'https://github.com/MetaCubeX/mihomo/releases/download/{MIHOMO_VERSION}/mihomo-linux-amd64-compatible-{MIHOMO_VERSION}.gz',
                      MIHOMO_SHA256, download, os.environ.get('INTEGRATION_ARTIFACTS'))
        validate_layout(archive, 'amd64')
        print('Production archive layout: PASS', flush=True)
        if os.uname().machine != 'x86_64':
            raise RuntimeError('Pinned integration artifacts require linux amd64')
        # Extract only the verified executable pair; runtime state is always private.
        with tarfile.open(archive) as bundle:
            for member in ('x-ui/x-ui','x-ui/bin/xray-linux-amd64'):
                entry = bundle.getmember(member)
                if not entry.isfile():
                    raise ValueError('Expected regular release binary')
                target = cls.tools/Path(member).name
                target.write_bytes(bundle.extractfile(entry).read()); target.chmod(0o755)
        cls.xui, cls.xray = cls.tools/'x-ui', cls.tools/'xray-linux-amd64'
        cls.mihomo = cls.tools/'mihomo'
        cls.mihomo.write_bytes(gzip.decompress(mihomo.read_bytes())); cls.mihomo.chmod(0o755)
        cls.nginx = os.environ.get('NGINX_BIN') or shutil.which('nginx')
        if not cls.nginx:
            raise RuntimeError('Real nginx is required')
        xray_version = subprocess.check_output([cls.xray,'version'], text=True,timeout=20)
        if cls.release['xray'] and not xray_version.startswith('Xray '+cls.release['xray']+' '):
            raise ValueError('Unexpected bundled Xray version')
        xui_version = subprocess.check_output([cls.xui,'-v'], text=True,timeout=20).strip()
        if xui_version != version[1:]:
            raise ValueError('Archive binary version does not match selected 3x-ui release: '+xui_version)
        versions = {'3x-ui':xui_version, 'bundled_xray':xray_version.splitlines()[0]}
        print('\n3x-ui '+('CANARY candidate' if cls.release['candidate'] else 'verified baseline')+':',version,
              '\nArchive SHA-256:',digest, '\n'+xray_version.splitlines()[0])
        print(subprocess.check_output([cls.mihomo,'-v'],text=True,timeout=20).strip())
        print(subprocess.run([cls.nginx,'-v'],capture_output=True,text=True,check=True,timeout=20).stderr.strip(),flush=True)
        cls.passed = []
        # Publish readiness only after every required artifact/tool is prepared.
        if os.environ.get('UPSTREAM_REPORT'):
            Path(os.environ['UPSTREAM_REPORT']).write_text(json.dumps({**versions,'preparation_complete':True})+'\n')

    @classmethod
    def tearDownClass(cls):
        print('\nREAL XRAY INTEGRATION\n'+'\n'.join(f'{name:24} PASS' for name in cls.passed),flush=True)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='real-core-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.uds = self.root/'xhttp.sock'
        self.marker = 'FREE-INTEGRATION-'+os.urandom(12).hex()
        marker = self.marker.encode()
        self.origin_requests = []
        self.origin_responses = {}
        requests = self.origin_requests
        responses = self.origin_responses
        class Origin(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                self.send_response(200); self.send_header('Content-Length',str(len(marker)))
                self.end_headers(); self.wfile.write(marker)
            def log_message(self,*args): pass
        class FragmentedOrigin(socketserver.BaseRequestHandler):
            def handle(handler):
                handler.request.settimeout(15)
                request = b''
                while b'\r\n\r\n' not in request:
                    chunk = handler.request.recv(4096)
                    if not chunk: return
                    request += chunk
                    if len(request) > 65536: raise ValueError('Oversized origin request')
                nonce = request.split(b' ',2)[1].decode('ascii')
                requests.append(nonce)
                headers = (f'HTTP/1.1 200 OK\r\nX-Forensic-Nonce: {nonce}\r\n'
                           f'Content-Length: {len(marker)}\r\nConnection: close\r\n\r\n').encode()
                responses[nonce] = headers + marker
                # Deliberately separate header fragments and body. No delay or retry.
                for chunk in (headers[:5], headers[5:23], headers[23:], marker):
                    handler.request.sendall(chunk)
        origin_type = socketserver.ThreadingTCPServer if ('grpc_fragmented' in self._testMethodName or 'mihomo' in self._testMethodName) else ThreadingHTTPServer
        self.origin = origin_type(('127.0.0.1',0),FragmentedOrigin if origin_type is socketserver.ThreadingTCPServer else Origin)
        if origin_type is socketserver.ThreadingTCPServer:
            self.origin.server_port = self.origin.server_address[1]
        self.addCleanup(self.origin.server_close)
        self.allocated_ports = {self.origin.server_port}
        self.public = port(self.allocated_ports)
        self.hysteria_port = port(self.allocated_ports, udp=True)
        self.backends = {k:port(self.allocated_ports) for k in ('reality','ws','trojan-grpc','tls','cover','panel','sub','api')}
        threading.Thread(target=self.origin.serve_forever,daemon=True).start()
        self.addCleanup(self.origin.shutdown)
        self.cert,self.key = self.root/'cert.pem',self.root/'key.pem'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                        '-subj','/CN=deploy.example','-addext','subjectAltName=DNS:deploy.example,DNS:cover.example',
                        '-keyout',str(self.key),'-out',str(self.cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
        pair = subprocess.check_output([self.xray,'x25519'], text=True,timeout=10)
        self.private = re.search(r'^PrivateKey: (.+)$',pair,re.M)[1]
        self.public_key = re.search(r'^Password \(PublicKey\): (.+)$',pair,re.M)[1]
        self.uuid = subprocess.check_output([self.xray,'uuid'],text=True,timeout=10).strip()
        self.auth = os.urandom(16).hex()
        self.rows,self.hosts = seed(private_key=self.private,public_key=self.public_key)
        # Existing render helper uses a..h placeholders; production uses openssl rand -hex 8.
        self.short_ids = [os.urandom(8).hex() for _ in range(8)]
        reality = json.loads(self.rows['reality']['stream_settings'])
        self.assertEqual(reality['realitySettings']['shortIds'], list('abcdefgh'))
        reality['realitySettings']['shortIds'] = self.short_ids
        self.rows['reality']['stream_settings'] = json.dumps(reality)
        self.build_subscriptions()

    def launch(self, argv, label, env=None):
        log = open(self.root/(label+'.log'),'wb')
        self.addCleanup(log.close)
        process = subprocess.Popen(list(map(str,argv)),cwd=self.root,env=env,stdout=log,stderr=log,start_new_session=True)
        self.addCleanup(stop,process)
        return process

    def ready(self, process, address=None, path=None, udp_port=None, udp_address="127.0.0.1"):
        deadline = time.monotonic()+15
        description = f'pid={process.pid}, TCP={address}, UDS={path}, UDP={udp_port}'
        udp_state = ''
        while time.monotonic()<deadline:
            self.assertIsNone(process.poll(), 'component exited before readiness: '+description)
            if path and path.is_socket(): return
            if udp_port:
                result = subprocess.run(['ss','-H','-lunp','sport = :'+str(udp_port)],
                                        capture_output=True,text=True,check=True,timeout=2)
                udp_state = result.stdout
                # Linux socket table plus owning PID proves a bound listener, not UDP connect().
                if any(len(fields := line.split()) >= 5 and fields[3] == f'{udp_address}:{udp_port}'
                       and f'pid={process.pid},' in line for line in udp_state.splitlines()):
                    return
            if address:
                try:
                    with socket.create_connection(address,timeout=0.2): return
                except OSError: pass
            time.sleep(0.05)
        self.fail('component readiness deadline expired: '+description+'; ss: '+udp_state)

    def validate(self, config, name):
        path = self.root/(name+'.json'); path.write_text(json.dumps(config))
        result = subprocess.run([self.xray,'run','-test','-c',path],capture_output=True,text=True,timeout=20)
        # Do not dump configs/private credentials into CI logs.
        self.assertEqual(result.returncode,0, name+' rejected: '+(result.stdout+result.stderr)[-2000:])
        return path

    def release_subscription_socket(self):
        """Release only an inactive UDS left by the stopped private x-ui fixture."""
        self.assertEqual(self.root,Path(self.temp.name))
        self.assertEqual(self.uds,self.root/'xhttp.sock')
        try:
            mode = self.uds.lstat().st_mode
        except FileNotFoundError:
            return
        self.assertTrue(stat.S_ISSOCK(mode),'Expected a private subscription UDS, not a file/symlink')
        table = subprocess.check_output(['ss','-H','-xlpn'],text=True,timeout=2)
        self.assertFalse(any(str(self.uds) in line.split() for line in table.splitlines()),
                         'Cannot remove active subscription UDS: '+str(self.uds))
        self.uds.unlink()

    def build_subscriptions(self):
        """Real bundled x-ui, native private state overrides, actual installer SQL."""
        dbdir,bindir,logs = [self.root/n for n in ('db','bin','logs')]
        for directory in (dbdir,bindir,logs): directory.mkdir()
        shutil.copyfile(self.xray,bindir/self.xray.name); (bindir/self.xray.name).chmod(0o755)
        env = {**os.environ,'XUI_DB_FOLDER':str(dbdir),'XUI_BIN_FOLDER':str(bindir),'XUI_LOG_FOLDER':str(logs)}
        initial = installer_function('_panel_initial_config').replace('/usr/local/x-ui/x-ui', shlex.quote(str(self.xui)))
        env.update(XUIDB=str(dbdir/'x-ui.db'), config_username='integration',
                   config_password=self.auth, panel_port=str(self.backends['panel']), panel_path='panel')
        subprocess.run(['bash','-u','-c', 'msg_err() { echo "$*" >&2; }\n'+initial+'\n_panel_initial_config'],
                       env=env, check=True, stdout=subprocess.DEVNULL, timeout=30)
        with sqlite3.connect(dbdir/'x-ui.db') as db:
            # Native CLI exit 0 alone does not prove setting persistence. Validate
            # the exact bootstrap contract before any test-runtime substitutions.
            self.assertEqual(db.execute('PRAGMA quick_check').fetchone(), ('ok',))
            values = dict(db.execute("SELECT key,value FROM settings WHERE key IN ('webPort','webBasePath','webListen')"))
            self.assertEqual(values, {'webPort':str(self.backends['panel']), 'webBasePath':'/panel/', 'webListen':'127.0.0.1'})
            user = db.execute('SELECT username,password FROM users ORDER BY id LIMIT 1').fetchone()
            self.assertEqual(user[0], 'integration')
            self.assertNotEqual(user[1], self.auth)
            self.assertTrue(user[1].startswith(('$2a$','$2b$','$2y$')), 'Expected persisted bcrypt credentials')
            bootstrap_user = db.execute('SELECT * FROM users ORDER BY id LIMIT 1').fetchone()
            from test_personal_xhttp import core_params
            from test_integrated_features import helper
            db.executescript(render('sqlite3 $XUIDB'))
            params = core_params(dict(private_key=self.private, public_key=self.public_key))
            params['short_ids'] = self.short_ids
            helper('inbounds').insert_initial_inbounds(db, params)
            db.execute('INSERT INTO clients(email,sub_id,uuid,password,auth,flow,enable) VALUES(?,?,?,?,?,?,1)',
                       ('integration','fixture',self.uuid,self.auth,self.auth,'xtls-rprx-vision'))
            cid = db.execute('SELECT id FROM clients WHERE email=?',('integration',)).fetchone()[0]
            for row in db.execute('SELECT id,remark,listen,port,stream_settings FROM inbounds').fetchall():
                iid,remark,listen,number,stream_json = row
                name = remark.split()[-1]
                stream = json.loads(stream_json)
                self.assertEqual(json.loads(self.rows[name]['settings'])['clients'],[])
                db.execute('INSERT INTO client_inbounds(client_id,inbound_id,flow_override) VALUES(?,?,?)',
                           (cid,iid,'xtls-rprx-vision' if name=='reality' else ''))
                if name=='xhttp':
                    self.assertEqual(listen,'/dev/shm/uds2023.sock,0666')
                    listen = str(self.uds)+',0666'
                elif name=='hysteria2':
                    self.assertEqual((listen,number),('',443))
                    listen='127.0.0.1'; number=self.hysteria_port
                    self.assertEqual(stream['tlsSettings']['serverName'],'cover.example')
                    self.assertEqual(stream['tlsSettings']['alpn'],['h3'])
                    self.assertEqual(stream['tlsSettings']['certificates'][0]['certificateFile'], '/etc/letsencrypt/live/cover.example/fullchain.pem')
                    self.assertEqual(stream['tlsSettings']['certificates'][0]['keyFile'], '/etc/letsencrypt/live/cover.example/privkey.pem')
                    stream['tlsSettings']['certificates'][0].update(certificateFile=str(self.cert),keyFile=str(self.key))
                    stream['hysteriaSettings']['masquerade']['url']='unix:'+str(self.root/'hysteria-cover.sock')
                else:
                    self.assertEqual(listen,'127.0.0.1'); number=self.backends[name]
                if name=='reality':
                    self.assertEqual(stream['realitySettings']['target'],'127.0.0.1:9443')
                    stream['realitySettings']['target']=f"127.0.0.1:{self.backends['cover']}"
                db.execute('UPDATE inbounds SET listen=?,port=?,stream_settings=?,enable=1 WHERE id=?',
                           (listen,number,json.dumps(stream),iid))
            updates = {'webListen':'127.0.0.1','subListen':'127.0.0.1','subPort':str(self.backends['sub']),
                       'webCertFile':'','webKeyFile':'',
                       'subCertFile':'','subKeyFile':'',
                       'xrayTemplateConfig':json.dumps({'log':{'loglevel':'warning'},'inbounds':[],
                            'outbounds':[{'protocol':'freedom','tag':'direct','settings':{'finalRules':[
                                # Xray defaults block private targets. Only this test origin is allowed.
                                {'action':'allow','ip':['127.0.0.1'],'port':str(self.origin.server_port)}]}}],'routing':{'rules':[]}})}
            for key,value in updates.items():
                db.execute('DELETE FROM settings WHERE key=?',(key,))
                db.execute('INSERT INTO settings(key,value) VALUES(?,?)',(key,value))
        # Execute the installer's real post-SQL CLI tail: no second credential
        # update is needed, and the official cert command must set both pairs.
        from test_installer_compatibility import complete_function
        finalize = complete_function('configure_xui_db').split('    # v3.9.0 updateCert',1)[1].split('\n',1)[1]
        finalize = finalize.replace('/usr/local/x-ui/x-ui',shlex.quote(str(self.xui)))
        finalize = finalize.replace('"/root/cert/${domain}/fullchain.pem"',shlex.quote(str(self.cert)))
        finalize = finalize.replace('"/root/cert/${domain}/privkey.pem"',shlex.quote(str(self.key)))
        result = subprocess.run(['bash','-u','-c','finalize() {\n'+finalize+'\nfinalize'],
            env=env,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,'Official post-SQL panel configuration failed')
        self.assertTrue(self.auth.encode() not in result.stdout+result.stderr,'Credential appeared in CLI output')
        with sqlite3.connect(dbdir/'x-ui.db') as db:
            self.assertTrue(bootstrap_user==db.execute('SELECT * FROM users ORDER BY id LIMIT 1').fetchone(),
                            'Post-SQL configuration unnecessarily rewrote credentials/login_epoch')
            values=dict(db.execute("SELECT key,value FROM settings"))
            for key,value in {'webPort':str(self.backends['panel']),'webBasePath':'/panel/',
                'webListen':'127.0.0.1','subListen':'127.0.0.1','webCertFile':str(self.cert),
                'webKeyFile':str(self.key),'subCertFile':str(self.cert),'subKeyFile':str(self.key)}.items():
                self.assertEqual(values[key],value)
        process = self.launch([self.xui],'subscription-server',env=env)
        self.ready(process,('127.0.0.1',self.backends['sub']))
        def get(path):
            return subprocess.check_output(['curl','-fsS','--noproxy','*','--cacert',str(self.cert),
                       '--resolve',f"deploy.example:{self.backends['sub']}:127.0.0.1",'--max-time','15',
                       f"https://deploy.example:{self.backends['sub']}/{path}/fixture"],timeout=20)
        self.raw = get('subscription')
        self.json_subscription = json.loads(get('jsonsub'))
        self.provider = subprocess.check_output([
            'curl','-fsS','--noproxy','*','--cacert',str(self.cert),'--resolve',
            f"deploy.example:{self.backends['sub']}:127.0.0.1",'--max-time','15',
            f"https://deploy.example:{self.backends['sub']}/subscription/fixture?provider=1"],timeout=20)
        stop(process)
        self.release_subscription_socket()
        # The subscription process group is stopped; use its authoritative generated config.
        self.server = json.loads((bindir/'config.json').read_text())
        self.server.setdefault('log', {})['loglevel']='debug'
        self.validate(self.server,'server')
        self.client_configs = self.json_subscription if isinstance(self.json_subscription,list) else [self.json_subscription]
        self.assertEqual(len(self.client_configs),5, 'all managed profiles must be public')
        self.clients = {}
        for config in self.client_configs:
            outbound = next(o for o in config['outbounds'] if o['protocol'] in ('vless','trojan','hysteria'))
            stream = outbound['streamSettings']; network=stream['network']
            name = 'reality' if stream['security']=='reality' else {'ws':'ws','xhttp':'xhttp','grpc':'trojan-grpc','hysteria':'hysteria2'}[network]
            self.validate(config, name+'-public-subscription')
            self.clients[name] = config
        self.assertEqual(set(self.clients),set(self.rows))
        if 'Config validation' not in self.passed:
            self.passed.append('Config validation')

    def nginx_config(self, ws_grpc='y'):
        zones = cover_rate_snippets(self.root)
        http_site = getattr(self, 'http_site', '')
        shared = render(SHARED, sub_port=str(self.backends['sub']), ws_port=str(self.backends['ws']),
                        trojan_port=str(self.backends['trojan-grpc']), INSTALL_WS_GRPC=ws_grpc)
        # Match backend relationship while keeping the seeded public paths unchanged.
        shared = shared.replace(f"/{self.backends['ws']}/websocket",'/10003/websocket').replace(
            f"/{self.backends['trojan-grpc']}/trojan",'/10004/trojan').replace('/dev/shm/uds2023.sock',str(self.uds))
        (self.root/'shared.conf').write_text(shared)
        main = render(MAIN,panel_port=str(self.backends['panel']),sub_port=str(self.backends['sub']),
                      mtr_backend_port=str(self.backends['api']))
        main = main.replace('127.0.0.1:7443',f"127.0.0.1:{self.backends['tls']}")
        main = main.replace('/etc/nginx/snippets/includes.conf',str(self.root/'shared.conf'))
        main = re.sub(r'include /etc/nginx/snippets/x-ui-auto-optional/\*\.conf;', getattr(self,'optional_snippets',''), main)
        main = re.sub(r'/etc/letsencrypt/live/[^/]+/fullchain.pem',str(self.cert),main)
        main = re.sub(r'/etc/letsencrypt/live/[^/]+/privkey.pem',str(self.key),main)
        main = main.replace('/var/www',str(self.root/'www'))
        stream = render('cat > /etc/nginx/stream-enabled/stream.conf')
        for directory in ('stream-sni.d','stream-upstreams.d'):
            (self.root/directory).mkdir(exist_ok=True)
            stream = stream.replace('/etc/nginx/'+directory+'/',str(self.root/directory)+'/')
        stream = stream.replace('127.0.0.1:9443',f"127.0.0.1:{self.backends['cover']}")
        stream = stream.replace('127.0.0.1:8443',f"127.0.0.1:{self.backends['reality']}").replace(
            '127.0.0.1:7443',f"127.0.0.1:{self.backends['tls']}")
        stream = stream.replace('listen     443;',f'listen 127.0.0.1:{self.public};').replace('listen     [::]:443;','')
        if hasattr(self, 'vision_artifacts'):
            stream_file, _, enabled = self.vision_artifacts
            stream_file.write_text(stream)
            stream = f'include {stream_file};'
            self.vision_site = f'include {enabled.parent}/*.conf;'
        elif hasattr(self, 'vision_module'):
            stream = self.vision_module.stream_config(stream, 'vision.example', self.vision_port)
        hy_cover=render('cat > /etc/nginx/sites-available/hysteria-cover.conf')
        hy_cover=hy_cover.replace('/run/3x-ui-hysteria-cover.sock',str(self.root/'hysteria-cover.sock')).replace('/var/www',str(self.root/'www'))
        temp = '\n'.join(f'{kind}_temp_path {self.root}/{kind};' for kind in ('client_body','proxy','fastcgi','uwsgi','scgi'))
        maps = render('cat > /etc/nginx/sites-available/00-maps.conf')
        cover = render('cat > "/etc/nginx/sites-available/${reality_domain}"',
                       getattr(self,'reality_source',None) or (ROOT/'x-ui-latest.sh').read_text())
        cover = cover.replace('127.0.0.1:9443',f"127.0.0.1:{self.backends['cover']}")
        cover = re.sub(r'/etc/letsencrypt/live/[^/]+/fullchain.pem',str(self.cert),cover)
        cover = re.sub(r'/etc/letsencrypt/live/[^/]+/privkey.pem',str(self.key),cover)
        cover = cover.replace('/etc/nginx/snippets/includes.conf',str(self.root/'shared.conf'))
        cover = cover.replace('/var/www',str(self.root/'www'))
        (self.root/'www/html').mkdir(parents=True,exist_ok=True)

        for name in ('index.html','cover-panel/index.html','cover-reality/index.html'):
            path=self.root/'www/html'/name;path.parent.mkdir(parents=True,exist_ok=True)
            if not path.exists():path.write_text('cover')
        cover = cover.replace('    server_tokens off;',f'    access_log {self.root}/reality-access.log reality_probe;\n    server_tokens off;')
        config = f'''load_module /usr/lib/nginx/modules/ngx_stream_module.so;
worker_processes 1; daemon off; pid {self.root}/nginx.pid; error_log {self.root}/nginx-error.log;
events {{ worker_connections 256; }}
stream {{ {stream} }}
http {{ include /etc/nginx/mime.types; log_format reality_probe '$remote_addr|$proxy_protocol_addr'; access_log {getattr(self, 'http_access_log', 'off')}; {temp} {zones if not http_site else ''} {maps} {main} {cover} {hy_cover} {getattr(self, 'vision_site', '')} {http_site} }}
'''
        path = self.root/'nginx.conf';path.write_text(config)
        result = subprocess.run([self.nginx,'-t','-p',str(self.root)+'/', '-c',path],text=True,capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stderr)
        process = self.launch([self.nginx,'-p',str(self.root)+'/', '-c',path],'nginx')
        self.ready(process,('127.0.0.1',self.public))
        return process

    def configure_http_site(self, vision):
        listener = port(self.allocated_ports)
        self.http_site = (render(ACME, ipv6_listen='') + vision.acme_config('vision.example', ipv6=False)).replace(
            'listen 80;', f'listen 127.0.0.1:{listener};').replace('/var/www', str(self.root/'www'))
        return listener

    @contextmanager
    def cover_connection(self, domain, *, source='127.0.0.1', http_port=None, ca=None):
        # Bind a real source address so native PROXY forwarding is part of the test.
        context = ssl.create_default_context(cafile=str(ca or self.cert)) if http_port is None else None
        if context:
            context.set_alpn_protocols(['http/1.1'])

        class Connection(http.client.HTTPConnection):
            def connect(self):
                super().connect()
                if context:
                    self.sock = context.wrap_socket(self.sock, server_hostname=domain)

        connection = Connection('127.0.0.1', http_port or self.public, timeout=5, source_address=(source, 0))
        try:
            connection.connect()

            def request(path='/missing-cover-resource', method='GET'):
                connection.request(method, path, headers={'Host': domain})
                response = connection.getresponse()
                return response.status, dict(response.getheaders()), response.read()

            yield request
        finally:
            connection.close()

    @contextmanager
    def saturated_cover(self, domain='deploy.example', ca=None):
        stopped, rejected = threading.Event(), threading.Event()

        def traffic():
            with self.cover_connection(domain, ca=ca) as request:
                while not stopped.is_set():
                    if request()[0] == 429:
                        rejected.set()
                        stopped.wait(.005)

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(traffic)
            try:
                self.assertTrue(rejected.wait(5), 'Cover traffic did not exhaust the IP burst')
                yield
            finally:
                stopped.set()
                future.result(timeout=6)

    def client(self, name, negative=False, server_log="xray-server.log", expect_success=True):
        config = copy.deepcopy(self.clients[name])
        outbound = next(o for o in config['outbounds'] if o['protocol'] in ('vless','trojan','hysteria'))
        settings,stream = outbound['settings'],outbound['streamSettings']
        dest = settings['servers'][0] if 'servers' in settings else settings
        public_domain='cover.example' if name=='hysteria2' else 'deploy.example'
        self.assertEqual((dest['address'],dest['port']),(public_domain,443))
        dest.update(address='127.0.0.1',port=self.hysteria_port if name=='hysteria2' else self.public)
        if stream['security']=='tls':
            self.assertEqual(stream['tlsSettings'].get('serverName') or public_domain,public_domain)
            stream['tlsSettings']['serverName']=public_domain
            stream['tlsSettings']['allowInsecure']=False
            stream['tlsSettings']['certificates']=[{'certificateFile':str(self.cert),'usage':'verify'}]
        if negative:
            if name=='reality': stream['realitySettings']['shortId']='ffffffffffffffff'
            elif name=='xhttp': stream['xhttpSettings']['path']='/wrong-path'
            elif name=='ws': stream['wsSettings']['path']='/wrong-path'
            elif name=='trojan-grpc': stream['grpcSettings']['serviceName']='/wrong-service'
            else: stream['hysteriaSettings']['auth']='wrong-auth'
        socks=port(self.allocated_ports)
        config.setdefault('log', {})['loglevel']='debug'
        config['inbounds']=[{'listen':'127.0.0.1','port':socks,'protocol':'socks','settings':{'auth':'noauth'}}]
        config['outbounds']=[outbound]
        config.pop('routing',None);config.pop('dns',None)
        path=self.validate(config, name+('-negative' if negative else '-positive'))
        process=self.launch([self.xray,'run','-c',path],name+('-bad-client' if negative else '-client'))
        self.ready(process,('127.0.0.1',socks))
        before=len(self.origin_requests)
        result=subprocess.run(['curl','-fsS','--trace-ascii',str(self.root/(name+'-curl.trace')),'--noproxy','','--socks5-hostname',f'127.0.0.1:{socks}',
                '--connect-timeout','5','--max-time','12',f'http://127.0.0.1:{self.origin.server_port}/{name}'],
                capture_output=True,text=True,timeout=18)
        stop(process)
        if negative or not expect_success:
            self.assertNotEqual(result.returncode,0,'bad transport credentials/path unexpectedly worked')
            self.assertNotIn(self.marker,result.stdout)
            self.assertEqual(len(self.origin_requests),before,'negative transport reached origin')
        else:
            self.assertEqual(result.returncode,0,(self.root/(name+'-curl.trace')).read_text()[-1000:]+result.stderr+'; '+(self.root/(name+'-client.log')).read_text()[-1500:]+'; server '+(self.root/server_log).read_text()[-2500:])
            self.assertEqual(result.stdout,self.marker)
            self.assertEqual(len(self.origin_requests),before+1)

    def transport(self,name):
        self.nginx_config()
        process=self.launch([self.xray,'run','-c',self.root/'server.json'],'xray-server')
        if name == 'xhttp':
            self.ready(process,path=self.uds)
            self.assertTrue(self.uds.is_socket(),'UDS must be created by the real Xray process')
        elif name == 'hysteria2':
            self.ready(process,udp_port=self.hysteria_port)
        else:
            self.ready(process,('127.0.0.1',self.backends[name]))
        self.client(name)
        self.client(name,negative=True)
        self.passed.append(name+' positive/negative')

    def test_personalized_cover_sites_native_sni_and_static_http(self):
        from test_cover_sites import helper
        from test_integrated_features import helper as feature
        cover=helper();generator=cover.module('generate');checker=cover.module('check')
        for role,code in (('panel','A1'),('reality','B1'),('vision','B2')):
            destination=self.root/'www/html'/('cover-'+role)
            generator.generate(code,destination,[0,0,0,0])
            self.assertEqual(checker.check_site(destination)[0],[])
        subprocess.run(['openssl','req','-x509','-nodes','-newkey','rsa:2048','-days','2',
            '-subj','/CN=deploy.example','-addext','subjectAltName=DNS:deploy.example,DNS:cover.example,DNS:vision.example',
            '-keyout',str(self.key),'-out',str(self.cert)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=20)
        self.vision_module=feature('vision');self.vision_port=port(self.allocated_ports);fallback=port(self.allocated_ports)
        self.vision_site=self.vision_module.fallback_config(
            'vision.example',fallback,'/var/www/html/cover-vision',rate_limit=True).replace('/var/www/html',str(self.root/'www/html'))
        http_port=self.configure_http_site(self.vision_module)
        config=copy.deepcopy(self.server)
        config['inbounds'].append(self.vision_module.inbound('vision.example',self.vision_port,fallback,str(self.cert),str(self.key)))
        self.nginx_config()
        server=self.launch([self.xray,'run','-c',self.validate(config,'cover-server')],'cover-server')
        self.ready(server,('127.0.0.1',self.backends['reality']))
        panel=self.launch([self.xui],'cover-panel',{**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),
            'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')})
        self.ready(panel,('127.0.0.1',self.backends['panel']))
        def request(domain,path,head=False,headers=()):
            args=['curl','-q','-sS','--noproxy','*','--cacert',str(self.cert),'--resolve',
                f'{domain}:{self.public}:127.0.0.1','--max-time','10','-w','\\n%{http_code}|%{content_type}',
                *[part for header in headers for part in ('-H',header)],
                f'https://{domain}:{self.public}'+path]
            if head:args.insert(1,'-I')
            result=subprocess.check_output(args,timeout=15);body,_,meta=result.rpartition(b'\n')
            code,mime=meta.decode().split('|');return int(code),mime,body
        for role,domain in (('panel','deploy.example'),('reality','cover.example'),('vision','vision.example')):
            site=self.root/'www/html'/('cover-'+role)
            for page in site.rglob('*.html'):
                route='/'+str(page.relative_to(site))
                if route.endswith('index.html'):route=route[:-10]
                code,mime,body=request(domain,route)
                self.assertEqual(code,200);self.assertIn('text/html',mime);self.assertEqual(body,page.read_bytes())
            if role in ('reality','vision'):
                with self.subTest(redirect_role=role):
                    directory=next(p.parent for p in sorted(site.rglob('index.html')) if p.parent!=site)
                    path='/'+str(directory.relative_to(site))
                    headers_file=self.root/('redirect-'+role)
                    code=subprocess.check_output(['curl','-q','-sS','--noproxy','*','--cacert',str(self.cert),
                        '--resolve',f'{domain}:{self.public}:127.0.0.1','--max-time','10',
                        '-D',str(headers_file),'-o','/dev/null','-w','%{http_code}',
                        f'https://{domain}:{self.public}'+path],timeout=15)
                    self.assertEqual(code,b'301')
                    locations=re.findall(r'(?im)^location: ([^\r\n]+)',headers_file.read_text())
                    self.assertEqual(locations,[path+'/'])
                    followed,_,body=request(domain,locations[0])
                    self.assertEqual(followed,200);self.assertEqual(body,(directory/'index.html').read_bytes())
            code,_,headers=request(domain,'/',True)
            self.assertEqual(code,200);self.assertNotIn(b'<!doctype',headers.lower())
            modified=re.search(rb'(?im)^last-modified: ([^\r\n]+)',headers)
            self.assertIsNotNone(modified)
            self.assertNotIn(b'cache-control: no-store',headers.lower())
            code,_,body=request(domain,'/',headers=['If-Modified-Since: '+modified[1].decode()])
            self.assertEqual((code,body),(304,b''))
            for relative in ('static/site.css','static/hero.svg','favicon.ico','favicon.svg',
                             *[str(p.relative_to(site)) for p in (site/'static').glob('*.js')]):
                code,mime,body=request(domain,'/'+relative)
                self.assertEqual(code,200);self.assertEqual(body,(site/relative).read_bytes())
                self.assertTrue(mime.startswith(('text/css','application/javascript','text/javascript','image/')))
            for route in ('/does-not-exist','/static/absent.svg','/cover-sites.json','/tools/generate.py','/data/variants.json'):
                code,_,body=request(domain,route);self.assertEqual(code,404);self.assertEqual(body,(site/'404.html').read_bytes())
        # /assets is still owned by the native subscription backend, not a cover.
        code,_,body=request('deploy.example','/assets/unknown-cover-asset')
        self.assertEqual(code,404);self.assertNotEqual(body,(self.root/'www/html/cover-panel/404.html').read_bytes())
        hostname='deploy.example'
        home=self.root/'www/html/cover-panel/index.html'
        resources=('/', *re.findall(r'(?:href|src)="(/[^"]+\.(?:css|svg|ico|js))"',home.read_text()))

        def parallel_loads(visitors, paths, same_ip=False):
            started=threading.Barrier(visitors,timeout=10)

            def load(index):
                source='127.0.0.10' if same_ip else f'127.0.0.{20+index}'
                with self.cover_connection(hostname,source=source) as visit:
                    started.wait()
                    return [visit(path)[0] for path in paths]

            with ThreadPoolExecutor(max_workers=visitors) as workers:
                return Counter(code for result in workers.map(load,range(visitors)) for code in result)

        time.sleep(1.1)
        self.assertEqual(parallel_loads(10,resources,same_ip=True),{200:10*len(resources)})
        time.sleep(1.1)
        self.assertEqual(parallel_loads(30,resources),{200:30*len(resources)})
        time.sleep(1.1)
        distributed=parallel_loads(30,('/',)*20)
        self.assertEqual(set(distributed),{200,429},distributed)
        print('Cover load: cold visits 10 same-IP / 30 distinct-IP without 429; '
              f'distributed HTTP 200={distributed[200]}, 429={distributed[429]}', flush=True)
        time.sleep(1.1)

        # Fill the IP burst on port 80, then verify the same budget over native TLS.
        for role,domain in (('panel',hostname),('reality','cover.example'),('vision','vision.example')):
            with self.subTest(role=role), self.cover_connection(domain,http_port=http_port) as redirect:
                expected=(self.root/'www/html'/('cover-'+role)/'429.html').read_bytes()
                responses=[redirect('/missing?q=1') for _ in range(140)]
                rejected=[(headers,body) for status,headers,body in responses if status==429]
                self.assertTrue(rejected,domain)
                self.assertTrue(all(headers.get('Cache-Control')=='no-store' and body==expected
                                    for headers,body in rejected),role)
                with self.cover_connection(domain) as tls:
                    secure_responses=[tls() for _ in range(20)]
                    heads=[tls(method='HEAD') for _ in range(12)]
                secure_rejected=[(headers,body) for status,headers,body in secure_responses if status==429]
                self.assertTrue(secure_rejected,role)
                self.assertTrue(all(headers.get('Cache-Control')=='no-store' and body==expected
                                    for headers,body in secure_rejected),role)
                self.assertTrue(any(status==429 and headers.get('Cache-Control')=='no-store' and not body
                                    for status,headers,body in heads),role)
                if role=='panel':
                    self.assertEqual(request('cover.example','/')[0],200)
                time.sleep(.2)
                self.assertEqual(request(domain,'/')[0],200)

        with self.saturated_cover(hostname), self.saturated_cover('cover.example'):
            for transport in ('reality','xhttp','hysteria2','ws','trojan-grpc'):
                self.client(transport,server_log='cover-server.log')
        self.passed.append('Three personalized covers: native SNI / TLS / PROXY / GET+HEAD / MIME / true 404 / assets / XHTTP')

    def test_reality(self): self.transport('reality')

    def test_reality_old_and_new_proxy_fallback_trust(self):
        # Frozen pre-PROXY fallback; works with Canary's depth-one checkout.
        old = r'''    cat > "/etc/nginx/sites-available/${reality_domain}" <<EOF
server {
    server_tokens off;
    server_name ${reality_domain};
    listen 127.0.0.1:9443 ssl${http2_listen};
    ${http2_on}
    index index.html index.htm index.php;
    root /var/www/html/;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!eNULL:!MD5:!DES:!RC4:!ADH:!SSLv3:!EXP:!PSK:!DSS;
    ssl_certificate     /etc/letsencrypt/live/${reality_domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/${reality_domain}/privkey.pem;
    if (\$host !~* ^(.+\.)?${reality_domain}\$)            { return 444; }
    if (\$scheme ~* https)                                  { set \$safe 1; }
    if (\$ssl_server_name !~* ^(.+\.)?${reality_domain}\$) { set \$safe "\${safe}0"; }
    if (\$safe = 10)                                        { return 444; }
    if (\$request_uri ~ "(\"|'|\`|~|,|:|;|%|\\$|&&|\?\?|0x00|0X00|\||\\|\{|\}|\[|\]|<|>|\.\.\.|\.\.\/|\/\/\/)") { set \$hack 1; }
    error_page 400 401 402 403 500 501 502 503 504 =404 /404;
    proxy_intercept_errors on;

    include /etc/nginx/snippets/includes.conf;
}
EOF
'''
        for xver in (0,1):
            with self.subTest(xver=xver), ExitStack() as cleanup:
                self.reality_source = old if xver==0 else None
                nginx = self.nginx_config()
                cleanup.callback(stop,nginx)
                config = copy.deepcopy(self.server)
                row = next(r for r in config['inbounds'] if r.get('streamSettings',{}).get('security')=='reality')
                row['streamSettings']['realitySettings']['xver'] = xver
                server = self.launch([self.xray,'run','-c',self.validate(config,'reality-fallback-'+str(xver))],'reality-fallback')
                cleanup.callback(stop,server)
                self.ready(server,('127.0.0.1',self.backends['reality']))
                self.client('reality',server_log='reality-fallback.log')
                ctx = ssl.create_default_context(cafile=str(self.cert));ctx.set_alpn_protocols(['http/1.1'])
                def fallback(port, proxy=b''):
                    raw = socket.create_connection(('127.0.0.1',port),timeout=5,source_address=('127.0.0.2',0))
                    try:
                        if proxy: raw.sendall(proxy)
                        with ctx.wrap_socket(raw,server_hostname='cover.example') as tls:
                            tls.sendall(b'GET / HTTP/1.1\r\nHost: cover.example\r\nX-Real-IP: 203.0.113.80\r\nX-Forwarded-For: 203.0.113.81\r\nConnection: close\r\n\r\n')
                            result=b''
                            while chunk:=tls.recv(4096): result+=chunk
                            return result
                    finally: raw.close()
                response=fallback(self.public)
                self.assertIn(b'200 OK',response);self.assertTrue(response.endswith(b'cover'))
                lines=(self.root/'reality-access.log').read_text().splitlines()
                self.assertEqual(lines[-1].split('|')[0],'127.0.0.2' if xver else '127.0.0.1')
                self.assertEqual(lines[-1].split('|')[1],'127.0.0.2' if xver else '-')
                if xver:
                    forged=b'PROXY TCP4 203.0.113.99 127.0.0.1 50123 9443\r\n'
                    # Local peers outside 127.0.0.1 cannot turn a PROXY claim
                    # into verified remote_addr even at the private fallback.
                    self.assertIn(b'200 OK',fallback(self.backends['cover'],forged))
                    self.assertEqual((self.root/'reality-access.log').read_text().splitlines()[-1],'127.0.0.2|203.0.113.99')
                    with self.assertRaises((ssl.SSLError,OSError)): fallback(self.backends['cover'])
                    with self.assertRaises((ssl.SSLError,OSError)): fallback(self.public,forged)
                listeners=subprocess.check_output(['ss','-H','-ltn'],text=True,timeout=5)
                addresses=[line.split()[3] for line in listeners.splitlines() if line.split()[3].endswith(':'+str(self.backends['cover']))]
                self.assertEqual(addresses,[f"127.0.0.1:{self.backends['cover']}"])
                stop(server);stop(nginx)
        self.passed.append('REALITY xver 0/1 native handshake / TLS fallback / trusted source / forged PROXY')

    def test_native_migration_cli_does_not_signal_success_on_corrupt_database(self):
        folder = self.root / 'corrupt-migration'
        folder.mkdir(mode=0o700)
        (folder / 'x-ui.db').write_bytes(b'not a SQLite database')
        result = subprocess.run(
            [self.xui, 'setting', '-show'], cwd=self.root, capture_output=True, timeout=30,
            env={**os.environ, 'XUI_DB_TYPE':'sqlite', 'XUI_DB_FOLDER':str(folder),
                 'XUI_BIN_FOLDER':str(self.root/'bin'), 'XUI_LOG_FOLDER':str(folder)},
        )
        self.assertNotIn(b'current panel settings as follows:', result.stdout.splitlines())

    def test_change_domains_native_flags_exclusions_and_hwid(self):
        from test_integrated_features import helper
        domains=helper('domains')
        op=domains.Operation('unused','unused')
        path=self.root/'db/x-ui.db'
        env={**os.environ,'XUI_DB_FOLDER':str(path.parent),'XUI_BIN_FOLDER':str(self.root/'bin'),
             'XUI_LOG_FOLDER':str(self.root/'logs')}
        # Use the native HTTPS listeners, real nginx and the installed Clash renderer.
        template=self.root/'clash.yaml.tpl'
        template.write_text((ROOT/'assets/clash/clash.yaml').read_text().replace('${DOMAIN}','deploy.example')
                            .replace('${SUB_PATH}','subscription'))
        backend=self.root/'mtr.py'
        backend.write_text((ROOT/'assets/diagnostics/mtr-backend.py').read_text()
                           .replace('/var/www/subpage/clash.yaml.tpl',str(template)))
        daemon=self.launch([sys.executable,str(backend),'--port',str(self.backends['api'])],'domain-mihomo')
        self.ready(daemon,('127.0.0.1',self.backends['api']))
        self.nginx_config()
        with sqlite3.connect(path) as db:
            db.execute("UPDATE clients SET limit_hwid=2")
            db.execute("UPDATE inbounds SET exclude_from_sub=1 WHERE id=?",(self.rows['ws']['id'],))
            for label,role in (('hidden','ws'),('visible','xhttp')):
                cid=db.execute('INSERT INTO clients(email,sub_id,uuid,enable) VALUES(?,?,?,1)',
                               (label,label,str(uuid.uuid4()))).lastrowid
                db.execute('INSERT INTO client_inbounds(client_id,inbound_id) VALUES(?,?)',(cid,self.rows[role]['id']))
            tables=[row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE '%hwid%'")]
            self.assertTrue(tables,'Expected native HWID table')
            db.row_factory=sqlite3.Row
            rows={r['id']:dict(r) for r in db.execute('SELECT * FROM inbounds')}
        context=dict(domains=dict(panel='deploy.example',reality='cover.example',vision=None),rows=rows,
                     inbound_roles=dict(reality=self.rows['reality']['id']),hysteria_cover=True)
        def counts():
            with sqlite3.connect(path) as db:
                return [db.execute('SELECT count(*) FROM "'+table+'"').fetchone()[0] for table in tables]
        original=op.run
        def commands(*args,**opts):
            if args[0]=='systemctl':return str(panel.pid).encode()
            return original(*args,**opts)
        connect=socket.create_connection
        def endpoint(address,*args,**opts):
            return connect(('127.0.0.1',self.public) if address==('127.0.0.1',443) else address,*args,**opts)
        calls=[]
        def request(domain,route,cert,**opts):
            if route.startswith(('/subscription/','/jsonsub/')):
                calls.append(route)
            return domains.Operation.request(op,domain,route,str(self.cert),**opts)
        op.run=commands
        op.request=request
        op.connection=lambda readonly:sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
        for n,(master,js,limited) in enumerate(((None,None,False),('','1',False),('1','true',True),('0','1',False))):
            with sqlite3.connect(path) as db:
                for key,value in (('subEnable',master),('subJsonEnable',js)):
                    db.execute('DELETE FROM settings WHERE key=?',(key,))
                    if value is not None: db.execute('INSERT INTO settings(key,value) VALUES(?,?)',(key,value))
                db.execute("UPDATE clients SET limit_hwid=? WHERE email='visible'",(int(limited),))
            panel=self.launch([self.xui],f'domain-flags-{n}',env)
            try:
                self.ready(panel,('127.0.0.1',self.backends['panel']))
                if master!='0': self.ready(panel,('127.0.0.1',self.backends['sub']))
                before=counts()
                calls.clear()
                with patch.object(domains.socket,'create_connection',side_effect=endpoint):
                    op.https_checks(context)
                self.assertEqual(before,counts())
                self.assertEqual(bool(calls),master!='0')
                self.assertEqual(any(p.startswith('/jsonsub/') for p in calls),n in (1,2))
                self.assertFalse(any('fixture' in p or 'hidden' in p for p in calls))
                self.assertEqual('/subscription/visible' in calls,n in (0,1))
            finally:
                stop(panel)
                self.release_subscription_socket()

    def test_domain_updates_preserve_native_schema_and_host_client_bindings(self):
        from test_integrated_features import helper
        domains=helper('domains');root=self.root/'native-domain-root';folder=root/'etc/x-ui';folder.mkdir(parents=True)
        path=folder/'x-ui.db'
        # Build an actual AWG identity, keys and client attachment through
        # the official API. Only the isolated DB copy uses production ports.
        env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),'XUI_BIN_FOLDER':str(self.root/'bin'),
             'XUI_LOG_FOLDER':str(self.root/'logs')}
        server=self.launch([self.xui],'domain-awg',env)
        self.ready(server,('127.0.0.1',self.backends['panel']))
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            api=helper('amneziawg').Panel(f"https://deploy.example:{self.backends['panel']}/panel/",
                'integration',self.auth,directory,['--cacert',str(self.cert),
                '--resolve',f"deploy.example:{self.backends['panel']}:127.0.0.1"])
            awg=api.create('deploy.example',port(self.allocated_ports,udp=True))
            api.request('panel/api/clients/add',{'client':{'email':'domain-awg','enable':True},
                                                 'inboundIds':[awg['id']]})
        stop(server)
        with sqlite3.connect(self.root/'db/x-ui.db') as source, sqlite3.connect(path) as target:source.backup(target)
        def connect(readonly=False):
            db=sqlite3.connect('file:'+str(path)+'?mode='+('ro' if readonly else 'rw'),uri=True)
            db.row_factory=sqlite3.Row;return db
        canonical,_=seed(private_key=self.private,public_key=self.public_key)
        with connect() as db:
            db.execute("UPDATE inbounds SET port=8443,tag='inbound-8443-udp' WHERE id=?",(awg['id'],))
            self.assertEqual(db.execute("SELECT count(*) FROM client_inbounds WHERE inbound_id=?",(awg['id'],)).fetchone()[0],1)
            for row in db.execute('SELECT id,remark FROM inbounds WHERE id<>?',(awg['id'],)).fetchall():
                original=canonical[row['remark'].split()[-1]]
                db.execute('UPDATE inbounds SET listen=?,port=?,stream_settings=? WHERE id=?',
                           (original['listen'],original['port'],original['stream_settings'],row['id']))
            for key in ('webCertFile','subCertFile','webKeyFile','subKeyFile'):
                db.execute('UPDATE settings SET value=? WHERE key=?',('/root/cert/deploy.example/'+('privkey.pem' if 'Key' in key else 'fullchain.pem'),key))
            db.execute("UPDATE hosts SET group_id='native-group-'||id,cipher_suites='[\"fixture-cipher\"]',mihomo_x25519=1")
            db.execute("UPDATE clients SET client_host_rule_ids='[\"native-group-1\"]'")
        def state():
            with connect(True) as db:
                return {name:[dict(row) for row in db.execute('SELECT * FROM "'+name+'" ORDER BY rowid')]
                        for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        def triggers():
            with connect(True) as db:
                return [tuple(row) for row in db.execute(
                    "SELECT name,sql FROM sqlite_schema WHERE type='trigger' ORDER BY name"
                )]

        original_triggers = triggers()
        # A failed forward assertion must not leave the next case on the new TLS paths.
        initial = sqlite3.connect(':memory:')
        self.addCleanup(initial.close)
        with connect(True) as db:
            db.backup(initial)
        operation = domains.Operation('unused','unused',root)
        from itertools import product
        changes = (('new-panel.example', 'cover.example'), ('deploy.example', 'new-cover.example'),
                   ('new-panel.example', 'new-cover.example'))
        for enabled, (panel, reality) in product((0,1), changes):
            with self.subTest(panel=panel, reality=reality, enabled=enabled):
                with connect() as db:
                    initial.backup(db)
                    db.execute('UPDATE inbounds SET enable=? WHERE id=?',(enabled,awg['id']))
                before = state()
                with connect(True) as db:
                    context = domains.database_context(db,'deploy.example','cover.example')
                    edits = domains.database_edits(db,context,panel,reality)
                allowed = {(e['table'],e['identity'],e['column']) for e in edits}
                affected = {e['identity'] for e in edits if e['table']=='inbounds'}
                writes = sum(e['table']=='inbounds' for e in edits)
                for forward in (True, False):
                    previous = state()
                    with patch.object(operation,'connection',side_effect=connect):
                        operation.database_update({'database':edits},forward)
                    after = state()
                    # Native snapshot triggers count each structural inbound UPDATE,
                    # including the reverse writes. Host and settings edits do not count.
                    sequence, = previous['node_config_sequence']
                    self.assertEqual(sequence['id'], 1)
                    self.assertIs(type(sequence['value']), int)
                    self.assertGreater(sequence['value'], 0)
                    self.assertEqual(after['node_config_sequence'], [dict(sequence, value=sequence['value']+writes)])
                    row=next(row for row in after['inbounds'] if row['id']==awg['id'])
                    self.assertEqual(row['enable'],enabled)
                    self.assertEqual(row['share_addr'],panel if forward else 'deploy.example')
                    for table, rows in previous.items():
                        self.assertEqual(len(rows),len(after[table]),'Native table row count changed: '+table)
                        for old,new in zip(rows,after[table]):
                            identity = old.get('key') if table=='settings' else old.get('id')
                            for key,value in old.items():
                                if (table,identity,key) in allowed or (table,key)==('node_config_sequence','value'):
                                    continue
                                if table=='inbounds' and key=='snapshot_revision' and identity in affected:
                                    self.assertTrue(new[key] and new[key]!=value,'Native trigger did not update the inbound revision')
                                else:
                                    self.assertTrue(new[key]==value,'Native unrelated column changed: '+table+'.'+key)
                    self.assertTrue(triggers()==original_triggers,'Native trigger definitions changed')
                for table, rows in before.items():
                    for old,new in zip(rows,after[table]):
                        for key,value in old.items():
                            if (table,key) in (('inbounds','snapshot_revision'),('node_config_sequence','value')):
                                continue
                            self.assertTrue(new[key]==value,'Rollback changed '+table+'.'+key)
                self.assertTrue(after['clients']==before['clients'],'Native client identity/bindings changed')
                self.assertTrue(after['client_inbounds']==before['client_inbounds'],'Native inbound attachments changed')
                self.assertTrue(all('snis' in h and 'sni_shared_random' in h and 'mihomo_x25519' in h
                                    for h in after['hosts']))
        with connect() as db:
            db.execute("""CREATE TRIGGER membership_revision_custom_side_effect AFTER UPDATE ON inbounds
                          BEGIN UPDATE clients SET sub_id='changed'; END""")
        before = state()
        with connect(True) as db, self.assertRaisesRegex(domains.Refusal, 'Custom triggers'):
            domains.database_context(db,'deploy.example','cover.example')
        with patch.object(operation,'connection',side_effect=connect):
            for forward in (True, False):
                with self.assertRaisesRegex(domains.Refusal, 'Custom triggers'):
                    operation.database_update({'database':edits},forward)
        self.assertTrue(state()==before,'Unknown trigger must prevent database writes')
        self.passed.append('Change Domains native SQLite UPDATE / WAL / Host bindings / rollback')

    def test_server_details_counts_native_panel_subscriptions(self):
        from contextlib import closing

        dbdir = self.root/'db'
        path = dbdir/'x-ui.db'
        env = {**os.environ, 'XUI_DB_FOLDER':str(dbdir), 'XUI_BIN_FOLDER':str(self.root/'bin'),
               'XUI_LOG_FOLDER':str(self.root/'logs')}
        panel = self.launch([self.xui], 'server-details-panel', env)
        self.ready(panel, ('127.0.0.1', self.backends['panel']))
        sub_id = os.urandom(12).hex()
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute('PRAGMA journal_mode').fetchone(), ('wal',))
            db.execute("UPDATE settings SET value='/root/cert/deploy.example/fullchain.pem' WHERE key='webCertFile'")
            db.execute("UPDATE clients SET sub_id=? WHERE email='integration'", (sub_id,))
            reality = db.execute("SELECT id FROM inbounds WHERE remark LIKE '%reality'").fetchone()[0]
            db.commit()
            (dbdir/'auto-nginx-managed.json').write_text(json.dumps(dict(format=1, layout='nginx-stream-v1',
                installed_by='source@'+'a'*40, domains=dict(panel='deploy.example', reality='cover.example'),
                inbound_roles=dict(reality=reality))))
            for enabled, expected in ((1,'1'), (0,'0')):
                db.execute("UPDATE clients SET enable=? WHERE email='integration'", (enabled,))
                db.commit()
                result = subprocess.check_output(['bash','-c','source "$1"; server_details_data "$2" "$3"',
                        'fixture', ROOT/'x-ui-latest.sh', path, self.root], text=True, timeout=10)
                self.assertEqual(result.splitlines()[7], expected)
                self.assertFalse(sub_id in result, 'Native subscription identifier was disclosed')
                self.assertFalse(self.auth in result, 'Native panel credential was disclosed')
        self.passed.append('Server details / active and disabled subscriptions / native 3x-ui SQLite WAL')

    def test_native_panel_forwarding_headers_preserve_links_redirects_and_login_ip(self):
        from test_integrated_features import helper
        self.nginx_config()
        env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')}
        server=self.launch([self.xui],'forwarded-panel',env)
        self.ready(server,('127.0.0.1',self.backends['panel']))
        self.ready(server,('127.0.0.1',self.backends['sub']))
        options=['--cacert',str(self.cert),'--resolve',f'deploy.example:{self.public}:127.0.0.1','--interface','127.0.0.2']
        header=self.root/'forwarded-request-headers';header.write_text('');header.chmod(0o600)
        def get(path,html=False):
            return subprocess.check_output(['curl','-q','-fsS','--noproxy','*',*options,'--header','@'+str(header),
                '--user-agent','Mozilla/5.0' if html else 'x-ui-header-regression','--max-time','15',
                f'https://deploy.example:{self.public}'+path],timeout=20)
        def redirect():
            response=subprocess.check_output(['curl','-q','-sS','--noproxy','*',*options,'--header','@'+str(header),
                '--max-time','15','-D','-','-o','/dev/null',f'https://deploy.example:{self.public}/panel'],timeout=20).decode()
            return re.findall(r'(?im)^location: ([^\r\n]+)',response)
        api=helper('amneziawg').Panel(f'https://deploy.example:{self.public}/panel/','integration',self.auth,self.root,
                                     options+['--header','@'+str(header)])
        def canonical(value):
            if isinstance(value,dict):
                result={key:canonical(item) for key,item in value.items()}
                if 'shortId' in result:
                    self.assertTrue(result['shortId'] in self.short_ids,'Unknown short ID in native public output')
                    result['shortId']='managed-short-id'
                return result
            if isinstance(value,list):return [canonical(item) for item in value]
            if isinstance(value,str) and '://' in value:
                url=urlsplit(value);pairs=[]
                for key,item in parse_qsl(url.query,keep_blank_values=True):
                    if key=='sid':
                        self.assertTrue(item in self.short_ids,'Unknown short ID in native public link')
                        item='managed-short-id'
                    pairs.append((key,item))
                return url._replace(query=urlencode(pairs)).geturl()
            return value
        def raw_links():return canonical(base64.b64decode(get('/subscription/fixture'),validate=True).decode().splitlines())
        paths=('panel/api/inbounds/allLinks','panel/api/clients/subLinks/fixture')
        baseline=canonical([api.request(path)['obj'] for path in paths])
        self.assertTrue(canonical([api.request(path)['obj'] for path in paths])==baseline,'Unmodified native links are not stable after known short-ID normalization')
        raw=raw_links();jsonsub=canonical(json.loads(get('/jsonsub/fixture')));location=redirect()
        for values in (['X-Forwarded-Host: attacker.example'],['X-Real-IP: 203.0.113.60'],
                       ['X-Forwarded-For: 203.0.113.61'],
                       ['X-Forwarded-Host: attacker.example','X-Real-IP: 203.0.113.62','X-Forwarded-For: 203.0.113.63, 127.0.0.1']):
            header.write_text('\n'.join(values)+'\n')
            self.assertTrue(canonical([api.request(path)['obj'] for path in paths])==baseline,'Forwarded header changed native administrative/public links')
            self.assertTrue(raw_links()==raw,'Forwarded header changed RAW subscription')
            self.assertTrue(canonical(json.loads(get('/jsonsub/fixture')))==jsonsub,'Forwarded header changed JSON subscription')
            self.assertEqual(redirect(),location)
            html=get('/subscription/fixture',True)
            self.assertTrue(b'https://attacker.example' not in html,'Forwarded host affected public subscription URLs')
        for index in range(6):
            header.write_text(f'X-Real-IP: 203.0.113.{index+1}\nX-Forwarded-For: 198.51.100.{index+1}\n')
            with self.assertRaises(ValueError): api.request('login',{'username':'forwarding-fixture','password':'wrong-fixture-password'})
        log=(Path(env['XUI_LOG_FOLDER'])/'3xui.log').read_text()
        ips=re.findall(r'failed login: username="forwarding-fixture", IP="([^"]+)"',log)
        self.assertEqual(ips,['127.0.0.2']*6)
        self.assertTrue(re.search(r'failed login: username="forwarding-fixture", IP="127\.0\.0\.2"[^\n]*blocked_until=',log),
                        'Native login limiter did not report a block for the actual source IP')
        self.passed.append('3.11 forwarding headers: native links / redirects / real login IP and limiter')

    def test_native_public_http_authorities_and_subscription_assets(self):
        from test_integrated_features import helper
        http_port=self.configure_http_site(helper('vision'))
        acme=self.root/'www/acme/.well-known/acme-challenge'; acme.mkdir(parents=True)
        (acme/'probe').write_text('http-01-probe')
        self.nginx_config()
        env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),
             'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')}
        panel=self.launch([self.xui],'http-panel',env)
        self.ready(panel,('127.0.0.1',self.backends['sub']))
        self.ready(panel,('127.0.0.1',self.backends['reality']))
        def canonical(configs):
            configs=copy.deepcopy(configs)
            for config in configs:
                for outbound in config['outbounds']:
                    reality=outbound.get('streamSettings',{}).get('realitySettings',{})
                    if 'shortId' in reality:
                        self.assertTrue(reality['shortId'] in self.short_ids,'Unknown native short ID')
                        reality['shortId']='managed-short-id'
            return configs
        def request(host,path='/',protocol='--http1.1',method='GET',headers=(),direct=None,http=False):
            response,body=self.root/'http-response',self.root/'http-body'
            for file in (response,body): file.touch(mode=0o600)
            number=http_port if http else self.public
            command=['curl','-q','-sS','--noproxy','*','--cacert',str(self.cert),protocol,
                     '--resolve',f'{host}:{number}:127.0.0.1','--max-time','15',
                     '--dump-header',str(response),'--output',str(body),'--write-out','%{http_code}\n%{http_version}']
            for header in headers: command+=['--header',header]
            if direct: command+=['--haproxy-protocol','--connect-to',f'{host}:{number}:127.0.0.1:{self.backends[direct]}']
            if method=='HEAD':command+=['--head']
            result=subprocess.check_output(command+[f'{"http" if http else "https"}://{host}:{number}'+path],timeout=20).decode().splitlines()
            self.assertEqual(result[1],'2' if protocol=='--http2' else '1.1')
            return int(result[0]),response.read_bytes(),body.read_bytes()
        for protocol in ('--http1.1','--http2'):
            for host in ('deploy.example','cover.example'):
                for method in ('GET','HEAD'):
                    with self.subTest(protocol=protocol,host=host,method=method):
                        self.assertEqual(request(host,protocol=protocol,method=method)[0],200)
                        for invalid in (host.replace('.','X'), 'x.'+host, host+'.attacker.example'):
                            self.assertEqual(request(host,protocol=protocol,method=method,headers=['Host: '+invalid])[0],404)
                self.assertEqual(request(host.upper(),protocol=protocol)[0],200)
                self.assertEqual(request(host,protocol=protocol,headers=['Host: '+host.upper()])[0],200)
                other='cover.example' if host=='deploy.example' else 'deploy.example'
                self.assertEqual(request(other,protocol=protocol,direct='tls' if host=='deploy.example' else 'cover',
                                         headers=['Host: '+host])[0],421)
                code,_,html=request(host,'/subscription/fixture',protocol,headers=['Accept: text/html'])
                self.assertEqual(code,200)
                self.assertTrue(b'window.__SUB_PAGE_DATA__=' in html,'Native HTML subscription was not served')
                assets=sorted({urlsplit(urljoin('/subscription/fixture',value)).path
                    for value in re.findall(r'(?:src|href)=["\x27]([^"\x27]+)',html.decode()) if '/assets/' in value})
                self.assertTrue(any(path.endswith('.js') for path in assets) and any(path.endswith('.css') for path in assets))
                for path in assets:
                    code,_,body=request(host,path,protocol)
                    self.assertEqual(code,200)
                    self.assertTrue(body,'Empty native HTML asset')
                code,_,raw=request(host,'/subscription/fixture',protocol)
                self.assertEqual(code,200)
                self.assertTrue(len(base64.b64decode(raw,validate=True).splitlines())==5,'RAW subscription changed')
                code,_,body=request(host,'/jsonsub/fixture',protocol)
                self.assertEqual(code,200)
                self.assertTrue(canonical(json.loads(body))==canonical(self.json_subscription),'JSON subscription changed')
            self.assertEqual(request('deploy.example','/assets',protocol)[0],301)
            self.assertEqual(request('deploy.example','/assets/',protocol)[0],200)
            for path in ('/assets','/assets/'):
                self.assertEqual(request('cover.example',path,protocol)[0],404)
            # The same identifiable native JS remains available only on the main root path.
            asset=next(path for path in assets if path.endswith('.js'))
            root_asset=asset.removeprefix('/subscription')
            self.assertEqual(request('deploy.example',root_asset,protocol)[0],200)
            self.assertEqual(request('cover.example',root_asset,protocol)[0],404)
        for host in ('deploy.example','cover.example','vision.example'):
            for method in ('GET','HEAD'):
                code,headers,_=request(host,'/page?query=1',method=method,http=True)
                self.assertEqual(code,301)
                self.assertTrue(b'Location: https://'+host.encode()+b'/page?query=1\r\n' in headers)
                self.assertFalse(re.search(rb'(?im)^server: nginx/',headers))
            self.assertEqual(request(host,'/.well-known/acme-challenge/probe',http=True)[2],b'http-01-probe')
            self.assertEqual(request(host.upper(),http=True)[0],301)
        for host in ('attacker.example','deployXexample','coverXexample'):
            for method in ('GET','HEAD'):
                code,headers,_=request(host,method=method,http=True)
                self.assertEqual(code,404)
                self.assertFalse(b'location:' in headers.lower())
                self.assertFalse(re.search(rb'(?im)^server: nginx/',headers))
        with self.saturated_cover():
            for protocol in ('--http1.1','--http2'):
                self.assertIn(429, [request('deploy.example','/missing',protocol)[0] for _ in range(8)])
                self.assertEqual(request('deploy.example','/panel/',protocol)[0],200)
                self.assertEqual(request('deploy.example','/subscription/fixture',protocol)[0],200)
                self.assertEqual(request('deploy.example','/jsonsub/fixture',protocol)[0],200)
                self.assertEqual(request('deploy.example',root_asset,protocol)[0],200)
            self.assertEqual(request('deploy.example','/.well-known/acme-challenge/probe',http=True)[2],b'http-01-probe')
        self.passed.append('Public HTTP: exact Host/SNI, h1/h2, scoped assets, native HTML/RAW/JSON, HTTP-01')

    def test_diagnostics_cookie_requires_real_panel_session(self):
        from test_integrated_features import helper
        public=self.root/'www/diagnostics'; public.mkdir(parents=True)
        for name in ('index.html','librespeed/speedtest.js','librespeed/speedtest_worker.js'):
            shutil.copyfile(ROOT/'assets/diagnostics'/name,public/Path(name).name)
        subprocess.run(['bash','-ec','source "$1"; chown() { :; }; create_diagnostics_testfiles "$2"',
                        'fixture', ROOT/'assets/backup/x-ui-backup.sh', public/'testfiles'],check=True)
        (public/'testfiles/probe.bin').write_bytes(b'diagnostics-download')
        backend=self.launch([sys.executable,ROOT/'assets/diagnostics/mtr-backend.py',
                             '--port',self.backends['api']],'diagnostics-backend')
        self.ready(backend,('127.0.0.1',self.backends['api']))
        self.nginx_config()
        env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),
             'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')}
        panel=self.launch([self.xui],'diagnostics-panel',env)
        self.ready(panel,('127.0.0.1',self.backends['panel']))
        options=['--cacert',str(self.cert),'--resolve',f'deploy.example:{self.public}:127.0.0.1']
        def request(path,jar,protocol,method='GET',follow=False,byte_range=None):
            headers,body=self.root/'diag-headers',self.root/'diag-body'
            for file in (headers,body): file.touch(mode=0o600)
            command=['curl','-q','-sS','--noproxy','*',*options,protocol,
                     '--cookie',str(jar),'--cookie-jar',str(jar),'--max-time','15',
                     '--dump-header',str(headers),'--output',str(body),
                     '--write-out','%{http_code}\n%{url_effective}\n%{http_version}']
            if byte_range: command += ['--range',byte_range,'--max-filesize','4096']
            if follow: command+=['--location','--max-redirs','4']
            if method=='HEAD': command+=['--head']
            elif method=='POST': command+=['--data','packet_count=1']
            result=subprocess.check_output(command+[f'https://deploy.example:{self.public}'+path],timeout=20).decode().splitlines()
            self.assertEqual(result[2],'2' if protocol=='--http2' else '1.1')
            return int(result[0]),headers.read_bytes(),body.read_bytes(),urlsplit(result[1]).path
        endpoints=(('/diagnostics/api/st/ping','GET'),('/diagnostics/api/st/getip','GET'),
                   ('/diagnostics/api/st/up','POST'),('/diagnostics/api/mtr','POST'),
                   ('/diagnostics/testfiles/probe.bin','GET'))
        for protocol in ('--http1.1','--http2'):
            with self.subTest(protocol=protocol):
                jar=self.root/('anonymous-'+protocol); jar.touch(mode=0o600)
                code,headers,_,_=request('/diagnostics/',jar,protocol)
                self.assertEqual(code,302)
                self.assertFalse(b'diag_key=' in headers,'Unauthenticated diagnostics response issued its access cookie')
                self.assertTrue(b'/panel/diag' in headers)
                code,headers,body,path=request('/diagnostics/',jar,protocol,follow=True)
                self.assertEqual((code,path),(200,'/panel/'))
                self.assertFalse(b'diag_key=' in headers or '\tdiag_key\t' in jar.read_text(),
                                 'Anonymous redirect chain acquired diagnostics access')
                self.assertFalse(b'Network Diagnostics' in body)
                code,headers,_,_=request('/panel/diag',jar,protocol)
                self.assertEqual(code,302)
                self.assertFalse(b'diag_key=' in headers,'Anonymous SSO issued diagnostics access')
                for endpoint,method in endpoints:
                    self.assertEqual(request(endpoint,jar,protocol,method)[0],404)
                # Its local error handler coerces the internal-only 404 to an authentication deny.
                self.assertEqual(request('/__diag_auth',jar,protocol)[0],401)
        api=helper('amneziawg').Panel(f'https://deploy.example:{self.public}/panel/',
                                     'integration',self.auth,self.root,options)
        self.assertEqual(request('/panel/diag',api.cookie,'--http2')[0],302)
        self.assertTrue('\tdiag_key\t' in api.cookie.read_text(),'Authenticated SSO did not issue diagnostics access')
        for label,size in (('15k',15360),('17k',17408),('100m',104857600),('1g',1073741824)):
            endpoint = '/diagnostics/testfiles/test-'+label+'.bin'
            self.assertEqual(request(endpoint,jar,'--http2','HEAD')[0],404)
            code,headers,_,_=request(endpoint,api.cookie,'--http2','HEAD')
            self.assertEqual(code,200)
            self.assertIn(f'content-length: {size}'.encode(),headers.lower())
            for span in ('0-31','-32'):
                code,headers,body,_=request(endpoint,api.cookie,'--http2',byte_range=span)
                self.assertEqual((code,body),(206,bytes(32)))
                self.assertIn(f'/{size}'.encode(),headers)
            self.assertEqual(request(endpoint,api.cookie,'--http2',byte_range=str(size)+'-')[0],416)
        with self.saturated_cover():
            for protocol in ('--http1.1','--http2'):
                code,headers,body,_=request('/diagnostics/',api.cookie,protocol)
                self.assertEqual(code,200)
                self.assertFalse(b'diag_key=' in headers,'Diagnostics page must not mint or renew its cookie')
                self.assertTrue(b'Network Diagnostics' in body)
                for file in ('speedtest.js','speedtest_worker.js','testfiles/probe.bin'):
                    self.assertEqual(request('/diagnostics/'+file,api.cookie,protocol)[0],200)
                self.assertEqual(request('/diagnostics/api/st/ping',api.cookie,protocol)[0],200)
                self.assertEqual(request('/diagnostics/api/st/getip',api.cookie,protocol)[2],b'127.0.0.1')
                self.assertEqual(request('/diagnostics/api/st/up',api.cookie,protocol,'POST')[0],200)
            code,_,body,_=request('/diagnostics/api/mtr',api.cookie,'--http2','POST')
            self.assertEqual(code,400)  # Real backend still rejects the local/private MTR destination.
            self.assertTrue('error' in json.loads(body),'Expected bounded MTR validation response')
        self.passed.append('Diagnostics: anonymous deny / real panel SSO / LibreSpeed and MTR boundaries')

    def test_fresh_secret_lengths_native_panel_bootstrap_and_login(self):
        from test_integrated_features import helper
        fresh=self.root/'fresh-db';fresh.mkdir()
        credentials=self.root/'fresh-secrets.json'
        initial=installer_function('_panel_initial_config').replace('/usr/local/x-ui/x-ui',shlex.quote(str(self.xui)))
        script='\n'.join(installer_function(name) for name in ('gen_random_string','initialize_installation'))
        script+='\n'+initial+'''
umask 077
initialize_installation
_panel_initial_config >/dev/null
export config_username config_password panel_path xhttp_path diag_path
python3 - <<'PYFRESHSECRETS'
import json, os
from pathlib import Path
Path(os.environ['FRESH_CREDENTIALS']).write_text(json.dumps({name:os.environ[name] for name in
    ('config_username','config_password','panel_path','xhttp_path','diag_path')}))
PYFRESHSECRETS
'''
        env={**os.environ,'XUI_DB_FOLDER':str(fresh),'XUI_BIN_FOLDER':str(self.root/'bin'),
             'XUI_LOG_FOLDER':str(self.root/'logs'),'XUIDB':str(fresh/'x-ui.db'),
             'panel_port':str(self.backends['panel']),'FRESH_CREDENTIALS':str(credentials)}
        result=subprocess.run(['bash','-eu','-c','msg_err() { :; };\n'+script],env=env,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,0,'Native bootstrap rejected fresh secret sizes')
        values=json.loads(credentials.read_text())
        for key in ('config_username','config_password'):
            self.assertFalse(values[key].encode() in result.stdout+result.stderr)
        self.assertEqual({name:len(value) for name,value in values.items()},
                         dict(config_username=10,config_password=20,panel_path=16,xhttp_path=16,diag_path=22))
        with sqlite3.connect(fresh/'x-ui.db') as db:
            path=db.execute("SELECT value FROM settings WHERE key='webBasePath'").fetchone()[0]
            self.assertTrue(path=='/'+values['panel_path']+'/','Native panel changed the generated path')
            for key,value in (('webCertFile',str(self.cert)),('webKeyFile',str(self.key)),('subEnable','false')):
                db.execute('DELETE FROM settings WHERE key=?',(key,));db.execute('INSERT INTO settings(key,value) VALUES(?,?)',(key,value))
        for attempt in range(2):
            panel=self.launch([self.xui],f'fresh-secret-panel-{attempt}',env)
            self.ready(panel,('127.0.0.1',self.backends['panel']))
            api=helper('amneziawg').Panel(f'https://deploy.example:{self.backends["panel"]}'+path,
                values['config_username'],values['config_password'],self.root,
                ['--cacert',str(self.cert),'--resolve',f'deploy.example:{self.backends["panel"]}:127.0.0.1'])
            api.request('panel/api/inbounds/list')
            stop(panel)
            # Native authentication events may contain a username. Neither
            # console nor the native file logger may contain the password.
            for log in [self.root/f'fresh-secret-panel-{attempt}.log', *(self.root/'logs').glob('*.log')]:
                self.assertFalse(values['config_password'].encode() in log.read_bytes())
        self.passed.append('Fresh secrets: native 16-character panel path / 20-character password / real login')

    def test_fresh_https_requires_native_login_and_matching_sites(self):
        source = installer_function('check_fresh_https').replace(':443:', f':{self.public}:').replace(
            'https://%s%s', f'https://%s:{self.public}%s')
        env = {**os.environ, 'domain': 'deploy.example', 'reality_domain': 'cover.example',
               'panel_path': 'panel', 'PANEL_STAGE': str(self.root), 'XUIDB': str(self.root/'db/x-ui.db'),
               'CURL_CA_BUNDLE': str(self.cert), 'https_proxy': 'http://127.0.0.1:1', 'no_proxy': ''}
        def check(role, ok):
            result = subprocess.run(['bash', '-eu', '-c', source+'\ncheck_fresh_https "$1"', 'check', role],
                                    env=env, capture_output=True, timeout=12)
            self.assertEqual(result.returncode == 0, ok, role)
            self.assertFalse(result.stdout or result.stderr)
        for role in ('panel', 'reality'):
            for base in ('www/html', 'cover-prepared'):
                site = self.root/base/('cover-'+role)
                site.mkdir(parents=True)
                (site/'index.html').write_text('<html>'+role+'</html>')
        self.nginx_config()
        server = self.launch([self.xui], 'fresh-https',
            {**os.environ, 'XUI_DB_FOLDER': str(self.root/'db'),
             'XUI_BIN_FOLDER': str(self.root/'bin'), 'XUI_LOG_FOLDER': str(self.root/'logs')})
        self.ready(server, ('127.0.0.1', self.backends['reality']))
        for role in ('login', 'panel', 'reality'):
            check(role, True)
        (self.root/'www/html/cover-reality/index.html').write_text('<html>panel</html>')
        check('reality', False)
        (self.root/'www/html/cover-panel/index.html').write_text('<html>Welcome to nginx!</html>')
        check('panel', False)
        check('login', True)
        stop(server)
        check('login', False)

    def test_native_panel_bookmark_session_and_csrf(self):
        from test_integrated_features import helper
        self.nginx_config()
        server = self.launch([self.xui], 'bookmark-panel',
            {**os.environ, 'XUI_DB_FOLDER': str(self.root/'db'),
             'XUI_BIN_FOLDER': str(self.root/'bin'), 'XUI_LOG_FOLDER': str(self.root/'logs')})
        self.ready(server, ('127.0.0.1', self.backends['panel']))
        base = f'https://deploy.example:{self.public}/panel/'
        options = ['--cacert', str(self.cert), '--resolve', f'deploy.example:{self.public}:127.0.0.1']
        def fetch(path, status, ajax=False, data=None):
            headers = self.root/'bookmark-headers'
            headers.touch(mode=0o600)
            args = ['curl', '-q', '-sS', '--noproxy', '*', *options, protocol, '--max-time', '10',
                    '-D', str(headers), '--cookie', str(jar), '-w', '\n%{http_code} %{http_version}',
                    '-H', 'X-Requested-With: XMLHttpRequest' if ajax else 'Accept: text/html']
            if data is not None:
                args += ['-H', 'Content-Type: application/json', '--data-binary', '@-']
            result = subprocess.check_output(args + [path], input=data, timeout=15)
            body, _, meta = result.rpartition(b'\n')
            self.assertEqual(meta, str(status).encode() + (b' 2' if protocol == '--http2' else b' 1.1'))
            head = headers.read_bytes().lower()
            if status == 200 and not ajax:
                self.assertTrue(b'no-store' in head and b'content-security-policy:' in head)
            if status == 403 or path.endswith('api/inbounds/list'):
                self.assertTrue(b'content-length: 0' in head)
            else:
                self.assertTrue(b'content-type: ' + (b'application/json' if ajax else b'text/html') in head)
            return body

        def scripts(body):
            return re.findall(rb'<script[^>]+src="([^"]+)"', body)
        def anonymous():
            for path in ('panel/', 'panel/inbounds'):
                self.assertTrue(scripts(fetch(base+path, 200)) == login)
            self.assertIs(json.loads(fetch(base+'panel/', 401, True))['success'], False)
            self.assertFalse(fetch(base+'panel/api/inbounds/list', 401, True))
        for protocol in ('--http1.1', '--http2'):
            with self.subTest(protocol=protocol), tempfile.TemporaryDirectory(dir=self.root) as directory:
                jar = Path(directory)/'cookies'
                jar.touch(mode=0o600)
                login = scripts(fetch(base, 200))
                self.assertTrue(login)
                anonymous()
                api = helper('amneziawg').Panel(base, 'integration', self.auth, directory, [*options, protocol])
                protected = scripts(fetch(base+'panel/inbounds', 200))
                self.assertTrue(protected and protected != login)
                iid = api.request('panel/api/inbounds/list')['obj'][0]['id']
                email = 'csrf-check' + protocol
                action = 'panel/api/clients/add'
                payload = {'client': {'email': email, 'enable': True}, 'inboundIds': [iid]}
                def count():
                    return sum(row['email'] == email for row in api.request('panel/api/clients/list')['obj'])
                rejected = fetch(base+action, 403, True, json.dumps(payload).encode())
                self.assertFalse(rejected)
                self.assertEqual(count(), 0)
                api.token = api.request('csrf-token')['obj']
                api.request(action, payload)
                self.assertEqual(count(), 1)
                api.request('logout', {})
                anonymous()
                api = helper('amneziawg').Panel(base, 'integration', self.auth, directory, [*options, protocol])
                self.assertTrue(scripts(fetch(base+'panel/inbounds', 200)) == protected)
                self.assertEqual(count(), 1)
                api.request('logout', {})
        stop(server)
        for protocol in ('--http1.1', '--http2'):
            for path in (base.rstrip('/'), base, base+'panel/'):
                body = fetch(path, 404)
                self.assertFalse(any(value in body for value in (b'127.0.0.1', b'Bad Gateway', b'upstream')))

    def test_single_bootstrap_real_login_and_logout(self):
        from test_integrated_features import helper
        panel=helper('amneziawg')
        self.nginx_config()
        env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),
             'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')}
        server=self.launch([self.xui],'bootstrap-panel',env)
        self.ready(server,('127.0.0.1',self.backends['panel']))
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            options=['--cacert',str(self.cert),'--resolve',f'deploy.example:{self.public}:127.0.0.1']
            base=f'https://deploy.example:{self.public}/panel/'
            with self.assertRaises(ValueError):
                panel.Panel(base,'integration',self.auth+'-wrong',directory,options)
            api=panel.Panel(base,'integration',self.auth,directory,options)
            api.request('panel/api/inbounds/list')
            cookie=api.cookie.read_text()
            self.assertTrue(any('\t/panel/\tTRUE\t' in line and '\t3x-ui\t' in line
                                for line in cookie.splitlines()),'Expected HTTPS panel-scoped session')
            def status(path, cookies=False):
                return subprocess.check_output(['curl','-q','-sS','--noproxy','*',*options,
                    '--cookie',str(api.cookie) if cookies else '', '--cookie-jar',str(api.cookie) if cookies else '/dev/null',
                    '--max-time','10','-o','/dev/null','-w','%{http_code}',
                    f'https://deploy.example:{self.public}'+path],timeout=15)
            self.assertEqual(status('/diagnostics/api/st/ping'),b'404')
            self.assertEqual(status('/panel/diag',True),b'302')
            self.assertTrue('\tdiag_key\t' in api.cookie.read_text(),'Panel SSO did not issue diagnostics cookie')
            self.assertEqual(status('/diagnostics/api/st/ping',True),b'200')
            api.request('logout',{})
            with self.assertRaises(ValueError): api.request('panel/api/inbounds/list')
        # Actual Linux listeners, not merely persisted webListen text.
        table=subprocess.check_output(['ss','-H','-ltnp'],text=True,timeout=5)
        listeners=[line.split()[3] for line in table.splitlines() if f'pid={server.pid},' in line]
        self.assertIn(f'127.0.0.1:{self.backends["panel"]}',listeners)
        self.assertTrue(all(address.startswith('127.0.0.1:') for address in listeners))
        # Upstream setting can exit 0 after rejecting an empty password. A fresh
        # bootstrap must still fail rather than accepting the default account.
        broken=self.root/'invalid-bootstrap'; broken.mkdir()
        initial=installer_function('_panel_initial_config').replace('/usr/local/x-ui/x-ui',shlex.quote(str(self.xui)))
        result=subprocess.run(['bash','-u','-c','msg_err() { echo "$*" >&2; };\n'+initial+'\n_panel_initial_config'],
            env={**env,'XUI_DB_FOLDER':str(broken),'XUIDB':str(broken/'x-ui.db'),
                 'config_username':'integration','config_password':'','panel_port':str(self.backends['panel']),
                 'panel_path':'panel'},capture_output=True,timeout=30)
        self.assertNotEqual(result.returncode,0,'Rejected bootstrap must not report success')

    def test_vision_deploy_hook_waits_for_delayed_xray(self):
        from certificate_fixtures import certificates, function, relocate
        from test_integrated_features import helper
        self.vision_module = helper('vision')
        self.vision_port, fallback = port(self.allocated_ports), port(self.allocated_ports)
        certificates(self.root, extra=('vision.example',))
        lineage = self.root/'etc/letsencrypt/live/vision.example'
        cover = self.root/'vision-site'; cover.mkdir(); (cover/'index.html').write_text('vision-cover')
        self.vision_site = self.vision_module.fallback_config('vision.example', fallback, str(cover))
        self.nginx_config()
        inbound = self.vision_module.inbound('vision.example', self.vision_port, fallback,
            str(lineage/'fullchain.pem'), str(lineage/'privkey.pem'))
        config = self.validate({'inbounds': [inbound], 'outbounds': [{'protocol': 'freedom'}]}, 'hook-vision')
        backup = (ROOT/'assets/backup/x-ui-backup.sh').read_text()
        self.assertEqual(function('render_vision_hook'), function('render_vision_hook', backup))
        generator = relocate(function('render_vision_hook'), self.root)
        body = subprocess.check_output(['bash', '-c', generator+'\nrender_vision_hook vision.example'], text=True)
        # Historical entry name stays for the workflow. Prove immediate cert
        # application with real Xray/TLS; fallback HTTP is no longer a hook gate.
        current = self.launch([self.xray,'run','-c',config],'hook-before')
        self.ready(current,('127.0.0.1',self.vision_port))
        def served_serial():
            context=ssl.create_default_context(cafile=str(lineage/'fullchain.pem'))
            with socket.create_connection(('127.0.0.1',self.public),timeout=5) as raw:
                with context.wrap_socket(raw,server_hostname='vision.example') as connection:
                    return connection.getpeercert()['serialNumber']
        before=served_serial()
        trigger, pidfile = self.root/'restart', self.root/'service-pid'
        pidfile.write_text(str(current.pid))
        certificates(self.root, extra=('vision.example',))
        failures = []
        def restart():
            try:
                deadline = time.monotonic()+10
                while not trigger.exists():
                    if time.monotonic() >= deadline: raise RuntimeError('Hook did not restart its service')
                    time.sleep(.01)
                stop(current)
                process = self.launch([self.xray,'run','-c',config], 'hook-after')
                self.ready(process,('127.0.0.1',self.vision_port))
                pidfile.write_text(str(process.pid))
            except Exception as error:
                failures.append(type(error).__name__)
        worker = threading.Thread(target=restart, daemon=True); worker.start()
        mapping = '''systemctl() {
    if [[ "$*" == 'try-restart x-ui' ]]; then
        old=$(cat "$PIDFILE")
        touch "$TRIGGER"
        for attempt in {1..1000}; do [[ "$(cat "$PIDFILE")" == "$old" ]] || return 0; sleep .01; done
        return 1
    fi
    [[ "$*" == 'is-active --quiet x-ui' ]] && kill -0 "$(cat "$PIDFILE")"
}
curl() { echo 'Unexpected fallback probe' >&2; return 35; }
'''
        env = {**os.environ, 'TRIGGER': str(trigger), 'PIDFILE': str(pidfile),
               'RENEWED_LINEAGE': str(lineage)}
        result = subprocess.run(['bash', '-c', mapping+body], env=env, capture_output=True, text=True, timeout=18)
        worker.join(timeout=2)
        self.assertFalse(worker.is_alive()); self.assertEqual(failures, [])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(served_serial(),before,'Restarted Xray must serve the new certificate')
        self.assertNotIn('Unexpected fallback probe',result.stderr)
        # Wrong-domain certificate/key pair must fail before touching a service.
        shutil.copyfile(self.cert,lineage/'fullchain.pem');shutil.copyfile(self.key,lineage/'privkey.pem')
        result = subprocess.run(['bash', '-c', 'systemctl() { echo unexpected-service >&2; return 0; };\n'+body],
            env=env,capture_output=True,text=True,timeout=18)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('unexpected-service',result.stderr)
        self.passed.append('Vision deploy-hook real Xray / renewed TLS serial')

    def test_xhttp_cdn_disabled_native_exports_and_get_cookie_transport(self):
        from test_integrated_features import helper
        cdn, awg, client = helper('xhttp-cdn'), helper('amneziawg'), helper('client')
        local_port=port(self.allocated_ports); path='/Independent12345/cookie'
        snippets=self.root/'optional'; snippets.mkdir()
        self.optional_snippets=f'include {snippets}/*.conf;'
        self.http_access_log=str(self.root/'cdn-access.log')
        with sqlite3.connect(self.root/'db/x-ui.db') as db:
            db.execute("UPDATE inbounds SET enable=0 WHERE protocol='trojan' OR json_extract(stream_settings,'$.network')='ws'")
            for key,value in {'subURI':f'https://deploy.example:{self.public}/subscription/',
                              'subJsonURI':f'https://deploy.example:{self.public}/jsonsub/',
                              'subClashEnable':'true', 'subClashAutoDetect':'true'}.items():
                if not db.execute('UPDATE settings SET value=? WHERE key=?',(value,key)).rowcount:
                    db.execute('INSERT INTO settings (key,value) VALUES (?,?)',(key,value))
        self.nginx_config()
        env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')}
        server=self.launch([self.xui],'cdn-panel',env)
        self.ready(server,('127.0.0.1',self.backends['panel']))
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            api=awg.Panel(f'https://deploy.example:{self.public}/panel/','integration',self.auth,directory,
                          ['--cacert',str(self.cert),'--resolve',f'deploy.example:{self.public}:127.0.0.1'])
            def production_run(*args):
                if args==('nginx','-t'):
                    args=(self.nginx,'-t','-p',str(self.root)+'/', '-c',str(self.root/'nginx.conf'))
                elif args==('systemctl','reload','nginx'):
                    args=(self.nginx,'-s','reload','-p',str(self.root)+'/', '-c',str(self.root/'nginx.conf'))
                subprocess.run(args,check=True,capture_output=True,timeout=30)
            with patch.object(cdn,'run',side_effect=production_run):
                self.assertEqual(cdn.configure(api,'deploy.example',local_port,path,'🇫🇮',snippets/'xhttp-cdn.conf'),'configured')
            rows=api.request('panel/api/inbounds/list')['obj']
            self.assertEqual(len(rows),6)
            row=next(r for r in rows if r['port']==local_port)
            self.assertIs(row['enable'],False);self.assertEqual(row['remark'],'🇫🇮 xhttp CDN')
            settings=client.object_value(row['settings'])
            self.assertEqual(row['streamSettings'],cdn.inbound(local_port,path,'🇫🇮',settings)['streamSettings'])
            encryption=settings['encryption']
            self.assertTrue('.native.' in encryption and '.native.' in settings['decryption'],
                            'Generated encryption must use native mode')
            self.assertEqual(settings['clients'],[])
            sniffing=json.loads(row['sniffing']) if isinstance(row['sniffing'],str) else row['sniffing']
            self.assertEqual(sniffing,dict(enabled=True,destOverride=['http','tls','quic','fakedns'],routeOnly=False))
            with sqlite3.connect(self.root/'db/x-ui.db') as db:
                host=db.execute('SELECT address,port,security,fingerprint,alpn,sni,host_header,group_id FROM hosts WHERE inbound_id=?',(row['id'],)).fetchone()
                self.assertEqual(host[:7],('deploy.example',443,'tls','firefox','[]','deploy.example',''))
                self.assertRegex(host[7],r'^[a-z0-9]{16}$')
            initial=client.create(api)
            raw=client.decode_subscription(client.fetch(api,initial['url']))
            self.assertFalse(any(parse_qs(urlsplit(link).query).get('path')==[path] for link in raw))
            disabled_json=json.loads(client.fetch(api,f'https://deploy.example:{self.public}/jsonsub/'+initial['subId']))
            self.assertFalse(any(o.get('streamSettings',{}).get('xhttpSettings',{}).get('path')==path
                                 for config in disabled_json for o in config.get('outbounds',[])))
            disabled_clash=client.fetch(api,initial['url']+'?provider=1',user_agent='Clash')
            self.assertNotIn(path.encode(),disabled_clash)
            record=api.request('panel/api/clients/get/'+initial['email'])['obj']
            self.assertNotIn(row['id'],record['inboundIds'])
            # Simulate the user's explicit panel actions, not installer attachment logic.
            api.request('panel/api/inbounds/setEnable/'+str(row['id']),{'enable':True})
            api.request('panel/api/clients/'+initial['email']+'/attach',{'inboundIds':[row['id']]})
            api.request('panel/api/server/restartXrayService',{})
            self.ready(server,('127.0.0.1',local_port))
            links=client.decode_subscription(client.fetch(api,initial['url']))
            link=next(link for link in links if parse_qs(urlsplit(link).query).get('path')==[path])
            query=parse_qs(urlsplit(link).query)
            self.assertEqual(query['sni'],['deploy.example']);self.assertEqual(query['fp'],['firefox'])
            self.assertTrue(query.get('encryption') == [encryption], 'RAW encryption mismatch')
            self.assertEqual(query['flow'],['xtls-rprx-vision'])
            clash=client.fetch(api,initial['url']+'?provider=1',user_agent='Clash').decode()
            self.assertTrue(encryption in clash, 'Clash encryption mismatch')
            self.assertIn('xtls-rprx-vision',clash)
            self.assertIn(path,clash)
            extra=json.loads(query['extra'][0])
            self.assertNotIn('xmux',extra)
            for key in ('mode','uplinkHTTPMethod','uplinkDataPlacement','uplinkDataKey','scMaxEachPostBytes',
                        'xPaddingBytes','xPaddingObfsMode','xPaddingKey','xPaddingHeader','xPaddingPlacement','xPaddingMethod'):
                self.assertEqual(extra[key],cdn.PARAMETERS[key])
            configs=json.loads(client.fetch(api,f'https://deploy.example:{self.public}/jsonsub/'+initial['subId']))
            outgoing=next(o for config in configs for o in config.get('outbounds',[]) if
                          o.get('streamSettings',{}).get('xhttpSettings',{}).get('path')==path)
            self.assertNotIn('xmux',outgoing['streamSettings']['xhttpSettings'])
            for key in extra:
                if key in cdn.PARAMETERS:
                    self.assertEqual(outgoing['streamSettings']['xhttpSettings'][key],cdn.PARAMETERS[key])
            destination=outgoing['settings']['servers'][0] if 'servers' in outgoing['settings'] else outgoing['settings']
            user=destination.get('users',[destination])[0]
            self.assertTrue(user.get('encryption') == encryption, 'JSON encryption mismatch')
            self.assertEqual(user['flow'],'xtls-rprx-vision')
            self.assertEqual((destination['address'],destination['port']),('deploy.example',443))
            destination.update(address='127.0.0.1',port=self.public)
            outgoing['streamSettings']['tlsSettings'].update(serverName='deploy.example',allowInsecure=False,
                       certificates=[{'certificateFile':str(self.cert),'usage':'verify'}])
            socks=port(self.allocated_ports)
            config=dict(inbounds=[dict(listen='127.0.0.1',port=socks,protocol='socks',settings=dict(udp=False))],outbounds=[outgoing])
            process=self.launch([self.xray,'run','-c',self.validate(config,'cdn-client')],'cdn-client')
            self.ready(process,('127.0.0.1',socks))
            with self.saturated_cover():
                transfer=subprocess.run(['curl','-fsS','--noproxy','','--socks5-hostname',f'127.0.0.1:{socks}',
                    '--max-time','20',f'http://127.0.0.1:{self.origin.server_port}/cdn-get-cookie'],capture_output=True,timeout=25)
            self.assertEqual(transfer.returncode,0,'Real packet-up GET/cookie transfer failed')
            self.assertEqual(transfer.stdout,self.marker.encode())
            stop(process)
            another=client.create(api)
            client.validate_credentials(client.active_inbounds(api),another['email'])
            self.assertIn(row['id'],api.request('panel/api/clients/get/'+another['email'])['obj']['inboundIds'])
            code=subprocess.check_output(['curl','-q','-sS','--noproxy','*',*api.options,'--max-time','10',
                 '-o','/dev/null','-w','%{http_code}',f'https://deploy.example:{self.public}'+path],timeout=15)
            self.assertEqual(code,b'307')
            access=(self.root/'cdn-access.log').read_text()
            self.assertIn('/panel/',access,'Control requests must still reach the normal nginx access log')
            self.assertNotIn(path,access,'Managed CDN base/packet-up requests leaked to the normal access log')
        self.passed.append('CDN packet-up / native RAW extra / JSON / nginx GET-cookie')

    def test_native_xray_and_initial_client_on_both_installer_layouts(self):
        from test_integrated_features import helper

        client, session = helper('client'), helper('amneziawg')
        dbdir, bindir = self.root/'db', self.root/'bin'
        env = {**os.environ, 'XUI_DB_FOLDER':str(dbdir), 'XUI_BIN_FOLDER':str(bindir),
               'XUI_LOG_FOLDER':str(self.root/'logs')}
        core = {'reality', 'xhttp', 'hysteria2'}
        pair = {'ws', 'trojan-grpc'}
        for choice in ('y', 'n'):
            with self.subTest(ws_grpc=choice):
                rows, _ = seed(INSTALL_WS_GRPC=choice)
                self.assertEqual(set(rows), core | pair if choice == 'y' else core)
                with sqlite3.connect(dbdir/'x-ui.db') as db:
                    db.execute('DELETE FROM client_inbounds')
                    db.execute('DELETE FROM clients')
                    for name, row in self.rows.items():
                        if name in rows:
                            db.execute('UPDATE inbounds SET enable=? WHERE id=?', (rows[name]['enable'], row['id']))
                        else:
                            db.execute('DELETE FROM hosts WHERE inbound_id=?', (row['id'],))
                            db.execute('DELETE FROM inbounds WHERE id=?', (row['id'],))
                    for key, path in (('subURI', 'subscription'), ('subJsonURI', 'jsonsub')):
                        db.execute('UPDATE settings SET value=? WHERE key=?',
                                   (f'https://deploy.example:{self.public}/{path}/', key))
                nginx = self.nginx_config(choice)
                panel = self.launch([self.xui], f'initial-client-{choice}', env)
                try:
                    self.ready(panel, ('127.0.0.1', self.backends['panel']))
                    if choice == 'y':
                        for name in pair:
                            self.ready(panel, ('127.0.0.1', self.backends[name]))
                        config = json.loads((bindir/'config.json').read_text())
                        paired = {item['port']: item for item in config['inbounds']
                                  if item.get('streamSettings', {}).get('network') in ('ws', 'grpc')}
                        self.assertEqual(set(paired), {self.backends[name] for name in pair})
                        self.assertTrue(all(item['listen'] == '127.0.0.1' and not item['settings'].get('clients')
                                            for item in paired.values()))
                        self.validate(config, 'enabled-pair-before-client')
                        listener_table = subprocess.check_output(['ss', '-H', '-ltnp'], text=True, timeout=5)
                        for number in paired:
                            listeners = [line for line in listener_table.splitlines()
                                         if line.split()[3].rsplit(':', 1)[-1] == str(number)]
                            self.assertEqual([line.split()[3] for line in listeners], [f'127.0.0.1:{number}'])
                            xray_pid = re.search(r'pid=(\d+)', listeners[0])[1]
                            self.assertEqual(Path(f'/proc/{xray_pid}/exe').readlink(), bindir/self.xray.name)
                    with tempfile.TemporaryDirectory(dir=self.root) as directory:
                        api = session.Panel(f'https://deploy.example:{self.public}/panel/', 'integration', self.auth,
                                            directory, ['--cacert', str(self.cert),
                                                        '--resolve', f'deploy.example:{self.public}:127.0.0.1'])
                        result = client.create(api)
                        record = api.request('panel/api/clients/get/'+result['email'])['obj']
                        self.assertEqual(set(record['inboundIds']), {self.rows[name]['id'] for name in rows})
                finally:
                    stop(panel)
                    stop(nginx)
                    self.release_subscription_socket()

    def start_restore_proxy(self):
        clash = self.root / 'clash.yaml.tpl'
        clash.write_text((ROOT / 'assets/clash/clash.yaml').read_text()
                         .replace('${DOMAIN}', f'deploy.example:{self.public}').replace('${SUB_PATH}', 'subscription'))
        backend = self.root / 'mtr.py'
        backend.write_text((ROOT / 'assets/diagnostics/mtr-backend.py').read_text()
                           .replace('/var/www/subpage/clash.yaml.tpl', str(clash)))
        daemon = self.launch([sys.executable, str(backend), '--port', str(self.backends['api'])], 'restore-mihomo')
        self.ready(daemon, ('127.0.0.1', self.backends['api']))
        self.nginx_config()

    def test_single_reality_client_import_and_initial_subscription(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from unittest.mock import mock_open
        from test_client_restore import restore, reader, session, archive_client
        origin = f'https://deploy.example:{self.public}'
        paths = {'subPath': '/subscription/', 'subJsonPath': '/jsonsub/'}
        self.start_restore_proxy()
        with sqlite3.connect(self.root/'db/x-ui.db') as db:
            db.execute("UPDATE inbounds SET enable=0 WHERE json_extract(stream_settings,'$.security') IS NOT 'reality'")
            for key, value in paths.items():
                db.execute('UPDATE settings SET value=? WHERE key=?', (origin + value, key.replace('Path', 'URI')))
        env = {**os.environ, 'XUI_DB_FOLDER': str(self.root/'db'), 'XUI_BIN_FOLDER': str(self.root/'bin'),
               'XUI_LOG_FOLDER': str(self.root/'logs')}
        server = self.launch([self.xui], 'single-reality', env)
        self.ready(server, ('127.0.0.1', self.backends['sub']))
        panel = session.Panel(origin+'/panel/', 'integration', self.auth, self.root,
                              ['--cacert', str(self.cert), '--resolve', f'deploy.example:{self.public}:127.0.0.1'])
        rows = reader.active_inbounds(panel)
        self.assertEqual(len(rows), 1)
        self.assertEqual(reader.object_value(rows[0]['streamSettings'])['security'], 'reality')
        before = panel.request('panel/api/clients/list')['obj']
        client = archive_client('single', 'single-fixture', id=str(uuid.uuid4()), flow='xtls-rprx-vision')
        with patch.object(panel, 'request', wraps=panel.request) as requests, \
                patch.object(reader, 'read_backup_clients', return_value={**paths, 'clients': [client]}), \
                patch.object(restore, 'open', mock_open(), create=True), \
                patch.object(restore.getpass, 'getpass', return_value='fixture'), \
                patch.object(session, 'Panel', return_value=panel), \
                patch.multiple(restore, DB=Path('db/x-ui.db'), INCLUDES=Path('shared.conf'),
                               CLASH=Path('clash.yaml.tpl')), \
                patch.object(restore, 'managed_origin', return_value=origin), redirect_stdout(StringIO()) as out:
            result = restore.restore(self.root, reader, session, None, None, self.root, False)
            self.assertEqual(sum(c.args[0].endswith('/clients/import') for c in requests.call_args_list), 1)
            raw = reader.decode_subscription(reader.fetch(panel, origin + paths['subPath'] + client['client']['subId']))
            self.assertEqual(len(raw), 1)
            link = urlsplit(raw[0])
            self.assertTrue(link.username == client['client']['id'])
            config = json.loads(reader.fetch(panel, origin + paths['subJsonPath'] + client['client']['subId']))
            self.assertTrue(isinstance(config, dict))
            self.validate(config, 'single-reality-json')
            with self.subTest(operation='import'):
                self.assertEqual(out.getvalue().splitlines()[0].strip(), 'SUCCESS')
                self.assertEqual(result, 0)
            with self.subTest(operation='first client'):
                reader.create(panel)
            self.assertEqual(sum(c.args[0].endswith('/clients/add') for c in requests.call_args_list), 1)
            after = panel.request('panel/api/clients/list')['obj']
            self.assertEqual(len(after), len(before) + 2)
            self.assertEqual(len({c['subId'] for c in after}), len(after))
            self.assertEqual(len({c['email'] for c in after}), len(after))

    def test_restore_clients_official_import_and_subscriptions(self):
        import hmac
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
        from test_client_restore import restore, reader, session, archive_client
        origin = f'https://deploy.example:{self.public}'
        previous = {'subPath': '/subscription/', 'subJsonPath': '/jsonsub/',
                    'subURI': origin + '/subscription/', 'subJsonURI': origin + '/jsonsub/'}
        archived = {'subPath': '/restored/raw/', 'subJsonPath': '/restored/json/'}
        self.start_restore_proxy()
        db_path = self.root / 'db/x-ui.db'
        otp_secret = os.urandom(20)
        with sqlite3.connect(db_path) as db:
            for key, value in previous.items():
                db.execute('UPDATE settings SET value=? WHERE key=?', (value, key))
            db.execute("INSERT INTO clients(email,sub_id,uuid,enable,limit_hwid) VALUES ('orphan','kept',?,1,7)",
                       (str(uuid.uuid4()),))
            db.executemany('INSERT INTO settings(key,value) VALUES (?,?)',
                           [('twoFactorEnable', 'true'), ('twoFactorToken', base64.b32encode(otp_secret).decode())])
        env = {**os.environ, 'XUI_DB_FOLDER': str(db_path.parent), 'XUI_BIN_FOLDER': str(self.root/'bin'),
               'XUI_LOG_FOLDER': str(self.root/'logs')}
        panel_process = self.launch([self.xui], 'restore-panel', env)
        self.ready(panel_process, ('127.0.0.1', self.backends['panel']))

        def config_test(candidate, live):
            config = self.root / 'candidate.conf'
            config.write_text((self.root/'nginx.conf').read_text().replace(str(live), str(candidate)))
            subprocess.run([self.nginx, '-t', '-p', str(self.root)+'/', '-c', str(config)],
                           check=True, capture_output=True, timeout=15)

        def command(*args):
            nonlocal panel_process
            if args == ('systemctl', 'stop', 'x-ui'):
                stop(panel_process)
                self.release_subscription_socket()
            elif args == ('systemctl', 'start', 'x-ui'):
                panel_process = self.launch([self.xui], 'restore-panel-after-paths', env)
                self.ready(panel_process, ('127.0.0.1', self.backends['panel']))
                self.ready(panel_process, ('127.0.0.1', self.backends['sub']))
            else:
                self.assertEqual(args, ('systemctl', 'reload', 'nginx'))
                subprocess.run([self.nginx, '-s', 'reload', '-p', str(self.root)+'/',
                                '-c', str(self.root/'nginx.conf')], check=True, capture_output=True, timeout=15)

        def two_factor():
            counter = int(time.time() // 30).to_bytes(8, 'big')
            digest = hmac.digest(otp_secret, counter, 'sha1')
            offset = digest[-1] & 15
            return f"{(int.from_bytes(digest[offset:offset+4], 'big') & 0x7fffffff) % 1000000:06d}"

        with tempfile.TemporaryDirectory(dir=self.root) as credentials:
            panel = session.Panel(origin+'/panel/', 'integration', self.auth, credentials,
                                  ['--cacert', str(self.cert), '--resolve', f'deploy.example:{self.public}:127.0.0.1'],
                                  two_factor=two_factor)
            awg = panel.create('deploy.example', port(self.allocated_ports, udp=True))
            before = panel.request('panel/api/clients/list')['obj']
            retained = next(row for row in before if row['email'] == 'orphan')
            self.assertFalse(retained['inboundIds'])
            rows = reader.active_inbounds(panel)
            self.assertEqual({row['protocol'] for row in rows}, {'vless', 'trojan', 'hysteria', 'amneziawg'})
            self.assertIn(awg['id'], [row['id'] for row in rows])
            key = X25519PrivateKey.generate()
            keys = dict(privateKey=base64.b64encode(key.private_bytes_raw()).decode(),
                        publicKey=base64.b64encode(key.public_key().public_bytes_raw()).decode(),
                        preSharedKey=base64.b64encode(os.urandom(32)).decode())
            archived_clients = [
                archive_client('ORPHAN ', 'kept', limitHwid=1),
                {**archive_client('restored-active', 'archive-id', id=str(uuid.uuid4()),
                                  password=os.urandom(16).hex(), auth=os.urandom(16).hex(),
                                  flow='xtls-rprx-vision', expiryTime=int(time.time() * 1000) + 3600000,
                                  allowedIPs=['192.0.2.7/32'], totalGB=10000, limitIp=2, **keys),
                 'traffic': {'up': 120, 'down': 180, 'resetCount': 2, 'lastOnline': 456, 'lastSubFetch': 789}},
                archive_client('restored-disabled', 'second-archive-id', enable=False, limitHwid=2),
            ]
            pending, skipped = restore.plan_import(archived_clients, before, rows)
            self.assertEqual(skipped, [('ORPHAN', 'email already present')])
            settings = restore.panel_settings(panel)
            self.assertEqual(reader.fetch(panel, origin+'/subscription/missing', with_status=True)[0], 404)
            self.assertEqual(reader.fetch(panel, previous['subURI'] + 'fixture', with_status=True)[0], 200)
            (self.root/'var/lib').mkdir(parents=True)
            with patch.multiple(restore, DB=Path('db/x-ui.db'), INCLUDES=Path('shared.conf'),
                                CLASH=Path('clash.yaml.tpl')), \
                    patch.object(restore, 'candidate_nginx', side_effect=config_test), \
                    patch.object(restore, 'run', side_effect=command), \
                    patch.object(restore, 'service_active',
                                 side_effect=lambda name: name == 'nginx' or panel_process.poll() is None):
                # The manager tests inject SIGKILL. Here stop the actual panel
                # at both boundaries and probe public subscriptions before login.
                class AbruptExit(BaseException):
                    pass
                def files():
                    return [(p.read_bytes(), p.stat().st_mode) for p in (self.root/restore.INCLUDES,
                                                                         self.root/restore.CLASH)]
                original = files()
                write = restore.atomic_write
                expected = Counter(map(reader.link_identity, reader.decode_subscription(self.raw)))
                for cut in ('database', 'file'):
                    def interrupt(*args):
                        if cut == 'file':
                            write(*args)
                        raise AbruptExit
                    with patch.object(restore, 'atomic_write', interrupt), self.assertRaises(AbruptExit):
                        restore.apply_paths(self.root, reader, panel, origin, archived, previous, settings, before)
                    self.assertIsNotNone(panel_process.poll())
                    self.assertEqual(restore.recover_paths(self.root), [])
                    self.assertIsNone(panel_process.poll())
                    self.assertTrue(files() == original)
                    self.assertTrue(restore.stored_paths(restore.local_settings(self.root)) == previous)
                    with sqlite3.connect(db_path) as db:
                        self.assertEqual(db.execute('PRAGMA quick_check').fetchall(), [('ok',)])
                        self.assertEqual(db.execute('SELECT count(*) FROM clients').fetchone()[0], len(before))
                    raw = previous['subURI'] + 'fixture'
                    provider = raw + '?provider=1'
                    self.assertTrue(restore.has_provider(reader.fetch(panel, raw, user_agent='mihomo'), provider))
                    for status, body in (reader.fetch(panel, raw, with_status=True),
                                         reader.fetch(panel, provider, user_agent='mihomo', with_status=True)):
                        self.assertEqual(status, 200, cut)
                        self.assertTrue(Counter(map(reader.link_identity, reader.decode_subscription(body))) == expected)
                    configs = reader.fetch(panel, previous['subJsonURI'] + 'fixture')
                    self.assertTrue(reader.json_endpoints(configs) == reader.json_endpoints(json.dumps(self.json_subscription)))
                panel = session.Panel(origin+'/panel/', 'integration', self.auth, credentials,
                                      ['--cacert', str(self.cert), '--resolve', f'deploy.example:{self.public}:127.0.0.1'],
                                      two_factor=two_factor)
                self.assertEqual(restore.apply_paths(self.root, reader, panel, origin, archived, previous,
                                                     settings, before), ('applied', [], None))
            full, incomplete, issues = restore.import_clients(reader, session.PanelRejected, panel, pending, skipped)
            self.assertEqual(incomplete, [])
            self.assertEqual(issues, [])
            self.assertEqual(len(full), 2)
            restored = next(record for record, _ in full if record['email'] == 'restored-active')
            self.assertEqual(restored['traffic']['lastSubFetch'], 789)
            self.assertEqual(restore.verify_subscriptions(reader, panel, origin, archived, settings, full), 'verified')
            after = panel.request('panel/api/clients/list')['obj']
            self.assertTrue(next(row for row in after if row['email'] == 'orphan') == retained)
            self.assertFalse(restore.plan_import(archived_clients, after, rows)[0])
            self.assertNotEqual(reader.fetch(panel, origin+'/subscription/archive-id', with_status=True)[0], 200)
        self.passed.append('Client restore API/HTTPS')

    def test_vision_and_initial_client_official_api(self):
        from test_integrated_features import helper
        client, awg, self.vision_module = helper('client'), helper('amneziawg'), helper('vision')
        self.http_access_log = str(self.root/'http-access.log')
        self.vision_port, fallback = port(self.allocated_ports), port(self.allocated_ports)
        vision_cert, vision_key = self.root/'vision.pem', self.root/'vision.key'
        subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-days','1',
                        '-subj','/CN=vision.example','-addext','subjectAltName=DNS:vision.example',
                        '-out',vision_cert,'-keyout',vision_key],check=True,capture_output=True,timeout=20)
        self.vision_module.certificate('vision.example', vision_cert, vision_key)
        cover_root = self.root/'vision-site'; cover_root.mkdir(); (cover_root/'index.html').write_text('vision-cover')
        self.vision_site = self.vision_module.fallback_config('vision.example', fallback, str(cover_root))
        self.vision_site = self.vision_site.replace('    server_tokens off;',
            f'    access_log {self.root}/vision-access.log;\n    server_tokens off;')
        self.vision_artifacts = (self.root/'vision-stream.conf', self.root/'vision.conf', self.root/'enabled/vision.conf')
        self.vision_artifacts[2].parent.mkdir()
        # The real child starts asynchronously. Widen its startup window so
        # readiness is tested reliably, rather than depending on runner speed.
        core = self.root/'bin'/self.xray.name
        core.rename(core.with_suffix('.real'))
        core.write_text('#!/bin/sh\ncase "$1" in -c|run) sleep 1.2;; esac\nexec '+shlex.quote(str(core.with_suffix('.real')))+' "$@"\n')
        core.chmod(0o755)
        with sqlite3.connect(self.root/'db/x-ui.db') as db:
            db.execute("UPDATE inbounds SET enable=0 WHERE protocol='trojan' OR json_extract(stream_settings,'$.network')='ws'")
            for key, value in {'subURI':f'https://deploy.example:{self.public}/subscription/',
                               'subJsonURI':f'https://deploy.example:{self.public}/jsonsub/'}.items():
                db.execute('UPDATE settings SET value=? WHERE key=?', (value,key))
        self.nginx_config()
        env = {**os.environ, 'XUI_DB_FOLDER':str(self.root/'db'), 'XUI_BIN_FOLDER':str(self.root/'bin'), 'XUI_LOG_FOLDER':str(self.root/'logs')}
        server = self.launch([self.xui], 'vision-panel', env)
        self.ready(server, ('127.0.0.1', self.backends['panel']))
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            api = awg.Panel(f'https://deploy.example:{self.public}/panel/', 'integration', self.auth, directory,
                ['--cacert', str(self.cert), '--resolve', f'deploy.example:{self.public}:127.0.0.1'])
            # Distinguish CSRF rejection from invalid-body/API validation failure.
            before_csrf = api.request('panel/api/clients/list')['obj']
            active = api.request('panel/api/inbounds/list')['obj']
            for port_number in (self.backends['panel'], self.public):
                missing_csrf = subprocess.check_output(['curl','-q','-sS','--noproxy','*',*api.options,
                    '--resolve',f'deploy.example:{port_number}:127.0.0.1',
                    '--cookie',str(api.cookie),'--header','Content-Type: application/json','--data-binary','@-',
                    '--max-time','20','-o','/dev/null','-w','%{http_code}',
                    f'https://deploy.example:{port_number}/panel/panel/api/clients/add'],
                    input=json.dumps({'client':{'email':'csrf-negative','enable':True},'inboundIds':[active[0]['id']]}).encode(),timeout=25)
                self.assertEqual(missing_csrf,b'403')
            self.assertEqual(api.request('panel/api/clients/list')['obj'],before_csrf)
            wrong_trust = [True]
            def production_run(*args):
                # Private process/config paths and test CA replace host services;
                # nginx validation/reload and HTTPS still execute real binaries.
                if args[0] == 'unshare':
                    stream,live,sites,enabled=args[-4:]
                    config=self.root/'vision-candidate.conf'
                    config.write_text((self.root/'nginx.conf').read_text().replace(live,stream).replace(enabled+'/',sites+'/'))
                    args=(self.nginx,'-t','-p',str(self.root)+'/', '-c',str(config))
                elif args == ('nginx','-t'):
                    args=(self.nginx,'-t','-p',str(self.root)+'/', '-c',str(self.root/'nginx.conf'))
                elif args == ('systemctl','reload','nginx'):
                    args=(self.nginx,'-s','reload','-p',str(self.root)+'/', '-c',str(self.root/'nginx.conf'))
                elif args == ('systemctl','is-active','--quiet','x-ui'):
                    self.assertIsNone(server.poll()); return
                elif args[0]=='curl':
                    args=tuple(arg.replace('vision.example:443:',f'vision.example:{self.public}:')
                               .replace('https://vision.example/',f'https://vision.example:{self.public}/') for arg in args)
                    args+=('--cacert',str(self.cert if wrong_trust[0] else vision_cert))
                subprocess.run(args,check=True,capture_output=True,timeout=40)
            render_fallback=self.vision_module.fallback_config

            def private_fallback(*args, **kwargs):
                return render_fallback(*args, **kwargs).replace('/var/www/html/cover-vision',str(cover_root)).replace(
                    '    server_tokens off;',f'    access_log {self.root}/vision-access.log;\n    server_tokens off;')

            with patch.object(self.vision_module,'run',side_effect=production_run), \
                 patch.object(self.vision_module,'fallback_config',side_effect=private_fallback):
                original_stream=self.vision_artifacts[0].read_bytes()
                with self.assertRaises(self.vision_module.Failure) as failed:
                    self.vision_module.configure(api,'vision.example',self.vision_port,fallback,
                        *self.vision_artifacts,str(vision_cert),str(vision_key))
                self.assertEqual(failed.exception.status,'failed_rolled_back')
                self.assertIn('certificate verification failed',str(failed.exception))
                self.assertEqual(self.vision_artifacts[0].read_bytes(),original_stream)
                self.assertFalse(self.vision_artifacts[1].exists()); self.assertFalse(self.vision_artifacts[2].is_symlink())
                self.assertEqual({r['id'] for r in api.request('panel/api/inbounds/list')['obj']},{r['id'] for r in active})
                self.ready(server,('127.0.0.1',self.backends['reality']))
                for name in ('reality','xhttp'): self.client(name,server_log='vision-panel.log')
                print('REAL production Vision TLS failure / owned rollback / REALITY and XHTTP preserved: PASS',flush=True)
                wrong_trust[0]=False
                iid=self.vision_module.configure(api,'vision.example',self.vision_port,fallback,
                    *self.vision_artifacts,str(vision_cert),str(vision_key),flag='🇫🇮')
            domains=helper('domains');connect=socket.create_connection
            def domain_endpoint(address,*args,**kwargs):
                return connect(('127.0.0.1',self.public) if address==('127.0.0.1',443) else address,*args,**kwargs)
            with patch.object(domains.socket,'create_connection',side_effect=domain_endpoint):
                status,body=domains.Operation('unused','unused').request('vision.example','/',str(vision_cert))
            self.assertEqual(status,200)
            self.assertEqual(body,b'vision-cover')
            created = next(r for r in api.request('panel/api/inbounds/list')['obj'] if r['id']==iid)
            self.assertEqual(created['remark'],'🇫🇮 XTLS')
            stream = created['streamSettings']
            self.assertEqual(stream['network'], 'tcp')
            self.assertEqual(stream['security'], 'tls')
            self.assertIs(stream.get('tcpSettings', {}).get('acceptProxyProtocol'), True,
                          'Official API must persist tcpSettings.acceptProxyProtocol=true')
            with sqlite3.connect(self.root/'db/x-ui.db') as db:
                self.assertEqual(db.execute('SELECT remark FROM hosts WHERE inbound_id=?',(iid,)).fetchone()[0],'vision')
            self.assertTrue(self.vision_artifacts[2].is_symlink())
            print('REAL production Vision configure / nginx reload / delayed Xray readiness / trusted HTTPS: PASS',flush=True)
            awg_row = api.create('deploy.example', port(self.allocated_ports, udp=True))
            api.request('panel/api/server/restartXrayService', {})
            self.ready(server, ('127.0.0.1', self.vision_port))
            try:
                result = client.create(api)
            except Exception:
                # Non-secret diagnostics: compare routing with the native backend.
                latest = api.request('panel/api/clients/list')['obj'][-1]['subId']
                rec = api.request('panel/api/clients/list')['obj'][-1]
                actual_links = client.decode_subscription(client.fetch(api,f'https://deploy.example:{self.public}/subscription/'+latest))
                official_links = api.request('panel/api/clients/links/'+rec['email'])['obj']
                for label, values in (('subscription',actual_links), ('API',official_links)):
                    print(label+' link metadata: '+str([(urlsplit(link).scheme,urlsplit(link).hostname if not link.startswith('vpn://') else 'AWG',
                        sorted(parse_qs(urlsplit(link).query))) for link in values]),flush=True)
                for target, name in ((f'https://deploy.example:{self.public}/subscription/', 'nginx'),
                                     (f'https://deploy.example:{self.backends["sub"]}/subscription/', 'native')):
                    status = subprocess.check_output(['curl','-sS','--noproxy','*','--cacert',str(self.cert),
                        '--resolve',f'deploy.example:{urlsplit(target).port}:127.0.0.1', '-o','/dev/null','-w','%{http_code}',target+latest],timeout=20)
                    print(name+' subscription HTTP: '+status.decode(),flush=True)
                raise
            again = client.create(api, {'email':result['email'], 'subId':result['subId']})
            self.assertEqual(again['email'], result['email'])
            self.assertEqual(stat.S_IMODE((self.root/'db/x-ui.db').stat().st_mode),0o600)
            self.assertEqual(stat.S_IMODE((self.root/'bin/config.json').stat().st_mode),0o600)
            expected = client.active_inbounds(api)
            self.assertEqual(len(expected),5)
            record = api.request('panel/api/clients/get/'+result['email'])['obj']
            self.assertEqual(set(record['inboundIds']), {r['id'] for r in expected})
            for key in ('totalGB','expiryTime','limitIp','limitHwid','tgId'):
                self.assertEqual(record['client'][key],0,key)
            self.assertTrue(record['client']['enable']); self.assertRegex(record['client']['subId'],r'^[a-z0-9]{16}$')
            self.assertNotIn('ws', result['protocols']); self.assertNotIn('trojan-grpc', result['protocols'])
            links = client.decode_subscription(client.fetch(api,result['url']))
            vision_links = [link for link in links if urlsplit(link).hostname=='vision.example']
            self.assertEqual(len(vision_links),1)
            query = parse_qs(urlsplit(vision_links[0]).query)
            self.assertEqual(query['flow'],['xtls-rprx-vision']); self.assertEqual(query['security'],['tls'])
            self.assertIn(query.get('type',['tcp'])[0],('tcp','raw'))
            raw = api.request('panel/api/setting/defaultSettings',{})['obj']
            configs = json.loads(client.fetch(api,raw['subJsonURI']+result['subId']))
            core_profiles = set()
            for native in configs:
                for outgoing in native.get('outbounds',[]):
                    stream = outgoing.get('streamSettings',{})
                    name = ('reality' if stream.get('security')=='reality' else
                            'xhttp' if stream.get('network')=='xhttp' else
                            'hysteria2' if outgoing.get('protocol')=='hysteria' else None)
                    if name:
                        self.clients[name] = native; core_profiles.add(name)
                        if name=='xhttp':
                            vless = outgoing['settings']
                            vless = vless['servers'][0] if 'servers' in vless else vless
                            user = vless.get('users',[vless])[0]
                            self.assertFalse(user.get('flow'),'JSON XHTTP inherited Vision flow')
            self.assertEqual(core_profiles,{'reality','xhttp','hysteria2'})
            for name in sorted(core_profiles): self.client(name,server_log='vision-panel.log')
            vision_config = next(config for config in configs if any(
                o.get('streamSettings',{}).get('tlsSettings',{}).get('serverName')=='vision.example' for o in config.get('outbounds',[])))
            outbound = next(o for o in vision_config['outbounds'] if o['protocol']=='vless')
            settings = outbound['settings']; dest=settings['servers'][0] if 'servers' in settings else settings
            self.assertEqual((dest['address'],dest['port']),('vision.example',443))
            dest.update(address='127.0.0.1',port=self.public)
            outbound['streamSettings']['tlsSettings'].update(allowInsecure=False, certificates=[{'certificateFile':str(vision_cert),'usage':'verify'}])
            socks=port(self.allocated_ports)
            config={'inbounds':[{'listen':'127.0.0.1','port':socks,'protocol':'socks','settings':{'auth':'noauth'}}], 'outbounds':[outbound]}
            process=self.launch([self.xray,'run','-c',self.validate(config,'vision-client')],'vision-client')
            self.ready(process,('127.0.0.1',socks))
            with self.saturated_cover('vision.example',ca=vision_cert):
                delivered=subprocess.run(['curl','-fsS','--noproxy','','--socks5-hostname',f'127.0.0.1:{socks}',
                    '--connect-timeout','5','--max-time','15',f'http://127.0.0.1:{self.origin.server_port}/vision'],capture_output=True,text=True,timeout=20)
            self.assertEqual(delivered.returncode,0,delivered.stderr); self.assertEqual(delivered.stdout,self.marker)
            stop(process)
            # A wrong UUID must not carry a proxied request to the internal origin.
            bad = json.loads(json.dumps(config))
            bad_dest = bad['outbounds'][0]['settings']
            if 'servers' in bad_dest: bad_dest = bad_dest['servers'][0]
            if 'users' in bad_dest: bad_dest['users'][0]['id'] = str(uuid.uuid4())
            else: bad_dest['id'] = str(uuid.uuid4())
            bad_process = self.launch([self.xray,'run','-c',self.validate(bad,'vision-invalid-client')],'vision-invalid-client')
            self.ready(bad_process,('127.0.0.1',socks))
            denied = subprocess.run(['curl','-fsS','--noproxy','','--socks5-hostname',f'127.0.0.1:{socks}',
                '--connect-timeout','3','--max-time','5',f'http://127.0.0.1:{self.origin.server_port}/denied'],capture_output=True,timeout=10)
            self.assertNotEqual(denied.returncode,0); self.assertNotIn(self.marker.encode(),denied.stdout)
            stop(bad_process)
            # Import the official URI provider through real Mihomo, including TLS trust and flow.
            provider = self.root/'vision-provider.txt'
            provider.write_text(vision_links[0].replace('@vision.example:443',f'@vision.example:{self.public}'))
            mixed, control = port(self.allocated_ports), port(self.allocated_ports)
            mihomo_config = self.root/'vision-mihomo.yaml'
            mihomo_config.write_text(f'''mixed-port: {mixed}
external-controller: 127.0.0.1:{control}
bind-address: 127.0.0.1
hosts:
  vision.example: 127.0.0.1
tls:
  custom-certifactes:
    - {json.dumps(vision_cert.read_text())}
proxy-providers:
  sub:
    type: file
    path: {provider}
proxy-groups:
  - name: VPN
    type: select
    proxies: [DIRECT]
    use: [sub]
rules:
  - MATCH,VPN
''')
            mihomo = self.launch([self.mihomo,'-d',self.root,'-f',mihomo_config],'vision-mihomo')
            self.ready(mihomo,('127.0.0.1',control)); self.ready(mihomo,('127.0.0.1',mixed))
            # A direct option must never satisfy the Vision transfer assertion.
            from urllib.request import build_opener, ProxyHandler, Request
            from urllib.error import URLError
            controller=build_opener(ProxyHandler({}))
            deadline=time.monotonic()+15
            while time.monotonic()<deadline:
                self.assertIsNone(mihomo.poll(),'Mihomo exited before provider readiness')
                try:
                    with controller.open(f'http://127.0.0.1:{control}/providers/proxies/sub',timeout=1) as response:
                        proxies=json.load(response).get('proxies',[])
                    if len(proxies)==1 and proxies[0].get('type','').lower()=='vless':
                        break
                except (URLError,TimeoutError): pass
                time.sleep(.05)
            else: self.fail('Official Vision provider did not load in Mihomo')
            selection=Request(f'http://127.0.0.1:{control}/proxies/VPN',
                              data=json.dumps({'name':proxies[0]['name']}).encode(),
                              headers={'Content-Type':'application/json'},method='PUT')
            with controller.open(selection,timeout=3) as response:
                self.assertEqual(response.status,204)
            with controller.open(f'http://127.0.0.1:{control}/proxies/VPN',timeout=3) as response:
                selected=json.load(response)
            self.assertEqual(selected['now'],proxies[0]['name'],'Mihomo did not select the imported VLESS Vision profile')
            imported = subprocess.run(['curl','-fsS','--noproxy','','--socks5-hostname',f'127.0.0.1:{mixed}',
                '--connect-timeout','5','--max-time','10',f'http://127.0.0.1:{self.origin.server_port}/mihomo-vision'],capture_output=True,text=True,timeout=15)
            self.assertEqual(imported.returncode,0,imported.stderr); self.assertEqual(imported.stdout,self.marker)
            stop(mihomo)
            self.assertFalse(result['subId'] in (self.root/'http-access.log').read_text(), 'Subscription identifier leaked into nginx access log')
            self.assertFalse(result['subId'] in (self.root/'nginx-error.log').read_text(), 'Subscription identifier leaked into nginx error log')
            # A failed subscription upstream must not leak the original secret
            # URI when nginx internally redirects to its generic error page.
            shared=self.root/'shared.conf'; original=shared.read_text()
            failed_port=port(self.allocated_ports)
            shared.write_text(original.replace(f'https://127.0.0.1:{self.backends["sub"]}',f'https://127.0.0.1:{failed_port}'))
            reload=[self.nginx,'-p',str(self.root)+'/', '-c',self.root/'nginx.conf','-s','reload']
            subprocess.run(reload,check=True,capture_output=True,timeout=15)
            time.sleep(.2)
            try:
                with self.assertRaises(ValueError): client.fetch(api,result['url'])
                self.assertFalse(result['subId'] in (self.root/'http-access.log').read_text(),'Failed subscription leaked into access log')
                self.assertFalse(result['subId'] in (self.root/'nginx-error.log').read_text(),'Failed subscription leaked into error log')
            finally:
                shared.write_text(original); subprocess.run(reload,check=True,capture_output=True,timeout=15)
            # Official JSON changes neither XHTTP flow nor TLS verification.
            client.validate_credentials(client.active_inbounds(api),result['email'])
        browser=['curl','-q','-fsS','--noproxy','*','--http1.1','--cacert',str(vision_cert),
                 '--resolve',f'vision.example:{self.public}:127.0.0.1','--max-time','10']
        self.assertEqual(subprocess.check_output(browser+[f'https://vision.example:{self.public}/'],timeout=15),b'vision-cover')
        self.assertEqual(subprocess.check_output(browser+['--interface','127.0.0.2',f'https://vision.example:{self.public}/'],timeout=15),b'vision-cover')
        self.assertIn('127.0.0.2 - ',(self.root/'vision-access.log').read_text(), 'Source IP lost in nginx / Xray / fallback PROXY chain')
        untrusted = subprocess.run([a for a in browser if a not in ('--cacert',str(vision_cert))]+[f'https://vision.example:{self.public}/'],capture_output=True,timeout=15)
        self.assertNotEqual(untrusted.returncode,0)
        wrong_sni = subprocess.run(browser+['--resolve',f'wrong.example:{self.public}:127.0.0.1',f'https://wrong.example:{self.public}/'],capture_output=True,timeout=15)
        self.assertNotEqual(wrong_sni.returncode,0)
        tls = ssl.create_default_context(cafile=str(vision_cert)); tls.set_alpn_protocols(['h2'])
        try:
            with socket.create_connection(('127.0.0.1',self.public),timeout=5) as plain:
                with tls.wrap_socket(plain,server_hostname='vision.example') as encrypted:
                    self.assertNotEqual(encrypted.selected_alpn_protocol(),'h2')
        except ssl.SSLError:
            pass  # A rejected, unsupported ALPN handshake is also a safe outcome.
        for path in ('panel/', 'subscription/fixture', 'dns-query', '__clash_api'):
            response=subprocess.run(browser+[f'https://vision.example:{self.public}/{path}'],capture_output=True,timeout=15)
            self.assertNotEqual(response.returncode,0); self.assertNotIn(self.auth.encode(),response.stdout)
        # Certbot renewal is exercised with Pebble in services. Here verify the
        # pinned native x-ui/Xray restart actually consumes a replaced Vision cert.
        from cryptography import x509
        old_cert = vision_cert.read_bytes()
        serial = x509.load_pem_x509_certificate(old_cert).serial_number + 1
        subprocess.run(['openssl','req','-x509','-new','-key',vision_key,'-days','1','-set_serial',str(serial),
            '-subj','/CN=vision.example','-addext','subjectAltName=DNS:vision.example','-out',vision_cert],
            check=True,capture_output=True,timeout=20)
        previous_trust = self.root/'vision-previous-trust.pem'; previous_trust.write_bytes(old_cert)
        def served_serial(trust):
            ctx = ssl.create_default_context(cafile=str(trust)); ctx.set_alpn_protocols(['http/1.1'])
            with socket.create_connection(('127.0.0.1',self.public),timeout=5) as plain:
                with ctx.wrap_socket(plain,server_hostname='vision.example') as connection:
                    return x509.load_der_x509_certificate(connection.getpeercert(binary_form=True)).serial_number
        self.assertNotEqual(served_serial(previous_trust),serial)
        stop(server)
        server=self.launch([self.xui], 'vision-panel-restarted', env)
        self.ready(server,('127.0.0.1',self.vision_port))
        self.assertEqual(subprocess.check_output(browser+[f'https://vision.example:{self.public}/'],timeout=15),b'vision-cover')
        self.assertEqual(served_serial(vision_cert),serial)
        for name in ('reality','xhttp','hysteria2'): self.client(name,server_log='vision-panel-restarted.log')
        self.passed.extend(['RAW TLS Vision + fallback','Initial client API / CSRF / subscriptions'])
    def test_xhttp(self): self.transport('xhttp')
    def test_websocket(self): self.transport('ws')
    def test_trojan_grpc(self): self.transport('trojan-grpc')

    def test_amneziawg_tcp_udp_and_panel_restart(self):
        # Same checksum-verified official x-ui as the existing integration baseline.
        import importlib.util
        spec = importlib.util.spec_from_file_location('awg_managed',ROOT/'assets/amneziawg/managed.py')
        managed = importlib.util.module_from_spec(spec); spec.loader.exec_module(managed)
        env = {**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),'XUI_BIN_FOLDER':str(self.root/'bin'),
               'XUI_LOG_FOLDER':str(self.root/'logs')}
        server = self.launch([self.xui],'awg-panel',env)
        self.ready(server,('127.0.0.1',self.backends['panel']))
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            api = managed.Panel(f"https://deploy.example:{self.backends['panel']}/panel/",
                'integration',self.auth,directory,['--cacert',str(self.cert),
                '--resolve',f"deploy.example:{self.backends['panel']}:127.0.0.1"])
            awg_port = port(self.allocated_ports,udp=True)
            inbound = api.create('deploy.example',awg_port)
            self.assertEqual(inbound['settings']['clients'],[])
            second = api.create('deploy.example',port(self.allocated_ports,udp=True))
            for key in ('privateKey','publicKey','headerProtectionKey'):
                self.assertTrue(inbound['settings']['server'][key] != second['settings']['server'][key],
                                'Official API reused an AWG key')
            api.request('panel/api/inbounds/del/'+str(second['id']),{})
            api.request('panel/api/clients/add',{'client':{'email':'awg-integration','enable':True},
                                               'inboundIds':[inbound['id']]})
        stop(server)
        with sqlite3.connect(self.root/'db/x-ui.db') as db:
            settings = json.loads(db.execute('SELECT settings FROM inbounds WHERE id=?',(inbound['id'],)).fetchone()[0])
            self.assertEqual(len(settings['clients']),1)
            peer = settings['clients'][0]; parameters = settings['server']
        # A raw UDP echo origin proves payload delivery, not merely a bound VPN socket.
        udp = socket.socket(socket.AF_INET,socket.SOCK_DGRAM); udp.bind(('127.0.0.1',0))
        self.addCleanup(udp.close); udp.settimeout(1)
        udp_port = udp.getsockname()[1]; self.allocated_ports.add(udp_port)
        done = threading.Event(); self.addCleanup(done.set)
        echoed = set()
        def echo():
            while not done.is_set():
                try:
                    data,address = udp.recvfrom(65536); udp.sendto(data,address); echoed.add(data)
                except socket.timeout: pass
                except OSError: return
        threading.Thread(target=echo,daemon=True).start()
        with sqlite3.connect(self.root/'db/x-ui.db') as db:
            template = json.loads(db.execute("SELECT value FROM settings WHERE key='xrayTemplateConfig'").fetchone()[0])
            # gVisor rejects loopback destinations inside an IP tunnel. Route a
            # documentation/test address to the same private origins in test Xray only.
            template['outbounds'][0]['settings']['finalRules'][0]['port'] += ','+str(udp_port)
            template['outbounds'][0]['settings']['redirect'] = '127.0.0.1:0'
            db.execute("UPDATE settings SET value=? WHERE key='xrayTemplateConfig'",(json.dumps(template),))
        server = self.launch([self.xui],'awg-panel-active',env)
        self.ready(server,udp_port=awg_port,udp_address="0.0.0.0")
        self.ready(server,('127.0.0.1',self.backends['sub']))
        # The installer's owner check uses actual native AWG /proc ownership
        # and ss sockets; only systemd control, unit path and port are mapped.
        unit=self.root/'x-ui.service'; unit.write_text('[Service]\nExecStart='+str(self.xui)+'\n')
        controls=self.root/'owner-controls'; controls.mkdir()
        control=controls/'systemctl'
        control.write_text(f'#!/bin/sh\ncase "$*" in "is-active --quiet x-ui") kill -0 {server.pid};; "show x-ui -p MainPID --value") echo {server.pid};; *) exit 1;; esac\n'); control.chmod(0o755)
        owner=installer_function('check_awg_reinstall_owner').replace('/etc/systemd/system/x-ui.service',str(unit)).replace(
            '/usr/local/x-ui/bin',str(self.root/'bin')).replace('/usr/local/x-ui/x-ui',str(self.xui)).replace('8443',str(awg_port))
        verified=subprocess.run(['bash','-eu','-c',owner+'\ncheck_awg_reinstall_owner'],
            env={**os.environ,'PATH':str(controls)+':'+os.environ['PATH'],'XUIDB':str(self.root/'db/x-ui.db')},capture_output=True,text=True,timeout=10)
        self.assertEqual(verified.returncode,0,'Native managed AWG owner check failed')
        # Verify the real upstream export, including the public share host and 3.1 parameters.
        import configparser
        raw = subprocess.check_output(['curl','-fsS','--noproxy','*','--cacert',str(self.cert),
            '--resolve',f"deploy.example:{self.backends['sub']}:127.0.0.1",'--max-time','15',
            f"https://deploy.example:{self.backends['sub']}/subscription/{peer['subId']}"],timeout=20)
        if not raw.startswith(b'vpn://'):
            raw = base64.b64decode(raw)
        links = [line for line in raw.decode().splitlines() if line.startswith('vpn://')]
        self.assertEqual(len(links),1,'Expected one actual AWG client export')
        payload = links[0][6:]
        text = base64.urlsafe_b64decode(payload+'='*(-len(payload)%4)).decode()
        exported = configparser.ConfigParser(interpolation=None); exported.read_string(text)
        self.assertEqual(exported['Peer']['Endpoint'],f'deploy.example:{awg_port}')
        self.assertTrue(exported['Peer']['PublicKey'] == parameters['publicKey'],'AWG export key mismatch')
        self.assertTrue(exported['Interface']['PrivateKey'] == peer['privateKey'],'AWG client key mismatch')
        self.assertTrue(exported['Interface']['HeaderProtectionKey'] == parameters['headerProtectionKey'],
                        'AWG 3.1 export mismatch')
        client_root = self.root/'awg-client'; client_root.mkdir()
        for name in ('db','bin','logs'): (client_root/name).mkdir()
        shutil.copyfile(self.xray,client_root/'bin'/self.xray.name)
        (client_root/'bin'/self.xray.name).chmod(0o755)
        client_env = {**os.environ,'XUI_DB_FOLDER':str(client_root/'db'),
            'XUI_BIN_FOLDER':str(client_root/'bin'),'XUI_LOG_FOLDER':str(client_root/'logs')}
        panel_port,socks = port(self.allocated_ports),port(self.allocated_ports)
        subprocess.run([self.xui,'setting','-username','fixture','-password',self.auth,
            '-port',str(panel_port),'-webBasePath','fixture'],env=client_env,
            check=True,stdout=subprocess.DEVNULL,timeout=30)
        obfuscation = {k:v for k,v in parameters.items() if k not in
                      ('privateKey','publicKey','subnetIp','subnetCidr','primaryDns','secondaryDns')}
        outbound = {**obfuscation,'secretKey':peer['privateKey'],'address':peer['allowedIPs'],
            'peers':[{'publicKey':parameters['publicKey'],'allowedIPs':['0.0.0.0/0'],
                      'endpoint':f'127.0.0.1:{awg_port}'}]}
        template = {'log':{'loglevel':'warning'},'inbounds':[{'listen':'127.0.0.1','port':socks,
            'protocol':'socks','settings':{'auth':'noauth','udp':True}}],
            'outbounds':[{'tag':'awg-test','protocol':'amneziawg','settings':outbound}]}
        with sqlite3.connect(client_root/'db/x-ui.db') as db:
            for key,value in {'webListen':'127.0.0.1','xrayTemplateConfig':json.dumps(template)}.items():
                db.execute('DELETE FROM settings WHERE key=?',(key,))
                db.execute('INSERT INTO settings(key,value) VALUES(?,?)',(key,value))
        def start_client(name):
            log=client_root/'logs/3xui.log'
            log.unlink(missing_ok=True)  # A previous session cannot prove readiness.
            process=self.launch([self.xui],name,client_env)
            wait_awg_client(process,log,template['outbounds'][0]['tag'],socks,15)
            return process
        client=start_client('awg-client')
        def transfer(cycle):
            result = subprocess.run(['curl','-fsS','--noproxy','','--max-time','20',
                '--socks5-hostname',f'127.0.0.1:{socks}',f'http://198.18.0.1:{self.origin.server_port}/awg'],
                capture_output=True,timeout=25)
            self.assertEqual(result.returncode,0,f'AWG TCP cycle={cycle} server_alive={server.poll() is None} '
                             f'client_alive={client.poll() is None} origin_reached={self.origin_requests.count("/awg")>cycle}')
            self.assertTrue(result.stdout==self.marker.encode(),'AWG TCP response mismatch')
            with socket.create_connection(('127.0.0.1',socks),timeout=5) as control:
                control.sendall(b'\x05\x01\x00'); self.assertEqual(control.recv(2),b'\x05\x00')
                control.sendall(b'\x05\x03\x00\x01'+socket.inet_aton('127.0.0.1')+b'\x00\x00')
                response = control.recv(10); self.assertEqual(response[:4],b'\x05\x00\x00\x01')
                relay = (socket.inet_ntoa(response[4:8]),int.from_bytes(response[8:10],'big'))
                with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as tunnel:
                    tunnel.settimeout(20)
                    prefix = b'\x00\x00\x00\x01'+socket.inet_aton('198.18.0.1')+udp_port.to_bytes(2,'big')
                    marker = self.marker.encode()+cycle.to_bytes(2,'big')
                    tunnel.sendto(prefix+marker,relay)
                    try:
                        data,_ = tunnel.recvfrom(65536)
                    except TimeoutError:
                        bound = subprocess.check_output(['ss','-H','-lunp'],text=True,timeout=3)
                        self.fail(f'AWG UDP cycle={cycle} origin_replied={marker in echoed} '
                                  f'server_alive={server.poll() is None} client_alive={client.poll() is None} '
                                  f'server_bound={("pid="+str(server.pid)+",") in bound} '
                                  f'relay_bound={any(l.split()[3].endswith(":"+str(relay[1])) for l in bound.splitlines())}')
                    self.assertEqual(data[10:],marker)
        transfer(0)
        self.client('hysteria2',server_log='awg-panel-active.log')  # Existing UDP/443 profile still transfers while AWG is active.
        # Reconnect with a fresh client session after the server loses volatile WG sessions.
        for cycle in range(1,9):
            stop(client)
            stop(server); self.release_subscription_socket()
            server = self.launch([self.xui],f'awg-panel-restarted-{cycle}',env)
            self.ready(server,udp_port=awg_port,udp_address="0.0.0.0")
            client=start_client(f'awg-client-reconnected-{cycle}')
            transfer(cycle)
            with sqlite3.connect(self.root/'db/x-ui.db') as db:
                self.assertTrue(json.loads(db.execute('SELECT settings FROM inbounds WHERE id=?',
                    (inbound['id'],)).fetchone()[0]) == settings,'AWG state changed after panel restart')
                self.assertEqual(db.execute('PRAGMA quick_check').fetchone(),('ok',))
        print('AWG: 8 independent reconnects, 9 TCP and 9 UDP transfers passed',flush=True)
        # Wrong header protection is a genuine cryptographic negative, with no retries.
        stop(client)
        outbound['headerProtectionKey'] = base64.b64encode(os.urandom(32)).decode()
        with sqlite3.connect(client_root/'db/x-ui.db') as db:
            db.execute("UPDATE settings SET value=? WHERE key='xrayTemplateConfig'",(json.dumps(template),))
        client=start_client('awg-client-invalid')
        before = len(self.origin_requests)
        result = subprocess.run(['curl','-fsS','--noproxy','','--max-time','8','--socks5-hostname',
            f'127.0.0.1:{socks}',f'http://198.18.0.1:{self.origin.server_port}/awg-negative'],
            capture_output=True,timeout=12)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(len(self.origin_requests),before,'Bad AWG key reached origin')
        self.passed.append('AWG TCP/UDP/restart/negative')

    def test_subscription_handoff_removes_only_inactive_private_socket(self):
        from unittest.mock import patch
        original_stop = stop
        fixture = RealIntegration('test_xhttp')
        def leave_inactive_socket(process):
            original_stop(process)
            self.assertEqual(fixture.uds, fixture.root/'xhttp.sock')
            table = subprocess.check_output(['ss','-H','-xlpn'],text=True,timeout=2)
            self.assertFalse(any(str(fixture.uds) in line.split() for line in table.splitlines()))
            if not fixture.uds.exists():
                with socket.socket(socket.AF_UNIX) as old:
                    old.bind(str(fixture.uds))
            self.assertTrue(fixture.uds.is_socket())
        try:
            with patch(__name__+'.stop',side_effect=leave_inactive_socket):
                fixture.setUp()
            self.assertFalse(fixture.uds.exists(),'Stopped subscription backend left its private UDS')
        finally:
            fixture.doCleanups()
        # An active private socket must be retained, not unlinked to make Xray start.
        with socket.socket(socket.AF_UNIX) as active:
            active.bind(str(self.uds)); active.listen(1)
            with self.assertRaisesRegex(AssertionError,'active subscription UDS'):
                self.release_subscription_socket()
            self.assertTrue(self.uds.is_socket())
            with socket.socket(socket.AF_UNIX) as probe:
                probe.connect(str(self.uds))
        self.uds.unlink()

    def grpc_fragmented(self, direct, count):
        if not direct: self.nginx_config()
        server = self.launch([self.xray,'run','-c',self.root/'server.json'],'xray-server')
        self.ready(server,('127.0.0.1',self.backends['trojan-grpc']))
        raw_link = next(urlsplit(line) for line in base64.b64decode(self.raw).decode().splitlines()
                        if urlsplit(line).scheme == 'trojan')
        query = parse_qs(raw_link.query)
        for consumer in ('JSON','RAW') if not direct else ('JSON',):
            config = copy.deepcopy(self.clients['trojan-grpc'])
            outbound = next(o for o in config['outbounds'] if o['protocol']=='trojan')
            settings = outbound['settings']
            endpoint = settings['servers'][0] if 'servers' in settings else settings
            stream = outbound['streamSettings']
            if consumer == 'RAW':
                self.assertEqual(query['type'],['grpc'])
                self.assertEqual((raw_link.hostname,raw_link.port),('deploy.example',443))
                self.assertEqual(raw_link.username,endpoint['password'])
                self.assertEqual(query['serviceName'],[stream['grpcSettings']['serviceName']])
                endpoint['password'] = raw_link.username
                stream['grpcSettings']['serviceName'] = query['serviceName'][0]
            endpoint.update(address='127.0.0.1',port=self.backends['trojan-grpc'] if direct else self.public)
            if direct:
                stream['security']='none'; stream.pop('tlsSettings',None)
            else:
                stream['tlsSettings'].update(serverName='deploy.example',allowInsecure=False,
                                             certificates=[{'certificateFile':str(self.cert),'usage':'verify'}])
            socks = port(self.allocated_ports)
            config['inbounds']=[{'listen':'127.0.0.1','port':socks,'protocol':'socks','settings':{'auth':'noauth'}}]
            config['outbounds']=[outbound]; config.pop('routing',None); config.pop('dns',None)
            path = self.validate(config,'fragmented-'+consumer)
            client = self.launch([self.xray,'run','-c',path],'fragmented-'+consumer)
            self.ready(client,('127.0.0.1',socks))
            try:
                for iteration in range(count if direct else count//2):
                    nonce = '/'+consumer+'-'+str(iteration)+'-'+os.urandom(8).hex()
                    def exact(connection,size):
                        data=b''
                        while len(data)<size:
                            chunk=connection.recv(size-len(data))
                            if not chunk: raise EOFError('SOCKS handshake EOF')
                            data+=chunk
                        return data
                    with socket.create_connection(('127.0.0.1',socks),timeout=5) as connection:
                        connection.settimeout(15)
                        connection.sendall(b'\x05\x01\x00')
                        self.assertEqual(exact(connection,2),b'\x05\x00')
                        connection.sendall(b'\x05\x01\x00\x01'+socket.inet_aton('127.0.0.1')+
                                           self.origin.server_port.to_bytes(2,'big'))
                        reply=exact(connection,4); self.assertEqual(reply[:2],b'\x05\x00')
                        exact(connection,4 if reply[3]==1 else 16 if reply[3]==4 else exact(connection,1)[0])
                        exact(connection,2)
                        connection.sendall(f'GET {nonce} HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n'.encode())
                        received=b''
                        while chunk:=connection.recv(65536): received+=chunk
                    # Save the unparsed response before any assertion/HTTP interpretation.
                    (self.root/'fragmented-received.bin').write_bytes(received)
                    expected=self.origin_responses[nonce]
                    (self.root/'fragmented-expected.bin').write_bytes(expected)
                    self.assertEqual(received,expected,f'{consumer} fragmented iteration {iteration+1}')
                    self.assertEqual(self.origin_requests.count(nonce),1)
            finally: stop(client)
        self.passed.append(f'gRPC fragmented {"direct" if direct else "nginx RAW/JSON"}: {count}')

    def test_grpc_fragmented_full(self): self.grpc_fragmented(False,100)
    def test_grpc_fragmented_direct(self): self.grpc_fragmented(True,50)
    def test_managed_hysteria_http3_and_disabled_roles(self):
        from hysteria_cover_probe import run_profile
        run_profile(self)
        self.passed.append('Hysteria cover / eight enable combinations / native renewal')

    def test_hysteria2(self):
        self.transport('hysteria2')
        self.assertIn(f'dialing to udp:127.0.0.1:{self.hysteria_port}',
                      (self.root/'hysteria2-client.log').read_text())
        # Actual Xray Hysteria configuration is UDP; no TCP listener may substitute it.
        with self.assertRaises(OSError):
            socket.create_connection(('127.0.0.1',self.hysteria_port),timeout=0.3)

    def test_public_subscription_semantics(self):
        raw=base64.b64decode(self.raw,validate=True).decode()
        links=[urlsplit(line) for line in raw.splitlines() if line]
        self.assertEqual(len(links),5)
        for link in links:
            self.assertIn(link.scheme,('vless','trojan','hysteria2'))
            self.assertEqual((link.hostname,link.port),('cover.example' if link.scheme in ('hysteria2','hy2') else 'deploy.example',443))
            self.assertTrue(link.username == (self.uuid if link.scheme=='vless' else self.auth), 'public credential mismatch')
            query=parse_qs(link.query)
            if link.scheme == 'vless': self.assertEqual(query.get('encryption'),['none'])
            self.assertIn(query.get('sni',[link.hostname])[0] or link.hostname,('deploy.example','cover.example'))
            if query.get('security')==['reality']:
                self.assertEqual(query['pbk'],[self.public_key]);self.assertIn(query['sid'][0],json.loads(self.rows['reality']['stream_settings'])['realitySettings']['shortIds'])
            if query.get('type')==['ws']: self.assertEqual(query['path'],['/10003/websocket'])
            if query.get('type')==['xhttp']: self.assertEqual(query['path'],['/Session7AbC'])
            if query.get('type')==['grpc']: self.assertEqual(query['serviceName'],['/10004/trojan|trojan-multi'])
        for name, config in self.clients.items():
            outbound=next(o for o in config['outbounds'] if o['protocol'] in ('vless','trojan','hysteria'))
            settings=outbound['settings'];stream=outbound['streamSettings']
            endpoint=settings['servers'][0] if 'servers' in settings else settings
            self.assertEqual((endpoint['address'],endpoint['port']),('cover.example' if name=='hysteria2' else 'deploy.example',443))
            if outbound['protocol']=='vless':
                self.assertTrue(settings['id']==self.uuid,'JSON UUID mismatch')
                self.assertEqual(settings['encryption'],'none')
            if name=='reality':
                reality=stream['realitySettings']
                self.assertEqual(reality['serverName'],'cover.example')
                self.assertTrue(reality['publicKey']==self.public_key,'REALITY public key mismatch')
                self.assertIn(reality['shortId'],self.short_ids)
                self.assertEqual(reality['fingerprint'],'firefox')
                self.assertEqual(settings['flow'],'xtls-rprx-vision')
            else:
                self.assertEqual(stream['tlsSettings'].get('serverName') or endpoint['address'],'cover.example' if name=='hysteria2' else 'deploy.example')
                if name=='ws':
                    self.assertEqual(stream['network'],'ws')
                    self.assertEqual(stream['wsSettings']['path'],'/10003/websocket')
                    self.assertEqual(stream['tlsSettings']['alpn'],['http/1.1'])
                elif name=='xhttp':
                    self.assertEqual(stream['network'],'xhttp')
                    self.assertEqual(stream['xhttpSettings']['path'],'/Session7AbC')
                    self.assertEqual(stream['xhttpSettings']['mode'],'stream-up')
                elif name=='trojan-grpc':
                    self.assertEqual(stream['network'],'grpc')
                    self.assertEqual(stream['grpcSettings']['serviceName'],'/10004/trojan|trojan-multi')
                    self.assertIs(stream['grpcSettings']['multiMode'],False)
                    self.assertTrue(endpoint['password']==self.auth,'JSON Trojan credential mismatch')
                else:
                    self.assertEqual(stream['network'],'hysteria')
                    self.assertEqual(settings['version'],2)
                    self.assertTrue(stream['hysteriaSettings']['auth']==self.auth,'JSON Hysteria credential mismatch')
                    self.assertEqual(stream['tlsSettings']['alpn'],['h3'])
        self.passed.append('Subscription semantics')

    def test_twpm_v2_bootstrap_and_nginx_plans(self):
        from twpm_acceptance import SOURCES
        base='https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/060da8f6bb61f0f34d7bde165ef061e1bcb55d00/'
        for path,digest in SOURCES.items():
            fetch_archive(self.root/Path(path).name,base+path,digest,download)
        # The real bootstrap enforces root ownership, even for a relocated pair.
        subprocess.run(['sudo','--preserve-env=NGINX_BIN,PYTHONDONTWRITEBYTECODE',sys.executable,
                        ROOT/'tests/twpm_acceptance.py',self.root],check=True,timeout=120)
        self.passed.append('TWPM 2.0 bootstrap and stream plans (private fixtures)')

    def test_telemt_backup_restore_accepts_real_manager_install_plan(self):
        # Authenticated original v1.1.5 parser, never a simplified local stand-in.
        helper = self.tools/'telemt-safety.py'
        digest = 'b39c535ba12599b8fcf158308c6891165193e09153ffc45b4b5885ba9843a7c1'
        cached = os.environ.get('TELEMT_SAFETY_SOURCE')
        if cached:
            shutil.copyfile(cached,helper)
        else:
            download('https://raw.githubusercontent.com/xPROMSx/telegram-web-proxy-manager/'
                     '3e73ceac75f1b7a7008446fa14c5811a76418c42/lib/safety.py',helper)
        self.assertEqual(hashlib.sha256(helper.read_bytes()).hexdigest(),digest)
        code = r'''import hashlib, json, os, sys, types, unittest
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from test_personal_backup import PersonalBackup, relocated
from telemt_fixtures import VHOST, ACME
source = Path(sys.argv[2]).read_bytes()
assert hashlib.sha256(source).hexdigest() == sys.argv[3]
case = unittest.TestCase()
for includes in (True,):
    for historical in (False,True):
        f = PersonalBackup('runTest'); f.setUp()
        try:
            f.seed_telemt(includes)
            if not historical:
                f.seed_cover_rate()
            module = types.ModuleType('telemt_backup_acceptance')
            sys.modules[module.__name__] = module
            exec(compile(relocated(source.decode(),f.root),'authenticated-telemt-safety.py','exec'),module.__dict__)
            case.assertEqual(module.render_vhost('telegram.example.com'),relocated(VHOST,f.root))
            case.assertEqual(module.render_acme('telegram.example.com',str(f.path('/var/lib/telemt-web-manager-acme'))),relocated(ACME,f.root))
            output = Path(f.temp.name)/'plan.json'
            if not includes:
                module.nginx_plan(str(f.path('/etc/nginx')),'telegram.example.com',output)
                case.assertEqual(json.loads(output.read_text())['edits'],[])
            archive = f.historical_telemt_archive() if historical else f.backup()
            original = archive.read_bytes()
            f.clear_telemt_restore_target()
            result = f.run_tool('restore',archive)
            case.assertEqual(result.returncode,0,result.stdout+result.stderr)
            case.assertEqual(archive.read_bytes(),original)
            module.nginx_plan(str(f.path('/etc/nginx')),'telegram.example.com',output)
            edits = json.loads(output.read_text())['edits']
            case.assertEqual(len(edits),2)
            case.assertEqual({Path(e['path']).name for e in edits},{'stream.conf','telemt-web-manager.conf'})
            for edit in edits:
                path = Path(edit['path'])
                case.assertTrue(path.is_relative_to(f.root))
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(edit['content'])
            # A fresh route can be added without stale ownership or collisions.
            module.nginx_plan(str(f.path('/etc/nginx')),'telegram.example.com',output)
            case.assertEqual(json.loads(output.read_text())['edits'],[])
        finally:
            f.doCleanups()
print('PARTIAL Telemt integration: real nginx staged Restore and v1.1.5 install plan PASS; full Install NOT RUN')
'''
        result = subprocess.run(['sudo','--preserve-env=NGINX_BIN,PYTHONDONTWRITEBYTECODE',sys.executable,
            '-c',code,str(ROOT/'tests'),str(helper),digest],capture_output=True,text=True,timeout=180)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        print(result.stdout,flush=True)
        self.passed.append('Telemt-independent Restore and real Manager install plan (PARTIAL)')

    def test_user_state_restore_with_official_sqlite_schema(self):
        # As in services_restore.py, sudo is limited to the private ownership/Restore fixture.
        # The canonical integration process, actual x-ui and transport processes stay nonroot.
        code = r'''from pathlib import Path
import hashlib, json, shutil, sqlite3, sys, unittest
sys.path.insert(0,sys.argv[1])
from test_personal_backup import PersonalBackup,relocated
from test_personal_xhttp import seed,render
case=unittest.TestCase()
f=PersonalBackup('runTest'); f.setUp()
try:
    # The real panel created this schema, native clients and client_inbounds above.
    # Copy the stopped panel's whole DB directory, including SQLite WAL state.
    shutil.copytree(Path(sys.argv[2]).parent,f.path('/etc/x-ui'),dirs_exist_ok=True)
    with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
        # Relocate only fixture infrastructure references before taking the backup.
        for key,value in (('webPort','10002'),('subPort','10003'),
                          ('webCertFile',str(f.path('/root/cert/example.com/fullchain.pem'))),
                          ('webKeyFile',str(f.path('/root/cert/example.com/privkey.pem'))),
                          ('subCertFile',str(f.path('/root/cert/example.com/fullchain.pem'))),
                          ('subKeyFile',str(f.path('/root/cert/example.com/privkey.pem')))):
            db.execute('UPDATE settings SET value=? WHERE key=?',(value,key))
        for iid,text in db.execute('SELECT id,stream_settings FROM inbounds').fetchall():
            stream = json.loads(text)
            for pair in stream.get('tlsSettings',{}).get('certificates',[]):
                for key,file in (('certificateFile','fullchain.pem'),('keyFile','privkey.pem')):
                    if pair.get(key): pair[key] = str(f.path('/root/cert/example.com/'+file))
            db.execute('UPDATE inbounds SET stream_settings=? WHERE id=?',(json.dumps(stream),iid))
        canonical,_=seed(domain='example.com',reality_domain='reality.example.com')
        for name in ('reality','hysteria2'):
            row=canonical[name]
            db.execute('UPDATE inbounds SET listen=?,port=?,stream_settings=? WHERE id=?',
                (relocated(row['listen'],f.root),int(row['port']),relocated(row['stream_settings'],f.root),row['id']))
        db.execute("UPDATE hosts SET address='reality.example.com' WHERE remark='hysteria2'")
        db.execute("UPDATE settings SET value='false' WHERE key='subJsonEnable'")
        db.execute("UPDATE settings SET value='https://user.example/export/' WHERE key='subJsonURI'")
        db.execute("UPDATE inbounds SET enable=0,tag='user-ws',remark='user profile' WHERE protocol='vless' AND stream_settings LIKE '%wsSettings%'")
        db.execute("UPDATE hosts SET address='user.example',port=2443 WHERE remark='ws'")
    for target in ('/etc/nginx/stream-enabled/stream.conf','/etc/nginx/sites-available/hysteria-cover.conf'):
        command='cat > '+target
        f.write(target,relocated(render(command,domain='example.com',reality_domain='reality.example.com'),f.root),0o600)
    enabled=f.path('/etc/nginx/sites-enabled/hysteria-cover.conf');enabled.parent.mkdir(parents=True,exist_ok=True)
    enabled.symlink_to(f.path('/etc/nginx/sites-available/hysteria-cover.conf'))
    def state():
        with sqlite3.connect(f.path('/etc/x-ui/x-ui.db')) as db:
            case.assertEqual(db.execute('PRAGMA quick_check').fetchone(),('ok',))
            return {name:db.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall()
                    for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    before = state()
    case.assertTrue({'clients','client_inbounds','hosts','inbounds','settings','users'} <= before.keys())
    archive=f.backup(); original=archive.read_bytes(); digest=hashlib.sha256(original).hexdigest()
    for _ in range(2):
        result=f.run_tool('restore',archive)
        case.assertEqual(result.returncode,0,result.stdout+result.stderr)
        case.assertEqual(state(),before)
        case.assertEqual(archive.read_bytes(),original)
        case.assertEqual(hashlib.sha256(archive.read_bytes()).hexdigest(),digest)
finally:
    f.doCleanups()
'''
        result=subprocess.run(['sudo','--preserve-env=NGINX_BIN,PYTHONDONTWRITEBYTECODE',sys.executable,
            '-c',code,str(ROOT/'tests'),str(self.root/'db/x-ui.db')],capture_output=True,text=True,timeout=120)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.passed.append('Official DB restore fidelity')

    def test_public_outputs_do_not_leak_internal_endpoints(self):
        raw=base64.b64decode(self.raw,validate=True).decode()
        # Public outbound endpoints only: local SOCKS inbounds are legal client state.
        provider=base64.b64decode(self.provider,validate=True).decode()
        self.assertEqual(len(provider.splitlines()),5)
        for link in (urlsplit(line) for output in (raw,provider) for line in output.splitlines()):
            self.assertEqual((link.hostname,link.port),('cover.example' if link.scheme in ('hysteria2','hy2') else 'deploy.example',443))
        public_values=[raw,provider]
        for config in self.client_configs:
            for outbound in config['outbounds']:
                if outbound['protocol'] in ('vless','trojan','hysteria'):
                    public_values.append(json.dumps(outbound))
        for output in public_values:
            for forbidden in ('127.0.0.1','localhost','/dev/shm/','uds2023.sock'):
                self.assertNotIn(forbidden,output)
            internal_ports = {str(p) for p in self.backends.values()} | {'8443','7443','9443'}
            internal_ports.update(FIXTURE[k] for k in ('panel_port','sub_port','mtr_backend_port','ws_port','trojan_port'))
            for internal in internal_ports:
                # Numeric WS/gRPC path components are the public managed route, not endpoint ports.
                self.assertNotRegex(output,rf'(?:\"port\"\s*:\s*|:){internal}(?:\D|$)')
        self.passed.append('No internal endpoint leak')

    def test_real_mihomo_http_provider_and_full_profile(self):
        # zxc-rv/XKeen-UI v1.3.8 AddOutbound.tsx: createDefaultForm/generateSubYaml.
        # Alternative UI a63e65c: mihomo_hwid_sub._mihomo_hwid_user_agent uses the same pair.
        standard_ua='ClashMeta/1.19.30; mihomo/1.19.30'
        headers={'User-Agent':[standard_ua],'x-hwid':[os.urandom(6).hex().upper()]}
        template=self.root/'clash.yaml.tpl'
        template.write_text((ROOT/'assets/clash/clash.yaml').read_text().replace('${DOMAIN}','deploy.example').replace('${SUB_PATH}','subscription'))
        source=(ROOT/'assets/diagnostics/mtr-backend.py').read_text().replace('"/var/www/subpage/clash.yaml.tpl"',repr(str(template)))
        namespace={'__name__':'integration_clash_provider'}
        exec(compile(source,'mtr-backend.py','exec'),namespace)
        server=ThreadingHTTPServer(('127.0.0.1',self.backends['api']),namespace['Handler'])
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        self.nginx_config()
        serial=0
        def fetch(path,request_headers=None,controller=None,method='GET'):
            nonlocal serial
            serial+=1; payload=self.root/f'http-payload-{serial}'
            command=['curl','-q','-sS','--noproxy','*','--max-time','15','-X',method,
                     '-o',str(payload),'-w','%{http_code}']
            if controller is None:
                command+=['--cacert',str(self.cert),'--resolve',f'deploy.example:{self.public}:127.0.0.1']
                url=f'https://deploy.example:{self.public}'+path
            else: url=f'http://127.0.0.1:{controller}'+path
            for key,value in (request_headers or {}).items(): command+=['-H',key+': '+value]
            result=subprocess.run([*command,url],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,'Private HTTP request failed')
            return int(result.stdout),payload.read_bytes()
        def raw_semantics(payload):
            links=base64.b64decode(payload,validate=True).decode().splitlines()
            self.assertEqual(len(links),5)
            normalized=[]
            for link in links:
                query=parse_qs(urlsplit(link).query)
                if query.get('security')==['reality']:
                    sid=query.get('sid',[''])[0]
                    self.assertTrue(sid in self.short_ids,'Native REALITY export selected an unknown shortId')
                    # Official 3x-ui randomly chooses one of the server's permitted shortIds per fetch.
                    link=link.replace('sid='+sid,'sid=[valid-server-shortId]')
                normalized.append(link)
            return normalized
        def provider_runtime(url,request_headers,label,full_profile=None):
            controller=port(self.allocated_ports)
            mixed=port(self.allocated_ports)
            # UI defaults preserved; only its external health URL is a loopback fixture.
            provider={'type':'http','url':url,'interval':43200,'override':{'udp':True},
                      'header':request_headers,'health-check':{'enable':True,
                      'url':f'http://127.0.0.1:{self.origin.server_port}/health','interval':300,'expected-status':204}}
            config={'external-controller':f'127.0.0.1:{controller}','mixed-port':mixed,'log-level':'info',
                    'hosts':{'deploy.example':'127.0.0.1'},'tls':{'custom-certifactes':[self.cert.read_text()]},
                    'proxy-providers':{'subscription_1':provider},
                    'proxy-groups':[{'name':'PROXY','type':'select','use':['subscription_1']}],
                    'rules':['MATCH,DIRECT']}
            provider_name='subscription_1'
            if full_profile is not None:
                provider_name='sub'; runtime=full_profile.decode()
                # Preserve the generated profile/provider; external DNS/rules/health endpoints
                # are offline fixtures, as in test_real_mihomo_generated_template.
                for section in ('dns','rule-providers','rules'):
                    runtime=re.sub(r'^'+section+r':.*?(?=^[A-Za-z][^\n]*:|\Z)','',runtime,flags=re.M|re.S)
                runtime=runtime.replace('mixed-port: 10000',f'mixed-port: {mixed}').replace('allow-lan: true','allow-lan: false')
                runtime=runtime.replace('https://deploy.example/subscription/fixture?provider=1',url+'?provider=1')
                runtime=re.sub(r'https://(?:www.gstatic.com|cp.cloudflare.com)/generate_204',
                               f'http://127.0.0.1:{self.origin.server_port}/health',runtime)
                # Export the post-override mapping via the name, as in the generated-template test.
                runtime=runtime.replace('    health-check:',"        - '.name = tostring'\n    health-check:",1)
                runtime+=f'\nexternal-controller: 127.0.0.1:{controller}\nbind-address: 127.0.0.1\nrules:\n  - MATCH,DIRECT\nhosts:\n  deploy.example: 127.0.0.1\n'
                runtime+='tls:\n  custom-certifactes:\n    - '+json.dumps(self.cert.read_text())+'\n'
            else: runtime=json.dumps(config)
            path=self.root/(label+'.yaml');path.write_text(runtime)
            process=self.launch([self.mihomo,'-d',self.root/label,'-f',path],label)
            self.ready(process,('127.0.0.1',controller))
            # Mihomo registers providers after the controller starts but before the mixed port opens.
            self.ready(process,('127.0.0.1',mixed))
            for refresh in range(2):
                status,body=fetch('/providers/proxies/'+provider_name,controller=controller,method='PUT')
                reason='missing proxies field' if b'file must have a `proxies` field' in body else 'provider refresh rejected'
                self.assertEqual(status,204,label+': '+reason)
                status,body=fetch('/providers/proxies/'+provider_name,controller=controller)
                self.assertEqual(status,200)
                proxies=json.loads(body)['proxies']
                self.assertEqual(len(proxies),5,'Provider did not import all supported nodes')
                self.assertEqual(len({p['name'] for p in proxies}),5)
                self.assertEqual(sorted(p['type'].lower() for p in proxies),['hysteria2','trojan','vless','vless','vless'])
                if full_profile is not None:
                    reality = [p['name'] for p in proxies
                               if p['type'].lower() == 'vless' and re.search(r'^reality-opts:',p['name'],re.M)]
                    self.assertEqual(len(reality),1,'Expected one VLESS REALITY node in the full profile')
                    self.assertTrue(re.search(r'^client-fingerprint: chrome$',reality[0],re.M),
                                    'Mihomo did not apply the Chrome fingerprint to the REALITY node')
            stop(process)
        raw_by_json=[]
        for json_enabled in (True,False):
            with self.subTest(subJsonEnable=json_enabled):
                with sqlite3.connect(self.root/'db/x-ui.db') as db:
                    db.execute("UPDATE settings SET value=? WHERE key='subJsonEnable'",('true' if json_enabled else 'false',))
                env={**os.environ,'XUI_DB_FOLDER':str(self.root/'db'),'XUI_BIN_FOLDER':str(self.root/'bin'),'XUI_LOG_FOLDER':str(self.root/'logs')}
                panel=self.launch([self.xui],'provider-subscription-'+str(json_enabled),env=env)
                self.ready(panel,('127.0.0.1',self.backends['sub']))
                try:
                    status,observed=fetch('/subscription/fixture',{'User-Agent':standard_ua,'x-hwid':headers['x-hwid'][0]})
                    print(f'XKeen request (JSON={json_enabled}): HTTP {status}; full-profile={b"proxy-providers:" in observed}; bytes={len(observed)}',flush=True)
                    provider_runtime(f'https://deploy.example:{self.public}/subscription/fixture',headers,'xkeen-'+str(json_enabled))
                    provider_runtime(f'https://deploy.example:{self.public}/subscription/fixture',
                                     {'User-Agent':['ClashMeta/1.19.24; mihomo/1.19.24'],'x-hwid':['fixture-router'],
                                      'x-device-os':['Keenetic OS']},'alternative-'+str(json_enabled))
                    raw_status,raw=fetch('/subscription/fixture',{'User-Agent':'curl/8.5.0'})
                    self.assertEqual(raw_status,200)
                    baseline=raw_semantics(raw); raw_by_json.append(baseline)
                    cases=[('xkeen',standard_ua,headers['x-hwid'][0],'','raw'),
                           ('alternative-hwid','ClashMeta/1.19.24; mihomo/1.19.24','fixture-router','','raw'),
                           ('alternative-adapter','Python-urllib/3.12','','','raw'),
                           ('v2rayN','v2rayN/7.24.8','','','raw'),
                           ('unknown','unknown-client','','','raw'),
                           ('full-profile','ClashMetaForAndroid/2.11.33.Meta','','','full'),
                           ('other-hwid','ClashMetaForAndroid/2.11.33.Meta','fixture-device','','full'),
                           ('no-hwid',standard_ua,'','','full'),
                           ('explicit-provider',standard_ua,'fixture','?keep=1&provider=1','raw'),
                           ('empty-provider',standard_ua,'fixture','?provider=&keep=1','raw'),
                           ('query',standard_ua,'fixture','?keep=1','raw')]
                    for label,agent,hwid,query,kind in cases:
                        with self.subTest(case=label):
                            status,body=fetch('/subscription/fixture'+query,{'User-Agent':agent,'x-hwid':hwid})
                            self.assertEqual(status,200)
                            if kind=='raw': self.assertTrue(raw_semantics(body)==baseline,'Unexpected provider payload: '+label)
                            else:
                                self.assertIn(b'proxy-providers:',body)
                                self.assertIn(b'https://deploy.example/subscription/fixture?provider=1',body)
                                self.assertNotIn(b'${',body)
                                if label=='full-profile': full_profile=body
                    provider_runtime(f'https://deploy.example:{self.public}/subscription/fixture',{},
                                     'full-profile-'+str(json_enabled),full_profile=full_profile)
                    status,body=fetch('/jsonsub/fixture',{'User-Agent':standard_ua,'x-hwid':'fixture'})
                    self.assertEqual(status,200 if json_enabled else 404)
                    if json_enabled: self.assertEqual(len(json.loads(body)),5)
                    if json_enabled:
                        self.ready(panel,('127.0.0.1',self.backends['ws']))
                        self.client('ws',server_log='provider-subscription-True.log')
                    status,body=fetch('/clash/fixture',{'User-Agent':standard_ua})
                    self.assertEqual(status,404,'Native Clash endpoint must remain disabled')
                    for path in ('/subscription/','/subscription/missing-fixture','/jsonsub/missing-fixture','/__clash_api'):
                        status,body=fetch(path,{'User-Agent':standard_ua,'x-hwid':'fixture'})
                        self.assertEqual(status,404)
                        self.assertNotIn(self.uuid.encode(),body)
                finally:
                    stop(panel); self.release_subscription_socket()
        self.assertEqual(len(raw_by_json),2)
        self.assertTrue(raw_by_json[0]==raw_by_json[1],'subJsonEnable changed the ordinary subscription')
        # Upstream enable=false preserves export links but must reject the unchanged credentials.
        with sqlite3.connect(self.root/'db/x-ui.db') as db:
            db.execute("UPDATE clients SET enable=0 WHERE sub_id='fixture'")
        panel=self.launch([self.xui],'disabled-subscription',env=env)
        self.ready(panel,('127.0.0.1',self.backends['sub']))
        self.ready(panel,('127.0.0.1',self.backends['ws']))
        try:
            status,body=fetch('/subscription/fixture',{'User-Agent':standard_ua,'x-hwid':'fixture'})
            self.assertEqual(status,200)
            self.assertTrue(raw_semantics(body)==raw_by_json[0],'Native disabled-client export changed')
            self.client('ws',server_log='disabled-subscription.log',expect_success=False)
            # Rotating sub_id revokes the previous ID: official x-ui no longer resolves it.
            replacement='replacement-'+os.urandom(12).hex()
            with sqlite3.connect(self.root/'db/x-ui.db') as db:
                db.execute("UPDATE clients SET sub_id=? WHERE sub_id='fixture'",(replacement,))
            for sid in ('fixture','unknown-'+os.urandom(12).hex()):
                for agent,hwid in ((standard_ua,'fixture'),('ClashMetaForAndroid/2.11.33.Meta','')):
                    status,body=fetch('/subscription/'+sid,{'User-Agent':agent,'x-hwid':hwid})
                    if hwid: self.assertEqual(status,404)
                    else:
                        self.assertEqual(status,200)  # Existing public template, not subscriber nodes.
                        self.assertIn(('/subscription/'+sid+'?provider=1').encode(),body)
                    for secret in (self.uuid,self.auth,self.private,replacement):
                        self.assertFalse(secret.encode() in body,'Unknown/revoked ID disclosed private data')
        finally:
            stop(panel); self.release_subscription_socket()
        self.passed.append('XKeen HTTP providers / full-profile routing / JSON independence')

    def test_real_mihomo_generated_template(self):
        # Execute the actual project endpoint that substitutes the subscription ID.
        template=self.root/'clash.yaml.tpl'
        template.write_text((ROOT/'assets/clash/clash.yaml').read_text().replace('${DOMAIN}','deploy.example').replace('${SUB_PATH}','subscription'))
        source=(ROOT/'assets/diagnostics/mtr-backend.py').read_text().replace('"/var/www/subpage/clash.yaml.tpl"',repr(str(template)))
        namespace={'__name__':'integration_clash'}
        exec(compile(source,'mtr-backend.py','exec'),namespace)
        server=ThreadingHTTPServer(('127.0.0.1',0),namespace['Handler'])
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close);self.addCleanup(server.shutdown)
        yaml=subprocess.check_output(['curl','-fsS','--noproxy','*','--max-time','10',f'http://127.0.0.1:{server.server_port}/api/clash?sub_id=fixture'],timeout=15)
        self.assertNotIn(b'${',yaml);self.assertIn(b'https://deploy.example/subscription/fixture?provider=1',yaml)
        path=self.root/'mihomo.yaml';path.write_bytes(yaml)
        result=subprocess.run([self.mihomo,'-t','-d',self.root/'mihomo-state','-f',path],capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        # provider=1 intentionally returns base64 URIs, not a standalone YAML config.
        self.assertEqual(len(base64.b64decode(self.provider,validate=True).decode().splitlines()),5)
        self.passed.append('Mihomo validation')
        self.nginx_config()
        xray=self.launch([self.xray,'run','-c',self.root/'server.json'],'mihomo-xray')
        self.ready(xray,('127.0.0.1',self.backends['trojan-grpc']))
        # The real x-ui provider remains the input; only public test endpoints are relocated.
        provider=base64.b64decode(self.provider,validate=True).decode()
        self.assertEqual(provider.count('@deploy.example:443'),4)
        self.assertEqual(provider.count('@cover.example:443'),1)
        payload=base64.b64encode(provider.replace('@deploy.example:443',f'@deploy.example:{self.public}').replace('@cover.example:443',f'@cover.example:{self.hysteria_port}').encode())
        class Provider(BaseHTTPRequestHandler):
            def do_GET(handler):
                handler.send_response(200); handler.send_header('Content-Length',str(len(payload)))
                handler.end_headers(); handler.wfile.write(payload)
            def log_message(handler,*args): pass
        provider_server=ThreadingHTTPServer(('127.0.0.1',0),Provider)
        threading.Thread(target=provider_server.serve_forever,daemon=True).start()
        self.addCleanup(provider_server.server_close);self.addCleanup(provider_server.shutdown)
        expression='(select(.network == "grpc") | .["grpc-opts"]["grpc-service-name"]) |= (split("|") | .[0])'
        snapshots=[]
        for enabled in (False,True):
            socks,controller=port(self.allocated_ports),port(self.allocated_ports)
            # Keep the actual generated template/provider overrides/groups. Replace external DNS/rules
            # and automatic probes only in this offline fixture, forcing the selected provider route.
            runtime=yaml.decode()
            for section in ('dns','rule-providers','rules'):
                runtime=re.sub(r'^'+section+r':.*?(?=^[A-Za-z][^\n]*:|\Z)','',runtime,flags=re.M|re.S)
            runtime=runtime.replace('mixed-port: 10000',f'mixed-port: {socks}').replace('allow-lan: true','allow-lan: false')
            runtime=runtime.replace('https://deploy.example/subscription/fixture?provider=1',
                                    f'http://127.0.0.1:{provider_server.server_port}/provider')
            runtime=runtime.replace('      enable: true','      enable: false').replace('    type: url-test','    type: select')
            runtime=re.sub(r'(url: )https://(?:www.gstatic.com|cp.cloudflare.com)/generate_204',
                           rf'\g<1>http://127.0.0.1:{self.origin.server_port}/health',runtime)
            if not enabled:
                runtime=runtime.replace("        - '"+expression+"'\n",'')
            # Read the *actual post-override mapping* through a harmless test-only name export.
            # Both variants use the same export. No test-side subscription/YAML proxy generator.
            runtime=runtime.replace('    health-check:',"        - '.name = tostring'\n    health-check:",1)
            runtime+=f'\nexternal-controller: 127.0.0.1:{controller}\nbind-address: 127.0.0.1\nrules:\n  - MATCH,🌍 VPN\n'
            runtime+='hosts:\n  deploy.example: 127.0.0.1\n  cover.example: 127.0.0.1\n'
            runtime+='tls:\n  custom-certifactes:\n    - '+json.dumps(self.cert.read_text())+'\n'
            path=self.root/f'mihomo-{enabled}.yaml';path.write_text(runtime)
            process=self.launch([self.mihomo,'-d',self.root/f'mihomo-{enabled}','-f',path],f'mihomo-{enabled}')
            self.ready(process,('127.0.0.1',controller));self.ready(process,('127.0.0.1',socks))
            def api(route,body=None):
                args=['curl','-fsS','--noproxy','*','--max-time','10']
                if body is not None: args+=['-X','PUT','--data-binary','@-','-H','Content-Type: application/json']
                return subprocess.check_output(args+[f'http://127.0.0.1:{controller}'+route],
                                               input=json.dumps(body).encode() if body is not None else None,timeout=15)
            deadline=time.monotonic()+15
            while True:
                proxies=json.loads(api('/providers/proxies/sub'))['proxies']
                if proxies: break
                self.assertIsNone(process.poll(),'Mihomo exited before provider readiness')
                if time.monotonic()>=deadline:
                    log=(self.root/f'mihomo-{enabled}.log').read_text().replace(self.auth,'[redacted]').replace(self.uuid,'[redacted]')
                    self.fail('Mihomo provider readiness deadline expired: '+log[-3000:])
                time.sleep(0.05)
            self.assertEqual(len(proxies),5)
            mappings={p['name'].split('\nname: ',1)[-1].split('\n',1)[0]:p['name'] for p in proxies}
            snapshots.append(mappings)
            grpc=next(p['name'] for p in proxies if 'type: trojan' in p['name'])
            api('/proxies/'+quote('🌍 VPN',safe=''),{'name':grpc})
            try:
                for iteration in range(10 if enabled else 1):
                    nonce='/mihomo-'+str(enabled)+'-'+str(iteration)+'-'+os.urandom(8).hex()
                    with socket.create_connection(('127.0.0.1',socks),timeout=5) as connection:
                        connection.settimeout(15)
                        def exact(size):
                            data=b''
                            while len(data)<size:
                                chunk=connection.recv(size-len(data))
                                if not chunk: raise EOFError('Mihomo SOCKS handshake EOF')
                                data+=chunk
                            return data
                        connection.sendall(b'\x05\x01\x00');self.assertEqual(exact(2),b'\x05\x00')
                        connection.sendall(b'\x05\x01\x00\x01'+socket.inet_aton('127.0.0.1')+self.origin.server_port.to_bytes(2,'big'))
                        reply=exact(4);self.assertEqual(reply[:2],b'\x05\x00')
                        exact(4 if reply[3]==1 else 16 if reply[3]==4 else exact(1)[0]);exact(2)
                        connection.sendall(f'GET {nonce} HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n'.encode())
                        received=b''
                        while chunk:=connection.recv(65536): received+=chunk
                    if enabled:
                        self.assertIn(nonce,self.origin_responses,'Mihomo did not reach origin')
                        self.assertEqual(received,self.origin_responses[nonce],'Mihomo fragmented response differs')
                        self.assertEqual(self.origin_requests.count(nonce),1)
                    else:
                        self.assertNotIn(nonce,self.origin_requests,'Unmodified pipe must not reach Tun-only nginx route')
                        self.assertNotIn(self.marker.encode(),received)
            finally: stop(process)
        self.assertEqual(snapshots[0].keys(),snapshots[1].keys())
        for name,before in snapshots[0].items():
            after=snapshots[1][name]
            # Mihomo's URI converter injects a random WS User-Agent before either override.
            # Compare every supplied/profile field; normalize only that consumer-generated default.
            if 'network: ws\n' in before:
                before=re.sub(r'(?m)^        User-Agent: .+$','        User-Agent: [consumer-random]',before)
                after=re.sub(r'(?m)^        User-Agent: .+$','        User-Agent: [consumer-random]',after)
            expected=before.replace('grpc-service-name: /10004/trojan|trojan-multi','grpc-service-name: /10004/trojan') if 'type: trojan' in before else before
            self.assertTrue(after==expected,'Provider changed unrelated settings: '+name)
        self.assertTrue(any('grpc-service-name: /10004/trojan\n' in m for m in snapshots[1].values()))
        self.passed.append('Mihomo provider gRPC: 10 byte-exact responses; other profiles unchanged')
