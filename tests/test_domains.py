"""Private Change Domains fixtures; real SQLite, certificates and nginx syntax."""
import base64
import copy
import hashlib
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import socket
import ssl
import shutil
import sqlite3
import subprocess
import tempfile
import time
import threading
import unittest
from unittest.mock import patch

from certificate_fixtures import function
from test_personal_xhttp import PANEL_DEFAULT_MASQUERADE, ROOT, MAIN, SHARED, cover_rate_snippets, render, seed
from test_integrated_features import domain_checks, helper
from release_contract import baseline

SOURCE = 'b'*40


def rendered_hook(panel, reality, source=None):
    renderer=function('render_certificate_hook',source) if source is not None else function('render_certificate_hook')
    return subprocess.check_output(['bash', '-c', renderer+'\nrender_certificate_hook "$1" "$2"',
                                    'fixture', panel, reality], text=True)


def rendered_dot(panel, ipv6):
    renderer = function('render_adguard_dot')
    return subprocess.check_output(['bash', '-c', renderer+'\nrender_adguard_dot "$1" 18082 "$2"',
                                    'fixture', panel, ipv6], text=True)


class DomainFixture:
    def __init__(self, root, legacy=False, optional=False, historical=False, ws_grpc='y'):
        self.root = Path(root); self.module = helper('domains')
        self.version='3.10.2' if legacy else '3.11.0'
        ref = 'v2.1.7' if legacy else 'f7f5cbbb2d00c1c0cdb2749745e2b4ff2aaf00c1'
        self.source=subprocess.check_output(['git','-c','safe.directory='+str(ROOT),'show',ref+':x-ui-latest.sh'],cwd=ROOT,text=True) if legacy or historical else (ROOT/'x-ui-latest.sh').read_text()
        self.calls = []; self.fault = None; self.fault_used = False
        self.services = {'x-ui': 'active', 'nginx': 'active', 'mtr-backend': 'active', 'certbot.timer': 'active'}
        self.panel = 'deploy.example'; self.reality = 'cover.example'
        for name in ('etc/x-ui', 'etc/nginx/sites-available', 'etc/nginx/sites-enabled', 'etc/nginx/snippets',
                     'etc/nginx/stream-enabled', 'etc/nginx/stream-sni.d', 'etc/nginx/stream-upstreams.d',
                     'etc/letsencrypt/renewal-hooks/deploy', 'root/cert/deploy.example',
                     'var/lib', 'var/backups/x-ui', 'var/www/acme', 'usr/local/x-ui/bin'):
            self.p('/'+name).mkdir(parents=True, exist_ok=True)
        self.write('/etc/os-release', 'ID=ubuntu\nVERSION_ID="24.04"\n')
        self.write('/usr/local/x-ui/x-ui', '#!/bin/sh\necho '+self.version+'\n', 0o755)
        self.write('/usr/bin/x-ui', '#!/bin/sh\nexit 0\n', 0o755)
        self.write('/etc/systemd/system/x-ui.service', '[Service]\nExecStart=/usr/local/x-ui/x-ui\nWorkingDirectory=/usr/local/x-ui/\n')
        self.p('/proc/54321').mkdir(parents=True)
        self.p('/proc/54321/exe').symlink_to(self.p('/usr/local/x-ui/x-ui'))
        self.write('/proc/54321/environ','')
        self.cert(self.panel); self.cert(self.reality)
        for name in ('fullchain.pem', 'privkey.pem'):
            self.p('/root/cert/'+self.panel+'/'+name).symlink_to('/etc/letsencrypt/live/'+self.panel+'/'+name)
        self.write(self.module.HOOK, rendered_hook(self.panel, self.reality,self.source), 0o755)
        for name, text in ((self.module.STREAM, render('cat > /etc/nginx/stream-enabled/stream.conf',self.source)),
                           (self.module.HTTP, render('cat > /etc/nginx/sites-available/80.conf',self.source)),
                           ('/etc/nginx/snippets/includes.conf', render(SHARED,self.source,INSTALL_WS_GRPC=ws_grpc)),
                           ('/etc/nginx/sites-available/'+self.panel, render(MAIN,self.source)),
                           ('/etc/nginx/sites-available/'+self.reality, render('cat > "/etc/nginx/sites-available/${reality_domain}"',self.source))):
            self.write(name, text)
        if not (legacy or historical):
            cover_rate_snippets(self.p('/etc/nginx'))
        for name in (self.panel, self.reality, '80.conf'):
            self.p('/etc/nginx/sites-enabled/'+name).symlink_to('/etc/nginx/sites-available/'+name)
        self.write('/etc/nginx/nginx.conf', 'load_module /usr/lib/nginx/modules/ngx_stream_module.so;\n'
                   'pid /run/nginx.pid; error_log stderr;\nevents {}\nhttp { include /etc/nginx/sites-enabled/*; }\n'
                   'stream { include /etc/nginx/stream-enabled/*.conf; }\n')
        # The actual map file is a dependency of the actual panel vhost.
        self.write('/etc/nginx/sites-available/00-maps.conf', render('cat > /etc/nginx/sites-available/00-maps.conf'))
        self.p('/etc/nginx/sites-enabled/00-maps.conf').symlink_to('/etc/nginx/sites-available/00-maps.conf')
        if 'sites-available/hysteria-cover.conf' in self.source:
            self.write(self.module.HYSTERIA, render('cat > /etc/nginx/sites-available/hysteria-cover.conf',self.source),0o600)
            self.p(self.module.HYSTERIA_ENABLED).symlink_to(self.module.HYSTERIA)
        self.p('/etc/nginx/snippets/x-ui-auto-optional').mkdir()
        self.write(self.module.CLASH, (ROOT/'assets/clash/clash.yaml').read_text().replace('${DOMAIN}', self.panel).replace('${SUB_PATH}', 'subscription'))
        self.write(self.module.DIAGNOSTICS, (ROOT/'assets/diagnostics/index.html').read_text().replace('__SERVER_DOMAIN__', self.panel))
        rows, hosts = seed(group_id=True,source=self.source,INSTALL_WS_GRPC=ws_grpc)
        with sqlite3.connect(self.p(self.module.DB)) as db:
            for table, records in (('inbounds', list(rows.values())), ('hosts', hosts)):
                names = list(records[0])
                extras = {'inbounds': {'node_id': 0, 'share_addr_strategy': '', 'share_addr': ''},
                          'hosts': {'snis': '[]', 'sni_shared_random': 1, 'host_header': '', 'cipher_suites': '["fixture-cipher"]',
                                    'mihomo_x25519': 1, 'override_sni_from_address': 0, 'keep_sni_blank': 0}}
                for key in extras[table]:
                    if key not in names: names.append(key)
                db.execute('CREATE TABLE '+table+' ('+','.join(name+(' INTEGER PRIMARY KEY' if name == 'id' else
                    ' INTEGER' if name in ('port', 'inbound_id', 'enable', 'node_id', 'sni_shared_random', 'mihomo_x25519',
                                          'override_sni_from_address', 'keep_sni_blank') else ' TEXT') for name in names)+')')
                for row in records:
                    values = {**extras[table], **row}
                    db.execute('INSERT INTO '+table+' VALUES ('+','.join('?' for _ in names)+')', [values[k] for k in names])
            db.execute('CREATE TABLE settings(id INTEGER PRIMARY KEY,key TEXT UNIQUE,value TEXT)')
            settings = dict(webListen='127.0.0.1', subListen='127.0.0.1', webPort='10002', subPort='10001',
                            webBasePath='/panel/', subPath='/subscription/', subJsonPath='/jsonsub/',
                            subURI='https://deploy.example/subscription/', subJsonURI='https://deploy.example/jsonsub/',
                            webDomain='', subDomain='', sessionMaxAge='171', fixtureUserSetting='preserve')
            for key in ('webCertFile', 'subCertFile', 'webKeyFile', 'subKeyFile'):
                settings[key] = '/root/cert/'+self.panel+'/'+('privkey.pem' if 'Key' in key else 'fullchain.pem')
            db.executemany('INSERT INTO settings(key,value) VALUES(?,?)', settings.items())
            db.execute('CREATE TABLE users(id INTEGER PRIMARY KEY,username TEXT,password TEXT,two_factor TEXT)')
            db.execute("INSERT INTO users VALUES(1,'fixture-user','fixture-hash','fixture-two-factor')")
            db.execute('CREATE TABLE clients(id INTEGER PRIMARY KEY,email TEXT,uuid TEXT,password TEXT,sub_id TEXT,client_host_rule_ids TEXT,enable INTEGER)')
            db.execute("INSERT INTO clients VALUES(77,'fixture','fixture-uuid','fixture-password','fixture-sub','[\"fixture-host\"]',1)")
            db.execute('CREATE TABLE client_inbounds(client_id INTEGER,inbound_id INTEGER,flow_override TEXT)')
            db.executemany('INSERT INTO client_inbounds VALUES(77,?,?)', [(r['id'], 'preserve-flow') for r in rows.values()])
            db.execute('CREATE TABLE client_traffics(id INTEGER,up INTEGER,down INTEGER)')
            db.execute('INSERT INTO client_traffics VALUES(77,123456,654321)')
        if optional:
            self.optional()
        self.operation = self.worker()
        context = self.operation.discover()
        if not legacy:
            marker = dict(format=1, layout='nginx-stream-v1', installed_by='source@'+SOURCE, source_ref=SOURCE,
                          **{key:context[key] for key in ('domains','inbound_roles','features')})
            self.write(self.module.MANIFEST, json.dumps(marker), 0o600)

    def p(self, path):
        return self.root/path.lstrip('/')

    def remove_optional_transports(self, roles=('ws', 'grpc')):
        marker_path = self.p(self.module.MANIFEST)
        marker = json.loads(marker_path.read_text())
        shared = self.p('/etc/nginx/snippets/includes.conf')
        text = shared.read_text()
        with sqlite3.connect(self.p(self.module.DB)) as db:
            for name in roles:
                iid = marker['inbound_roles'].pop(name)
                stream = json.loads(db.execute('SELECT stream_settings FROM inbounds WHERE id=?', (iid,)).fetchone()[0])
                route = (stream['wsSettings']['path'] if name == 'ws' else
                         stream['grpcSettings']['serviceName'].split('|')[0])
                text, count = re.subn(r'(?ms)^    location = '+re.escape(route)+r' \{.*?^    \}\n', '', text)
                if count != 1:
                    raise AssertionError('Expected one fixture location for '+name)
                for table in ('hosts', 'client_inbounds'):
                    db.execute('DELETE FROM '+table+' WHERE inbound_id=?', (iid,))
                db.execute('DELETE FROM inbounds WHERE id=?', (iid,))
        shared.write_text(text)
        marker_path.write_text(json.dumps(marker))

    def cdn(self, legacy=False, **host_fields):
        cdn=helper('xhttp-cdn'); path='/Independent12345/cookie'; port=12345
        with self.operation.connection(False) as db:
            row=dict(db.execute("SELECT * FROM inbounds WHERE id=?",(self.operation.discover()['inbound_roles']['xhttp'],)).fetchone())
            row.update(id=99,remark='user renamed this inbound',enable=0,listen='127.0.0.1',port=port,
                       tag='inbound-12345',stream_settings=json.dumps(cdn.inbound(port,path,'🇫🇮', dict(encryption='fixture', decryption='fixture'))['streamSettings']))
            if legacy:row['sniffing']=json.dumps(dict(enabled=True,destOverride=['http','tls'],routeOnly=False))
            db.execute('INSERT INTO inbounds ('+','.join(row)+') VALUES ('+','.join('?' for _ in row)+')',tuple(row.values()))
            host=dict(db.execute("SELECT * FROM hosts WHERE remark='xhttp'").fetchone())
            host.update(id=99,inbound_id=99,group_id='cdnfixture123456',remark='xhttp CDN',sni=self.panel,alpn='[]')
            if 'snis' in host and not legacy:
                host['snis'] = json.dumps([self.panel])
            host.update(host_fields)
            db.execute('INSERT INTO hosts ('+','.join(host)+') VALUES ('+','.join('?' for _ in host)+')',tuple(host.values()))
        snippet=cdn.nginx(port,path)
        if legacy:snippet=snippet.replace('    access_log off;\n','')
        self.write('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf',snippet,0o600)
        marker=json.loads(self.p(self.module.MANIFEST).read_text())
        marker['inbound_roles']['xhttp_cdn']=99;marker['features']['xhttp_cdn']=True
        marker['xhttp_cdn']=dict(port=port,path=path,host=host,snippet=snippet)
        self.write(self.module.MANIFEST,json.dumps(marker),0o600)

    def write(self, name, content, mode=0o644):
        path = self.p(name); path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content); path.chmod(mode)

    def telemt(self, includes=False, layout='legacy', site_digest=None, origin_port=18081):
        from telemt_fixtures import VHOSTS, ACME, HOOK, SITE_DIGEST
        domain = 'telegram.example'
        self.cert(domain)
        from configobj import ConfigObj
        live=self.p('/etc/letsencrypt/live/'+domain);archive=self.p('/etc/letsencrypt/archive/'+domain)
        for stem in ('cert','chain'):
            (archive/(stem+'1.pem')).write_bytes((archive/'fullchain1.pem').read_bytes())
            (live/(stem+'.pem')).symlink_to('../../archive/'+domain+'/'+stem+'1.pem')
        renewal=ConfigObj(str(self.p('/etc/letsencrypt/renewal/'+domain+'.conf')))
        for stem in ('cert','chain'):renewal[stem]='/etc/letsencrypt/live/'+domain+'/'+stem+'.pem'
        renewal['archive_dir']='/etc/letsencrypt/archive/'+domain
        renewal['renewalparams']['webroot_path']='/var/lib/telemt-web-manager-acme'
        renewal['renewalparams']['webroot_map']={domain:'/var/lib/telemt-web-manager-acme'}
        renewal.write()
        vhost=VHOSTS[layout].replace('telegram.example.com',domain)
        if site_digest is not None: vhost=vhost.replace(SITE_DIGEST,site_digest)
        if layout=='site': vhost=vhost.replace('    listen 127.0.0.1:18081;', f'    listen 127.0.0.1:{origin_port};')
        self.write('/etc/nginx/conf.d/telemt-web-manager.conf',vhost)
        self.write('/etc/nginx/conf.d/telemt-web-manager-acme.conf',ACME.replace('telegram.example.com',domain))
        self.write('/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager',HOOK,0o755)
        self.write('/var/lib/telemt/state','private fixture DATA',0o600)
        manifest='/var/lib/telemt-web-manager/manifest.json'
        self.write(manifest,json.dumps(dict(schema=1,domain=domain,public_ip='192.0.2.10',
            unit_sha256='a'*64,nginx_sha256=self.module.digest(vhost.encode()),
            acme_webroot='/var/lib/telemt-web-manager-acme')),0o600)
        self.p(manifest).parent.chmod(0o700)
        main = self.p('/etc/nginx/nginx.conf')
        main.write_text(main.read_text().replace('http {','http { include /etc/nginx/conf.d/*.conf;'))
        stream = self.p(self.module.STREAM).read_text()
        row = f'    {domain} twm_frontend; # telemt-web-manager\n'
        upstream = '\n# telemt-web-manager\nupstream twm_frontend { server 127.0.0.1:7444; }\n'
        if includes:
            if 'include /etc/nginx/stream-sni.d/*.conf;' not in stream:
                stream = stream.replace('    default', '    include /etc/nginx/stream-sni.d/*.conf;\n    default')
                stream = stream.replace('\nserver {','\ninclude /etc/nginx/stream-upstreams.d/*.conf;\n\nserver {')
            self.write('/etc/nginx/stream-sni.d/telemt-web-manager.conf',f'    {domain} twm_frontend;\n')
            self.write('/etc/nginx/stream-upstreams.d/telemt-web-manager.conf','upstream twm_frontend {\n    server 127.0.0.1:7444;\n}\n')
        else:
            close = stream.index('}')
            stream = stream[:close]+row+stream[close:close+1]+upstream+stream[close+1:]
        self.write(self.module.STREAM,stream)
        paths = ['/etc/nginx/conf.d/telemt-web-manager.conf','/etc/nginx/conf.d/telemt-web-manager-acme.conf',
                 '/etc/letsencrypt/renewal-hooks/deploy/telemt-web-manager','/var/lib/telemt/state',
                 manifest,
                 '/etc/letsencrypt/renewal/'+domain+'.conf',
                 *('/etc/letsencrypt/archive/'+domain+'/'+stem+'1.pem' for stem in ('cert','chain','fullchain','privkey'))]
        if includes: paths += ['/etc/nginx/stream-sni.d/telemt-web-manager.conf','/etc/nginx/stream-upstreams.d/telemt-web-manager.conf']
        if layout=='site':
            site='/var/www/telemt-web-manager/index.html'
            self.write(site,'TWPM original site fixture\n');paths.append(site)
        return {path:self.p(path).read_bytes() for path in paths}

    def cert(self, name):
        archive = self.p('/etc/letsencrypt/archive/'+name); archive.mkdir(parents=True, exist_ok=True)
        live = self.p('/etc/letsencrypt/live/'+name); live.mkdir(parents=True, exist_ok=True)
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes',
                        '-days', '1', '-subj', '/CN='+name, '-addext', 'subjectAltName=DNS:'+name,
                        '-out', str(archive/'fullchain1.pem'), '-keyout', str(archive/'privkey1.pem')], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for file in ('fullchain', 'privkey'):
            (live/(file+'.pem')).symlink_to('../../archive/'+name+'/'+file+'1.pem')
        self.write('/etc/letsencrypt/renewal/'+name+'.conf',
                   'fullchain = /etc/letsencrypt/live/'+name+'/fullchain.pem\nprivkey = /etc/letsencrypt/live/'+name+'/privkey.pem\n'
                   '[renewalparams]\nauthenticator = webroot\nwebroot_path = /var/www/acme\naccount = '+('a'*32)+'\nserver = https://acme.fixture/directory\n')
        for file in ('meta.json','private_key.json','regr.json'):
            account='/etc/letsencrypt/accounts/acme.fixture/directory/'+('a'*32)+'/'+file
            if not self.p(account).exists():self.write(account,'{}\n',0o600)

    def optional(self):
        vision = helper('vision'); domain = 'vision.example'; self.cert(domain)
        row = vision.inbound(domain, 14500, 14501, '/etc/letsencrypt/live/'+domain+'/fullchain.pem', '/etc/letsencrypt/live/'+domain+'/privkey.pem')
        with sqlite3.connect(self.p(self.module.DB)) as db:
            db.execute('INSERT INTO inbounds(id,protocol,listen,port,settings,stream_settings,enable,node_id) VALUES(98,?,?,?,?,?,?,0)',
                       (row['protocol'],row['listen'],row['port'],json.dumps(row['settings']),json.dumps(row['streamSettings']),1))
            db.execute("INSERT INTO hosts(id,inbound_id,group_id,address,port,security,sni) VALUES(98,98,'vision-group',?,443,'same',?)", (domain,domain))
            db.execute("INSERT INTO inbounds(id,protocol,listen,port,settings,stream_settings,enable,node_id,share_addr_strategy,share_addr) VALUES(100,'amneziawg','0.0.0.0',8443,'{}','',1,0,'custom',?)", (self.panel,))
        self.write(self.module.STREAM, vision.stream_config(self.p(self.module.STREAM).read_text(),domain,14500))
        self.write('/etc/nginx/sites-available/vision.conf', vision.fallback_config(domain,14501))
        self.write('/etc/nginx/sites-available/vision-acme.conf', vision.acme_config(domain,False))
        for name in ('vision.conf','vision-acme.conf'):
            self.p('/etc/nginx/sites-enabled/'+name).symlink_to('/etc/nginx/sites-available/'+name)
        self.write('/etc/letsencrypt/renewal-hooks/deploy/3x-ui-auto-nginx-vision', '# fixture retained '+domain+'\n',0o755)
        self.write(self.module.AGH, json.dumps(dict(domain=self.panel, path='adg-AbCdEf123456',
                                                   doh_path='dns-AbCdEf123456', data='preserve', version='v0.107.79')),0o600)
        self.write('/opt/AdGuardHome/AdGuardHome.yaml','users: [fixture-private-data]\n',0o600)
        self.write('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf','# fixture AdGuard route\n')
        self.write('/usr/local/lib/3x-ui-pro/managed-adguard.sh','# fixture installed helper; never executed\n',0o600)
        self.services['AdGuardHome'] = 'active'

    def updater_sandbox(self):
        self.dropin = '/etc/systemd/system/x-ui.service.d/10-xui-sandbox.conf'
        self.write('/etc/default/x-ui', 'XUI_ENABLE_FAIL2BAN=false\n', 0o600)
        self.write('/proc/54321/environ', 'XUI_ENABLE_FAIL2BAN=false\0')
        paths = '-/etc/x-ui -/var/log/x-ui -/usr/local/x-ui/bin -/usr/local/x-ui'
        self.write(self.dropin, f'# generated\n[Service]\nReadWritePaths={paths}\nReadWriteDirectories={paths}\n'
                   'SystemCallFilter=@system-service\nSystemCallErrorNumber=EPERM\n')
        return self.p(self.dropin)

    def worker(self):
        fixture = self
        class Worker(self.module.Operation):
            def run(self, *args, **kwargs):
                args = list(map(str,args)); fixture.calls.append((self.stage,args))
                key = ('backup' if args[:3] == ['bash','fixture-backup','backup'] else
                       ('delete-' if args[1] == 'delete' else 'issue-')+args[args.index('--cert-name')+1] if args[0] == 'certbot' else
                       self.stage+':'+':'.join(args[:3]))
                if fixture.fault and not fixture.fault_used and (fixture.fault == key or fixture.fault == self.stage):
                    fixture.fault_used = True
                    raise subprocess.CalledProcessError(1,args)
                if args == ['bash',self.checks,'amneziawg']:
                    return super().run(*args, **kwargs)
                if args[:2] == ['bash', '-c'] and args[3] == 'sandbox':
                    args[4] = ROOT/'assets/backup/x-ui-backup.sh'
                    return super().run(*args)
                if args[0] == 'bash' and args[2:] == ['baseline']:
                    return json.dumps(baseline()).encode()
                if args[0] == 'bash':
                    archive = fixture.p('/var/backups/x-ui/fixture.tar.gz'); archive.write_bytes(b'fixture-full-backup')
                    return json.dumps(dict(status='success',archive=str(archive))).encode() if args[2] == 'backup' else b'{}'
                if args[0].endswith('/usr/local/x-ui/x-ui'):
                    return (fixture.version+'\n').encode()
                if args[0] == 'certbot':
                    name = args[args.index('--cert-name')+1]
                    if args[1] == 'delete':
                        for folder in ('live','archive'): shutil.rmtree(fixture.p('/etc/letsencrypt/'+folder+'/'+name),ignore_errors=True)
                        fixture.p('/etc/letsencrypt/renewal/'+name+'.conf').unlink()
                    elif not fixture.p('/etc/letsencrypt/renewal/'+name+'.conf').exists(): fixture.cert(name)  # certbot keeps a valid lineage
                    return b''
                if args[0] == 'systemctl':
                    if args[1] == 'show':
                        if 'NeedDaemonReload' in args:
                            return b'no'
                        if 'UnitFileState' in args:
                            return ('ActiveState='+fixture.services[args[2]]+'\nUnitFileState=enabled\n').encode()
                        return (b'/etc/systemd/system/x-ui.service\n' if 'FragmentPath' in args else getattr(fixture,'dropin','').encode() if 'DropInPaths' in args else b'54321\n' if 'MainPID' in args else b'inactive\n')
                    if args[1] in ('stop','start'):
                        fixture.services[args[2]] = 'inactive' if args[1] == 'stop' else 'active'
                    return b''
                if args[0] == 'ss':
                    return b'LISTEN 0 128 127.0.0.1:10001 *:* pid=54321\nLISTEN 0 128 127.0.0.1:10002 *:* pid=54321\n'
                if args[0] == 'nginx':
                    if args[1]=='-T':
                        text=''
                        for path in fixture.p('/etc/nginx/sites-enabled').iterdir():
                            source=fixture.p(os.readlink(path)) if path.is_symlink() else path
                            text+='# configuration file /etc/nginx/sites-enabled/'+path.name+':\n'+source.read_text()+'\n'
                        return text.encode()
                    return b''
                raise AssertionError('Unexpected fixture command')
            def check(self, action, *args):
                fixture.calls.append((self.stage,[action,*args]))
                if action == 'amneziawg' and self.checks != 'fixture-checks':
                    return super().check(action, *args)
                if fixture.fault == self.stage and not fixture.fault_used:
                    fixture.fault_used=True
                    raise subprocess.CalledProcessError(1,[action])
                if action == 'render-hook':
                    return rendered_hook(*args)
                if action == 'render-hysteria':
                    return render('cat > /etc/nginx/sites-available/hysteria-cover.conf', reality_domain=args[0])
                if action == 'render-dot':
                    panel, port, ipv6 = args
                    if str(port) != '18082':
                        raise AssertionError('Unexpected fixture DNS port')
                    return rendered_dot(panel, ipv6)
                if action == 'hook':
                    if fixture.p(fixture.module.HOOK).read_text() != rendered_hook(*args):
                        raise fixture.module.Refusal('Unowned project hook.')
                if action == 'health':
                    if not all(v == 'active' for v in fixture.services.values()):
                        raise fixture.module.Refusal('Original services are unhealthy.')
                return ''
            def https_checks(self, context):
                fixture.calls.append((self.stage,['https',context['domains']['panel'],context['domains']['reality']]))
        return Worker('fixture-checks','fixture-backup',self.root)

    def state(self):
        with sqlite3.connect(self.p(self.module.DB)) as db:
            return {name: db.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall()
                    for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def change(self, panel=None, reality=None):
        context = self.operation.discover(); old = context['domains']
        self.operation.change(panel or old['panel'],reality or old['reality'],old['panel'],old['reality'],SOURCE)


class Domains(unittest.TestCase):
    def test_panel_saved_hysteria_cover_survives_change_domains_and_runtime_check(self):
        for historical, enabled in ((False, 1), (False, 0), (True, 1)):
            with self.subTest(historical=historical, enabled=enabled):
                f = self.fixture(historical=historical)
                identity = f.operation.discover()
                iid = identity['inbound_roles']['hysteria2']
                stream = identity['streams'][iid]
                hy = stream['hysteriaSettings']
                hy['masquerade'] = {**PANEL_DEFAULT_MASQUERADE, **hy.get('masquerade', {})}
                if not historical:
                    hy['masquerade'].update(xForwarded=False, content='retained inactive string body')
                with f.operation.connection(False) as db:
                    db.execute('UPDATE inbounds SET stream_settings=?,enable=? WHERE id=?',
                               (json.dumps(stream), enabled, iid))
                before = f.state()
                panel, reality = 'new-panel.example', 'new-cover.example'
                f.change(panel, reality)
                after = f.state()
                updated = f.operation.discover()
                domain = panel if historical else reality
                base = ('/root/cert/' if historical else '/etc/letsencrypt/live/') + domain
                stream['tlsSettings']['serverName'] = domain
                cert = stream['tlsSettings']['certificates'][0]
                cert.update(certificateFile=base+'/fullchain.pem', keyFile=base+'/privkey.pem')
                self.assertEqual(updated['streams'][iid], stream)
                self.assertEqual(updated['rows'][iid]['enable'], enabled)
                self.assertEqual(updated['hosts']['hysteria2'], {**identity['hosts']['hysteria2'], 'address': domain})
                for table in ('clients', 'client_inbounds', 'client_traffics'):
                    self.assertEqual(after[table], before[table])

                executable = '/usr/local/x-ui/bin/xray-linux-fixture'
                f.write(executable, '', 0o755)
                proc_exe = f.p('/proc/54321/exe')
                proc_exe.unlink()
                proc_exe.symlink_to(f.p(executable))
                f.write('/usr/local/x-ui/bin/ss', """#!/bin/sh
case "$2" in
    -lntup)
        printf '%s\n' 'tcp LISTEN 0 128 127.0.0.1:8443 *:* pid=54321'
        if [ "$HYSTERIA_ENABLED" = 1 ]; then
            printf '%s\n' 'udp UNCONN 0 0 0.0.0.0:443 *:* pid=54321'
        fi ;;
    -lxnp) printf '%s\n' 'u_str LISTEN 0 128 /dev/shm/uds2023.sock * pid=54321' ;;
esac
""", 0o755)
                runtime = function('check_configured_xray_runtime').replace('/etc/nginx/', str(f.p('/etc/nginx'))+'/')
                runtime = runtime.replace('/usr/local/x-ui/bin', str(f.p('/usr/local/x-ui/bin')))
                command = ['bash', '-c', runtime + '\nsystemctl() { return 0; }\n'
                           'check_configured_xray_runtime "$1"', 'fixture', str(f.p('/proc'))]
                env = {**os.environ, 'XUIDB': str(f.p(f.module.DB)), 'HYSTERIA_ENABLED': str(enabled),
                       'PATH': str(f.p('/usr/local/x-ui/bin'))+':'+os.environ['PATH']}
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                if historical:
                    f.write(f.module.HYSTERIA, 'fixture cover marker')
                    result = subprocess.run(command, env=env, capture_output=True, text=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('cover requires proxy mode', result.stderr)
                    with self.assertRaisesRegex(f.module.Refusal, 'Unexpected Hysteria2 static backend'):
                        f.change('unsafe.example')
                    self.assertEqual(f.state(), after)

    def test_fresh_managed_state_accepts_panel_fields_but_requires_cover(self):
        f = self.fixture()
        context = f.operation.discover()
        roles = context['inbound_roles']
        iid = roles['hysteria2']
        stage = f.root/'stage'
        stage.mkdir()
        (stage/'core-roles.json').write_text(json.dumps({
            role: [inbound, context['hosts'][role]['id']] for role, inbound in roles.items()
        }))
        stream = context['streams'][iid]
        hy = stream['hysteriaSettings']
        hy['masquerade'] = {**PANEL_DEFAULT_MASQUERADE, **hy['masquerade']}
        command = ['bash', '-c', function('write_managed_state')+'\nwrite_managed_state 1']
        env = {**os.environ, 'XUIDB': str(f.p(f.module.DB)), 'PANEL_STAGE': str(stage), 'CORE_RESULT': 'configured',
               'PROJECT_SOURCE_SHA': SOURCE, 'domain': f.panel, 'reality_domain': f.reality, 'mtr_backend_port': '40000'}
        marker = f.p(f.module.MANIFEST)
        for masq, success in ((hy['masquerade'], True), (PANEL_DEFAULT_MASQUERADE, False)):
            with self.subTest(success=success):
                hy['masquerade'] = masq
                with f.operation.connection(False) as db:
                    db.execute('UPDATE inbounds SET stream_settings=? WHERE id=?', (json.dumps(stream), iid))
                before = marker.read_bytes()
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                if success:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    state = json.loads(marker.read_text())
                    self.assertEqual(state['inbound_roles'], roles)
                    self.assertEqual(state['host_roles'], {role: host['id'] for role, host in context['hosts'].items()})
                    self.assertEqual(state['update_contract'], 1)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('cover requires proxy mode', result.stderr)
                    self.assertEqual(marker.read_bytes(), before)

    def test_hysteria_static_backend_unknown_objects_refuse_before_backup(self):
        for fault in ('root','proxy','host','backup','primary','link'):
            with self.subTest(fault=fault):
                f=self.fixture();path=f.p(f.module.HYSTERIA)
                if fault in ('backup','primary'):
                    path=f.p(f.module.STREAM);text=path.read_text()
                    text=text.replace('9443 backup','7443 backup') if fault=='backup' else text.replace(' max_fails=0','')
                elif fault=='link':
                    path=f.p(f.module.HYSTERIA_ENABLED);path.unlink();path.symlink_to('/etc/nginx/sites-available/'+f.panel);text=None
                else:
                    text=path.read_text()
                    if fault=='root':text=text.replace('/cover-reality','/cover-panel')
                    elif fault=='proxy':text=text.replace('try_files $uri $uri/ =404;','proxy_pass http://127.0.0.1:10002;')
                    else:text=text.replace('^cover\\.example$','^.+$')
                if text is not None:path.write_text(text)
                before=f.state()
                with self.assertRaises(f.module.Refusal):f.change('new.example')
                self.assertEqual(f.state(),before)
                self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] or args[0]=='certbot' for _,args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_subscription_switches_and_hwid_safe_selection(self):
        f=self.fixture(optional=True)
        op=f.operation
        op.https_checks=f.module.Operation.https_checks.__get__(op)
        with op.connection(False) as db:
            db.execute('ALTER TABLE clients ADD COLUMN limit_hwid INTEGER DEFAULT 0')
            db.execute('UPDATE clients SET limit_hwid=1')
            db.execute("INSERT INTO clients(id,sub_id,enable) VALUES(78,'eligible',1)")
            db.execute('INSERT INTO client_inbounds SELECT 78,inbound_id,flow_override FROM client_inbounds WHERE client_id=77')
        calls=[]
        def request(name,path,cert,**kwargs):
            if path.startswith(('/subscription/','/jsonsub/')):
                calls.append(path)
                self.assertNotIn('fixture-sub',path)
                if 'eligible' not in path:
                    if kwargs['headers']['User-Agent']=='mihomo' and '?' not in path:
                        return 200,('proxy-providers:\n  url: https://'+name+path+'?provider=1\n').encode()
                    return 404,b''
                if path.startswith('/jsonsub/'): return 200,b'[{"outbounds":[{}]}]'
                if kwargs['headers']['User-Agent']=='mihomo':return 200,f'proxy-providers: https://{name}/'.encode()
                return 200,b'vless://fixture'
            return 200,b'page'
        op.request=request
        for enabled,json_enabled,mode in ((False,True,'off'),(False,False,'off'),(True,False,'raw'),
                                          (True,True,'both'),(True,True,'limited'),(True,True,'empty')):
            with self.subTest(mode=mode,json_enabled=json_enabled):
                with op.connection(False) as db:
                    for key,value in (('subEnable',enabled),('subJsonEnable',json_enabled)):
                        db.execute('INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)',(key,str(value).lower()))
                    if mode=='limited':db.execute('UPDATE clients SET limit_hwid=2')
                    if mode=='empty':db.execute('DELETE FROM clients')
                calls.clear()
                run=op.run
                def listeners(*args,**kwargs):
                    if args[0]=='ss': return b'LISTEN 0 128 127.0.0.1:10002 *:* pid=54321\n'
                    return run(*args,**kwargs)
                with patch.object(op,'run',side_effect=listeners):
                    if not enabled:
                        op.https_checks(op.discover())
                    else:
                        with self.assertRaisesRegex(f.module.Refusal,'listeners'):
                            op.https_checks(op.discover())
                op.https_checks(op.discover())
                self.assertEqual(bool(calls),enabled)
                self.assertEqual(any(p.startswith('/jsonsub/') for p in calls),enabled and json_enabled)
                if mode in ('raw','both'): self.assertIn('/subscription/eligible',calls)
        op.request=lambda *a,**kw:(502,b'')
        with self.assertRaises(f.module.Refusal): op.https_checks(op.discover())

    def test_native_subscription_defaults_exclusions_and_broken_route(self):
        f=self.fixture(optional=True)
        op=f.operation
        calls=[]
        def request(name,path,cert,**kwargs):
            if path.startswith(('/subscription/', '/jsonsub/')):
                calls.append(path)
                if kwargs['headers']['User-Agent']=='mihomo' and '?' not in path:
                    return 200,('proxy-providers:\n  url: https://'+name+path+'?provider=1\n').encode()
                if 'eligible' not in path and 'rawonly' not in path: return 404,b''
                if broken: return 502,b''
                return (200,b'[{"outbounds":[{}]}]') if path.startswith('/jsonsub/') else (200,b'vless://fixture')
            return 200,b'page'
        op.request=request
        broken=False
        def check():
            calls.clear()
            f.module.Operation.https_checks(op,op.discover())
            return any(p.startswith('/subscription/') for p in calls),any(p.startswith('/jsonsub/') for p in calls)
        with op.connection(False) as db:
            db.execute('ALTER TABLE clients ADD COLUMN expiry_time INTEGER')
            db.execute('ALTER TABLE clients ADD COLUMN limit_hwid INTEGER DEFAULT 0')
            if 'exclude_from_sub' not in [v[1] for v in db.execute('pragma table_info(inbounds)')]:
                db.execute('ALTER TABLE inbounds ADD COLUMN exclude_from_sub INTEGER DEFAULT 0')
            db.execute("UPDATE inbounds SET exclude_from_sub=1 WHERE id IN (SELECT inbound_id FROM client_inbounds)")
            for cid,label,enabled,expiry,limit,iid in ((78,'expired',1,1,0,98),(79,'disabled',0,0,0,98),
                    (80,'hwid',1,0,3,98),(81,'rawonly',1,0,0,100),(82,'eligible',1,0,0,98)):
                db.execute('INSERT INTO clients(id,sub_id,enable,expiry_time,limit_hwid) VALUES(?,?,?,?,?)',
                           (cid,label,enabled,expiry,limit))
                db.execute('INSERT INTO client_inbounds VALUES(?,?,?)',(cid,iid,''))
        yes=('1','t','T','TRUE','true','True')
        no=('0','f','F','FALSE','false','False')
        for sub, js, expected in ([(None,None,(True,False)),('','',(True,False))]+
                [(value,value,(True,True)) for value in yes]+[(value,'1',(False,False)) for value in no]+
                [('1',value,(True,False)) for value in no]):
            with self.subTest(sub=sub,js=js):
                with op.connection(False) as db:
                    db.execute("DELETE FROM settings WHERE key IN ('subEnable','subJsonEnable')")
                    if sub is not None:
                        db.executemany('INSERT INTO settings(key,value) VALUES(?,?)',[('subEnable',sub),('subJsonEnable',js)])
                self.assertEqual(check(),expected)
                if expected[0]: self.assertIn('/subscription/rawonly',calls)
                if expected[1]: self.assertIn('/jsonsub/eligible',calls)
        broken=True
        with self.assertRaisesRegex(f.module.Refusal,'RAW'):check()
        broken=False
        with op.connection(False) as db:
            db.execute('UPDATE clients SET enable=0 WHERE id>=81')
        self.assertEqual(check(),(True,False))
        self.assertFalse(any(any(v in p for v in ('fixture-sub','hwid','expired','disabled')) for p in calls))

    def test_awg_enabled_and_disabled_in_all_domain_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            dispatcher = domain_checks(directory).read_text()
        for panel,reality in (('new.example',None),(None,'other.example'),('new.example','other.example')):
            for enabled in (0,1):
                for foreign in (False,True):
                    with self.subTest(panel=panel,reality=reality,enabled=enabled,foreign=foreign), \
                            ExitStack() as stack:
                        f=self.fixture(optional=True)
                        op=f.operation
                        with op.connection(False) as db:
                            db.execute("UPDATE inbounds SET enable=?,tag='inbound-8443-udp',settings=? WHERE id=100",
                                       (enabled,json.dumps({'server':{'fixture':'keep'}})))
                            db.execute("INSERT INTO client_inbounds VALUES(77,100,'keep')")
                        # Pass the socket to exactly one real process. The parent
                        # must close its copy before the production ss/PID check.
                        executable=f.p('/usr/local/x-ui/x-ui')
                        shutil.copy2('/bin/cat',executable)
                        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as listener:
                            if enabled or foreign:
                                listener.bind(('0.0.0.0',8443))
                            fd=listener.fileno()
                            process=stack.enter_context(subprocess.Popen([executable], stdin=subprocess.PIPE,
                                pass_fds=(fd,) if enabled and not foreign else ()))
                            if foreign:
                                other=stack.enter_context(subprocess.Popen(['/bin/cat'],stdin=subprocess.PIPE,pass_fds=(fd,)))
                                socket_fd=Path(f'/proc/{other.pid}/fd/{fd}')
                                original=socket_fd.readlink()
                        f.write('/tools/systemctl',f'''#!/bin/sh
case "$*" in
    'is-active --quiet x-ui') kill -0 {process.pid} ;;
    'show x-ui -p MainPID --value') echo {process.pid} ;;
    *) exit 1 ;;
esac
''',0o755)
                        op.checks=str(f.p('/tools/checks.sh'))
                        f.write('/tools/checks.sh',dispatcher.replace('export PATH=',f'export PATH={f.root}/tools:')
                                .replace('/usr/local/x-ui',str(executable.parent)).replace('/etc/',str(f.root)+'/etc/'),0o600)
                        before=f.state()
                        if enabled and foreign:
                            def files():
                                return {p:p.readlink() if p.is_symlink() else p.read_bytes()
                                        for p in f.root.rglob('*') if p.is_symlink() or p.is_file()}
                            saved=files()
                            with self.assertRaisesRegex(f.module.Refusal,'Managed amneziawg check failed'):
                                f.change(panel,reality)
                            self.assertEqual(op.stage,'checking original stack')
                            self.assertTrue(f.state()==before)
                            self.assertTrue(files()==saved,'Owner refusal changed the installation')
                        else:
                            f.change(panel,reality)
                        self.assertEqual(any(args==['bash',op.checks,'amneziawg'] for _,args in f.calls),bool(enabled))
                        if foreign:
                            self.assertIsNone(other.poll())
                            self.assertEqual(socket_fd.readlink(),original)
                        context=op.discover()
                        self.assertEqual(context['inbound_roles']['amneziawg'],100)
                        row=context['rows'][100]
                        self.assertEqual(row['enable'],enabled)
                        self.assertEqual(row['share_addr'],f.panel if enabled and foreign else panel or f.panel)
                        self.assertEqual(json.loads(row['settings'])['server']['fixture'],'keep')
                        for table in ('client_inbounds','clients'):
                            self.assertTrue(f.state()[table]==before[table])

    def test_disabled_awg_keeps_identity_and_skips_runtime_check(self):
        f=self.fixture(optional=True)
        with f.operation.connection(False) as db:
            db.execute('UPDATE inbounds SET enable=0 WHERE id=100')
        check=f.operation.check
        def verify(name,*args):
            self.assertNotEqual(name,'amneziawg')
            return check(name,*args)
        f.operation.check=verify
        f.change('new.example')
        current=f.operation.discover()
        self.assertEqual(current['rows'][100]['enable'],0)
        self.assertEqual(current['rows'][100]['share_addr'],'new.example')

    def test_change_domains_checks_only_enabled_vision_endpoint(self):
        f = self.fixture(optional=True)
        op = f.operation
        op.https_checks = f.module.Operation.https_checks.__get__(op)
        def request(name, path, cert, **kwargs):
            if name == 'vision.example':
                return 503, b''
            if path.startswith('/jsonsub/'):
                return 200, b'[{"outbounds":[{}]}]'
            if path.startswith('/subscription/'):
                if kwargs['headers']['User-Agent'] == 'mihomo':
                    return 200, f'proxy-providers: https://{name}/'.encode()
                return 200, b'vless://fixture'
            return 200, b'page'
        op.request = request
        with self.assertRaisesRegex(f.module.Refusal, 'Vision TLS fallback'):
            f.change('new.example')
        self.assertFalse(any(args[:3] == ['bash','fixture-backup','backup'] for _,args in f.calls))
        with op.connection(False) as db:
            db.execute('UPDATE inbounds SET enable=0 WHERE id=98')
        f.change('new.example')
        context = op.discover()
        self.assertEqual(context['domains']['panel'], 'new.example')
        self.assertEqual(context['rows'][98]['enable'], 0)
        f.p('/etc/nginx/sites-available/vision.conf').write_text('invalid')
        with self.assertRaisesRegex(f.module.Refusal, 'Vision artifacts'):
            f.change('next.example')

    def test_updater_sandbox_and_service_overrides(self):
        f = self.fixture()
        path = f.updater_sandbox()
        original = path.read_bytes()
        f.change('new.example')
        self.assertEqual(path.read_bytes(), original)
        preference = f.p('/etc/default/x-ui')
        environment = f.p('/proc/54321/environ')
        self.assertEqual(preference.read_text(), 'XUI_ENABLE_FAIL2BAN=false\n')
        preference.write_text('XUI_ENABLE_FAIL2BAN=true\n')
        environment.write_bytes(b'XUI_ENABLE_FAIL2BAN=true\0')
        f.operation.version_and_layout()
        for file in (preference, environment):
            saved = file.read_bytes()
            for override in (b'XUI_DB_FOLDER=/other', b'XUI_BIN_FOLDER=/other', b'XUI_ENABLE_FAIL2BAN=unknown'):
                with self.subTest(file=file.name, override=override):
                    file.write_bytes(override)
                    with self.assertRaisesRegex(f.module.Refusal, 'storage'):
                        f.operation.version_and_layout()
            file.write_bytes(saved)
        for override in ('ExecStart=\nExecStart=/other', 'Environment=XUI_DB_FOLDER=/other',
                         'User=nobody', 'ReadWritePaths=/other', 'EnvironmentFile=/other'):
            with self.subTest(override=override):
                path.write_bytes(original + override.encode() + b'\n')
                with self.assertRaisesRegex(f.module.Refusal, 'sandbox directives'):
                    f.operation.version_and_layout()
        path.write_bytes(original)
        unit = f.p('/etc/systemd/system/x-ui.service')
        before = unit.read_text()
        for override in (' User = nobody', ' ExecStart = /other', 'EnvironmentFile = /other'):
            unit.write_text(before + override + '\n')
            with self.assertRaises(f.module.Refusal):
                f.operation.version_and_layout()

    def test_scoped_domain_edits_preserve_disabled_core_roles(self):
        # Scoped edits preserve Disable; native listener health is independently
        # covered by the real integration suite.
        for reality_enabled, hy_enabled in ((0,1),(1,0),(0,0)):
            for panel, reality in (('new-panel.example',None),(None,'new-cover.example'),
                                   ('new-panel.example','new-cover.example')):
                with self.subTest(enabled=(reality_enabled,hy_enabled),panel=bool(panel),reality=bool(reality)):
                    f=self.fixture(); context=f.operation.discover()
                    roles=context['inbound_roles']
                    with f.operation.connection(False) as db:
                        db.execute('UPDATE inbounds SET enable=? WHERE id=?',(reality_enabled,roles['reality']))
                        db.execute('UPDATE inbounds SET enable=? WHERE id=?',(hy_enabled,roles['hysteria2']))
                    before=f.state();context=f.operation.discover()
                    previous_hy=context['streams'][roles['hysteria2']]
                    original_backend=f.p(f.module.HYSTERIA).read_bytes()
                    with f.operation.connection(True) as db:
                        edits=f.module.database_edits(db,context,panel or f.panel,reality or f.reality)
                    self.assertFalse(any(edit['column']=='enable' for edit in edits))
                    f.operation.database_update({'database':edits},True)
                    after=f.state()
                    with f.operation.connection(True) as db:
                        flags=dict(db.execute('SELECT id,enable FROM inbounds'))
                    self.assertEqual((flags[roles['reality']],flags[roles['hysteria2']]),(reality_enabled,hy_enabled))
                    with f.operation.connection(True) as db:
                        updated=f.module.database_context(db,panel or f.panel,reality or f.reality)
                    self.assertEqual(updated['streams'][roles['hysteria2']]['tlsSettings']['serverName'],reality or f.reality)
                    self.assertEqual(updated['hosts']['hysteria2']['address'],reality or f.reality)
                    if not reality:
                        self.assertEqual(updated['streams'][roles['hysteria2']],previous_hy)
                        self.assertEqual(f.p(f.module.HYSTERIA).read_bytes(),original_backend)
                    for table in ('users','clients','client_inbounds','client_traffics'):
                        self.assertEqual(before[table],after[table])
        for role in ('reality','hysteria2'):
            f=self.fixture();iid=f.operation.discover()['inbound_roles'][role]
            with f.operation.connection(False) as db:
                db.execute('DELETE FROM inbounds WHERE id=?',(iid,))
            with self.assertRaises(f.module.Refusal):f.operation.discover()

    def test_http_guard_formats_preserve_panel_reality_both_sequence_and_rollback(self):
        for historical in (False,True):
            with self.subTest(historical=historical):
                f=self.fixture(historical=historical,optional=True)
                before=f.state()
                for panel,reality in (('second-panel.example',None),(None,'second-cover.example'),
                                      ('third-panel.example','third-cover.example')):
                    f.change(panel,reality)
                    context=f.operation.discover()
                    for role in ('panel','reality'):
                        name=context['domains'][role]
                        text=f.p('/etc/nginx/sites-available/'+name).read_text()
                        self.assertEqual('return 444;' in text,historical)
                        if not historical:
                            self.assertIn('if ($host !~* ^'+name.replace('.',r'\.')+'$) { return 404; }',text)
                            self.assertIn('if ($ssl_server_name !~* ^'+name.replace('.',r'\.')+'$) { return 421; }',text)
                    names=f.operation.http_names(f.p(f.module.HTTP).read_text())
                    active=[context['domains'][role] for role in ('panel','reality')]
                    self.assertTrue(set(active) <= set(names))
                    self.assertTrue({f.panel,f.reality} <= set(names))
                    if not historical:self.assertEqual(names[:2],active)
                    for table in ('clients','client_inbounds','users','client_traffics'):
                        self.assertEqual(f.state()[table],before[table])
                files={name:f.p('/etc/nginx/sites-available/'+name).read_bytes()
                       for name in (context['domains']['panel'],context['domains']['reality'],'80.conf')}
                f.fault='verifying new stack'
                with self.assertRaises(subprocess.CalledProcessError):f.change('failed.example','failed-cover.example')
                for name,contents in files.items():self.assertEqual(f.p('/etc/nginx/sites-available/'+name).read_bytes(),contents)
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_unknown_http_guards_refuse_before_backup(self):
        for fault in ('host-dot','sni-dot','status','duplicate','http-dot','http-missing','extra-domain'):
            with self.subTest(fault=fault):
                f=self.fixture(); before=f.state()
                path=f.p(f.module.HTTP if fault.startswith('http-') else '/etc/nginx/sites-available/'+f.panel)
                text=path.read_text()
                if fault=='host-dot':text=text.replace('^deploy\\.example$','^deploy.example$',1)
                elif fault=='sni-dot':text=text.replace('if ($ssl_server_name !~* ^deploy\\.example$', 'if ($ssl_server_name !~* ^deploy.example$')
                elif fault=='status':text=text.replace('return 421;','return 200;')
                elif fault=='duplicate':text=text.replace('    if ($host !~*', '    if ($host !~* ^deploy\\.example$) { return 404; }\n    if ($host !~*',1)
                elif fault=='http-dot':text=text.replace('deploy\\.example','deploy.example')
                elif fault=='http-missing':text=re.sub(r'^    if \(\$host[^\n]*\n','',text,flags=re.M)
                else:text+='\n# deploy.example custom identity\n'
                path.write_text(text)
                with self.assertRaises(f.module.Refusal):f.change('new.example')
                self.assertEqual(f.state(),before)
                self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] or args[0]=='certbot' for _,args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_cover_contents_and_selections_survive_panel_reality_both_and_rollback(self):
        from test_cover_sites import helper as covers
        cover=covers()
        for new_vision in (False,True):
            f=self.fixture(optional=True)
            stage=f.root/'prepared-covers';web=f.p('/var/www/html');state=f.p('/etc/x-ui/cover-sites.json')
            cover.prepare(stage,state,['panel','reality','vision']);cover.publish(stage,web,state,['panel','reality','vision'])
            if new_vision:
                path=f.p('/etc/nginx/sites-available/vision.conf')
                path.write_text(helper('vision').fallback_config('vision.example',12001,root='/var/www/html/cover-vision'))
            before={r:cover.tree(web/('cover-'+r)) for r in ('panel','reality','vision')};choices=state.read_bytes()
            for panel,reality in (('second.example',None),(None,'second-cover.example'),('third.example','third-cover.example')):
                f.change(panel,reality)
                self.assertEqual({r:cover.tree(web/('cover-'+r)) for r in before},before)
                self.assertTrue(state.read_bytes()==choices,'Selection changed on domain switch')
            f.fault='switching:nginx:-t'
            with self.assertRaises(Exception):f.change('failed.example','failed-cover.example')
            self.assertEqual({r:cover.tree(web/('cover-'+r)) for r in before},before)
            self.assertTrue(state.read_bytes()==choices,'Selection changed on rollback')

    def fixture(self, **kwargs):
        temporary = tempfile.TemporaryDirectory(prefix='domain-operation-'); self.addCleanup(temporary.cleanup)
        return DomainFixture(temporary.name, **kwargs)

    def test_inline_twpm_refuses_early_without_changes(self):
        for historical in (False,True):
            with self.subTest(historical=historical):
                f=self.fixture(historical=historical);owned=f.telemt();before=f.state()
                stream=f.p(f.module.STREAM).read_bytes()
                with self.assertRaisesRegex(f.module.Refusal,'^stream.conf содержит старые inline-строки Telegram Web Proxy Manager\\. '
                                            'Обновите TWPM до текущей версии или удалите эти строки, затем повторите\\. Данные не менялись\\.$'):
                    f.change('new-panel.example','new-cover.example')
                self.assertTrue(f.state()==before,'Refusal changed SQLite')
                self.assertEqual(f.p(f.module.STREAM).read_bytes(),stream)
                self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Telemt files changed')
                self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] or args[0]=='certbot' for _,args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_telemt_include_panel_reality_both_and_verified_rollback(self):
        for mode in ('panel','reality','both'):
            with self.subTest(mode=mode):
                f=self.fixture()
                if mode=='both': f.cdn()
                owned=f.telemt(True); before=f.state(); stream=f.p(f.module.STREAM).read_text()
                marker_path = f.p(f.module.MANIFEST)
                marker = json.loads(marker_path.read_text())
                owned_hosts = {r:h['id'] for r,h in f.operation.discover()['hosts'].items() if r != 'xhttp_cdn'}
                extension = dict(update_contract=1, host_roles=owned_hosts,
                                 diagnostics=dict(diag_path='/fixture/',diag_token='fixture',mtr_backend_port=12345),
                                 install_options=dict(adguard_dot=False,security=True))
                marker.update(extension, source_ref='a'*40)
                marker_path.write_text(json.dumps(marker))
                f.change('new-panel.example' if mode!='reality' else None,'new-cover.example' if mode!='panel' else None)
                changed = json.loads(marker_path.read_text())
                self.assertTrue(all(changed[k] == marker[k] for k in (*extension, 'source_ref','installed_by')))
                self.assertEqual(changed['domain_change_source'], SOURCE)
                context=f.operation.discover()
                self.assertEqual(context['telemt']['domains'],['telegram.example'])
                self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Telemt files changed')
                self.assertEqual(f.p(f.module.STREAM).read_text().replace('new-panel.example',f.panel).replace('new-cover.example',f.reality),stream)
                for table in ('clients','client_inbounds','users','client_traffics'): self.assertEqual(f.state()[table],before[table])
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        with self.subTest(rollback=True):
            f=self.fixture();owned=f.telemt(True);before=f.state();stream=f.p(f.module.STREAM).read_bytes()
            f.fault='verifying new stack'
            with self.assertRaises(subprocess.CalledProcessError): f.change('new-panel.example','new-cover.example')
            self.assertEqual(f.state(),before)
            self.assertEqual(f.p(f.module.STREAM).read_bytes(),stream)
            self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Telemt files changed')
            self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
            self.assertTrue(all(value=='active' for value in f.services.values()))
            self.assertFalse(any('restore' in args for _,args in f.calls))

    def test_twpm_canonical_vhosts_panel_reality_both_and_rollback(self):
        for layout in ('legacy','keepalive','site'):
            for includes in (True,):
                for mode in ('panel','reality','both'):
                    with self.subTest(layout=layout,includes=includes,mode=mode):
                        f=self.fixture()
                        owned=f.telemt(includes,layout,site_digest='0123456789abcdef'*4 if includes and layout=='site' else None,
                                      origin_port=18082 if includes and layout=='site' else 18081)
                        before=f.state(); stream=f.p(f.module.STREAM).read_text()
                        f.change('new-panel.example' if mode!='reality' else None,
                                 'new-cover.example' if mode!='panel' else None)
                        self.assertEqual(f.operation.discover()['telemt']['domains'],['telegram.example'])
                        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'TWPM state changed')
                        self.assertEqual(f.p(f.module.STREAM).read_text().replace('new-panel.example',f.panel).replace('new-cover.example',f.reality),stream)
                        for table in ('clients','client_inbounds','users','client_traffics'):
                            self.assertTrue(f.state()[table]==before[table],'User state changed')
                        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
                if layout=='legacy': continue  # Existing A rollback coverage stays intact.
                with self.subTest(layout=layout,includes=includes,rollback=True):
                    f=self.fixture();owned=f.telemt(includes,layout);before=f.state()
                    stream=f.p(f.module.STREAM).read_bytes();f.fault='verifying new stack'
                    with self.assertRaises(subprocess.CalledProcessError): f.change('new-panel.example','new-cover.example')
                    self.assertTrue(f.state()==before,'Rollback changed user state')
                    self.assertEqual(f.p(f.module.STREAM).read_bytes(),stream)
                    self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Rollback changed TWPM state')
                    self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
                    self.assertTrue(all(value=='active' for value in f.services.values()))
                    self.assertFalse(any('restore' in args for _,args in f.calls))

    def test_twpm_changed_vhost_and_missing_manifest_keep_route(self):
        for includes in (True,):
            for change in ('vhost','manifest','acme'):
                with self.subTest(includes=includes,change=change):
                    f=self.fixture();owned=f.telemt(includes,'site',origin_port=18091)
                    if change=='vhost':
                        vhost=f.p('/etc/nginx/conf.d/telemt-web-manager.conf')
                        vhost.write_text(vhost.read_text().replace('    access_log off;','    access_log off;\n    add_header X-Custom twpm;',1))
                    elif change=='manifest':
                        f.p('/var/lib/telemt-web-manager/manifest.json').unlink()
                    else:
                        acme=f.p('/etc/nginx/conf.d/telemt-web-manager-acme.conf')
                        acme.write_text(acme.read_text().replace('access_log off;','access_log /var/log/twpm.log;'))
                    owned={path:f.p(path).read_bytes() for path in owned if f.p(path).exists()}
                    stream=f.p(f.module.STREAM).read_text()
                    f.change('new-panel.example','new-cover.example')
                    self.assertEqual(f.operation.discover()['telemt']['domains'],['telegram.example'])
                    self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'TWPM state changed')
                    self.assertEqual(f.p(f.module.STREAM).read_text().replace('new-panel.example',f.panel).replace('new-cover.example',f.reality),stream)

    def test_telemt_conflicts_and_unknown_routes_refuse_before_backup(self):
        for fault in ('panel-conflict','reality-conflict','unknown','mixed','include-position'):
            with self.subTest(fault=fault):
                f=self.fixture();f.telemt(True);before=f.state()
                stream=f.p(f.module.STREAM)
                if fault=='unknown': stream.write_text(stream.read_text()+'\nupstream unknown { server 127.0.0.1:7445; }\n')
                elif fault=='mixed':
                    stream.write_text(stream.read_text().replace('    default','    duplicate.example twm_frontend; # telemt-web-manager\n    default'))
                elif fault=='include-position':
                    directive='    include /etc/nginx/stream-sni.d/*.conf;\n'
                    stream.write_text(stream.read_text().replace(directive,'')+'\n'+directive)
                with self.assertRaises(f.module.Refusal):
                    f.change('telegram.example' if fault=='panel-conflict' else 'new.example',
                             'telegram.example' if fault=='reality-conflict' else None)
                self.assertEqual(f.state(),before)
                self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] or args[0]=='certbot' for _,args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        f=self.fixture();owned=f.telemt(True)
        f.change('nested.telegram.example')
        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Telemt files changed')

    def test_twpm_noncanonical_include_files_do_not_block(self):
        sni='/etc/nginx/stream-sni.d/telemt-web-manager.conf';upstream='/etc/nginx/stream-upstreams.d/telemt-web-manager.conf'
        for case in ('upstream-extra-parameter','sni-extra-host'):
            with self.subTest(case=case):
                f=self.fixture();f.telemt(True)
                if case=='upstream-extra-parameter':
                    f.write(upstream,'# TWPM future layout\nupstream twm_frontend {\n        server 127.0.0.1:7444 max_fails=0;\n}\n')
                else:
                    f.write(sni,'# TWPM future layout\ntelegram.example   twm_frontend ;\nwww.telegram.example twm_frontend; # alias\n')
                owned={path:f.p(path).read_bytes() for path in (sni,upstream)}
                hosts=f.operation.discover()['telemt']['domains']
                self.assertIn('telegram.example',hosts)
                if case=='sni-extra-host':
                    self.assertIn('www.telegram.example',hosts)
                    with self.assertRaises(f.module.Refusal):f.change('www.telegram.example')
                f.change('new-panel.example','new-cover.example')
                self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')
                self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'TWPM files changed')

    def test_twpm_files_changed_during_operation_do_not_block_rollback(self):
        f=self.fixture();f.telemt(True);before=f.state();stream=f.p(f.module.STREAM).read_bytes()
        vhost=f.p('/etc/nginx/conf.d/telemt-web-manager.conf');original=f.operation.issue
        def issue(name,previous):
            original(name,previous)
            vhost.write_text(vhost.read_text()+'# changed by TWPM during the operation\n')
        f.operation.issue=issue;f.fault='verifying new stack'
        with self.assertRaises(subprocess.CalledProcessError):f.change('new-panel.example','new-cover.example')
        self.assertTrue(f.state()==before,'Rollback changed SQLite')
        self.assertEqual(f.p(f.module.STREAM).read_bytes(),stream)
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        self.assertTrue(all(value=='active' for value in f.services.values()))
        self.assertIn('changed by TWPM',vhost.read_text())

    def test_old_journal_with_twpm_guards_and_summary_recovers(self):
        f=self.fixture();owned=f.telemt(True);before=f.state();stream=f.p(f.module.STREAM).read_bytes()
        f.fault='verifying new stack'
        with patch.object(f.operation,'recover',side_effect=RuntimeError('fixture interrupted recovery')),self.assertRaises(f.module.Refusal):
            f.change('new-panel.example','new-cover.example')
        record=json.loads(f.p(f.module.STATE+'/journal.json').read_text())
        self.assertEqual(record['phase'],'switching')
        # Shape written by the previous version: TWPM guards and a 'telemt' summary key.
        previous=('/etc/nginx/conf.d/telemt-web-manager.conf','/etc/nginx/conf.d/telemt-web-manager-acme.conf',
                  '/etc/nginx/stream-sni.d/telemt-web-manager.conf','/etc/nginx/stream-upstreams.d/telemt-web-manager.conf')
        files={name:f.operation.guard_value(name) for name in previous}
        record['guards'].update(files);record['guards']['/var/lib/telemt-web-manager/manifest.json']='0'*64
        for key in ('old','new'):record[key]['telemt']=dict(domain='telegram.example',files=files,layout='include')
        f.operation.journal(record)
        vhost=f.p(previous[0]);vhost.write_text(vhost.read_text()+'# changed by TWPM after the old journal\n')
        self.assertTrue(f.operation.recover())
        self.assertTrue(f.state()==before,'Recovery did not restore SQLite')
        self.assertEqual(f.p(f.module.STREAM).read_bytes(),stream)
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        self.assertTrue(all(value=='active' for value in f.services.values()))
        owned.pop(previous[0])
        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Recovery changed TWPM files')

    def test_twpm_domain_unknown_warns_and_continues(self):
        import contextlib, io
        f=self.fixture();f.telemt(True);sni='/etc/nginx/stream-sni.d/telemt-web-manager.conf'
        f.write(sni,'# no recognizable TWPM route\n')
        self.assertEqual(f.operation.discover()['telemt']['domains'],[])
        error=io.StringIO()
        with contextlib.redirect_stderr(error):f.change('new-panel.example')
        self.assertIn('WARN: no domain names found in /etc/nginx/stream-sni.d/*.conf; domain conflict check skipped.',error.getvalue())
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')

    def test_rollback_removes_new_lineages_and_retry_succeeds(self):
        f=self.fixture();before=f.state();f.fault='verifying new stack'
        with self.assertRaises(subprocess.CalledProcessError):f.change('new-panel.example','new-cover.example')
        self.assertTrue(f.fault_used,'Requested failure point was not exercised')
        self.assertTrue(f.state()==before,'Rollback changed SQLite')
        for name in ('new-panel.example','new-cover.example'):
            self.assertEqual(lineages(f,name),[])
            self.assertTrue(any(args[:2]==['certbot','delete'] and name in args for _,args in f.calls),'Lineage was not deleted by certbot')
        for name in (f.panel,f.reality):self.assertEqual(len(lineages(f,name)),3,'Original lineage must stay')
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        f.change('new-panel.example','new-cover.example')
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')

    def test_rollback_keeps_certificate_that_existed_before_the_operation(self):
        f=self.fixture();f.cert('new-panel.example')
        marker=json.loads(f.p(f.module.MANIFEST).read_text())
        marker['retained_domains']={'new-panel.example':hashlib.sha256(f.p('/etc/letsencrypt/renewal/new-panel.example.conf').read_bytes()).hexdigest()}
        f.write(f.module.MANIFEST,json.dumps(marker),0o600)
        f.fault='verifying new stack'
        with self.assertRaises(subprocess.CalledProcessError):f.change('new-panel.example','new-cover.example')
        self.assertTrue(f.fault_used,'Requested failure point was not exercised')
        self.assertEqual(len(lineages(f,'new-panel.example')),3,'Certificate from before the operation was deleted')
        self.assertEqual(lineages(f,'new-cover.example'),[])
        deleted=[args[args.index('--cert-name')+1] for _,args in f.calls if args[:2]==['certbot','delete']]
        self.assertEqual(deleted,['new-cover.example'])

    def test_recovery_journal_lineage_list_is_validated(self):
        for value in (['new-panel.example','new-cover.example','third.example'],['bad.example/'],'new-panel.example'):
            with self.subTest(value=value):
                f=self.fixture();f.fault='verifying new stack'
                with patch.object(f.operation,'recover',side_effect=OSError('fixture')),self.assertRaises(f.module.Refusal):
                    f.change('new-panel.example','new-cover.example')
                record=json.loads(f.p(f.module.STATE+'/journal.json').read_text())
                self.assertEqual(record['new_lineages'],['new-panel.example','new-cover.example'])
                record['new_lineages']=value;f.operation.journal(record)
                with self.assertRaises(f.module.Refusal):f.operation.recover()
                self.assertTrue(f.p(f.module.STATE+'/journal.json').exists())
                self.assertFalse(any(args[:2]==['certbot','delete'] for _,args in f.calls))
        f=self.fixture();f.fault='verifying new stack'
        with patch.object(f.operation,'recover',side_effect=OSError('fixture')),self.assertRaises(f.module.Refusal):
            f.change('new-panel.example','new-cover.example')
        record=json.loads(f.p(f.module.STATE+'/journal.json').read_text())
        record['new_lineages']=['deploy.example'];f.operation.journal(record)
        with self.assertRaises(f.module.Refusal):f.operation.recover()
        self.assertEqual(len(lineages(f,f.panel)),3,'Existing lineage must never be deleted')

    def test_regex_server_name_in_foreign_nginx_config_does_not_block(self):
        f=self.fixture()
        f.write('/etc/nginx/sites-available/foreign.conf',
                'server { server_name ~^(www\\.)?other\\.example$ "~^api[0-9]+\\.example$" $ssl_server_name; }\n')
        f.p('/etc/nginx/sites-enabled/foreign.conf').symlink_to('/etc/nginx/sites-available/foreign.conf')
        f.change('new-panel.example','new-cover.example')
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')

    def test_foreign_stream_include_files_do_not_block_but_their_names_do(self):
        def setup():
            f=self.fixture()
            f.write('/etc/nginx/stream-sni.d/other.conf','    other.example foreign_up; # not ours\n')
            f.write('/etc/nginx/stream-upstreams.d/other.conf','upstream foreign_up {\n    server 127.0.0.1:7555;\n}\n')
            f.write('/etc/nginx/stream-sni.d/ignored.txt','    ignored.example foreign_up;\n')
            return f,{path:f.p(path).read_bytes() for path in ('/etc/nginx/stream-sni.d/other.conf',
                      '/etc/nginx/stream-upstreams.d/other.conf','/etc/nginx/stream-sni.d/ignored.txt')}
        f,owned=setup()
        self.assertEqual(f.operation.discover()['telemt']['domains'],['other.example'])
        f.change('ignored.example','new-cover.example')
        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Foreign stream include files changed')
        for panel,reality in (('other.example',None),(None,'other.example')):
            f,_=setup();before=f.state()
            with self.assertRaises(f.module.Refusal):f.change(panel or 'new-panel.example',reality)
            self.assertTrue(f.state()==before,'Refusal changed SQLite')
            self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] or args[0]=='certbot' for _,args in f.calls))
            self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        f,_=setup();f.p('/etc/nginx/stream-sni.d/other.conf').unlink()
        f.write('/etc/nginx/stream-sni.d/deploy-clash.conf','    '+f.panel+' foreign_up;\n')
        with self.assertRaises(f.module.Refusal):f.operation.discover()

    def test_foreign_stream_files_with_loose_permissions_do_not_block(self):
        f=self.fixture()
        sni=f.p('/etc/nginx/stream-sni.d')
        f.write('/etc/nginx/stream-sni.d/other.conf','    other.example foreign_up;\n',0o664)
        f.write('/etc/nginx/stream-upstreams.d/other.conf','upstream foreign_up { server 127.0.0.1:7555; }\n',0o664)
        (sni/'broken.conf').mkdir()  # matches *.conf but cannot be read as text: skipped
        sni.chmod(0o750)
        owned={path:f.p(path).read_bytes() for path in ('/etc/nginx/stream-sni.d/other.conf','/etc/nginx/stream-upstreams.d/other.conf')}
        self.assertEqual(f.operation.discover()['telemt']['domains'],['other.example'])
        f.change('new-panel.example','new-cover.example')
        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Foreign stream include files changed')
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')

    def test_foreign_sni_file_without_stream_include_does_not_block_but_its_name_does(self):
        def setup():
            f=self.fixture();stream=f.p(f.module.STREAM).read_text()
            for directory in ('stream-sni.d','stream-upstreams.d'):
                stream=stream.replace('    include /etc/nginx/'+directory+'/*.conf;\n','').replace('include /etc/nginx/'+directory+'/*.conf;\n','')
            self.assertNotIn('include /etc/nginx/stream-',stream)
            f.write(f.module.STREAM,stream)
            f.write('/etc/nginx/stream-sni.d/other.conf','    other.example foreign_up;\n',0o664)
            return f
        f=setup()
        f.change('new-panel.example','new-cover.example')
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')
        for panel,reality in (('other.example',None),(None,'other.example')):
            f=setup();before=f.state()
            with self.assertRaises(f.module.Refusal):f.change(panel or 'new-panel.example',reality)
            self.assertTrue(f.state()==before,'Refusal changed SQLite')
            self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] or args[0]=='certbot' for _,args in f.calls))
            self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_twpm_sni_file_without_conf_d_include_does_not_block(self):
        f=self.fixture();owned=f.telemt(True)
        main=f.p('/etc/nginx/nginx.conf');text=main.read_text()
        self.assertIn('include /etc/nginx/conf.d/*.conf;',text)
        main.write_text(text.replace(' include /etc/nginx/conf.d/*.conf;',''))
        f.change('new-panel.example','new-cover.example')
        self.assertEqual(f.operation.discover()['telemt']['domains'],['telegram.example'])
        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'TWPM files changed')

    def test_old_and_new_empty_stream_contracts_keep_reality_xver(self):
        for historical in (False,True):
            with self.subTest(historical=historical):
                f=self.fixture(historical=historical)
                f.change('new-panel.example','new-cover.example')
                context=f.operation.discover()
                reality=context['streams'][context['inbound_roles']['reality']]['realitySettings']
                self.assertEqual(reality['xver'],0 if historical else 1)
                self.assertEqual('proxy_protocol;' in f.p('/etc/nginx/sites-available/new-cover.example').read_text(),not historical)
                self.assertIsNone(context['telemt'])
        f=self.fixture()
        with f.operation.connection(False) as db:
            iid=f.operation.discover()['inbound_roles']['reality']
            db.execute("UPDATE inbounds SET stream_settings=json_set(stream_settings,'$.realitySettings.xver',0) WHERE id=?",(iid,))
        with self.assertRaises(f.module.Refusal): f.change('new.example')
        self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] for _,args in f.calls))

    def test_native_telemt_https_sni_proxy_chain_survives_changes_and_rollback(self):
        from test_real_integration import stop
        nginx=os.environ['NGINX_BIN']; observed=[]
        class Backend(BaseHTTPRequestHandler):
            def do_GET(self):
                observed.append((self.headers.get('Host'),self.headers.get('X-Forwarded-For')))
                self.send_response(200);self.send_header('Content-Length','12');self.end_headers();self.wfile.write(b'telemt-route')
            def log_message(self,*args): pass
        backend=ThreadingHTTPServer(('127.0.0.1',18080),Backend)
        self.addCleanup(backend.server_close);self.addCleanup(backend.shutdown)
        threading.Thread(target=backend.serve_forever,daemon=True).start()
        for layout,includes in (('legacy',True),('site',True)):
            with self.subTest(layout=layout,includes=includes):
                f=self.fixture(optional=not includes,historical=not includes)
                if includes:f.cdn()
                owned=f.telemt(includes,layout);before=f.state()
                with socket.socket() as sock, socket.socket() as http_sock:
                    sock.bind(('127.0.0.1',0));public=sock.getsockname()[1]
                    http_sock.bind(('127.0.0.1',0));http_port=http_sock.getsockname()[1]
                runtime=f.root/'native-nginx';runtime.mkdir();(runtime/'logs').mkdir()
                tree=runtime/'etc/nginx';pid=runtime/'nginx.pid'
                def translate(tree):
                    for path in list(tree.rglob('*')):
                        if path.is_symlink():
                            target=os.readlink(path)
                            if target.startswith('/etc/nginx/'):
                                path.unlink();path.symlink_to(tree/target.removeprefix('/etc/nginx/'))
                    for path in tree.rglob('*'):
                        if path.is_file() and not path.is_symlink():
                            text=path.read_text().replace('/etc/nginx/',str(tree)+'/')
                            text=text.replace('/etc/letsencrypt/',str(f.p('/etc/letsencrypt'))+'/')
                            text=text.replace('/var/www/telemt-web-manager',str(f.p('/var/www/telemt-web-manager')))
                            text=text.replace('listen     443;',f'listen 127.0.0.1:{public};').replace('listen     [::]:443;',f'listen [::1]:{public};')
                            text=text.replace('listen 80;',f'listen 127.0.0.1:{http_port};').replace('listen [::]:80;',f'listen [::1]:{http_port};')
                            text=text.replace('pid /run/nginx.pid;',f'worker_processes 1; daemon off; pid {pid};')
                            text=text.replace('error_log stderr;','error_log stderr notice;')
                            text=text.replace('/run/3x-ui-hysteria-cover.sock',str(runtime/'hysteria-cover.sock'))
                            path.write_text(text)
                def render_runtime():
                    if tree.exists():shutil.rmtree(tree)
                    shutil.copytree(f.p('/etc/nginx'),tree,symlinks=True)
                    translate(tree)
                render_runtime()
                config=tree/'nginx.conf'
                log=open(runtime/'process.log','wb');self.addCleanup(log.close)
                process=subprocess.Popen([nginx,'-p',str(runtime)+'/', '-c',str(config)],stdout=log,stderr=log,start_new_session=True)
                self.addCleanup(stop,process)
                deadline=time.monotonic()+5
                while not pid.exists() and process.poll() is None and time.monotonic()<deadline:time.sleep(.02)
                self.assertIsNone(process.poll(),'Private native nginx failed to start')
                original=f.operation.run
                def run(*args,**kwargs):
                    if args[0]=='nginx':
                        if len(args)>2:
                            candidate=Path(args[-1]).parent
                            # Existing candidate_nginx already rewrites its
                            # include tree; only test TLS paths are relocated.
                            for path in candidate.rglob('*'):
                                if path.is_file() and not path.is_symlink():
                                    path.write_text(path.read_text().replace('/etc/letsencrypt/',str(f.p('/etc/letsencrypt'))+'/'))
                            return subprocess.check_output([nginx,*map(str,args[1:])],stderr=subprocess.STDOUT,timeout=15)
                        render_runtime()
                        validation=config.with_name('validation.conf')
                        validation.write_text(config.read_text().replace(str(pid),str(runtime/'validation.pid')))
                        result=subprocess.check_output([nginx,args[1],'-p',str(runtime)+'/', '-c',str(validation)],stderr=subprocess.STDOUT,timeout=15)
                        return result.replace(str(tree).encode(),b'/etc/nginx')
                    result=original(*args,**kwargs)
                    if list(args)==['systemctl','reload','nginx']:
                        render_runtime()
                        previous=re.findall(r'start worker process ([0-9]+)',(runtime/'process.log').read_text())[-1]
                        subprocess.run([nginx,'-s','reload','-p',str(runtime)+'/', '-c',str(config)],check=True,capture_output=True,timeout=15)
                        deadline=time.monotonic()+5
                        while time.monotonic()<deadline:
                            current=(runtime/'process.log').read_text()
                            if 'worker process '+previous+' exited with code 0' in current:break
                            time.sleep(.02)
                        else:self.fail('Native nginx worker reload did not complete')
                    return result
                f.operation.run=run
                def probe(ipv6=False):
                    ctx=ssl.create_default_context(cafile=str(f.p('/etc/letsencrypt/live/telegram.example/fullchain.pem')))
                    ctx.set_alpn_protocols(['http/1.1'])
                    raw=socket.create_connection(('::1' if ipv6 else '127.0.0.1',public),timeout=5,
                                                 source_address=None if ipv6 else ('127.0.0.2',0))
                    with ctx.wrap_socket(raw,server_hostname='telegram.example') as tls:
                        tls.sendall(b'GET / HTTP/1.1\r\nHost: telegram.example\r\nX-Forwarded-For: 203.0.113.90\r\nConnection: close\r\n\r\n')
                        response=b''
                        while chunk:=tls.recv(4096):response+=chunk
                    self.assertIn(b'200 OK',response);self.assertTrue(response.endswith(b'telemt-route'))
                    self.assertEqual(observed[-1],('telegram.example','::1' if ipv6 else '127.0.0.2'))
                try:
                    probe();probe(True)
                    for panel,reality in (('second.example',None),(None,'second-cover.example'),('third.example','third-cover.example')):
                        f.change(panel,reality);probe();probe(True)
                        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Telemt files changed')
                        current=f.operation.discover()['domains']['panel']
                        ctx=ssl.create_default_context(cafile=str(f.p('/etc/letsencrypt/live/'+current+'/fullchain.pem')))
                        with ctx.wrap_socket(socket.create_connection(('127.0.0.1',public),timeout=5),server_hostname=current):pass
                    prior=f.state();stream=f.p(f.module.STREAM).read_bytes();f.fault='verifying new stack'
                    with self.assertRaises(subprocess.CalledProcessError):f.change('failed.example','failed-cover.example')
                    self.assertEqual(f.state(),prior);self.assertEqual(f.p(f.module.STREAM).read_bytes(),stream)
                    probe();probe(True)
                    self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Telemt files changed')
                    for table in ('clients','users','client_inbounds','client_traffics'):self.assertEqual(f.state()[table],before[table])
                finally:stop(process)

    def test_change_domains_uses_host_roles_id_and_refuses_lookalike(self):
        for case in ('historical', 'exact', 'lookalike', 'missing row', 'other inbound',
                     'missing map', 'missing role', 'invalid id', 'oversized id', 'changed port', 'changed security'):
            with self.subTest(case=case):
                f = self.fixture()
                context = f.operation.discover()
                host = context['hosts']['xhttp']
                role_ids = {name: row['id'] for name, row in context['hosts'].items()}
                if case != 'historical':
                    marker = json.loads(f.p(f.module.MANIFEST).read_text())
                    marker.update(update_contract=1, host_roles=role_ids,
                                  diagnostics=dict(diag_path='/fixture/', diag_token='fixture', mtr_backend_port=12345),
                                  install_options=dict(adguard_dot=False, security=False))
                    if case == 'missing map':
                        del marker['host_roles']
                    if case == 'missing role':
                        del role_ids['xhttp']
                    if case == 'invalid id':
                        role_ids['xhttp'] = str(host['id'])
                    if case == 'oversized id':
                        role_ids['xhttp'] = 2**63
                    if case == 'other inbound':
                        role_ids['xhttp'] = role_ids['reality']
                    f.write(f.module.MANIFEST, json.dumps(marker), 0o600)

                with sqlite3.connect(f.p(f.module.DB)) as db:
                    if case == 'lookalike':
                        db.execute("UPDATE hosts SET address='user.example' WHERE id=?", (host['id'],))
                        lookalike = dict(host, id=501, group_id='other-group')
                        columns = ','.join(lookalike)
                        values = ','.join('?' for _ in lookalike)
                        db.execute(f'INSERT INTO hosts ({columns}) VALUES ({values})', tuple(lookalike.values()))
                    if case == 'missing row':
                        db.execute('DELETE FROM hosts WHERE id=?', (host['id'],))
                    if case == 'changed port':
                        db.execute('UPDATE hosts SET port=444 WHERE id=?', (host['id'],))
                    if case == 'changed security':
                        db.execute("UPDATE hosts SET security='same' WHERE id=?", (host['id'],))

                if case in ('historical', 'exact'):
                    f.change('new.example')
                    actual = f.operation.discover()['hosts']['xhttp']
                    self.assertEqual(actual, dict(host, address='new.example'))
                    continue

                def files():
                    return {path: os.readlink(path) if path.is_symlink() else path.read_bytes()
                            for directory in ('/etc/nginx', '/etc/letsencrypt', '/root/cert', '/var/lib')
                            for path in f.p(directory).rglob('*') if path.is_symlink() or path.is_file()}

                before = f.state()
                before_files = files()
                f.calls.clear()
                with self.assertRaises(f.module.Refusal):
                    f.operation.change('new.example', f.reality, f.panel, f.reality, SOURCE)
                self.assertEqual(f.operation.stage, 'recognizing managed configuration')
                self.assertTrue(f.state() == before, 'Refusal changed SQLite')
                self.assertTrue(files() == before_files, 'Refusal changed nginx, certificates or journal')
                self.assertFalse(any(args[:3] == ['bash', 'fixture-backup', 'backup'] or args[0] == 'certbot'
                                     for _, args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_cdn_managed_single_sni(self):
        f = self.fixture()
        f.cdn()
        context = f.operation.discover()
        initial, = context['cdn_hosts']
        inbound = context['rows'][context['inbound_roles']['xhttp_cdn']]
        self.assertEqual(inbound['enable'], 0)
        self.assertEqual(int(initial['is_disabled']), 0)
        self.assertEqual(initial, context['manifest']['xhttp_cdn']['host'])
        self.assertEqual((initial['address'], initial['sni'], json.loads(initial['snis'])),
                         (f.panel, f.panel, [f.panel]))
        for panel, reality in (('second.example', None), ('third.example', None),
                               ('fourth.example', 'next-cover.example')):
            f.change(panel, reality)
            context = f.operation.discover()
            actual, = context['cdn_hosts']
            saved = context['manifest']['xhttp_cdn']['host']
            self.assertEqual(context['rows'][inbound['id']], inbound)
            self.assertEqual(actual, saved)
            self.assertEqual((actual['address'], actual['sni']), (panel, panel))
            self.assertEqual((json.loads(actual['snis']), json.loads(saved['snis'])), ([panel], [panel]))
            self.assertEqual(actual, dict(initial, address=panel, sni=panel, snis=json.dumps([panel])))

    def test_cdn_edits_while_switch_is_pending(self):
        for moment, field in (('after-backup', 'snis'), ('after-plan', 'remark'), ('after-plan', 'snis')):
            with self.subTest(moment=moment, field=field):
                f = self.fixture()
                f.cdn()
                op = f.operation
                saved = op.discover()['manifest']['xhttp_cdn']['host']
                value = json.dumps([f.panel, 'extra.example']) if field == 'snis' else 'edited'
                expected = {**saved, field: value}
                edited = []
                original = op.https_checks
                candidate = op.candidate_nginx

                def edit():
                    with op.connection(False) as db:
                        db.execute('UPDATE hosts SET '+field+'=? WHERE id=?', (value, saved['id']))
                    edited.append(True)

                def https(context):
                    original(context)
                    if moment == 'after-backup' and op.stage == 'checking stack after Backup':
                        edit()

                def validate(record):
                    candidate(record)
                    if moment == 'after-plan' and op.stage == 'validating complete candidate nginx':
                        edit()

                with patch.object(op, 'https_checks', https), patch.object(op, 'candidate_nginx', validate):
                    f.change('second.example')
                self.assertEqual(edited, [True])
                current = op.discover()
                self.assertEqual(current['domains']['panel'], 'second.example')
                self.assertEqual(current['cdn_hosts'], [expected])
                self.assertEqual(current['manifest']['xhttp_cdn']['host'], saved)
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_cdn_journal_failure_preserves_original_stack(self):
        f = self.fixture()
        f.cdn()
        before, services = f.state(), f.services.copy()
        manifest = f.p(f.module.MANIFEST).read_bytes()
        write = f.operation.journal

        def fail_cdn_journal(record):
            if record['phase'] == 'switching' and any(i['column'] == 'snis' for i in record['database']):
                raise OSError('fixture CDN journal failure')
            write(record)

        with patch.object(f.operation, 'journal', fail_cdn_journal), self.assertRaisesRegex(OSError, 'fixture CDN journal failure'):
            f.change('second.example')
        self.assertEqual(f.state(), before)
        self.assertEqual(f.services, services)
        self.assertEqual(f.p(f.module.MANIFEST).read_bytes(), manifest)
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_cdn_maximum_switch_and_recovery(self):
        f = self.fixture(optional=True)
        f.cdn(id=101)
        with f.operation.connection(False) as db:
            db.execute("UPDATE settings SET value=? WHERE key IN ('webDomain','subDomain')", (f.panel,))
        before = f.state()
        services = f.services.copy()
        manifest = f.p(f.module.MANIFEST)
        original = manifest.read_bytes()
        journal = f.p(f.module.STATE+'/journal.json')
        panel, reality = 'second.example', 'second-cover.example'
        f.fault = 'switching:nginx:-t'
        with patch.object(f.operation, 'recover', side_effect=RuntimeError('interrupted recovery')), self.assertRaises(f.module.Refusal):
            f.change(panel, reality)
        self.assertTrue(f.fault_used)
        record = json.loads(journal.read_text())
        self.assertEqual(record['phase'], 'switching')
        self.assertEqual(len(record['database']), 21)
        self.assertEqual(manifest.read_bytes(), original)
        with f.operation.connection(True) as db:
            host = db.execute('SELECT address,sni,snis FROM hosts WHERE id=101').fetchone()
            self.assertEqual(tuple(host), (panel, panel, json.dumps([panel])))

        switched = f.state()
        f.operation.journal(dict(record, database=record['database'] + [record['database'][0]]))
        with self.assertRaisesRegex(f.module.Refusal, 'bounded SQLite recovery list'):
            f.operation.recover()
        self.assertEqual(f.state(), switched)
        self.assertTrue(journal.exists())
        f.operation.journal(record)
        self.assertTrue(f.operation.recover())
        self.assertFalse(f.operation.recover())
        self.assertEqual(f.state(), before)
        self.assertEqual(f.services, services)
        self.assertEqual(manifest.read_bytes(), original)
        f.change(panel, reality)
        context = f.operation.discover()
        self.assertEqual(context['cdn_hosts'], [context['manifest']['xhttp_cdn']['host']])
        self.assertEqual(json.loads(context['cdn_hosts'][0]['snis']), [panel])

    def test_cdn_recovery_preserves_independent_sni_list(self):
        f = self.fixture()
        f.cdn()
        journal = f.p(f.module.STATE+'/journal.json')
        f.fault = 'switching:nginx:-t'
        with patch.object(f.operation, 'recover', side_effect=RuntimeError('interrupted recovery')), self.assertRaises(f.module.Refusal):
            f.change('second.example')
        self.assertTrue(f.fault_used)
        pending = journal.read_bytes()
        with f.operation.connection(False) as db:
            db.execute('UPDATE hosts SET snis=? WHERE id=99', (json.dumps(['custom.example']),))
        changed = f.state()
        with self.assertRaisesRegex(f.module.Refusal, 'SQLite changed independently'):
            f.operation.recover()
        self.assertEqual(f.state(), changed)
        self.assertEqual(journal.read_bytes(), pending)

    def test_cdn_reality_only_and_legacy_sni_storage(self):
        for value in ('absent', None, '', '[]', '[ ]', 'single'):
            with self.subTest(value=value):
                f = self.fixture()
                if value == 'absent':
                    with f.operation.connection(False) as db:
                        db.execute('ALTER TABLE hosts DROP COLUMN snis')
                    f.cdn()
                elif value == 'single':
                    f.cdn(snis=json.dumps([f.panel], indent=2))
                else:
                    f.cdn(snis=value)
                context = f.operation.discover()
                initial, = context['cdn_hosts']
                self.assertEqual(initial, context['manifest']['xhttp_cdn']['host'])
                f.change(reality='second-cover.example')
                context = f.operation.discover()
                self.assertEqual(context['cdn_hosts'], [initial])
                self.assertEqual(context['manifest']['xhttp_cdn']['host'], initial)
                panel = 'second.example'
                f.change(panel)
                expected = dict(initial, address=panel, sni=panel)
                if value == 'single':
                    expected['snis'] = json.dumps([panel])
                context = f.operation.discover()
                self.assertEqual(context['cdn_hosts'], [expected])
                self.assertEqual(context['manifest']['xhttp_cdn']['host'], expected)

    def test_cdn_divergent_snapshot_is_not_repaired(self):
        for fields in (dict(snis='["earlier.example"]'), dict(snis='["deploy.example","extra.example"]'),
                       dict(sni='custom.example'), dict(address='edge.example'), dict(snis='invalid')):
            with self.subTest(fields=fields):
                f = self.fixture()
                f.cdn(**fields)
                initial, = f.operation.discover()['cdn_hosts']
                f.change('second.example')
                context = f.operation.discover()
                self.assertEqual(context['cdn_hosts'], [initial])
                self.assertEqual(context['manifest']['xhttp_cdn']['host'], initial)

    def test_cdn_initial_host_updates_but_custom_and_additional_hosts_are_preserved(self):
        for custom in ('', 'multiple fields', 'remark', 'single SNI', 'multiple SNIs'):
            with self.subTest(custom=custom):
                f=self.fixture();f.cdn()
                saved = f.operation.discover()['manifest']['xhttp_cdn']['host']
                with f.operation.connection(False) as db:
                    if custom == 'multiple fields':
                        db.execute("UPDATE hosts SET address='edge.example',sni='custom.example',host_header='origin.example',fingerprint='chrome' WHERE id=99")
                    elif custom == 'remark':
                        db.execute("UPDATE hosts SET remark='custom' WHERE id=99")
                    elif custom in ('single SNI', 'multiple SNIs'):
                        names = ['custom.example'] if custom == 'single SNI' else [f.panel, 'custom.example']
                        db.execute('UPDATE hosts SET snis=? WHERE id=99', (json.dumps(names),))
                    row=dict(db.execute('SELECT * FROM hosts WHERE id=99').fetchone())
                    extra = dict(saved, id=100, group_id='extracdn12345678')
                    if custom == 'multiple fields':
                        extra['sni'] = 'extra.example'
                    db.execute('INSERT INTO hosts ('+','.join(extra)+') VALUES ('+','.join('?' for _ in extra)+')',tuple(extra.values()))
                    db.execute("INSERT INTO client_inbounds VALUES(77,99,'preserve-flow')")
                    bindings = [saved['id'], extra['id']]
                    db.execute('UPDATE clients SET client_host_rule_ids=? WHERE id=77', (json.dumps(bindings),))
                before=f.state()
                route=f.p('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf').read_bytes()
                for panel in ('second.example','third.example'):
                    f.change(panel)
                    with f.operation.connection(True) as db:
                        actual=dict(db.execute('SELECT * FROM hosts WHERE id=99').fetchone())
                        expected = dict(saved, address=panel, sni=panel, snis=json.dumps([panel]))
                        self.assertEqual(actual, row if custom else expected)
                        self.assertEqual(dict(db.execute('SELECT * FROM hosts WHERE id=100').fetchone()),extra)
                        ids = json.loads(db.execute('SELECT client_host_rule_ids FROM clients WHERE id=77').fetchone()[0])
                        self.assertEqual(ids, bindings)
                        self.assertEqual([r[0] for r in db.execute(
                            'SELECT id FROM hosts WHERE inbound_id=99 AND id IN (?,?) ORDER BY id', ids)], sorted(ids))
                        self.assertEqual(db.execute('SELECT enable FROM inbounds WHERE id=99').fetchone()[0],0)
                    marker = json.loads(f.p(f.module.MANIFEST).read_text())
                    self.assertEqual(marker['xhttp_cdn']['host'], saved if custom else expected)
                    self.assertEqual(f.p('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf').read_bytes(),route)
                after=f.state()
                for table in ('clients','client_inbounds','users','client_traffics'):
                    self.assertTrue(before[table]==after[table],table+' changed')

    def test_cdn_mismatched_route_is_refused_before_backup_or_database_changes(self):
        f=self.fixture();f.cdn();before=f.state()
        marker=json.loads(f.p(f.module.MANIFEST).read_text())
        bad=marker['xhttp_cdn']['snippet'].replace('127.0.0.1:12345','127.0.0.1:23456')
        marker['xhttp_cdn']['snippet']=bad
        f.write(f.module.MANIFEST,json.dumps(marker),0o600)
        f.write('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf',bad,0o600)
        with self.assertRaises(f.module.Refusal):f.change('second.example')
        self.assertTrue(f.state()==before)
        self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] for _,args in f.calls))

    def test_cdn_rebuild_cleanup_checks_ownership_and_declining_removes_old_route(self):
        from test_personal_backup import relocated
        for foreign in ('none','before-preflight','after-preflight'):
            with self.subTest(foreign=foreign):
                f=self.fixture();f.cdn();before=f.state()
                route=f.p('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf')
                if foreign=='before-preflight':route.write_text('# foreign route; preserve\n')
                html=f.root/'var/www/html'
                from test_cover_sites import helper as covers
                cover=covers()
                stage=f.root/'cover-prepared'
                state=f.root/'etc/x-ui/cover-sites.json'
                roles=['panel','reality','vision']
                cover.prepare(stage,state,roles)
                cover.publish(stage,html,state,roles)
                (html/'other').mkdir()
                (f.root/'cover-source').symlink_to(ROOT/'assets/cover-sites',target_is_directory=True)
                script='systemctl() { if [[ $1 == is-active && $2 == x-ui ]]; then echo inactive; else return 1; fi; }; msg_err() { :; };\n'
                script+='PANEL_STAGE='+str(f.root)+'\n'
                script+='python3() { if [[ $1 == -I ]]; then command python3 "$@" --state '+str(state)+' --web '+str(html)+'; else command python3 "$@"; fi; }\n'
                script+='\n'.join(relocated(function(name),f.root) for name in (
                    'preflight_xhttp_cdn','prepare_awg_reinstall','has_managed_awg_inbound','manage_cover_sites','cleanup_adguard','clean_previous_install'))
                script+='\nINSTALL_XHTTP_CDN=n; preflight_xhttp_cdn; '
                if foreign=='after-preflight':script+="printf '# changed route; preserve\\n' > "+str(route)+'; '
                script+='manage_cover_sites check --from-saved && prepare_awg_reinstall && cleanup_adguard clean-sites && clean_previous_install'
                result=subprocess.run(['bash','-eu','-c',script],capture_output=True,text=True)
                self.assertEqual(result.returncode,0 if foreign=='none' else 1,result.stderr)
                self.assertEqual(route.exists(),foreign!='none')
                for name in ('cover-panel','cover-reality','cover-vision'):self.assertEqual((html/name).exists(),foreign!='none')
                self.assertTrue((html/'other').exists())
                if foreign!='none':self.assertTrue(f.state()==before,'Foreign route caused data removal')

    def test_verified_baseline_and_unexpected_trigger(self):
        with tempfile.TemporaryDirectory() as folder:
            fixture = DomainFixture(folder)
            worker = fixture.worker()
            for version in ('3.10.2', '3.11.0', '3.12.0', baseline()['version'].removeprefix('v')):
                with self.subTest(version=version):
                    fixture.version = version
                    self.assertEqual(worker.panel_version(), version)
            with worker.connection() as db:
                db.execute("""
                    CREATE TRIGGER membership_revision_custom_side_effect AFTER UPDATE OF stream_settings ON inbounds
                    BEGIN UPDATE clients SET sub_id='changed'; END
                """)
                with self.assertRaisesRegex(fixture.module.Refusal, 'Custom triggers'):
                    fixture.module.validate_schema(db)

    def test_panel_reality_both_preserve_client_keys_ids_new_fields_and_optional_state(self):
        for mode in ('panel','reality','both'):
            with self.subTest(mode=mode):
                f=self.fixture(optional=True); before=f.state(); oldcert=f.p('/etc/letsencrypt/archive/deploy.example/privkey1.pem').read_bytes()
                guards=f.operation.guards(f.operation.discover()); agh=f.p('/opt/AdGuardHome/AdGuardHome.yaml').read_bytes()
                metadata = f.p(f.module.AGH)
                agh_before = json.loads(metadata.read_bytes())
                snippet = f.p('/etc/nginx/snippets/x-ui-auto-optional/adguard.conf')
                snippet_before = snippet.read_bytes()
                f.change('new-panel.example' if mode!='reality' else None,'new-cover.example' if mode!='panel' else None)
                after=f.state()
                for table in ('clients','users','client_inbounds','client_traffics'):
                    self.assertTrue(before[table]==after[table],table+' changed')
                with f.operation.connection(True) as db:
                    context=f.operation.discover()
                    for previous,current in zip(before['hosts'],after['hosts']):
                        columns=[r[1] for r in db.execute('PRAGMA table_info(hosts)')]; address=columns.index('address')
                        self.assertTrue(previous[:address]+previous[address+1:]==current[:address]+current[address+1:],'Host metadata/IDs changed')
                    for name in ('reality','ws','grpc','hysteria2'):
                        iid=context['inbound_roles'][name]
                        previous=json.loads(next(r for r in before['inbounds'] if r[0]==iid)[list(context['rows'][iid]).index('stream_settings')])
                        current=context['streams'][iid]
                        if name=='reality':
                            previous['realitySettings'].pop('serverNames'); current=copy.deepcopy(current);current['realitySettings'].pop('serverNames')
                            self.assertTrue(previous==current,'REALITY secrets/target changed')
                self.assertEqual(f.operation.guards(context),guards);self.assertEqual(f.p('/opt/AdGuardHome/AdGuardHome.yaml').read_bytes(),agh)
                self.assertEqual(json.loads(metadata.read_bytes()), dict(agh_before, domain=context['domains']['panel']))
                self.assertEqual(snippet.read_bytes(), snippet_before)
                self.assertTrue(f.p('/etc/letsencrypt/archive/deploy.example/privkey1.pem').read_bytes()==oldcert,'Old certificate key changed')
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
                self.assertTrue(all(v=='active' for v in f.services.values()))

    def dot_fixture(self, ipv6=False):
        f = self.fixture(optional=True)
        metadata = f.p(f.module.AGH)
        metadata.write_text(json.dumps({**json.loads(metadata.read_text()), 'dns_port': 18082}))
        main = f.p('/etc/nginx/nginx.conf')
        main.write_text(main.read_text().replace('stream-enabled/*.conf; }',
                                                 'stream-enabled/*.conf; include /etc/nginx/stream-dot.d/*.conf; }'))
        if not ipv6:
            stream = f.p(f.module.STREAM)
            stream.write_text(re.sub(r'(?m)^[ \t]*listen[ \t]+\[::\]:443;[ \t]*\n', '', stream.read_text()))
        fragment = '/etc/nginx/stream-dot.d/adguard-dot.conf'
        f.write(fragment, rendered_dot(f.panel, 'y' if ipv6 else 'n'))
        f.write('/etc/nginx/stream-dot.d/foreign.conf', '# administrator configuration\n')
        return f, f.p(fragment)

    def test_change_panel_and_reality_with_dot(self):
        for ipv6 in (False, True):
            with self.subTest(ipv6=ipv6):
                f, dot = self.dot_fixture(ipv6)
                f.change('dot-panel.example')
                self.assertEqual(dot.read_text(), rendered_dot('dot-panel.example', 'y' if ipv6 else 'n'))
                before = (dot.read_bytes(), dot.stat().st_mtime_ns)
                foreign = dot.with_name('foreign.conf')
                foreign_before = (foreign.read_bytes(), foreign.stat().st_ino)
                f.change(reality='dot-cover.example')
                self.assertEqual((dot.read_bytes(), dot.stat().st_mtime_ns), before)
                self.assertEqual((foreign.read_bytes(), foreign.stat().st_ino), foreign_before)

    def test_dot_domain_rollback_restores_original_fragment(self):
        f, dot = self.dot_fixture()
        before = f.state(), dot.read_bytes(), dot.stat().st_mtime_ns
        f.fault = 'verifying new stack'
        with self.assertRaises(subprocess.CalledProcessError):
            f.change('dot-panel.example')
        self.assertTrue(f.fault_used)
        self.assertEqual((f.state(), dot.read_bytes(), dot.stat().st_mtime_ns), before)
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_dot_mismatch_and_duplicate_stream_refuse_before_backup(self):
        for fault in ('wrong-fragment', 'duplicate-stream'):
            with self.subTest(fault=fault):
                f, dot = self.dot_fixture()
                main = f.p('/etc/nginx/nginx.conf')
                if fault == 'wrong-fragment':
                    dot.write_text(dot.read_text().replace('dot_conn 50', 'dot_conn 51'))
                    error = 'adguard-dot.conf.*default'
                else:
                    main.write_text(main.read_text()+next(line for line in main.read_text().splitlines(keepends=True)
                                                         if line.startswith('stream ')))
                    error = 'nginx.conf.*stream'
                before = f.state(), main.read_bytes(), dot.read_bytes()
                with self.assertRaisesRegex(f.module.Refusal, error):
                    f.change('dot-panel.example')
                self.assertEqual((f.state(), main.read_bytes(), dot.read_bytes()), before)
                self.assertFalse(any(args[0] in ('bash', 'certbot') for _, args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_change_domains_on_both_installer_layouts(self):
        for choice in ('y', 'n'):
            with self.subTest(ws_grpc=choice):
                f = self.fixture(ws_grpc=choice)
                roles = {'reality', 'xhttp', 'hysteria2'} | ({'ws', 'grpc'} if choice == 'y' else set())
                before = f.operation.discover()
                self.assertEqual(set(before['inbound_roles']), roles)
                shared = f.p('/etc/nginx/snippets/includes.conf').read_bytes()
                f.change('new-panel.example', 'new-cover.example')
                after = f.operation.discover()
                self.assertEqual(after['domains'], dict(panel='new-panel.example', reality='new-cover.example', vision=None))
                self.assertEqual(after['inbound_roles'], before['inbound_roles'])
                self.assertEqual(set(after['hosts']), roles)
                self.assertEqual(f.p('/etc/nginx/snippets/includes.conf').read_bytes(), shared)

    def test_change_domains_without_ws_and_grpc(self):
        for mode in ('panel', 'reality', 'both'):
            with self.subTest(mode=mode):
                f = self.fixture()
                f.remove_optional_transports()
                before = f.state()
                shared = f.p('/etc/nginx/snippets/includes.conf')
                shared_before = shared.read_bytes()
                panel = 'new-panel.example' if mode != 'reality' else f.panel
                reality = 'new-cover.example' if mode != 'panel' else f.reality
                f.change(panel, reality)
                context = f.operation.discover()
                self.assertEqual(context['domains'], dict(panel=panel, reality=reality, vision=None))
                self.assertEqual(set(context['inbound_roles']), {'reality', 'xhttp', 'hysteria2'})
                self.assertEqual(set(context['hosts']), set(context['inbound_roles']))
                self.assertEqual(shared.read_bytes(), shared_before)
                after = f.state()
                for table in ('clients', 'users', 'client_inbounds', 'client_traffics'):
                    self.assertEqual(after[table], before[table])

    def test_change_domains_refuses_ws_and_grpc_marker_mismatches(self):
        for role in ('ws', 'grpc'):
            for missing in ('database', 'marker'):
                with self.subTest(role=role, missing=missing):
                    f = self.fixture()
                    marker_path = f.p(f.module.MANIFEST)
                    if missing == 'database':
                        original = marker_path.read_bytes()
                        f.remove_optional_transports((role,))
                        marker_path.write_bytes(original)
                    else:
                        marker = json.loads(marker_path.read_text())
                        del marker['inbound_roles'][role]
                        marker_path.write_text(json.dumps(marker))
                    before = f.state()
                    marker_before = marker_path.read_bytes()
                    with self.assertRaisesRegex(f.module.Refusal, 'Manifest conflicts with the running configuration'):
                        f.change('new-panel.example')
                    self.assertEqual(f.state(), before)
                    self.assertEqual(marker_path.read_bytes(), marker_before)
                    self.assertFalse(any(args[:3] == ['bash', 'fixture-backup', 'backup'] for _, args in f.calls))
                    self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_legacy_adoption_and_repeated_switch_without_reinstall(self):
        f=self.fixture(legacy=True)
        self.assertFalse(f.p(f.module.MANIFEST).exists())
        f.change('second.example','second-cover.example')
        self.assertEqual(json.loads(f.p(f.module.MANIFEST).read_text())['installed_by'],'legacy-v2.1.7-layout')
        f.change('third.example')
        self.assertEqual(f.operation.discover()['domains']['panel'],'third.example')
        self.assertFalse(any('migrate' in args or 'install' in args for _,args in f.calls))

    def test_official_archive_orphan_owner_is_preserved_and_live_owners_are_refused(self):
        import pwd
        for legacy in (False,True):
            f=self.fixture(legacy=legacy)
            for name in ('/usr/local/x-ui','/usr/local/x-ui/x-ui'):os.chown(f.p(name),1001,1001)
            with patch.object(pwd,'getpwuid',side_effect=KeyError):f.change('new.example')
            self.assertEqual(f.p('/usr/local/x-ui/x-ui').stat().st_uid,1001)
        for kind in ('account','process','other-uid'):
            f=self.fixture();uid=1002 if kind=='other-uid' else 1001
            for name in ('/usr/local/x-ui','/usr/local/x-ui/x-ui'):os.chown(f.p(name),uid,uid)
            if kind=='process':f.write('/proc/77/status','Uid:\t1001\t1001\t1001\t1001\n')
            before=f.state()
            with patch.object(pwd,'getpwuid',**({'return_value':object()} if kind=='account' else {'side_effect':KeyError})),self.assertRaises(f.module.Refusal):
                f.change('new.example')
            self.assertTrue(f.state()==before,'Unknown binary owner changed SQLite')
            self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] for _,args in f.calls))

    def test_invalid_unchanged_swap_vision_conflict_foreign_cert_and_overrides_refuse_before_backup(self):
        cases=('unchanged','invalid','same','swap','vision','foreign','manifest','sni','r-sni-blank','unknown-stream','duplicate-host','schema','kernel','nginx-name')
        for case in cases:
            with self.subTest(case=case):
                f=self.fixture(optional=True); panel='new.example'; reality=f.reality
                if case=='unchanged': panel=f.panel
                if case=='invalid': panel='bad.example/'
                if case=='same': panel=reality
                if case=='swap': panel,reality=f.reality,f.panel
                if case=='vision': panel='vision.example'
                if case=='r-sni-blank': panel,reality=f.panel,'new-cover.example'
                if case=='foreign': f.cert(panel)
                if case=='nginx-name':
                    f.write('/etc/nginx/sites-available/foreign.conf','server { server_name new.example; }\n')
                    f.p('/etc/nginx/sites-enabled/foreign.conf').symlink_to('/etc/nginx/sites-available/foreign.conf')
                if case=='manifest':
                    value=json.loads(f.p(f.module.MANIFEST).read_text());value['domains']['panel']='wrong.example';f.write(f.module.MANIFEST,json.dumps(value),0o600)
                if case=='unknown-stream': f.write(f.module.STREAM,f.p(f.module.STREAM).read_text()+'upstream foreign { server 127.0.0.1:12345; }\n')
                with sqlite3.connect(f.p(f.module.DB)) as db:
                    if case=='sni':db.execute("UPDATE hosts SET sni='custom.example' WHERE id=1")
                    if case=='r-sni-blank':db.execute('UPDATE hosts SET keep_sni_blank=1 WHERE id=1')
                    if case=='duplicate-host':
                        db.execute("INSERT INTO hosts(id,group_id,inbound_id,address,port,security) SELECT 501,'other-group',inbound_id,address,port,security FROM hosts WHERE id=1")
                    if case=='schema':db.execute('ALTER TABLE hosts RENAME COLUMN group_id TO unknown')
                    if case=='kernel':db.execute('UPDATE inbounds SET settings=? WHERE id=100',(json.dumps({'server':{'kernelMode':True}}),))
                before=f.state()
                with self.assertRaises(f.module.Refusal): f.change(panel,reality)
                self.assertTrue(f.state()==before,'Refusal changed SQLite')
                self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] for _,args in f.calls))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_change_succeeds_when_old_domains_point_elsewhere_or_do_not_resolve(self):
        panel, reality = 'new-panel.example', 'new-cover.example'
        for old_address in ('192.0.2.8', None):
            with self.subTest(old_address=old_address):
                f = self.fixture()

                def resolve(name, port, *, type):
                    address = old_address if name in (f.panel, f.reality) else '192.0.2.7'
                    if address is None:
                        raise socket.gaierror(socket.EAI_NONAME, 'fixture name not found')
                    return [(socket.AF_INET, type, socket.IPPROTO_TCP, '', (address, port))]

                with patch.object(socket, 'getaddrinfo', side_effect=resolve) as lookup:
                    f.change(panel, reality)
                lookup.assert_not_called()
                domains = f.operation.discover()['domains']
                self.assertEqual((domains['panel'], domains['reality']), (panel, reality))
                self.assertTrue(lineages(f, panel))
                self.assertTrue(lineages(f, reality))

    def test_missing_agh_workdir_blocks_domains_before_acme(self):
        from test_adguard_backup import AdGuardBackup
        agh = AdGuardBackup('runTest')
        agh.setUp()
        self.addCleanup(agh.doCleanups)
        agh.install_fixture()
        f = self.fixture(optional=True)
        before = f.state(), f.operation.guards(f.operation.discover()), f.services.copy()
        import io
        from contextlib import redirect_stderr

        run = f.operation.run
        def real_backup(*args, **kwargs):
            if args[:3] == ('bash', 'fixture-backup', 'backup'):
                result = agh.fixture.run_tool(*args[2:], SHOW_WORKDIR=str(agh.root/'deleted'))
                self.assertNotEqual(result.returncode, 0, "Unsafe Backup succeeded")
                stderr = result.stderr.encode()
                if case == 'other':
                    stderr = b'[FAIL] Other Backup error.\n'
                if case == 'changed':
                    f.services['x-ui'] = 'inactive'
                raise subprocess.CalledProcessError(result.returncode, args, stderr=b'private-detail\n'+stderr)
            return run(*args, **kwargs)

        script = str(agh.fixture.script)
        argv = ['managed.py','--checks',script,'--backup',script,'--source',SOURCE,
                'change','new-panel.example','new-cover.example',f.panel,f.reality]
        for case, lang, reason in (
            ('missing','ru','Отсутствует рабочий каталог AdGuard Home. Резервная копия не создана. Службы не останавливались. Домены не изменены.'),
            ('missing','en','AdGuard Home working directory is missing. No backup was created. Services were not stopped. Domains were not changed.'),
            ('other','en','command failed (exit 1)'),
            ('changed','en','ROLLBACK_UNVERIFIED'),
        ):
            with self.subTest(case=case, lang=lang), ExitStack() as stack:
                stack.enter_context(patch.object(f.operation, 'run', side_effect=real_backup))
                stack.enter_context(patch.object(f.module, 'Operation', return_value=f.operation))
                stack.enter_context(patch.object(f.module, 'lock_required'))
                stack.enter_context(patch.object(signal, 'signal'))
                stack.enter_context(patch('sys.argv', argv))
                stack.enter_context(patch.dict(os.environ, UI_LANG=lang))
                error = stack.enter_context(redirect_stderr(io.StringIO()))
                self.assertEqual(f.module.main(), 1)
                self.assertIn(reason, error.getvalue())
                self.assertNotIn('private-detail', error.getvalue())
                self.assertNotIn(str(agh.root), error.getvalue())
                if case != 'missing':
                    self.assertNotIn('AdGuard Home', error.getvalue())
                if case == 'changed':
                    f.services['x-ui'] = 'active'
        self.assertEqual(before, (f.state(), f.operation.guards(f.operation.discover()), f.services))
        self.assertFalse(any(args[0]=='certbot' for _,args in f.calls))
        self.assertFalse(any(c[:2]==['systemctl','stop'] for c in agh.fixture.commands()))
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())

    def test_failures_backup_second_acme_nginx_sqlite_and_start_preserve_original(self):
        for failure in ('backup','issue-new-cover.example','validating complete candidate nginx','switching:nginx:-t',
                        'switching:systemctl:start:x-ui','sqlite'):
            with self.subTest(failure=failure):
                f=self.fixture(optional=True);before=f.state();manifest=f.p(f.module.MANIFEST).read_bytes();old=f.operation.guards(f.operation.discover())
                f.fault=failure
                if failure=='sqlite':
                    original=f.operation.database_update
                    def update(record,forward):
                        if forward:raise sqlite3.OperationalError('fixture')
                        return original(record,forward)
                    context=patch.object(f.operation,'database_update',side_effect=update)
                else:context=patch.object(f,'fault',failure)
                with context, self.assertRaises(Exception): f.change('new-panel.example','new-cover.example')
                if failure!='sqlite':self.assertTrue(f.fault_used,'Requested failure point was not exercised')
                self.assertTrue(f.state()==before,'Failure changed SQLite')
                self.assertEqual(f.p(f.module.MANIFEST).read_bytes(),manifest)
                self.assertEqual(f.operation.guards(f.operation.discover()),old)
                self.assertTrue(all(v=='active' for v in f.services.values()))
                self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
                if failure=='issue-new-cover.example':self.assertEqual(lineages(f,'new-panel.example'),[])
        f=self.fixture();before=f.state();run=f.operation.run
        def failed_backup(*args,**kwargs):
            if list(args[:3])==['bash','fixture-backup','backup']:
                f.services['x-ui']='inactive'
                raise subprocess.CalledProcessError(1,args)
            return run(*args,**kwargs)
        with patch.object(f.operation,'run',side_effect=failed_backup),self.assertRaisesRegex(f.module.Refusal,'ROLLBACK_UNVERIFIED'):
            f.change('new.example')
        self.assertTrue(f.state()==before,'Failed Backup cleanup modified SQLite')
        self.assertFalse(any(args[0]=='certbot' for _,args in f.calls))

    def test_sigkill_switching_recovers_idempotently_before_another_change(self):
        for phase in ('prepared','switching'):
            with self.subTest(phase=phase):
                f=self.fixture(); before=f.state()
                if phase == 'switching':
                    f.updater_sandbox()
                pid=os.fork()
                if pid==0:
                    if phase=='switching':
                        original=f.operation.database_update
                        def crash(record,forward):
                            original(record,forward)
                            if forward: os.kill(os.getpid(),signal.SIGKILL)
                        f.operation.database_update=crash
                    else:
                        original=f.operation.issue
                        def crash(name,previous):
                            original(name,previous)
                            os.kill(os.getpid(),signal.SIGKILL)
                        f.operation.issue=crash
                    try:f.change('new-panel.example','new-cover.example')
                    finally:os._exit(3)
                _,status=os.waitpid(pid,0)
                self.assertEqual(os.waitstatus_to_exitcode(status),-signal.SIGKILL)
                self.assertEqual(json.loads(f.p(f.module.STATE+'/journal.json').read_text())['phase'],phase)
                self.assertTrue(f.operation.recover());self.assertFalse(f.operation.recover())
                self.assertTrue(f.state()==before,'Crash recovery did not preserve the original DB')
                f.change('again.example','again-cover.example')

    def test_real_complete_nginx_candidate_observes_included_dependencies(self):
        nginx=os.environ.get('NGINX_BIN')
        self.assertTrue(nginx,'Real nginx is required for domain candidate validation')
        f=self.fixture();context=f.operation.discover()
        files,marker=f.operation.file_plan(context,'new.example','new-cover.example',SOURCE)
        changed_http = next(item for item in files if item['path'] == f.module.HTTP)
        http = base64.b64decode(changed_http['after']['data']).decode()
        self.assertEqual(f.operation.http_names(http), ['new.example','new-cover.example',f.panel,f.reality])
        record=dict(format=1,phase='prepared',old=f.operation.summary(context),new={},files=files,database=[],guards={},backup='fixture')
        f.operation.journal(record);f.cert('new.example');f.cert('new-cover.example')
        def real(*args,**kwargs):
            if args[0]!='nginx':raise AssertionError('Unexpected command')
            tree=Path(args[-1]).parent
            for path in tree.rglob('*'):
                if path.is_file() and not path.is_symlink():
                    text=path.read_text()
                    text=text.replace('/etc/letsencrypt/live/',str(f.p('/etc/letsencrypt/live'))+'/')
                    path.write_text(text)
            return subprocess.check_output([nginx,*map(str,args[1:])],stderr=subprocess.STDOUT,timeout=30)
        with patch.object(f.operation,'run',side_effect=real):f.operation.candidate_nginx(record)
        old=f.p(f.module.STREAM).read_bytes()
        f.write('/etc/nginx/snippets/includes.conf','xui_fixture_invalid_directive on;\n')
        with patch.object(f.operation,'run',side_effect=real),self.assertRaises(subprocess.CalledProcessError):
            f.operation.candidate_nginx(record)
        self.assertEqual(f.p(f.module.STREAM).read_bytes(),old)

    def test_generated_tree_passes_real_nginx_in_private_namespace(self):
        from test_client_restore import restore
        from test_personal_xhttp import FIXTURE
        f = self.fixture()
        live = f.p('/etc/nginx')
        external = f.root/'third-party.conf'
        external.write_text('map $arg_probe $third_party { default 0; }\n')
        (live/'sites-enabled/foreign.conf').symlink_to(external)
        f.write('/etc/nginx/stream-sni.d/twpm.conf','proxy.example third_party;\n')
        f.write('/etc/nginx/stream-upstreams.d/twpm.conf','upstream third_party { server 127.0.0.1:12900; }\n')
        foreign = [external,live/'stream-sni.d/twpm.conf',live/'stream-upstreams.d/twpm.conf']
        before = [path.read_bytes() for path in foreign]
        original = (live/'nginx.conf').read_bytes()
        stage = f.root/'candidate'
        shutil.copytree(live, stage, symlinks=True)
        env = {**os.environ, **FIXTURE, 'stage':str(stage)}
        fields = ('domain reality_domain panel_path panel_port sub_path sub_port json_path diag_token diag_path '
                  'mtr_backend_port xhttp_path INSTALL_WS_GRPC ws_port ws_route trojan_port service_name')
        code = '\n'.join(function(name) for name in ('render_acme_nginx','render_core_nginx','render_nginx_main'))
        # All includes resolve at their production paths inside the private mount.
        # The actual Certbot fixture stays in its temporary directory.
        code = code.replace('/etc/letsencrypt/live/',str(f.p('/etc/letsencrypt/live'))+'/')
        code += '\ndeclare -A params=([ipv6]=n [nginx_version]=1.24.0)\n'
        code += 'for key in '+fields+'; do params[$key]=${!key}; done\n'
        code += 'render_acme_nginx "$stage" params && render_core_nginx "$stage" params && render_nginx_main "$1" "$stage/nginx.conf" "$2"'
        subprocess.run(['bash','-eu','-c',code,'fixture',str(live/'nginx.conf'),str(live)],env=env,check=True)
        restore.candidate_nginx(stage, Path('/etc/nginx'))
        (stage/'snippets/includes.conf').write_text('invalid_fixture_directive;\n')
        with self.assertRaises(subprocess.CalledProcessError):
            restore.candidate_nginx(stage, Path('/etc/nginx'))
        self.assertEqual((live/'nginx.conf').read_bytes(), original)
        self.assertEqual([path.read_bytes() for path in foreign], before)
        self.assertEqual((stage/'sites-enabled/foreign.conf').readlink(),external)

    def test_sqlite_wal_and_unhealthy_source_before_mutations(self):
        f=self.fixture(); connection=sqlite3.connect(f.p(f.module.DB));self.addCleanup(connection.close)
        self.assertEqual(connection.execute('PRAGMA journal_mode=WAL').fetchone()[0],'wal')
        before=f.state();f.change('new.example')
        self.assertTrue(f.state()['clients']==before['clients'],'WAL client state changed')
        self.assertEqual(connection.execute('PRAGMA quick_check').fetchone(),('ok',))
        f=self.fixture();f.services['nginx']='inactive';before=f.state()
        with self.assertRaises(f.module.Refusal):f.change('new.example')
        self.assertTrue(f.state()==before,'Unhealthy source was modified')
        self.assertFalse(any(args[:3]==['bash','fixture-backup','backup'] for _,args in f.calls))

    def test_busy_wal_failure_recovers_without_overwriting_unchanged_database(self):
        f=self.fixture();writer=sqlite3.connect(f.p(f.module.DB));self.addCleanup(writer.close)
        writer.execute('PRAGMA journal_mode=WAL')
        writer.execute("UPDATE settings SET value='one' WHERE key='fixtureUserSetting'");writer.commit()
        reader=sqlite3.connect(f.p(f.module.DB));self.addCleanup(reader.close)
        reader.execute('BEGIN');reader.execute('SELECT * FROM settings').fetchall()
        writer.execute("UPDATE settings SET value='two' WHERE key='fixtureUserSetting'");writer.commit()
        before=f.state();connect=f.operation.connection
        def connection(readonly=False):
            db=connect(readonly);db.execute('PRAGMA busy_timeout=50');return db
        with patch.object(f.operation,'connection',side_effect=connection),self.assertRaises(f.module.Refusal):
            f.change('new.example')
        reader.rollback()
        self.assertTrue(f.state()==before,'Busy WAL recovery wrote unrelated data')
        self.assertFalse(f.p(f.module.STATE+'/journal.json').exists())
        self.assertTrue(all(value=='active' for value in f.services.values()))

    def test_interrupted_backup_child_can_finish_its_existing_cleanup(self):
        f=self.fixture();started=f.root/'backup-started';restored=f.root/'backup-cleaned'
        script=f.root/'backup-child.sh'
        script.write_text('trap \'touch "$2"; exit 143\' TERM\ntouch "$1"\nwhile :; do sleep .05; done\n')
        pid=os.fork()
        if pid==0:
            fd=os.open(f.root/'lock',os.O_CREAT|os.O_RDWR,0o600);os.dup2(fd,9)
            def interrupted(signum,frame):raise f.module.Refusal('fixture interruption')
            signal.signal(signal.SIGTERM,interrupted)
            try:f.module.Operation('unused','unused',f.root).run('bash',script,started,restored,inherit_lock=True,timeout=20)
            except f.module.Refusal:os._exit(0)
            except BaseException:os._exit(4)
            os._exit(3)
        deadline=time.monotonic()+8
        try:
            while not started.exists() and time.monotonic()<deadline:time.sleep(.02)
            self.assertTrue(started.exists(),'Private Backup child did not start')
            os.kill(pid,signal.SIGTERM)
            while time.monotonic()<deadline:
                completed,status=os.waitpid(pid,os.WNOHANG)
                if completed:break
                time.sleep(.02)
            else:self.fail('Backup interruption cleanup did not finish')
            pid=0
            self.assertEqual(os.waitstatus_to_exitcode(status),0)
            self.assertTrue(restored.exists(),'Backup was killed before its existing service cleanup could run')
        finally:
            if pid:
                os.kill(pid,signal.SIGKILL);os.waitpid(pid,0)

    def backup_fixture(self, f):
        from test_personal_backup import PersonalBackup, relocated
        backup=PersonalBackup('runTest');backup.setUp();self.addCleanup(backup.doCleanups)
        def sync():
            for name in ('/etc/x-ui','/etc/nginx','/etc/letsencrypt','/root/cert','/var/www/subpage'):
                shutil.rmtree(backup.path(name));shutil.copytree(f.p(name),backup.path(name),symlinks=True)
            for name in ('/etc/nginx','/etc/letsencrypt','/root/cert','/var/www/subpage'):
                for path in backup.path(name).rglob('*'):
                    if path.is_symlink():
                        target=os.readlink(path)
                        if target.startswith('/'):
                            path.unlink();path.symlink_to(relocated(target,backup.root))
                    elif path.is_file() and path.suffix!='.pem':
                        path.write_text(relocated(path.read_text(),backup.root))
            with sqlite3.connect(backup.path(f.module.DB)) as db:
                for key,value in db.execute('SELECT key,value FROM settings').fetchall():
                    db.execute('UPDATE settings SET value=? WHERE key=?',(relocated(value,backup.root),key))
                for iid,stream in db.execute('SELECT id,stream_settings FROM inbounds').fetchall():
                    db.execute('UPDATE inbounds SET stream_settings=? WHERE id=?',(relocated(stream,backup.root),iid))
            # Relocating fixture paths changes renewal bytes, but not their ownership.
            marker=backup.path(f.module.MANIFEST);data=json.loads(marker.read_text())
            for name in data.get('retained_domains',{}):
                data['retained_domains'][name]=hashlib.sha256(backup.path('/etc/letsencrypt/renewal/'+name+'.conf').read_bytes()).hexdigest()
            marker.write_text(json.dumps(data))
        def state():
            with sqlite3.connect(backup.path(f.module.DB)) as db:
                return {name:db.execute('SELECT * FROM "'+name+'" ORDER BY rowid').fetchall()
                        for name, in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        sync()
        return backup,sync,state

    def test_updated_state_round_trips_through_existing_backup_v3(self):
        for historical in (False,True):
            with self.subTest(historical=historical):
                f=self.fixture(historical=historical);f.change('new.example','new-cover.example')
                backup,_,state=self.backup_fixture(f)
                files=('/etc/nginx/sites-available/new.example','/etc/nginx/sites-available/new-cover.example',
                       f.module.HTTP,'/etc/nginx/snippets/includes.conf')
                contents={name:backup.path(name).read_bytes() for name in files}
                before=state();archive=backup.backup();original=archive.read_bytes()
                with sqlite3.connect(backup.path(f.module.DB)) as db:db.execute("UPDATE clients SET password='fixture-damage'")
                result=backup.run_tool('restore',archive)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertTrue(state()==before,'Backup v3 did not preserve the post-switch SQLite state')
                self.assertTrue(archive.read_bytes()==original,'Source archive changed')
                self.assertTrue(all(backup.path(name).read_bytes()==data for name,data in contents.items()),
                                'Restore rewrote an old or new HTTP layout')

    def test_restore_refuses_conflicting_new_asset_ownership_before_replacement(self):
        for fault in ('wrong-main-backend','duplicate-main','reality-route','shared-route'):
            with self.subTest(fault=fault):
                f=self.fixture(); backup,_,state=self.backup_fixture(f)
                main=backup.path('/etc/nginx/sites-available/'+f.panel)
                subport=f.operation.discover()['settings']['subPort']
                route='location /assets { proxy_pass https://127.0.0.1:'+subport+'; }'
                if fault=='wrong-main-backend':main.write_text(main.read_text().replace(route.replace('/assets {','/assets  {'),route.replace('https:','http:')))
                elif fault=='duplicate-main':main.write_text(main.read_text().replace('    location /assets/', '    '+route+'\n    location /assets/',1))
                else:
                    target=backup.path('/etc/nginx/sites-available/'+f.reality if fault=='reality-route' else '/etc/nginx/snippets/includes.conf')
                    target.write_text(target.read_text().replace('server {','server {\n    '+route,1) if fault=='reality-route' else target.read_text()+'\n'+route+'\n')
                before=state();text=main.read_bytes();archive=backup.backup();original=archive.read_bytes()
                calls=len(backup.commands())
                result=backup.run_tool('restore',archive)
                self.assertNotEqual(result.returncode,0)
                self.assertTrue(state()==before,'Refused archive changed SQLite')
                self.assertTrue(main.read_bytes()==text,'Refused archive changed live nginx files')
                self.assertTrue(archive.read_bytes()==original,'Refused source archive changed')
                self.assertFalse(any(c[:2]==['systemctl','stop'] for c in backup.commands()[calls:]))

    def test_change_with_telemt_creates_real_independent_backup_v3(self):
        import tarfile
        f=self.fixture();owned=f.telemt(True)
        backup,sync,_=self.backup_fixture(f)
        original=f.operation.run;archives=[]
        def run(*args,**kwargs):
            if args[:2]==('bash','fixture-backup'):
                if args[2]=='backup':
                    sync();result=backup.run_tool('backup','--json')
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    path=Path(json.loads(result.stdout)['archive'])
                    saved=f.p('/var/backups/x-ui')/path.name
                    shutil.copyfile(path,saved);saved.chmod(0o600);archives.append(saved)
                    return json.dumps(dict(status='success',archive=str(saved))).encode()
                self.assertEqual(args[2],'inspect')
                result=backup.run_tool('inspect',args[3])
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                return result.stdout.encode()
            return original(*args,**kwargs)
        f.operation.run=run
        f.change('new-panel.example','new-cover.example')
        self.assertEqual(len(archives),1)
        self.assertTrue({path:f.p(path).read_bytes() for path in owned}==owned,'Live Telemt files changed')
        archive=archives[0];original_archive=archive.read_bytes()
        with tarfile.open(archive) as bundle:
            self.assertFalse(any('telemt-web-manager' in p or 'telegram.example' in p for p in bundle.getnames()))
        backup.clear_telemt_restore_target()
        result=backup.run_tool('restore',archive)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertTrue(archive.read_bytes()==original_archive,'Source archive changed')
        self.assertNotIn('twm_frontend',backup.path('/etc/nginx/stream-enabled/stream.conf').read_text())

    def test_cdn_backup_restore_preserves_disabled_and_user_enabled_custom_state(self):
        for enabled in (0,1):
            with self.subTest(enabled=enabled):
                f=self.fixture();f.cdn(legacy=not enabled)
                with f.operation.connection(False) as db:
                    db.execute('UPDATE inbounds SET enable=? WHERE id=99',(enabled,))
                    if enabled:db.execute("UPDATE hosts SET address='edge.example',sni='cdn.example' WHERE id=99")
                f.change('second.example')
                path=f.p(f.module.MANIFEST)
                meta=json.loads(path.read_text())
                meta.update(update_contract=1,diagnostics=dict(diag_path='/fixture/',diag_token='fixture',mtr_backend_port=12345),
                            host_roles={r:h['id'] for r,h in f.operation.discover()['hosts'].items()},
                            install_options=dict(adguard_dot=False,security=False))
                path.write_text(json.dumps(meta))
                backup,_,state=self.backup_fixture(f)
                before=state();route=backup.path('/etc/nginx/snippets/x-ui-auto-optional/xhttp-cdn.conf')
                contents=route.read_bytes();marker=backup.path(f.module.MANIFEST).read_bytes()
                archive=backup.backup()
                with sqlite3.connect(backup.path(f.module.DB)) as db:
                    db.execute('UPDATE inbounds SET enable=? WHERE id=99',(1-enabled,))
                    db.execute("UPDATE hosts SET address='broken.example' WHERE id=99")
                route.write_text('# damaged route\n')
                result=backup.run_tool('restore',archive)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                self.assertTrue(state()==before,'CDN SQLite state changed during Restore')
                self.assertEqual(route.read_bytes(),contents)
                self.assertEqual(backup.path(f.module.MANIFEST).read_bytes(),marker)
                # Return the restored DB to the existing domain fixture. Only
                # its infrastructure paths were relocated by backup_fixture.
                shutil.copyfile(backup.path(f.module.DB),f.p(f.module.DB))
                with f.operation.connection(False) as db:
                    for key,value in db.execute('SELECT key,value FROM settings').fetchall():
                        db.execute('UPDATE settings SET value=? WHERE key=?',(value.replace(str(backup.root),''),key))
                    for iid,value in db.execute('SELECT id,stream_settings FROM inbounds').fetchall():
                        db.execute('UPDATE inbounds SET stream_settings=? WHERE id=?',(value.replace(str(backup.root),''),iid))
                f.change('third.example')
                with f.operation.connection(True) as db:
                    row=db.execute('SELECT address,sni FROM hosts WHERE id=99').fetchone()
                    self.assertEqual(tuple(row),('edge.example','cdn.example') if enabled else ('third.example','third.example'))

    def test_original_backup_restores_after_both_and_repeated_restore(self):
        f=self.fixture();backup,sync,state=self.backup_fixture(f)
        before=state();archive=backup.backup();saved=archive.read_bytes()
        certificates={str(path.relative_to(backup.root)):path.read_bytes()
                      for name in (f.panel,f.reality) for path in backup.path('/etc/letsencrypt/archive/'+name).glob('*.pem')}
        f.change('new.example','new-cover.example');sync()
        self.assertNotEqual(state(),before)
        # A legitimate renewal may replace PEM/key bytes without changing the
        # recorded renewal configuration. Restore must still restore its archive.
        for name in (f.panel,f.reality):
            directory=backup.path('/etc/letsencrypt/archive/'+name)
            subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1',
                '-nodes','-days','1','-subj','/CN='+name,'-addext','subjectAltName=DNS:'+name,
                '-out',str(directory/'fullchain1.pem'),'-keyout',str(directory/'privkey1.pem')],
                check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        for _ in range(2):
            result=backup.run_tool('restore',archive)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertTrue(state()==before,'Restore changed original SQLite/client/inbound/key state')
            self.assertTrue(all((backup.root/name).read_bytes()==value for name,value in certificates.items()),'Original certificates changed')
            self.assertEqual(json.loads(backup.path(f.module.MANIFEST).read_text())['domains']['panel'],f.panel)
            self.assertTrue(archive.read_bytes()==saved,'Restore modified the source archive')

    def test_retained_lineage_preflight_refuses_tampered_or_unowned_state(self):
        f=self.fixture();backup,sync,state=self.backup_fixture(f);archive=backup.backup()
        f.change('new.example','new-cover.example');sync();before=state()
        stage=backup.root/'ownership-stage'
        extracted=backup.run_tool('extract',archive,stage)
        self.assertEqual(extracted.returncode,0,extracted.stderr)
        marker=backup.path(f.module.MANIFEST);config=backup.path('/etc/letsencrypt/renewal/'+f.panel+'.conf')
        original=marker.read_bytes();renewal=config.read_bytes()
        live=backup.path('/etc/letsencrypt/live/'+f.panel+'/fullchain.pem');link=os.readlink(live)
        key=backup.path('/etc/letsencrypt/archive/'+f.panel+'/privkey1.pem');private=key.read_bytes()
        cert=backup.path('/etc/letsencrypt/archive/'+f.panel+'/fullchain1.pem');public=cert.read_bytes()
        def preflight():
            return subprocess.run(['bash','-c','source "$1"; STAGING=$2; preflight_target_certbot_ownership',
                'fixture',str(backup.script),str(stage)],env=backup.env,capture_output=True,text=True)
        self.assertEqual(preflight().returncode,0,'Valid retained ownership was refused')
        staged_marker=stage/'files'/str(marker).lstrip('/');staged_original=staged_marker.read_bytes()
        # Origins and applied revisions diverge after an in-place update.
        revised = json.loads(original)
        revised['source_ref'] = 'c' * 40
        marker.write_text(json.dumps(revised))
        self.assertNotEqual(preflight().returncode, 0)
        revised['update_contract'] = 1
        marker.write_text(json.dumps(revised))
        self.assertEqual(preflight().returncode, 0)
        marker.write_bytes(original)
        for fault in ('missing-record','archive-evidence-only','wrong-hash','renewal-edit','invalid-renewal','per-lineage-hook',
                      'wrong-current-domains','unknown-format','invalid-source','duplicate-key','public-manifest',
                      'unowned-manifest','manifest-symlink','manifest-hardlink','unsafe-parent',
                      'wrong-san','wrong-key','escaped-live-link'):
            with self.subTest(fault=fault):
                data=json.loads(original)
                if fault in ('missing-record','archive-evidence-only'):
                    if fault=='archive-evidence-only':staged_marker.write_bytes(original)
                    data['retained_domains'].pop(f.panel)
                elif fault=='wrong-hash':data['retained_domains'][f.panel]='0'*64
                elif fault=='wrong-current-domains':data['domains']['panel']='foreign.example'
                elif fault=='unknown-format':data['format']=99
                elif fault=='invalid-source':data['domain_change_source']=int('1'*40)
                elif fault in ('renewal-edit','invalid-renewal','per-lineage-hook'):
                    config.write_bytes(renewal+(b'\n# independent edit\n' if fault=='renewal-edit' else
                        b'\n[broken\n' if fault=='invalid-renewal' else b'\ndeploy_hook = /bin/true\n'))
                    if fault!='renewal-edit':data['retained_domains'][f.panel]=hashlib.sha256(config.read_bytes()).hexdigest()
                marker.write_text(json.dumps(data))
                if fault=='duplicate-key':marker.write_text('{"format":1,'+marker.read_text()[1:])
                elif fault=='public-manifest':marker.chmod(0o644)
                elif fault=='unowned-manifest':os.chown(marker,1001,1001)
                elif fault=='manifest-symlink':marker.rename(marker.with_suffix('.saved'));marker.symlink_to(marker.with_suffix('.saved'))
                elif fault=='manifest-hardlink':os.link(marker,marker.with_suffix('.linked'))
                elif fault=='unsafe-parent':marker.parent.chmod(0o777)
                elif fault=='wrong-san':
                    for target,name in ((cert,'fullchain1.pem'),(key,'privkey1.pem')):
                        target.write_bytes(backup.path('/etc/letsencrypt/archive/new.example/'+name).read_bytes())
                elif fault=='wrong-key':key.write_bytes(backup.path('/etc/letsencrypt/archive/'+f.reality+'/privkey1.pem').read_bytes())
                elif fault=='escaped-live-link':live.unlink();live.symlink_to(backup.path('/etc/letsencrypt/archive/'+f.reality+'/fullchain1.pem'))
                try:
                    result=preflight()
                    self.assertNotEqual(result.returncode,0,'Unverified retained ownership accepted: '+fault)
                    self.assertTrue(state()==before,'Ownership preflight mutated SQLite')
                finally:
                    marker.parent.chmod(0o755)
                    if marker.is_symlink():marker.unlink();marker.with_suffix('.saved').rename(marker)
                    marker.with_suffix('.linked').unlink(missing_ok=True)
                    os.chown(marker,0,0);marker.chmod(0o600);marker.write_bytes(original)
                    config.write_bytes(renewal);cert.write_bytes(public);key.write_bytes(private)
                    staged_marker.write_bytes(staged_original)
                    if os.readlink(live)!=link:live.unlink();live.symlink_to(link)
        self.assertEqual(preflight().returncode,0,'Preflight was not repeatable')
        for fault in ('missing-record','renewal-edit'):
            with self.subTest(full_restore_refusal=fault):
                data=json.loads(original)
                if fault=='missing-record':data['retained_domains'].pop(f.panel)
                else:config.write_bytes(renewal+b'\n# independent edit\n')
                marker.write_text(json.dumps(data));(backup.root/'commands').write_text('')
                try:
                    result=backup.run_tool('restore',archive)
                    self.assertNotEqual(result.returncode,0)
                    self.assertTrue(state()==before,'Failed ownership check mutated SQLite')
                    self.assertFalse(any(c[:2]==['systemctl','stop'] for c in backup.commands()))
                finally:
                    marker.write_bytes(original);config.write_bytes(renewal)

    def test_unverified_recovery_retains_journal_and_refuses_independent_file_changes(self):
        f=self.fixture();f.fault='verifying new stack'
        original=f.operation.recover
        with patch.object(f.operation,'recover',side_effect=OSError('fixture')),self.assertRaises(f.module.Refusal):
            f.change('new-panel.example','new-cover.example')
        self.assertTrue(f.p(f.module.STATE+'/journal.json').exists())
        f.write(f.module.STREAM,f.p(f.module.STREAM).read_text()+'# independent administrator edit\n')
        with self.assertRaises(f.module.Refusal):original()
        self.assertTrue(f.p(f.module.STATE+'/journal.json').exists())

    def test_recovery_refuses_an_independently_changed_panel_version(self):
        f=self.fixture();f.fault='verifying new stack'
        with patch.object(f.operation,'recover',side_effect=OSError('fixture')),self.assertRaises(f.module.Refusal):
            f.change('new-panel.example','new-cover.example')
        before=f.state();f.version='9.9.9'
        with self.assertRaises(f.module.Refusal):f.operation.recover()
        self.assertTrue(f.state()==before,'Recovery wrote an independently changed installation')
        self.assertTrue(f.p(f.module.STATE+'/journal.json').exists())

    def test_committed_cleanup_failure_never_rolls_back_healthy_new_stack(self):
        f=self.fixture();original=f.operation.finish
        with patch.object(f.operation,'finish',side_effect=OSError('fixture')):
            f.change('new-panel.example','new-cover.example')
        self.assertEqual(json.loads(f.p(f.module.STATE+'/journal.json').read_text())['phase'],'committed')
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')
        with patch.object(f.operation,'finish',side_effect=original):self.assertTrue(f.operation.recover())
        self.assertEqual(f.operation.discover()['domains']['panel'],'new-panel.example')


def lineages(f, name):
    """Certificate lineage paths of a domain that still exist in the fixture."""
    return [path for path in ('/etc/letsencrypt/live/'+name,'/etc/letsencrypt/archive/'+name,'/etc/letsencrypt/renewal/'+name+'.conf')
            if os.path.lexists(f.p(path))]
