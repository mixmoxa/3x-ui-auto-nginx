# 3X-UI AUTO NGINX - https://github.com/xPROMSx/3x-ui-auto-nginx
# Copyright (C) 2026 xPROMSx contributors
# SPDX-License-Identifier: GPL-3.0-only
# Additional attribution terms (GPL-3.0 section 7) apply to material added by xPROMSx contributors: see docs/NOTICE.md

"""Create an empty AWG inbound through official 3x-ui, never generate VPN keys locally."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlencode


def inbound_definition(domain, port, *, settings):
    return {'enable':True,'listen':'0.0.0.0','port':port,'protocol':'amneziawg',
            'remark':'AmneziaWG','tag':f'inbound-{port}-udp', 'shareAddrStrategy':'custom',
            'shareAddr':domain,'settings': settings,'streamSettings':{},'sniffing':{}}


def validate(inbound, domain, port=8443):
    if (inbound.get('protocol'), inbound.get('port'), inbound.get('listen'), inbound.get('enable'),
        inbound.get('shareAddrStrategy'), inbound.get('shareAddr')) != ('amneziawg', port, '0.0.0.0', True, 'custom', domain):
        raise ValueError('Unexpected AmneziaWG inbound topology/share address')
    settings = inbound['settings']
    if isinstance(settings, str):
        settings = json.loads(settings)
    if settings.get('clients') != []:
        raise ValueError('Installer must not create AmneziaWG clients')
    server = settings['server']
    for key in ('privateKey', 'publicKey', 'headerProtectionKey'):
        if len(base64.b64decode(server[key], validate=True)) != 32:
            raise ValueError('Invalid AmneziaWG key')
    if any(server.get(k) for k in ('ipv6Enabled', 'routeThroughXray', 'externalInterface', 'ipv6ExternalInterface')):
        raise ValueError('Unexpected optional AmneziaWG feature')
    if not (3 <= server['jc'] <= 6 and 40 <= server['jmin'] <= 89 and server['jmin'] < server['jmax'] <= 339):
        raise ValueError('Unexpected AmneziaWG junk parameters')
    if not (15 <= server['s1'] <= 150 and 15 <= server['s2'] <= 150 and server['s1']+56 != server['s2']
            and 12 <= server['s3'] <= 55 and 12 <= server['s4'] <= 27):
        raise ValueError('Unexpected AmneziaWG padding')
    ranges = []
    for name in ('h1','h2','h3','h4'):
        parts = list(map(int,server[name].split('-')))
        lo,hi = (parts[0],parts[-1])
        if not (4 < lo <= hi <= 2147483647) or any(lo <= b and a <= hi for a,b in ranges):
            raise ValueError('Invalid AmneziaWG header ranges')
        ranges.append((lo,hi))
    if not server.get('i1') or not server.get('contentPaddingAddition'):
        raise ValueError('Missing AmneziaWG 3.1 parameters')
    return inbound


class PanelRejected(ValueError):
    """The panel returned a valid API response explicitly rejecting the request."""


class ConfigureFailure(ValueError):
    def __init__(self, status):
        super().__init__(status)
        self.status = status


class Panel:
    def __init__(self, base, username, password, directory, options=(), *, deadline=None, two_factor=None):
        self.base = base
        self.directory = Path(directory)
        self.options = list(options)
        self.deadline = deadline
        self.cookie = self.directory/'cookies'
        self.cookie.touch(mode=0o600)
        self.headers = self.directory/'csrf-header'
        self.headers.touch(mode=0o600)
        self.token = None
        self.token = self.request('csrf-token')['obj']
        login = {'username': username, 'password': password}
        if two_factor is not None and self.request('getTwoFactorEnable', {})['obj'] is True:
            login['twoFactorCode'] = two_factor()
        self.request('login', login)
        self.token = self.request('csrf-token')['obj']

    def request(self, path, data=None, *, method=None, form=False, timeout=20):
        max_time, process_timeout = timeout, timeout + 5
        if self.deadline is not None:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('Panel request budget exhausted')
            max_time, process_timeout = min(max_time, remaining), min(process_timeout, remaining)
        argv = ['curl','-q','--fail','--silent','--show-error','--noproxy','*',
                '--connect-timeout','5','--max-time',str(max_time),*self.options,
                '--cookie',str(self.cookie),'--cookie-jar',str(self.cookie)]
        if method is not None:
            argv += ['--request', method]
        if self.token:
            # Session secrets stay in the private temporary directory, never argv.
            self.headers.write_text('X-CSRF-Token: '+self.token+'\n')
            argv += ['--header','@'+str(self.headers)]
        if data is not None:
            content_type = 'application/x-www-form-urlencoded' if form else 'application/json'
            argv += ['--header','Content-Type: '+content_type,'--data-binary','@-']
        argv.append(self.base+path)
        body = (urlencode(data) if form else json.dumps(data)).encode() if data is not None else None
        result = subprocess.run(argv,input=body, capture_output=True,timeout=process_timeout)
        if result.returncode:
            raise ValueError('AmneziaWG panel request failed: '+path)
        value = json.loads(result.stdout)
        if isinstance(value, dict) and value.get('success') is False:
            raise PanelRejected('AmneziaWG panel rejected request: '+path)
        if not isinstance(value, dict) or value.get('success') is not True:
            raise ValueError('AmneziaWG panel rejected request: '+path)
        return value

    def create(self, domain, port=8443):
        # {} invokes defaultAmneziaWGServer / GenerateObfuscation31 in official 3x-ui.
        body = inbound_definition(domain, port, settings={})
        try:
            inbound = self.request('panel/api/inbounds/add',body)['obj']
        except PanelRejected:
            # The explicit rejection completes the request. Check for a conflict
            # before treating it as a clean failure of this fresh installation.
            rows = self.request('panel/api/inbounds/list')['obj']
            if isinstance(rows, list) and all(r['tag'] != body['tag'] and
                    (r['protocol'], r['port']) != ('amneziawg', port) for r in rows):
                raise ConfigureFailure('failed_unchanged') from None
            raise
        iid = inbound['id']
        if type(iid) is not int or iid <= 0:
            raise ValueError('Invalid AmneziaWG inbound ID')
        try:
            validate(inbound,domain,port)
        except Exception:
            self.request('panel/api/inbounds/del/'+str(iid), {})
            raise ConfigureFailure('failed_rolled_back') from None
        return inbound


def configure(panel, domain):
    inbound = panel.create(domain)
    try:
        rules = subprocess.run(['ufw','show','added'], text=True, capture_output=True,
                               timeout=20, check=True, env={**os.environ, 'LC_ALL':'C'}).stdout
        if re.search(r'^ufw (allow|deny|reject|limit)( log(-all)?)? (8443(/udp)?|proto udp from any to any port 8443)( |$)', rules, re.M):
            print('UFW: сохранена политика 8443/udp, проверьте доступ извне. / Existing 8443/udp policy retained. Check external access.',file=sys.stderr)
        else:
            subprocess.run(['ufw','allow','8443/udp','comment','3x-ui-auto-nginx'],capture_output=True,timeout=20,check=True)
    except Exception:
        # A failed allow does not establish ownership of a firewall rule. Never
        # compensate with delete: it can remove an equivalent administrator rule.
        panel.request('panel/api/inbounds/del/'+str(inbound['id']), {})
        raise ValueError('Cannot configure AmneziaWG firewall; inbound removed')
    return inbound


def main():
    domain, path = sys.argv[1:]
    username, password = sys.stdin.read().split("\0")
    # Cookie state and credentials never enter argv or persistent storage.
    with tempfile.TemporaryDirectory(prefix='xui-awg-') as directory:
        os.chmod(directory,0o700)
        try:
            panel = Panel(f'https://{domain}/{path}/',username,password,directory,
                          ['--resolve',f'{domain}:443:127.0.0.1'])
        except Exception:
            raise ConfigureFailure('failed_unchanged') from None
        inbound = configure(panel, domain)
        print(inbound['id'])


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        # Never print API bodies, keys, obfuscation parameters or credentials.
        print('AmneziaWG configuration failed. Check panel/UFW health; no success was reported.',file=sys.stderr)
        print(error.status if isinstance(error, ConfigureFailure) else 'failed_unverified')
        sys.exit(1)
